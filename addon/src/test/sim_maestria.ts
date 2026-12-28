/** Maestria de feitiços e habilidades das armaduras de mago. scriptevent fendas:simmaestria (SÓ no mundo de teste) */
import { CAJADO } from "../magia/varinhas_dados";
import { EquipmentSlot, ItemStack, system } from "@minecraft/server";
import { semRequisito } from "../build/memory";
import { castSelected } from "../classes/abilities";
import { launch } from "../combat/projectiles";
import { getRT, maxMp } from "../combat/state";
import { barreiraTeste, escudoDe } from "../magia/barreiras_magias";
import { MANA_VOLTA } from "../magia/reflexo";
import { getData } from "../core/data";
import { dealDamage, health, living, log, now } from "../core/util";
import { ajusteDe } from "../magia/ajustes";
import { amaldicoa, sofre } from "../magia/bencaos";
import { cancela, conjuracaoDe, conjuracaoTeste, encerraSustentada, estaConjurando, noRitmo } from "../magia/conjuracao";
import { paraEfeitos } from "../magia/formas";
import { NIVEIS, MAX_NIVEL, PONTOS, caminhosDe, defineNivel, efeitoDe, ehMagia, escolheVia, maestriaTeste, nivelDe, pontosDe } from "../magia/maestria";
import { kitArmaduras, conjuntoDe } from "../realm/armaduras";
import { CONJUNTOS } from "../realm/armaduras_dados";
import { CICLO_MAX, CONJUNCAO, RAIZ_TEMPO, armMagiaTeste } from "../realm/armaduras_magia";
import { palco, wait } from "./sim_poderes_shadar";

const MAGIAS = ["orbe", "labareda", "lanca_gelo", "barreira_arcana", "meteoro"];

async function run() {
  await palco("maestria", "herdeiro", 8300, async (T) => {
    const { check, p, C } = T;
    semRequisito.add(p.id);
    const d = getData(p), r = getRT(p);
    const eq = p.getComponent("minecraft:equippable")!;
    const prepara = (id: string) => {
      eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_aprendiz", 1));
      d.equip = [...MAGIAS];
      d.learned = [...MAGIAS, "florescer"];
      d.abilSel = { ...(d.abilSel ?? {}), cajado: id };
      d.bonus.men = 40;
      r.mp = maxMp(d);
      r.cd.clear();
    };
    const limpa = async () => {
      cancela(p, "esquiva");
      encerraSustentada(p);
      T.limpa();
      paraEfeitos();
      await T.poe(T.eu, 0, 0);
      await T.olha({ x: C.x, y: C.y + 1.2, z: C.z + 10 });
      await wait(25);
    };
    /** lança e devolve mana gasta e ticks até soltar */
    const lanca = async (id: string) => {
      prepara(id);
      const antes = r.mp, t0 = now();
      castSelected(p);
      while (estaConjurando(p) && now() - t0 < 120) await wait(1);
      return { mana: antes - r.mp, ticks: now() - t0, cd: (r.cd.get(id) ?? 0) - now() };
    };

    try {
      d.maestria = undefined;
      // ---- contas ----
      check("cinco níveis e pontos crescentes", PONTOS.length === MAX_NIVEL && PONTOS.every((x, i) => !i || x > PONTOS[i - 1]));
      check("florescer: a recarga despenca", efeitoDe("florescer", 5).recarga < 0.3, efeitoDe("florescer", 5).recarga.toFixed(2));
      check("técnica de arma não tem maestria", !ehMagia("brado") && ehMagia("orbe"));
      check("as três travessas têm caminhos próprios", ["livro_faminto", "sementes_travessas", "sombra_desobediente"].map((i) => caminhosDe(i).a.nome).join() === "Guloso,Praga,Rancor");

      // ---- pontos só com inimigo por perto ----
      await limpa();
      const a0 = await lanca("orbe");
      await wait(5);
      check("sem inimigo não ensina", a0.mana > 0 && pontosDe(d, "orbe") === 0, `mana ${a0.mana.toFixed(1)} pontos ${pontosDe(d, "orbe")}`);
      await T.alvo(0, 9);
      await lanca("orbe");
      check("com inimigo ensina", pontosDe(d, "orbe") === 1, `${pontosDe(d, "orbe")}`);
      for (let i = 0; i < 14; i++) await lanca("orbe"), T.cura(), await wait(3);
      check("um inimigo só não ensina para sempre", pontosDe(d, "orbe") <= maestriaTeste.POR_INIMIGO * 3, `${pontosDe(d, "orbe")}`);

      // ---- o que cada nível muda ----
      await limpa();
      defineNivel(p, "labareda", 1);
      const l1 = await lanca("labareda");
      defineNivel(p, "labareda", 5);
      await limpa();
      const l5 = await lanca("labareda");
      check("nível 5: menos mana", l5.mana < l1.mana * 0.92, `${l1.mana.toFixed(1)} -> ${l5.mana.toFixed(1)}`);
      check("nível 5: recarga menor", l5.cd < l1.cd * 0.9, `${l1.cd} -> ${l5.cd}`);
      check("caminho só no quinto", (defineNivel(p, "orbe", 4), !escolheVia(p, "orbe", "a")) && escolheVia(p, "labareda", "b"));
      await limpa();
      const lb = await lanca("labareda");
      const espera = noRitmo(conjuracaoDe("labareda").tempo, NIVEIS.tempo[4] * 0.65 * CAJADO.tempo);
      check("fluidez: conjura mais depressa", Math.abs(lb.ticks - espera) <= 2 && lb.ticks < l1.ticks - 3, `${l1.ticks} -> ${lb.ticks}, esperado ${espera}`);
      escolheVia(p, "labareda", "a");
      check("potência: mais forte", ajusteDe(p, "labareda").poder > 1.4, ajusteDe(p, "labareda").poder.toFixed(2));

      // dano medido no mesmo alvo parado
      const fere = async (n: number) => {
        await limpa();
        defineNivel(p, "lanca_gelo", n);
        const e = await T.alvo(0, 6);
        await wait(5);
        await T.olha(e); // sem mirar, a lança às vezes passava ao lado e media zero
        const h = health(e)!, v = h.currentValue;
        await lanca("lanca_gelo");
        await wait(14);
        return v - (health(e)?.currentValue ?? 0);
      };
      const f1 = await fere(1), f5 = await fere(5);
      check("nível 5 fere mais", f1 > 0 && f5 > f1 * 1.1, `${f1.toFixed(1)} -> ${f5.toFixed(1)}`);
      check("subir de nível", (defineNivel(p, "orbe", 1), nivelDe(d, "orbe") === 1) && (defineNivel(p, "orbe", 3), nivelDe(d, "orbe") === 3));
      d.maestria = undefined;

      // ---- parry de mago ----
      const tiro = (dono: typeof p | undefined, de: number) => {
        let pegou = 0;
        launch({ dim: p.dimension, pos: { x: C.x, y: C.y + 1, z: C.z + de }, vel: { x: 0, y: 0, z: -0.6 }, owner: dono, ttl: 60, radius: 0.5, particle: "", hits: "jogadores", onHit: (_q, t) => void (t && pegou++) });
        return () => pegou;
      };
      await limpa();
      const ini = await T.alvo(0, 7);
      const vi = health(ini)!.currentValue;
      await lanca("barreira_arcana");
      const manaR = r.mp;
      const chegou = tiro(ini as unknown as typeof p, 4);
      await wait(20);
      check("reflexo: o tiro não chega e volta para o dono", chegou() === 0 && health(ini)!.currentValue < vi, `${vi} -> ${health(ini)?.currentValue}`);
      check("reflexo: devolve mana", r.mp > manaR + MANA_VOLTA * 0.6, `${manaR.toFixed(1)} -> ${r.mp.toFixed(1)}`);
      const resto = escudoDe(p)?.resto;
      check("reflexo: não gasta a barreira", !!resto && resto === escudoDe(p)?.max, `${resto}`);
      const tarde = tiro(ini as unknown as typeof p, 4);
      await wait(20);
      check("reflexo: fora do tempo o tiro chega", tarde() === 1, `${tarde()}`);
      await limpa();
      barreiraTeste.limpa();
      const perto = await T.alvo(0, 3);
      const vp = health(p)!.currentValue;
      await lanca("barreira_arcana");
      dealDamage(p, 5, perto, "entityAttack");
      await wait(2);
      check("reflexo: golpe de perto não fere nem gasta", health(p)!.currentValue >= vp && escudoDe(p)?.resto === escudoDe(p)?.max, `${vp} -> ${health(p)!.currentValue}`);
      barreiraTeste.limpa();

      // ---- armaduras ----
      const SETE = ["viuva_lua", "rainha_lua", "astronomo", "vidraca", "bruxa_pantano", "coracao_bosque", "pele_estacoes"];
      const faltam = SETE.filter((id) => !CONJUNTOS[id]);
      check("os sete conjuntos existem", !faltam.length, faltam.join(","));
      const veste = async (id: string) => {
        await limpa();
        if (!CONJUNTOS[id]) return false;
        kitArmaduras(p, id, "m");
        await wait(8);
        check(`${id}: conjunto completo`, conjuntoDe(p) === id && living(p), `${conjuntoDe(p)} vida ${health(p)?.currentValue}`);
        return conjuntoDe(p) === id;
      };
      if (await veste("viuva_lua")) {
        const cheio = ajusteDe(p, "orbe").mana;
        health(p)!.setCurrentValue(health(p)!.effectiveMax * 0.3);
        check("luto: metade da mana com pouca vida", cheio === 1 && ajusteDe(p, "orbe").mana === 0.5, `${ajusteDe(p, "orbe").mana}`);
      }
      if (await veste("rainha_lua")) {
        r.mp = maxMp(d);
        const comMana = (mp: number) => ((getRT(p).mp = mp), ajusteDe(p, "orbe").poder);
        const [cheia, vazia] = [comMana(maxMp(getData(p))), comMana(1)];
        check("rainha: o bônus de mana cheia deu lugar aos dois modos (fendas:simrainha)", cheia === vazia, `${cheia} ${vazia}`);
      }
      if (await veste("astronomo")) {
        armMagiaTeste.contadas.delete(p.id);
        const t: number[] = [];
        for (let i = 0; i <= CONJUNCAO + 1; i++) t.push((await lanca("labareda")).ticks), await wait(3);
        check("conjunção: só a quarta sai quase na hora", t[CONJUNCAO] <= 5 && t.every((x, i) => i === CONJUNCAO || x >= 18), t.join(","));
      }
      if (await veste("vidraca")) {
        const quem = await T.alvo(0, 9);
        prepara("meteoro");
        castSelected(p);
        await wait(8);
        dealDamage(p, 6, quem, "entityAttack");
        await wait(3);
        check("armadura especial: o golpe continua desfazendo a magia", !estaConjurando(p));
        await limpa();
        await lanca("barreira_arcana");
        await wait(4);
        const e = await T.alvo(0, 3), longe = await T.alvo(0, 9);
        await wait(4);
        const v = health(e)!.currentValue, vl = health(longe)!.currentValue;
        // golpes que quebram a barreira sem matar: morto, ninguém solta estilhaços
        let golpes = 0;
        while (escudoDe(p) && golpes < 8) {
          T.cura();
          dealDamage(p, 14, longe, "entityAttack");
          golpes++;
          await wait(12);
        }
        check("estilhaço: a barreira quebrou e o mago segue vivo", !escudoDe(p) && living(p), `${golpes} golpes, vida ${health(p)?.currentValue}`);
        T.cura();
        check("estilhaço: fere quem está perto, e só", (health(e)?.currentValue ?? 0) < v && health(longe)!.currentValue === vl, `${v} -> ${health(e)?.currentValue}`);
      }
      if (await veste("bruxa_pantano")) {
        const e = await T.alvo(0, 5), o = await T.alvo(3, 5);
        amaldicoa(e, "silencio", p);
        await wait(2);
        const antes = sofre(o, "silencio");
        e.kill();
        await wait(4);
        check("herança: a maldição passa adiante", !antes && sofre(o, "silencio") && living(o));
      }
      if (await veste("coracao_bosque")) {
        await wait(RAIZ_TEMPO + 15);
        health(p)!.setCurrentValue(health(p)!.effectiveMax * 0.5);
        const v = health(p)!.currentValue;
        const quem = await T.alvo(0, 9);
        prepara("meteoro");
        castSelected(p);
        await wait(8);
        const estado = () => `vida ${health(p)!.currentValue.toFixed(1)} segurou ${armMagiaTeste.segurou.get(p.id)} agora ${system.currentTick} conjurando ${estaConjurando(p)}`;
        armMagiaTeste.segurou.delete(p.id);
        conjuracaoTeste.diz = true;
        const e0 = estado();
        dealDamage(p, 6, quem, "entityAttack");
        await wait(3);
        const e1 = estado();
        check("enraizar: o primeiro golpe não desfaz", estaConjurando(p) && armMagiaTeste.segurou.has(p.id), `${e0} | ${e1}`);
        await wait(12);
        const e2 = estado();
        dealDamage(p, 6, quem, "entityAttack");
        await wait(3);
        check("enraizar: o segundo desfaz", !estaConjurando(p), `${e2} | ${estado()}`);
        conjuracaoTeste.diz = false;
        T.limpa();
        health(p)!.setCurrentValue(v);
        await wait(RAIZ_TEMPO + 45);
        check("enraizar: a vida volta parado", health(p)!.currentValue > v, `${v} -> ${health(p)!.currentValue}`);
      }
      if (await veste("pele_estacoes")) {
        armMagiaTeste.ciclo.delete(p.id);
        await lanca("labareda");
        const base = NIVEIS.poder[0] * CAJADO.poder; // maestria 1 no cajado, sem a roda
        const um = ajusteDe(p, "lanca_gelo").poder / base, igual = ajusteDe(p, "labareda").poder / base;
        check("roda do ano: só tipo diferente fortalece", um > 1.05 && Math.abs(igual - 1) < 0.001, `${um} ${igual}`);
        for (let i = 0; i < CICLO_MAX + 2; i++) await lanca(i % 2 ? "labareda" : "lanca_gelo"), await wait(2);
        check("roda do ano: tem teto", Math.abs(ajusteDe(p, "lanca_gelo").poder / base - (1 + 0.06 * CICLO_MAX)) < 0.001, `${ajusteDe(p, "lanca_gelo").poder}`);
      }
    } finally {
      semRequisito.delete(p.id);
      d.maestria = undefined;
      for (const s of [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet]) eq.setEquipment(s, undefined);
    }
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simmaestria") void run().catch((e) => log("ERRO [simmaestria]", String(e), (e as Error).stack ?? ""));
});
