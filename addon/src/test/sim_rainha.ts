/** Rainha da Lua em dois modos: troca, bônus, estrelas, feixes, Queda da Lua, golem e PvP.
 *  scriptevent fendas:simrainha (SÓ no mundo de teste; leva cerca de um minuto e meio) */
import { Entity, EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { abilitiesFor, castSelected } from "../classes/abilities";
import { curvaArma } from "../build/scaling";
import { definePvp } from "../combat/pvp";
import { getRT, maxMp, total } from "../combat/state";
import { getData } from "../core/data";
import { basisFromYaw, dealDamage, distXZ, health, living, log, now } from "../core/util";
import { ajusteDe, escalaArea, soltou } from "../magia/ajustes";
import { PROP } from "../magia/lua_viuva";
import { RAINHA, arco, chamaGolem, estrelasDe, feixes, modoDe, poeEstrela, rainhaTeste, viraLua, CHEIA, lua, reforcada } from "../magia/rainha_lua";
import { LUA_CEU, alguemNoSangue, direcaoDaLua, esqueceRelevo, estaEncoberta, firmaAltura, firmaRelevo, luaCeu, vendo } from "../magia/lua_ceu";
import { provocados } from "../magia/seguidores";
import { PECAS, atualiza, itemDe } from "../realm/armaduras";
import { spawnMob } from "../realm/mobs";
import { palco, wait } from "./sim_poderes_shadar";

const SLOTS = [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet];

async function run() {
  await palco("rainha", "herdeiro", 9200, async (T) => {
    const { check, p, amigo, C, dim, ferido } = T;
    const q = amigo.p;
    const eq = (x: Player) => x.getComponent("minecraft:equippable")!;
    const segura = (x: Player, mao?: string) => eq(x).setEquipment(EquipmentSlot.Mainhand, mao ? new ItemStack(mao, 1) : undefined);
    const veste = async (x: Player, pecas = 4) => {
      PECAS.forEach((peca, i) => eq(x).setEquipment(SLOTS[i], i < pecas ? new ItemStack(itemDe(RAINHA.conjunto, peca), 1) : undefined));
      atualiza(x);
      await wait(6);
    };
    const tem = (id: string) => abilitiesFor(p).some((a) => a.id === id);
    const modo = async (m: "radiante" | "sangue", x: Player = p) => {
      getData(x).rainha = m;
      await wait(6);
    };
    const lugares = new Map<string, { x: number; y: number; z: number }>();
    /** vida que `em_` perde com um golpe de `de` */
    const fere = async (em_: Entity, de: Entity, dano: number, tipo?: string, causa = "magic") => {
      // o golpe anterior empurra: cada medida começa do lugar marcado. De costas, a arma sairia 50% mais forte
      const lugar = lugares.get(em_.id) ?? em_.location;
      em_.teleport(lugar, { facingLocation: de.location, keepVelocity: false });
      await wait(12);
      health(em_)!.resetToMaxValue();
      const h = health(em_)!.currentValue;
      dealDamage(em_, dano, de, causa, tipo);
      await wait(1);
      return h - health(em_)!.currentValue;
    };
    const razao = (a: number, b: number) => (b > 0 ? a / b : 0);
    const perto = (a: number, b: number) => Math.abs(a - b) < 0.03;
    const txt = (a: number, b: number) => `${a.toFixed(3)} -> ${b.toFixed(3)} (x${razao(b, a).toFixed(3)})`;
    const limpaTudo = async () => {
      T.limpa();
      rainhaTeste.viradas.clear();
      rainhaTeste.descansos.clear();
      rainhaTeste.ultimaEstrela.clear();
      rainhaTeste.armadas.clear();
      rainhaTeste.caiu.clear();
      rainhaTeste.feridos.clear();
      await wait(4);
    };

    // o resto do teste não pode depender do dia do mundo: a lua cheia só entra onde é pedida
    const doJogo = { fase: lua.fase, limpo: luaCeu.limpo, hora: world.getTimeOfDay() };
    lua.fase = () => 4;
    try {
      await T.poe(amigo, -10, -10);
      segura(p, "fendas:cajado_aprendiz");

      // ---- só com as quatro peças ----
      await veste(p, 3);
      check("três peças: sem modo nem habilidade", !modoDe(p) && !tem("virar_lua") && !viraLua(p) && p.getProperty(PROP) === 0);
      // ---- bases sem o conjunto ----
      await veste(p, 0);
      const longe = await T.alvo(0, 9);
      const colado = await T.alvo(2, 0);
      lugares.set(longe.id, T.em(0, 9));
      lugares.set(colado.id, T.em(2, 0));
      lugares.set(p.id, T.em(0, 0));
      segura(p, "minecraft:iron_sword");
      const base = {
        arma: await fere(colado, p, 80, undefined, "entityAttack"),
        gelo: await fere(longe, p, 80, "gelo"),
        fogo: await fere(longe, p, 80, "fogo"),
        fogoPerto: await fere(colado, p, 80, "fogo"),
      };
      segura(p, "fendas:cajado_aprendiz");

      // ---- troca ----
      await veste(p);
      check("vestir começa na Radiante", modoDe(p) === "radiante" && p.getProperty(PROP) === 4, `${modoDe(p)} ${p.getProperty(PROP)}`);
      check("virar a lua está no cajado, sem golem", tem("virar_lua") && !tem("golem_lua"));
      segura(p, "minecraft:iron_sword");
      check("na Radiante, arma sem catalisador não tem a habilidade", !tem("virar_lua"));
      segura(p, "fendas:cajado_aprendiz");
      check("vira para Sangue", viraLua(p) && modoDe(p) === "sangue");
      await wait(4);
      check("propriedade do Sangue", p.getProperty(PROP) === 6, String(p.getProperty(PROP)));
      check("descanso de 15 s", !viraLua(p) && modoDe(p) === "sangue");
      segura(p, "minecraft:iron_sword");
      check("no Sangue, arma na mão tem golem e virar", tem("golem_lua") && tem("virar_lua"), abilitiesFor(p).map((a) => a.id).join(","));
      await veste(p, 3);
      check("tirar uma peça desliga", !modoDe(p) && p.getProperty(PROP) === 0 && !tem("golem_lua"));
      await veste(p);
      check("o modo fica guardado", modoDe(p) === "sangue");
      rainhaTeste.viradas.clear();
      getData(p).abilSel = { ...(getData(p).abilSel ?? {}), arma: "virar_lua" };
      castSelected(p);
      await wait(2);
      check("com arma, o primeiro uso só pede confirmação", modoDe(p) === "sangue");
      castSelected(p);
      await wait(2);
      check("o segundo vira", modoDe(p) === "radiante", String(modoDe(p)));

      // ---- números da Radiante ----
      await modo("radiante");
      const gelo = await fere(longe, p, 80, "gelo");
      check("Radiante: gelo +20%", perto(razao(gelo, base.gelo), 1.2), txt(base.gelo, gelo));
      const fogo = await fere(longe, p, 80, "fogo");
      check("Radiante: fogo não muda", perto(razao(fogo, base.fogo), 1), txt(base.fogo, fogo));
      const leva = async () => {
        T.cura();
        const de_perto = await fere(p, colado, 4, undefined, "entityAttack");
        T.cura();
        return [de_perto, await fere(p, longe, 4, undefined, "entityAttack")];
      };
      const [sofre, sofreLonge] = await leva();
      await modo("sangue");
      const [normal, normalLonge] = await leva();
      await modo("radiante");
      check("Radiante: +10% de dano de perto", perto(razao(sofre, normal), 1.1), txt(normal, sofre));
      check("Radiante: de longe não muda", perto(razao(sofreLonge, normalLonge), 1), txt(normalLonge, sofreLonge));
      check("Radiante: área 20% maior", escalaArea(p) === 1.2, String(escalaArea(p)));
      getRT(p).mp = maxMp(getData(p));
      const comMana = (mp: number) => ((getRT(p).mp = mp), ajusteDe(p, "orbe").poder);
      const [cheia, vazia] = [comMana(maxMp(getData(p))), comMana(1)];
      check("o bônus antigo de mana cheia saiu", cheia === vazia, `${cheia} ${vazia}`);

      // ---- números do Sangue ----
      await modo("sangue");
      segura(p, "minecraft:iron_sword");
      const quer = 1.15 * (1 + 0.1 * curvaArma(total(getData(p), "int")));
      const arma = await fere(colado, p, 80, undefined, "entityAttack");
      check("Sangue: arma de perto +15% e um pouco de Inteligência", perto(razao(arma, base.arma), quer), `${txt(base.arma, arma)}, quer ${quer.toFixed(3)}`);
      await wait(12);
      getRT(p).mp = 10;
      dealDamage(colado, 5, p, "entityAttack");
      dealDamage(longe, 5, p, "entityAttack");
      await wait(1);
      check("Sangue: acerto devolve mana, com limite", getRT(p).mp >= 13 && getRT(p).mp < 14.5, getRT(p).mp.toFixed(2));
      segura(p, "fendas:cajado_aprendiz");
      const fl = await fere(longe, p, 80, "fogo"), fp = await fere(colado, p, 80, "fogo");
      check("Sangue: magia de longe -25%", perto(razao(fl, base.fogo), 0.75), txt(base.fogo, fl));
      check("Sangue: magia de perto não muda", perto(razao(fp, base.fogoPerto), 1), txt(base.fogoPerto, fp));
      const gs = await fere(longe, p, 80, "gelo");
      check("Sangue: área normal e gelo sem o bônus da Radiante", escalaArea(p) === 1 && perto(razao(gs, base.gelo), 0.75), txt(base.gelo, gs));

      // ---- estrelas ----
      await limpaTudo();
      await modo("radiante");
      const alvo = await T.alvo(0, 8);
      dealDamage(alvo, 30, p, "magic", "gelo");
      await wait(3);
      check("gelo que acerta deixa uma estrela", estrelasDe(p.id) === 1, String(estrelasDe(p.id)));
      await wait(10);
      dealDamage(alvo, 30, p, "magic", "gelo");
      await wait(3);
      check("outra logo em seguida não", estrelasDe(p.id) === 1, String(estrelasDe(p.id)));
      for (let i = 0; i < 6; i++) {
        await wait(RAINHA.estrela.intervalo + 2);
        dealDamage(alvo, 30, p, "magic", "gelo");
        await wait(3);
      }
      check("estrela nova renova as outras", rainhaTeste.ceus.get(p.id)!.estrelas.every((x) => x.ate > now() + RAINHA.estrela.dura - 40));
      check("teto de cinco", estrelasDe(p.id) === 5, String(estrelasDe(p.id)));
      check("vestido de cristal com três ou mais", p.getProperty(PROP) === 5, String(p.getProperty(PROP)));
      for (const s of rainhaTeste.ceus.get(p.id)!.estrelas) s.ate = now();
      await wait(5);
      check("somem no tempo", estrelasDe(p.id) === 0 && p.getProperty(PROP) === 4, `${estrelasDe(p.id)} ${p.getProperty(PROP)}`);
      const acende = async (pontos: [number, number][]) => {
        for (const [x, z] of pontos) {
          rainhaTeste.ultimaEstrela.clear();
          poeEstrela(p, T.em(x, z));
        }
        await wait(1);
      };

      // ---- feixes ----
      await limpaTudo();
      const solto = async (kind: string, x: number, z: number) => {
        const e = spawnMob(dim, kind, T.em(x, z), { tag: "fendas_teste", hpmul: 10 })!;
        e.addEffect("weakness", 4000, { amplifier: 10, showParticles: false });
        await wait(8);
        return e;
      };
      const comum = await solto("bandido_raso", 0, 6);
      const chefe = await solto("capitao_bandido", 1.5, 6);
      comum.teleport(T.em(0, 6));
      chefe.teleport(T.em(1.5, 6));
      health(comum)!.resetToMaxValue();
      health(chefe)!.resetToMaxValue();
      const h0 = health(comum)!.currentValue, c0 = health(chefe)!.currentValue;
      await acende([[-3, 6], [4, 6]]);
      feixes(p);
      feixes(p);
      await wait(1);
      const um = h0 - health(comum)!.currentValue;
      check("o feixe fere quem cruza", um > 0, um.toFixed(3));
      check("o feixe fere o chefe", c0 - health(chefe)!.currentValue > 0);
      check("esfria o comum", comum.getEffect("slowness")?.amplifier === 0, String(comum.getEffect("slowness")?.amplifier));
      check("chefe nunca fica preso", !chefe.getEffect("slowness"));
      // três estrelas em linha: três feixes passam pelo mesmo alvo
      await wait(RAINHA.feixe.cada + 2);
      await acende([[2, 6]]);
      // segura os feixes do próprio jogo até passar a pausa entre golpes
      rainhaTeste.feridos.set(comum.id, now() + 40);
      await wait(14);
      comum.teleport(T.em(0, 6));
      await wait(1);
      health(comum)!.resetToMaxValue();
      rainhaTeste.feridos.clear();
      feixes(p);
      feixes(p);
      await wait(1);
      const tres = health(comum)!.effectiveMax - health(comum)!.currentValue;
      check("vários feixes não somam", tres > 0 && tres <= um * 1.05, `um ${um.toFixed(3)}, três ${tres.toFixed(3)}`);

      // ---- Queda da Lua ----
      await limpaTudo();
      const centro = await T.alvo(0, 8);
      const roda: [number, number][] = [0, 1, 2, 3, 4].map((i) => [Math.cos((i / 5) * Math.PI * 2) * 6, 8 + Math.sin((i / 5) * Math.PI * 2) * 6]);
      await acende(roda);
      soltou(p, "orbe");
      await fere(centro, p, 3, "arcano");
      await wait(3);
      check("magia fraca não derruba a lua", estrelasDe(p.id) === 5, String(estrelasDe(p.id)));
      soltou(p, "meteoro");
      await fere(centro, p, 3, "arcano");
      await wait(3);
      check("magia forte consome as estrelas", estrelasDe(p.id) === 0, String(estrelasDe(p.id)));
      health(centro)!.resetToMaxValue();
      await wait(RAINHA.queda.aviso - 8);
      check("antes da lança não fere", health(centro)!.currentValue === health(centro)!.effectiveMax);
      await wait(RAINHA.queda.atraso + 12);
      const queda = health(centro)!.effectiveMax - health(centro)!.currentValue;
      check("a lança e os espinhos ferem o centro", queda > 0 && estrelasDe(p.id) === 0, queda.toFixed(3));
      await acende(roda);
      soltou(p, "meteoro");
      await fere(centro, p, 3, "arcano");
      await wait(3);
      check("a queda tem descanso", estrelasDe(p.id) === 5);

      // ---- limpeza das estrelas ----
      rainhaTeste.viradas.clear();
      viraLua(p);
      check("trocar de modo apaga as estrelas", estrelasDe(p.id) === 0);
      await modo("radiante");
      await acende(roda);
      await veste(p, 3);
      check("tirar peça apaga as estrelas", estrelasDe(p.id) === 0);
      await veste(p);
      await acende(roda);
      dealDamage(p, 9999, undefined, "override");
      await wait(10);
      check("morrer apaga as estrelas", !living(p) && estrelasDe(p.id) === 0);
      await T.renasce(T.eu, 0, 0);
      await veste(p);
      await acende(roda);
      p.teleport({ x: C.x, y: 100, z: C.z }, { dimension: world.getDimension("nether") });
      await wait(10);
      check("trocar de dimensão apaga as estrelas", estrelasDe(p.id) === 0);
      p.teleport(T.em(0, 0), { dimension: dim });
      await wait(20);

      // ---- cajado-lança ----
      await limpaTudo();
      await modo("radiante");
      segura(p, "fendas:cajado_aprendiz");
      const frente = await T.alvo(0, 2.5);
      const atras = await T.alvo(0, -2.5);
      await T.olha(frente);
      health(frente)!.resetToMaxValue();
      health(atras)!.resetToMaxValue();
      rainhaTeste.golpeou.clear();
      arco(p);
      await wait(3);
      const af = health(frente)!.effectiveMax - health(frente)!.currentValue;
      check("arco fere à frente e não atrás", af > 0 && health(atras)!.currentValue === health(atras)!.effectiveMax, af.toFixed(3));
      check("o arco não deixa estrela", estrelasDe(p.id) === 0);

      // ---- golem ----
      await limpaTudo();
      await modo("sangue");
      const cheio = maxMp(getData(p));
      getRT(p).mp = cheio;
      check("golem nasce", chamaGolem(p) && rainhaTeste.golems.size === 1);
      const golem = () => rainhaTeste.golems.get(p.id)?.e;
      check("golem tem corpo próprio e a vida de antes", golem()?.typeId === "fendas:golem_lua" && health(golem()!)?.effectiveMax === 40, `${golem()?.typeId} ${golem() && health(golem()!)?.effectiveMax}`);
      {
        const l = golem()!.location, o = p.location;
        const { right } = basisFromYaw(p.getRotation().y);
        const lado = (l.x - o.x) * right.x + (l.z - o.z) * right.z;
        check("nasce à esquerda do dono", lado < -2 && Math.abs(distXZ(l, o) - RAINHA.golem.lado) < 0.5, `lado ${lado.toFixed(2)}, distância ${distXZ(l, o).toFixed(2)}`);
      }
      check("um só", !chamaGolem(p) && rainhaTeste.golems.size === 1);
      check("a mana máxima não muda", maxMp(getData(p)) === cheio);
      const mana0 = (getRT(p).mp = cheio);
      await wait(62);
      check("o golem gasta mana de pé", getRT(p).mp < mana0 - 3 && getRT(p).mp > mana0 - 12, `${mana0} -> ${getRT(p).mp.toFixed(1)}`);
      getRT(p).mp = cheio;
      const vit = () => health(golem()!)!.currentValue;
      let h = vit();
      dealDamage(golem()!, 8, p, "entityAttack");
      await wait(2);
      check("o dono não fere o golem", vit() === h);
      definePvp(p, false);
      await wait(22);
      dealDamage(golem()!, 8, q, "entityAttack");
      await wait(2);
      check("sem PvP outro jogador não fere o golem", vit() === h);
      const aldeao = dim.spawnEntity("minecraft:villager_v2", T.em(2, 2));
      aldeao.addTag("fendas_teste");
      const bicho = await solto("bandido_raso", 1.5, 3);
      const boss = await solto("capitao_bandido", -2, 3);
      const b0 = health(bicho)!.currentValue, f0 = health(boss)!.currentValue, v0 = health(aldeao)!.currentValue;
      provocados.delete(boss.id);
      await T.poe(amigo, 1, 1);
      // golpes no amigo vindos do dono (é como o golem assina os dele)
      const noAmigo = await ferido(() => wait(80));
      check("o golem fere o inimigo mais perto", health(bicho)!.currentValue < b0 || health(boss)!.currentValue < f0, `comum ${b0} -> ${health(bicho)?.currentValue}, chefe ${f0} -> ${health(boss)?.currentValue}`);
      check("atrai o comum e não o chefe", provocados.get(bicho.id)?.isca === golem()?.id && !provocados.has(boss.id), `comum ${provocados.has(bicho.id)}, chefe ${provocados.has(boss.id)}`);
      check("não fere aldeão nem jogador", health(aldeao)!.currentValue === v0 && noAmigo === 0);
      await T.poe(amigo, -10, -10);
      T.limpa();
      await wait(25);
      h = vit();
      const quem = await T.alvo(8, 8);
      health(golem()!)!.setCurrentValue(1);
      dealDamage(golem()!, 500, quem, "entityAttack");
      await wait(30);
      check("golem cai", rainhaTeste.golems.size === 0);
      const resta = (rainhaTeste.descansos.get(p.id) ?? 0) - system.currentTick;
      check("caído descansa 90 s", resta > 1700 && !chamaGolem(p), String(resta));
      check("a mana máxima segue inteira", maxMp(getData(p)) === cheio);

      const chama = async () => {
        rainhaTeste.descansos.clear();
        rainhaTeste.viradas.clear();
        chamaGolem(p);
        await wait(6);
        return golem()!;
      };
      let g = await chama();
      viraLua(p);
      check("trocar de modo desfaz o golem", !rainhaTeste.golems.size && !g.isValid && maxMp(getData(p)) === cheio);
      await modo("sangue");
      g = await chama();
      await veste(p, 3);
      check("tirar peça desfaz o golem", !rainhaTeste.golems.size && !g.isValid);
      await veste(p);
      g = await chama();
      p.teleport({ x: C.x, y: 100, z: C.z }, { dimension: world.getDimension("nether") });
      await wait(10);
      check("trocar de dimensão desfaz o golem", !rainhaTeste.golems.size && !g.isValid);
      p.teleport(T.em(0, 0), { dimension: dim });
      await wait(20);
      g = await chama();
      dealDamage(p, 9999, undefined, "override");
      await wait(10);
      check("a morte do dono desfaz o golem", !rainhaTeste.golems.size && !g.isValid);
      await T.renasce(T.eu, 0, 0);
      await veste(p);

      // ---- golem maior: troca de lado, golpe repetido e queda ----
      T.limpa();
      await T.poe(amigo, -10, -10);
      {
        const corpo = await chama();
        // jogador simulado ignora a rotação do teleporte: vira olhando para um ponto
        const vira = (dz: number) => T.olha({ x: p.location.x, y: p.location.y + 1.6, z: p.location.z + dz });
        await vira(8);
        await wait(40);
        // meia-volta: o lugar de descanso passa para o outro lado do dono
        await vira(-8);
        let perto_ = 99;
        for (let i = 0; i < 30; i++) {
          await wait(2);
          perto_ = Math.min(perto_, distXZ(corpo.location, p.location));
        }
        const { right } = basisFromYaw(p.getRotation().y);
        const lado = (corpo.location.x - p.location.x) * right.x + (corpo.location.z - p.location.z) * right.z;
        check("troca de lado contornando o dono", perto_ > 1.2 && lado < -2, `mais perto ${perto_.toFixed(2)}, lado ${lado.toFixed(2)}`);
        await vira(8);
        await wait(60);
        const saco = await T.alvo(0, 6);
        const vida = health(saco)!;
        let antes = vida.currentValue, golpes = 0, guarda = false, semGuarda = 0, pose = corpo.getProperty("fendas:estado");
        let alcance = 99;
        for (let i = 0; i < 120 && golpes < 3; i++) {
          await wait(1);
          const agora = corpo.getProperty("fendas:estado");
          if (pose === 2 && agora !== 2) guarda = true;
          pose = agora;
          if (vida.currentValue < antes) {
            if (golpes && !guarda) semGuarda++;
            golpes++;
            guarda = false;
            alcance = Math.min(alcance, distXZ(corpo.location, saco.location));
          }
          antes = vida.currentValue;
        }
        check("o golpe alcança o alvo vindo pelo flanco", golpes >= 2 && alcance <= 1.8, `${golpes} golpes, a ${alcance.toFixed(2)} blocos`);
        check("o estado volta a 0 antes do golpe seguinte", golpes >= 2 && !semGuarda, `${semGuarda} sem voltar`);
        T.limpa();
        await wait(25);
        health(corpo)!.setCurrentValue(1);
        const algoz = await T.alvo(8, 8);
        dealDamage(corpo, 500, algoz, "entityAttack");
        await wait(4);
        check("ao cair toca a queda", corpo.isValid && corpo.getProperty("fendas:estado") === 3);
        await wait(22);
        check("e some depois da queda", !corpo.isValid);
        T.limpa();
      }

      // ---- PvP desligado ----
      await limpaTudo();
      await modo("radiante");
      definePvp(p, false);
      await T.poe(amigo, 0, 3);
      health(q)!.resetToMaxValue();
      const antes = health(q)!.currentValue;
      await acende([[-3, 3], [3, 3]]);
      feixes(p);
      rainhaTeste.golpeou.clear();
      segura(p, "fendas:cajado_aprendiz");
      await T.olha(q);
      arco(p);
      await wait(4);
      check("PvP desligado: feixe e arco não ferem o amigo", health(q)!.currentValue === antes && !q.getEffect("slowness"), `${antes} -> ${health(q)!.currentValue}`);

      // ---- lua cheia ----
      await limpaTudo();
      let chuva = false;
      luaCeu.limpo = () => !chuva;
      const noite = async (t = 18000) => {
        world.setTimeOfDay(t);
        await wait(8);
      };
      await noite();
      await modo("radiante");
      check("sem lua cheia não há reforço", !reforcada(p) && escalaArea(p) === 1.2, String(escalaArea(p)));
      lua.fase = () => 0;
      await wait(6);
      check("lua cheia de noite reforça a Radiante", reforcada(p) && rainhaTeste.cheias.has(p.id) && escalaArea(p) === CHEIA.area, String(escalaArea(p)));
      rainhaTeste.ultimaEstrela.clear();
      poeEstrela(p, T.em(0, 6));
      const resta_ = rainhaTeste.ceus.get(p.id)!.estrelas[0].ate - now();
      check("na lua cheia a estrela dura mais", resta_ > RAINHA.estrela.dura && resta_ <= CHEIA.estrela, String(resta_));
      await noite(23500);
      check("ao amanhecer o reforço sai", !reforcada(p) && !rainhaTeste.cheias.has(p.id) && escalaArea(p) === 1.2);
      await noite(6000);
      check("de dia não há reforço", !reforcada(p));
      await noite();
      await veste(p, 3);
      check("tirar peça tira o reforço", !reforcada(p) && !rainhaTeste.cheias.has(p.id));
      await veste(p);
      p.teleport({ x: C.x, y: 100, z: C.z }, { dimension: world.getDimension("nether") });
      await wait(10);
      check("fora do Overworld não há reforço", !reforcada(p));
      p.teleport(T.em(0, 0), { dimension: dim });
      await wait(20);
      await modo("sangue");
      segura(p, "minecraft:iron_sword");
      const boneco = await T.alvo(2, 0);
      await wait(12);
      getRT(p).mp = 10;
      dealDamage(boneco, 5, p, "entityAttack");
      await wait(1);
      check("Sangue na lua cheia: cada acerto devolve mais mana", getRT(p).mp >= 15 && getRT(p).mp < 16.5, getRT(p).mp.toFixed(2));
      T.limpa();
      rainhaTeste.descansos.clear();
      chamaGolem(p);
      await wait(6);
      const gc = rainhaTeste.golems.get(p.id)!.e;
      // quem bate é um aldeão: um inimigo perto também acertaria o golem e o golpe medido cairia na pausa entre golpes
      const longe_ = dim.spawnEntity("minecraft:villager_v2", T.em(8, 8));
      longe_.addTag("fendas_teste");
      const apanha = async () => {
        await wait(25);
        health(gc)!.resetToMaxValue();
        const h1 = health(gc)!.currentValue;
        dealDamage(gc, 6, longe_, "entityAttack");
        await wait(1);
        return h1 - health(gc)!.currentValue;
      };
      const comLua = await apanha();
      lua.fase = () => 4;
      const semLua = await apanha();
      check("Sangue na lua cheia: o golem sofre menos", semLua > 0 && perto(razao(comLua, semLua), CHEIA.golemSofre), txt(semLua, comLua));

      // ---- lua vermelha no céu ----
      check("o pulo não mexe a lua, cair ou subir mexe", firmaAltura(70, 71.25, false) === 70 && firmaAltura(70, 71, true) === 71 && firmaAltura(70, 67, false) === 67);
      const morro = "relevo_teste";
      firmaRelevo(morro, false);
      firmaRelevo(morro, true);
      firmaRelevo(morro, false);
      firmaRelevo(morro, true);
      const piscou = estaEncoberta(morro);
      for (let i = 1; i < LUA_CEU.firme; i++) firmaRelevo(morro, true);
      check("um pico na beira não apaga a lua; tapada de verdade, apaga", !piscou && estaEncoberta(morro));
      esqueceRelevo(morro);
      await limpaTudo();
      const nivel = (x: Player) => vendo.get(x.id) ?? 0;
      const passa = () => wait(30);
      await T.poe(amigo, -4, -4);
      await noite();
      const meia = direcaoDaLua(18000), cedo = direcaoDaLua(13000);
      check("à meia-noite a lua está a pino, no começo da noite a leste", meia.y > 0.99 && cedo.x > 0.9, `${meia.y.toFixed(2)} ${cedo.x.toFixed(2)}`);
      await modo("radiante");
      await passa();
      check("a Radiante não liga a lua vermelha", !alguemNoSangue() && nivel(p) === 0 && nivel(q) === 0);
      await modo("sangue");
      await wait(4);
      check("ela surge aos poucos", nivel(p) > 0 && nivel(p) < 1, nivel(p).toFixed(2));
      await passa();
      check("Sangue liga a lua vermelha para todos do Overworld", nivel(p) === 1 && nivel(q) === 1, `${nivel(p)} ${nivel(q)}`);
      let firme = true;
      for (let i = 0; i < 12; i++) {
        await wait(1);
        firme &&= nivel(p) === 1 && nivel(q) === 1;
      }
      check("acesa, o brilho não oscila", firme);
      await noite(6000);
      await passa();
      check("de dia ela some", nivel(p) === 0 && nivel(q) === 0);
      await noite();
      chuva = true;
      await passa();
      check("com chuva ela some", nivel(q) === 0);
      chuva = false;
      await passa();
      p.teleport({ x: C.x, y: 100, z: C.z }, { dimension: world.getDimension("nether") });
      await passa();
      check("quem usa sai do Overworld: apaga para todos", nivel(p) === 0 && nivel(q) === 0);
      p.teleport(T.em(0, 0), { dimension: dim });
      await passa();
      await veste(q);
      await modo("sangue", q);
      await modo("radiante");
      await passa();
      check("com outra pessoa no Sangue ela continua", nivel(p) === 1);
      await veste(q, 3);
      await passa();
      check("a última pessoa tira uma peça: apaga", nivel(p) === 0 && nivel(q) === 0);
      await modo("sangue");
      await passa();
      await modo("radiante");
      await passa();
      check("a última pessoa troca de modo: apaga", nivel(q) === 0);
      await modo("sangue");
      await passa();
      dealDamage(p, 9999, undefined, "override");
      await passa();
      check("a última pessoa morre: apaga", !living(p) && nivel(q) === 0);
      await T.renasce(T.eu, 0, 0);
      await veste(p);
      await modo("radiante");

      // ---- sair do mundo ----
      await veste(q);
      await modo("sangue", q);
      chamaGolem(q);
      await wait(6);
      const id = q.id, gq = rainhaTeste.golems.get(id)?.e;
      await passa();
      const acesa = nivel(p);
      amigo.s.disconnect();
      await wait(30);
      check("sair do mundo desfaz o golem", !!gq && !gq.isValid && !rainhaTeste.golems.has(id));
      check("a última pessoa sai do mundo: apaga", acesa === 1 && nivel(p) === 0, `${acesa} ${nivel(p)}`);
    } finally {
      lua.fase = doJogo.fase;
      luaCeu.limpo = doJogo.limpo;
      world.setTimeOfDay(doJogo.hora);
      rainhaTeste.golems.forEach((g) => g.e.isValid && g.e.remove());
      delete getData(p).rainha;
    }
  });
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simrainha") void run().catch((e) => log("ERRO [simrainha]", String(e), (e as Error).stack ?? ""));
});
