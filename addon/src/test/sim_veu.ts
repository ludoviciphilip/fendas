/** Véu de Aprendiz: a barreira das origens mágicas. scriptevent fendas:simveu (SÓ no mundo de teste) */
import { VARINHA, CAJADO } from "../magia/varinhas_dados";
import { Entity, EntityDamageCause, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { SKILLS, canUse, migrate, originKit } from "../build/memory";
import { CATALYSTS, fits, potenciaDe } from "../build/scaling";
import { abilitiesFor, castSelected, handSet } from "../classes/abilities";
import { total, applyVigor, getRT, maxMp, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, log, now } from "../core/util";
import { bardoTeste, tocar } from "../magia/bardo";
import { barreiraTeste, escudoDe } from "../magia/barreiras_magias";
import { noRitmo, cancela, conjuracaoDe, estaConjurando } from "../magia/conjuracao";
import { BARREIRA } from "../core/camadas";
import { bolhaDe } from "../magia/elementos";
import { paraEfeitos } from "../magia/formas";
import { RECARGA_VEU, MAX_NIVEL, Via, defineNivel, efeitoDe, textoDaMagia } from "../magia/maestria";
import { reflexoTeste } from "../magia/reflexo";
import { veuDe, veuTeste } from "../magia/veu";
import { VEU, golpesDoVeu, reservaDoVeu } from "../magia/veu_dados";
import { ficha } from "../ui/ficha";
import { SHOP_FICHA, linhaDaLoja, prateleiras } from "../ui/menu";
import { palco, wait } from "./sim_poderes_shadar";

const ORIGENS = ["mago", "feiticeiro", "bruxo", "druida", "bardo"];
const ARCANA = "barreira_arcana";

async function run() {
  await palco("veu", "herdeiro", 14600, async (T) => {
    const { check, p, C } = T;
    const eq = p.getComponent("minecraft:equippable")!;
    const mao = (id: string) => eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack(id, 1));

    const limpa = async () => {
      cancela(p, "esquiva");
      T.limpa();
      paraEfeitos();
      barreiraTeste.limpa();
      veuTeste.limpa();
      bolhaDe(p)?.sai(false);
      await T.poe(T.eu, 0, 0);
      await T.poe(T.amigo, -12, -12);
      await wait(12);
    };
    /** inimigo cujo golpe de N chega como N: desconta os 50% a mais do Difícil e o que o Vigor reduz */
    const alvo = async (x: number, z: number) => {
      const e = await T.alvo(x, z);
      const red = Math.min(0.25, 0.01 * (total(getData(p), "vig") - 1));
      e.setDynamicProperty("fendas:dmgmul", 1 / (1.5 * (1 - red)));
      return e;
    };
    /** lança a magia escolhida pelo caminho de verdade e espera a conjuração */
    const lanca = async (id: string) => {
      const d = getData(p), r = getRT(p), hs = handSet(p)!;
      if (!d.equip!.includes(id)) d.equip = [id, ...d.equip!];
      d.abilSel = { ...(d.abilSel ?? {}), [hs.set]: id };
      r.cd.delete(id);
      Object.assign(r, { mp: maxMp(d), st: maxSt(d), exhaustedUntil: 0, dodgeUntil: 0, livreEm: 0 });
      const antes = r.mp;
      castSelected(p);
      await wait(noRitmo(conjuracaoDe(id).tempo, CAJADO.tempo) + 3);
      return antes - r.mp;
    };
    /** golpe de um inimigo; devolve a vida perdida (a vida volta ao cheio antes) */
    const golpe = async (de: Entity | undefined, dano: number, causa: EntityDamageCause = EntityDamageCause.entityAttack) => {
      // passa a janela de "mesmo ataque" e a de invulnerabilidade do jogo, e espera a vida parar de subir
      await wait(14);
      T.cura();
      await wait(3);
      const antes = T.vida(p);
      if (antes <= 0) check("o boneco está vivo para a medida", false);
      if (causa === EntityDamageCause.entityAttack) dealDamage(p, dano, de!, "entityAttack");
      else p.applyDamage(dano, { cause: causa });
      await wait(2);
      return antes - T.vida(p);
    };
    /** bate até o véu cair e soma o que ele segurou; `semNada` é a vida que o mesmo golpe tira sem véu */
    const esvazia = async (e: Entity, semNada: number, forca = 12) => {
      let soma = 0, n = 0;
      while (veuDe(p) && n < 8) {
        soma += semNada - (await golpe(e, forca));
        n++;
      }
      return { soma, n };
    };
    /** personagem novo da origem, no nível 1, com o kit nas mãos */
    const nasce = async (cls: string) => {
      setClass(p, cls);
      const d = getData(p);
      Object.assign(d, { learned: undefined, equip: undefined, maestria: undefined, abilSel: undefined, originKit: true });
      eq.setEquipment(EquipmentSlot.Mainhand, undefined);
      eq.setEquipment(EquipmentSlot.Offhand, undefined);
      for (const it of originKit(cls)) {
        if (CATALYSTS[it.typeId]) eq.setEquipment(EquipmentSlot.Mainhand, it);
        else if (it.typeId.startsWith("fendas:artefato_")) eq.setEquipment(EquipmentSlot.Offhand, it);
      }
      migrate(p);
      // vida de sobra para as medidas: no nível 1 um golpe de 22 mataria o boneco
      d.bonus.vig = 14;
      applyVigor(p);
      await wait(20);
      return d;
    };

    try {
      // ---- as cinco origens ----
      for (const cls of ORIGENS) {
        await limpa();
        const d = await nasce(cls);
        const kit = eq.getEquipment(EquipmentSlot.Mainhand)?.typeId ?? "";
        check(`${cls}: começa sabendo e com o Véu memorizado`, !!d.learned?.includes(VEU.id) && !!d.equip?.includes(VEU.id), `${d.learned} / ${d.equip}`);
        check(`${cls}: o kit (${kit}) lista o Véu`, abilitiesFor(p).some((a) => a.id === VEU.id), abilitiesFor(p).map((a) => a.id).join());
        check(`${cls}: sem atributo que falte`, !canUse(p, VEU.id).why, canUse(p, VEU.id).why);
        const gasto = await lanca(VEU.id);
        check(`${cls}: lança com o próprio kit e paga a mana`, veuDe(p)?.restam === 1 && gasto > VEU.mana * 0.5, `restam ${veuDe(p)?.restam}, mana ${gasto.toFixed(1)}`);
        check(`${cls}: a recarga só conta depois do véu`, (getRT(p).cd.get(VEU.id) ?? 0) - now() > VEU.dura, `${(getRT(p).cd.get(VEU.id) ?? 0) - now()}`);
        check(`${cls}: não abre reflexo`, !reflexoTeste.abertas.has(p.id));
        check(`${cls}: o véu é camada no corpo, com 1 fita`, p.getProperty(BARREIRA) === 1, `${p.getProperty(BARREIRA)}`);

        if (cls === "bardo") {
          // o violino toca pelo clique e lança pelo botão de usar: um não pode atrapalhar o outro
          bardoTeste.compasso.clear();
          getRT(p).livreEm = 0;
          tocar(p, false);
          await wait(6);
          check("bardo: toca o acorde com o véu de pé", !!bardoTeste.compasso.get(p.id) && !!veuDe(p));
          veuTeste.limpa();
          getRT(p).cd.clear();
          d.abilSel = { ...(d.abilSel ?? {}), instrumento: VEU.id };
          castSelected(p);
          const antes = bardoTeste.compasso.get(p.id)?.t;
          await wait(1);
          tocar(p, false);
          check("bardo: clique durante a conjuração não toca nem a desfaz", estaConjurando(p) && bardoTeste.compasso.get(p.id)?.t === antes);
          await wait(8);
          check("bardo: o véu sai depois do clique ignorado", !!veuDe(p));
        }
      }

      await limpa();
      await nasce("paladino");
      check("paladino: não começa com o Véu", !getData(p).learned!.includes(VEU.id), `${getData(p).learned}`);

      // ---- golpes, reserva e teto ----
      await nasce("mago");
      const d = getData(p);
      d.bonus.men = 40;
      for (let n = 1; n <= MAX_NIVEL; n++) {
        await limpa();
        const e = await alvo(0, 6);
        defineNivel(p, VEU.id, n);
        const golpes = golpesDoVeu(n), reserva = reservaDoVeu(n);
        const [s8, s12, s14, s22] = [await golpe(e, 8), await golpe(e, 12), await golpe(e, 14), await golpe(e, 22)];
        await lanca(VEU.id);
        check(`maestria ${n}: começa com ${golpes} golpe(s) e ${reserva} de reserva`, veuDe(p)?.restam === golpes && veuDe(p)?.reserva === reserva, `${veuDe(p)?.restam} ${veuDe(p)?.reserva}`);
        const oito = await golpe(e, 8);
        check(`maestria ${n}: golpe de 8 no véu cheio não tira vida`, s8 > 0 && oito < 0.01, `sem ${s8.toFixed(2)}, com ${oito.toFixed(2)}`);

        // golpes fracos: acabam os golpes antes da reserva, e cada um gasta um
        await lanca(VEU.id);
        let segurados = 0;
        while (veuDe(p) && segurados < 6) {
          const perdeu = await golpe(e, 2);
          if (perdeu > 0.01) break;
          segurados++;
        }
        const depois = await golpe(e, 2);
        check(`maestria ${n}: golpes fracos rasgam em ${golpes}`, segurados === golpes && !veuDe(p) && depois > 0, `segurou ${segurados}, depois ${depois}`);
        check(`maestria ${n}: depois de rasgar a recarga é curta`, (getRT(p).cd.get(VEU.id) ?? 0) - now() <= VEU.cd * RECARGA_VEU[n - 1] * CAJADO.recarga + 2, `${(getRT(p).cd.get(VEU.id) ?? 0) - now()}`);
        check(`maestria ${n}: o texto diz golpes e dano`, textoDaMagia(VEU.id, n).includes(`segura ${golpes} golpe`) && textoDaMagia(VEU.id, n).includes(`até ${reserva} de dano`), textoDaMagia(VEU.id, n));

        await lanca(VEU.id);
        const catorze = await golpe(e, 14);
        check(`maestria ${n}: do golpe de 14 passa só o resto`, Math.abs(s14 - catorze - Math.min(reserva, s14)) < 0.3, `sem ${s14.toFixed(2)}, passou ${catorze.toFixed(2)}`);
        veuTeste.limpa();

        await lanca(VEU.id);
        const { soma } = await esvazia(e, s12);
        check(`maestria ${n}: o total segurado é a reserva`, Math.abs(soma - reserva) < 0.3, `${soma.toFixed(2)} de ${reserva}`);

        await lanca(VEU.id);
        const enorme = await golpe(e, 22);
        check(`maestria ${n}: um golpe enorme rasga tudo`, !veuDe(p) && Math.abs(s22 - enorme - reserva) < 0.3, `sem ${s22.toFixed(2)}, passou ${enorme.toFixed(2)}, restam ${veuDe(p)?.restam}`);
      }

      // o total segurado de verdade contra a Arcana de verdade, mesma maestria, mesmo catalisador e os dois caminhos
      d.attr.int = 12;
      for (const cat of ["fendas:cajado_aprendiz", "fendas:varinha_aprendiz"])
        for (const via of ["a", "b"] as Via[]) {
          await limpa();
          const e = await alvo(0, 6);
          mao(cat);
          for (const id of [VEU.id, ARCANA]) {
            d.learned = [...new Set([...d.learned!, id])];
            defineNivel(p, id, MAX_NIVEL);
            d.maestria![id].via = via;
          }
          await lanca(ARCANA);
          const arcana = escudoDe(p)?.max ?? 0;
          barreiraTeste.limpa();
          // três golpes médios: o total com os três gastos
          const semNada = await golpe(e, 5);
          await lanca(VEU.id);
          const { soma, n } = await esvazia(e, semNada, 5);
          check(`teto ${cat.slice(7)} caminho ${via}: o Véu segura menos que a Arcana`, n === 3 && soma > 0 && soma < arcana, `véu ${soma.toFixed(2)} em ${n}, arcana ${arcana.toFixed(2)}`);
        }

      // a conta para todo catalisador que lança a Arcana, no INT mínimo dela (o pior caso)
      const tabela: string[] = [];
      let fura = "";
      for (const c of Object.values(CATALYSTS).filter((c) => fits(c, "feitico")))
        for (let n = 1; n <= MAX_NIVEL; n++)
          for (const via of [undefined, "a", "b"] as (Via | undefined)[]) {
            const arcana = SKILLS[ARCANA].base * potenciaDe(p, c) * efeitoDe(ARCANA, n, via).poder * (c.kind === "varinha" ? VARINHA.poderLeve : 1);
            const veu = reservaDoVeu(n);
            if (veu >= arcana) fura = `${c.id} m${n} ${via}: ${veu} >= ${arcana.toFixed(2)}`;
            if (!via) tabela.push(`${c.id.slice(7)} m${n}: véu ${veu} / arcana ${arcana.toFixed(1)}`);
          }
      log("[simveu] tabela", tabela.join(" | "));
      check("teto: abaixo da Arcana em todo catalisador, nível e caminho", !fura, fura);

      // ---- sobrecarga não aumenta o véu ----
      await limpa();
      await nasce("feiticeiro");
      {
        const e = await alvo(0, 6);
        const semNada = await golpe(e, 12);
        getRT(p).overcharge = 5;
        getRT(p).overchargeDecay = now() + 400;
        await lanca(VEU.id);
        p.extinguishFire(true); // a descarga da sobrecarga queima: o fogo atrapalharia a conta
        const { soma } = await esvazia(e, semNada);
        check("sobrecarga: o véu segura o mesmo", Math.abs(soma - reservaDoVeu(1)) < 0.3, soma.toFixed(2));
      }

      // ---- golpes em sequência do mesmo ataque ----
      await nasce("mago");
      getData(p).bonus.men = 40;
      defineNivel(p, VEU.id, 3);
      await limpa();
      {
        const e = await alvo(0, 6), outro = await alvo(2, 6);
        await lanca(VEU.id);
        await wait(14);
        T.cura();
        await wait(3);
        let h = T.vida(p);
        dealDamage(p, 3, e, "entityAttack");
        await wait(3);
        dealDamage(p, 3, e, "entityAttack");
        await wait(2);
        check("mesmo ataque: gasta um só", veuDe(p)?.restam === 1, `${veuDe(p)?.restam}`);
        check("mesmo ataque: os dois saem da mesma reserva", h - T.vida(p) < 0.01 && Math.abs((veuDe(p)?.reserva ?? 0) - (reservaDoVeu(3) - 6)) < 0.3, `perdeu ${(h - T.vida(p)).toFixed(2)}, reserva ${veuDe(p)?.reserva}`);
        h = T.vida(p);
        dealDamage(p, 3, outro, "entityAttack");
        await wait(2);
        check("outro atacante gasta outro golpe", !veuDe(p) && h - T.vida(p) < 0.01, `${veuDe(p)?.restam} ${(h - T.vida(p)).toFixed(2)}`);
      }

      await limpa();
      {
        const e = await alvo(0, 6);
        await lanca(VEU.id);
        await wait(14);
        T.cura();
        await wait(3);
        const h = T.vida(p);
        dealDamage(p, 8, e, "entityAttack");
        await wait(3);
        dealDamage(p, 8, e, "entityAttack");
        await wait(2);
        check("mesmo ataque: a reserva acaba com fitas sobrando e o véu se rasga", !veuDe(p) && Math.abs(h - T.vida(p) - (16 - reservaDoVeu(3))) < 0.3, `perdeu ${(h - T.vida(p)).toFixed(2)}, restam ${veuDe(p)?.restam}`);
      }

      // ---- dano contínuo, vazio e /kill ----
      await limpa();
      {
        const e = await alvo(0, 6);
        await lanca(VEU.id);
        const cheio = veuDe(p)?.restam;
        for (const causa of [EntityDamageCause.fireTick, EntityDamageCause.starve, EntityDamageCause.wither, EntityDamageCause.drowning, EntityDamageCause.magic, EntityDamageCause.void]) {
          const perdeu = await golpe(e, 2, causa);
          check(`${causa}: passa direto e não gasta o véu`, perdeu > 0 && veuDe(p)?.restam === cheio, `perdeu ${perdeu}, restam ${veuDe(p)?.restam}`);
        }
        T.cura();
        const antes = T.vida(p);
        p.addEffect("fatal_poison", 60, { amplifier: 1 });
        await wait(50);
        p.removeEffect("fatal_poison");
        check("veneno: fere e não gasta o véu", T.vida(p) < antes && veuDe(p)?.restam === cheio, `${antes} -> ${T.vida(p)}, restam ${veuDe(p)?.restam}`);
      }

      // ---- não desfaz a conjuração ----
      await limpa();
      {
        const e = await alvo(0, 6);
        await lanca(VEU.id);
        const d2 = getData(p);
        d2.attr.int = 40;
        d2.learned = [...new Set([...d2.learned!, "meteoro"])];
        d2.equip = [VEU.id, "meteoro"];
        d2.abilSel = { ...(d2.abilSel ?? {}), [handSet(p)!.set]: "meteoro" };
        await wait(14);
        Object.assign(getRT(p), { mp: maxMp(d2) });
        getRT(p).cd.delete("meteoro");
        castSelected(p);
        await wait(8);
        const era = estaConjurando(p);
        dealDamage(p, 3, e, "entityAttack");
        await wait(3);
        check("golpe segurado inteiro não desfaz a conjuração", era && estaConjurando(p), `${era} ${estaConjurando(p)}`);
        cancela(p, "esquiva");
      }

      // ---- não se soma ----
      await limpa();
      {
        const d2 = getData(p);
        d2.attr.int = 20;
        d2.learned = [...new Set([...d2.learned!, ARCANA, "bolha"])];
        for (const outra of [ARCANA, "bolha"]) {
          const de = () => (outra === ARCANA ? !!escudoDe(p) : !!bolhaDe(p));
          await lanca(VEU.id);
          await lanca(outra);
          check(`${outra} toma o lugar do véu`, de() && !veuDe(p), `${de()} ${!!veuDe(p)}`);
          check(`${outra}: o desenho no corpo troca`, p.getProperty(BARREIRA) === (outra === "bolha" ? 4 : 5), `${p.getProperty(BARREIRA)}`);
          await lanca(VEU.id);
          check(`o véu toma o lugar de ${outra}`, !de() && !!veuDe(p), `${de()} ${!!veuDe(p)}`);
        }
        veuDe(p)!.ate = now() + 4;
        await wait(12);
        check("o véu some quando o tempo acaba", !veuDe(p) && p.getProperty(BARREIRA) === 0, `${p.getProperty(BARREIRA)}`);
      }

      // ---- personagem que já existia ----
      for (const cls of ORIGENS) {
        setClass(p, cls);
        const d2 = getData(p);
        d2.learned = ["orbe"];
        d2.equip = ["orbe"];
        migrate(p);
        check(`${cls} antigo: aprende e memoriza`, d2.learned.includes(VEU.id) && d2.equip.includes(VEU.id) && d2.equip[0] === "orbe", `${d2.learned} / ${d2.equip}`);
        d2.learned = ["orbe", "luz", "bosque"];
        d2.equip = ["orbe", "luz", "bosque"];
        d2.memStones = 0;
        migrate(p);
        migrate(p);
        check(`${cls} antigo sem vaga: só aprende, uma vez`, d2.learned.filter((x) => x === VEU.id).length === 1 && d2.equip.join() === "orbe,luz,bosque", `${d2.learned} / ${d2.equip}`);
      }

      // ---- loja e ficha ----
      check("Mercador: o Véu é barato", linhaDaLoja(`skill:${VEU.id}`)?.preco === VEU.preco, `${linhaDaLoja(`skill:${VEU.id}`)?.preco}`);
      check("Mercador enxuto (chave ligada) ainda vende o Véu", prateleiras(p).some((g) => g.linhas.some((i) => SHOP_FICHA[i] === `skill:${VEU.id}`)));
      getData(p).maestria = undefined;
      const texto = ficha(p, `skill:${VEU.id}`);
      check("ficha: mostra os golpes de agora e do próximo", texto.includes("segura 1 golpe") && texto.includes("segura 2 golpes"), JSON.stringify(texto));
    } finally {
      barreiraTeste.limpa();
      veuTeste.limpa();
      log("[simveu] fim dos casos em", world.getDimension("overworld").id, C.x);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simveu") void run().catch((e) => log("ERRO [simveu]", String(e), (e as Error).stack ?? ""));
});
