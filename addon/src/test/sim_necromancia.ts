/** Necromancia: servos, limites, limpeza, osso guardião, último suspiro e a reação dos povos.
 *  scriptevent fendas:simnecromancia (SÓ no mundo de teste) */
import { CAJADO } from "../magia/varinhas_dados";
import { BlockPermutation, Entity, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { semRequisito } from "../build/memory";
import { castSelected } from "../classes/abilities";
import { getRT, maxMp } from "../combat/state";
import { getData, worldGet, worldSet } from "../core/data";
import { dealDamage, health, living, log, todayKey } from "../core/util";
import { noRitmo, conjuracaoDe } from "../magia/conjuracao";
import { GUARDA, SERVO, SUSPIRO, abreSuspiro, colhe, desfazServos, ergue, necroTeste, protege, vagasDeServo } from "../magia/necromancia";
import { REGRA, mortosTeste, usouNecromancia, viraDiaDosMortos } from "../magia/reacao_mortos";
import { TIPO_SERVO, chaoEm, varreSobras } from "../magia/seguidores";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  await palco("necromancia", "herdeiro", 6700, async (T) => {
    const { check, p, amigo, dim, C } = T;
    const q = amigo.p;
    const meus = () => necroTeste.servos.filter((s) => s.dono.id === p.id);
    const vilas = worldGet<unknown[]>("villages", []);
    const vida = (e: Entity) => (e.isValid ? (health(e)?.currentValue ?? 0) : 0);
    semRequisito.add(p.id);
    const lanca = async (id: string) => {
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_erudito", 1));
      const d = getData(p), r = getRT(p);
      d.equip = [id];
      d.abilSel = { ...(d.abilSel ?? {}), cajado: id };
      r.cd.delete(id);
      r.mp = maxMp(d);
      const antes = r.mp;
      castSelected(p);
      await wait(noRitmo(conjuracaoDe(id).tempo, CAJADO.tempo) + 3);
      return antes - r.mp;
    };
    try {
      await T.poe(amigo, -8, -8);
      T.limpa();
      const ovelha = dim.spawnEntity("minecraft:sheep", { x: C.x + 2, y: C.y, z: C.z + 4 });
      ovelha.addTag("fendas_teste");
      const inimigo = await T.alvo(0, 6);
      const v0 = vida(inimigo), vo = vida(ovelha), va = vida(q);
      // só conta o que os servos fizeram: a vida sobe sozinha e um bicho de fora também fere
      const dores: string[] = [];
      const olho = world.afterEvents.entityHurt.subscribe((ev) => {
        const de = ev.damageSource.damagingEntity;
        if ((ev.hurtEntity.id === ovelha.id || ev.hurtEntity.id === q.id) && (de?.id === p.id || de?.typeId === "fendas:servo_ossos")) dores.push(`${ev.hurtEntity.typeId} ${ev.damageSource.cause} ${ev.damage.toFixed(1)}`);
      });
      const gasto = await lanca("erguer_ossos");
      check("erguer: cobra mana e ergue dois", gasto > 40 && meus().length === 2, `${gasto.toFixed(0)} de mana, ${meus().length} servos`);
      await wait(100);
      check("servos ferem o monstro", vida(inimigo) < v0, `${v0} -> ${vida(inimigo)}`);
      check("servos não ferem animal nem amigo", !dores.length && vida(ovelha) >= vo, `ovelha ${vo} -> ${vida(ovelha)}, amigo ${va} -> ${vida(q)}; ${dores.join(" | ")}`);
      world.afterEvents.entityHurt.unsubscribe(olho);
      const um = meus()[0].e;
      const vs = vida(um);
      dealDamage(um, 8, p, "entityAttack");
      await wait(2);
      check("jogador não fere o servo", vida(um) === vs, `${vs} -> ${vida(um)}`);
      check("limite por jogador", vagasDeServo(p.id) === SERVO.porJogador && ergue(p, 3, 5) === 2 && meus().length === 2, `${meus().length}`);
      ergue(q, 3, 2);
      check("limite no servidor", necroTeste.servos.length <= SERVO.noServidor, `${necroTeste.servos.length}`);
      desfazServos(q.id);

      for (const s of meus()) s.ate = system.currentTick;
      await wait(5);
      check("somem com o tempo", meus().length === 0);
      ergue(p, 3, 2);
      for (const s of meus()) s.dim = "minecraft:the_end";
      await wait(5);
      check("somem se o dono mudar de dimensão", meus().length === 0);
      ergue(p, 3, 2);
      p.kill();
      await wait(10);
      check("somem se o dono morrer", meus().length === 0);
      T.eu.s.respawn();
      await wait(20);
      await T.poe(T.eu, 0, 0);

      // ---- o servo nasce em pé: encosta, neve em camadas e laje, nunca dentro de bloco ----
      const bx = Math.floor(C.x), by = Math.floor(C.y), bz = Math.floor(C.z);
      const mexidos: { x: number; y: number; z: number }[] = [];
      const poeBloco = (x: number, y: number, z: number, id: string, estados?: Record<string, string | number>) => {
        const onde = { x: bx + x, y: by + y, z: bz + z };
        dim.getBlock(onde)!.setPermutation(BlockPermutation.resolve(id, estados));
        mexidos.push(onde);
      };
      const terrenos: [string, () => void, number][] = [
        ["encosta", () => { for (let x = -4; x <= 4; x++) for (let z = 1; z <= 3; z++) for (let y = 0; y <= 1; y++) poeBloco(x, y, z, "minecraft:stone"); }, 2],
        ["neve em camadas", () => { for (let x = -4; x <= 4; x++) for (let z = 1; z <= 3; z++) poeBloco(x, 0, z, "minecraft:snow_layer", { height: 3 }); }, 0.5],
        ["laje", () => { for (let x = -4; x <= 4; x++) for (let z = 1; z <= 3; z++) poeBloco(x, 0, z, "minecraft:smooth_stone_slab", { "minecraft:vertical_half": "bottom" }); }, 0.5],
      ];
      for (const [nome, monta, alto] of terrenos) {
        desfazServos(p.id);
        T.limpa();
        await T.poe(T.eu, 0, 0);
        await T.olha({ x: C.x, y: C.y + 1.6, z: C.z + 10 });
        monta();
        ergue(p, 3, 2);
        const pes = meus().map((s) => ({ ...s.e.location }));
        check(`nasce em pé sobre ${nome}`, pes.length === 2 && pes.every((l) => Math.abs(l.y - (C.y + alto)) < 0.01), pes.map((l) => (l.y - C.y).toFixed(2)).join(" "));
        await wait(12);
        check(`andando na ${nome} continua por cima`, meus().every((s) => { const l = s.e.location; const b = dim.getBlock({ x: l.x, y: l.y + 0.6, z: l.z }); return !!b && (b.isAir || b.typeId === "minecraft:snow_layer"); }));
        desfazServos(p.id);
        for (const q2 of mexidos.splice(0)) dim.getBlock(q2)?.setType("minecraft:air");
      }
      check("sem chão por perto, não há altura", chaoEm(dim, C.x, C.y + 40, C.z) === undefined);
      T.limpa();
      await T.poe(T.eu, 0, 0);

      // sobra de antes de reiniciar: entidade sem registro
      const solto = dim.spawnEntity(TIPO_SERVO, { x: C.x + 3, y: C.y, z: C.z });
      varreSobras();
      await wait(2);
      check("sobra sem dono é limpa", !solto.isValid);

      T.limpa();
      protege(p);
      const bicho = await T.alvo(0, 3);
      const perdeu = async () => {
        await wait(12);
        health(p)!.resetToMaxValue();
        const h = vida(p);
        dealDamage(p, 10, bicho, "entityAttack");
        await wait(1);
        return h - vida(p);
      };
      const com = await perdeu();
      necroTeste.guardas.clear();
      const sem = await perdeu();
      check("osso guardião corta parte do golpe", com < sem && com > sem * (1 - GUARDA.corta - 0.15), `${com.toFixed(1)} contra ${sem.toFixed(1)}`);

      health(p)!.setCurrentValue(2);
      getRT(p).mp = 0;
      abreSuspiro(p);
      let colhidos = 0;
      for (let i = 0; i < SUSPIRO.usos + 2; i++) if (colhe(p.location, p.dimension.id)) colhidos++;
      check("último suspiro tem limite", colhidos === SUSPIRO.usos && vida(p) > 2 && getRT(p).mp > 0, `${colhidos} vezes, vida ${vida(p).toFixed(1)}`);
      abreSuspiro(p);
      health(p)!.setCurrentValue(2);
      const morre = await T.alvo(2, 2);
      morre.kill();
      await wait(5);
      check("inimigo que morre perto alimenta", vida(p) > 2 && living(p));

      // ---- povos ----
      const perto = [{ povo: "feerico" }, { povo: "shadar" }, { povo: "forjado" }];
      const d = getData(p);
      delete d.necro;
      d.rep = { feerico: 30, shadar: 30, forjado: 30 };
      for (let i = 0; i < 6; i++) {
        mortosTeste.ultima.clear();
        usouNecromancia(p, perto);
      }
      check("quem detesta tira respeito até o teto do dia", d.rep.feerico === 30 - REGRA.tetoDia, `${d.rep.feerico}`);
      check("quem tolera ou respeita não tira", d.rep.shadar === 30 && d.rep.forjado === 30);
      check("primeiro aviso marcado", !!getData(p).necro?.avisado);
      d.necro!.dia = "outro dia";
      viraDiaDosMortos(p);
      check("no dia seguinte um pouco volta", d.rep.feerico === 30 - REGRA.tetoDia + REGRA.volta && d.necro!.dia === todayKey(), `${d.rep.feerico}`);

      // caminho de verdade: vila registrada perto
      delete d.necro;
      mortosTeste.ultima.clear();
      d.rep = { ventano: 20 };
      worldSet("villages", [...vilas, { id: "sim_necro", raceId: "ventano", center: { x: p.location.x, y: C.y, z: p.location.z }, posts: [] }]);
      await lanca("ultimo_suspiro");
      check("magia perto da vila custa respeito", d.rep.ventano === 20 - REGRA.perda, `${d.rep.ventano}`);
    } finally {
      worldSet("villages", vilas);
      necroTeste.guardas.clear();
      necroTeste.suspiros.clear();
      desfazServos(p.id);
      desfazServos(q.id);
      semRequisito.delete(p.id);
      delete getData(p).necro;
    }
    log("[simnecromancia] fim");
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simnecromancia") void run();
});
