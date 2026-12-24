/** Porta de névoa: fecha e abre na hora certa, segura quem está dentro, deixa entrar, limpa intrusos e não tranca ninguém.
 *  scriptevent fendas:simnevoa (SÓ no mundo de teste) */
import { BlockVolume, Entity, GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { capTeste } from "../boss/capitao";
import { REGRAS, abreNevoa, contem, formaDe, nevoaTeste, vigiaArena } from "../boss/nevoa";
import { health, living, log, now } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { bossSiteNearXZ, clearStaleSitesNear, registerBossSite } from "../world/dungeons";
import { clearForceSites, forceGenerateStructure } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
let fails = 0;
function check(n: string, ok: boolean, x = "") {
  if (!ok) fails++;
  log(ok ? "OK  " : "FALHA", "[simnevoa]", n, x ? "— " + x : "");
}
const em = (p: Vector3) => `${p.x.toFixed(1)},${p.y.toFixed(1)},${p.z.toFixed(1)}`;

async function contencao() {
  const d = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 2600, 220, TEST_ZONE_Z + 900];
  const C = { x: X + 0.5, y: Y, z: Z + 0.5 };
  const no = (dx: number, dz: number): Vector3 => ({ x: X + 0.5 + dx, y: Y, z: Z + 0.5 + dz });
  const siteId = "sim_nevoa:0,0";
  const bonecos: Player[] = [];
  const bichos: Entity[] = [];
  const antes = capTeste.pausa;
  await withArea(d, "simnevoa", { x: X - 32, y: Y - 2, z: Z - 32 }, { x: X + 32, y: Y + 12, z: Z + 32 }, async () => {
    try {
      await wait(20);
      // o jogo recusa mais de 32768 blocos de uma vez: uma camada por chamada
      const caixa = (h0: number, h1: number, b: string) => {
        for (let h = h0; h <= h1; h++) d.fillBlocks(new BlockVolume({ x: X - 30, y: Y + h, z: Z - 30 }, { x: X + 30, y: Y + h, z: Z + 30 }), b);
      };
      caixa(0, 8, "minecraft:air");
      caixa(-1, -1, "minecraft:stone");
      capTeste.pausa = true;
      const limites = { min: { x: X - 12, y: Y, z: Z - 12 }, max: { x: X + 12, y: Y + 8, z: Z + 12 } };
      const porta = { min: { x: X - 1, y: Y, z: Z - 13 }, max: { x: X + 1, y: Y + 3, z: Z - 13 }, eixo: "x" as const };
      const boneco = (nome: string, at: Vector3, modo = GameMode.Survival) => {
        const p = spawnSimulatedPlayer({ dimension: d, ...at }, nome + (system.currentTick % 1000), modo) as unknown as Player;
        bonecos.push(p);
        p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
        return p;
      };
      const leva = async (p: Player, at: Vector3, t = 8) => (p.teleport(at, { dimension: d }), await wait(t));
      let chefe!: Entity;
      const novoChefe = () => {
        chefe = spawnMob(d, "capitao_bandido", C, { tag: "fendas_teste" })!;
        chefe.addEffect("slowness", 20000, { amplifier: 9, showParticles: false });
        bichos.push(chefe);
        vigiaArena({ siteId, centro: C, raio: 12, chefe, limites, porta });
      };
      const A = () => nevoaTeste.arenas.get(siteId);
      const fechada = () => !!A()?.fechada;
      const dentro = (p: Player) => contem(A()!.forma, p.location);
      /** de volta a uma luta fechada, com o p no meio */
      const tranca = async (p: Player) => {
        if (!chefe.isValid || !living(chefe)) novoChefe();
        chefe.teleport(C);
        const a = A()!;
        a.esperaDano = false;
        a.livres.clear();
        await leva(p, no(0, -6), 14);
      };

      const p = boneco("Nevoa", no(0, -18));
      const q = boneco("Amigo", no(4, -18));
      await wait(30);
      novoChefe();
      await wait(20);
      check("sem ninguém dentro fica aberta", !fechada());
      await leva(p, no(0, -11.8), 20);
      check("na beira (menos que a margem) não fecha", !fechada(), em(p.location));

      // o que já estava na arena antes de fechar
      const cria = (tipo: string, at: Vector3) => {
        const e = d.spawnEntity(tipo as never, at);
        e.addEffect("fire_resistance", 20000, { showParticles: false });
        e.addEffect("slowness", 20000, { amplifier: 9, showParticles: false });
        bichos.push(e);
        return e;
      };
      const intruso = cria("minecraft:zombie", no(8, 8));
      const comum = spawnMob(d, "bandido_raso", no(-8, 8))!;
      const nomeado = cria("minecraft:zombie", no(8, -5));
      nomeado.nameTag = "Zé da Silva";
      const ajudante = spawnMob(d, "bandido_raso", no(-8, -5), { tag: "fendas_boss_add" })!;
      const lobo = cria("minecraft:wolf", no(5, 5));
      (lobo.getComponent("minecraft:tameable") as unknown as { tame(p: Player): boolean } | undefined)?.tame(p);
      bichos.push(comum, ajudante);
      const fora = cria("minecraft:zombie", no(20, 0));

      await leva(p, no(0, -6), 20);
      check("fecha com quem começou já dentro", fechada() && A()!.dentro.has(p.id), em(p.location));
      check("quem estava fora não entra na lista", !A()!.dentro.has(q.id));
      const cortinas = d.getEntities({ type: "fendas:vfx_nev_cortina", location: C, maxDistance: 30 }).length;
      check("cortina no vão (1 ou 2 vivas)", cortinas >= 1 && cortinas <= 2, String(cortinas));
      check("intruso de dentro se desfaz", !intruso.isValid && !comum.isValid, `zumbi ${intruso.isValid}, bandido ${comum.isValid}`);
      check("ajudante do chefe fica", ajudante.isValid);
      check("mob com nome fica", nomeado.isValid);
      check("bicho domado fica", lobo.isValid);
      check("monstro lá de fora não é tocado", fora.isValid);
      fora.teleport(no(6, 0));
      await wait(16);
      check("monstro de fora não entra", !fora.isValid);

      // ---- não sai ----
      p.removeEffect("resistance");
      await wait(2);
      const vida = health(p)!.currentValue;
      await leva(p, no(0, -18), 10);
      check("teleportado para fora (pérola) volta", dentro(p), em(p.location));
      check("volta sem dano", health(p)!.currentValue >= vida, `${vida} > ${health(p)!.currentValue}`);
      p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
      await leva(p, no(11, 0), 10);
      p.applyKnockback({ x: 6, z: 0 }, 0.4);
      await wait(30);
      check("empurrão para fora volta", dentro(p), em(p.location));

      // ---- amigo entra ----
      check("quem está fora anda livre", !contem(A()!.forma, q.location), em(q.location));
      await leva(q, no(3, -6), 10);
      check("amigo entra com a luta em andamento", dentro(q) && A()!.dentro.has(q.id), em(q.location));
      await leva(q, no(4, -18), 10);
      check("e depois de entrar não sai", dentro(q), em(q.location));
      const c = boneco("Criativo", no(-4, -18), GameMode.Creative);
      await wait(30);
      await leva(c, no(-4, -6));
      await leva(c, no(-4, -18));
      check("criativo passa livre", !contem(A()!.forma, c.location) && !A()!.dentro.has(c.id), em(c.location));

      // ---- quem volta ao servidor ----
      nevoaTeste.voltou(q);
      await leva(q, no(4, -18));
      check("reconectado dentro sai livre", !contem(A()!.forma, q.location) && !A()!.livres.has(q.id), em(q.location));
      await leva(q, no(3, -6));
      await leva(q, no(4, -18));
      check("depois de sair, vale a regra de todos", dentro(q), em(q.location));

      // ---- morte ----
      q.kill();
      await wait(10);
      check("morto sai da lista e a luta segue", !A()!.dentro.has(q.id) && fechada());
      p.kill();
      await wait(REGRAS.vazia + 10);
      check("todos mortos: abre", !fechada(), A()?.motivo ?? "");
      (p as unknown as { respawn(): void }).respawn();
      await wait(20);
      check("renascido não é puxado de volta", !contem(A()!.forma, p.location) || !A()!.dentro.has(p.id), em(p.location));

      // ---- chefe morre / some ----
      const p2 = boneco("Outro", no(0, -18));
      await wait(30);
      await tranca(p2);
      check("fecha de novo para quem entra", fechada());
      chefe.kill();
      await wait(10);
      check("chefe morre: abre e esquece a arena", !A());
      await leva(p2, no(0, -18));
      check("vencida a luta, sai", p2.location.z < Z - 13, em(p2.location));
      await tranca(p2);
      chefe.remove();
      await wait(10);
      check("válvula: chefe sumido abre", !A());

      // ---- 60 s parados ----
      await tranca(p2);
      A()!.ultimoDano = now() - REGRAS.parado + 100;
      await wait(10);
      check("antes dos 60 s continua fechada", fechada());
      A()!.ultimoDano = now() - REGRAS.parado;
      await wait(10);
      check("válvula: 60 s sem dano abre", !fechada(), A()?.motivo ?? "");
      await wait(30);
      check("não torna a fechar sozinha", !fechada());
      chefe.applyDamage(1, { damagingEntity: p2, cause: "entityAttack" as never });
      let demora = 0; // alguém no vão segura o fechamento por até 5 s
      const quadro = () => `${demora} ticks, p2 ${em(p2.location)} vivo ${living(p2)} livre ${A()?.livres.has(p2.id)}, p ${em(p.location)}, chefe ${em(chefe.location)}, espera ${A()?.esperaDano}, vão ${A()?.vaoDesde}`;
      const logo = await (async () => (await wait(10), fechada() ? "" : quadro()))();
      for (demora = 10; demora < 120 && !fechada(); demora += 5) await wait(5);
      check("voltou a ter dano: fecha", fechada(), `${logo} | ${quadro()}`);

      // ---- chefe preso fora ----
      chefe.teleport(no(25, 0));
      await wait(6);
      A()!.chefeForaDesde = now() - REGRAS.chefeFora;
      await wait(6);
      check("válvula: chefe preso fora abre", !fechada(), A()?.motivo ?? "");
      await leva(p2, no(0, -18));
      check("e quem estava dentro sai", p2.location.z < Z - 13, em(p2.location));
      abreNevoa(siteId, "fim do teste");

      // ---- com a sala de chefe de verdade ----
      const real = "sim_nevoa_sala:0,0";
      registerBossSite({ siteId: real, kind: "capitao_bandido", label: "teste", arena: C, radius: 8 });
      await leva(p2, no(0, -2), 60);
      const R = () => nevoaTeste.arenas.get(real);
      for (let i = 0; i < 20 && !R()?.fechada; i++) await wait(5);
      check("sala de chefe: nasce e fecha", !!R()?.fechada, `${R()?.forma.t}`);
      if (R()) bichos.push(R()!.v.chefe);
      clearStaleSitesNear(C, 20);
      await wait(6);
      check("lugar desfeito: nada trancado", !R() && ![...nevoaTeste.arenas.values()].some((a) => a.dentro.has(p2.id)));
    } finally {
      capTeste.pausa = antes;
      abreNevoa(siteId, "fim do teste");
      clearStaleSitesNear(C, 20);
      for (const e of bichos) if (e.isValid) e.remove();
      for (const p of bonecos) if (p.isValid) (p as unknown as { disconnect(): void }).disconnect();
    }
  });
}

/** as medidas do castelo e do forte conferidas nos blocos construídos */
async function medidas() {
  const d = world.getDimension("overworld");
  const solido = (x: number, y: number, z: number) => !/:air$|grass$|fern|bush|vine|carpet|flower|torch|candle|light_block|^fendas:luz_|snow_layer|mushroom$/.test(d.getBlock({ x, y, z })?.typeId ?? "minecraft:air");
  for (const [tipo, k] of [["forte_bandidos", 0], ["castelo_ruinas", 1]] as const) {
    const onde = { x: TEST_ZONE_X + 3400 + k * 500, y: 90, z: TEST_ZONE_Z + 900 };
    const centro = await forceGenerateStructure(tipo, onde);
    const site = centro && bossSiteNearXZ(centro.x, centro.z, 60);
    const f = site && formaDe(site.siteId);
    if (!centro || !site || !f) {
      check(`${tipo}: construído com medidas de arena`, false);
      continue;
    }
    await withArea(d, "simnevoa_m", { x: centro.x - 30, y: 40, z: centro.z - 30 }, { x: centro.x + 30, y: 200, z: centro.z + 30 }, async () => {
      await wait(20);
      const y = f.chao;
      if (f.t === "caixa") {
        let cheio = 0, total = 0, vao = 0;
        const [x0, x1, z0, z1] = [f.x0 - 1, f.x1, f.z0 - 1, f.z1];
        for (let x = x0; x <= x1; x++)
          for (let z = z0; z <= z1; z++) {
            if (x !== x0 && x !== x1 && z !== z0 && z !== z1) continue;
            total++;
            if (solido(x, y, z) || solido(x, y + 1, z)) cheio++;
            else vao++;
          }
        check("forte: muro em volta da caixa, só o portão aberto", cheio / total >= 0.9 && vao >= 2 && vao <= 8, `${cheio}/${total}, ${vao} abertos`);
      } else {
        let livres = 0, total = 0;
        for (let x = -11; x <= 11; x++)
          for (let z = -11; z <= 11; z++) {
            if (Math.hypot(x, z) > 11) continue;
            total++;
            if (!solido(Math.floor(f.x) + x, y + 1, Math.floor(f.z) + z)) livres++;
          }
        check("castelo: salão livre até o raio 11", livres / total >= 0.95, `${livres}/${total}`);
        const parede = (graus: number) => {
          for (let r = 1; r <= 18; r += 0.5)
            if (solido(Math.floor(f.x + r * Math.cos((graus * Math.PI) / 180)), y + 1, Math.floor(f.z + r * Math.sin((graus * Math.PI) / 180)))) return r;
          return 99;
        };
        const raios = [90, 135, 180, 225, 270, 315].map(parede);
        check("castelo: a parede fica na borda do círculo", raios.every((r) => r >= 11 && r <= 14.5), raios.join(" "));
        check("castelo: saída a leste passa da borda", parede(20) > f.r + 1, String(parede(20)));
      }
    });
    clearStaleSitesNear(centro, 60);
  }
  clearForceSites();
}

async function run() {
  fails = 0;
  log("===== SIM (nevoa) =====");
  await contencao();
  await medidas();
  log(`===== SIM (nevoa) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simnevoa") run().catch((e) => log("===== SIM (nevoa) FALHOU =====", String(e)));
});
