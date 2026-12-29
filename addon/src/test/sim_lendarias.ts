/** Foices lendárias (0.16.4): Última Colheita e Três Badaladas, batida por batida, tick a tick. scriptevent fendas:simlendarias */
import { Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { SimulatedPlayer, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { capTeste } from "../boss/capitao";
import { BADALADAS, COLHEITA, lendariaTeste } from "../classes/foice_lendarias";
import { abilitiesFor, selectedFor } from "../classes/abilities";
import { lastAct } from "../combat/anim";
import { getRT, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { distXZ, health, log } from "../core/util";
import { tryTech } from "../main";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const COLHE = "fendas:colheita_estrelas";
const SINO = "fendas:ultimo_sineiro";

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simlendarias]", n, x));
  const dim = world.getDimension("overworld");
  const [X, Y, Z] = [TEST_ZONE_X + 2100, 220, TEST_ZONE_Z + 500];
  const bonecos: SimulatedPlayer[] = [];
  let parar = () => {};
  capTeste.pausa = true; // o Capitão aqui é só o chefe que não pode sair do lugar
  try {
    await withArea(dim, "simlendarias", { x: X - 18, y: Y - 2, z: Z - 18 }, { x: X + 18, y: Y + 12, z: Z + 18 }, async () => {
      await wait(20);
      const pronto = () =>
        [[-16, -16], [-16, 16], [16, -16], [16, 16], [0, 0]].every(([x, z]) => {
          try {
            return !!dim.getBlock({ x: X + x, y: Y - 1, z: Z + z });
          } catch {
            return false;
          }
        });
      for (let i = 0; i < 60 && !pronto(); i++) await wait(10);
      check("terreno carregado", pronto());
      for (let x = -16; x <= 16; x++) for (let z = -16; z <= 16; z++) dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })?.setType("minecraft:stone");

      // o jogador fica em casa olhando para +z; os alvos são medidos a partir dele
      const casa = { x: X + 0.5, y: Y, z: Z - 5.5 };
      const novo = async (nome: string) => {
        const s = spawnSimulatedPlayer({ dimension: dim, ...casa }, nome + (system.currentTick % 1000), GameMode.Survival);
        bonecos.push(s);
        const p = s as unknown as Player;
        await wait(20);
        setClass(p, "guerreiro");
        const d = getData(p);
        for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = 20;
        return s;
      };
      const s = await novo("Ceifeiro");
      let p = s as unknown as Player;

      /** cada vida que alguém perdeu, com o tick */
      const quedas: { id: string; t: number; d: number }[] = [];
      const ouve = world.afterEvents.entityHurt.subscribe((ev) => void quedas.push({ id: ev.hurtEntity.id, t: system.currentTick, d: ev.damage }));
      const varre = system.runInterval(() => {
        for (const e of dim.getEntities({ families: ["monster"], location: casa, maxDistance: 60 })) if (!e.hasTag("fendas_teste")) e.remove();
      }, 4);
      parar = () => {
        system.clearRun(varre);
        world.afterEvents.entityHurt.unsubscribe(ouve);
      };
      const limpa = () => {
        for (const e of dim.getEntities({ tags: ["fendas_teste"], location: casa, maxDistance: 60 })) e.remove();
      };
      const parado = (e: Entity) => {
        e.addEffect("slowness", 4000, { amplifier: 10, showParticles: false });
        e.addEffect("weakness", 4000, { amplifier: 10, showParticles: false });
      };
      const cria = (x: number, z: number, kind = "sentinela") => {
        const e = spawnMob(dim, kind, { x: casa.x + x, y: Y, z: casa.z + z }, { tag: "fendas_teste", ...(kind === "sentinela" ? { hpmul: 25 } : {}) })!;
        parado(e);
        return e;
      };
      const efeitos = () => dim.getEntities({ families: ["fendas_vfx"], location: casa, maxDistance: 60 });
      const estrelas = () => efeitos().filter((e) => e.typeId === "fendas:vfx_fl_estrela").length;
      const anda = () => !p.getDynamicProperty("fendas:fl_preso");

      /** jogador em casa com a arma, alvos nos lugares pedidos, tudo zerado */
      const monta = async (arma: string, onde: [number, number][], kind = "sentinela") => {
        limpa();
        await wait(20); // o que sobrou da técnica anterior some antes da próxima
        p.addEffect("resistance", 4000, { amplifier: 4, showParticles: false });
        p.selectedSlotIndex = 0;
        p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack(arma, 1));
        p.teleport(casa);
        await wait(3);
        const L = onde.map(([x, z]) => cria(x, z, kind));
        await wait(8);
        (bonecos.find((b) => b.id === p.id) ?? s).lookAtLocation({ x: casa.x, y: Y + 1.5, z: casa.z + 8 });
        await wait(8);
        onde.forEach(([x, z], i) => L[i].teleport({ x: casa.x + x, y: Y, z: casa.z + z }, { facingLocation: casa }));
        await wait(2);
        const r = getRT(p);
        r.cd.clear();
        Object.assign(r, { st: maxSt(getData(p)), exhaustedUntil: 0, livreEm: 0, dodgeUntil: 0 });
        health(p)!.resetToMaxValue();
        quedas.length = 0;
        lendariaTeste.batidas.length = 0;
        lendariaTeste.fins.length = 0;
        return L;
      };
      /** botão direito; devolve o tick em que a técnica começou */
      const usa = () => {
        const t = system.currentTick;
        return { t, ok: tryTech(p) };
      };
      const de = (e: Entity, t0: number) => quedas.filter((q) => q.id === e.id).map((q) => ({ t: q.t - t0, d: q.d }));
      const fmt = (v: { t: number; d: number }[]) => v.map((q) => `${q.d.toFixed(2)}@${q.t}`).join(" ");
      const perto = (a: number, b: number, folga = 0.06) => Math.abs(a - b) <= Math.abs(b) * folga;
      const perto_de = (t: number, alvo: number) => Math.abs(t - alvo) <= 2;
      const C = COLHEITA, B = BADALADAS;

      // ======================= Última Colheita =======================
      {
        const [a] = await monta(COLHE, [[0, 3]]);
        check("colheita: vem selecionada na arma", selectedFor(p)?.id === "ultima_colheita", abilitiesFor(p).map((x) => x.id).join());
        const st0 = getRT(p).st;
        const u = usa();
        check("colheita: o botão direito dispara", u.ok);
        await wait(C.ceifa + 6);
        check("colheita: estrela presa e acima da cabeça", estrelas() === 1 && efeitos().some((e) => e.typeId === "fendas:vfx_fl_estrela" && e.location.y > a.location.y + 1.9), String(estrelas()));
        check("colheita: gasta stamina e entra em recarga", getRT(p).st < st0 && (getRT(p).cd.get("ultima_colheita") ?? 0) > system.currentTick);
        check("colheita: animação", lastAct.get(p.id) === "fc_colheita", lastAct.get(p.id));
        await wait(C.fim);
        const q = de(a, u.t);
        check("colheita: um só alvo leva duas batidas, na ceifa e na chegada", q.length === 2 && perto_de(q[0].t, C.ceifa) && perto_de(q[1].t, C.puxa + C.voo), fmt(q));
        check("colheita: a estrela própria vale 0,55 contra 0,45 da ceifa", q.length === 2 && perto(q[1].d / q[0].d, C.propria / C.corte), fmt(q));
        check("colheita: nada sobra no mundo", efeitos().length === 0 && lendariaTeste.usos.size === 0, String(efeitos().length));
        check("colheita: o dono não se fere", !quedas.some((x) => x.id === p.id));
        const it = p.getComponent("minecraft:equippable")!.getEquipment(EquipmentSlot.Mainhand);
        check("colheita: item intacto", it?.typeId === COLHE && (it.getComponent("minecraft:durability")?.damage ?? 0) === 0);
      }
      // ---- três alvos: dois em fila e um de lado ----
      {
        const [a, b, c] = await monta(COLHE, [[0, 2.2], [0, 4.6], [-3.5, 1.5]]);
        const u = usa();
        await wait(C.fim + 10);
        const [qa, qb, qc] = [a, b, c].map((e) => de(e, u.t));
        check("colheita: três alvos, duas batidas cada", [qa, qb, qc].every((q) => q.length === 2), [qa, qb, qc].map(fmt).join(" | "));
        // a estrela do fundo passa pela da frente: a da frente chega ao teto, a do fundo só leva a própria
        check("colheita: quem está no caminho leva mais, até o teto", qa.length === 2 && perto(qa[1].d / qa[0].d, C.teto / C.corte), fmt(qa));
        check("colheita: fora do caminho leva só a própria", qb.length === 2 && perto(qb[1].d / qb[0].d, C.propria / C.corte), fmt(qb));
        check("colheita: cada estrela fere cada um uma vez", lendariaTeste.batidas.filter((x) => x.alvo === a.id && x.tipo === "volta").map((x) => x.n).join() === "2", lendariaTeste.batidas.filter((x) => x.tipo === "volta").map((x) => x.n).join());
      }
      // ---- quem entra no caminho depois da ceifa ----
      {
        const [a] = await monta(COLHE, [[0, 4.5]]);
        const u = usa();
        await wait(C.ceifa + 6);
        const b = cria(0, 2.2);
        await wait(C.fim);
        const qa = de(a, u.t), qb = de(b, u.t);
        check("colheita: quem entra no caminho é ferido uma vez, sem estrela", qb.length === 1 && perto_de(qb[0].t, C.puxa + C.voo) && qa.length === 2 && perto(qb[0].d / qa[0].d, C.alheia / C.corte), fmt(qb));
      }
      // ---- teto de estrelas ----
      {
        const L = await monta(COLHE, [[-3, 1.5], [-2, 2.5], [-1, 3], [0, 2], [0, 4], [1, 3], [2, 2.5], [3, 1.5], [-2, 4], [2, 4]]);
        const u = usa();
        await wait(C.ceifa + 4);
        check("colheita: no máximo oito estrelas", estrelas() === C.estrelas, String(estrelas()));
        await wait(C.fim + 10);
        const q = L.map((e) => de(e, u.t));
        check("colheita: os dez levam a ceifa", q.every((x) => x.length >= 1), q.map((x) => x.length).join(""));
        check("colheita: teto de dano por alvo (ceifa + volta)", q.every((x) => x.length <= 2 && (x.length < 2 || x[1].d / x[0].d <= (C.teto / C.corte) * 1.06)), q.map((x) => (x.length === 2 ? (x[1].d / x[0].d).toFixed(2) : "-")).join(" "));
        check("colheita: nada sobra depois de oito", efeitos().length === 0, String(efeitos().length));
      }
      // ---- a estrela some com quem a carrega ----
      {
        const [a, b] = await monta(COLHE, [[-1.5, 3], [2, 3]]);
        const u = usa();
        await wait(C.ceifa + 4);
        const antes = estrelas();
        a.kill();
        await wait(6);
        check("colheita: a estrela morre com o dono dela", antes === 2 && estrelas() === 1, `${antes} > ${estrelas()}`);
        b.remove();
        await wait(6);
        check("colheita: a estrela some com quem sai", estrelas() === 0, String(estrelas()));
        await wait(C.fim);
        check("colheita: sem estrelas, não há volta", !lendariaTeste.batidas.some((x) => x.tipo === "volta") && efeitos().length === 0 && lendariaTeste.usos.size === 0, `${u.t}`);
      }
      // ---- trocar de arma no meio ----
      {
        const [a] = await monta(COLHE, [[0, 3]]);
        const u = usa();
        await wait(C.ceifa + 6);
        p.selectedSlotIndex = 1;
        await wait(3);
        check("colheita: trocar de arma apaga a estrela", estrelas() === 0 && lendariaTeste.usos.size === 0 && lendariaTeste.fins.includes("ultima_colheita:trocou"), lendariaTeste.fins.join());
        await wait(C.fim);
        check("colheita: depois de trocar, nada mais fere", de(a, u.t).length === 1, fmt(de(a, u.t)));
      }
      // ---- chefe parado ----
      {
        const [chefe] = await monta(COLHE, [[0, 3.2]], "capitao_bandido");
        const de0 = { ...chefe.location };
        const u = usa();
        let longe = 0;
        for (let i = 0; i < C.fim; i++) {
          await wait(1);
          if (chefe.isValid) longe = Math.max(longe, distXZ(chefe.location, de0));
        }
        check("colheita: chefe não sai do lugar", de(chefe, u.t).length === 2 && longe < 0.35, `${longe.toFixed(2)} ${fmt(de(chefe, u.t))}`);
      }

      // ======================= Três Badaladas =======================
      {
        const [a, b, c, fora] = await monta(SINO, [[0, 2], [4, 0], [0, -5.5], [0, 7]]);
        check("badaladas: vem selecionada na arma", selectedFor(p)?.id === "tres_badaladas", abilitiesFor(p).map((x) => x.id).join());
        const u = usa();
        check("badaladas: o botão direito dispara", u.ok);
        await wait(4);
        check("badaladas: fica parado", !anda());
        check("badaladas: animação", lastAct.get(p.id) === "fc_badaladas", lastAct.get(p.id));
        await wait(B.fim + 22); // o último efeito nasce na terceira batida e ainda dura um pouco
        const [qa, qb, qc] = [a, b, c].map((e) => de(e, u.t));
        const nas = (q: { t: number }[], quais: number[]) => q.length === quais.length && q.every((x, i) => x.t >= B.batidas[quais[i]] - 1 && x.t <= B.batidas[quais[i]] + B.onda + 1);
        check("badaladas: a 2 blocos, as três batidas", nas(qa, [0, 1, 2]), fmt(qa));
        check("badaladas: a 4 blocos, da segunda em diante", nas(qb, [1, 2]), fmt(qb));
        check("badaladas: a 5,5 blocos (atrás), só a terceira", nas(qc, [2]), fmt(qc));
        check("badaladas: a 7 blocos, nada", de(fora, u.t).length === 0, fmt(de(fora, u.t)));
        check("badaladas: cada uma mais forte que a anterior", qa.length === 3 && perto(qa[1].d / qa[0].d, B.dano[1] / B.dano[0]) && perto(qa[2].d / qa[0].d, B.dano[2] / B.dano[0]), fmt(qa));
        check("badaladas: depois se anda de novo", anda());
        check("badaladas: nada sobra no mundo", efeitos().length === 0 && lendariaTeste.usos.size === 0, String(efeitos().length));
        const it = p.getComponent("minecraft:equippable")!.getEquipment(EquipmentSlot.Mainhand);
        check("badaladas: item intacto", it?.typeId === SINO && (it.getComponent("minecraft:durability")?.damage ?? 0) === 0);
      }
      // ---- golpe no meio interrompe; fogo não ----
      {
        const [a] = await monta(SINO, [[0, 2]]);
        const u = usa();
        await wait(B.batidas[0] + 2);
        p.removeEffect("resistance");
        await wait(1);
        p.applyDamage(2, { cause: "fireTick" as never });
        await wait(2);
        check("badaladas: queimadura não interrompe", lendariaTeste.usos.size === 1);
        const bicho = cria(8, 0);
        await wait(4); // o golpe é maior que a queimadura, então o jogo não o engole; e a segunda badalada ainda não veio
        p.applyDamage(3, { cause: "entityAttack" as never, damagingEntity: bicho });
        await wait(2);
        check("badaladas: levar um golpe racha o sino", lendariaTeste.usos.size === 0 && lendariaTeste.fins.includes("tres_badaladas:golpe") && efeitos().some((e) => e.typeId === "fendas:vfx_fl_racha"), lendariaTeste.fins.join());
        check("badaladas: interrompida, volta a andar", anda());
        check("badaladas: a recarga continua valendo", (getRT(p).cd.get("tres_badaladas") ?? 0) > system.currentTick + 300);
        await wait(B.fim);
        check("badaladas: o resto se perde", de(a, u.t).length === 1, fmt(de(a, u.t)));
        check("badaladas: nada sobra depois de interromper", efeitos().length === 0, String(efeitos().length));
      }
      // ---- trocar de arma e chefe parado ----
      {
        await monta(SINO, [[0, 2]]);
        usa();
        await wait(6);
        p.selectedSlotIndex = 1;
        await wait(3);
        check("badaladas: trocar de arma solta o jogador", anda() && lendariaTeste.usos.size === 0, lendariaTeste.fins.join());
        const [chefe] = await monta(SINO, [[0, 3.2]], "capitao_bandido");
        const de0 = { ...chefe.location };
        const u = usa();
        let longe = 0;
        for (let i = 0; i < B.fim; i++) {
          await wait(1);
          if (chefe.isValid) longe = Math.max(longe, distXZ(chefe.location, de0));
        }
        check("badaladas: chefe não sai do lugar", de(chefe, u.t).length >= 2 && longe < 0.35, `${longe.toFixed(2)} ${fmt(de(chefe, u.t))}`);
      }
      // ---- morrer e sair no meio ----
      for (const [como, arma] of [["morrer", COLHE], ["morrer", SINO], ["sair", COLHE], ["sair", SINO]] as const) {
        const outro = await novo(como === "morrer" ? "Coroinha" : "Parceiro");
        p = outro as unknown as Player;
        const [a] = await monta(arma, [[0, 3]]);
        const id = p.id;
        usa();
        await wait(arma === COLHE ? C.ceifa + 4 : 6);
        if (como === "morrer") p.kill();
        else outro.disconnect();
        await wait(6);
        check(`${arma === COLHE ? "colheita" : "badaladas"}: ${como} no meio não deixa nada`, !lendariaTeste.usos.has(id) && estrelas() === 0, lendariaTeste.fins.join());
        await wait(C.fim);
        check(`${arma === COLHE ? "colheita" : "badaladas"}: depois de ${como}, nada mais fere`, de(a, 0).length <= 1 && efeitos().length === 0, `${de(a, 0).length}`);
        if (como === "morrer") {
          await wait(20);
          outro.respawn();
          await wait(20);
          check(`${arma === COLHE ? "colheita" : "badaladas"}: renasce podendo andar`, !outro.getDynamicProperty("fendas:fl_preso"));
          outro.disconnect();
        }
        p = s as unknown as Player;
      }
      limpa();
    });
  } catch (e) {
    check("sim sem exceção", false, String(e) + " " + (e as Error).stack);
  } finally {
    parar();
    capTeste.pausa = false;
    for (const b of bonecos) {
      try {
        if (b.isValid) b.disconnect();
      } catch {}
    }
  }
  log(`===== SIM (lendarias) ${fails ? "FALHOU" : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simlendarias") void run();
});
