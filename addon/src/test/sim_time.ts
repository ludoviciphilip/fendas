/**
 * Time contra o mesmo inimigo: a janela de meio segundo do jogo conta por jogador (core/util.ts, "porta").
 * scriptevent fendas:simtime          roda o teste
 * scriptevent fendas:porta off|on     desliga e liga a porta, para medir na mão
 */
import { Entity, EntityDamageCause, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { SimulatedPlayer, spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { ABILITIES, castSelected } from "../classes/abilities";
import { getMarks, hurtHooks } from "../combat/combat";
import { getRT, maxSt, setClass } from "../combat/state";
import { xpTeste } from "../combat/xp";
import { getData } from "../core/data";
import * as U from "../core/util";
import { artefatoTeste } from "../magia/artefatos";
import { estaConjurando } from "../magia/conjuracao";
import { palco, wait } from "./sim_poderes_shadar";

const { danoDoMod, dealDamage, health, log } = U;
const rastro = (U as { rastro?: { f?: (l: string) => void } }).rastro ?? {};
const usos = () => (porta as { usos?: number }).usos ?? 0;
// lidos pelo objeto para o teste também empacotar sobre o código de antes (comparação)
const porta = (U as { porta?: { ligada: boolean } }).porta ?? { ligada: false };
const causaDe = (ev: any): string => (U as any).causaDe?.(ev) ?? ev.damageSource.cause;
const liga = (v: boolean) => void (porta.ligada = v);
const n2 = (v: number) => v.toFixed(2);
const perto = (a: number, b: number) => Math.abs(a - b) <= 0.03 + Math.abs(b) * 0.02;

interface Tipo {
  nome: string;
  hpmul: number;
  couraca: number;
  chefe?: boolean;
  resistencia?: number;
  zumbi?: boolean;
  peitoral?: boolean;
}

async function run() {
  const antesPorta = porta.ligada;
  await palco("time", "", 31000, async (T) => {
    const { check } = T;
    const tres = spawnSimulatedPlayer({ dimension: T.dim, ...T.em(6, 6) }, `Sim_Tres${system.currentTick % 1000}`, GameMode.Survival);
    await wait(15);
    const gente: { p: Player; s: SimulatedPlayer }[] = [T.eu, T.amigo, { p: tres as unknown as Player, s: tres }];
    for (const { p } of gente) {
      setClass(p, "guerreiro");
      getData(p).race = "";
      for (const k of Object.keys(getData(p).attr)) (getData(p).attr as Record<string, number>)[k] = 20;
      p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
    }
    const [A, B] = [gente[0].p, gente[1].p];
    const lugar = [0, -0.9, 0.9].map((a) => T.em(Math.sin(a) * 2.2, Math.cos(a) * 2.2));
    const DE_FRENTE = { keepVelocity: false, rotation: { x: 0, y: 0 } };
    const casa = T.em(0, 0);
    const posta = () =>
      gente.forEach(({ p, s }, i) => {
        p.teleport(lugar[i], { keepVelocity: false, facingLocation: { ...casa, y: casa.y + 1.2 } });
        s.lookAtLocation({ ...casa, y: casa.y + 1.2 });
      });

    // ================= quanto o time tira =================
    const TEMPO = 300;
    const mede = async (n: number, arma: string, junto: boolean) => {
      T.limpa();
      const e = await T.alvo(0, 0);
      e.setDynamicProperty("fendas:couraca", 0);
      e.setDynamicProperty("fendas:postmax", 1e6);
      const onde = { ...e.location };
      gente.forEach(({ p }, i) => p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, i < n ? new ItemStack(arma, 1) : undefined));
      posta();
      for (let i = n; i < gente.length; i++) gente[i].p.teleport(T.em(14, 14 - i));
      await wait(30);
      // sem nada da medida anterior: sequência, fila e golpe a caminho
      for (const { p } of gente) Object.assign(getRT(p), { comboStep: 0, comboDeadline: 0, lastSwingTick: -999, livreEm: 0, fila: undefined, atual: undefined, heavyUntil: 0 });
      const hp = health(e)!;
      hp.resetToMaxValue();
      // ---- rastro dos primeiros 40 cliques ----
      const t0 = system.currentTick;
      let cliques = 0, fim = 1e9;
      const nome = (s: string) => gente.reduce((q, { p }, i) => q.replace(new RegExp(`(de |alvo )${p.id}(?![0-9.])`, "g"), `$1${"ABC"[i]}`), s).replace(new RegExp(`alvo ${e.id}(?![0-9.])`, "g"), "alvo alvo");
      // o ataque do jogo muda o dano do golpe quando chega: conta-se na medida inteira, para comparar maçã com maçã
      const nativo = { sim: 0, nao: 0 };
      const linha = (s: string) => {
        if (s.startsWith("impacto ")) s.includes("nativo sim") ? nativo.sim++ : nativo.nao++;
        if (system.currentTick <= fim) log(`[rastro] t${system.currentTick - t0} ${nome(s)}`);
      };
      rastro.f = linha;
      const antesDe = world.beforeEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === e.id && linha(`beforeEvent ${ev.damageSource.cause} de ${ev.damageSource.damagingEntity?.id} dano ${ev.damage.toFixed(3)} cancelado ${ev.cancel}`)));
      const depoisDe = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === e.id && linha(`afterEvent ${ev.damageSource.cause} de ${ev.damageSource.damagingEntity?.id} dano ${ev.damage.toFixed(3)}`)));
      const u0 = usos();
      // o "acaso" das pausas é o mesmo em toda medida com o mesmo número de jogadores
      let semente = 1234 + n;
      const sorte = () => (semente = (semente * 48271) % 2147483647) / 2147483647;
      const pausa = [0, 0, 0];
      let total = 0, antes = hp.currentValue;
      for (let t = 0; t < TEMPO; t++) {
        for (let i = 0; i < n; i++) {
          const { p, s } = gente[i];
          Object.assign(getRT(p), { st: maxSt(getData(p)), exhaustedUntil: 0, weakUntil: 0 });
          // junto: quase no mesmo compasso (o pior caso). Solto: começa em hora diferente e às vezes para um pouco
          if (junto ? t % 3 === i : t >= i * 5 && t >= pausa[i]) {
            if (++cliques === 40) fim = system.currentTick + 20;
            linha(`clique de ${p.id} (antes: livre em ${getRT(p).livreEm - system.currentTick}, fila ${!!getRT(p).fila})`);
            s.lookAtLocation({ ...casa, y: casa.y + 1.2 });
            s.attack();
            if (!junto && sorte() < 0.08) pausa[i] = t + 4 + Math.floor(sorte() * 14);
          }
          if (t % 4 === 0) {
            p.teleport(lugar[i], { keepVelocity: false, facingLocation: { ...casa, y: casa.y + 1.2 } });
            health(p)?.resetToMaxValue();
          }
        }
        if (t % 4 === 0) e.teleport(onde, DE_FRENTE);
        await wait(1);
        const v = hp.currentValue;
        total += Math.max(0, antes - v);
        if (antes - v > 0) linha(`vida tirada ${(antes - v).toFixed(3)}`);
        if (v < hp.effectiveMax * 0.5) hp.resetToMaxValue();
        antes = hp.currentValue;
      }
      rastro.f = undefined;
      world.beforeEvents.entityHurt.unsubscribe(antesDe);
      world.afterEvents.entityHurt.unsubscribe(depoisDe);
      if (n === 1) check(`sozinho, nenhum golpe pela porta (${arma} ${junto ? "junto" : "solto"}, porta ${porta.ligada ? "ligada" : "desligada"})`, usos() === u0, `${usos() - u0}`);
      log(`[simtime] MEDIDA porta ${porta.ligada ? "ligada" : "desligada"} ${arma} x${n} ${junto ? "junto" : "solto"}: vida tirada ${n2(total)}`);
      log(`[simtime] NATIVO porta ${porta.ligada ? "ligada" : "desligada"} ${arma} x${n} ${junto ? "junto" : "solto"}: ${nativo.sim} impactos com o ataque do jogo, ${nativo.nao} sem`);
      await wait(20);
      return total;
    };
    for (const arma of ["minecraft:iron_sword", "fendas:espadona_ferro"]) {
      for (const junto of [true, false]) {
        liga(false);
        const antes = [await mede(1, arma, junto), await mede(2, arma, junto), await mede(3, arma, junto)];
        liga(true);
        const depois = [await mede(1, arma, junto), await mede(2, arma, junto), await mede(3, arma, junto)];
        const r = (l: number[]) => `1: ${n2(l[0])}, 2: ${n2(l[1] / l[0])}x, 3: ${n2(l[2] / l[0])}x`;
        log(`[simtime] RESULTADO ${arma} ${junto ? "junto" : "solto"}: ANTES ${r(antes)} | DEPOIS ${r(depois)}`);
        if (junto) {
          check(`sozinho tira o mesmo de antes (${arma})`, Math.abs(depois[0] - antes[0]) <= antes[0] * 0.03, `${n2(antes[0])} -> ${n2(depois[0])}`);
          if (arma === "minecraft:iron_sword") {
            check("2 no mesmo compasso somam 1,9x", depois[1] >= depois[0] * 1.9, `${n2(depois[1])} / ${n2(depois[0])}`);
            check("3 no mesmo compasso somam 2,8x", depois[2] >= depois[0] * 2.8, `${n2(depois[2])} / ${n2(depois[0])}`);
          }
        }
      }
    }

    // ================= golpe a golpe =================
    liga(true);
    for (const { p } of gente) p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, undefined);
    const novo = async (t: Tipo): Promise<Entity> => {
      T.limpa();
      let e: Entity;
      if (t.zumbi) {
        e = T.dim.spawnEntity("minecraft:husk", casa);
        e.addTag("fendas_teste");
        e.nameTag = "Boneco";
        e.addEffect("slowness", 4000, { amplifier: 10, showParticles: false });
        e.addEffect("weakness", 4000, { amplifier: 10, showParticles: false });
        await wait(10);
      } else e = await T.alvo(0, 0, t.chefe);
      e.setDynamicProperty("fendas:hpmul", t.hpmul);
      e.setDynamicProperty("fendas:couraca", t.couraca);
      e.setDynamicProperty("fendas:postmax", 1e6);
      if (t.peitoral) e.runCommand("replaceitem entity @s slot.armor.chest 0 iron_chestplate");
      if (t.resistencia !== undefined) e.addEffect("resistance", 20000, { amplifier: t.resistencia, showParticles: false });
      posta();
      await wait(14);
      return e;
    };
    /** vida que um golpe tira agora (o alvo volta cheio e no lugar antes) */
    const bate = async (e: Entity, quem: Entity, dano: number, causa = "entityAttack", espera = 1) => {
      const h = health(e)!;
      h.resetToMaxValue();
      const v = h.currentValue;
      dealDamage(e, dano, quem, causa);
      await wait(espera);
      return e.isValid ? v - h.currentValue : v;
    };
    const cheio = async (e: Entity) => {
      await wait(14);
      e.teleport(casa, DE_FRENTE);
      health(e)!.resetToMaxValue();
      await wait(1);
    };

    const tipos: Tipo[] = [
      { nome: "comum", hpmul: 1, couraca: 0 },
      { nome: "vida extra", hpmul: 10, couraca: 0 },
      { nome: "chefe com couraça", hpmul: 4, couraca: 4, chefe: true },
      { nome: "resistência I (blindado)", hpmul: 1, couraca: 0, resistencia: 0 },
      { nome: "resistência IV (troca de fase)", hpmul: 1, couraca: 0, resistencia: 3 },
      { nome: "zumbi (armadura do jogo)", hpmul: 1, couraca: 0, zumbi: true },
      { nome: "zumbi de peitoral de ferro", hpmul: 1, couraca: 0, zumbi: true, peitoral: true },
    ];
    for (const t of tipos)
      for (const causa of ["entityAttack", "magic"]) {
        const e = await novo(t);
        await cheio(e);
        const fora = await bate(e, B, 8, causa);
        await cheio(e);
        await bate(e, A, 2, causa);
        const dentro = await bate(e, B, 8, causa);
        check(`pela porta tira o mesmo: ${t.nome}, ${causa}`, fora > 0 && perto(dentro, fora), `fora ${n2(fora)} porta ${n2(dentro)}`);
        // o primeiro golpe foi de outra causa: a armadura deste golpe ainda não foi vista neste alvo
        const e2 = await novo(t);
        await cheio(e2);
        await bate(e2, A, 2, causa === "magic" ? "entityAttack" : "magic");
        const cego = await bate(e2, B, 8, causa);
        if (t.peitoral && causa === "entityAttack" && !perto(cego, fora))
          log(`[simtime] LIMITE ${t.nome}, causa nunca vista: fora ${n2(fora)} porta ${n2(cego)} (o script não leu o peitoral: valeu a armadura base do tipo)`);
        else check(`pela porta, causa nunca vista no alvo: ${t.nome}, ${causa}`, perto(cego, fora), `fora ${n2(fora)} porta ${n2(cego)}`);
      }
    // igual e menor que o último que entrou: o override sozinho não passa; a porta tem de tirar o mesmo
    for (const t of tipos) {
      for (const [primeiro, segundo] of [[8, 8], [8, 3]]) {
        const e = await novo(t);
        await cheio(e);
        const fora = await bate(e, B, segundo);
        await cheio(e);
        const um = await bate(e, A, primeiro);
        const dentro = await bate(e, B, segundo);
        check(`pela porta, ${segundo} depois de ${primeiro}: ${t.nome}`, um > 0 && fora > 0 && perto(dentro, fora), `fora ${n2(fora)} porta ${n2(dentro)}`);
      }
    }
    {
      const e = await novo(tipos[0]);
      await cheio(e);
      const forte = await bate(e, A, 8), fraco = (forte / 8) * 2;
      await cheio(e);
      await bate(e, A, 8);
      health(e)!.setCurrentValue(fraco + 1);
      dealDamage(e, 2, B, "entityAttack");
      await wait(3);
      check("golpe fraco pela porta não mata quem sobreviveria a ele", e.isValid && health(e)!.currentValue > 0.5 && health(e)!.currentValue < fraco + 0.5, e.isValid ? n2(health(e)!.currentValue) : "morreu");
    }

    // ---- a REGRA do jogo, medida direto: primeiro golpe, `vao` ticks, segundo; o dano final é forçado ----
    {
      let forca: number | undefined;
      const f = world.beforeEvents.entityHurt.subscribe((ev) => void (forca !== undefined && (ev.damage = forca)));
      const golpe = (e: Entity, [causa, dano]: [string, number]) => {
        forca = dano;
        danoDoMod.agora = true;
        try {
          e.applyDamage(dano, { cause: causa as EntityDamageCause, damagingEntity: B });
        } finally {
          danoDoMod.agora = false;
          forca = undefined;
        }
      };
      const N = "entityAttack", O = "override", S = "selfDestruct";
      const casos: [string, number, [string, number][]][] = [];
      for (const g of [[N, 3], [N, 5], [N, 8], [O, 3], [O, 5], [O, 5.01], [O, 8], [S, 5]] as [string, number][]) casos.push([N, 2, [[N, 5], g]]);
      for (const g of [[O, 3], [O, 5], [O, 5.01], [O, 8], [N, 8]] as [string, number][]) casos.push([O, 2, [[O, 5], g]]);
      casos.push([N, 0, [[N, 5], [O, 5]]], [N, 0, [[N, 5], [O, 5.01]]], [N, 2, [[N, 5], [O, 3], [N, 5.01]]], [N, 2, [[N, 5], [O, 8], [O, 6]]]);
      for (const [, vao, seq] of casos) {
        const e = await novo(tipos[0]);
        await cheio(e);
        const h = health(e)!, tirou: string[] = [];
        for (const g of seq) {
          const v = h.currentValue;
          golpe(e, g);
          tirou.push(`${g[0]} ${g[1]} -> ${n2(v - h.currentValue)}`);
          if (vao) await wait(vao);
        }
        log(`[simtime] REGRA vão ${vao}: ${tirou.join(" | ")}`);
      }
      // o tempo: A abre, +7 o segundo, +5 um golpe comum maior (só entra inteiro se a janela do primeiro venceu)
      for (const meio of [[N, 8], [O, 8], [O, 3]] as [string, number][]) {
        const e = await novo(tipos[0]);
        await cheio(e);
        const h = health(e)!;
        golpe(e, [N, 5]);
        await wait(7);
        golpe(e, meio);
        await wait(5);
        const v = h.currentValue;
        golpe(e, [N, 9]);
        log(`[simtime] REGRA tempo: normal 5, +7 ${meio[0]} ${meio[1]}, +5 normal 9 -> ${n2(v - h.currentValue)} (9 = janela nova, 4 = fechada pelo de 5, 1 = o do meio reabriu)`);
      }
      world.beforeEvents.entityHurt.unsubscribe(f);
    }
    // ---- o que o jogo compara: bruto e final em direções opostas (o final é forçado; o bruto visto sai no log) ----
    {
      let forca: number | undefined, visto = 0;
      const f = world.beforeEvents.entityHurt.subscribe((ev) => {
        visto = (U as { golpeAgora?: { bruto: number } }).golpeAgora?.bruto ?? 0;
        if (forca !== undefined) ev.damage = forca;
      });
      const golpe = (e: Entity, causa: string, bruto: number, final: number, quem: Entity = B) => {
        forca = final;
        visto = 0;
        danoDoMod.agora = true;
        try {
          e.applyDamage(bruto, { cause: causa as EntityDamageCause, damagingEntity: quem });
        } finally {
          danoDoMod.agora = false;
          forca = undefined;
        }
      };
      const N = "entityAttack", O = "override", S = "selfDestruct";
      // [bruto, final] do primeiro (sempre override, sem armadura) e do segundo
      const casos: [string, [number, number], [number, number]][] = [
        ["bruto maior, final menor", [5, 2], [8, 1]],
        ["bruto igual, final maior", [5, 2], [5, 4]],
        ["bruto menor, final maior", [5, 2], [4, 4]],
        ["bruto entre o final e o bruto, final maior", [8, 2], [3, 4]],
        ["final de antes acima do bruto: bruto maior, final menor", [5, 8], [6, 1]],
        ["final de antes acima do bruto: bruto menor, final maior", [5, 8], [4, 9]],
        ["bruto maior, final maior", [5, 2], [8, 4]],
      ];
      for (const primeira of [O, N])
        for (const segunda of [N, O])
          for (const [nome, um, dois] of casos) {
            const e = await novo(tipos[0]);
            await cheio(e);
            const h = health(e)!;
            const v0 = h.currentValue;
            golpe(e, primeira, um[0], um[1]);
            const b0 = visto;
            await wait(2);
            const v1 = h.currentValue;
            golpe(e, segunda, dois[0], dois[1]);
            log(`[simtime] REGRA BRUTO ${nome}: ${primeira} ${um[0]}/${um[1]} (visto ${n2(b0)}, tirou ${n2(v0 - v1)}), ${segunda} ${dois[0]}/${dois[1]} (visto ${n2(visto)}, tirou ${n2(v1 - h.currentValue)})`);
          }
      // ---- a SOMA da janela: três override crescentes; o terceiro só supera o segundo, ou a soma dos dois? ----
      for (const [nome, seq, extra] of [
        ["1, 1.5, 2 (2 não passa da soma)", [1, 1.5, 2], ""],
        ["1, 1.5, 2.6 (2.6 passa da soma)", [1, 1.5, 2.6], ""],
        ["vida cheia no meio apaga a soma?", [1, 1.5, 2], "cura"],
        ["selfDestruct soma?", [2, 1, 2.5], "self"],
      ] as [string, number[], string][]) {
        const e = await novo(tipos[0]);
        await cheio(e);
        const h = health(e)!, tirou: string[] = [];
        for (const [i, dano] of seq.entries()) {
          if (extra === "cura") h.resetToMaxValue();
          const v = h.currentValue;
          golpe(e, extra === "self" && i === 1 ? S : O, dano, dano);
          tirou.push(`${dano} -> ${n2(v - h.currentValue)}`);
          await wait(2);
        }
        visto = 0;
        golpe(e, N, 20, 1);
        log(`[simtime] REGRA soma ${nome}: ${tirou.join(" | ")}; um golpe comum de 20 em seguida chega como ${n2(visto)} (20 - ${n2(20 - visto)})`);
      }
      // ---- selfDestruct: só medição ----
      for (const [nome, seq] of [
        ["3 depois de 5", [[N, 5], [S, 3]]],
        ["5 depois de 5", [[N, 5], [S, 5]]],
        ["dois seguidos", [[S, 5], [S, 5]]],
        ["dois seguidos, o segundo menor", [[S, 5], [S, 3]]],
        ["reabre a janela", [[N, 3], [S, 2], [N, 4]]],
      ] as [string, [string, number][]][]) {
        const e = await novo(tipos[0]);
        await cheio(e);
        const h = health(e)!, tirou: string[] = [];
        const autores: string[] = [];
        const h1 = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === e.id && autores.push(ev.damageSource.damagingEntity?.id === B.id ? "B" : String(ev.damageSource.damagingEntity?.id))));
        for (const [i, [causa, dano]] of seq.entries()) {
          if (i) await wait(nome === "reabre a janela" && i === 1 ? 7 : 5);
          const v = h.currentValue;
          golpe(e, causa, dano, dano);
          tirou.push(`${causa} ${dano} -> ${n2(v - h.currentValue)}`);
        }
        await wait(2);
        world.afterEvents.entityHurt.unsubscribe(h1);
        log(`[simtime] REGRA selfDestruct ${nome}: ${tirou.join(" | ")}; autor nos eventos ${autores}`);
      }
      {
        const e = await novo(tipos[0]);
        await cheio(e);
        let autor = "sem evento de morte";
        const id = e.id;
        const h1 = world.afterEvents.entityDie.subscribe((ev) => void (ev.deadEntity.id === id && (autor = ev.damageSource.damagingEntity?.id === B.id ? "B" : String(ev.damageSource.damagingEntity?.id))));
        health(e)!.setCurrentValue(1);
        golpe(e, S, 5, 5);
        await wait(5);
        world.afterEvents.entityDie.unsubscribe(h1);
        log(`[simtime] REGRA selfDestruct na morte: autor ${autor}`);
      }
      world.beforeEvents.entityHurt.unsubscribe(f);
    }

    // ---- muitos golpes seguidos: a janela nunca fecha, o bruto sobe um fio por vez ----
    {
      const donos: Entity[] = [];
      for (const margem of [true, false])
        for (const n of [3, 5]) {
          (porta as { margem?: boolean }).margem = margem;
          const e = await novo(tipos[1]);
          await cheio(e);
          const quem: Entity[] = gente.map((g) => g.p);
          // o quarto e o quinto: criaturas com dono (contam como o dono)
          while (quem.length < n) {
            const d = T.dim.spawnEntity("minecraft:armor_stand", T.em(8, quem.length));
            d.addTag("fendas_teste");
            d.setDynamicProperty("fendas:dono", `dono${quem.length}`);
            donos.push(d);
            quem.push(d);
          }
          await cheio(e);
          const h = health(e)!;
          const unidade = await bate(e, quem[0], 4, "magic", 3);
          let maior = 0, errados = 0;
          const primeiro: string[] = [];
          const olho = world.beforeEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === e.id && (maior = Math.max(maior, (U as { golpeAgora?: { bruto: number } }).golpeAgora?.bruto ?? 0))));
          const GOLPES = 200;
          for (let i = 0; i < GOLPES; i++) {
            h.resetToMaxValue();
            const v = h.currentValue;
            dealDamage(e, 4, quem[(i + 1) % n], "magic");
            await wait(n === 3 ? 4 : 3); // cada dono volta depois da própria janela (12 e 15 ticks)
            const tirou = v - h.currentValue;
            if (!perto(tirou, unidade)) {
              errados++;
              if (primeiro.length < 5) primeiro.push(`golpe ${i}: ${n2(tirou)}`);
            }
          }
          const bruto = maior;
          await wait(14);
          maior = 0;
          h.resetToMaxValue();
          const u0 = usos();
          const depois = await bate(e, A, 4, "magic", 3);
          world.beforeEvents.entityHurt.unsubscribe(olho);
          const nome = `${n} atacantes, ${GOLPES} golpes, margem ${margem ? "ligada" : "desligada"}`;
          const cru = `unidade ${n2(unidade)}, errados ${errados} ${primeiro}, maior bruto ${maior ? n2(bruto) : n2(bruto)}, depois de fechar ${n2(depois)} com bruto ${n2(maior)}`;
          log(`[simtime] SEGUIDOS ${nome}: ${cru}; direto na vida ${(porta as { diretos?: number }).diretos} até aqui`);
          if (margem) {
            check(`todos entram: ${nome}`, unidade > 0 && errados === 0, cru);
            check(`fechada a janela o bruto volta ao normal: ${nome}`, perto(depois, unidade) && maior <= 4.001 && usos() === u0, cru);
          }
        }
      // sem a margem do final (só o bruto um fio acima): medição, decide se a devolução pode sair
      (porta as { margem?: boolean }).margem = false;
      for (const [primeiro, segundo] of [[8, 8], [8, 3]]) {
        const e = await novo(tipos[1]);
        await cheio(e);
        const fora = await bate(e, B, segundo);
        await cheio(e);
        await bate(e, A, primeiro);
        log(`[simtime] SEM MARGEM ${segundo} depois de ${primeiro}: fora ${n2(fora)} porta ${n2(await bate(e, B, segundo))}`);
      }
      {
        const tres: number[] = [];
        for (const n of [1, 2, 3]) tres.push(await mede(n, "minecraft:iron_sword", true));
        log(`[simtime] SEM MARGEM espada junto: 1: ${n2(tres[0])}, 2: ${n2(tres[1] / tres[0])}x, 3: ${n2(tres[2] / tres[0])}x`);
        for (const { p } of gente) p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, undefined);
      }
      (porta as { margem?: boolean }).margem = true;
      for (const d of donos) if (d.isValid) d.remove();
    }
    // o que a causa override faz SOZINHA (sem a compensação), contra a causa comum
    for (const t of tipos.filter((q) => q.hpmul === 1 && !q.chefe)) {
      const cru = async (causa: string) => {
        const e = await novo(t);
        await cheio(e);
        const h = health(e)!, v = h.currentValue;
        danoDoMod.agora = true;
        try {
          e.applyDamage(8, { cause: causa as EntityDamageCause, damagingEntity: B });
        } finally {
          danoDoMod.agora = false;
        }
        await wait(1);
        return v - h.currentValue;
      };
      log(`[simtime] CRU ${t.nome}: 8 de entityAttack tiram ${n2(await cru("entityAttack"))}, de override tiram ${n2(await cru("override"))}`);
    }
    // empurrão: medido; a cor de ferido é desenhada no cliente e o script não a lê
    for (const comPorta of [false, true]) {
      const e = await novo(tipos[1]);
      await cheio(e);
      if (comPorta) await bate(e, A, 2);
      await wait(comPorta ? 4 : 0);
      e.teleport(casa, DE_FRENTE);
      await wait(2);
      const de = { ...e.location };
      dealDamage(e, 8, B, "entityAttack");
      await wait(1);
      const v = e.getVelocity();
      await wait(6);
      log(`[simtime] EMPURRAO ${comPorta ? "pela porta" : "fora"}: velocidade ${n2(Math.hypot(v.x, v.z))}, andou ${n2(Math.hypot(e.location.x - de.x, e.location.z - de.z))} (a cor de ferido só dá para ver no jogo)`);
    }

    // ================= o que os ganchos veem, postura, marcas e XP =================
    const vistos: { alvo: string; quem?: string; causa: string }[] = [], crus: typeof vistos = [], depois: typeof vistos = [];
    let cancela: string | undefined, aninha: Entity | undefined;
    const gancho = (ev: any) => {
      vistos.push({ alvo: ev.hurtEntity.id, quem: ev.damageSource.damagingEntity?.id, causa: ev.damageSource.cause });
      if (cancela && ev.damageSource.damagingEntity?.id === cancela) ev.cancel = true;
      if (aninha && ev.hurtEntity.id !== aninha.id) {
        const outro = aninha;
        aninha = undefined;
        dealDamage(outro, 2, A, "magic"); // no jogo o beforeEvent recusa mexer no mundo: o dealDamage registra e segue
      }
    };
    hurtHooks.push(gancho);
    const h1 = world.beforeEvents.entityHurt.subscribe((ev) => void crus.push({ alvo: ev.hurtEntity.id, quem: ev.damageSource.damagingEntity?.id, causa: ev.damageSource.cause }));
    const h2 = world.afterEvents.entityHurt.subscribe((ev) => void depois.push({ alvo: ev.hurtEntity.id, quem: ev.damageSource.damagingEntity?.id, causa: causaDe(ev) }));
    const zera = () => void (vistos.length = crus.length = depois.length = 0);
    const doB = (l: typeof vistos, e: Entity) => l.filter((x) => x.alvo === e.id && x.quem === B.id);
    const diz = () => `ganchos ${vistos.map((x) => x.causa)} | crus ${crus.map((x) => x.causa)} | depois ${depois.map((x) => x.causa)}`;
    try {
      let e = await novo(tipos[1]);
      await cheio(e);
      let p0 = getMarks(e).post;
      await bate(e, B, 8, "entityAttack", 3);
      const posturaFora = getMarks(e).post - p0;
      e = await novo(tipos[1]);
      await cheio(e);
      await bate(e, A, 2);
      getMarks(e).markedUntil = system.currentTick + 200;
      getMarks(e).post = 0; // a do primeiro jogador não entra na conta
      p0 = 0;
      zera();
      await bate(e, B, 8, "entityAttack", 3);
      const posturaPorta = getMarks(e).post - p0;
      check("o golpe foi pela porta", doB(crus, e)[0]?.causa === "override", diz());
      check("ganchos e ouvintes veem a causa verdadeira", doB(vistos, e)[0]?.causa === "entityAttack" && doB(depois, e)[0]?.causa === "entityAttack", diz());
      check("o golpe conta uma vez", doB(vistos, e).length === 1 && doB(depois, e).length === 1, diz());
      check("postura do segundo jogador conta uma vez", Math.abs(posturaPorta - posturaFora) < 0.5, `fora ${n2(posturaFora)} porta ${n2(posturaPorta)}`);
      check("marca do alvo continua", getMarks(e).markedUntil > system.currentTick);
      check("XP: os dois entram na luta", !!xpTeste.lutas.get(e.id)?.quem.has(A.id) && !!xpTeste.lutas.get(e.id)?.quem.has(B.id), `${xpTeste.lutas.get(e.id)?.quem.size}`);

      // override de verdade continua override, mesmo logo depois de um golpe pela porta do mesmo autor
      await cheio(e);
      zera();
      await bate(e, A, 2);
      dealDamage(e, 8, B, "magic");
      dealDamage(e, 3, B, "override");
      await wait(3);
      check("override de propósito continua override", doB(vistos, e).map((x) => x.causa).join() === "magic,override" && doB(depois, e).map((x) => x.causa).join() === "magic,override", diz());

      // cancelado por um gancho não abre janela, e não sobra causa guardada
      await cheio(e);
      cancela = B.id;
      await bate(e, B, 8);
      cancela = undefined;
      zera();
      await bate(e, A, 4);
      check("golpe cancelado não abre janela", crus[0]?.causa === "entityAttack", diz());
      await cheio(e);
      await bate(e, A, 4);
      cancela = B.id;
      await bate(e, B, 8); // pela porta e cancelado
      cancela = undefined;
      await wait(14);
      zera();
      e.applyDamage(1, { cause: EntityDamageCause.override, damagingEntity: B });
      await wait(3);
      check("cancelado pela porta não deixa causa para trás", doB(depois, e)[0]?.causa === "override", diz());

      // o golpe engolido do próprio dono não reabre a janela dele (alvo comum: nele o repetido fica abaixo do já tirado)
      e = await novo(tipos[0]);
      await cheio(e);
      await bate(e, A, 4, "entityAttack", 4);
      await bate(e, A, 4, "entityAttack", 8);
      zera();
      await bate(e, B, 4);
      check("golpe engolido não abre janela", crus[0]?.causa === "entityAttack", diz());

      // dano dentro de um gancho, em outro alvo e no mesmo: cada um com a sua causa
      e = await novo(tipos[1]);
      await cheio(e);
      const outro = T.dim.spawnEntity("minecraft:husk", T.em(0, 5));
      outro.addTag("fendas_teste");
      await wait(5);
      await bate(e, A, 2);
      zera();
      aninha = outro;
      await bate(e, B, 8, "magic", 3);
      check("gancho que causa outro dano não troca a causa", doB(vistos, e)[0]?.causa === "magic" && doB(depois, e)[0]?.causa === "magic", diz());
      await cheio(e);
      await bate(e, A, 2);
      zera();
      let uma = true;
      const h3 = world.afterEvents.entityHurt.subscribe((ev) => {
        if (uma && ev.hurtEntity.id === e.id && ev.damageSource.damagingEntity?.id === B.id) {
          uma = false;
          dealDamage(e, 8, gente[2].p, "magic");
        }
      });
      await bate(e, B, 8, "entityAttack", 4);
      world.afterEvents.entityHurt.unsubscribe(h3);
      const c = depois.filter((x) => x.alvo === e.id && x.quem === gente[2].p.id);
      check("dano encadeado no mesmo alvo mantém as duas causas", doB(depois, e)[0]?.causa === "entityAttack" && c[0]?.causa === "magic", diz());

      // golpe que mata pela porta
      await cheio(e);
      await bate(e, A, 2);
      health(e)!.setCurrentValue(0.2);
      zera();
      dealDamage(e, 40, B, "entityAttack"); // sem o `bate`, que encheria a vida
      await wait(3);
      check("golpe que mata pela porta: morre e a causa é a verdadeira", (!e.isValid || health(e)!.currentValue <= 0) && doB(vistos, e)[0]?.causa === "entityAttack", diz());

      // ================= jogadores =================
      const hb = health(B)!;
      e = await novo(tipos[1]);
      hb.resetToMaxValue();
      let v0 = hb.currentValue;
      zera();
      dealDamage(B, 6, A, "magic");
      await wait(3);
      check("um jogador não fere o outro", hb.currentValue >= v0 && !crus.some((x) => x.causa === "override"), `${n2(v0)} -> ${n2(hb.currentValue)} ${diz()}`);
      B.removeEffect("resistance");
      await wait(14);
      hb.resetToMaxValue();
      v0 = hb.currentValue;
      zera();
      dealDamage(B, 4, e, "entityAttack");
      await wait(2);
      const v1 = hb.currentValue;
      dealDamage(B, 4, gente[2].p, "magic");
      const e2 = T.dim.spawnEntity("minecraft:husk", T.em(0, 5));
      e2.addTag("fendas_teste");
      dealDamage(B, 4, e2, "entityAttack");
      await wait(2);
      check("inimigo em jogador continua com a janela", v0 - v1 > 0 && v1 - hb.currentValue < 0.05 && !crus.some((x) => x.causa === "override"), `primeiro ${n2(v0 - v1)} segundo ${n2(v1 - hb.currentValue)} ${diz()}`);
      B.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
      hb.resetToMaxValue();

      // ================= contra os próprios golpes =================
      const seq = async (tipo: Tipo, deB: boolean, segundo: number) => {
        e = await novo(tipo);
        await cheio(e);
        const um = await bate(e, A, 3);
        if (deB) await bate(e, B, 1.5);
        else await wait(1);
        const dois = await bate(e, A, segundo);
        return { um, dois };
      };
      for (const tipo of [tipos[0], tipos[1]])
        for (const segundo of [3, 1.5, 6, 20]) {
          const so = await seq(tipo, false, segundo), junto = await seq(tipo, true, segundo);
          check(`meu ${segundo} depois do meu 3: igual sozinho e em grupo (${tipo.nome})`, perto(junto.dois, so.dois), `sozinho ${n2(so.um)}+${n2(so.dois)} grupo ${n2(junto.um)}+${n2(junto.dois)}`);
          log(`[simtime] REGRA DO JOGO sozinho (${tipo.nome}): meu 3 tira ${n2(so.um)}, meu ${segundo} em seguida tira ${n2(so.dois)}`);
        }
      // override renova a janela do jogo? só registro
      e = await novo(tipos[0]);
      await cheio(e);
      liga(false);
      await bate(e, A, 4, "entityAttack", 7);
      e.applyDamage(4, { cause: EntityDamageCause.override, damagingEntity: B });
      await wait(5);
      log(`[simtime] JANELA entityAttack 13 ticks depois do primeiro e 5 depois de um override: tira ${n2(await bate(e, A, 4))} (0 = o override reabre a janela)`);
      liga(true);
    } finally {
      cancela = aninha = undefined;
      const i = hurtHooks.indexOf(gancho);
      if (i >= 0) hurtHooks.splice(i, 1);
      world.beforeEvents.entityHurt.unsubscribe(h1);
      world.afterEvents.entityHurt.unsubscribe(h2);
      liga(true);
    }

    // ================= a Orbe entre os tiros da Centelha =================
    for (const comPorta of [false, true]) {
      liga(comPorta);
      const e = await novo(tipos[1]);
      const p = A, d = getData(p);
      setClass(p, "mago");
      Object.assign(d, { learned: ["orbe"], equip: ["orbe"], abilSel: { cajado: "orbe" } });
      const eq = p.getComponent("minecraft:equippable")!;
      eq.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:cajado_aprendiz", 1));
      eq.setEquipment(EquipmentSlot.Offhand, new ItemStack("fendas:artefato_arcano", 1));
      p.teleport(T.em(0, -7), { facingLocation: { ...casa, y: casa.y + 1.2 } });
      for (const q of [gente[1], gente[2]]) q.p.teleport(T.em(14, 14));
      gente[0].s.lookAtLocation({ ...casa, y: casa.y + 1.2 });
      e.addTag("fendas_inimigo");
      const golpes: number[] = [];
      const h = world.afterEvents.entityHurt.subscribe((ev) => void (ev.hurtEntity.id === e.id && ev.damageSource.damagingEntity?.id === p.id && golpes.push(ev.damage)));
      const prepara = () => {
        Object.assign(getRT(p), { st: maxSt(d), mp: 200, exhaustedUntil: 0, livreEm: 0 });
        e.teleport(casa, DE_FRENTE);
        health(e)!.resetToMaxValue();
      };
      // `fase` muda em que ponto do ritmo da Centelha a Orbe chega: com uma só, ela caía sempre no mesmo vão
      const orbe = async (comCentelha: boolean, fase = 0) => {
        getRT(p).cd.delete("orbe");
        prepara();
        await wait(1);
        castSelected(p);
        for (let i = 0; i < 70; i++) {
          if (comCentelha && !estaConjurando(p) && (i + fase) % 18 === 0) {
            prepara();
            artefatoTeste.livre.delete(p.id);
            artefatoTeste.ataca(p, false);
          }
          await wait(1);
        }
        await wait(30);
      };
      await orbe(false);
      const sozinha = golpes[0] ?? 0;
      golpes.length = 0;
      for (let i = 0; i < 6; i++) await orbe(true, i * 3);
      world.afterEvents.entityHurt.unsubscribe(h);
      const acertos = golpes.filter((v) => Math.abs(v - sozinha) < 0.05).length;
      // a Orbe espera a janela com a porta ligada ou não: as duas rodadas têm de acertar
      check(`Orbe entre os tiros da Centelha (porta ${comPorta ? "ligada" : "desligada"})`, sozinha > 0 && acertos === 6, `${acertos}/6, orbe ${n2(sozinha)}, golpes ${golpes.map(n2)} (${ABILITIES.get("orbe")?.name})`);
      setClass(p, "guerreiro");
      eq.setEquipment(EquipmentSlot.Offhand, undefined);
    }
  });
  liga(antesPorta);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simtime") void run();
  if (ev.id === "fendas:porta") {
    liga(ev.message !== "off");
    log("porta", porta.ligada ? "ligada" : "desligada");
  }
});
