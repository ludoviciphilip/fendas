/** Bardo: origem, instrumentos, ritmo, chefe, canções e PvP. scriptevent fendas:simbardo (SÓ no mundo de teste) */
import { Entity, EntityDamageCause, EquipmentSlot, ItemStack, system } from "@minecraft/server";
import { ORIGIN_EXTRA, ORIGIN_SKILL, canUse, originKit } from "../build/memory";
import { CATALYSTS, potenciaDe } from "../build/scaling";
import { ABILITIES, abilitiesFor, castSelected } from "../classes/abilities";
import { ACTS, type ActName, lastAct } from "../combat/anim";
import { lockTarget, toggleLock } from "../combat/lockon";
import { definePvp } from "../combat/pvp";
import { getRT, maxMp, maxSt, setClass } from "../combat/state";
import { CONJ } from "../core/camadas";
import { getData } from "../core/data";
import { dealDamage, health, log } from "../core/util";
import { ACORDE, FORTE_SOM, ITEM_DO_INSTRUMENTO, Instrumento, bardoTeste, tocar } from "../magia/bardo";
import { abrigado } from "../magia/bardo_cancoes";
import { adormece, atordoa, atrai, controleTeste } from "../magia/bardo_controle";
import { encerraSustentada, sustentando } from "../magia/conjuracao";
import { palco, wait } from "./sim_poderes_shadar";

const INSTRUMENTOS: Instrumento[] = ["violino", "tambores", "sinos", "harpa"];

async function run() {
  await palco("bardo", "herdeiro", 11400, async (T) => {
    const { check, p, amigo, C, dim } = T;
    const q = amigo.p;
    const frente = () => T.olha({ x: C.x, y: C.y + 1.4, z: C.z + 12 });
    const mao = (id: string) => p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack(id, 1));
    const enche = () => Object.assign(getRT(p), { mp: maxMp(getData(p)), st: maxSt(getData(p)), exhaustedUntil: 0, dodgeUntil: 0, livreEm: 0 });
    const pronto = async (i: Instrumento = "violino") => {
      encerraSustentada(p, "vontade");
      T.limpa();
      await T.poe(T.eu, 0, 0);
      await T.poe(amigo, -14, -14);
      if (lockTarget(p)) toggleLock(p);
      mao(ITEM_DO_INSTRUMENTO[i]);
      await frente();
      // o compasso e os controles anteriores já passaram
      await wait(45);
      bardoTeste.compasso.clear();
      bardoTeste.descanso.clear();
      getRT(p).cd.clear();
      enche();
    };
    const poe = async (x: number, z: number, chefe = false) => {
      const e = await T.alvo(x, z, chefe);
      e.removeEffect("slowness");
      e.addEffect("slowness", 4000, { amplifier: 2, showParticles: false });
      return e;
    };
    const firma = async (e: Entity, x: number, z: number) => {
      e.teleport(T.em(x, z), { facingLocation: p.location });
      await wait(3);
    };
    const perde = async (e: Entity, f: () => void, ticks = 10) => {
      const h = T.vida(e);
      f();
      await wait(ticks);
      return h - T.vida(e);
    };

    // ---- a origem ----
    setClass(p, "bardo");
    const d = getData(p);
    d.learned = undefined;
    d.equip = undefined;
    const kit = originKit("bardo").map((i) => i.typeId);
    check("kit: violino e poções", kit[0] === "fendas:violino_tempestade" && kit.length === 4, kit.join());
    d.learned = [ORIGIN_SKILL.bardo, ORIGIN_EXTRA.bardo[0]];
    d.equip = [...d.learned];
    mao("fendas:violino_tempestade");
    check("origem usa as duas canções do começo", !canUse(p, ORIGIN_SKILL.bardo).why && !canUse(p, ORIGIN_EXTRA.bardo[0]).why, `${canUse(p, "estrondo").why} ${canUse(p, "marcha_trovao").why}`);
    check("instrumento lista só canções", abilitiesFor(p).map((a) => a.id).join() === "estrondo,marcha_trovao,veu_aprendiz", abilitiesFor(p).map((a) => a.id).join());
    const cat = CATALYSTS["fendas:violino_tempestade"];
    const cheio = potenciaDe(p, cat);
    d.cls = "guerreiro";
    const outro = potenciaDe(p, cat);
    d.cls = "bardo";
    check("fora do Bardo o instrumento é mais fraco", outro < cheio * 0.8, `${cheio.toFixed(2)} ${outro.toFixed(2)}`);
    d.learned = ["estrondo", "marcha_trovao", "canto_abrigo", "coro_hipnotico", "acalanto", "grande_final"];
    d.equip = [...d.learned];
    for (const k of ["fe", "des", "men"] as const) d.attr[k] = 16;

    // ---- cada instrumento ----
    for (const i of INSTRUMENTOS) {
      await pronto(i);
      const e = await poe(0, 3);
      await firma(e, 0, 3);
      const mp = getRT(p).mp;
      const vez = Number(p.getProperty("fendas:act_n"));
      const dano = await perde(e, () => tocar(p, false));
      check(`${i}: o acorde acerta`, dano > 0, dano.toFixed(2));
      check(`${i}: o modelo recebe o gesto`, Number(p.getProperty("fendas:act")) === ACTS.indexOf(`toca_${i}` as ActName) && Number(p.getProperty("fendas:act_n")) !== vez, `${p.getProperty("fendas:act")} ${vez}->${p.getProperty("fendas:act_n")}`);
      check(`${i}: gasta mana e toca o clipe`, getRT(p).mp < mp && lastAct.get(p.id) === `toca_${i}`, `${(mp - getRT(p).mp).toFixed(1)} ${lastAct.get(p.id)}`);
      await wait(40);
      await firma(e, 0, 3);
      enche();
      const pesado = await perde(e, () => tocar(p, true), FORTE_SOM.preparo + 10);
      check(`${i}: o forte acerta mais e usa o clipe forte`, pesado > dano && lastAct.get(p.id) === `forte_${i}`, `${pesado.toFixed(2)} ${lastAct.get(p.id)}`);
    }

    // ---- ritmo ----
    await pronto("violino");
    const r1 = await poe(0, 4);
    const lado = await poe(3.5, 4);
    await firma(r1, 0, 4);
    await firma(lado, 3.5, 4);
    const A = ACORDE.violino;
    const um = await perde(r1, () => tocar(p, false), A.ciclo + 6);
    await firma(r1, 0, 4);
    const t1 = bardoTeste.compasso.get(p.id)?.t;
    const dois = await perde(r1, () => tocar(p, false), 5);
    check("ritmo: na janela o acorde sai mais forte", dois > um * 1.1 && dois < um * 1.35, `${um.toFixed(2)} → ${dois.toFixed(2)}`);
    const t2 = bardoTeste.compasso.get(p.id)?.t;
    tocar(p, false);
    check("ritmo: clique cedo demais é ignorado", t1 !== t2 && bardoTeste.compasso.get(p.id)?.t === t2);
    await wait(A.ciclo);
    await firma(r1, 0, 4);
    await firma(lado, 3.5, 4);
    const salto = await perde(lado, () => tocar(p, false));
    check("ritmo: o terceiro acorde do violino salta para quem está perto", salto > 0, salto.toFixed(2));
    await wait(60);
    await firma(r1, 0, 4);
    const tarde = await perde(r1, () => tocar(p, false));
    check("ritmo: errar não pune nem fortalece", Math.abs(tarde - um) < um * 0.12, `${um.toFixed(2)} ${tarde.toFixed(2)}`);

    // ---- controle ----
    await pronto("harpa");
    const h1 = await poe(-1, 4);
    const h2 = await poe(1.2, 5);
    await firma(h1, -1, 4);
    await firma(h2, 1.2, 5);
    tocar(p, false);
    await wait(12);
    check("harpa: liga os dois", controleTeste.elos.get(p.id)?.membros.length === 2);
    await wait(14);
    const repasse = await perde(h2, () => void dealDamage(h1, 10, p), 18);
    check("harpa: parte do dano vai para o outro", repasse > 0 && repasse < 10, repasse.toFixed(2));
    await wait(ACORDE.harpa.ciclo);
    bardoTeste.compasso.set(p.id, { i: "harpa", t: system.currentTick - ACORDE.harpa.ciclo, seq: 1 });
    enche();
    tocar(p, false);
    await wait(12);
    check("harpa: no ritmo adormece um comum", [h1, h2].filter((e) => controleTeste.presos.get(e.id)?.tipo === "sono").length === 1);

    await pronto("sinos");
    const s1 = await poe(0, 3);
    await firma(s1, 0, 3);
    tocar(p, false);
    await wait(8);
    check("sinos: atordoam o comum", controleTeste.presos.get(s1.id)?.tipo === "atordoa");

    await pronto("sinos");
    const chefe = await poe(0, 4, true);
    await firma(chefe, 0, 4);
    const dc = await perde(chefe, () => tocar(p, false));
    const preso = [atordoa(p, chefe, 40), adormece(p, chefe, 40), atrai(p, chefe, p.location, 40)];
    check("chefe: leva o dano, nunca preso, adormecido nem atraído", dc > 0 && preso.every((x) => !x) && !controleTeste.presos.has(chefe.id), `${dc.toFixed(2)} ${preso.join()}`);

    // ---- canções de área ----
    for (const id of ["acalanto", "coro_hipnotico"]) {
      await pronto();
      controleTeste.imunes.clear();
      const e = await poe(0, 5);
      ABILITIES.get(id)!.cast(p);
      await wait(4);
      check(`${id}: pega o comum`, controleTeste.presos.get(e.id)?.tipo === (id === "acalanto" ? "sono" : "atrai"), controleTeste.presos.get(e.id)?.tipo ?? "nada");
      if (id !== "acalanto") continue;
      e.applyDamage(1);
      await wait(3);
      check("acalanto: dano acorda", !controleTeste.presos.has(e.id));
    }
    await pronto();
    const g = [await poe(0, 3), await poe(-3, 0), await poe(0, -4)];
    const antes = g.map(T.vida);
    ABILITIES.get("grande_final")!.cast(p);
    await wait(40);
    check("grande final: acerta em volta", g.every((e, k) => T.vida(e) < antes[k]), g.map((e, k) => (antes[k] - T.vida(e)).toFixed(1)).join(" "));
    await pronto();
    const es = await poe(0, 3);
    await firma(es, 0, 3);
    const de = await perde(es, () => void ABILITIES.get("estrondo")!.cast(p), 5);
    check("estrondo: acerta à frente", de > 0, de.toFixed(2));

    // ---- sustentadas ----
    await pronto();
    await T.poe(amigo, 3, 0);
    d.abilSel = { instrumento: "marcha_trovao" };
    const mp0 = getRT(p).mp;
    castSelected(p);
    await wait(30);
    check("marcha: liga pela conjuração, com aura", sustentando(p) === "marcha_trovao" && Number(p.getProperty(CONJ)) > 0, `${sustentando(p)} ${p.getProperty(CONJ)}`);
    getRT(q).st = 5;
    await wait(45);
    check("marcha: gasta mana e devolve fôlego ao amigo", getRT(p).mp < mp0 - 15 && getRT(q).st > 12, `${(mp0 - getRT(p).mp).toFixed(1)} mana, ${getRT(q).st.toFixed(0)} fôlego`);
    await T.poe(amigo, -14, -14);
    getRT(q).st = 5;
    getRT(q).lastCombat = system.currentTick;
    await wait(2);
    const longe = getRT(q).st;
    q.removeEffect("speed");
    await wait(45);
    check("marcha: longe não alcança", !q.getEffect("speed"), `${longe.toFixed(0)}`);
    await T.poe(amigo, 3, 0);
    ABILITIES.get("canto_abrigo")!.cast(p);
    await wait(30);
    check("uma por vez: o abrigo troca a marcha", sustentando(p) === "canto_abrigo" && abrigado(q), `${sustentando(p)}`);
    const atacante = await poe(8, 8);
    const sofre = async () => {
      T.cura();
      await wait(15);
      return perde(q, () => void q.applyDamage(2, { cause: EntityDamageCause.entityAttack, damagingEntity: atacante }), 2);
    };
    const com = await sofre();
    encerraSustentada(p, "vontade");
    await wait(45);
    const sem = await sofre();
    check("abrigo: o amigo sofre menos, e só enquanto toca", com > 0 && com < sem * 0.95 && !abrigado(q), `${com.toFixed(2)} ${sem.toFixed(2)}`);
    enche();
    ABILITIES.get("marcha_trovao")!.cast(p);
    await wait(12);
    T.cura();
    p.applyDamage(1);
    await wait(3);
    check("golpe fraco não cala a canção", sustentando(p) === "marcha_trovao");
    await wait(15);
    p.applyDamage(health(p)!.effectiveMax * 0.5);
    await wait(3);
    check("golpe forte cala a canção", !sustentando(p) && p.getProperty(CONJ) === 0, `${sustentando(p)} ${p.getProperty(CONJ)}`);
    T.cura();
    ABILITIES.get("marcha_trovao")!.cast(p);
    await wait(4);
    mao("minecraft:iron_sword");
    await wait(4);
    check("trocar de item cala a canção", !sustentando(p));
    mao("fendas:violino_tempestade");
    await wait(2);
    ABILITIES.get("marcha_trovao")!.cast(p);
    getRT(p).mp = 1;
    await wait(25);
    check("sem mana a canção para", !sustentando(p));

    // ---- PvP e aldeões ----
    await pronto("tambores");
    definePvp(p, false);
    await T.poe(amigo, 0, 3);
    const aldeao = dim.spawnEntity("minecraft:villager_v2", T.em(2, 0));
    aldeao.addTag("fendas_teste");
    await wait(5);
    T.cura();
    const va = T.vida(aldeao);
    const va2 = await perde(q, () => tocar(p, false), 12);
    check("PvP desligado: o amigo não sofre", va2 <= 0, va2.toFixed(2));
    check("aldeão nunca sofre", T.vida(aldeao) >= va, `${va} ${T.vida(aldeao)}`);
    definePvp(p, true);
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simbardo") void run().catch((e) => log("ERRO [simbardo]", String(e), (e as Error).stack ?? ""));
});
