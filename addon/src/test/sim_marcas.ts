/**
 * Corte no cenário (combat/marcas.ts) numa plataforma própria: onde a marca nasce, o que não marca, o limite, o bloco
 * quebrado, o tempo, o interruptor e o caminho do golpe de verdade (clique agachado). scriptevent fendas:simmarcas
 */
import { EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { lastAct } from "../combat/anim";
import { MARCAS, NO_TOTAL, POR_JOGADOR, VIDA, agendaMarca, limpaMarcas, listaMarcas, riscaGolpe } from "../combat/marcas";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { log } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simmarcas]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 2600, 210, TEST_ZONE_Z + 2600];
  let s: ReturnType<typeof spawnSimulatedPlayer> | undefined;
  log("----- sim marcas começou -----");
  try {
    await withArea(dim, "simmarcas", { x: X - 10, y: Y - 3, z: Z - 10 }, { x: X + 10, y: Y + 6, z: Z + 10 }, async () => {
      await wait(20);
      const bloco = (x: number, y: number, z: number, id: string) => dim.getBlock({ x: X + x, y: Y + y, z: Z + z })?.setType(id);
      const palco = () => {
        for (let x = -8; x <= 8; x++)
          for (let z = -8; z <= 8; z++) {
            bloco(x, -1, z, "minecraft:stone");
            for (let y = 0; y <= 5; y++) bloco(x, y, z, "minecraft:air");
          }
      };
      /** tudo o que há em volta, fora os clarões de luz do próprio golpe */
      const retrato = () => {
        const r: string[] = [];
        for (let x = -8; x <= 8; x++)
          for (let y = -2; y <= 5; y++)
            for (let z = -8; z <= 8; z++) {
              const id = dim.getBlock({ x: X + x, y: Y + y, z: Z + z })?.typeId ?? "?";
              r.push(/light_block|fendas:luz_/.test(id) ? "minecraft:air" : id);
            }
        return r.join();
      };
      palco();
      s = spawnSimulatedPlayer({ dimension: dim, x: X + 0.5, y: Y, z: Z + 0.5 }, "Pedreiro" + (system.currentTick % 1000), GameMode.Survival);
      const q = s as unknown as Player;
      await wait(20);
      setClass(q, "paladino");
      q.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_sword", 1));
      /** em pé no ponto, olhando para +z */
      const posta = async (x = 0, y = 0, z = 0) => {
        q.teleport({ x: X + 0.5 + x, y: Y + y, z: Z + 0.5 + z }, { rotation: { x: 0, y: 0 } });
        s!.lookAtLocation({ x: X + 0.5 + x, y: Y + y + 1.6, z: Z + 9 });
        await wait(8);
      };
      const efeitos = () => dim.getEntities({ location: { x: X, y: Y, z: Z }, maxDistance: 40 }).filter((e) => e.typeId.startsWith("fendas:vfx_marca_"));
      const zera = async () => {
        limpaMarcas();
        await wait(3);
      };

      await posta();
      const antes = retrato();
      // ---- chão ----
      await zera();
      let m = riscaGolpe(q, "s_heavy");
      await wait(2);
      check("golpe forte perto do chão deixa marca", !!m && listaMarcas().length === 1 && efeitos().length === 1, `${listaMarcas().length} marca(s), ${efeitos().length} efeito(s)`);
      let e = m?.ent;
      check("a marca está encostada na face de cima", !!m && m.normal.y === 1 && Math.abs(m.pos.y - Y) < 0.001 && !!e?.isValid && e.location.y > Y && e.location.y < Y + 0.06, m ? `pos ${m.pos.y - Y} efeito ${e?.location.y ?? 0}` : "sem marca");
      await wait(12);
      check("a marca quente dá lugar à fria, sem sobrar as duas", !!m?.ent?.isValid && !m.ent.typeId.endsWith("_q") && efeitos().length === 1, `${m?.ent?.isValid ? m.ent.typeId : "?"}, ${efeitos().length}`);
      // ---- parede ----
      await zera();
      for (let x = -4; x <= 4; x++) for (let y = 0; y <= 4; y++) bloco(x, y, 2, "minecraft:stone");
      await posta();
      m = riscaGolpe(q, "s_heavy");
      await wait(2);
      e = m?.ent;
      check("perto da parede marca a parede, virada para fora", !!m && m.normal.z === -1 && Math.abs(m.pos.z - (Z + 2)) < 0.001 && !!e?.isValid && e.location.z < Z + 2 && e.location.z > Z + 1.9, m ? `normal ${JSON.stringify(m.normal)} z ${m.pos.z - Z} y ${(m.pos.y - Y).toFixed(2)}` : "sem marca");
      check("na parede o efeito fica em pé", e?.getProperty("fendas:inclina") === -90, String(e?.isValid ? e.getProperty("fendas:inclina") : "?"));
      palco();
      // ---- o que não marca ----
      await zera();
      await posta();
      for (const a of ["s_c1", "s_c2", "s_c3", "s_run"]) agendaMarca(q, a);
      await wait(14);
      check("golpe comum não marca", listaMarcas().length === 0, String(listaMarcas().length));
      await posta(0, 40, 0);
      const noAr = riscaGolpe(q, "s_heavy");
      check("no ar não marca", !noAr && listaMarcas().length === 0, noAr ? JSON.stringify(noAr.pos) : "");
      await posta();
      // ---- limite ----
      await zera();
      const feitas = [];
      for (const x of [-4.5, -1.5, 1.5, 4.5]) {
        await posta(x, 0, -3);
        feitas.push(riscaGolpe(q, "s_heavy"));
      }
      await wait(3);
      const vivas = listaMarcas();
      check("a quarta marca tira a mais velha", feitas.every(Boolean) && vivas.length === POR_JOGADOR && !vivas.includes(feitas[0]!) && vivas[2] === feitas[3] && efeitos().length === POR_JOGADOR, `feitas ${feitas.filter(Boolean).length}, vivas ${vivas.length}, efeitos ${efeitos().length}, teto ${NO_TOTAL}`);
      check("os blocos em volta continuam idênticos", retrato() === antes);
      // ---- bloco quebrado ----
      await zera();
      await posta();
      m = riscaGolpe(q, "s_heavy");
      if (m) dim.getBlock(m.apoios[0].p)?.setType("minecraft:air");
      await wait(8);
      check("quebrar o bloco de apoio tira a marca", !!m && listaMarcas().length === 0 && efeitos().length === 0, `${listaMarcas().length} marca(s), ${efeitos().length} efeito(s)`);
      palco();
      // ---- tempo ----
      await zera();
      await posta();
      m = riscaGolpe(q, "s_heavy");
      await wait(VIDA + 6);
      check("depois do tempo não sobra nenhuma", !!m && listaMarcas().length === 0 && efeitos().length === 0, `${listaMarcas().length} marca(s), ${efeitos().length} efeito(s)`);
      // ---- o golpe de verdade: agachado + clique ----
      const golpe = async (agachado: boolean) => {
        await zera();
        await posta();
        const r = getRT(q);
        r.st = maxSt(getData(q));
        Object.assign(r, { dodgeStartTick: -9999, correuEm: -9999, carga: 0, comboStep: 0, exhaustedUntil: 0, weakUntil: 0, livreEm: 0, fila: undefined });
        s!.isSneaking = agachado;
        await wait(2);
        s!.attack();
        let nascidas = 0;
        for (let i = 0; i < 24; i++) {
          await wait(1);
          nascidas = Math.max(nascidas, listaMarcas().length);
        }
        s!.isSneaking = false;
        return { nascidas, act: lastAct.get(q.id) ?? "" };
      };
      const forte = await golpe(true);
      check("o golpe pesado de verdade marca no impacto", forte.nascidas === 1 && /_(heavy|charged)$/.test(forte.act), JSON.stringify(forte));
      const leve = await golpe(false);
      check("o golpe leve de verdade não marca", leve.nascidas === 0 && leve.act === "s_c1", JSON.stringify(leve));
      // ---- desligado ----
      MARCAS.ligado = false;
      const desligado = await golpe(true);
      const direto = riscaGolpe(q, "s_heavy");
      check("desligado não faz nada", !direto && desligado.nascidas === 0 && efeitos().length === 0, JSON.stringify(desligado));
      MARCAS.ligado = true;
      await wait(20);
      check("no fim os blocos seguem idênticos", retrato() === antes);
    });
  } catch (e) {
    fails++;
    log("FALHA [simmarcas] erro", String(e), (e as Error).stack ?? "");
  } finally {
    MARCAS.ligado = true;
    limpaMarcas();
    try {
      s?.disconnect();
    } catch {}
  }
  log(`===== SIM (marcas) ${fails ? "FALHOU" : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simmarcas") void run();
});
