/** Magia da 0.15: Tempo, Vida e Ilusão. scriptevent fendas:simtempovida (SÓ no mundo de teste) */
import { CAJADO } from "../magia/varinhas_dados";
import { Entity, EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { abreNevoa, nevoaTeste, vigiaArena } from "../boss/nevoa";
import { SKILLS, semRequisito } from "../build/memory";
import { ABILITIES, castSelected } from "../classes/abilities";
import { launch, zonasLentas } from "../combat/projectiles";
import { getRT, maxMp } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, distXZ, health, living, log } from "../core/util";
import { noRitmo, conjuracaoDe } from "../magia/conjuracao";
import { estadosTeste } from "../magia/estados";
import { paraEfeitos } from "../magia/formas";
import { freios } from "../magia/freios";
import { COPIA, VEU_DURA, desfazVeu, ilusaoTeste as I } from "../magia/ilusao";
import { tempoTeste as Te } from "../magia/tempo";
import { MAX_PLANTAS, MUDAS, vidaTeste as V } from "../magia/vida";
import { spawnMob } from "../realm/mobs";
import { palco, wait } from "./sim_poderes_shadar";

const FEITICOS = ["tempo_lento", "retroceder", "apressar", "miragens", "veu_esquecido", "pavor"];
const MILAGRES = ["raizes_vivas", "dom_vida", "florescer"];

async function run() {
  await palco("tempovida", "herdeiro", 7300, async (T) => {
    const { check, p, amigo, dim, C } = T;
    const q = amigo.p;
    semRequisito.add(p.id);
    const Y = C.y;

    const dor = world.afterEvents.entityHurt.subscribe((ev) => {
      if (ev.hurtEntity.id === p.id || ev.hurtEntity.id === q.id)
        log("[simtempovida] dor", (ev.hurtEntity as Player).name, ev.damageSource.cause, ev.damageSource.damagingEntity?.typeId ?? "-", ev.damage.toFixed(1), `y ${(ev.hurtEntity.location.y - Y).toFixed(1)}`);
    });

    const prepara = (id: string) => {
      const sel = MILAGRES.includes(id) ? "selo" : "cajado";
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack(sel === "selo" ? "fendas:selo_sagrado" : "fendas:cajado_aprendiz", 1));
      const d = getData(p), r = getRT(p);
      d.equip = [...FEITICOS, ...MILAGRES];
      d.abilSel = { ...(d.abilSel ?? {}), [sel]: id };
      d.attr.int = d.attr.fe = 30;
      r.mp = maxMp(d);
      r.cd.delete(id);
      return r;
    };
    /** solta pelo caminho de verdade e devolve a mana gasta */
    const lanca = async (id: string, extra = 3) => {
      const r = prepara(id);
      const antes = r.mp;
      // a conjuração é longa: os inimigos ficam onde o teste os pôs até a magia sair
      const postos = p.dimension.getEntities({ location: p.location, maxDistance: 30, families: ["monster"] }).map((e) => ({ e, l: { ...e.location } }));
      const segura = system.runInterval(() => {
        for (const x of postos) if (x.e.isValid) x.e.teleport(x.l);
      }, 1);
      castSelected(p);
      await wait(noRitmo(conjuracaoDe(id).tempo, CAJADO.tempo) - 1);
      system.clearRun(segura);
      await wait(1 + extra);
      return antes - r.mp;
    };
    const limpa = async () => {
      desfazVeu(p);
      for (const id of [...I.miragens.keys()]) I.desfaz(id);
      T.limpa();
      paraEfeitos();
      zonasLentas.clear();
      I.assustados.clear();
      I.iludidos.clear();
      V.presos.clear();
      V.imunes.clear();
      estadosTeste.recarga.clear();
      await T.poe(T.eu, 0, 0);
      await wait(5);
    };
    const nomeado = (e: Entity) => (e.addTag("fendas_nomeado"), e);
    const solta = async (x: number, z: number, chefe = false) => {
      const e = await T.alvo(x, z, chefe);
      e.removeEffect("slowness");
      return e;
    };

    try {
      for (const id of [...FEITICOS, ...MILAGRES]) check(`${id}: cadastrada`, !!ABILITIES.get(id) && !!SKILLS[id]);
      await T.poe(amigo, -8, -8);

      // ---------------- TEMPO ----------------
      await limpa();
      let e = await T.alvo(0, 7);
      let chefe = await T.alvo(2, 7, true);
      e.removeEffect("slowness");
      chefe.removeEffect("slowness");
      await T.olha({ x: C.x + 1, y: Y, z: C.z + 7 });
      const gasto = await lanca("tempo_lento", 20);
      check("tempo lento: cobra mana", gasto > 25, gasto.toFixed(1));
      const la = e.getEffect("slowness")?.amplifier ?? -1, ch = chefe.getEffect("slowness")?.amplifier ?? -1;
      check("tempo lento: atrasa o comum, pouco o chefe", la >= 3 && ch === 0 && !!freios.devagar?.(e) && !freios.devagar?.(chefe), `comum ${la}, chefe ${ch}`);
      check("tempo lento: não pega o amigo nem você", !p.getEffect("slowness") && !q.getEffect("slowness"));
      let chegou = 0;
      const t0 = system.currentTick;
      launch({ dim, pos: { x: p.location.x, y: Y + 1.2, z: C.z + 10 }, vel: { x: 0, y: 0, z: -0.5 }, owner: e, ttl: 40, radius: 0.5, particle: "", hits: "jogadores", onHit: (_, a) => a?.id === p.id && (chegou = system.currentTick - t0) });
      await wait(100);
      // sem a zona, 10 blocos a 0,5 por tick levam uns 20 ticks
      check("tempo lento: o tiro inimigo demora mais e ainda chega", chegou > 27, `${chegou} ticks`);
      await wait(70);
      check("tempo lento: a zona some", !zonasLentas.size);

      // retroceder: lugar e parte da vida
      await limpa();
      await T.poe(T.eu, 0, 0);
      Te.historia.delete(p.id);
      await wait(40);
      const h = health(p)!;
      h.setCurrentValue(h.effectiveMax * 0.3);
      await T.poe(T.eu, 0, 8);
      let v0 = h.currentValue;
      await lanca("retroceder");
      check("retroceder: volta ao lugar de antes", distXZ(p.location, C) < 1.5, distXZ(p.location, C).toFixed(1));
      check("retroceder: devolve parte da vida", h.currentValue > v0 + h.effectiveMax * 0.2 && h.currentValue < h.effectiveMax, `${v0.toFixed(1)} -> ${h.currentValue.toFixed(1)} de ${h.effectiveMax}`);
      check("retroceder: não encadeia", (await lanca("retroceder")) === 0);

      // não entra em bloco
      await limpa();
      Te.historia.delete(p.id);
      await wait(40);
      await T.poe(T.eu, 0, 8);
      const tapa = { x: Math.floor(C.x), y: Y, z: Math.floor(C.z) };
      dim.getBlock(tapa)!.setType("minecraft:stone");
      await lanca("retroceder");
      check("retroceder: não entra em bloco", !(Math.floor(p.location.x) === tapa.x && Math.floor(p.location.z) === tapa.z && p.location.y < Y + 0.5), `${(p.location.z - C.z).toFixed(1)}, y ${(p.location.y - Y).toFixed(1)}`);
      dim.getBlock(tapa)!.setType("minecraft:air");

      // não sai de arena trancada
      await limpa();
      await T.poe(T.eu, 0, -10);
      Te.historia.delete(p.id);
      await wait(20);
      chefe = await T.alvo(0, 8, true);
      await T.poe(T.eu, 0, 6);
      p.addEffect("resistance", 600, { amplifier: 4, showParticles: false });
      vigiaArena({ siteId: "simtempovida", centro: { x: C.x, y: Y, z: C.z + 6 }, raio: 8, chefe, limites: { min: { x: C.x - 8, y: Y, z: C.z - 2 }, max: { x: C.x + 8, y: Y + 8, z: C.z + 14 } } });
      await wait(30);
      const A = nevoaTeste.arenas.get("simtempovida");
      check("arena: trancou", !!A?.fechada && A.dentro.has(p.id));
      await lanca("retroceder");
      check("retroceder: não sai da arena", p.location.z > C.z - 3, (p.location.z - C.z).toFixed(1));
      abreNevoa("simtempovida", "fim do teste");
      p.removeEffect("resistance");

      // nunca ressuscita
      await limpa();
      await wait(30);
      q.kill();
      await wait(8);
      check("retroceder: a morte apaga o passado", !Te.historia.get(q.id)?.length);
      await T.renasce(amigo, -8, -8);

      // apressar
      await limpa();
      await T.poe(amigo, 2, 0);
      p.removeEffect("speed");
      q.removeEffect("speed");
      await lanca("apressar", 5);
      check("apressar: você e o amigo", p.getEffect("speed")?.amplifier === 0 && q.getEffect("speed")?.amplifier === 0 && Te.apressados.has(q.id));
      const rq = getRT(q);
      rq.cd.set("teste_pressa", system.currentTick + 1000);
      await wait(100);
      const restante = rq.cd.get("teste_pressa")! - system.currentTick;
      check("apressar: a recarga anda mais rápido", restante < 885 && restante > 860, `${restante} (sem pressa seriam 900)`);
      await lanca("apressar", 5);
      check("apressar: não acumula", q.getEffect("speed")?.amplifier === 0 && Te.apressados.size === 2);
      Te.apressados.clear();
      rq.cd.delete("teste_pressa");

      // ---------------- VIDA ----------------
      await limpa();
      await T.poe(amigo, -8, -8);
      e = await solta(0, 7);
      chefe = await solta(2, 7, true);
      const elite = nomeado(await solta(-2, 7));
      await T.olha({ x: C.x, y: Y, z: C.z + 7 });
      const vr = T.vida(e);
      await lanca("raizes_vivas", 16);
      check("raízes: ferem e prendem o comum", T.vida(e) < vr && V.presos.has(e.id), `${vr} -> ${T.vida(e)}`);
      check("raízes: elite preso por menos tempo", (V.presos.get(elite.id)?.ate ?? 0) < (V.presos.get(e.id)?.ate ?? 0) && V.presos.has(elite.id));
      check("raízes: chefe só atrasa", !V.presos.has(chefe.id) && chefe.getEffect("slowness")?.amplifier === 1);
      const onde = { ...e.location };
      e.teleport(T.em(5, 7));
      await wait(5);
      check("raízes: não sai do lugar", distXZ(e.location, onde) < 0.6, distXZ(e.location, onde).toFixed(1));
      await wait(100);
      check("raízes: soltam", !V.presos.size);

      // dom da vida
      await limpa();
      await T.poe(amigo, 0, 4);
      await T.olha(q);
      const hp = health(p)!, hq = health(q)!;
      hq.setCurrentValue(hq.effectiveMax * 0.3);
      let meu = hp.currentValue, dele = hq.currentValue;
      await lanca("dom_vida", 14);
      check("dom: o amigo recebe e você paga", hq.currentValue > dele + hq.effectiveMax * 0.2 && hp.currentValue < meu - hp.effectiveMax * 0.2, `você ${meu.toFixed(0)}->${hp.currentValue.toFixed(0)}, amigo ${dele.toFixed(0)}->${hq.currentValue.toFixed(0)}`);
      hp.setCurrentValue(hp.effectiveMax * 0.25);
      hq.setCurrentValue(2);
      await lanca("dom_vida", 14);
      check("dom: nunca derruba quem dá", living(p) && hp.currentValue >= hp.effectiveMax * 0.14, `${hp.currentValue.toFixed(1)} de ${hp.effectiveMax}`);
      hp.setCurrentValue(1);
      meu = hp.currentValue;
      const g = await lanca("dom_vida", 14);
      check("dom: fraco demais não gasta", g === 0 && living(p), `${g}`);
      T.cura();

      // florescer
      await limpa();
      await T.poe(amigo, -8, -8);
      const X = Math.floor(C.x), Z = Math.floor(C.z);
      const bloco = (x: number, y: number, z: number) => dim.getBlock({ x: X + x, y: Y + y, z: Z + z })!;
      for (let x = -2; x <= 2; x++)
        for (let z = 3; z <= 7; z++) {
          bloco(x, -1, z).setType("minecraft:farmland");
          bloco(x, 0, z).setType("minecraft:wheat");
        }
      const maduras = () => {
        let soma = 0, n = 0;
        for (let x = -2; x <= 2; x++)
          for (let z = 3; z <= 7; z++) {
            const g2 = Number(bloco(x, 0, z).permutation.getState("growth") ?? 0);
            soma += g2;
            if (g2) n++;
          }
        return { soma, n };
      };
      // a mira cruza o chão na fileira do meio (z = 5)
      await T.olha({ x: C.x, y: Y, z: C.z + 5.2 });
      await lanca("florescer", 40);
      await wait(40); // a onda chega às bordas
      const m = maduras();
      check("florescer: o canteiro inteiro cresce até o fim", m.n === MAX_PLANTAS && m.soma === MAX_PLANTAS * 7, `${m.n} plantas, soma ${m.soma}`);
      for (let x = -2; x <= 2; x++)
        for (let z = 3; z <= 7; z++) {
          bloco(x, 0, z).setType("minecraft:air");
          bloco(x, -1, z).setType("minecraft:stone");
        }
      // cada muda vira a sua árvore
      for (const [muda, arvore] of Object.entries(MUDAS)) {
        dim.runCommand(`fill ${X - 8} ${Y} ${Z + 4} ${X + 8} ${Y + 12} ${Z + 18} air`);
        bloco(0, -1, 10).setType("minecraft:grass_block");
        bloco(0, 0, 10).setType(muda);
        let ok = false;
        // o formato da árvore é sorteado e às vezes não cabe na primeira
        for (let k = 0; k < 4 && !ok; k++) ok = V.cresce(dim, { x: X, y: Y, z: Z + 10 });
        check(`florescer: ${muda} -> ${arvore}`, ok && /log|wood/.test(bloco(0, 0, 10).typeId), bloco(0, 0, 10).typeId);
      }
      dim.runCommand(`fill ${X - 8} ${Y} ${Z + 4} ${X + 8} ${Y + 12} ${Z + 18} air`);
      bloco(0, -1, 10).setType("minecraft:stone");
      check("florescer: sem planta não gasta", (await lanca("florescer", 5)) === 0);

      // ---------------- ILUSÃO ----------------
      await limpa();
      // perto: as cópias andam para longe e o alcance delas é curto
      e = await solta(0, 5);
      chefe = await solta(3, 5, true);
      await lanca("miragens", 4);
      const copias = () => dim.getEntities({ type: COPIA, location: C, maxDistance: 40 });
      check("miragens: três cópias", copias().length === 3 && I.miragens.size === 3, `${copias().length}`);
      const ini = copias().map((c) => ({ c, l: { ...c.location } }));
      await wait(10);
      check("miragens: andam", ini.some(({ c, l }) => c.isValid && distXZ(c.location, l) > 0.8));
      check("miragens: comum vai atrás, chefe não", I.iludidos.has(e.id) && !I.iludidos.has(chefe.id) && !!freios.distraido?.(e));
      // a cópia alcançada se desfaz e o inimigo volta a enxergar: só vale o golpe dado enquanto ele ainda está enganado
      let valeu = false, tirou = 0, soltos = 0;
      for (let i = 0; i < 6 && !valeu; i++) {
        if (!I.iludidos.has(e.id)) {
          soltos++;
          await wait(4); // outra cópia por perto o engana de novo
          continue;
        }
        tirou = await T.fere(q, e, 5);
        valeu = I.iludidos.has(e.id);
        if (!valeu) soltos++;
      }
      check("miragens: o enganado não fere o amigo", valeu && tirou === 0, `tirou ${tirou}, enganado ${valeu}, solto ${soltos} vezes`);
      T.cura();
      await T.fere(e, p, 3);
      check("miragens: golpear abre os olhos", !I.iludidos.has(e.id));
      await wait(170);
      check("miragens: somem", !copias().length && !I.miragens.size && !I.iludidos.size);
      const orfa = dim.spawnEntity(COPIA as never, T.em(0, 3));
      await wait(3);
      I.varre(orfa);
      check("miragens: a que sobra de um reinício é apagada", !orfa.isValid);

      // inimigo de verdade do Fendas (IA por script): atrás do véu o arqueiro não mira em ninguém
      await limpa();
      await T.poe(amigo, -18, -18);
      getRT(p).lastCombat = -9999;
      await lanca("veu_esquecido", 4);
      const arco = spawnMob(dim, "bandido_arqueiro", T.em(0, 10), { tag: "fendas_teste", hpmul: 10 })!;
      arco.addEffect("slowness", 2000, { amplifier: 10, showParticles: false });
      let mirou = false;
      const olho = system.runInterval(() => (mirou ||= arco.isValid && arco.getProperty("fendas:acao") !== 0), 1);
      await wait(60);
      check("véu: o arqueiro não mira", !mirou && I.veus.has(p.id));
      desfazVeu(p);
      await wait(60);
      system.clearRun(olho);
      check("véu: sem ele o arqueiro volta a mirar", mirou);
      await T.poe(amigo, -8, -8);

      // véu
      await limpa();
      getRT(p).lastCombat = -9999;
      await lanca("veu_esquecido", 4);
      e = await solta(0, 12);
      check("véu: comum não vê, elite vê", !!freios.naoVe?.(p, e) && !freios.naoVe?.(p, nomeado(await T.alvo(8, 8))));
      T.limpa();
      await wait(3);
      e = await T.alvo(0, 2);
      await wait(10);
      check("véu: desfaz com inimigo colado", !I.veus.has(p.id) && !p.getEffect("invisibility"));
      T.limpa();
      getRT(p).lastCombat = -9999;
      await lanca("veu_esquecido", 4);
      e = await T.alvo(0, 8);
      await wait(8);
      dealDamage(e, 2, p, "entityAttack");
      await wait(5);
      check("véu: desfaz ao atacar", !I.veus.has(p.id));
      T.limpa();
      await wait(3);
      e = await T.alvo(0, 5);
      check("véu: não sai no meio da luta", (await lanca("veu_esquecido", 4)) === 0 && VEU_DURA > 0);

      // pavor
      await limpa();
      e = await solta(0, 4);
      chefe = await solta(2, 4, true);
      const forteAlvo = nomeado(await solta(-2, 4));
      await T.poe(amigo, 0, 3);
      await T.olha({ x: C.x, y: Y + 1, z: C.z + 4 });
      const d0 = distXZ(e.location, p.location);
      await lanca("pavor", 12);
      check("pavor: comum foge, elite hesita, chefe ignora", I.assustados.get(e.id)?.foge === true && I.assustados.get(forteAlvo.id)?.foge === false && !I.assustados.has(chefe.id));
      check("pavor: nada no amigo", !q.getEffect("slowness") && !q.getEffect("weakness"));
      await wait(30);
      check("pavor: o comum se afasta", distXZ(e.location, p.location) > d0 + 1, `${d0.toFixed(1)} -> ${distXZ(e.location, p.location).toFixed(1)}`);
      await wait(80);
      check("pavor: passa", !I.assustados.size);
    } finally {
      world.afterEvents.entityHurt.unsubscribe(dor);
      semRequisito.delete(p.id);
      desfazVeu(p);
      for (const id of [...I.miragens.keys()]) I.desfaz(id);
      zonasLentas.clear();
      abreNevoa("simtempovida", "fim do teste");
      paraEfeitos();
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simtempovida") void run().catch((e) => log("ERRO [simtempovida]", String(e), (e as Error).stack ?? ""));
});
