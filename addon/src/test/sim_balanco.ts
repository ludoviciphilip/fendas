/**
 * Segunda conta de equilíbrio (0.16.15): postura em grupo (barra e recuperação), o Verme que guarda a sala e a Maldição
 * Definhante. scriptevent fendas:simbalanco (SÓ no mundo de teste)
 */
import { Entity, ItemStack, EquipmentSlot, Player, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { CATALYSTS, potenciaDe } from "../build/scaling";
import { ajustaGrupo } from "../boss/coop";
import { reiTeste } from "../boss/rei_sitiado";
import { ABILITIES, castSelected } from "../classes/abilities";
import { chefe, arrastavel } from "../classes/tiro_util";
import { addPostureExt, getMarks, posturaBase, posturaCheia } from "../combat/combat";
import { forcaDeEfeito } from "../combat/pressagio";
import { leveza } from "../combat/puxao";
import { PVP, podeFerir, pvpLigado } from "../combat/pvp";
import { FATOR_GRUPO } from "../combat/postura_regras";
import { getRT, maxMp, maxSt, setClass } from "../combat/state";
import { getData } from "../core/data";
import * as U from "../core/util";
import { health, log, now } from "../core/util";
import { ajusteDe } from "../magia/ajustes";
import { cancela, estaConjurando } from "../magia/conjuracao";
import { congela, forte } from "../magia/estados";
import { efeitoEm } from "../realm/afinidades";
import { couracaDe, ehForte, faixaDe } from "../realm/faixas";
import { spawnMob } from "../realm/mobs";
import { THEMES, clearStaleSitesNear, registerBossSite } from "../world/dungeons";
import { vermeArTeste } from "../world/enemies";
import { palco, wait } from "./sim_poderes_shadar";

const n2 = (x: number) => x.toFixed(2);
const perto = (a: number, b: number, folga = 0.02) => Math.abs(a - b) <= Math.abs(b) * folga + 0.001;
const usos = () => (U as { porta?: { usos: number } }).porta?.usos ?? 0;

async function run() {
  const [reiAntes, vermeAntes] = [reiTeste.pausa, vermeArTeste.pausa];
  reiTeste.pausa = true;
  vermeArTeste.pausa = true;
  await palco("balanco", "", 27400, async (T) => {
    const { check, p, amigo, dim } = T;
    const q = amigo.p;
    const prop = (e: Entity, k: string) => e.getDynamicProperty(k) as number | undefined;

    /** quanto a barra perde por segundo, medido no próprio estado: põe `quanto`, espera e encosta de novo sem somar */
    const recupera = async (e: Entity) => {
      const m = getMarks(e);
      Object.assign(m, { post: 0, stunUntil: 0, degraus: 0, quebrouEm: undefined });
      addPostureExt(e, 200);
      const [p0, t0] = [m.post, now()];
      await wait(40);
      addPostureExt(e, 0);
      return { porSegundo: (p0 - m.post) / ((now() - t0) / 20), p0, p1: m.post, ticks: now() - t0 };
    };
    const chefao = async (kind: string) => {
      T.limpa();
      const e = spawnMob(dim, kind, T.em(8, 8), { tag: "fendas_teste" })!;
      e.addEffect("slowness", 6000, { amplifier: 250, showParticles: false });
      e.addEffect("weakness", 6000, { amplifier: 250, showParticles: false });
      e.setDynamicProperty("fendas:grupo", 1);
      await wait(10);
      return e;
    };

    // ======================= postura em grupo =======================
    await T.poe(T.eu, -8, -8);
    await T.poe(amigo, -12, -8);
    for (const [kind, fator] of [["capitao_bandido", 2], ["rei_sitiado", 1.5]] as [string, number][]) {
      let solo = 0;
      for (const n of [1, 2, 3, 5]) {
        const e = await chefao(kind);
        const gravada = prop(e, "fendas:postmax")!;
        const hp = prop(e, "fendas:hpmul")!;
        ajustaGrupo(e, n);
        const barra = posturaBase(e);
        if (n === 1) solo = barra;
        const d = `barra ${barra} (gravada ${prop(e, "fendas:postmax")}), fator ${prop(e, FATOR_GRUPO)}, vida x${n2(prop(e, "fendas:hpmul")! / hp)}`;
        check(`${kind} com ${n}: barra x${n} e vida x${n2(1 + 0.85 * (n - 1))}`, perto(barra, gravada * fator * n) && perto(prop(e, "fendas:hpmul")! / hp, 1 + 0.85 * (n - 1)), d);
        const r = await recupera(e);
        check(`${kind} com ${n}: recupera ${4 * n} por segundo`, perto(r.porSegundo, 4 * n, 0.05), JSON.stringify(r));
        if (n === 1) check(`${kind} sozinho: idêntico (barra gravada, sem fator)`, prop(e, "fendas:postmax") === gravada && prop(e, FATOR_GRUPO) === undefined, d);
      }
      // a quebra seguinte pede +50% da barra do grupo
      const e = await chefao(kind);
      ajustaGrupo(e, 3);
      addPostureExt(e, solo * 3 - 1);
      const antes = getMarks(e).stunUntil > now();
      addPostureExt(e, 5);
      const caiu = getMarks(e).stunUntil > now();
      check(`${kind} com 3: quebra na barra do grupo`, !antes && caiu, `antes ${antes}, depois ${caiu}, barra ${solo * 3}`);
      check(`${kind} com 3: a segunda quebra pede +50%`, perto(posturaCheia(e), solo * 3 * 1.5), `${posturaCheia(e)} de ${solo * 3}`);
    }
    {
      // quem entra e quem sai no meio da luta
      const e = await chefao("capitao_bandido");
      const base = posturaBase(e);
      addPostureExt(e, 300);
      const acumulada = getMarks(e).post;
      ajustaGrupo(e, 3);
      const d3 = `barra ${base} > ${posturaBase(e)}, acumulada ${n2(acumulada)} > ${n2(getMarks(e).post)}`;
      check("chegou gente no meio: a barra cresce e o que já juntou fica", perto(posturaBase(e), base * 3) && perto(getMarks(e).post, acumulada), d3);
      const r = await recupera(e);
      check("chegou gente no meio: a recuperação acompanha", perto(r.porSegundo, 12, 0.05), JSON.stringify(r));
      ajustaGrupo(e, 1);
      check("saiu gente: barra e recuperação ficam (o chefe não encolhe)", perto(posturaBase(e), base * 3) && prop(e, FATOR_GRUPO) === 3, `barra ${posturaBase(e)}, fator ${prop(e, FATOR_GRUPO)}`);
      ajustaGrupo(e, 4);
      check("de 3 para 4: a conta não acumula", perto(posturaBase(e), base * 4) && prop(e, FATOR_GRUPO) === 4, `barra ${posturaBase(e)} de ${base}, fator ${prop(e, FATOR_GRUPO)}`);
    }

    // ======================= o Verme =======================
    T.limpa();
    const tema = THEMES.find((t) => t.miniboss === "verme_dunas")!;
    await T.poe(amigo, -18, -18); // longe: a sala conta quem está a até 32 blocos
    await T.poe(T.eu, 6, 6);
    p.addEffect("resistance", 2000, { amplifier: 4, showParticles: false });
    const arena = T.em(12, 12);
    registerBossSite({ siteId: `sim_balanco_verme_${system.currentTick}`, kind: "verme_dunas", label: "Verme (teste)", arena, radius: 12, hpBoost: tema.hpBoost, elite: tema.elite });
    let sala: Entity | undefined;
    for (let i = 0; i < 30 && !sala; i++) {
      await wait(10);
      sala = dim.getEntities({ type: "fendas:verme_dunas", location: arena, maxDistance: 16 }).find((e) => e.hasTag("fendas_boss_arena"));
    }
    check("o Verme nasce na sala", !!sala);
    if (sala) {
      sala.addTag("fendas_teste");
      await wait(10);
      const v = sala;
      const fams = () => ["fendas_miniboss", "fendas_boss", "monster"].filter((f) => v.matches({ families: [f] }));
      const vida = health(v)!.effectiveMax * prop(v, "fendas:hpmul")!;
      const ficha = `vida ${n2(vida)}, barra ${posturaBase(v)}, couraça ${couracaDe(v)}, faixa ${faixaDe(v)}, grupo ${prop(v, "fendas:grupo")}, famílias ${fams()}, dano x${n2(prop(v, "fendas:dmgmul")!)}`;
      check("sala: 370 de vida", Math.abs(vida - 370) <= 1, ficha);
      check("sala: barra de elite (680)", posturaBase(v) === 680, ficha);
      check("sala: couraça 3 e golpe como antes (x1,1)", couracaDe(v) === 3 && perto(prop(v, "fendas:dmgmul")!, 1.1), ficha);
      check("sala: elite e mini-chefe (não executa nem congela inteiro)", faixaDe(v) === "elite" && ehForte(v) && forte(v) && fams().includes("fendas_miniboss"), ficha);
      check("sala: não é puxado nem pregado como comum", leveza(v) === 0.3 && chefe(v) && !arrastavel(v), `leveza ${leveza(v)}, chefe ${chefe(v)}, arrastável ${arrastavel(v)}`);
      congela(v, p);
      await wait(2);
      const lento = v.getEffect("slowness")?.amplifier ?? -1;
      check("sala: o gelo não prende inteiro", lento < 100, `lentidão ${lento}`);
      // a execução de verdade: Fio da Execução com um quinto da vida
      v.removeEffect("slowness");
      v.addEffect("slowness", 2000, { amplifier: 20, showParticles: false });
      health(v)!.setCurrentValue(health(v)!.effectiveMax * 0.2);
      await T.poe(T.eu, v.location.x - T.C.x, v.location.z - T.C.z - 2);
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_sword", 1));
      await T.olha(v);
      const h0 = health(v)!.currentValue;
      const saiu = ABILITIES.get("fio_execucao")!.cast(p);
      await wait(24);
      check("sala: o finalizador fere e não executa", saiu && v.isValid && (health(v)?.currentValue ?? 0) > 0 && (health(v)?.currentValue ?? 0) < h0, `saiu ${saiu}, vida ${n2(h0)} > ${v.isValid ? n2(health(v)!.currentValue) : "morto"}`);
    }
    clearStaleSitesNear(arena, 16);
    await wait(10);
    {
      // o do deserto: o mesmo bicho fora da sala
      T.limpa();
      const e = spawnMob(dim, "verme_dunas", T.em(8, 8), { tag: "fendas_teste" })!;
      await wait(10);
      const vida = health(e)!.effectiveMax * prop(e, "fendas:hpmul")!;
      const ficha = `vida ${n2(vida)}, barra ${posturaBase(e)}, couraça ${couracaDe(e)}, faixa ${faixaDe(e)}, leveza ${leveza(e)}, mini ${e.matches({ families: ["fendas_miniboss"] })}`;
      check("deserto: igual a antes (33,6 de vida, barra 70, comum)", Math.abs(vida - 33.6) < 0.1 && posturaBase(e) === 70 && couracaDe(e) === 0 && !ehForte(e) && !forte(e) && leveza(e) === 1 && arrastavel(e), ficha);
    }

    // ======================= maldição =======================
    T.limpa();
    const ID = "maldicao";
    const prepara = async () => {
      cancela(p, "item");
      setClass(p, "bruxo");
      const d = getData(p);
      d.race = "";
      for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = 20;
      d.learned = [ID];
      d.equip = [ID];
      d.abilSel = { cajado: ID, selo: ID, instrumento: ID };
      p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:varinha_aprendiz", 1));
      await wait(12);
    };
    const lanca = async (alvo: Entity) => {
      await T.olha(alvo);
      const r = getRT(p);
      r.cd.delete(ID);
      Object.assign(r, { mp: maxMp(getData(p)), st: maxSt(getData(p)), exhaustedUntil: 0, dodgeUntil: 0, livreEm: 0 });
      const t0 = now();
      castSelected(p);
      while (estaConjurando(p) && now() - t0 < 120) await wait(1);
      await wait(1);
    };
    /** golpes de dano contínuo em cada alvo, com o tick: o dano é o que tirou da barra de verdade */
    const golpes = new Map<string, { t: number; d: number }[]>();
    const ouve = world.afterEvents.entityHurt.subscribe((ev) => {
      if (ev.damageSource.damagingEntity?.id !== p.id) return;
      const e = ev.hurtEntity;
      const x = ev.damage * (e.typeId === "minecraft:player" ? 1 : ((e.getDynamicProperty("fendas:hpmul") as number) ?? 1));
      if (!golpes.has(e.id)) golpes.set(e.id, []);
      golpes.get(e.id)!.push({ t: now(), d: x });
    });
    const lista = (e: Entity) => golpes.get(e.id) ?? [];
    const soma = (e: Entity) => lista(e).reduce((a, g) => a + g.d, 0);
    const conta = (e: Entity) => `${lista(e).length} golpes, ${n2(soma(e))}: ${lista(e).map((g) => n2(g.d)).join(" ")}`;
    try {
      check("a base da maldição é 1,8 e a dos Fogos-Fátuos 4", SKILLS.maldicao.base === 1.8 && SKILLS.fogo_fatuo.base === 4, `${SKILLS.maldicao.base} ${SKILLS.fogo_fatuo.base}`);
      await T.poe(T.eu, 0, 0);
      await T.poe(amigo, -18, -18);
      await prepara();
      const um = await T.alvo(0, 6);
      await lanca(um);
      await wait(260);
      const golpe = Math.max(0, ...lista(um).map((g) => g.d));
      // base x potência x varinha/maestria x 15% da própria marca x fraqueza ou resistência do alvo a Trevas
      const potencia = potenciaDe(p, CATALYSTS["fendas:varinha_aprendiz"], true) * forcaDeEfeito(p) * (ajusteDe(p, ID)?.poder ?? 1);
      const afim = efeitoEm(um, ["trevas"]).mult;
      const conto = SKILLS.maldicao.base * potencia * 1.15 * afim;
      // a passiva do Bruxo alonga os 8 s em 40%: 11 golpes
      check("um alvo: um golpe por segundo nos 11 s", lista(um).length >= 11 && lista(um).length <= 12, conta(um));
      check("um alvo: cada golpe é a base vezes a potência", perto(golpe, conto, 0.05), `golpe ${n2(golpe)}, conta ${n2(conto)} (potência ${n2(potencia)}, afinidade ${n2(afim)})`);
      const sozinho = soma(um);

      T.limpa();
      golpes.clear();
      const tres = [await T.alvo(-1.5, 6), await T.alvo(0, 6), await T.alvo(1.5, 6)];
      await lanca(tres[1]);
      await wait(40);
      await lanca(tres[1]); // relançar recomeça, não soma
      await wait(260);
      check("três alvos: cada um leva o de um, sem somar", tres.every((e) => lista(e).length >= 7 && soma(e) <= sozinho * 1.35 && Math.max(...lista(e).map((g) => g.d)) <= golpe * 1.02), tres.map(conta).join(" | "));
      check("relançar não empilha: nunca dois golpes no mesmo segundo", tres.every((e) => lista(e).every((g, i, l) => i === 0 || g.t - l[i - 1].t >= 19)), tres.map((e) => lista(e).map((g) => g.t).join(" ")).join(" | "));

      // contágio: o quarto, fora do raio do lançamento, herda quando um amaldiçoado morre
      T.limpa();
      golpes.clear();
      const morre = await T.alvo(0, 7);
      await lanca(morre);
      const herdeiro = await T.alvo(5, 7);
      morre.kill();
      await wait(260);
      const h = lista(herdeiro).map((g) => g.d);
      check("contágio: quem herda leva o mesmo golpe", h.length >= 4 && h.length <= 12 && Math.max(...h) <= golpe * 1.02 && Math.min(...h) >= golpe * 0.8, `${conta(herdeiro)}; o de um era ${n2(golpe)}`);

      // em jogador: com o PvP ligado fere menos que num bicho e não derruba; desligado, nada
      for (const [ligado, nome] of [[true, "ligado"], [false, "desligado"]] as [boolean, string][]) {
        T.limpa();
        golpes.clear();
        await wait(20);
        p.setDynamicProperty("fendas:pvp", ligado);
        q.setDynamicProperty("fendas:pvp", ligado);
        await T.poe(T.eu, 0, 0);
        await T.poe(amigo, 0, 6);
        q.removeEffect("resistance");
        health(q)!.resetToMaxValue();
        await prepara();
        // sem povo a pessoa conta como criando a ficha, e quem está criando não entra no PvP
        for (const x of [p, q as Player]) getData(x).race = "herdeiro";
        const hp0 = health(q)!.currentValue;
        const u0 = usos();
        await lanca(q as unknown as Entity);
        const marcado = getMarks(q as unknown as Entity).cursedUntil > now();
        await wait(260);
        const g = lista(q as unknown as Entity);
        const tirou = hp0 - health(q)!.currentValue;
        const d = `pode ferir ${podeFerir(p, q as Player)} (ligados ${pvpLigado(p)} ${pvpLigado(q as Player)}, modo ${p.getGameMode()} ${(q as Player).getGameMode()}, dim ${p.dimension.id} ${q.dimension.id}), marcado ${marcado}, vida ${n2(hp0)}, tirou ${n2(tirou)}; ${conta(q as unknown as Entity)}; num bicho ${n2(golpe)} por golpe`;
        if (ligado) check("PvP ligado: metade do golpe, sem disparar", g.length >= 10 && g.length <= 12 && Math.max(...g.map((x) => x.d)) <= golpe * PVP.fator * 1.05 && soma(q as unknown as Entity) <= golpe * PVP.fator * 12.5 && health(q)!.currentValue > 0, d);
        else check("PvP desligado: não fere jogador", g.length === 0, d);
        check(`PvP ${nome}: em jogador nenhum caminho novo`, usos() === u0, `${usos() - u0} golpes pela porta`);
      }

      // ======================= o tique não disputa a janela com os outros golpes =======================
      for (const x of [p, q as Player]) getData(x).race = "";
      await T.poe(amigo, -18, -18);
      await prepara();
      /** alvo amaldiçoado e o tick do último tique: os seguintes vêm de 20 em 20 */
      const amaldicoado = async () => {
        T.limpa();
        golpes.clear();
        await wait(14);
        const e = await T.alvo(0, 6);
        e.setDynamicProperty("fendas:couraca", 0);
        await prepara();
        await lanca(e);
        const n = lista(e).length;
        for (let i = 0; i < 60 && lista(e).length === n; i++) await wait(1);
        return { e, t0: lista(e)[lista(e).length - 1]?.t ?? now() };
      };
      const COMUM = 30;
      const comum = (e: Entity, quem: Entity = p, dano = COMUM) => void U.dealDamage(e, dano, quem, "magic", "arcano");
      // quanto o golpe comum tira sozinho, num alvo com a marca (sem tique no meio)
      const forteDe = (e: Entity) => lista(e).filter((g) => g.d > golpe * 2);
      const tiques = (e: Entity) => lista(e).filter((g) => g.d <= golpe * 2);
      const ate = async (quando: number) => {
        while (now() < quando) await wait(1);
      };
      let valor = 0;
      {
        const { e, t0 } = await amaldicoado();
        await ate(t0 + 11);
        comum(e);
        await wait(3);
        valor = forteDe(e)[0]?.d ?? 0;
        check("golpe comum longe do tique: entra", valor > golpe * 2, conta(e));
      }
      for (const [nome, desvio] of [["2 ticks antes do tique", 18], ["no mesmo tick do tique", 20], ["2 ticks depois do tique", 22]] as [string, number][]) {
        const { e, t0 } = await amaldicoado();
        const n = tiques(e).length;
        await ate(t0 + desvio);
        comum(e);
        await ate(t0 + 27);
        check(`golpe comum ${nome}: entram os dois`, forteDe(e).length === 1 && perto(forteDe(e)[0].d, valor) && tiques(e).length === n + 1 && perto(tiques(e)[n].d, golpe, 0.05), `${conta(e)}; o comum sozinho ${n2(valor)}, o tique ${n2(golpe)}`);
      }
      // um golpe comum a cada 4 ticks: a regra do jogo entre eles continua, e os tiques seguem um por segundo
      const rajada = async (e: Entity) => {
        for (let i = 0; i < 40; i++) {
          comum(e);
          await wait(4);
        }
        await wait(3);
      };
      {
        T.limpa();
        golpes.clear();
        await wait(14);
        const limpo = await T.alvo(0, 6);
        limpo.setDynamicProperty("fendas:couraca", 0);
        await rajada(limpo);
        const sem = lista(limpo).length;
        const { e } = await amaldicoado();
        await rajada(e);
        const juntos = forteDe(e).length;
        check("golpe repetido em menos de 10 ticks segue sumindo, com maldição ativa", sem >= 12 && sem <= 15 && Math.abs(juntos - sem) <= 1, `sem maldição ${sem} de 40, com ${juntos} de 40`);
        const l = tiques(e);
        check("um tique por segundo no meio da rajada, nenhum engolido", l.length >= 8 && l.every((g, i) => i === 0 || (g.t - l[i - 1].t >= 19 && g.t - l[i - 1].t <= 21)), l.map((g) => g.t - l[0].t).join(" "));
      }
      // dois Bruxos no mesmo alvo: como hoje, a segunda maldição toma o lugar (uma corrente de tiques só)
      {
        T.limpa();
        golpes.clear();
        setClass(q as Player, "bruxo");
        const d = getData(q as Player);
        Object.assign(d, { learned: [ID], equip: [ID], abilSel: { cajado: ID } });
        for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = 20;
        (q as Player).getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:varinha_aprendiz", 1));
        await T.poe(amigo, 2, 0);
        const e = await T.alvo(0, 6);
        e.setDynamicProperty("fendas:couraca", 0);
        const dele: number[] = [], meus: number[] = [];
        const olho = world.afterEvents.entityHurt.subscribe((ev) => {
          if (ev.hurtEntity.id !== e.id) return;
          if (ev.damageSource.damagingEntity?.id === p.id) meus.push(now());
          if (ev.damageSource.damagingEntity?.id === q.id) dele.push(now());
        });
        await prepara();
        await lanca(e);
        await wait(30);
        Object.assign(getRT(q as Player), { mp: maxMp(d), st: maxSt(d), livreEm: 0 });
        getRT(q as Player).cd.delete(ID);
        // o alvo parado e a mira em cima dele até a magia sair
        const onde = { ...e.location };
        const mira = () => {
          e.teleport(onde, { keepVelocity: false });
          amigo.s.lookAtLocation({ x: onde.x, y: onde.y + 1, z: onde.z });
        };
        mira();
        await wait(5);
        castSelected(q as Player);
        for (let i = 0; i < 40; i++) {
          mira();
          await wait(1);
        }
        check("dois Bruxos: a segunda maldição pegou", getMarks(e).cursedBy === q.id);
        await wait(20);
        const corte = now();
        await wait(100);
        world.afterEvents.entityHurt.unsubscribe(olho);
        const depois = { meus: meus.filter((x) => x > corte).length, dele: dele.filter((x) => x > corte).length };
        check("dois Bruxos no mesmo alvo: a segunda maldição toma o lugar, como antes", depois.meus === 0 && depois.dele >= 4 && depois.dele <= 6, JSON.stringify({ ...depois, todosMeus: meus.length, todosDele: dele.length }));
        await T.poe(amigo, -18, -18);
      }
      // quem mata é o Bruxo, mesmo quando o tique que mata entra com a janela ocupada por outro golpe dele
      {
        const { e, t0 } = await amaldicoado();
        let autor = "sem morte", causa = "";
        const id = e.id;
        const olho = world.afterEvents.entityDie.subscribe((ev) => {
          if (ev.deadEntity.id !== id) return;
          autor = ev.damageSource.damagingEntity?.id === p.id ? "o Bruxo" : String(ev.damageSource.damagingEntity?.id);
          causa = ev.damageSource.cause;
        });
        await ate(t0 + 16);
        comum(e);
        await wait(1);
        health(e)!.setCurrentValue((golpe * 0.5) / ((e.getDynamicProperty("fendas:hpmul") as number) ?? 1));
        await ate(t0 + 26);
        world.afterEvents.entityDie.unsubscribe(olho);
        check("o tique mata e o autor é o Bruxo", autor === "o Bruxo", `autor ${autor}, causa ${causa}`);
      }
      // Fogos-Fátuos: o que entra deles não muda com uma rajada de outro golpe dele, e a rajada não perde nada
      {
        const F = "fogo_fatuo";
        const solta = async (comRajada: boolean) => {
          T.limpa();
          golpes.clear();
          await wait(20);
          const d = getData(p);
          Object.assign(d, { learned: [F], equip: [F], abilSel: { cajado: F } });
          const e = await T.alvo(0, 6);
          e.setDynamicProperty("fendas:couraca", 0);
          await T.olha(e);
          let fogo = 0, comuns = 0;
          const olho = world.afterEvents.entityHurt.subscribe((ev) => {
            if (ev.hurtEntity.id !== e.id || ev.damageSource.damagingEntity?.id !== p.id) return;
            // o golpe comum da rajada é muito maior que o resto
            if (ev.damage * (e.getDynamicProperty("fendas:hpmul") as number) > golpe * 8) comuns++;
            else fogo++;
          });
          getRT(p).cd.delete(F);
          Object.assign(getRT(p), { mp: maxMp(d), st: maxSt(d), livreEm: 0 });
          castSelected(p);
          for (let i = 0; i < 30; i++) {
            health(e)!.resetToMaxValue(); // a vida cheia não mexe na janela
            if (comRajada && i % 4 === 0) comum(e, p, 80);
            await wait(3);
          }
          world.afterEvents.entityHurt.unsubscribe(olho);
          return { fogo, comuns };
        };
        const so = await solta(false), junto = await solta(true);
        check("Fogos-Fátuos entram iguais no meio de outros golpes dele", so.fogo >= 2 && junto.fogo === so.fogo, `sozinhos ${so.fogo}, na rajada ${junto.fogo}`);
        check("e não engolem nenhum golpe da rajada", junto.comuns === 8, `${junto.comuns} de 8`);
      }
    } finally {
      world.afterEvents.entityHurt.unsubscribe(ouve);
      p.setDynamicProperty("fendas:pvp", undefined);
      q.setDynamicProperty("fendas:pvp", undefined);
    }
  });
  reiTeste.pausa = reiAntes;
  vermeArTeste.pausa = vermeAntes;
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simbalanco") void run();
});
