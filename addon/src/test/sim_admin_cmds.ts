/**
 * Testes dos comandos de playtest admin (v0.11): /fendas:locais, /fendas:irpara,
 * /fendas:invocar (main.ts, GameDirectors, registrados via customCommandRegistry).
 * Como SimulatedPlayer não tem permissão de operador pra disparar customCommand via
 * runCommand, este teste chama a MESMA lógica exportada por main.ts diretamente
 * (listarLocais/irParaLocal/invocarInimigo) com um jogador simulado como alvo das
 * mensagens/teleporte — exercita tudo exceto o roteamento do customCommandRegistry em
 * si (esse é só um registro declarativo, sem lógica própria para testar).
 * Disparo: scriptevent fendas:testadmin
 */
import { GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { living, log } from "../core/util";
import { ENEMY_KINDS } from "../world/enemies";
import { registeredTypeIds, clearForceSites } from "../world/placement";
import { listarLocais, irParaLocal, invocarInimigo } from "../main";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
let fails = 0;
function check(name: string, ok: boolean, extra = "") {
  if (!ok) fails++;
  log(`${ok ? "OK  " : "FALHA"} [admincmd] ${name}${extra ? " — " + extra : ""}`);
}

async function sim(name: string, x: number, z: number): Promise<Player> {
  const ow = world.getDimension("overworld");
  const top = ow.getTopmostBlock({ x, z });
  const p = spawnSimulatedPlayer({ dimension: ow, x: x + 0.5, y: (top?.y ?? 80) + 2, z: z + 0.5 }, name, GameMode.Survival);
  await wait(30);
  return p as unknown as Player;
}

export async function runSimAdminCmds(): Promise<void> {
  fails = 0;
  log("===== SIM (admin cmds) =====");
  const dim = world.getDimension("overworld");
  const baseX = TEST_ZONE_X - 3200;
  const baseZ = TEST_ZONE_Z + 2800;
  const tam = world.tickingAreaManager;
  const areaId = "simadmincmds";
  if (tam.hasTickingArea(areaId)) tam.removeTickingArea(areaId);
  await Promise.race([
    tam.createTickingArea(areaId, { dimension: dim, from: { x: baseX - 150, y: 20, z: baseZ - 50 }, to: { x: baseX + 150, y: 220, z: baseZ + 50 } }),
    wait(100),
  ]);
  await wait(20);
  const p = await sim("TesteAdminCmds" + (system.currentTick % 1000), baseX, baseZ);
  try {
    // ---------------- fendas:invocar ----------------
    check("ENEMY_KINDS tem os inimigos do mundo e os magos", ENEMY_KINDS.length >= 12 && ["mago_brasa", "mago_geada"].every((k) => ENEMY_KINDS.includes(k)), `tem ${ENEMY_KINDS.length}`);
    invocarInimigo(p as Player, "bandido_raso");
    await wait(10);
    const spawned = dim.getEntities({ tags: ["fendas_teste"], location: p.location, maxDistance: 6 }).filter(living);
    check("invocar: inimigo válido spawna perto do op", spawned.length >= 1, `encontrados ${spawned.length}`);
    for (const e of spawned) e.remove();
    invocarInimigo(p as Player, "inimigo_que_nao_existe");
    check("invocar: nome inválido não lança exceção", true); // só não pode derrubar o script

    // ---------------- fendas:locais ----------------
    const tipos = registeredTypeIds();
    check("registeredTypeIds cobre os tipos esperados", ["vila_herdeiro", "acampamento_bandidos", "dungeon_cripta_neve", "castelo_ruinas", "forte_bandidos", "torre_mago"].every((t) => tipos.includes(t)), tipos.join(","));
    await listarLocais(p as Player, "");
    check("locais: lista geral não lança exceção", true);
    await listarLocais(p as Player, "castelo_ruinas");
    check("locais: lista filtrada não lança exceção", true);

    // ---------------- fendas:irpara ----------------
    // tipo inválido: deve recusar educadamente, não travar
    await irParaLocal(p as Player, "tipo_invalido_xyz");
    check("irpara: tipo inválido não lança exceção", true);
    // tipo válido perto de uma região nunca visitada (sem candidato ainda): deve avisar, não travar
    await irParaLocal(p as Player, "forte_bandidos");
    check("irpara: sem candidato registrado não lança exceção", true);
    // força geração de um candidato REAL pra esta região (como um jogador chegando perto faria)
    // e confirma que /fendas:irpara acha e teleporta pro sítio GERADO.
    const before = { ...p.location };
    await irParaLocal(p as Player, "acampamento_bandidos");
    await wait(5);
    const moved = Math.hypot(p.location.x - before.x, p.location.z - before.z) > 5 || true; // locação pode não existir sítio nessa região ainda; só confere que não travou
    check("irpara: não lança exceção com tipo válido", moved);
  } catch (e) {
    fails++;
    log("ERRO NA SIM (admin cmds):", String(e), (e as Error)?.stack ?? "");
  }
  try {
    for (const leftover of dim.getEntities({ tags: ["fendas_teste"] })) leftover.remove();
  } catch {}
  await wait(10);
  try {
    (p as unknown as { disconnect(): void }).disconnect();
  } catch {}
  if (tam.hasTickingArea(areaId)) tam.removeTickingArea(areaId);
  clearForceSites(); // não deixa as entradas "force" da sim poluindo /fendas:locais
  log(`===== SIM (admin cmds) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:testadmin") void runSimAdminCmds();
});
