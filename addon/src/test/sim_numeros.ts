/** 0.16.1, peça F: número de dano. Desligado não manda nada, ligado manda só ao dono, o valor bate com a vida
 *  perdida vezes a vida extra, crítico pelas costas sai marcado, contínuo junta e o teto vale.
 *  O desenho em si só o cliente mostra. scriptevent fendas:simnumeros (SÓ no mundo de teste) */
import { BlockVolume, Entity, GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { actNow, lastAct } from "../combat/anim";
import { NUMEROS, TETO, numerosTeste } from "../combat/numeros";
import { getRT } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, health, log, now } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simnumeros]", n, x ? "— " + x : ""));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 400, 180, TEST_ZONE_Z + 2100];
  const gente: Player[] = [];
  const alvos: Entity[] = [];
  log("----- sim números começou -----");
  try {
    await withArea(dim, "simnumeros", { x: X - 20, y: Y - 2, z: Z - 20 }, { x: X + 20, y: Y + 8, z: Z + 20 }, async () => {
      await wait(20);
      const caixa = (y1: number, y2: number, b: string) => dim.fillBlocks(new BlockVolume({ x: X - 10, y: Y + y1, z: Z - 10 }, { x: X + 10, y: Y + y2, z: Z + 10 }), b);
      caixa(0, 5, "minecraft:air");
      caixa(-1, -1, "minecraft:stone");
      caixa(6, 6, "minecraft:stone");
      const meio = { x: X + 0.5, y: Y, z: Z + 0.5 };
      const cria = async (nome: string, dz: number) => {
        const p = spawnSimulatedPlayer({ dimension: dim, x: meio.x, y: Y, z: meio.z + dz }, nome + (system.currentTick % 1000), GameMode.Survival);
        const q = p as unknown as Player;
        gente.push(q);
        await wait(30);
        q.addEffect("resistance", 2000, { amplifier: 4, showParticles: false });
        return q;
      };
      const q = await cria("Num", 2);
      const amigo = await cria("Amigo", 5);

      const tira = () => {
        for (const e of alvos.splice(0)) if (e.isValid) e.remove();
      };
      const novo = (dx = 0, extra = 1) => {
        const e = dim.spawnEntity("minecraft:husk", { x: meio.x + dx, y: Y, z: meio.z });
        e.addTag("fendas_teste");
        e.addEffect("slowness", 600, { amplifier: 250, showParticles: false });
        e.addEffect("weakness", 600, { amplifier: 250, showParticles: false });
        if (extra !== 1) e.setDynamicProperty("fendas:hpmul", extra);
        alvos.push(e);
        return e;
      };
      const alvo = async (extra = 1) => {
        tira();
        await wait(20); // o que estava no ar some
        const e = novo(0, extra);
        await wait(10);
        numerosTeste.enviados.length = 0;
        return e;
      };
      const vida = (e: Entity) => health(e)!.currentValue;
      /** golpe de script, com quem bate na frente (dz > 0, o alvo olha para +Z) ou nas costas */
      const golpe = async (e: Entity, dano: number, dz = 2, gesto = "s_c1", miudo = false) => {
        q.teleport({ x: e.location.x, y: e.location.y, z: e.location.z + dz });
        await wait(2);
        getRT(q).heavyUntil = 0;
        lastAct.set(q.id, gesto);
        actNow.set(q.id, { name: gesto, start: now(), until: now() + 10 });
        e.setRotation({ x: 0, y: 0 });
        const antes = vida(e);
        dealDamage(e, dano, q, "entityAttack", undefined, miudo);
        await wait(1);
        return antes - vida(e);
      };
      const lista = () => JSON.stringify(numerosTeste.enviados.map((n) => [n.valor, n.critico, n.forte]));

      let e = await alvo();
      const tirou0 = await golpe(e, 5);
      await wait(15);
      check("desligado por padrão: nada é mandado", tirou0 > 0 && getData(q).numeroDano === undefined && numerosTeste.enviados.length === 0, lista());

      getData(q).numeroDano = true;
      getData(amigo).numeroDano = true;
      e = await alvo(3);
      const tirou = await golpe(e, 9);
      await wait(3);
      const n = numerosTeste.enviados[0];
      check("ligado: um número, só para quem bateu", numerosTeste.enviados.length === 1 && n.dono === q.id, `${lista()} dono ${n?.dono}`);
      check("o valor é a vida perdida vezes a vida extra", !!n && tirou > 0 && Math.abs(n.valor - Math.max(1, Math.round(tirou * 3))) <= 1, `número ${n?.valor}, perdeu ${tirou.toFixed(2)} x3`);
      check("um algarismo, uma partícula", !!n && n.particulas === String(n.valor).length, `${n?.particulas} para ${n?.valor}`);
      check("de frente e comum: nem crítico nem forte", !!n && !n.critico && !n.forte, lista());
      check("nasce ao lado do alvo", !!n && Math.abs(n.pos.x - e.location.x) > 0.5, `dx ${(n?.pos.x - e.location.x).toFixed(2)}`);

      e = await alvo();
      await golpe(e, 5, -2);
      await wait(3);
      check("pelas costas sai crítico", numerosTeste.enviados[0]?.critico === true, lista());

      e = await alvo();
      await golpe(e, 5, 2, "s_fin");
      await wait(3);
      check("golpe final sai forte", numerosTeste.enviados[0]?.forte === true, lista());

      e = await alvo();
      await golpe(e, 0.2);
      await wait(3);
      check("o mínimo é 1", numerosTeste.enviados[0]?.valor === 1, lista());

      // contínuo: três pulsos em menos de 10 ticks viram um número só
      e = await alvo(2);
      q.teleport({ x: e.location.x, y: e.location.y, z: e.location.z + 2 });
      await wait(2);
      const antes = vida(e);
      for (const d of [2, 3, 4]) {
        dealDamage(e, d, q, "magic", "arcano", true);
        await wait(2);
      }
      check("contínuo ainda não mostrou antes de fechar os 10 ticks", numerosTeste.enviados.length === 0, lista());
      await wait(15);
      const soma = numerosTeste.enviados.reduce((a, x) => a + x.valor, 0);
      check("contínuo junta em um número", numerosTeste.enviados.length === 1 && Math.abs(soma - (antes - vida(e)) * 2) <= 1.5, `${lista()}, perdeu ${(antes - vida(e)).toFixed(2)} x2`);

      // teto: muitos alvos de uma vez
      tira();
      await wait(20);
      const muitos = Array.from({ length: TETO + 4 }, (_, i) => novo((i % 6) - 3));
      await wait(10);
      numerosTeste.enviados.length = 0;
      for (const m of muitos) dealDamage(m, 4, q, "entityAttack");
      await wait(3);
      const logo = numerosTeste.enviados.length;
      await wait(40);
      const tempos = numerosTeste.enviados.map((x) => x.t);
      const pico = Math.max(0, ...tempos.map((t) => tempos.filter((u) => u <= t && t - u < 15).length));
      check("o teto de números no ar vale e nada se perde", logo === TETO && pico <= TETO && numerosTeste.enviados.length === muitos.length, `logo ${logo}, pico ${pico}, total ${numerosTeste.enviados.length}`);

      NUMEROS.ligado = false;
      try {
        e = await alvo();
        await golpe(e, 5);
        await wait(15);
        check("chave geral desligada: nada", numerosTeste.enviados.length === 0, lista());
      } finally {
        NUMEROS.ligado = true;
      }
    });
  } catch (e) {
    fails++;
    log("ERRO [simnumeros]", String(e), (e as Error).stack ?? "");
  }
  NUMEROS.ligado = true;
  for (const e of alvos) if (e.isValid) e.remove();
  for (const p of gente)
    try {
      (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
  log(`===== SIM (numeros) ${fails ? "FALHOU" : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simnumeros") void run();
});
