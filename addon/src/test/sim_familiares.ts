/** Familiares: as quatro conquistas, chamar e dispensar, cair e voltar, bônus e limpeza.
 *  scriptevent fendas:simfamiliares (SÓ no mundo de teste) */
import { Entity, ItemStack, system } from "@minecraft/server";
import { semRequisito } from "../build/memory";
import { getRT, maxMp, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, health, log } from "../core/util";
import {
  CONQUISTA,
  FAMILIARES,
  IDS,
  REGRA,
  Selvagem,
  aparece,
  aplicaBonus,
  cai,
  chamar,
  descansa,
  dispensar,
  familiaresTeste,
  impedimento,
  interage,
  pensaSelvagem,
  solta,
  tem,
} from "../magia/familiares";
import { TIPOS_FAMILIAR, varreSobras } from "../magia/seguidores";
import { recomeca } from "../races/poderes";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("familiares", "herdeiro", 6900, async (T) => {
    const { check, p, amigo, dim, C } = T;
    const q = amigo.p;
    const inv = p.getComponent("minecraft:inventory")!.container;
    const vida = (e: Entity) => (e.isValid ? (health(e)?.currentValue ?? 0) : 0);
    const fora = () => TIPOS_FAMILIAR.reduce((n, type) => n + dim.getEntities({ type, location: C, maxDistance: 60 }).length, 0);
    const meu = () => familiaresTeste.ativos.get(p.id);
    const em = (x: number, z: number, y = 0) => ({ x: C.x + x, y: C.y + y, z: C.z + z });
    const ate = async (s: Selvagem, fase: string, voltas = 80) => {
      for (let i = 0; i < voltas && s.fase !== fase; i++) {
        pensaSelvagem(s);
        await wait(2);
      }
      return s.fase === fase;
    };
    semRequisito.add(p.id);
    delete getData(p).familiares;
    try {
      await T.poe(amigo, -8, -8);
      T.limpa();
      // ---- lobo: proteger e alimentar ----
      let s = aparece("lobo", dim, em(0, 4))!;
      interage(p, s);
      check("lobo: tocar começa o cerco", s.fase === "cerco" && (s.inimigos?.length ?? 0) === 3, s.fase);
      inv.setItem(0, new ItemStack("minecraft:beef", 2));
      p.selectedSlotIndex = 0;
      interage(p, s);
      check("lobo: comida antes da hora não serve", !tem(p, "lobo"));
      for (const i of s.inimigos!) if (i.isValid) i.kill();
      check("lobo: caçadores vencidos", await ate(s, "pronto"));
      interage(p, s);
      check("lobo: alimentar conquista", tem(p, "lobo") && inv.getItem(0)?.amount === 1);

      // ---- lume: acompanhar sem ferir ----
      T.limpa();
      s = aparece("lume", dim, em(0, 3, 1))!;
      interage(p, s);
      const bicho = await T.alvo(2, 2);
      dealDamage(bicho, 2, p, "entityAttack");
      await wait(3);
      check("lume: ferir apaga a luz", !familiaresTeste.selvagens.has("lume"));
      T.limpa();
      await wait(5);
      s = aparece("lume", dim, em(0, 3, 1))!;
      interage(p, s);
      s.rota = [em(3, 3, 1.4), em(3, -3, 1.4)];
      for (let i = 0; i < 100 && (s.fase as string) !== "pronto"; i++) {
        p.teleport({ x: s.e.location.x, y: C.y, z: s.e.location.z });
        await wait(3);
      }
      check("lume: acompanhar até o fim", (s.fase as string) === "pronto", s.fase);
      interage(p, s);
      check("lume: conquistado", tem(p, "lume"));

      // ---- vigia: consertar e ficar ----
      await T.poe(T.eu, 0, 0);
      inv.clearAll();
      s = aparece("vigia", dim, em(2, 2))!;
      inv.setItem(1, new ItemStack("minecraft:copper_ingot", 2));
      interage(p, s);
      check("vigia: aceita conserto em partes", getData(p).familiares!.feito!.cobre === 2 && s.fase === "livre");
      inv.setItem(1, new ItemStack("minecraft:copper_ingot", 8));
      inv.setItem(2, new ItemStack("minecraft:amethyst_shard", 1));
      interage(p, s);
      check("vigia: completo começa a vigília", s.fase === "vigilia" && inv.getItem(1)?.amount === 8 - (CONQUISTA.cobre - 2), `${inv.getItem(1)?.amount}`);
      s.t = CONQUISTA.vigilia;
      pensaSelvagem(s);
      interage(p, s);
      check("vigia: conquistado", tem(p, "vigia"));

      // ---- gralha: esperar parado e abaixado ----
      s = aparece("gralha", dim, em(0, 4, 1))!;
      interage(p, s);
      check("gralha: tocar de pé não basta", !tem(p, "gralha"));
      p.isSneaking = true;
      check("gralha: esperar parado aproxima", await ate(s, "pronto", CONQUISTA.paciencia / 10 + 10), `${s.fase} ${s.t}`);
      p.isSneaking = false;
      interage(p, s);
      check("gralha: conquistada", tem(p, "gralha"));
      check("selvagens somem depois", IDS.every((k) => !familiaresTeste.selvagens.has(k)));

      // ---- chamar, dispensar, um só ----
      await T.poe(T.eu, 0, 0);
      getRT(p).mp = maxMp(getData(p));
      check("chamar", chamar(p, "lobo") && meu()?.k === "lobo" && fora() === 1, `${fora()}`);
      check("um de cada vez", chamar(p, "lume") && meu()?.k === "lume" && fora() === 1, `${fora()}`);
      check("dispensar", dispensar(p) && !meu() && fora() === 0);
      chamar(p, "lobo");
      await wait(20);
      const lobo = meu()!.e;
      const vl = vida(lobo);
      dealDamage(lobo, 50, p, "entityAttack");
      await wait(2);
      check("jogador não fere o familiar", vida(lobo) === vl);
      const ovelha = dim.spawnEntity("minecraft:sheep", em(2, 1));
      ovelha.addTag("fendas_teste");
      const monstro = await T.alvo(0, 3);
      const vm = vida(monstro), vo = vida(ovelha);
      getRT(p).lastCombat = system.currentTick;
      await wait(60);
      check("lobo morde o monstro e poupa o animal", vida(monstro) < vm && vida(ovelha) === vo, `${vm} -> ${vida(monstro)}`);
      T.limpa();

      // ---- cair e voltar ----
      const cheia = maxMp(getData(p));
      cai(p);
      check("cai e some", !meu() && !getData(p).familiares!.ativo);
      check("espera antes de voltar", !!impedimento(p, "lobo"));
      getData(p).familiares!.caidos.lobo = 0;
      getRT(p).mp = cheia;
      chamar(p, "lobo");
      check("voltar prende mana máxima", maxMp(getData(p)) === Math.round(cheia * (1 - REGRA.presa)), `${maxMp(getData(p))} de ${cheia}`);
      for (let i = 0; i < 5; i++) {
        cai(p);
        getData(p).familiares!.caidos.lobo = 0;
        getRT(p).mp = cheia;
        chamar(p, "lobo");
      }
      check("a mana presa tem teto", getData(p).familiares!.presa === REGRA.teto);
      getRT(p).lastCombat = -9999;
      check("sem lugar de descanso não devolve", !descansa(p));
      dim.setBlockType(em(1, 0), "minecraft:bed");
      check("perto da cama devolve", descansa(p) && maxMp(getData(p)) === cheia);
      dim.setBlockType(em(1, 0), "minecraft:air");

      // ---- bônus para o grupo ----
      await T.poe(amigo, 2, 2);
      chamar(p, "lume");
      health(q)!.setCurrentValue(4);
      aplicaBonus(q, 4);
      check("lume cura o amigo", vida(q) > 4, `${vida(q)}`);
      chamar(p, "lobo");
      getRT(q).st = 10;
      aplicaBonus(q, 1);
      check("lobo devolve fôlego", getRT(q).st > 10 && getRT(q).st <= maxSt(getData(q)));
      const fere = async () => {
        await wait(12);
        health(q)!.resetToMaxValue();
        const h = vida(q);
        dealDamage(q, 10, bate, "entityAttack");
        await wait(1);
        return h - vida(q);
      };
      dispensar(p);
      const bate = await T.alvo(8, 8);
      const sem = await fere();
      chamar(p, "vigia");
      const com = await fere();
      check("vigia diminui o dano do grupo", com < sem, `${com.toFixed(1)} contra ${sem.toFixed(1)}`);

      // ---- limpeza ----
      const solto = dim.spawnEntity(FAMILIARES.lume.tipo, em(3, 3));
      varreSobras();
      await wait(2);
      check("sobra sem dono é limpa, o meu fica", !solto.isValid && !!meu()?.e.isValid);
      recomeca(p);
      await wait(25);
      check("trocar de povo leva os familiares", !getData(p).familiares && !meu() && fora() === 0, `${fora()}`);
    } finally {
      for (const k of IDS) solta(k);
      familiaresTeste.recolhe(p.id);
      delete getData(p).familiares;
      semRequisito.delete(p.id);
    }
    log("[simfamiliares] fim");
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simfamiliares") void run();
});
