/** Barreiras e milagres de selo. scriptevent fendas:simselos (SÓ no mundo de teste) */
import { CAJADO } from "../magia/varinhas_dados";
import { Entity, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { semRequisito } from "../build/memory";
import { ABILITIES, castSelected } from "../classes/abilities";
import { getMarks } from "../combat/combat";
import { applyVigor, getRT, maxMp } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, health, living, log, now } from "../core/util";
import { barreiraTeste, escudoDe } from "../magia/barreiras_magias";
import { noRitmo, conjuracaoDe, encerraSustentada, estaConjurando, sustentando } from "../magia/conjuracao";
import { paraEfeitos } from "../magia/formas";
import { COLUNA_RAIO, SENTENCA_DURA, colunaEm, hinoDe, penaDe, selosTeste, veladoAte } from "../magia/selos";
import { palco, wait } from "./sim_poderes_shadar";

const MAGIAS = ["barreira_arcana", "juramento_luz", "coluna_aurora", "sudario_sombra", "hino_guerra", "sentenca", "lamento", "ultimo_canto"];

async function run() {
  await palco("selos", "herdeiro", 7400, async (T) => {
    const { check, p, amigo, dim, C } = T;
    const q = amigo.p;
    semRequisito.add(p.id);

    /** solta pelo caminho de verdade e espera o tempo de conjuração da magia */
    const lanca = async (id: string, extra = 3, durante?: () => Promise<void>) => {
      const mao = id === "barreira_arcana" ? "fendas:cajado_aprendiz" : "fendas:selo_sagrado";
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack(mao, 1));
      const d = getData(p), r = getRT(p);
      d.equip = [...MAGIAS];
      d.abilSel = { ...(d.abilSel ?? {}), [id === "barreira_arcana" ? "cajado" : "selo"]: id };
      d.bonus.men = 40;
      r.mp = maxMp(d);
      r.cd.delete(id);
      const antes = r.mp;
      castSelected(p);
      await durante?.();
      // a mana sai na soltura e volta a encher depois: a conta é feita logo em seguida
      await wait(noRitmo(conjuracaoDe(id).tempo, CAJADO.tempo) + 2);
      check(`${id}: cobra mana`, antes - r.mp > ABILITIES.get(id)!.mp! * 0.5, `${(antes - r.mp).toFixed(1)} de ${ABILITIES.get(id)!.mp}`);
      await wait(Math.max(0, extra - 2));
    };
    const limpa = async () => {
      encerraSustentada(p);
      T.limpa();
      paraEfeitos();
      barreiraTeste.limpa();
      selosTeste.hinos.clear();
      selosTeste.penas.clear();
      await T.poe(T.eu, 0, 0);
      await T.poe(amigo, -8, -8);
      await wait(12);
    };
    const vida = T.vida;
    /** golpe de um inimigo num jogador; devolve a vida perdida */
    const golpe = async (em: typeof p, de: Entity, dano: number) => {
      // a cura do preparo pode ainda estar subindo a vida: espera ela parar, ou a conta sai negativa
      for (let i = 0, v = -1; i < 20 && v !== vida(em); i++) (v = vida(em)), await wait(6);
      await wait(6);
      const vidaMax = () => em.getComponent("minecraft:health")!.effectiveMax;
      const antes = vida(em), max = vidaMax();
      let levou = 0;
      const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
        if (ev.hurtEntity.id === em.id) levou += ev.damage;
      });
      dealDamage(em, dano, de, "entityAttack");
      await wait(2);
      world.afterEvents.entityHurt.unsubscribe(ouve);
      const depois = vida(em);
      if (depois > antes || vidaMax() !== max) log("[simselos] a vida mexeu no golpe:", `${antes}/${max} -> ${depois}/${vidaMax()}, dano ouvido ${levou.toFixed(1)}`);
      return antes - depois;
    };

    try {
      // ---- ganhar Vigor no meio da luta ----
      {
        const d = getData(p);
        applyVigor(p);
        await wait(8);
        T.cura();
        await wait(3);
        const quem = await T.alvo(0, 6);
        await wait(12);
        const v0 = vida(p);
        d.bonus.vig = (d.bonus.vig ?? 0) + 10;
        applyVigor(p);
        dealDamage(p, 4, quem, "entityAttack");
        let menor = v0;
        for (let i = 0; i < 6; i++) (await wait(1), (menor = Math.min(menor, vida(p))));
        const fim = vida(p);
        check("vigor: a vida não despenca enquanto o bônus troca", menor > v0 - 8, `${v0} menor ${menor.toFixed(1)}`);
        check("vigor: o golpe levado na troca não é curado", fim < v0 - 0.5 && fim > v0 - 8, `${v0} -> ${fim.toFixed(1)}`);
        d.bonus.vig -= 10;
        applyVigor(p);
        await wait(8);
      }
      // ---- barreiras ----
      await limpa();
      let e = await T.alvo(0, 6);
      await lanca("barreira_arcana");
      const s = escudoDe(p);
      check("arcana: erguida", !!s && s.resto > 0);
      const antes = s?.resto ?? 0;
      let perdeu = await golpe(p, e, 4);
      check("arcana: segura o golpe", perdeu <= 0 && (escudoDe(p)?.resto ?? antes) < antes, `perdeu ${perdeu}, resta ${escudoDe(p)?.resto}`);
      for (let i = 0; i < 6 && escudoDe(p); i++) await golpe(p, e, 8);
      check("arcana: estoura", !escudoDe(p));
      T.cura();
      perdeu = await golpe(p, e, 4);
      check("arcana: depois de estourar o golpe passa", perdeu > 0, `${perdeu}`);

      // a que estoura no meio do golpe só deixa passar o que não coube nela
      await limpa();
      e = await T.alvo(0, 6);
      const semNada = await golpe(p, e, 8);
      T.cura();
      await lanca("barreira_arcana");
      escudoDe(p)!.resto = 3;
      const comResto = await golpe(p, e, 8);
      check("arcana: estoura no meio e passa só a sobra", !escudoDe(p) && comResto > 0 && Math.abs(semNada - comResto - 3) < 0.3, `sem ${semNada.toFixed(2)}, com 3 de barreira ${comResto.toFixed(2)}`);

      // a magia longa sobrevive ao golpe absorvido
      await limpa();
      e = await T.alvo(0, 6);
      await T.olha(e);
      await lanca("barreira_arcana");
      let v = vida(e);
      await lanca("ultimo_canto", 45, async () => {
        await wait(5);
        const era = estaConjurando(p);
        await golpe(p, e, 6);
        check("arcana: golpe absorvido não desfaz a conjuração", era && estaConjurando(p));
      });
      check("canto: a pena fere", vida(e) < v, `${v} -> ${vida(e)}`);

      await limpa();
      e = await T.alvo(0, 8);
      await T.poe(amigo, 3, 0);
      await lanca("juramento_luz");
      check("juramento: cobre os dois", !!escudoDe(p) && !!escudoDe(q));
      perdeu = await golpe(q, e, 5);
      check("juramento: segura o golpe no amigo", perdeu <= 0, `${perdeu}`);

      // ---- coluna ----
      await limpa();
      e = await T.alvo(0, 7);
      const chefe = await T.alvo(1, 7, true);
      await T.olha({ x: C.x, y: C.y, z: C.z + 7 });
      v = vida(e);
      const vc = vida(chefe);
      await lanca("coluna_aurora", 14);
      const em = colunaEm(p)!;
      const longeDoOlhar = Math.hypot(em.x - C.x, em.z - (C.z + 7));
      const onde = () => `coluna ${(em.x - C.x).toFixed(1)},${(em.y - C.y).toFixed(1)},${(em.z - C.z).toFixed(1)} inimigo ${(e.location.x - C.x).toFixed(1)},${(e.location.z - C.z).toFixed(1)}`;
      check("coluna: sustentada", sustentando(p) === "coluna_aurora");
      check("coluna: pousa onde se olha", longeDoOlhar <= COLUNA_RAIO, onde());
      check("coluna: fere o inimigo", vida(e) < v, `${v} -> ${vida(e)}`);
      check("coluna: fere o chefe", vida(chefe) < vc, `${vc} -> ${vida(chefe)}`);
      const depois = vida(e);
      await wait(30);
      check("coluna: continua ferindo quem está nela", vida(e) < depois, `${depois} -> ${vida(e)} ${onde()}`);
      // o amigo entra onde a coluna está; quem conjurou fica fora e mede o que a vida sobe sozinha
      q.teleport({ x: em.x, y: em.y, z: em.z }, { keepVelocity: false });
      await wait(2);
      for (const x of [p, q]) health(x)!.setCurrentValue(health(x)!.effectiveMax * 0.5);
      const [va, vp] = [vida(q), vida(p)];
      await wait(45);
      const [ganho, fora] = [vida(q) - va, vida(p) - vp];
      const afastado = Math.hypot(q.location.x - em.x, q.location.z - em.z);
      check("coluna: cura o amigo", afastado <= COLUNA_RAIO && ganho > fora + 0.5, `dentro +${ganho.toFixed(2)}, fora +${fora.toFixed(2)}, a ${afastado.toFixed(1)} do centro; ${onde()}`);
      getRT(p).cd.delete("coluna_aurora");
      castSelected(p);
      await wait(4);
      check("coluna: usar de novo encerra", !sustentando(p));

      // ---- sudário ----
      await limpa();
      e = await T.alvo(0, 6);
      const grande = await T.alvo(2, 8, true);
      await T.poe(amigo, -2, 5);
      for (const x of [e, grande]) x.removeEffect("weakness");
      await T.olha({ x: C.x, y: C.y + 1.6, z: C.z + 10 });
      v = vida(e);
      const inteiro = vida(q);
      await lanca("sudario_sombra", 35);
      check("sudário: fere e enfraquece", vida(e) < v && veladoAte(e) > now() && !!e.getEffect("weakness"), `${v} -> ${vida(e)}`);
      check("sudário: cega o comum", selosTeste.cegos.has(e.id) && !!e.getEffect("blindness"));
      check("sudário: não cega o chefe", veladoAte(grande) > now() && !selosTeste.cegos.has(grande.id));
      check("sudário: nada no amigo", vida(q) >= inteiro && !q.getEffect("blindness") && !q.getEffect("weakness"));

      // ---- hino ----
      await limpa();
      await T.poe(amigo, 3, 0);
      e = await T.alvo(0, 6);
      const semHino = await T.fere(e, p, 10);
      const outro = await T.alvo(2, 6);
      await lanca("hino_guerra");
      check("hino: alcança o grupo", !!hinoDe(p) && !!hinoDe(q));
      const comHino = await T.fere(e, p, 10);
      check("hino: fere mais", comHino > semHino, `${semHino.toFixed(1)} -> ${comHino.toFixed(1)}`);
      outro.kill();
      await wait(5);
      check("hino: uma queda soma uma voz", hinoDe(p)?.vozes === 1 && hinoDe(q)?.vozes === 1, `${hinoDe(p)?.vozes} e ${hinoDe(q)?.vozes}`);

      // ---- sentença ----
      for (const eChefe of [false, true]) {
        await limpa();
        const nome = eChefe ? "sentença no chefe" : "sentença";
        e = await T.alvo(0, 7, eChefe);
        await T.olha(e);
        await lanca("sentenca", 16);
        const pena = penaDe(e);
        check(`${nome}: marca`, !!pena);
        for (let i = 0; i < 3; i++) await T.fere(e, p, 20);
        health(e)!.resetToMaxValue();
        const soma = pena?.soma ?? 0;
        check(`${nome}: acumula até o teto`, soma > 0 && soma <= pena!.teto + 0.01, `${soma.toFixed(1)} de ${pena?.teto.toFixed(1)}`);
        v = vida(e);
        await wait(SENTENCA_DURA);
        check(`${nome}: cai no fim`, vida(e) < v && !penaDe(e), `${v} -> ${vida(e)}`);
      }

      // ---- lamento ----
      await limpa();
      e = await T.alvo(0, 4);
      const forte_ = await T.alvo(3, 4, true);
      await T.poe(amigo, -3, 3);
      const am = vida(q);
      await lanca("lamento", 20);
      check("lamento: quebra a postura do comum", getMarks(e).stunUntil > now() - 15, `${getMarks(e).stunUntil - now()}`);
      check("lamento: o chefe não cambaleia de uma vez", getMarks(forte_).stunUntil < now());
      check("lamento: nada no amigo", vida(q) >= am);

      // ---- último canto ----
      await limpa();
      e = await T.alvo(-4, 8);
      const e2 = await T.alvo(5, -6);
      await T.poe(amigo, 3, 0);
      health(q)!.setCurrentValue(health(q)!.effectiveMax * 0.4);
      const [v1, v2, vq] = [vida(e), vida(e2), vida(q)];
      await lanca("ultimo_canto", 55);
      check("canto: alcança todos em volta", vida(e) < v1 && vida(e2) < v2, `${v1} -> ${vida(e)}, ${v2} -> ${vida(e2)}`);
      check("canto: cura o amigo", vida(q) > vq && living(q), `${vq.toFixed(1)} -> ${vida(q).toFixed(1)}`);
    } finally {
      encerraSustentada(p);
      barreiraTeste.limpa();
      selosTeste.hinos.clear();
      selosTeste.penas.clear();
      semRequisito.delete(p.id);
      log("[simselos] fim dos casos em", dim.id);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simselos") void run().catch((e) => log("ERRO [simselos]", String(e), (e as Error).stack ?? ""));
});
