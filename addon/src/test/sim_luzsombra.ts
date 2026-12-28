/** Magia da 0.15: Luz, Sombra, Bênçãos e Maldições.
 *  scriptevent fendas:simluzsombra (SÓ no mundo de teste) */
import { CAJADO } from "../magia/varinhas_dados";
import { EquipmentSlot, ItemStack, system } from "@minecraft/server";
import { semRequisito } from "../build/memory";
import { ABILITIES, castSelected, custoMana } from "../classes/abilities";
import { getRT, maxMp } from "../combat/state";
import { launch } from "../combat/projectiles";
import { getData } from "../core/data";
import { dealDamage, health, living, log } from "../core/util";
import { BENCAO, LAMPEJO } from "../core/camadas";
import { MAX_BENCAOS, VIGILIA_VIDA, abencoa, bencaosTeste, sofre, temBencao } from "../magia/bencaos";
import { noRitmo, conjuracaoDe } from "../magia/conjuracao";
import { estadosTeste } from "../magia/estados";
import { paraEfeitos } from "../magia/formas";
import { MANTO, freios } from "../magia/freios";
import { desfazManto, luzSombraTeste } from "../magia/luz_sombra";
import { palco, wait } from "./sim_poderes_shadar";

const MAGIAS = ["lanca_solar", "espelho_luz", "farol", "garra_sombra", "manto_sombra", "poco_sombra", "bencao_forca", "bencao_amparo", "bencao_vigilia", "maldicao_peso", "maldicao_silencio", "maldicao_elo"];

async function run() {
  await palco("luzsombra", "herdeiro", 6900, async (T) => {
    const { check, p, amigo, dim, C } = T;
    const q = amigo.p;
    semRequisito.add(p.id);

    const lanca = async (id: string, extra = 3) => {
      // o selo serve aos milagres e aos encantamentos
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:selo_sagrado", 1));
      const d = getData(p), r = getRT(p);
      d.equip = [...MAGIAS];
      d.abilSel = { ...(d.abilSel ?? {}), selo: id };
      r.mp = maxMp(d);
      r.cd.delete(id);
      const antes = r.mp, preco = custoMana(p, ABILITIES.get(id)!);
      castSelected(p);
      await wait(noRitmo(conjuracaoDe(id).tempo, CAJADO.tempo) + extra);
      const gasto = antes - r.mp;
      check(`${id}: cobra mana`, gasto <= preco + 0.5 && gasto > preco * 0.75, // no fim da espera, parte da mana já voltou
        `${gasto.toFixed(1)} de ${preco.toFixed(1)} (cheio ${ABILITIES.get(id)!.mp})`);
    };
    const limpa = async () => {
      desfazManto(p);
      T.limpa();
      paraEfeitos();
      bencaosTeste.bencaos.clear();
      bencaosTeste.elos.clear();
      bencaosTeste.poupado.clear();
      estadosTeste.recarga.clear();
      await T.poe(T.eu, 0, 0);
      await wait(5);
    };

    try {
      await T.poe(amigo, -8, -8);

      // ---- cada ataque acerta ----
      for (const [id, z, espera] of [["lanca_solar", 8, 12], ["garra_sombra", 6, 22], ["poco_sombra", 6, 45]] as const) {
        await limpa();
        const e = await T.alvo(0, z);
        await T.olha(e);
        const v0 = T.vida(e);
        await lanca(id);
        await wait(espera);
        check(`${id}: fere o alvo`, T.vida(e) < v0, `${v0} -> ${T.vida(e)}`);
      }

      // garra: avisa antes de ferir
      await limpa();
      let e = await T.alvo(0, 6);
      await T.olha(e);
      let v = T.vida(e);
      await lanca("garra_sombra", 4);
      check("garra: ainda não fere durante o aviso", T.vida(e) === v);

      // poço: puxa o comum, não o chefe
      await limpa();
      e = await T.alvo(3, 6);
      const chefe = await T.alvo(-3, 6, true);
      await T.olha({ x: C.x, y: C.y, z: C.z + 6 });
      const [x0, c0] = [e.location.x, chefe.location.x];
      await lanca("poco_sombra");
      await wait(60);
      check("poço: puxa o comum", x0 - e.location.x > 0.5, (x0 - e.location.x).toFixed(2));
      check("poço: não arrasta o chefe", chefe.location.x - c0 < 0.5 && (chefe.getEffect("slowness")?.amplifier ?? 0) < 250, (chefe.location.x - c0).toFixed(2));

      // espelho: devolve um tiro de inimigo
      await limpa();
      e = await T.alvo(0, 7);
      await T.olha(e);
      await lanca("espelho_luz");
      v = T.vida(e);
      const meu = health(p)!.currentValue;
      let acertou = false;
      launch({ dim, pos: { x: e.location.x, y: e.location.y + 1.2, z: e.location.z - 1 }, vel: { x: 0, y: 0, z: -0.6 }, owner: e, ttl: 30, radius: 0.5, particle: "", hits: "jogadores", onHit: (_, alvo) => (acertou ||= !!alvo) });
      await wait(30);
      check("espelho: o tiro não chega", !acertou && health(p)!.currentValue >= meu);
      check("espelho: o tiro volta e fere quem atirou", T.vida(e) < v, `${v} -> ${T.vida(e)}`);

      // farol: revela quem sumiu
      await limpa();
      e = await T.alvo(0, 6);
      e.addEffect("invisibility", 600, { showParticles: false });
      await lanca("farol");
      await wait(10);
      check("farol: revela o escondido", !e.getEffect("invisibility"));
      paraEfeitos();

      // manto: marca, e atacar quebra
      await limpa();
      e = await T.alvo(0, 5);
      await lanca("manto_sombra");
      check("manto: esconde", p.hasTag(MANTO) && !!p.getEffect("invisibility"));
      await wait(5);
      dealDamage(e, 2, p, "entityAttack");
      await wait(5);
      check("manto: atacar quebra", !p.hasTag(MANTO) && !luzSombraTeste.mantos.has(p.id));

      // ---- bênçãos ----
      await limpa();
      await T.poe(amigo, 2, 0);
      await lanca("bencao_forca", 10);
      check("força: pega no grupo", temBencao(p, "forca") && temBencao(q, "forca"));
      await wait(8);
      check("força: o sinal fica no corpo dos dois", p.getProperty(BENCAO) === 1 && q.getProperty(BENCAO) === 1, `${p.getProperty(BENCAO)} ${q.getProperty(BENCAO)}`);
      await lanca("bencao_forca", 10);
      check("força: não acumula", bencaosTeste.bencaos.get(p.id)!.size === 1);
      await lanca("bencao_amparo", 10);
      await lanca("bencao_vigilia", 10);
      check("no máximo duas, a mais antiga sai", bencaosTeste.bencaos.get(p.id)!.size === MAX_BENCAOS && !temBencao(p, "forca") && temBencao(p, "vigilia"));

      await wait(8);
      check("sinal: só as duas em vigor", p.getProperty(BENCAO) === 6, String(p.getProperty(BENCAO)));
      bencaosTeste.bencaos.get(p.id)!.set("amparo", system.currentTick + 5);
      bencaosTeste.bencaos.get(p.id)!.set("vigilia", system.currentTick + 5);
      await wait(20);
      check("sinal: some quando acaba", p.getProperty(BENCAO) === 0, String(p.getProperty(BENCAO)));

      // força e amparo mudam o dano de verdade
      await limpa();
      e = await T.alvo(0, 5);
      const semForca = await T.fere(e, p, 20);
      abencoa(p, "forca");
      const comForca = await T.fere(e, p, 20);
      check("força: fere mais", comForca > semForca * 1.05, `${semForca.toFixed(2)} -> ${comForca.toFixed(2)}`);
      await wait(20);
      await T.fere(e, p, 4); // fere() espera antes de bater: sem o await a conferência vinha antes do golpe
      await wait(2);
      check("força: lampeja quando age", (Number(p.getProperty(LAMPEJO)) & 1) === 1, String(p.getProperty(LAMPEJO)));
      await wait(20);
      check("força: o lampejo apaga sozinho", p.getProperty(LAMPEJO) === 0, String(p.getProperty(LAMPEJO)));
      await wait(12);
      T.cura();
      let h0 = health(q)!.currentValue;
      dealDamage(q, 6, e, "entityAttack");
      await wait(12);
      const semAmparo = h0 - health(q)!.currentValue;
      T.cura();
      abencoa(q, "amparo");
      h0 = health(q)!.currentValue;
      dealDamage(q, 6, e, "entityAttack");
      await wait(12);
      const comAmparo = h0 - health(q)!.currentValue;
      check("amparo: reduz o dano", comAmparo < semAmparo, `${semAmparo.toFixed(2)} -> ${comAmparo.toFixed(2)}`);

      // vigília: segura uma vez, só uma
      T.cura();
      q.setDynamicProperty(bencaosTeste.CHAVE_DESCANSO, 0);
      abencoa(q, "vigilia");
      dealDamage(q, 9999, e, "entityAttack");
      await wait(5);
      const max = health(q)!.effectiveMax;
      check("vigília: segura a queda", living(q) && health(q)!.currentValue >= max * VIGILIA_VIDA - 1, `${health(q)!.currentValue}/${max}`);
      check("vigília: lampeja ao segurar e sai do corpo", (Number(q.getProperty(LAMPEJO)) & 4) === 4 && (Number(q.getProperty(BENCAO)) & 4) === 0, `${q.getProperty(LAMPEJO)} ${q.getProperty(BENCAO)}`);
      check("vigília: gasta e descansa", !temBencao(q, "vigilia") && !abencoa(q, "vigilia"));
      await wait(30);
      dealDamage(q, 9999, e, "entityAttack");
      await wait(10);
      check("vigília: a segunda queda não é segurada", !living(q));
      await T.renasce(amigo, -8, -8);
      q.setDynamicProperty(bencaosTeste.CHAVE_DESCANSO, 0);

      // ---- maldições ----
      await limpa();
      e = await T.alvo(0, 7);
      await T.olha(e);
      await lanca("maldicao_peso", 12);
      check("peso: lento e sem investida longa", sofre(e, "peso") && !!freios.pesado?.(e) && e.getEffect("slowness") !== undefined);
      await limpa();
      e = await T.alvo(0, 7);
      await T.olha(e);
      await lanca("maldicao_silencio", 12);
      check("silêncio: comum só golpe básico", freios.calado?.(e) === "mudo");
      await limpa();
      const forteAlvo = await T.alvo(0, 7, true);
      await T.olha(forteAlvo);
      await lanca("maldicao_silencio", 12);
      check("silêncio: chefe só espera mais", freios.calado?.(forteAlvo) === "lento");
      await lanca("maldicao_peso", 12);
      check("peso: chefe nunca fica preso", !freios.pesado?.(forteAlvo) && (forteAlvo.getEffect("slowness")?.amplifier ?? 0) < 250);

      await limpa();
      const a = await T.alvo(0, 6), b = await T.alvo(3, 7);
      await T.olha(a);
      await lanca("maldicao_elo", 12);
      check("elo: prende os dois", bencaosTeste.elos.get(a.id)?.b.id === b.id);
      const vb = T.vida(b);
      await T.fere(a, p, 30);
      await wait(20);
      check("elo: o segundo sente parte do dano", T.vida(b) < vb, `${vb} -> ${T.vida(b)}`);

      // ---- aliado ----
      await limpa();
      await T.poe(amigo, 0, 5);
      await T.olha(q);
      h0 = health(q)!.currentValue;
      await lanca("lanca_solar", 12);
      await lanca("maldicao_peso", 12);
      await lanca("poco_sombra", 40);
      check("aliado: nada ruim pega", health(q)!.currentValue >= h0 && !q.getEffect("slowness") && !bencaosTeste.malditos.has(q.id));
    } finally {
      semRequisito.delete(p.id);
      desfazManto(p);
      paraEfeitos();
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simluzsombra") void run().catch((e) => log("ERRO [simluzsombra]", String(e), (e as Error).stack ?? ""));
});
