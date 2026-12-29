/** 0.16.1, peça E: o corpo cede. Lado certo nos quatro casos, forte e leve, chefe marcado, cambaleio não é
 *  cortado, desligado volta ao recuo de antes, e vida e posição do alvo saem iguais. O corpo em si só o cliente mostra.
 *  scriptevent fendas:simcede (SÓ no mundo de teste) */
import { BlockVolume, Entity, GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { actNow, lastAct } from "../combat/anim";
import { CEDE, cedeTeste, ladoDoGolpe } from "../combat/cede";
import { react, reactTeste } from "../combat/reactions";
import { getRT } from "../combat/state";
import { dealDamage, health, log, now } from "../core/util";
import { withArea } from "../realm/arquipelago";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simcede]", n, x ? "— " + x : ""));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 400, 180, TEST_ZONE_Z + 2000];
  const gente: Player[] = [];
  const alvos: Entity[] = [];
  log("----- sim cede começou -----");
  try {
    await withArea(dim, "simcede", { x: X - 20, y: Y - 2, z: Z - 20 }, { x: X + 20, y: Y + 8, z: Z + 20 }, async () => {
      await wait(20);
      const caixa = (y1: number, y2: number, b: string) => dim.fillBlocks(new BlockVolume({ x: X - 10, y: Y + y1, z: Z - 10 }, { x: X + 10, y: Y + y2, z: Z + 10 }), b);
      caixa(0, 5, "minecraft:air");
      caixa(-1, -1, "minecraft:stone");
      caixa(6, 6, "minecraft:stone"); // teto: o alvo morto-vivo não pega fogo sozinho
      const meio = { x: X + 0.5, y: Y, z: Z + 0.5 };
      const p = spawnSimulatedPlayer({ dimension: dim, x: meio.x, y: Y, z: meio.z - 3 }, "Cede" + (system.currentTick % 1000), GameMode.Survival);
      const q = p as unknown as Player;
      gente.push(q);
      await wait(30);
      q.addEffect("resistance", 2000, { amplifier: 4, showParticles: false });

      const alvo = async (tipo = "minecraft:husk") => {
        for (const e of alvos.splice(0)) if (e.isValid) e.remove();
        const e = dim.spawnEntity(tipo as any, meio);
        e.addTag("fendas_teste");
        for (const k of ["head", "chest", "legs", "feet"]) e.runCommand(`replaceitem entity @s slot.armor.${k} 0 air`); // husk às vezes nasce de armadura, e o dano muda
        e.addEffect("slowness", 600, { amplifier: 250, showParticles: false });
        e.addEffect("weakness", 600, { amplifier: 250, showParticles: false });
        alvos.push(e);
        await wait(10);
        return e;
      };
      const limpa = () => {
        cedeTeste.pedidos.length = 0;
        reactTeste.tocadas.length = 0;
      };
      /** um golpe de script, com quem bate em (dx, dz) do alvo, que olha para +Z (a direita dele é -X) */
      const golpe = async (e: Entity, dx: number, dz: number, gesto = "", causa = "entityAttack", miudo = false) => {
        health(e)!.setCurrentValue(health(e)!.effectiveMax);
        e.clearVelocity();
        q.teleport({ x: e.location.x + dx, y: e.location.y, z: e.location.z + dz }, { rotation: { x: 0, y: (Math.atan2(dx, -dz) * 180) / Math.PI } });
        await wait(3);
        getRT(q).heavyUntil = 0;
        if (gesto) {
          lastAct.set(q.id, gesto);
          actNow.set(q.id, { name: gesto, start: now(), until: now() + 10 });
        } else {
          lastAct.delete(q.id);
          actNow.delete(q.id);
        }
        e.setRotation({ x: 0, y: 0 });
        limpa();
        dealDamage(e, 5, q, causa, undefined, miudo);
        await wait(2);
        const r = cedeTeste.pedidos[0];
        await wait(20);
        return { r, n: reactTeste.tocadas.length };
      };
      const diz = (x: { r?: { lado: string; forte: boolean; clipe: string }; n: number }) => (x.r ? `${x.r.lado} ${x.r.forte ? "forte" : "leve"} (${x.r.clipe}), recuo antigo ${x.n}` : `nada, recuo antigo ${x.n}`);

      for (const [nome, dx, dz, lado] of [["de frente", 0, 2, "frente"], ["pela direita", -2, 0, "dir"], ["pela esquerda", 2, 0, "esq"], ["por trás", 0, -2, "tras"]] as const) {
        const x = await golpe(await alvo(), dx, dz);
        check(`golpe ${nome}`, x.r?.lado === lado && !x.r.forte && x.n === 0 && x.r.clipe === `animation.fendas.cede.minecraft.husk.${lado}_leve`, diz(x));
      }
      const cima = await golpe(await alvo(), 0, 2, "m_fin");
      check("golpe de cima (maça no final) vem de cima e é forte", cima.r?.lado === "cima" && cima.r.forte, diz(cima));
      const corte = await golpe(await alvo(), 0, 2, "s_c1");
      check("corte da direita de quem bate chega pela esquerda do alvo", corte.r?.lado === "esq" && !corte.r.forte, diz(corte));
      const volta = await golpe(await alvo(), 0, 2, "s_c2");
      check("o corte de volta chega pela direita", volta.r?.lado === "dir", diz(volta));
      check("golpe de cima por quem está mais alto", ladoDoGolpe(meio, 0, { x: meio.x, y: Y + 3, z: meio.z + 1 }, 180) === "cima");
      const pesado = await golpe(await alvo(), 0, 2, "a_heavy");
      check("pesado é forte", !!pesado.r?.forte, diz(pesado));
      const tecnica = await golpe(await alvo(), 0, 2, "arte_lua");
      check("técnica é forte", !!tecnica.r?.forte, diz(tecnica));

      const fendas = await golpe(await alvo("fendas:bandido_raso"), 0, 2);
      check("inimigo do Fendas usa o clipe dele", fendas.r?.clipe === "animation.fendas.cede.fendas.bandido_raso.frente_leve" && !fendas.r.chefe, diz(fendas));
      const chefe = await golpe(await alvo("fendas:capitao_bandido"), 0, 2);
      check("chefe é marcado como reduzido e usa o clipe dele", !!chefe.r?.chefe && chefe.r.clipe.includes("capitao_bandido"), diz(chefe));

      const continuo = await golpe(await alvo(), 0, 2, "", "magic", true);
      check("dano contínuo não faz ceder nem recuar", !continuo.r && continuo.n === 0, diz(continuo));

      const s = await alvo();
      limpa();
      react(s, "stagger");
      health(s)!.setCurrentValue(health(s)!.effectiveMax);
      dealDamage(s, 5, q, "entityAttack");
      await wait(5);
      check("cambaleando, nada corta o cambaleio", cedeTeste.pedidos.length === 0 && reactTeste.tocadas.map((x) => x.kind).join() === "stagger", `cede ${cedeTeste.pedidos.length}, recuos ${reactTeste.tocadas.map((x) => x.kind).join()}`);

      // vida e lugar do alvo, ligado e desligado
      const mede = async () => {
        const e = await alvo();
        const antes = { ...e.location };
        const vida = health(e)!.currentValue;
        const x = await golpe(e, 0, 2);
        health(e)!.setCurrentValue(vida);
        limpa();
        dealDamage(e, 5, q, "entityAttack");
        await wait(2);
        const tirou = vida - health(e)!.currentValue;
        await wait(15);
        const d = Math.hypot(e.location.x - antes.x, e.location.z - antes.z);
        return { tirou, d, cedeu: cedeTeste.pedidos.length, recuou: reactTeste.tocadas.length, x };
      };
      const ligado = await mede();
      CEDE.ligado = false;
      let desligado: Awaited<ReturnType<typeof mede>>;
      try {
        desligado = await mede();
      } finally {
        CEDE.ligado = true;
      }
      check("desligado volta ao recuo de antes", desligado.cedeu === 0 && desligado.recuou === 1, `cede ${desligado.cedeu}, recuo ${desligado.recuou}`);
      check("dano igual ligado e desligado", ligado.tirou > 0 && Math.abs(ligado.tirou - desligado.tirou) < 0.01, `${ligado.tirou} e ${desligado.tirou}`);
      check("lugar do alvo igual ligado e desligado", Math.abs(ligado.d - desligado.d) < 0.4, `${ligado.d.toFixed(2)} e ${desligado.d.toFixed(2)}`);
    });
  } catch (e) {
    fails++;
    log("ERRO [simcede]", String(e), (e as Error).stack ?? "");
  }
  CEDE.ligado = true;
  for (const e of alvos) if (e.isValid) e.remove();
  for (const p of gente)
    try {
      (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
  log(`===== SIM (cede) ${fails ? "FALHOU" : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcede") void run();
});
