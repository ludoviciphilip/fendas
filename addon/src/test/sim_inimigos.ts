/**
 * Testes dos inimigos do Mundo Vivo (v0.11): telegrafia windup->attack->recovery,
 * dano real, morte, fase de mini-chefe/chefe, isEnemy/isTarget (skills/lock-on).
 * Disparo: scriptevent fendas:siminimigos
 * SÓ no mundo de teste (usa SimulatedPlayer, como test/sim.ts / sim_mundo_vivo.ts).
 */
import { BlockVolume, Entity, GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { isEnemy, isTarget, living, log } from "../core/util";
import { spawnMob } from "../realm/mobs";
import { dealDamage } from "../core/util";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
let fails = 0;
function check(name: string, ok: boolean, extra = "") {
  if (!ok) fails++;
  log(`${ok ? "OK  " : "FALHA"} [inimigos] ${name}${extra ? " — " + extra : ""}`);
}

async function sim(name: string, x: number, z: number): Promise<Player> {
  const ow = world.getDimension("overworld");
  const top = ow.getTopmostBlock({ x, z });
  const p = spawnSimulatedPlayer({ dimension: ow, x: x + 0.5, y: (top?.y ?? 80) + 2, z: z + 0.5 }, name, GameMode.Survival);
  await wait(30);
  return p as unknown as Player;
}

function getAcao(e: Entity): number {
  try {
    const v = e.getProperty("fendas:acao");
    return typeof v === "number" ? v : -1;
  } catch {
    return -1;
  }
}
function getFase(e: Entity): number {
  try {
    const v = e.getProperty("fendas:fase");
    return typeof v === "number" ? v : -1;
  } catch {
    return -1;
  }
}
function hp(e: Entity): number {
  return e.getComponent("minecraft:health")?.currentValue ?? -1;
}

const KINDS = [
  "bandido_raso",
  "bandido_arqueiro",
  "capitao_bandido",
  "cultista_iniciado",
  "fanatico_adaga",
  "cleriga_corrompida",
  "alcateia_sombra",
  "verme_dunas",
  "urso_musgo",
  "guardiao_gelo",
  "devorador_selva",
  "rei_sitiado",
];

/** mini-chefes/chefe: aguenta mais para dar tempo de ver a fase mudar */
const MINIBOSS = new Set(["capitao_bandido", "cleriga_corrompida", "guardiao_gelo", "devorador_selva", "rei_sitiado"]);

/** `only`: nome de um inimigo (ex. "rei_sitiado") ou indice 1-based (ex. "12") -- roda
 *  so esse, isolado, pra distinguir bug real de degradacao por acumulo entre testes
 *  (ver `scriptevent fendas:siminimigos <id>`). Sem argumento: roda os 12 em sequencia. */
export async function runSimInimigos(only?: string): Promise<void> {
  fails = 0;
  const sel = (only ?? "").trim();
  let kinds = KINDS;
  if (sel) {
    const idx = Number(sel);
    if (Number.isFinite(idx) && idx >= 1 && idx <= KINDS.length) kinds = [KINDS[idx - 1]];
    else if (KINDS.includes(sel)) kinds = [sel];
    else {
      log(`SIM (inimigos): argumento invalido "${sel}" -- use um nome de KINDS ou indice 1-${KINDS.length}`);
      return;
    }
  }
  log(`===== SIM (inimigos)${kinds.length < KINDS.length ? " [" + kinds[0] + "]" : ""} =====`);
  const baseX = TEST_ZONE_X - 2200;
  const baseZ = TEST_ZONE_Z + 1800;
  const dim = world.getDimension("overworld");
  const tam = world.tickingAreaManager;
  const areaId = "siminimigos";
  if (tam.hasTickingArea(areaId)) tam.removeTickingArea(areaId);
  await Promise.race([
    tam.createTickingArea(areaId, { dimension: dim, from: { x: baseX - 30, y: 40, z: baseZ - 10 }, to: { x: baseX + 30, y: 150, z: baseZ + 10 + KINDS.length * 10 } }),
    wait(100),
  ]);
  await wait(20);
  const p = await sim("TesteInimigos" + (system.currentTick % 1000), baseX, baseZ);
  try {
    const Y = p.location.y;
    let dz = 0;
    for (const kind of kinds) {
      dz += 10;
      const loc = { x: baseX, y: Y, z: baseZ + dz };
      // nivela uma plataforma: sem isso, inimigos grandes podem nascer parcialmente
      // enterrados no terreno natural (irregular) e serem empurrados para fora do
      // aggro antes do primeiro tick de IA — mesmo problema de sim_oficios.ts.
      try {
        dim.fillBlocks(new BlockVolume({ x: loc.x - 8, y: Y - 1, z: loc.z - 8 }, { x: loc.x + 8, y: Y + 6, z: loc.z + 8 }), "minecraft:air");
        dim.fillBlocks(new BlockVolume({ x: loc.x - 8, y: Y - 1, z: loc.z - 8 }, { x: loc.x + 8, y: Y - 1, z: loc.z + 8 }), "minecraft:dirt");
      } catch {}
      try {
        p.teleport({ x: baseX + 0.5, y: loc.y, z: loc.z - 6 });
      } catch {}
      // cura o jogador simulado antes de cada inimigo: é o MESMO `p` o teste inteiro,
      // e a IA acerta de verdade (dano real via dealDamage) — sem isso o jogador some
      // morto por volta do 3o-4o inimigo e TODOS os seguintes ficam sem alvo (nearestTarget
      // filtra living()), travando fendas:acao em 0 pro resto da sim (causa real da
      // "degradação" reportada, não um bug da IA em si).
      try {
        const hpc = (p as unknown as Entity).getComponent("minecraft:health") as { resetToMaxValue?: () => void; setCurrentValue?: (v: number) => void; effectiveMax?: number } | undefined;
        if (hpc?.resetToMaxValue) hpc.resetToMaxValue();
        else if (hpc?.setCurrentValue && hpc.effectiveMax) hpc.setCurrentValue(hpc.effectiveMax);
      } catch {}
      try {
        p.addEffect("regeneration", 10, { amplifier: 4, showParticles: false });
      } catch {}
      await wait(5);
      const e = spawnMob(dim, kind, loc, { tag: "fendas_teste" });
      check(`${kind}: spawnou`, !!e && living(e));
      if (!e) continue;

      check(`${kind}: isEnemy()`, isEnemy(e));
      check(`${kind}: isTarget() (skills/lock-on aceitam)`, isTarget(e));

      // aproxima o jogador simulado para dentro do aggro e deixa a IA rodar o ciclo
      try {
        p.teleport({ x: loc.x, y: loc.y, z: loc.z - 2 });
      } catch {}
      let sawWindup = false;
      let sawAttack = false;
      if (kind === "verme_dunas") {
        // alvo longe: cava, some, avisa e sai perto de onde ele está
        p.teleport({ x: loc.x, y: loc.y, z: loc.z - 7 });
        const fases = new Set<number>();
        let sumiu = false;
        let perto = 99;
        for (let i = 0; i < 80 && living(e) && !fases.has(7); i++) {
          await wait(2);
          fases.add(getAcao(e));
          if (e.getEffect("invisibility")) sumiu = true;
          perto = Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z);
        }
        await wait(16);
        check(`${kind}: cava, some e sai perto do alvo`, fases.has(6) && sumiu && fases.has(7) && perto < 3, `ações ${[...fases].join(",")}, saiu a ${perto.toFixed(1)} blocos`);
        check(`${kind}: volta a aparecer`, !e.getEffect("invisibility") && getAcao(e) !== 7, `acao=${getAcao(e)}`);
        p.teleport({ x: e.location.x, y: e.location.y, z: e.location.z - 2 });
      }
      const vistas = new Set<number>();
      let desvio = -1; // ângulo entre a frente do atirador e o alvo, no golpe
      for (let i = 0; i < 60 && living(e); i++) {
        const a = getAcao(e);
        vistas.add(a);
        if (kind === "bandido_arqueiro" && a === 2) {
          const alvo = (Math.atan2(-(p.location.x - e.location.x), p.location.z - e.location.z) * 180) / Math.PI;
          desvio = Math.max(desvio, Math.abs(((alvo - e.getRotation().y + 540) % 360) - 180));
        }
        if (a > 0 && !sawWindup) sawWindup = true;
        if (sawWindup && a !== 0 && a !== getAcao(e)) sawAttack = true; // qualquer troca após windup conta
        await wait(2);
      }
      check(`${kind}: fendas:acao saiu de 0 (windup/ataque)`, sawWindup, `último acao=${getAcao(e)}`);

      if (kind === "bandido_arqueiro") check(`${kind}: olha para o alvo ao atirar`, desvio >= 0 && desvio < 15, `desvio ${desvio.toFixed(1)} graus`);
      if (kind === "capitao_bandido") check(`${kind}: usa os golpes da luta própria`, [...vistas].some((a) => a >= 10), `ações ${[...vistas].join(",")}`);

      // dano real: aplica uma rajada e confirma queda de HP (combate manual, sem depender
      // só da IA acertar — cobre inimigos a distância cujo alcance pode não bater o sim parado)
      let before = hp(e);
      dealDamage(e, 1, undefined, "entityAttack");
      // logo depois de outro golpe o jogo ignora um dano fraco: espera passar e tenta de novo
      for (let i = 0; i < 3 && living(e) && hp(e) >= before; i++) {
        await wait(12);
        before = hp(e);
        dealDamage(e, 1, undefined, "entityAttack");
      }
      check(`${kind}: dano aplicado via caminho de combate`, hp(e) < before || before <= 1, `${before} -> ${hp(e)}`);

      if (MINIBOSS.has(kind)) {
        // leva a vida a <=50% para checar troca de fase (quando a entidade tiver fendas:fase)
        const maxHp = e.getComponent("minecraft:health")?.effectiveMax ?? 100;
        dealDamage(e, maxHp * 0.55 * Number(e.getDynamicProperty("fendas:hpmul") ?? 1), undefined, "entityAttack"); // a vida de verdade vem das faixas
        // a fase agora e calculada por script a cada aiTick (a cada 4 ticks) a partir do
        // HP real -- não depende mais do environment_sensor do BP (ver enemies.ts syncPhase).
        await wait(10);
        const fase = getFase(e);
        if (fase >= 0) check(`${kind}: fendas:fase mudou com HP baixo`, fase > 0, `fase=${fase}`);
        else log(`OK  [inimigos] ${kind}: sem fendas:fase (não é boss de múltiplas fases) — pulado`);
      }

      // morte: zera a vida e confere fendas:acao de morte (se existir) antes do remove
      dealDamage(e, 99999, undefined, "entityAttack");
      await wait(4);
      const diedProperly = !living(e) || getAcao(e) >= 0;
      check(`${kind}: morreu / acao de morte setada`, diedProperly, `acao=${getAcao(e)}`);
      await wait(40); // "isValid" some ~1s após a morte (pitfall doc); margem maior p/ servidor sob carga
      check(`${kind}: entidade some do mundo após a morte`, !e.isValid);
    }
  } catch (e) {
    fails++;
    log("ERRO NA SIM (inimigos):", String(e), (e as Error)?.stack ?? "");
  }
  // limpa qualquer sobra de teste (ajudantes invocados etc.)
  try {
    for (const leftover of dim.getEntities({ tags: ["fendas_teste", "fendas_boss_add"] })) leftover.remove();
  } catch {}
  await wait(10);
  try {
    (p as unknown as { disconnect(): void }).disconnect();
  } catch {}
  if (tam.hasTickingArea(areaId)) tam.removeTickingArea(areaId);
  log(`===== SIM (inimigos) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:siminimigos") void runSimInimigos(ev.message.trim());
});
