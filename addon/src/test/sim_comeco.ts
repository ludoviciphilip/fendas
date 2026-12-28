/** Começo de jogo e peso da magia (0.15.51): faixas de mana, 1ª magia de cada origem, maestria, varinha x cajado. scriptevent fendas:simcomeco (SÓ no mundo de teste) */
import { EquipmentSlot, ItemStack, system } from "@minecraft/server";
import { ORIGIN_SKILL, SKILLS, semRequisito } from "../build/memory";
import { ABILITIES, castSelected, custoMana } from "../classes/abilities";
import { CLASSES } from "../classes/defs";
import { COST } from "../combat/combat";
import { getRT, maxMp, maxSt, setClass } from "../combat/state";
import { ATTR_KEYS, getData } from "../core/data";
import { health, log } from "../core/util";
import { RACES } from "../races/defs";
import { ajusteDe } from "../magia/ajustes";
import { cancela, conjuracaoDe, estaConjurando, noRitmo } from "../magia/conjuracao";
import { MAX_NIVEL, defineNivel, ehMagia, textoFoco, textoProximo } from "../magia/maestria";
import { CAJADO, VARINHA } from "../magia/varinhas_dados";
import { VEU } from "../magia/veu_dados";
import { palco, wait } from "./sim_poderes_shadar";

const CAJADO_ITEM = "fendas:cajado_aprendiz";
const VARINHA_ITEM = "fendas:varinha_aprendiz";
/** com o que cada origem mágica começa a lançar; as outras usam o Véu, que sai por qualquer catalisador */
const FOCO: Record<string, string> = { mago: CAJADO_ITEM, paladino: "fendas:selo_sagrado", druida: "fendas:selo_sagrado", bruxo: VARINHA_ITEM, feiticeiro: VARINHA_ITEM, bardo: "fendas:violino_tempestade" };
/** mana no nível 1, sem povo */
const MANA: Record<string, number> = { mago: 110, feiticeiro: 100, druida: 100, bruxo: 90, bardo: 80, paladino: 60, arqueiro: 50, guerreiro: 20, assassino: 20, monge: 20 };

async function run() {
  await palco("comeco", "herdeiro", 12100, async (T) => {
    const { check, p, C } = T;
    const d = () => getData(p);
    const eq = () => p.getComponent("minecraft:equippable")!;
    const segura = (id?: string) => eq().setEquipment(EquipmentSlot.Mainhand, id ? new ItemStack(id, 1) : undefined);
    const nasce = (cls: string) => {
      setClass(p, cls);
      Object.assign(d(), { race: "", lvl: 1, maestria: {}, familiares: undefined });
      for (const k of ATTR_KEYS) d().bonus[k] = 0;
    };
    const escolhe = (id: string, foco: string) => {
      d().learned = [...new Set([...(d().learned ?? []), id])];
      d().equip = [id];
      d().abilSel = { cajado: id, selo: id, instrumento: id };
      segura(foco);
      const r = getRT(p);
      Object.assign(r, { mp: maxMp(d()), st: maxSt(d()), exhaustedUntil: 0, dodgeUntil: 0, livreEm: 0 });
      r.cd.clear();
    };
    const pronto = async () => {
      cancela(p, "item");
      T.limpa();
      await T.poe(T.eu, 0, 0);
      await T.poe(T.amigo, -12, -12);
      await T.olha({ x: C.x, y: C.y + 1.2, z: C.z + 7 });
      await wait(10);
    };
    /** conjura pelo caminho de verdade: ticks até soltar, mana paga e recarga que ficou */
    const lanca = async (id: string) => {
      const r = getRT(p), mp = r.mp, t0 = system.currentTick;
      castSelected(p);
      while (estaConjurando(p) && system.currentTick - t0 < 120) await wait(1);
      return { ticks: system.currentTick - t0, mana: mp - r.mp, cd: (r.cd.get(id) ?? 0) - system.currentTick };
    };

    try {
      semRequisito.add(p.id);

      // ---- faixas de mana e stamina ----
      for (const c of CLASSES) {
        nasce(c.id);
        check(`${c.id}: mana no nível 1`, maxMp(d()) === MANA[c.id], `${maxMp(d())} de ${MANA[c.id]}`);
        const antes = maxMp(d());
        d().bonus.men = 5;
        check(`${c.id}: Mente soma 10 por ponto`, maxMp(d()) === antes + 50, `${maxMp(d())}`);
        d().bonus.men = 0;
        // a última esquiva sai mesmo com um resto: precisa sobrar stamina depois de duas
        d().race = "forjado"; // o pior caso de stamina
        check(`${c.id}: três esquivas seguidas`, maxSt(d()) > COST.dodge * 2, `${maxSt(d())}`);
        d().race = "";
      }
      const st = (cls: string) => (nasce(cls), maxSt(d()) - 8 * (d().attr.fol - 1));
      check("mágicas têm menos stamina; o Paladino não", st("mago") < st("guerreiro") && st("bruxo") < st("paladino") && st("paladino") === st("guerreiro"), `${st("mago")} ${st("guerreiro")}`);
      nasce("mago");
      const [m] = [maxMp(d())];
      nasce("paladino");
      const pal = maxMp(d());
      nasce("guerreiro");
      check("três faixas: mágica > Paladino > outras, nunca zero", m > pal && pal > maxMp(d()) && maxMp(d()) > 0, `${m} ${pal} ${maxMp(d())}`);
      const povo = RACES.flatMap((r) => [r.ability, r.ability2 ?? ""]).map((id) => ABILITIES.get(id)).filter((a) => !!a?.mp);
      check("poder de povo cabe na barra de quem não é mágico", povo.every((a) => custoMana(p, a!) <= maxMp(d())), povo.map((a) => `${a!.id} ${custoMana(p, a!)}`).join(", "));

      // ---- a primeira magia de cada origem ----
      for (const c of CLASSES) {
        await pronto();
        nasce(c.id);
        const id = ehMagia(ORIGIN_SKILL[c.id]) ? ORIGIN_SKILL[c.id] : VEU.id;
        escolhe(id, FOCO[c.id] ?? CAJADO_ITEM);
        const custo = custoMana(p, ABILITIES.get(id)!);
        await T.olha(await T.alvo(0, 6)); // a maldição pede alguém na mira
        const x = await lanca(id);
        check(`${c.id}: lança ${id}`, x.mana > custo * 0.6 && custo <= MANA[c.id], `custo ${custo.toFixed(1)}, pagou ${x.mana.toFixed(1)} de ${MANA[c.id]}`);
      }

      // ---- maestria: a recarga cai a cada nível e no quinto é a metade ----
      await pronto();
      nasce("mago");
      for (const id of ["orbe", "lanca_gelo", "julgamento", "meteoro", VEU.id, "rajada_fogo", "constelacao"]) {
        segura();
        const n = Array.from({ length: MAX_NIVEL }, (_, i) => (defineNivel(p, id, i + 1), ajusteDe(p, id)));
        const cai = n.every((a, i) => !i || (a.recarga < n[i - 1].recarga && a.mana < n[i - 1].mana && a.tempo < n[i - 1].tempo && (SKILLS[id].base ? a.poder > n[i - 1].poder : a.poder === 1)));
        const meta = n[4].recarga / n[0].recarga;
        check(`${id}: cada nível melhora`, cai, n.map((a) => `${a.recarga.toFixed(2)}/${a.mana.toFixed(2)}/${a.poder.toFixed(2)}`).join(" "));
        check(`${id}: recarga do quinto perto da metade`, meta > 0.45 && meta < 0.55, meta.toFixed(2));
      }
      escolhe("orbe", CAJADO_ITEM);
      defineNivel(p, "orbe", 1);
      const um = await lanca("orbe");
      await wait(5);
      escolhe("orbe", CAJADO_ITEM);
      defineNivel(p, "orbe", 5);
      const cinco = await lanca("orbe");
      check("orbe lançada: recarga cai pela metade", cinco.cd / um.cd > 0.4 && cinco.cd / um.cd < 0.6, `${um.cd} -> ${cinco.cd} ticks`);
      check("orbe no nível 1: ainda volta em poucos segundos", um.cd <= 100, `${um.cd} ticks`);
      check("orbe no quinto: custa menos", cinco.mana < um.mana * 0.8, `${um.mana.toFixed(1)} -> ${cinco.mana.toFixed(1)}`);
      d().maestria = {};

      // ---- varinha e cajado na mesma magia ----
      const mede = async (foco: string) => {
        await pronto();
        d().maestria = {};
        escolhe("lanca_raios", foco);
        const e = await T.alvo(0, 6);
        await T.olha(e);
        const h = health(e)!.currentValue;
        const x = await lanca("lanca_raios");
        await wait(3);
        return { ...x, dano: h - health(e)!.currentValue };
      };
      nasce("mago");
      const c = await mede(CAJADO_ITEM), v = await mede(VARINHA_ITEM);
      const base = conjuracaoDe("lanca_raios").tempo;
      check("varinha conjura bem mais rápido", Math.abs(c.ticks - noRitmo(base, CAJADO.tempo)) <= 1 && Math.abs(v.ticks - noRitmo(base, VARINHA.tempo)) <= 1 && v.ticks < c.ticks * 0.7, `cajado ${c.ticks}, varinha ${v.ticks}`);
      check("varinha recarrega antes", v.cd / c.cd < 0.68, `cajado ${c.cd}, varinha ${v.cd}`);
      check("varinha gasta menos mana", v.mana < c.mana * 0.75, `cajado ${c.mana.toFixed(1)}, varinha ${v.mana.toFixed(1)}`);
      check("cajado bate bem mais forte", c.dano > v.dano * 1.4 && v.dano > 0, `cajado ${c.dano.toFixed(1)}, varinha ${v.dano.toFixed(1)}`);
      const porMinuto = v.dano / (v.ticks + v.cd) / (c.dano / (c.ticks + c.cd));
      check("dano por tempo parecido nas mesmas mãos", porMinuto > 0.8 && porMinuto < 1.2, porMinuto.toFixed(2));
      segura(CAJADO_ITEM);
      const [areaC, poderC] = [ajusteDe(p, "orbe").poder, ajusteDe(p, "lanca_raios").poder];
      segura(VARINHA_ITEM);
      check("magia leve rende mais na varinha", ajusteDe(p, "orbe").poder / areaC / (VARINHA.recarga / CAJADO.recarga) > 1.3, `${ajusteDe(p, "orbe").poder.toFixed(2)} x ${areaC.toFixed(2)}`);
      check("magia média é do cajado", poderC / ajusteDe(p, "lanca_raios").poder > 1.5);
      check("a ficha fala de varinha, cajado e do próximo nível", /varinha/i.test(textoFoco("orbe")) && /cajado/i.test(textoFoco("lanca_raios")) && /recarga/.test(textoProximo("orbe", 1)) && !textoProximo("orbe", MAX_NIVEL), `${textoFoco("orbe")} | ${textoProximo("orbe", 1)} | ${textoProximo("orbe", 4)}`);
    } finally {
      cancela(p, "item");
      semRequisito.delete(p.id);
      d().maestria = {};
      log("[simcomeco] fim");
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcomeco") void run();
});
