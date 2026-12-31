/**
 * Sarça, a magia de ataque do começo do Druida: regra, fila, parede, degrau, quem não se fere, custo, recarga, esquiva,
 * personagem antigo e o dano por minuto do nível 1. scriptevent fendas:simespinhos (SÓ no mundo de teste)
 */
import { BlockVolume, Entity, EquipmentSlot, ItemStack, system, world } from "@minecraft/server";
import { ORIGIN_EXTRA, ORIGIN_KIT, SKILLS, canUse, migrate, originKit, slots } from "../build/memory";
import { ABILITIES, castSelected, custoMana } from "../classes/abilities";
import { getMarks, tryDodge } from "../combat/combat";
import { lockTarget, toggleLock } from "../combat/lockon";
import { getRT, maxMp, maxSt, setClass } from "../combat/state";
import { ATTR_KEYS, getData } from "../core/data";
import { health, log } from "../core/util";
import { artefatoTeste } from "../magia/artefatos";
import { cancela, estaConjurando } from "../magia/conjuracao";
import { SARCA, SARCA_ID } from "../magia/sarca";
import { VEU } from "../magia/veu_dados";
import { palco, wait } from "./sim_poderes_shadar";

const SELO = "fendas:selo_sagrado", CENTELHA = "fendas:artefato_arcano", VARINHA = "fendas:varinha_aprendiz", CAJADO = "fendas:cajado_aprendiz";

async function run() {
  await palco("espinhos", "", 16300, async (T) => {
    const { check, p, amigo, C, dim } = T;
    const q = amigo.p;
    const d = () => getData(p);
    const r = () => getRT(p);
    const eq = () => p.getComponent("minecraft:equippable")!;
    const X = Math.floor(C.x), Y = C.y, Z = Math.floor(C.z);
    // quem nasce ou cai na plataforma entra na linha: sai, e o registro diz quem era
    const vigia = system.runInterval(() => {
      for (const m of dim.getEntities({ location: C, maxDistance: 45 })) {
        if (m.typeId === "minecraft:player" || m.hasTag("fendas_teste") || !m.typeId.startsWith("minecraft:") || !m.getComponent("minecraft:health")) continue;
        log("[simespinhos] INTRUSO", m.typeId);
        m.remove();
      }
    }, 2);

    const nasce = (cls: string) => {
      setClass(p, cls);
      Object.assign(d(), { race: "", lvl: 1, maestria: {}, familiares: undefined });
      for (const k of ATTR_KEYS) d().bonus[k] = 0;
    };
    const cheio = () => {
      Object.assign(r(), { mp: maxMp(d()), st: maxSt(d()), exhaustedUntil: 0, dodgeUntil: 0, livreEm: 0 });
      r().cd.clear();
    };
    const blocos = (x1: number, y1: number, z1: number, x2: number, y2: number, z2: number, tipo: string) =>
      dim.fillBlocks(new BlockVolume({ x: X + x1, y: Y + y1, z: Z + z1 }, { x: X + x2, y: Y + y2, z: Z + z2 }), tipo);
    const frente = () => T.olha({ x: C.x, y: C.y + 1.6, z: C.z + 7 });
    const limpo = async () => {
      cancela(p, "item");
      T.limpa();
      blocos(-8, 0, -4, 8, 4, 12, "minecraft:air");
      blocos(-8, -1, -4, 8, -1, 12, "minecraft:stone");
      await T.poe(T.eu, 0, 0);
      await T.poe(amigo, -18, -18);
      nasce("druida");
      eq().setEquipment(EquipmentSlot.Mainhand, new ItemStack(SELO, 1));
      eq().setEquipment(EquipmentSlot.Offhand, undefined);
      Object.assign(d(), { learned: [SARCA_ID], equip: [SARCA_ID], abilSel: { selo: SARCA_ID } });
      cheio();
      await frente();
      await wait(5);
    };
    /** husk comum: morto-vivo, sem couraça nem vida multiplicada, parado */
    const morto = async (x: number, z: number, y = 0): Promise<Entity> => {
      const e = dim.spawnEntity("minecraft:husk" as never, T.em(x, z, y));
      e.addTag("fendas_teste");
      e.addEffect("slowness", 4000, { amplifier: 10, showParticles: false });
      await wait(6);
      e.removeEffect("slowness");
      e.teleport(T.em(x, z, y), { keepVelocity: false });
      return e;
    };
    const perdeu = (e: Entity) => health(e)!.effectiveMax - T.vida(e);
    const lanca = async () => {
      const mp = r().mp, t0 = system.currentTick;
      castSelected(p);
      const comecou = estaConjurando(p);
      while (estaConjurando(p) && system.currentTick - t0 < 60) await wait(1);
      await wait(SARCA.passos.length * SARCA.cada + 3);
      return { comecou, mana: mp - r().mp };
    };
    /** acertos por alvo, para nenhum levar duas vezes a mesma linha */
    const conta = () => {
      const n = new Map<string, number[]>();
      const h = world.afterEvents.entityHurt.subscribe((ev) => {
        if (ev.damageSource.damagingEntity?.id === p.id) n.set(ev.hurtEntity.id, [...(n.get(ev.hurtEntity.id) ?? []), ev.damage]);
      });
      return { de: (e: { id: string }) => n.get(e.id) ?? [], fim: () => world.afterEvents.entityHurt.unsubscribe(h) };
    };

    try {
      // ---- Druida novo ----
      nasce("druida");
      Object.assign(d(), { learned: undefined, equip: undefined, originKit: true });
      migrate(p);
      check("druida novo: sabe e memorizou a Sarça, o Bosque e o Véu", [SARCA_ID, "bosque", VEU.id].every((i) => d().learned!.includes(i) && d().equip!.includes(i)), `${d().learned} / ${d().equip}`);
      check("druida novo: só estas três", d().learned!.length === 3, `${d().learned}`);
      check("druida: o catalisador do começo é o selo", ORIGIN_KIT.druida.includes(SELO) && originKit("druida").some((i) => i.typeId === SELO), ORIGIN_KIT.druida.join());
      eq().setEquipment(EquipmentSlot.Mainhand, new ItemStack(SELO, 1));
      check("druida nível 1: consegue usar com o selo", !canUse(p, SARCA_ID).why, canUse(p, SARCA_ID).why);
      check("nenhuma outra origem começa com ela", Object.entries(ORIGIN_EXTRA).filter(([, v]) => v.includes(SARCA_ID)).map(([k]) => k).join() === "druida");

      // ---- parado ----
      await limpo();
      let a = await morto(0, 4);
      let c = conta();
      const custo = custoMana(p, ABILITIES.get(SARCA_ID)!);
      let x = await lanca();
      c.fim();
      check("morto-vivo parado: sofre uma vez", c.de(a).length === 1 && perdeu(a) > 3, `${c.de(a).map((v) => v.toFixed(2))} perdeu ${perdeu(a).toFixed(2)}`);
      check("atrasa, sem prender", (a.getEffect("slowness")?.amplifier ?? -1) === 1, `${a.getEffect("slowness")?.amplifier}`);
      check("não empurra", Math.hypot(a.location.x - C.x, a.location.z - (C.z + 4)) < 0.6, `${(a.location.x - C.x).toFixed(2)},${(a.location.z - C.z).toFixed(2)}`);
      check("cobra a mana", Math.abs(x.mana - custo) < 2 && custo > 0, `custo ${custo.toFixed(1)}, pagou ${x.mana.toFixed(1)}`);
      const resta = (r().cd.get(SARCA_ID) ?? 0) - system.currentTick;
      check("entra em recarga curta", resta > 20 && resta <= ABILITIES.get(SARCA_ID)!.cd * 2, `${resta} ticks`);
      x = await lanca();
      check("na recarga não sai", !x.comecou && x.mana <= 0, `${x.comecou} ${x.mana.toFixed(1)}`);
      cheio();
      r().mp = 1;
      x = await lanca();
      check("sem mana não sai", !x.comecou && r().mp >= 1, `${x.comecou} ${r().mp.toFixed(1)}`);

      // ---- três em linha ----
      await limpo();
      const fila = [await morto(0, 2), await morto(0, 4), await morto(0, 6)];
      c = conta();
      await lanca();
      c.fim();
      check("pega três em linha, uma vez cada", fila.every((e) => c.de(e).length === 1), fila.map((e) => `${c.de(e).length}:${perdeu(e).toFixed(2)}`).join(" "));

      // ---- errar de lado e passar do fim ----
      await limpo();
      a = await morto(2.6, 4);
      let b = await morto(0, 9);
      c = conta();
      await lanca();
      c.fim();
      check("ao lado não fere", !c.de(a).length, `${c.de(a)} em ${(a.location.x - C.x).toFixed(1)},${(a.location.z - C.z).toFixed(1)}`);
      check("além da ponta não fere", !c.de(b).length, `${c.de(b)} em ${(b.location.z - C.z).toFixed(1)}`);

      // ---- parede ----
      await limpo();
      blocos(-3, 0, 3, 3, 2, 3, "minecraft:stone");
      a = await morto(0, 1.8);
      b = await morto(0, 5);
      c = conta();
      await lanca();
      c.fim();
      check("parede barra: antes dela fere", c.de(a).length === 1, `${c.de(a)}`);
      check("parede barra: atrás dela não", !c.de(b).length, `${c.de(b)}`);
      await limpo();
      blocos(-3, 0, 3, 3, 2, 3, "minecraft:glass_pane");
      b = await morto(0, 5);
      c = conta();
      await lanca();
      c.fim();
      check("vidraça fina também barra", !c.de(b).length, `${c.de(b)}`);

      // ---- degrau ----
      await limpo();
      blocos(-3, 0, 3, 3, 0, 9, "minecraft:stone");
      a = await morto(0, 5, 1);
      c = conta();
      await lanca();
      c.fim();
      check("sobe um degrau", c.de(a).length === 1, `${c.de(a)} y ${(a.location.y - Y).toFixed(2)}`);
      await limpo();
      blocos(-3, 0, -2, 3, 0, 2, "minecraft:stone");
      await T.poe(T.eu, 0, 0);
      p.teleport(T.em(0, 0, 1), { keepVelocity: false });
      await wait(8);
      await T.olha({ x: C.x, y: C.y + 2.6, z: C.z + 7 });
      a = await morto(0, 5);
      c = conta();
      await lanca();
      c.fim();
      check("desce um degrau", c.de(a).length === 1, `${c.de(a)} eu ${(p.location.y - Y).toFixed(2)}, ele ${(a.location.y - Y).toFixed(2)}`);

      // ---- quem não se fere, e os blocos ----
      await limpo();
      await T.poe(amigo, 0, 2);
      const morador = dim.spawnEntity("minecraft:villager_v2" as never, T.em(0, 3.2));
      const lobo = dim.spawnEntity("fendas:fam_lobo" as never, T.em(0, 4.2));
      const bicho = dim.spawnEntity("minecraft:cow" as never, T.em(0, 5.2));
      bicho.nameTag = "Mimosa";
      for (const e of [morador, lobo, bicho]) {
        e.addTag("fendas_teste");
        e.addEffect("slowness", 4000, { amplifier: 10, showParticles: false });
      }
      blocos(1, 0, 4, 1, 0, 4, "minecraft:poppy");
      await wait(8);
      const vivos = [q, morador, lobo, bicho] as Entity[];
      const antes = vivos.map((e) => T.vida(e));
      const tipos = () => SARCA.passos.map((z) => `${dim.getBlock(T.em(0, z, 0))?.typeId}/${dim.getBlock(T.em(0, z, -1))?.typeId}`).join() + dim.getBlock({ x: X + 1, y: Y, z: Z + 4 })?.typeId;
      const chao = tipos();
      c = conta();
      await lanca();
      c.fim();
      await wait(20); // a luz do rompimento é um bloco temporário
      vivos.forEach((e, i) => {
        const nome = ["aliado", "morador", "familiar", "bicho com nome"][i];
        check(`${nome} intacto`, !c.de(e).length && T.vida(e) >= antes[i], `${antes[i].toFixed(1)} -> ${T.vida(e).toFixed(1)}`);
      });
      check("nenhum bloco muda", tipos() === chao);
      for (const e of [morador, lobo, bicho]) if (e.isValid) e.remove();

      // ---- mira travada ----
      await limpo();
      a = await morto(2.5, 4);
      await T.olha(a);
      toggleLock(p);
      check("travou no alvo", lockTarget(p)?.id === a.id, `${lockTarget(p)?.typeId}`);
      await frente();
      c = conta();
      await lanca();
      c.fim();
      toggleLock(p);
      check("travada, vai no alvo mesmo de lado", c.de(a).length === 1, `${c.de(a)} em ${(a.location.x - C.x).toFixed(1)},${(a.location.z - C.z).toFixed(1)}`);

      // ---- esquiva desiste ----
      await limpo();
      a = await morto(0, 4);
      c = conta();
      const mp = r().mp;
      castSelected(p);
      await wait(3);
      const estava = estaConjurando(p);
      tryDodge(p);
      await wait(30);
      c.fim();
      const espera = (r().cd.get(SARCA_ID) ?? 0) - system.currentTick; // desistida: só o instante antes de tentar de novo
      check("esquiva cancela o preparo, sem cobrar", estava && !estaConjurando(p) && !c.de(a).length && r().mp >= mp - 0.01 && espera <= 0, `${estava} acertos ${c.de(a).length} mana ${(mp - r().mp).toFixed(1)} espera ${espera}`);
      await wait(20);
      check("não sobra entidade", !dim.getEntities({ type: "fendas:vfx_dr_espinhos", location: C, maxDistance: 60 }).length, `${dim.getEntities({ type: "fendas:vfx_dr_espinhos", location: C, maxDistance: 60 }).length}`);

      // ---- personagem antigo ----
      nasce("druida");
      Object.assign(d(), { learned: ["bosque", VEU.id], equip: ["bosque", VEU.id], originKit: true, memStones: 0 });
      migrate(p);
      migrate(p);
      check("antigo com vaga: aprende e memoriza, uma vez", d().learned!.join() === `bosque,${VEU.id},${SARCA_ID}` && d().equip!.join() === `bosque,${VEU.id},${SARCA_ID}`, `${d().learned} / ${d().equip}`);
      Object.assign(d(), { learned: ["bosque", VEU.id, "luz", "orbe"], equip: ["bosque", "luz", "orbe"] });
      migrate(p);
      check("antigo sem vaga: aprende e não tira nada do lugar", d().learned!.join() === `bosque,${VEU.id},luz,orbe,${SARCA_ID}` && d().equip!.join() === "bosque,luz,orbe" && slots(d()) === 3, `${d().learned} / ${d().equip}`);

      // ---- dano por uso: perto de 70% da primeira magia do Feiticeiro ----
      const porUso = async (cls: string, id: string, foco: string) => {
        await limpo();
        nasce(cls);
        Object.assign(d(), { learned: [id], equip: [id], abilSel: { cajado: id, selo: id } });
        eq().setEquipment(EquipmentSlot.Mainhand, new ItemStack(foco, 1));
        cheio();
        await frente();
        const vezes: number[] = [];
        for (let i = 0; i < 2; i++) {
          const e = await morto(0, 4);
          await T.olha(e);
          cheio();
          const cc = conta();
          await lanca();
          await wait(14);
          cc.fim();
          vezes.push(cc.de(e).reduce((s, v) => s + v, 0));
          e.remove();
        }
        return vezes[1]; // a primeira do Feiticeiro sai carregada pela passiva
      };
      const sarca = await porUso("druida", SARCA_ID, SELO);
      const raio = await porUso("feiticeiro", "lanca_raios", VARINHA);
      check("por uso, perto de 70% da Lança de Raios", sarca / raio >= 0.6 && sarca / raio <= 0.8, `sarça ${sarca.toFixed(2)}, lança ${raio.toFixed(2)}: ${((100 * sarca) / raio).toFixed(0)}%`);

      // ---- dano por minuto num morto-vivo, nível 1, com o artefato e o foco do começo ----
      const minuto = async (cls: string, foco: string, magias: string[]) => {
        await limpo();
        nasce(cls);
        Object.assign(d(), { learned: [...magias], equip: [...magias] }); // o jogo junta nelas o que a origem ensina
        eq().setEquipment(EquipmentSlot.Mainhand, new ItemStack(foco, 1));
        eq().setEquipment(EquipmentSlot.Offhand, new ItemStack(CENTELHA, 1));
        artefatoTeste.livre.delete(p.id);
        cheio();
        const e = await morto(0, 6);
        e.addEffect("health_boost", 20000, { amplifier: 40, showParticles: false }); // um golpe forte não pode matar a medida
        await wait(2);
        health(e)!.resetToMaxValue();
        await T.olha(e);
        let soma = 0, ultima = T.vida(e), vez = 0, parou = 0;
        const golpes: number[] = [], lancou: Record<string, number> = {};
        const ouve = conta();
        const t0 = system.currentTick;
        while (system.currentTick - t0 < 1200) {
          const prontas = magias.filter((m) => (r().cd.get(m) ?? 0) <= system.currentTick && (m !== "maldicao" || getMarks(e).cursedUntil <= system.currentTick) && (cls === "bruxo" || custoMana(p, ABILITIES.get(m)!) <= r().mp)); // o Bruxo, sem mana, paga com vida
          if (cls === "bruxo") health(p)!.resetToMaxValue(); // a passiva dele: a vida paga o que falta de mana
          if (prontas.length && !estaConjurando(p) && system.currentTick >= parou) {
            const m = prontas[vez++ % prontas.length];
            d().abilSel = { cajado: m, selo: m };
            castSelected(p);
            lancou[m] = (lancou[m] ?? 0) + 1;
            parou = system.currentTick + 4;
          } else if (!estaConjurando(p)) T.s.attack();
          await wait(2);
          soma += Math.max(0, ultima - T.vida(e));
          e.teleport(T.em(0, 6), { keepVelocity: false });
          health(e)!.resetToMaxValue();
          ultima = T.vida(e);
        }
        golpes.push(...ouve.de(e));
        ouve.fim();
        const porValor: Record<string, number> = {};
        for (const v of golpes) porValor[v.toFixed(1)] = (porValor[v.toFixed(1)] ?? 0) + 1;
        log("[simespinhos] DPM", cls, magias.join("+") || "só artefato", `${soma.toFixed(0)}, mana no fim ${r().mp.toFixed(0)}, lançou ${JSON.stringify(lancou)}, golpes ${JSON.stringify(porValor)}`);
        return soma;
      };
      const antesD = await minuto("druida", SELO, []);
      const depois = await minuto("druida", SELO, [SARCA_ID]);
      const mago = await minuto("mago", CAJADO, ["orbe"]);
      const feit = await minuto("feiticeiro", VARINHA, ["lanca_raios", "brasa"]);
      const bruxo = await minuto("bruxo", VARINHA, ["maldicao", "fogo_fatuo"]);
      const linha = `antes ${antesD.toFixed(0)}, depois ${depois.toFixed(0)}, mago ${mago.toFixed(0)}, feiticeiro ${feit.toFixed(0)}, bruxo ${bruxo.toFixed(0)}`;
      check("druida bate mais que antes", depois > antesD * 1.05, linha);
      check("e continua abaixo de Mago, Feiticeiro e Bruxo", depois < mago && depois < feit && depois < bruxo, linha);
      check("dano base registrado", SKILLS[SARCA_ID].base > 0, `${SKILLS[SARCA_ID].base}`);
    } finally {
      system.clearRun(vigia);
      cancela(p, "item");
      d().maestria = {};
      blocos(-8, 0, -4, 8, 4, 12, "minecraft:air");
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simespinhos") void run();
});
