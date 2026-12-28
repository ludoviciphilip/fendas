/** Magia da 0.15: feitiços de Fogo, Água, Gelo e Raio, estados e reações, limites, limpeza e sustentadas.
 *  scriptevent fendas:simmagia (SÓ no mundo de teste) */
import { CAJADO } from "../magia/varinhas_dados";
import { BlockPermutation, EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { semRequisito } from "../build/memory";
import { castSelected } from "../classes/abilities";
import { getRT, maxMp } from "../combat/state";
import { getData, worldGet } from "../core/data";
import { dealDamage, health, living, log } from "../core/util";
import { noRitmo, conjuracaoDe, conjuracaoTeste, encerraSustentada, sustenta, sustentando, type Motivo } from "../magia/conjuracao";
import { TRILHA_MANA, bolhaDe } from "../magia/elementos";
import { aoReagir, atinge, estadosTeste, tem } from "../magia/estados";
import { MAX_POR_JOGADOR, efeitosAtivos, paraEfeitos, reserva } from "../magia/formas";
import { devolveBlocos, temporariosTeste } from "../magia/temporarios";
import { palco, wait } from "./sim_poderes_shadar";

const MAGIAS = ["labareda", "muralha_chamas", "brasa", "jato_dagua", "bolha", "chuva_mansa", "trilha_gelo", "raio_saltador", "lanca_gelo", "prisao_gelo", "meteoro", "lanca_raios", "tempestade"];

async function run() {
  await palco("magia", "herdeiro", 6300, async (T) => {
    const { check, p, amigo, dim, C } = T;
    const q = amigo.p;
    const X = Math.floor(C.x), Y = C.y, Z = Math.floor(C.z);
    const vezes: Record<string, number> = {};
    const ouve = (nome: string) => void (vezes[nome] = (vezes[nome] ?? 0) + 1);
    aoReagir.push(ouve);
    semRequisito.add(p.id);

    const prepara = () => {
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_erudito", 1));
      getData(p).equip = [...MAGIAS];
      getRT(p).mp = maxMp(getData(p));
    };
    const lanca = async (id: string, extra = 3) => {
      prepara();
      const d = getData(p), r = getRT(p);
      d.abilSel = { ...(d.abilSel ?? {}), cajado: id };
      r.cd.delete(id);
      const antes = r.mp;
      castSelected(p);
      await wait(noRitmo(conjuracaoDe(id).tempo, CAJADO.tempo) + extra);
      return antes - r.mp;
    };
    const limpa = async () => {
      encerraSustentada(p);
      T.limpa();
      paraEfeitos();
      estadosTeste.recarga.clear();
      estadosTeste.imune.clear();
      p.extinguishFire(false);
      await T.poe(T.eu, 0, 0);
      await wait(5);
    };

    try {
      await T.poe(amigo, -8, -8);
      // ---- cada magia acerta ----
      /** lança num comum parado a `z` blocos e confere dano, estado e custo */
      const acerta = async (id: string, z: number, estado: string | undefined, mana: number, espera = 25, fere = true) => {
        await limpa();
        const e = await T.alvo(0, z);
        await T.olha(e);
        const v0 = T.vida(e);
        const gasto = await lanca(id);
        await wait(espera);
        check(`${id}: cobra mana`, Math.abs(gasto - mana) < 6, `${gasto.toFixed(1)} de ${mana}`);
        if (fere) check(`${id}: fere o alvo`, T.vida(e) < v0, `${v0} -> ${T.vida(e)}`);
        if (estado) check(`${id}: deixa ${estado}`, tem(e, estado));
        return e;
      };
      await acerta("labareda", 3, "chamas", 22, 12);
      await acerta("muralha_chamas", 4, "chamas", 35, 20);
      await acerta("jato_dagua", 5, "molhado", 18, 10);
      await acerta("raio_saltador", 6, "eletrizado", 30, 8);
      await acerta("lanca_gelo", 6, "gelado", 22, 8);
      await acerta("prisao_gelo", 6, "congelado", 30, 4, false);
      await acerta("meteoro", 8, "chamas", 60, 40);
      await acerta("lanca_raios", 6, "eletrizado", 25, 4);
      // os raios caem em pontos sorteados: sem isto o teste falha às vezes
      const sorte = Math.random;
      Math.random = () => 0;
      try {
        await acerta("tempestade", 8, undefined, 55, 80);
      } finally {
        Math.random = sorte;
      }

      // raio salta: três comuns perto um do outro
      await limpa();
      const tres = [await T.alvo(0, 6), await T.alvo(2.5, 7), await T.alvo(-2.5, 7)];
      await T.olha(tres[0]);
      const v3 = tres.map((e) => T.vida(e));
      await lanca("raio_saltador");
      await wait(20);
      check("raio_saltador: salta nos três", tres.every((e, i) => T.vida(e) < v3[i]), tres.map((e, i) => (v3[i] - T.vida(e)).toFixed(1)).join("/"));

      // bolha
      await limpa();
      await T.olha({ x: C.x, y: C.y + 8, z: C.z + 1 });
      await lanca("bolha");
      p.setOnFire(5, true);
      await wait(15);
      check("bolha: respirar, proteger e apagar o fogo", !!p.getEffect("water_breathing") && !!bolhaDe(p) && tem(p, "bolha") && !tem(p, "chamas"));

      // chuva: molha inimigo, apaga o fogo de amigo, não molha amigo
      await limpa();
      let e = await T.alvo(0, 7);
      await T.poe(amigo, 2, 7);
      await T.olha(e);
      await lanca("chuva_mansa");
      q.setOnFire(8, true);
      await wait(30);
      check("chuva_mansa: molha o inimigo", tem(e, "molhado"));
      check("chuva_mansa: apaga o fogo do amigo sem molhar", !q.getComponent("minecraft:onfire") && !estadosTeste.alvos.get(q.id)?.m.has("molhado"));
      await T.poe(amigo, -8, -8);

      // brasa: luz, neve e gelo derretem e voltam
      await limpa();
      const neve = { x: X + 2, y: Y, z: Z + 6 }, gelo = { x: X - 2, y: Y - 1, z: Z + 6 };
      dim.getBlock({ x: gelo.x, y: gelo.y - 1, z: gelo.z })!.setType("minecraft:stone");
      dim.getBlock(neve)!.setType("minecraft:snow_layer");
      dim.getBlock(gelo)!.setType("minecraft:ice");
      e = await T.alvo(0, 6);
      await T.olha(e);
      const vb = T.vida(e);
      await lanca("brasa");
      await wait(20);
      check("brasa: queima quem encosta", T.vida(e) < vb && tem(e, "chamas"));
      check("brasa: derrete neve e gelo", dim.getBlock(neve)!.isAir && dim.getBlock(gelo)!.typeId.includes("water"), `${dim.getBlock(neve)!.typeId} ${dim.getBlock(gelo)!.typeId}`);
      check("brasa: anotado no mundo antes de mexer", worldGet<unknown[]>("magia_blocos", []).length >= 2);
      devolveBlocos(true);
      check("brasa: neve e gelo voltam", dim.getBlock(neve)!.typeId === "minecraft:snow_layer" && dim.getBlock(gelo)!.typeId === "minecraft:ice" && !temporariosTeste.lista.size);
      dim.getBlock(neve)!.setType("minecraft:air");
      dim.getBlock(gelo)!.setType("minecraft:stone");

      // ---- cada reação uma vez, com intervalo ----
      await limpa();
      const reacao = async (nome: string, antes: () => void, golpe: () => void) => {
        estadosTeste.recarga.clear();
        estadosTeste.imune.clear();
        vezes[nome] = 0;
        antes();
        golpe();
        antes();
        golpe(); // dentro do intervalo: não repete
        check(`reação ${nome}: acontece uma vez`, vezes[nome] === 1, String(vezes[nome]));
      };
      let a = await T.alvo(0, 5), b = await T.alvo(2, 5);
      let vb2 = T.vida(b);
      await reacao("salto", () => (atinge(a, "agua", p), atinge(b, "agua", p)), () => void atinge(a, "raio", p, 8));
      await wait(15);
      check("salto: fere o outro molhado", T.vida(b) < vb2);
      await limpa();
      a = await T.alvo(0, 5);
      await reacao("congela", () => void atinge(a, "agua", p), () => void atinge(a, "gelo", p));
      check("congela: comum fica parado", a.getEffect("slowness")?.amplifier === 250);
      await reacao("derrete", () => void 0, () => void atinge(a, "fogo", p));
      check("derrete: solta o gelo", !tem(a, "congelado") && !a.getEffect("slowness"));
      await limpa();
      a = await T.alvo(0, 5);
      b = await T.alvo(1.5, 5);
      vb2 = T.vida(b);
      await reacao("explosao", () => void atinge(a, "oleo", p), () => void atinge(a, "fogo", p, 9));
      await wait(15);
      check("explosao: fere em volta", T.vida(b) < vb2);
      await limpa();
      a = await T.alvo(0, 5);
      await reacao("apaga", () => void atinge(a, "fogo", p), () => void atinge(a, "agua", p));
      await wait(3); // o jogo só tira a chama no passo seguinte
      check("apaga: sem fogo", !a.getComponent("minecraft:onfire"));

      // ---- chefe ----
      await limpa();
      const chefe = await T.alvo(0, 6, true);
      vezes.congela = 0;
      for (let i = 0; i < 5; i++) {
        atinge(chefe, "agua", p);
        atinge(chefe, "gelo", p);
        await wait(10);
      }
      check("chefe: nunca fica parado", !tem(chefe, "congelado") && (chefe.getEffect("slowness")?.amplifier ?? 0) < 250);
      check("chefe: não reage em sequência", vezes.congela === 1, String(vezes.congela));

      // ---- aliado ----
      for (const el of ["fogo", "agua", "gelo", "raio", "oleo"] as const) atinge(q, el, p, 8);
      check("aliado: nenhum estado ruim pega", !estadosTeste.alvos.get(q.id)?.m.size);

      // ---- limpeza ----
      await limpa();
      a = await T.alvo(0, 5);
      b = await T.alvo(2, 5);
      atinge(a, "agua", p);
      atinge(b, "agua", p);
      const [ia, ib] = [a.id, b.id];
      a.kill();
      b.remove();
      await wait(5);
      check("limpeza: morte e descarregamento esquecem a criatura", !estadosTeste.alvos.has(ia) && !estadosTeste.alvos.has(ib));

      // ---- limite de efeitos ----
      paraEfeitos();
      const soltas = Array.from({ length: MAX_POR_JOGADOR }, () => reserva(p, 100));
      check("limite: o excedente é recusado", soltas.every(Boolean) && !reserva(p, 100), String(efeitosAtivos(p.id)));
      const semLugar = await lanca("labareda");
      check("limite: magia recusada não cobra", semLugar < 1, semLugar.toFixed(1));
      soltas.forEach((s) => s?.solta());
      check("limite: soltar libera", !efeitosAtivos(p.id));

      // ---- interrupção ----
      await limpa();
      prepara();
      getData(p).abilSel = { cajado: "chuva_mansa" };
      getRT(p).cd.delete("chuva_mansa");
      const mp0 = getRT(p).mp;
      castSelected(p);
      await wait(5);
      const batedor = await T.alvo(0, 4);
      dealDamage(p, health(p)!.effectiveMax * 0.4, batedor, "entityAttack");
      await wait(noRitmo(conjuracaoDe("chuva_mansa").tempo, CAJADO.tempo) + 5);
      check("golpe desfaz a conjuração longa sem cobrar", getRT(p).mp >= mp0 - 1 && !efeitosAtivos(p.id) && !conjuracaoTeste.conjurando.has(p.id));
      T.cura();

      // ---- sustentada ----
      await limpa();
      const poco = () => {
        for (let x = -2; x <= 2; x++)
          for (let z = 0; z <= 6; z++) {
            dim.getBlock({ x: X + x, y: Y - 2, z: Z + z })!.setType("minecraft:stone");
            dim.getBlock({ x: X + x, y: Y - 1, z: Z + z })!.setPermutation(BlockPermutation.resolve("minecraft:water"));
          }
      };
      poco();
      await T.poe(T.eu, 0, -1);
      await T.olha({ x: C.x, y: C.y + 1, z: C.z + 5 });
      await lanca("trilha_gelo");
      await wait(10);
      const frente = () => dim.getBlock({ x: X, y: Y - 1, z: Z })!.typeId;
      check("trilha: congela a água", sustentando(p) === "trilha_gelo" && frente() === "minecraft:frosted_ice", frente());
      const m1 = getRT(p).mp;
      await wait(40);
      check("trilha: gasta mana por segundo, sem recuperar", Math.abs(m1 - getRT(p).mp - TRILHA_MANA * 2) < 1.5, (m1 - getRT(p).mp).toFixed(1));
      castSelected(p);
      check("sustentada acaba ao usar de novo", !sustentando(p));
      devolveBlocos(true);
      check("trilha: a água volta", frente().includes("water"), frente());

      await lanca("trilha_gelo");
      getRT(p).mp = 0.1;
      await wait(5);
      check("sustentada acaba sem mana", !sustentando(p));
      await lanca("trilha_gelo");
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:stick", 1));
      await wait(5);
      check("sustentada acaba ao trocar o item", !sustentando(p));
      devolveBlocos(true);

      let motivo: Motivo | undefined;
      const teste = (quem: Player) => {
        motivo = undefined;
        getRT(quem).mp = 50;
        sustenta(quem, "teste", { nome: "Teste", mana: 1, aoTerminar: (_, m) => (motivo = m) });
      };
      teste(q);
      await wait(4);
      q.teleport({ x: 0, y: 90, z: 0 }, { dimension: world.getDimension("nether") });
      await wait(10);
      check("sustentada acaba na troca de dimensão", motivo === "dimensao" && !sustentando(q), String(motivo));
      q.teleport(T.em(-8, -8), { dimension: dim });
      await wait(20);
      teste(q);
      q.kill();
      await wait(10);
      check("sustentada acaba na morte", motivo === "morte", String(motivo));
      await T.renasce(amigo, -8, -8);
      check("amigo voltou", living(q));
      teste(q);
      const iq = q.id;
      amigo.s.disconnect();
      await wait(10);
      check("sustentada acaba na saída", motivo === "saida" && !conjuracaoTeste.vivas.has(iq), String(motivo));
    } finally {
      aoReagir.splice(aoReagir.indexOf(ouve), 1);
      semRequisito.delete(p.id);
      devolveBlocos(true);
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simmagia") void run().catch((e) => log("ERRO [simmagia]", String(e), (e as Error).stack ?? ""));
});
