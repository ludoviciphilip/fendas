/** Conjuração com peso: tempos, golpe que desfaz, o que não desfaz, mana e contínuas. scriptevent fendas:simconjuracao (SÓ no mundo de teste) */
import { pontaDoJorro } from "../magia/continuas";
import { CAJADO } from "../magia/varinhas_dados";
import { Entity, EquipmentSlot, ItemStack, system } from "@minecraft/server";
import { semRequisito } from "../build/memory";
import { ABILITIES, castSelected } from "../classes/abilities";
import { tryDodge } from "../combat/combat";
import { getRT, maxMp } from "../combat/state";
import { CONJ, CONJ_T } from "../core/camadas";
import { getData } from "../core/data";
import { LINHA_SUBTITULO, dealDamage, health, log, quebraLinhas } from "../core/util";
import { barreiraTeste, escudoDe } from "../magia/barreiras_magias";
import { abencoa, temBencao } from "../magia/bencaos";
import { noRitmo, cancela, conjuracaoDe, encerraSustentada, estaConjurando, sustentando } from "../magia/conjuracao";
import { bolhaDe } from "../magia/elementos";
import { FORCA_DE, TEMPOS, forcaDe } from "../magia/forcas";
import { paraEfeitos } from "../magia/formas";
import { palco, wait } from "./sim_poderes_shadar";

const MAGIAS = ["orbe", "labareda", "muralha_chamas", "meteoro", "barreira_arcana", "bolha", "rajada_fogo", "jato_glacial", "corrente_raios", "mare"];

async function run() {
  await palco("conjuracao", "herdeiro", 7900, async (T) => {
    const { check, p, C } = T;
    semRequisito.add(p.id);
    const semTabela = [...ABILITIES.values()].filter((a) => a.mp && !a.racial && !FORCA_DE[a.id]).map((a) => a.id);
    check("toda magia tem força na tabela", !semTabela.length, semTabela.join(","));

    const prepara = (id: string) => {
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_erudito", 1));
      const d = getData(p), r = getRT(p);
      d.equip = [...MAGIAS];
      d.abilSel = { ...(d.abilSel ?? {}), cajado: id };
      d.bonus.men = 40;
      r.mp = maxMp(d);
      r.cd.delete(id);
    };
    /** começa a conjurar e devolve a mana gasta desde então */
    const comeca = (id: string) => {
      prepara(id);
      const antes = getRT(p).mp;
      castSelected(p);
      return () => antes - getRT(p).mp;
    };
    const limpa = async () => {
      cancela(p, "esquiva");
      encerraSustentada(p);
      T.limpa();
      paraEfeitos();
      barreiraTeste.limpa();
      await T.poe(T.eu, 0, 0);
      await T.olha({ x: C.x, y: C.y + 1.6, z: C.z + 10 });
      await wait(25); // passa a espera de quem foi interrompido
    };
    const golpe = (de: Entity, n = 4) => dealDamage(p, n, de, "entityAttack");

    try {
      // ---- tempos ----
      for (const id of ["barreira_arcana", "orbe", "labareda", "muralha_chamas", "meteoro"]) {
        await limpa();
        const t = noRitmo(TEMPOS[forcaDe(id)], CAJADO.tempo);
        const gasto = comeca(id);
        await wait(t - 2);
        // a propriedade só muda no passo seguinte ao que a pediu
        const acesa = Number(p.getProperty(CONJ));
        check(`${id}: a aura acende`, acesa > 0, String(acesa));
        check(`${id}: o cliente sabe quanto dura`, p.getProperty(CONJ_T) === t, `${p.getProperty(CONJ_T)} de ${t}`);
        check(`${id}: ainda conjurando em ${t - 2}`, estaConjurando(p) && gasto() < 1, gasto().toFixed(1));
        await wait(4);
        check(`${id}: saiu depois de ${t}`, !estaConjurando(p) && gasto() > ABILITIES.get(id)!.mp! * 0.5 && p.getProperty(CONJ) === 0, gasto().toFixed(1));
        check(`${id}: clarão ao soltar`, p.getProperty(CONJ_T) === 201 + acesa - 1, `${p.getProperty(CONJ_T)} (aura ${acesa})`);
        await wait(9);
        check(`${id}: não sobra nada`, p.getProperty(CONJ) === 0 && p.getProperty(CONJ_T) === 0, `${p.getProperty(CONJ)} ${p.getProperty(CONJ_T)}`);
      }

      // ---- a cada tick: acende no primeiro, apaga no tick em que a mana sai ----
      await limpa();
      let pago = comeca("labareda");
      await wait(2);
      check("acende em 2 ticks", Number(p.getProperty(CONJ)) > 0 && p.getProperty(CONJ_T) === noRitmo(TEMPOS.media, CAJADO.tempo), `${p.getProperty(CONJ)} ${p.getProperty(CONJ_T)}`);
      for (let i = 0; i < 40 && pago() < 1; i++) await wait(1);
      await wait(1);
      check("apaga junto com o soltar", p.getProperty(CONJ) === 0 && Number(p.getProperty(CONJ_T)) > 200, `${p.getProperty(CONJ)} ${p.getProperty(CONJ_T)}`);

      // ---- cancelada: apaga na hora, sem clarão e sem acender depois ----
      await limpa();
      comeca("meteoro");
      await wait(10);
      cancela(p, "item");
      await wait(2);
      check("cancelada: apaga na hora", p.getProperty(CONJ) === 0 && p.getProperty(CONJ_T) === 0, `${p.getProperty(CONJ)} ${p.getProperty(CONJ_T)}`);
      await wait(TEMPOS.suprema + 10);
      check("cancelada: nada volta depois", p.getProperty(CONJ) === 0 && p.getProperty(CONJ_T) === 0, `${p.getProperty(CONJ)} ${p.getProperty(CONJ_T)}`);

      // ---- golpe desfaz ----
      await limpa();
      let e = await T.alvo(0, 6);
      let gasto = comeca("meteoro");
      await wait(10);
      golpe(e);
      await wait(3);
      check("golpe: desfaz sem cobrar", !estaConjurando(p) && gasto() < 1 && p.getProperty(CONJ) === 0 && p.getProperty(CONJ_T) === 0, gasto().toFixed(1));
      check("golpe: espera um instante", (getRT(p).cd.get("meteoro") ?? 0) - system.currentTick <= 20);
      check("golpe: a lentidão sai", !p.getEffect("slowness"));

      // ---- dano parado não desfaz ----
      for (const [nome, causa] of [["veneno", "magic"], ["fogo", "fireTick"], ["murchar", "wither"], ["fome", "starve"], ["lava", "lava"]]) {
        await limpa();
        comeca("meteoro");
        await wait(10);
        const v = health(p)!.currentValue;
        p.applyDamage(2, { cause: causa as never });
        await wait(3);
        check(`${nome}: não desfaz`, estaConjurando(p), `vida ${v} -> ${health(p)!.currentValue}`);
      }

      // ---- golpe absorvido ----
      await limpa();
      e = await T.alvo(0, 6);
      comeca("barreira_arcana");
      await wait(12);
      comeca("meteoro");
      await wait(10);
      golpe(e);
      await wait(3);
      check("barreira: golpe absorvido não desfaz", estaConjurando(p) && !!escudoDe(p));

      await limpa();
      e = await T.alvo(0, 6);
      comeca("bolha");
      await wait(12);
      check("bolha: erguida", !!bolhaDe(p));
      comeca("meteoro");
      await wait(10);
      const v0 = health(p)!.currentValue;
      golpe(e);
      await wait(3);
      check("bolha: engole o golpe e não desfaz", estaConjurando(p) && health(p)!.currentValue >= v0, `${v0} -> ${health(p)!.currentValue}`);
      await wait(12);
      golpe(e, 200);
      await wait(4);
      check("bolha: o golpe que estoura também é engolido", !bolhaDe(p) && health(p)!.currentValue >= v0);

      await limpa();
      e = await T.alvo(0, 6);
      p.addEffect("absorption", 400, { amplifier: 3, showParticles: false });
      comeca("meteoro");
      await wait(10);
      golpe(e, 3);
      await wait(3);
      check("escudo de absorção: não desfaz", estaConjurando(p));
      p.removeEffect("absorption");

      // ---- barreira antes da Vigília ----
      await limpa();
      e = await T.alvo(0, 6);
      p.setDynamicProperty("fendas:vigilia", 0);
      abencoa(p, "vigilia");
      comeca("bolha");
      await wait(12);
      golpe(e, 9999);
      await wait(4);
      check(`Vigília: não se gasta no golpe que a barreira segura`, temBencao(p, "vigilia"));

      // ---- esquiva ----
      await limpa();
      gasto = comeca("meteoro");
      await wait(10);
      getRT(p).st = 100;
      tryDodge(p);
      await wait(3);
      check("esquiva: desiste sem cobrar", !estaConjurando(p) && gasto() < 1);

      // ---- jorro preso ao corpo ----
      const jorro = () => Number(p.getProperty("fendas:jorro") ?? -1);
      const soltos = () => p.dimension.getEntities({ location: p.location, maxDistance: 24 }).filter((x) => /vfx_mg_(rajada|jato_gelo|feixe_raio|mare)$/.test(x.typeId)).length;
      p.setDynamicProperty("fendas:camMode", "acao");
      for (const [i, id] of ["rajada_fogo", "jato_glacial", "corrente_raios", "mare"].entries()) {
        await limpa();
        comeca(id);
        await wait(noRitmo(conjuracaoDe(id).tempo, CAJADO.tempo) + 6);
        check(`${id}: sai do corpo, sem efeito solto`, jorro() === i + 1 && soltos() === 0, `jorro ${jorro()} soltos ${soltos()} longe ${p.getProperty("fendas:jorro_longe")}`);
        await limpa();
        await wait(4);
        check(`${id}: apaga ao encerrar`, jorro() === 0, `${jorro()}`);
      }
      p.setDynamicProperty("fendas:camMode", undefined);
      await limpa();
      comeca("jato_glacial");
      await wait(noRitmo(conjuracaoDe("jato_glacial").tempo, CAJADO.tempo) + 6);
      check("câmera padrão: também no corpo, sem efeito solto", jorro() === 2 && soltos() === 0, `jorro ${jorro()} soltos ${soltos()}`);
      // o desenho nasce na ponta do cajado na mão, não no meio da tela
      const ponta = pontaDoJorro(p, "mg_jato_gelo", p.getViewDirection());
      const rel = { x: ponta.x - p.location.x, y: ponta.y - p.location.y, z: ponta.z - p.location.z };
      const dir = p.getViewDirection();
      const boca = { x: p.getHeadLocation().x + dir.x * 0.9, y: p.getHeadLocation().y + dir.y * 0.9 - 0.55, z: p.getHeadLocation().z + dir.z * 0.9 };
      const fora = Math.hypot(ponta.x - boca.x, ponta.y - boca.y, ponta.z - boca.z);
      check("contínua: a ponta vem da tabela do cajado", Math.hypot(rel.x, rel.z) < 2.5 && rel.y > 0.3 && rel.y < 3 && fora > 0.2, `rel ${rel.x.toFixed(2)} ${rel.y.toFixed(2)} ${rel.z.toFixed(2)} fora ${fora.toFixed(2)}`);
      await limpa();

      // ---- avisos na tela ----
      const longo = "§7Forte dos Bandidos derrotado — a área poderá ser refeita em §ealguns dias§7, se o grupo quiser voltar";
      const linhas = quebraLinhas(longo, LINHA_SUBTITULO).split("\n");
      const limpo = (t: string) => t.replace(/§./g, "");
      check("aviso longo cabe na tela, sem perder palavra nem cor", linhas.length > 1 && linhas.every((l) => limpo(l).length <= LINHA_SUBTITULO && l.startsWith("§")) && linhas.map(limpo).join(" ") === limpo(longo), linhas.join(" | "));
      check("aviso curto não muda", quebraLinhas("§7O cerco nunca terminou.", LINHA_SUBTITULO) === "§7O cerco nunca terminou.");

      // ---- contínuas ----
      for (const id of ["rajada_fogo", "jato_glacial", "corrente_raios", "mare"]) {
        await limpa();
        e = await T.alvo(0, 4);
        health(e)!.resetToMaxValue();
        await T.olha(e);
        comeca(id);
        await wait(noRitmo(conjuracaoDe(id).tempo, CAJADO.tempo) + 2);
        let quedas = 0;
        let antes = T.vida(e);
        for (let i = 0; i < 20; i++) {
          await wait(2);
          const v = T.vida(e);
          if (v < antes) quedas++;
          antes = v;
        }
        // a Maré existe para empurrar: com o alvo longe, um golpe basta
        const d = Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z);
        check(`${id}: sustentada e fere em passos`, sustentando(p) === id && quedas >= (id === "mare" ? 1 : 2), `${quedas} quedas em 2 s, alvo a ${d.toFixed(1)}`);
        if (id === "mare") check("mare: empurra o alvo", d > 5, d.toFixed(1));
        const m = getRT(p).mp;
        await wait(20);
        // o clarão de soltar passa e a aura de quem sustenta fica
        check(`${id}: aura fica enquanto sustenta`, Number(p.getProperty(CONJ)) > 0 && p.getProperty(CONJ_T) === 0, `${p.getProperty(CONJ)} ${p.getProperty(CONJ_T)}`);
        check(`${id}: gasta mana por segundo`, getRT(p).mp < m - 5, (m - getRT(p).mp).toFixed(1));
        golpe(e);
        await wait(3);
        check(`${id}: para com golpe`, !sustentando(p));
        await limpa();
        comeca(id);
        await wait(noRitmo(conjuracaoDe(id).tempo, CAJADO.tempo) + 2);
        getRT(p).mp = 0.2;
        await wait(3);
        check(`${id}: para sem mana`, !sustentando(p) && p.getProperty(CONJ) === 0);
      }
    } finally {
      encerraSustentada(p);
      barreiraTeste.limpa();
      semRequisito.delete(p.id);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simconjuracao") void run().catch((e) => log("ERRO [simconjuracao]", String(e), (e as Error).stack ?? ""));
});
