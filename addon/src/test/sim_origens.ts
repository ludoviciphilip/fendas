/**
 * 0.16.14: as cinco regras das origens físicas (o caso que liga e o vizinho que não liga) e a tabela das dez origens lado a
 * lado. scriptevent fendas:simorigens_regras e fendas:simorigens_tabela (fendas:simorigens roda as duas). SÓ no mundo de teste.
 *
 * O que o servidor cobra do teste: em Difícil o golpe de um bicho chega 1,5x (a base se mede na mesma pessoa, sem a regra);
 * todo golpe empurra, então cada um volta para o lugar antes do seguinte; o bicho vivo se vira para o jogador sozinho, então
 * o giro é posto no mesmo tick do golpe; e a mão principal é a casa escolhida da mochila (esvaziá-la desarma o boneco).
 */
import { Entity, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { SimulatedPlayer, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { ORIGIN_EXTRA, ORIGIN_KIT, ORIGIN_SKILL, canUse, engrave, originKit, semRequisito } from "../build/memory";
import { CATALYSTS, weaponKind } from "../build/scaling";
import { ABILITIES, abilitiesFor, castSelected, custoMana } from "../classes/abilities";
import { CLASSES, CLASS_BY_ID } from "../classes/defs";
import { fere } from "../classes/golpe_util";
import { ferir } from "../classes/tiro_util";
import { forgetMarks, getMarks, tryDodge } from "../combat/combat";
import { ATTR_MAX } from "../combat/curva";
import { dispara, soltaFlecha, tiroTeste } from "../combat/distancia";
import { escudoDe, estadoDe } from "../combat/guarda";
import { lockTarget, toggleLock } from "../combat/lockon";
import { ESCUDOS } from "../combat/guarda_dados";
import { ORIGENS, armaSombra, fatorDistancia, origensTeste } from "../combat/origens";
import { applyVigor, getRT, maxMp, maxSt, setClass, total } from "../combat/state";
import { TETO_BONUS, TIROS } from "../combat/tiro_dados";
import { ATTR_KEYS, AttrKey, getData } from "../core/data";
import { dealDamage, health, log, now } from "../core/util";
import { cancela, estaConjurando } from "../magia/conjuracao";
import { artefatoTeste } from "../magia/artefatos";
import { BUILD } from "./sim_nivel";
import { palco, wait } from "./sim_poderes_shadar";

const HPMUL = 10;
/** ticks de cada medida da tabela */
const JANELA = 300;
/** nível 20: o que troca no kit (arma de diamante ou catalisador equivalente; o Guerreiro já forjou o de Cavaleiro) */
const NIVEL20: Record<string, string> = {
  "minecraft:iron_sword": "minecraft:diamond_sword",
  "fendas:maca_ferro": "fendas:maca_diamante",
  "fendas:adaga_ferro": "fendas:adaga_diamante",
  "fendas:espada_curta_ferro": "fendas:espada_curta_diamante",
  "fendas:luvas_ferro": "fendas:luvas_diamante",
  "fendas:arco_curto": "fendas:arco_longo",
  "fendas:cajado_aprendiz": "fendas:cajado_erudito",
  "fendas:selo_sagrado": "fendas:selo_aurora",
  "fendas:violino_tempestade": "fendas:sinos_carrilhao",
};
/** varinha do nível 20: a que cada um ganharia de um chefe */
const VARINHA20: Record<string, string> = { bruxo: "fendas:varinha_bruxa", feiticeiro: "fendas:varinha_estrelas" };
const existe = (id: string) => {
  try {
    new ItemStack(id, 1);
    return true;
  } catch {
    return false;
  }
};
const n2 = (x: number) => x.toFixed(2);

async function run(nome: string, parte: string) {
  await palco(nome, "herdeiro", 17500, async (T) => {
    const { check, p, amigo, C, dim } = T;
    const s = T.s as SimulatedPlayer;
    const q = amigo.p;
    const d = () => getData(p);
    const r = () => getRT(p);
    const eq = p.getComponent("minecraft:equippable")!;
    const inv = p.getComponent("minecraft:inventory")!.container!;
    const aviso = (t: string) => log("AVISO [simorigens]", t);

    // além dos monstros que o palco já varre: bicho que anda para cima do boneco sai, e o registro diz quem era
    const vigia = system.runInterval(() => {
      for (const e of dim.getEntities({ location: C, maxDistance: 45 })) {
        if (e.typeId === "minecraft:player" || e.hasTag("fendas_teste") || !e.getComponent("minecraft:health")) continue;
        if (!e.typeId.startsWith("minecraft:") && !e.matches({ families: ["monster"] })) continue; // efeitos e afins são do jogo
        log("[simorigens] INTRUSO", e.typeId);
        e.remove();
      }
    }, 5);

    // o golpe de zero do próprio boneco não pode desfazer magia nem empurrar
    const mudo = world.beforeEvents.entityHurt.subscribe((ev) => {
      const de = ev.damageSource.damagingEntity;
      if (ev.damage <= 0 && ev.hurtEntity.typeId === "minecraft:player" && de?.typeId === "minecraft:vindicator") ev.cancel = true;
    });

    const mao = (id?: string) => eq.setEquipment(EquipmentSlot.Mainhand, id ? new ItemStack(id, 1) : undefined);
    const outra = (id?: string) => eq.setEquipment(EquipmentSlot.Offhand, id ? new ItemStack(id, 1) : undefined);
    /** o escudo do kit; enquanto o item de outra equipe não existir neste ramo, avisa e usa o de Cavaleiro */
    const escudoDoKit = (cls: string) => {
      const id = (ORIGIN_KIT[cls] ?? []).find((x) => x.startsWith("fendas:escudo_"));
      if (!id) return undefined;
      if (ESCUDOS[id] && existe(id)) return id;
      aviso(`${id} ainda não existe neste ramo; a medida usa o Escudo de Cavaleiro`);
      return "fendas:escudo_cavaleiro";
    };
    const nasce = (cls: string, lvl = 1) => {
      setClass(p, cls);
      const sabe = [ORIGIN_SKILL[cls], ...(ORIGIN_EXTRA[cls] ?? [])];
      Object.assign(d(), { race: "", lvl, maestria: {}, familiares: undefined, originKit: true, learned: [...sabe], equip: [...sabe], abilSel: {} });
      for (const k of ATTR_KEYS) d().bonus[k] = 0;
    };
    const zera = () => {
      Object.assign(r(), { st: maxSt(d()), mp: maxMp(d()), exhaustedUntil: 0, folegoEm: 0, livreEm: 0, dodgeUntil: 0, lastSwingTick: -999, perfectBonusUntil: 0, comboStep: 0, pendingExpiry: 0, especial: undefined, fila: undefined, atual: undefined, sustenta: undefined, carga: 0 });
      r().cd.clear();
      estadoDe(p).quebradoAte = 0;
      origensTeste.revide.clear();
      origensTeste.sombra.clear();
      origensTeste.escudoAlto.clear();
    };
    const pronto = async (cls: string, lvl = 1) => {
      cancela(p, "item");
      p.isSneaking = false;
      T.limpa();
      await poe(T.eu, 0, 0);
      await poe(amigo, -18, -18);
      nasce(cls, lvl);
      mao();
      outra();
      zera();
      await wait(8);
      applyVigor(p);
      T.cura();
    };
    /** inimigo comum, parado, sem couraça e que não fere; `costas` = olhando para o outro lado */
    const boneco = async (x: number, z: number, costas = false): Promise<Entity> => {
      // vindicador: inimigo comum do jogo, vivo (o bônus contra mortos-vivos fica fora) e sem IA por script, que bateria sozinha
      const e = dim.spawnEntity("minecraft:vindicator", T.em(x, z));
      e.addTag("fendas_teste");
      e.setDynamicProperty("fendas:hpmul", HPMUL);
      e.nameTag = "Boneco";
      for (const k of ["head", "chest", "legs", "feet"]) e.runCommand(`replaceitem entity @s slot.armor.${k} 0 air`);
      e.addEffect("slowness", 20000, { amplifier: 250, showParticles: false });
      e.addEffect("weakness", 20000, { amplifier: 250, showParticles: false });
      await wait(10);
      vira(e, x, z, costas);
      await wait(4);
      return e;
    };
    const casa = new Map<string, () => void>();
    function vira(e: Entity, x: number, z: number, costas = false) {
      casa.set(e.id, () => vira(e, x, z, costas));
      // de onde o jogador vai estar: no começo do palco
      const de = p.location;
      const para = costas ? { x: 2 * (C.x + x) - de.x, y: C.y + 1, z: 2 * (C.z + z) - de.z } : { x: de.x, y: C.y + 1, z: de.z };
      e.teleport(T.em(x, z), { facingLocation: para, keepVelocity: false });
    }
    const olha = (e: Entity, alto = 1) => s.lookAtLocation({ x: e.location.x, y: e.location.y + alto, z: e.location.z });
    const limpaMarcas = (e: Entity) => {
      forgetMarks(e.id);
      getMarks(e).rachadaAte = now() + 100000; // sem couraça: o desconto fixo entortaria as razões
    };
    /** cosseno entre o olhar de `e` e o jogador: 1 = de frente, -1 = de costas (menor que -0,5 é pelas costas) */
    const encara = (e: Entity) => {
      const v = e.getViewDirection(), x = p.location.x - e.location.x, z = p.location.z - e.location.z;
      return (v.x * x + v.z * z) / ((Math.hypot(v.x, v.z) || 1) * (Math.hypot(x, z) || 1));
    };
    /** o ângulo e a distância no instante do último golpe medido por `tirou` */
    let naHora = { cos: 0, dist: 0 };
    /** o que `f` tirou de `e` (soma dos acertos, na vida cheia) */
    const tirou = async (e: Entity, f: () => void, espera = 2) => {
      await wait(12);
      casa.get(e.id)?.();
      await wait(2);
      limpaMarcas(e);
      health(e)!.resetToMaxValue();
      let soma = 0;
      const ouve = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === e.id && (soma += ev.damage * HPMUL)));
      const antes = world.beforeEvents.entityHurt.subscribe((ev) => {
        if (ev.hurtEntity.id === e.id) naHora = { cos: encara(e), dist: Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z) };
      });
      casa.get(e.id)?.(); // de novo, no mesmo tick do golpe: o bicho se vira sozinho
      f();
      await wait(espera);
      world.afterEvents.entityHurt.unsubscribe(ouve);
      world.beforeEvents.entityHurt.unsubscribe(antes);
      return soma;
    };
    const golpe = (e: Entity, causa = "entityAttack", tipo?: string, dano = 10) => tirou(e, () => void dealDamage(e, dano, p, causa, tipo));
    /** onde cada jogador deve estar quando apanha ou defende */
    const lugar = new Map<string, [number, number]>();
    const volta_ = async (j: Player) => {
      const l = lugar.get(j.id);
      if (l) j.teleport(T.em(l[0], l[1]), { keepVelocity: false });
      await wait(3);
    };
    const poe = async (quem: typeof T.eu, x: number, z: number) => {
      lugar.set(quem.p.id, [x, z]);
      await T.poe(quem, x, z);
    };
    /** golpe de `de` em `alvo`, no lugar dele; devolve a vida perdida (já com a dificuldade do mundo) */
    const apanha = async (alvo: Player, de: Entity, dano = 10) => {
      await wait(12);
      await volta_(alvo);
      health(alvo)!.resetToMaxValue();
      const h = T.vida(alvo);
      dealDamage(alvo, dano, de, "entityAttack");
      await wait(1);
      return h - T.vida(alvo);
    };
    /** ergue o escudo (já na mão esquerda), defende um golpe de `de` pela frente e baixa */
    const defende = async (de: Entity) => {
      p.isSneaking = false;
      await wait(36);
      await volta_(p);
      zera_guarda();
      olha(de);
      p.isSneaking = true;
      await wait(10); // passada a janela do parry: é bloqueio
      const antes = estadoDe(p).bloqueios + estadoDe(p).parries;
      health(p)!.resetToMaxValue();
      dealDamage(p, 4, de, "entityAttack");
      await wait(2);
      p.isSneaking = false;
      return estadoDe(p).bloqueios + estadoDe(p).parries > antes;
    };
    const zera_guarda = () => Object.assign(r(), { st: maxSt(d()), exhaustedUntil: 0, livreEm: 0, lastSwingTick: -999, dodgeUntil: 0 });
    const usa = async (id: string) => {
      d().abilSel = { arma: id, selo: id, cajado: id, instrumento: id, emblema: id };
      r().cd.delete(id);
      castSelected(p);
      const t0 = now();
      while (estaConjurando(p) && now() - t0 < 120) await wait(1);
      await wait(6);
    };

    // ====================================================================== regras
    async function regras() {
      // ---- textos e kits ----
      for (const id of ["guerreiro", "paladino", "arqueiro", "assassino", "monge"]) {
        const c = CLASS_BY_ID.get(id)!;
        check(`${id}: passiva curta e sem jargão`, c.passive.includes(": ") && c.passive.length <= 160 && !/tick|buff|debuff|DoT/i.test(c.passive + c.role), `${c.passive.length}`);
      }
      check("nenhuma origem começa de armadura", CLASSES.every((c) => !(ORIGIN_KIT[c.id] ?? []).some((i) => /helmet|chestplate|leggings|boots/.test(i))));
      check("todo kit cabe nas quatro vagas", CLASSES.every((c) => (ORIGIN_KIT[c.id] ?? []).length <= 4));
      const kp = ORIGIN_KIT.paladino;
      check("paladino: maça, selo, escudo ferrado e cura, sem poção de mana", ["fendas:maca_ferro", "fendas:selo_sagrado", "fendas:escudo_ferrado", "fendas:pocao_cura_1"].every((i) => kp.includes(i)) && !kp.includes("fendas:pocao_mana"), kp.join(","));
      check("guerreiro: começa com o escudo de ferro", ORIGIN_KIT.guerreiro.includes("fendas:escudo_ferro") && !ORIGIN_KIT.guerreiro.includes("fendas:escudo_cavaleiro"));
      check("monge: luvas e pão, sem peitoral", ORIGIN_KIT.monge.includes("fendas:luvas_ferro") && ORIGIN_KIT.monge.includes("minecraft:bread"));
      const g = ESCUDOS["fendas:escudo_ferro"], f = ESCUDOS["fendas:escudo_ferrado"];
      if (g && f) check("o escudo do Paladino não é melhor que o do Guerreiro", f.fis <= g.fis && f.mag <= g.mag && f.custo >= g.custo, `ferrado ${f.fis}/${f.mag}/${f.custo}/${f.parry} x ferro ${g.fis}/${g.mag}/${g.custo}/${g.parry}`);
      else aviso("escudo_ferro e escudo_ferrado ainda não estão em ESCUDOS: comparação dos dois não feita");

      // ---- Guerreiro ----
      const G = ORIGENS.guerreiro;
      await pronto("guerreiro");
      let e = await boneco(0, 2);
      const vigDe = (j: Player) => Math.min(0.25, 0.01 * (total(getData(j), "vig") - 1));
      /** quanto a regra tirou, comparando com o mesmo golpe na mesma pessoa sem regra nenhuma (só o Vigor) */
      const tirado = (com: number, sem: number, j: Player) => (1 - com / sem) * (1 - vigDe(j));
      d().cls = "bardo";
      const sem = await apanha(p, e);
      d().cls = "guerreiro";
      const com = await apanha(p, e);
      log(`[simorigens] dano do jogo: um golpe de 10 num alvo só com Vigor ${n2(vigDe(p))} chega como ${n2(sem)} (dificuldade ${n2(sem / 10 / (1 - vigDe(p)))}x)`);
      check("guerreiro: 10% a menos de dano", sem > 0 && Math.abs(tirado(com, sem, p) - G.reducao) < 0.015, `sem a regra ${n2(sem)}, com ${n2(com)}, tirou ${n2(tirado(com, sem, p))}`);
      mao("minecraft:iron_sword");
      outra(escudoDoKit("guerreiro")!);
      const pesado = async () => {
        await volta_(p); // o golpe recebido antes empurrou para fora do alcance
        zera_guarda();
        r().carga = 0;
        await wait(12);
        vira(e, 0, 2);
        limpaMarcas(e);
        olha(e);
        await wait(3);
        const m = getMarks(e);
        m.post = 0;
        health(e)!.resetToMaxValue();
        zera_guarda();
        p.isSneaking = true;
        await wait(1);
        const st = r().st;
        // a postura é lida no instante em que o golpe entra, não depois
        let post = 0, acertos = 0, dano = 0;
        const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
          if (ev.hurtEntity.id !== e.id) return;
          acertos++;
          dano += ev.damage * HPMUL;
          post = Math.max(post, getMarks(e).post);
        });
        const dist = Math.hypot(e.location.x - p.location.x, e.location.z - p.location.z);
        vira(e, 0, 2);
        s.attack();
        await wait(3);
        const custo = st - r().st;
        await wait(20);
        world.afterEvents.entityHurt.unsubscribe(ouve);
        p.isSneaking = false;
        const cru = `stamina ${n2(custo)}, postura ${n2(post)}, acertos ${acertos}, dano ${n2(dano)}, a ${n2(dist)} blocos, mão ${eq.getEquipment(EquipmentSlot.Mainhand)?.typeId}`;
        log("[simorigens] pesado:", cru);
        return { custo, post, acertos, cru };
      };
      const comum = await pesado();
      check("guerreiro: pesado sem defender custa o de sempre e acerta", comum.custo > 0 && comum.post > 0 && comum.acertos > 0, comum.cru);
      check("guerreiro: defende com o escudo", await defende(e));
      await wait(20); // passada a resposta do escudo: é o pesado simples
      const depois = await pesado();
      check("guerreiro: depois de defender, metade do custo", Math.abs(depois.custo - comum.custo * G.revide.custo) < 0.3, `${n2(comum.custo)} > ${n2(depois.custo)}`);
      check("guerreiro: e 30% mais postura", comum.post > 0 && Math.abs(depois.post / comum.post - G.revide.postura) < 0.05, `antes: ${comum.cru} | depois: ${depois.cru}`);
      const outro = await pesado();
      check("guerreiro: só um golpe", Math.abs(outro.custo - comum.custo) < 0.3, n2(outro.custo));
      await defende(e);
      await defende(e);
      await wait(20);
      const um = await pesado(), dois = await pesado();
      check("guerreiro: duas defesas não acumulam", um.custo < comum.custo * 0.6 && Math.abs(dois.custo - comum.custo) < 0.3, `${n2(um.custo)} / ${n2(dois.custo)}`);
      await defende(e);
      await wait(G.revide.dura + 5);
      const tarde = await pesado();
      check("guerreiro: passado o tempo, some", Math.abs(tarde.custo - comum.custo) < 0.3 && tarde.post > 0 && Math.abs(tarde.post - comum.post) < 1, `antes: ${comum.cru} | tarde: ${tarde.cru}`);
      await defende(e); // resposta do escudo (logo depois de defender)
      const resp = await pesado();
      check("guerreiro: a resposta do escudo também sai barata", resp.custo > 0 && resp.custo < comum.custo * 0.6, n2(resp.custo));
      outra();
      zera();
      // o Contra-Golpe é a defesa sem escudo
      d().learned = ["contra_golpe"];
      const it = new ItemStack("minecraft:iron_sword", 1);
      engrave(it, "contra_golpe", "Contra-Golpe");
      eq.setEquipment(EquipmentSlot.Mainhand, it);
      semRequisito.add(p.id);
      await usa("contra_golpe");
      semRequisito.delete(p.id);
      dealDamage(p, 4, e, "entityAttack");
      await wait(2);
      check("guerreiro: defender com a arma (Contra-Golpe) também vale", origensTeste.revide.has(p.id));
      await pronto("arqueiro");
      e = await boneco(0, 2);
      mao("minecraft:iron_sword");
      outra(escudoDoKit("guerreiro")!);
      await defende(e);
      check("outra origem defende e não ganha o pesado barato", !origensTeste.revide.has(p.id));

      // ---- Paladino ----
      const P = ORIGENS.paladino;
      await pronto("paladino");
      nasceAmigo();
      e = await boneco(0, 2);
      await poe(amigo, 3, 0);
      // a base: o mesmo golpe no mesmo amigo, sem paladino nenhum por perto
      d().cls = "bardo";
      const semAura = await apanha(q, e);
      d().cls = "paladino";
      let cru = "";
      const leva = async () => {
        const x = await apanha(q, e);
        const a = tirado(x, semAura, q);
        cru = `sem aura ${n2(semAura)}, agora ${n2(x)}, tirou ${n2(a)}, a ${n2(Math.hypot(q.location.x - p.location.x, q.location.z - p.location.z))} blocos`;
        return a;
      };
      const aura = async (nome: string, quer: number) => {
        const a = await leva();
        check(nome, semAura > 0 && Math.abs(a - quer) < 0.015, cru);
      };
      await aura("paladino: aliado perto leva 8% menos", P.aura);
      const escudo = escudoDoKit("paladino")!;
      mao("fendas:maca_ferro");
      outra(escudo);
      check("paladino: maça e escudo juntos funcionam", weaponKind(eq.getEquipment(EquipmentSlot.Mainhand)) === "mace" && !!escudoDe(p) && (await defende(e)));
      await aura("paladino: depois de defender, 16% para o aliado", P.auraDefesa);
      outra();
      d().cls = "bardo";
      const semNada = await apanha(p, e);
      d().cls = "paladino";
      const nele = await apanha(p, e);
      check("paladino: nele mesmo segue 8%", semNada > 0 && Math.abs(tirado(nele, semNada, p) - P.aura) < 0.015, `sem a regra ${n2(semNada)}, com ${n2(nele)}, tirou ${n2(tirado(nele, semNada, p))}`);
      outra(escudo);
      await wait(P.dura + 5);
      await aura("paladino: passado o tempo, volta a 8%", P.aura);
      await poe(amigo, 9, 0);
      await defende(e);
      await aura("paladino: a mais de 6 blocos, nada", 0);
      // dois paladinos
      const s3 = spawnSimulatedPlayer({ dimension: dim, ...T.em(-2, 0) }, `Sim_Tres${system.currentTick % 1000}`, GameMode.Survival);
      const t3 = s3 as unknown as Player;
      await wait(20);
      setClass(t3, "paladino");
      await poe(amigo, 3, 0);
      await wait(P.dura);
      await aura("dois paladinos não somam (parados)", P.aura);
      await defende(e);
      await aura("dois paladinos não somam (um defendendo)", P.auraDefesa);
      (s3 as unknown as SimulatedPlayer).disconnect();
      await wait(4);
      // o selo lança com o escudo na outra mão
      await volta_(p);
      zera();
      mao("fendas:selo_sagrado");
      const antes = r().mp;
      olha(e);
      await wait(3);
      await usa("luz");
      check("paladino: o selo lança a magia na mão", r().mp < antes, `mana ${n2(antes)} > ${n2(r().mp)}`);
      check("paladino: e o escudo continua lá", eq.getEquipment(EquipmentSlot.Offhand)?.typeId === escudo);
      await pronto("guerreiro");
      nasceAmigo();
      e = await boneco(0, 2);
      await poe(amigo, 3, 0);
      outra(escudo);
      await defende(e);
      await aura("outra origem defende e não protege ninguém", 0); // a base é a do mesmo amigo

      // ---- Arqueiro ----
      await pronto("guerreiro");
      await poe(T.eu, 0, -12);
      const esperado: [number, number][] = [[8, 1], [9.5, 1], [10, 1.1], [15, 1.175], [20, 1.25], [24, 1.25]];
      for (const [dist, quer] of esperado) {
        d().cls = "guerreiro";
        const alvo = await boneco(0, -12 + dist);
        const base = await golpe(alvo, "magic", "distancia");
        d().cls = "arqueiro";
        const com = await golpe(alvo, "magic", "distancia");
        check(`arqueiro a ${dist} blocos: ${quer}x`, base > 0 && Math.abs(com / base - quer) < 0.02, `${n2(base)} > ${n2(com)} (${n2(com / base)}x)`);
        alvo.remove();
      }
      d().cls = "arqueiro";
      let alvo = await boneco(0, 8);
      const razao = async (f: () => void, espera: number) => {
        d().cls = "guerreiro";
        const base = await tirou(alvo, f, espera);
        d().cls = "arqueiro";
        const com = await tirou(alvo, f, espera);
        return { base, com, x: com / base };
      };
      let x = await razao(() => void dealDamage(alvo, 10, p, "magic", "arcano"), 2);
      check("arqueiro: magia de longe não ganha", x.base > 0 && Math.abs(x.x - 1) < 0.02, n2(x.x));
      x = await razao(() => void dealDamage(alvo, 10, p, "entityAttack"), 2);
      check("arqueiro: golpe de perto (o mesmo alvo longe) não ganha", x.base > 0 && Math.abs(x.x - 1) < 0.02, n2(x.x));
      mao("fendas:pistola");
      x = await razao(() => void ferir(p, alvo, 10, 0), 2);
      check("arqueiro: técnica de tiro ganha uma vez só", x.base > 0 && Math.abs(x.x - 1.25) < 0.02, n2(x.x));
      inv.addItem(new ItemStack("fendas:bala_chumbo", 16));
      olha(alvo);
      await wait(5); // no servidor o olhar só vale no tick seguinte
      x = await razao(() => {
        zera();
        tiroTeste.carga.set(tiroTeste.k(p, "fendas:pistola"), 1);
        dispara(p, "fendas:pistola");
      }, 25);
      check("arqueiro: bala ganha uma vez só", x.base > 0 && Math.abs(x.x - 1.25) < 0.02, `${n2(x.base)} > ${n2(x.com)} (${n2(x.x)}x), olhar y ${n2(p.getViewDirection().y)}`);
      // cabeça e distância juntas também param no teto: o mesmo acerto de bala, com a cabeça dita e não mirada
      const corpo = await razao(() => tiroTeste.acerta(p, alvo, "fendas:pistola", false), 3);
      const alto = await razao(() => tiroTeste.acerta(p, alvo, "fendas:pistola", true), 3);
      check(
        "arqueiro: na cabeça a 20, o total para em 1,6",
        corpo.base > 0 && alto.base > corpo.base * 1.3 && Math.abs(alto.x - TETO_BONUS / (alto.base / corpo.base)) < 0.02,
        `corpo ${n2(corpo.base)} > ${n2(corpo.com)}, cabeça ${n2(alto.base)} > ${n2(alto.com)} (${n2(alto.x)}x; total sobre o corpo ${n2(alto.com / corpo.base)})`
      );
      // flecha: com a mira presa ela vai no corpo (a trava alcança 20: medido a 19,5, onde o fator é 1,24)
      alvo.remove();
      alvo = await boneco(0, 7.5);
      mao("fendas:arco_curto");
      inv.addItem(new ItemStack("minecraft:arrow", 32));
      olha(alvo);
      await wait(8);
      toggleLock(p);
      await wait(5);
      check("mira presa no alvo a 19,5", lockTarget(p)?.id === alvo.id);
      const flecha = (ponto: boolean) => () => {
        zera();
        soltaFlecha(p, "fendas:arco_curto", 1, ponto);
      };
      x = await razao(flecha(false), 30);
      check("arqueiro: flecha ganha uma vez só", x.base > 0 && Math.abs(x.x - fatorDistancia(19.5)) < 0.02, `${n2(x.base)} > ${n2(x.com)} (${n2(x.x)}x)`);
      x = await razao(flecha(true), 30);
      check("arqueiro: soltar no ponto + distância param no teto de 1,6", x.base > 0 && Math.abs(x.x - 1.6 / 1.3) < 0.02, `${n2(x.base)} > ${n2(x.com)} (${n2(x.x)}x)`);
      toggleLock(p);
      alvo.remove();

      // ---- Assassino ----
      const A = ORIGENS.assassino;
      await pronto("assassino");
      mao("fendas:adaga_ferro");
      alvo = await boneco(0, 3);
      const base = await golpe(alvo);
      olha(alvo);
      await wait(3);
      await usa("passo_sombrio");
      check("assassino: o Passo Sombrio arma o golpe", origensTeste.sombra.has(p.id));
      const volta = async (costas = false) => {
        p.teleport(T.em(0, 0), { keepVelocity: false });
        await wait(2);
        await wait(2);
        vira(alvo, 0, 3, costas);
        await wait(2);
      };
      await volta();
      // o passo leva uns ticks para ser conferido: arma de novo para medir dentro do tempo
      armaSombra(p);
      let h1 = await golpe(alvo);
      const g1 = naHora;
      let h2 = await golpe(alvo);
      check("assassino: o primeiro golpe de frente conta como pelas costas", g1.cos > 0.5 && Math.abs(h1 / base - A.costas) < 0.02, `${n2(base)} > ${n2(h1)}, cos ${n2(g1.cos)}, a ${n2(g1.dist)}`);
      check("assassino: só o primeiro", naHora.cos > 0.5 && Math.abs(h2 / base - 1) < 0.02, `${n2(h2)}, cos ${n2(naHora.cos)}`);
      await volta(true);
      h1 = await golpe(alvo);
      const a1 = naHora;
      armaSombra(p);
      h2 = await golpe(alvo);
      check(
        "assassino: atrás de verdade, a sombra não soma",
        a1.cos < -0.5 && naHora.cos < -0.5 && Math.abs(h1 / base - A.costas) < 0.02 && Math.abs(h2 / h1 - 1) < 0.02,
        `sem sombra ${n2(h1)} (cos ${n2(a1.cos)}, a ${n2(a1.dist)}), com ${n2(h2)} (cos ${n2(naHora.cos)}, a ${n2(naHora.dist)}), de frente ${n2(base)}`
      );
      await volta();
      armaSombra(p);
      await wait(A.sombra + 5);
      h1 = await golpe(alvo);
      check("assassino: fora do tempo, golpe comum", Math.abs(h1 / base - 1) < 0.02, n2(h1));
      armaSombra(p);
      h1 = await golpe(alvo, "magic", "distancia");
      check("assassino: tiro não gasta a sombra", origensTeste.sombra.has(p.id), n2(h1));
      h1 = await tirou(alvo, () => void fere(p, alvo, 10, 0));
      h2 = await tirou(alvo, () => void fere(p, alvo, 10, 0));
      check("assassino: técnica gasta no primeiro acerto", h2 > 0 && Math.abs(h1 / h2 - A.costas) < 0.02, `${n2(h1)} / ${n2(h2)}`);
      zera();
      tryDodge(p);
      dealDamage(p, 4, alvo, "entityAttack");
      await wait(2);
      check("assassino: esquiva perfeita arma o golpe", origensTeste.sombra.has(p.id));
      r().perfectBonusUntil = 0; // o prêmio comum da esquiva perfeita, de todo mundo, fica fora da conta
      await volta();
      h1 = await golpe(alvo);
      check("assassino: e ele sai como pelas costas", Math.abs(h1 / base - A.costas) < 0.02, n2(h1 / base));
      d().cls = "guerreiro";
      armaSombra(p);
      check("outra origem não arma a sombra", !origensTeste.sombra.has(p.id));

      // ---- Monge ----
      await pronto("monge");
      alvo = await boneco(0, 2.5);
      const tem = (id: string) => abilitiesFor(p).some((h) => h.id === id);
      const par = async (dano = 10) => {
        d().cls = "guerreiro";
        const b = await golpe(alvo, "entityAttack", undefined, dano);
        d().cls = "monge";
        const m = await golpe(alvo, "entityAttack", undefined, dano);
        return { b, m, x: m / b };
      };
      mao();
      let y = await par(1); // o soco do jogo tira 1
      check("monge de mãos vazias: soco como sempre, mais forte que o de outra origem", y.x > 1.3, `${n2(y.b)} > ${n2(y.m)}`);
      mao("fendas:luvas_ferro");
      y = await par();
      check("monge com luvas: só 15% acima da luva de outra origem", y.b > 0 && y.x > 1.1 && y.x <= ORIGENS.monge.luvas + 0.02, `${n2(y.b)} > ${n2(y.m)} (${n2(y.x)}x)`);
      mao("minecraft:iron_sword");
      y = await par();
      check("monge de espada: sem passiva", Math.abs(y.x - 1) < 0.02, n2(y.x));
      d().learned = ["palma", "combo_cem_maos"];
      d().equip = ["palma", "combo_cem_maos"];
      semRequisito.add(p.id);
      mao("fendas:luvas_ferro");
      check("monge: Palma e Combo saem com luvas", tem("palma") && tem("combo_cem_maos") && !canUse(p, "palma").why, canUse(p, "palma").why);
      mao("fendas:emblema");
      check("monge: e seguem no Emblema", tem("palma") && tem("combo_cem_maos"));
      mao("minecraft:iron_sword");
      check("monge: de espada não", !tem("palma") && !!canUse(p, "palma").why);
      const luva = new ItemStack("fendas:luvas_ferro", 1);
      engrave(luva, "rajada", "Rajada");
      eq.setEquipment(EquipmentSlot.Mainhand, luva);
      check("monge: a Cinza das luvas continua em primeiro, com a Palma na troca", abilitiesFor(p)[0]?.id === "rajada" && tem("palma"), abilitiesFor(p).map((h) => h.id).join(","));
      mao("fendas:luvas_ferro");
      zera();
      olha(alvo);
      await wait(3);
      const palma = await tirou(alvo, () => {
        d().abilSel = { arma: "palma" };
        castSelected(p);
      }, 8);
      check("monge: a Palma sai de verdade com luvas", palma > 0, n2(palma));
      d().cls = "guerreiro";
      check("outra origem: Palma não sai com luvas", !tem("palma") && !!canUse(p, "palma").why);
      semRequisito.delete(p.id);
    }

    function nasceAmigo() {
      setClass(q, "bardo");
      health(q)!.resetToMaxValue();
    }

    // ====================================================================== tabela
    async function tabela() {
      log("[simorigens] tabela;origem;nivel;dano_min_1alvo;dano_min_3alvos;vida;vida_efetiva_golpe6;vida_efetiva_defendendo;stamina_min_1alvo;mana_min_1alvo;stamina_min_3alvos;mana_min_3alvos;usos_habilidade_1alvo;habilidade;itens");
      log(`[simorigens] janela de cada medida: ${JANELA} ticks (${JANELA / 20} s); vida efetiva medida na dificuldade do mundo`);
      // as dez como sempre (só a habilidade inicial) e, depois, as que a mostram pela metade: o Feiticeiro alternando os
      // dois elementos (a carga da passiva), o Druida com a Sarça entre um Bosque e outro e o Bruxo com os Fogos-Fátuos
      const casos: { cls: string; nome: string; rot: string[] }[] = [
        ...CLASSES.map((c) => ({ cls: c.id, nome: c.id, rot: [ORIGIN_SKILL[c.id]] })),
        { cls: "feiticeiro", nome: "feiticeiro+brasa", rot: ["lanca_raios", "brasa"] },
        { cls: "druida", nome: "druida+sarca", rot: ["bosque", "sarca"] },
        { cls: "bruxo", nome: "bruxo+fogo_fatuo", rot: ["maldicao", "fogo_fatuo"] },
      ];
      for (const { cls, nome, rot } of casos)
        for (const lvl of [1, 20]) {
          await pronto(cls, lvl);
          if (lvl > 1) {
            // pontos como em sim_nivel.ts: 2 por nível, na ordem da origem
            const b = BUILD[cls];
            let livres = 2 * (lvl - 1);
            for (const k of (b.corpo ?? b.pontos) as AttrKey[]) {
              const n = Math.min(livres, ATTR_MAX - total(d(), k));
              d().bonus[k] += n;
              livres -= n;
            }
            applyVigor(p);
            await wait(6);
          }
          const ids = originKit(cls).map((i) => i.typeId).filter((i) => !i.includes("pocao") && i !== "minecraft:bread");
          for (const i of ORIGIN_KIT[cls]) if (i.startsWith("fendas:escudo_") && !ids.includes(i)) ids.push(i);
          const usados = ids.map((i) => {
            if (i.startsWith("fendas:escudo_")) return lvl > 1 && cls === "guerreiro" ? "fendas:escudo_cavaleiro" : escudoDoKit(cls)!;
            const m = lvl > 1 ? (i === "fendas:varinha_aprendiz" ? VARINHA20[cls] : NIVEL20[i]) : undefined;
            return m && existe(m) ? m : i;
          });
          const varinha = (i: string) => i.startsWith("fendas:varinha");
          const arma = usados.find((i) => !i.startsWith("fendas:escudo_") && !i.startsWith("fendas:selo") && weaponKind(new ItemStack(i, 1)) !== "") ?? usados.find((i) => !!CATALYSTS[i] || varinha(i));
          const selo = usados.find((i) => i.startsWith("fendas:selo"));
          const principal = arma ?? selo!;
          const escudo = usados.find((i) => i.startsWith("fendas:escudo_"));
          const artefato = usados.find((i) => i.startsWith("fendas:artefato_"));
          const skill = rot.join("+");
          const comSelo = selo && principal !== selo && cls === "paladino";
          const maos = () => {
            const artefatoNaMao = artefato ? (originKit(cls).find((i) => i.typeId === artefato) ?? new ItemStack(artefato, 1)) : undefined;
            mao(principal);
            if (artefatoNaMao) eq.setEquipment(EquipmentSlot.Offhand, artefatoNaMao);
            else outra(escudo);
          };
          const medida: { dpm: number; st: number; mp: number; usos: number }[] = [];
          for (const quantos of [1, 3]) {
            zera();
            inv.clearAll(); // antes de equipar: a mão principal é uma casa da mochila
            maos();
            if (principal.includes("arco")) inv.setItem(8, new ItemStack("minecraft:arrow", 64));
            artefatoTeste.livre.delete(p.id);
            const lugares: [number, number][] = quantos === 1 ? [[0, 2.3]] : [[-1.1, 2.5], [0, 2.3], [1.1, 2.5]];
            await poe(T.eu, 0, 0);
            const alvos: Entity[] = [];
            for (const [x, z] of lugares) alvos.push(await boneco(x, z));
            let soma = 0, st = 0, mp = 0, usos = 0, ultimoGolpe = -99, ultima = "", trocas = 0;
            const porMagia: Record<string, number> = {};
            let cliques = 0, aceitos = 0, balancos = 0, acertos = 0;
            const balanco = world.afterEvents.playerSwingStart.subscribe((ev) => void (ev.player.id === p.id && balancos++));
            const ouve = world.afterEvents.entityHurt.subscribe((ev) => void (alvos.some((a) => a.id === ev.hurtEntity.id) && (acertos++, (soma += ev.damage * HPMUL))));
            let stAntes = r().st, mpAntes = r().mp;
            const t0 = now();
            let volta = 0;
            while (now() - t0 < JANELA) {
              const t = now();
              st += Math.max(0, stAntes - r().st);
              mp += Math.max(0, mpAntes - r().mp);
              health(p)!.resetToMaxValue();
              if (t >= volta) {
                volta = t + 10;
                for (let i = 0; i < alvos.length; i++) {
                  health(alvos[i])!.resetToMaxValue();
                  vira(alvos[i], lugares[i][0], lugares[i][1]);
                }
                p.teleport(T.em(0, 0), { keepVelocity: false });
              }
              const alvo = alvos[quantos === 1 ? 0 : 1];
              olha(alvo);
              stAntes = r().st;
              mpAntes = r().mp;
              const livre = !estaConjurando(p) && t >= r().livreEm;
              const pronta = (id: string) => {
                const a = ABILITIES.get(id)!;
                // a maldição só volta quando acaba: relançar antes não soma
                if (rot.length > 1 && id === "maldicao" && getMarks(alvo).cursedUntil > t) return false;
return t >= (r().cd.get(id) ?? 0) && r().st >= (a.st ?? 0) && (cls === "bruxo" || r().mp >= custoMana(p, a));
              };
              // a primeira pronta que não repete a última (é a troca que carrega o Feiticeiro); senão, qualquer uma pronta
              const id = livre ? rot.find((x) => x !== ultima && pronta(x)) ?? rot.find(pronta) : undefined;
              if (id) {
                if (comSelo) mao(selo);
                d().abilSel = { arma: id, selo: id, cajado: id, instrumento: id };
                const cd = r().cd.get(id) ?? 0;
                castSelected(p);
                if ((r().cd.get(id) ?? 0) > cd) {
                  usos++;
                  porMagia[id] = (porMagia[id] ?? 0) + 1;
                  if (ultima && ultima !== id) trocas++;
                  ultima = id;
                }
              } else if (livre && t - ultimoGolpe >= 8) {
                if (comSelo) maos();
                const tiro = TIROS[principal];
                if (tiro?.puxa) {
                  if (t - ultimoGolpe >= tiro.puxa + 6) {
                    ultimoGolpe = t;
                    soltaFlecha(p, principal, 1);
                  }
                } else {
                  ultimoGolpe = t;
                  cliques++;
                  // no alvo, sem depender do olhar do boneco
                  if (s.attackEntity(alvo)) aceitos++;
                }
              }
              await wait(1);
            }
            world.afterEvents.entityHurt.unsubscribe(ouve);
            world.afterEvents.playerSwingStart.unsubscribe(balanco);
            if (rot.length > 1) log(`[simorigens] rotação ${nome} ${lvl} x${quantos}: ${JSON.stringify(porMagia)}, trocas ${trocas}`);
            log(`[simorigens] medida ${nome} ${lvl} x${quantos}: mão ${eq.getEquipment(EquipmentSlot.Mainhand)?.typeId}, cliques ${cliques}, aceitos ${aceitos}, balanços ${balancos}, acertos ${acertos}, dano ${soma.toFixed(0)}, usos ${usos}, stamina ${st.toFixed(0)}, mana ${mp.toFixed(0)}`);
            const porMin = 1200 / JANELA;
            medida.push({ dpm: soma * porMin, st: st * porMin, mp: mp * porMin, usos });
            cancela(p, "item");
            for (const a of alvos) a.remove();
            await wait(30);
          }
          // vida efetiva: quanto dano em golpes de 6 aguenta, parado; e, com escudo, defendendo
          zera();
          maos();
          const bate = await boneco(0, 2);
          const vida = health(p)!.effectiveMax;
          const perdeu = await apanha(p, bate, 6);
          let defendendo = "-";
          if (escudo) {
            outra(escudo);
            await volta_(p);
            zera_guarda();
            olha(bate);
            p.isSneaking = true;
            await wait(12);
            const b = await apanha(p, bate, 6);
            p.isSneaking = false;
            defendendo = b > 0.01 ? ((vida * 6) / b).toFixed(0) : "sem perder vida";
          }
          bate.remove();
          const [um, tres] = medida;
          check(`tabela ${nome} ${lvl}: mediu dano`, um.dpm > 0 && tres.dpm > 0 && perdeu > 0, `${um.dpm.toFixed(0)} / ${tres.dpm.toFixed(0)}`);
          log(`[simorigens] tabela;${nome};${lvl};${um.dpm.toFixed(0)};${tres.dpm.toFixed(0)};${vida};${((vida * 6) / perdeu).toFixed(1)};${defendendo};${um.st.toFixed(0)};${um.mp.toFixed(0)};${tres.st.toFixed(0)};${tres.mp.toFixed(0)};${um.usos};${skill};${usados.map((i) => i.replace(/^\w+:/, "")).join(",")}`);
        }
    }

    try {
      if (parte !== "tabela") await regras();
      if (parte !== "regras") await tabela();
    } finally {
      system.clearRun(vigia);
      world.beforeEvents.entityHurt.unsubscribe(mudo);
      p.isSneaking = false;
      semRequisito.delete(p.id);
      cancela(p, "item");
      inv.clearAll();
      mao();
      outra();
      for (const k of ATTR_KEYS) d().bonus[k] = 0;
      for (const j of world.getAllPlayers()) if (j.name.startsWith("Sim_Tres")) (j as unknown as SimulatedPlayer).disconnect();
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simorigens_regras") void run("origens_regras", "regras");
  else if (ev.id === "fendas:simorigens_tabela") void run("origens_tabela", "tabela");
  else if (ev.id === "fendas:simorigens") void run("origens", ev.message);
});
