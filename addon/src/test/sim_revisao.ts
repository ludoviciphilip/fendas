/**
 * Consertos da revisão: entregas, prêmio que espera vaga, registro ilegível, arma especial gasta e marca de dano.
 * scriptevent fendas:simrevisao (SÓ no mundo de teste)
 */
import { EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { SKILLS, makeScroll, scrollSkill } from "../build/memory";
import { isFated, marcaTeste } from "../classes/abilities";
import { gastaUso } from "../combat/distancia";
import { efeitosDoAtaque } from "../combat/golpes";
import { getRT } from "../combat/state";
import { KEY_QUEBRADO, aceitaRecomeco, estaQuebrado, flushDirty, forget, getData, markDirty, mundoIlegivel, saveData, worldGet, worldSet } from "../core/data";
import { estaGasta } from "../core/desgaste";
import { daOuGuarda, noChaoOuGuarda } from "../core/entregas";
import { dealDamage, health, log, semHabilidade } from "../core/util";
import { ARTEFATOS, premioDoLugar } from "../magia/artefatos_dados";
import { saiEmPergaminho } from "../magia/onde_aprende";
import { CHAINS, SO_UNICO, contaEntrega, tryCollectTurnIn } from "../quests/chains";
import { entregaPendentes, premioEmPergaminho, temConquista } from "../quests/concede";
import { palco, wait } from "./sim_poderes_shadar";

const PERG = "fendas:pergaminho";

async function run() {
  await palco("revisao", "herdeiro", 23800, async (T) => {
    const { check, p, amigo, dim } = T;
    const q = amigo.p;
    const inv = (x: Player) => x.getComponent("minecraft:inventory")!.container!;
    const itens = (x: Player) => Array.from({ length: inv(x).size }, (_, i) => inv(x).getItem(i));
    const pergs = (x: Player, id: string) => itens(x).reduce((n, it) => n + (scrollSkill(it) === id ? it!.amount : 0), 0);
    const conta = (x: Player, t: string) => itens(x).reduce((n, it) => n + (it?.typeId === t ? it.amount : 0), 0);
    const enche = (x: Player) => {
      for (let i = 0; i < inv(x).size; i++) if (!inv(x).getItem(i)) inv(x).setItem(i, new ItemStack("minecraft:dirt", 64));
    };
    const noChao = () => dim.getEntities({ type: "minecraft:item", location: p.location, maxDistance: 12 }).map((e) => {
      const it = e.getComponent("minecraft:item")?.itemStack;
      return scrollSkill(it) ? "perg:" + scrollSkill(it) : "item:" + (it?.typeId ?? "");
    }).filter((t) => !t.startsWith("item:minecraft:"));
    const scroll = (id: string) => makeScroll(id, SKILLS[id] ? id : "");

    // ---- entregas: só o comum é gasto ----
    const comum = Object.keys(SKILLS).find((id) => saiEmPergaminho(id))!;
    const raros = Object.keys(SKILLS).filter((id) => !saiEmPergaminho(id) && !SKILLS[id].art);
    const cadeia = [...CHAINS.values()].find((c) => c.steps.some((s) => s.type === "collect" && s.item === PERG))!;
    const passo = cadeia.steps.findIndex((s) => s.type === "collect" && s.item === PERG);
    check("entrega: há o que testar", !!comum && raros.length > 1 && passo >= 0, `${comum} ${raros.length} ${passo}`);
    const poeNoPasso = () => {
      (getData(p).chains ??= {})[cadeia.id] = { step: passo, have: 0, done: false };
    };
    inv(p).clearAll();
    poeNoPasso();
    inv(p).setItem(0, scroll(raros[0]));
    let r = tryCollectTurnIn(p, cadeia.id);
    check("entrega: só o raro não é aceito", r === SO_UNICO && pergs(p, raros[0]) === 1 && getData(p).chains![cadeia.id].step === passo, `${r} ${pergs(p, raros[0])}`);
    for (const [vComum, vRaro] of [[5, 0], [0, 5]]) {
      inv(p).clearAll();
      poeNoPasso();
      inv(p).setItem(vRaro, scroll(raros[0]));
      inv(p).setItem(vComum, scroll(comum));
      r = tryCollectTurnIn(p, cadeia.id);
      check(`entrega: gasta o comum (vaga ${vComum}) e guarda o raro (vaga ${vRaro})`, pergs(p, comum) === 0 && pergs(p, raros[0]) === 1 && contaEntrega(p, PERG).unicos === 1, `${r} ${pergs(p, comum)}/${pergs(p, raros[0])}`);
    }

    // ---- prêmio de uma vez só: espera vaga, atravessa morte e releitura, chega um só ----
    const raro = raros.find((id) => !getData(p).learned?.includes(id) && !temConquista(p, id) && id !== raros[0])!;
    inv(p).clearAll();
    enche(p);
    const chao = noChao();
    const deu = premioEmPergaminho(p, raro);
    await wait(10);
    check("prêmio: mochila cheia fica na fila, nada no chão", deu && !!getData(p).entregas?.includes("perg:" + raro) && pergs(p, raro) === 0 && !noChao().includes("perg:" + raro), `${deu} ${JSON.stringify(getData(p).entregas)} antes ${chao.join()} depois ${noChao().join()}`);
    check("prêmio: não se ganha de novo", !premioEmPergaminho(p, raro) && getData(p).entregas!.length === 1, JSON.stringify(getData(p).entregas));
    const lugar = ARTEFATOS.find((a) => a.lugar)!;
    const veio = premioDoLugar(p, lugar.lugar!);
    check("prêmio: artefato também espera", veio && !!getData(p).entregas?.includes("item:" + lugar.id) && !noChao().includes("item:" + lugar.id), `${veio} ${JSON.stringify(getData(p).entregas)} ${noChao().join()}`);
    // reconectar: esquece o que está na memória e relê a propriedade
    forget(p.id);
    check("prêmio: a fila volta depois de reler os dados", getData(p).entregas?.length === 2, JSON.stringify(getData(p).entregas));
    p.kill();
    await wait(10);
    inv(p).clearAll();
    entregaPendentes(p);
    check("prêmio: caído não recebe", getData(p).entregas?.length === 2 && pergs(p, raro) === 0, `${JSON.stringify(getData(p).entregas)} ${pergs(p, raro)}`);
    await T.renasce(T.eu, 0, 0);
    await wait(20);
    entregaPendentes(p);
    entregaPendentes(p);
    check("prêmio: chega um só de cada", pergs(p, raro) === 1 && conta(p, lugar.id) === 1 && !getData(p).entregas, `${pergs(p, raro)} ${conta(p, lugar.id)} ${JSON.stringify(getData(p).entregas)}`);

    // ---- saque de uma vez só: a pilha espera vaga ----
    inv(p).clearAll();
    enche(p);
    inv(p).setItem(0, new ItemStack("minecraft:diamond", 62));
    daOuGuarda(p, new ItemStack("minecraft:diamond", 5));
    check("saque: cabe parte, o resto espera", conta(p, "minecraft:diamond") === 64 && getData(p).entregas?.join() === "item:minecraft:diamond*3", `${conta(p, "minecraft:diamond")} ${JSON.stringify(getData(p).entregas)}`);
    inv(p).setItem(1, undefined);
    entregaPendentes(p);
    check("saque: chega o que faltava, uma vez", conta(p, "minecraft:diamond") === 67 && !getData(p).entregas, `${conta(p, "minecraft:diamond")} ${JSON.stringify(getData(p).entregas)}`);

    // ---- sobra de prêmio comum num lugar que não está carregado: nem erro, nem perda ----
    inv(p).clearAll();
    enche(p);
    let erro = "";
    try {
      noChaoOuGuarda(p, new ItemStack("minecraft:diamond", 3), { x: p.location.x + 9000, y: 100, z: p.location.z + 9000 });
    } catch (e) {
      erro = String(e);
    }
    check("sobra: lugar não carregado vai para a fila, sem erro", !erro && getData(p).entregas?.join() === "item:minecraft:diamond*3", `${erro} ${JSON.stringify(getData(p).entregas)}`);
    inv(p).clearAll();
    entregaPendentes(p);
    check("sobra: chega inteira quando abre vaga", conta(p, "minecraft:diamond") === 3 && !getData(p).entregas, `${conta(p, "minecraft:diamond")} ${JSON.stringify(getData(p).entregas)}`);

    // ---- registro ilegível ----
    const TORTO = "{quebrado";
    saveData(q);
    q.setDynamicProperty("fendas:p", TORTO);
    q.setDynamicProperty(KEY_QUEBRADO, undefined);
    forget(q.id);
    const d = getData(q);
    d.xp = 12345;
    markDirty(q);
    saveData(q);
    flushDirty();
    check("dados: ilegível não é regravado e tem cópia", estaQuebrado(q) && q.getDynamicProperty("fendas:p") === TORTO && q.getDynamicProperty(KEY_QUEBRADO) === TORTO, String(q.getDynamicProperty("fendas:p")).slice(0, 60));
    aceitaRecomeco(q);
    saveData(q);
    check("dados: recomeçar volta a gravar e a cópia fica", !estaQuebrado(q) && q.getDynamicProperty("fendas:p") !== TORTO && q.getDynamicProperty(KEY_QUEBRADO) === TORTO);
    q.setDynamicProperty(KEY_QUEBRADO, undefined);
    q.setDynamicProperty("fendas:p", undefined);
    forget(q.id);
    getData(q);
    saveData(q);
    check("dados: gente nova nasce normal", !estaQuebrado(q) && typeof q.getDynamicProperty("fendas:p") === "string" && q.getDynamicProperty(KEY_QUEBRADO) === undefined);

    const chave = "simrev_" + system.currentTick;
    world.setDynamicProperty("fendas:" + chave, TORTO);
    const lido = worldGet<number>(chave, 7);
    worldSet(chave, 2);
    check("mundo: ilegível fica intacto", mundoIlegivel(chave) && lido === 7 && world.getDynamicProperty("fendas:" + chave) === TORTO && worldGet<number>(chave, 7) === 2, `${lido} ${String(world.getDynamicProperty("fendas:" + chave))} ${worldGet(chave, 7)}`);
    worldSet(chave + "_ok", 3);
    check("mundo: registro são lê e grava", !mundoIlegivel(chave + "_ok") && worldGet<number>(chave + "_ok", 0) === 3, String(worldGet(chave + "_ok", 0)));
    for (const k of [chave, chave + "!novo", chave + "_ok"]) world.setDynamicProperty("fendas:" + k, undefined);

    // ---- arma especial gasta fica na mão; comum quebra ----
    const eq = p.getComponent("minecraft:equippable")!;
    const mao = () => eq.getEquipment(EquipmentSlot.Mainhand);
    // lido de um item temporário, o servidor às vezes recusa; aqui o item fica guardado e saem só números
    const uso = () => {
      const it = mao();
      const d = it?.getComponent("minecraft:durability");
      return it && d ? { damage: d.damage, maxDurability: d.maxDurability, id: it.typeId } : undefined;
    };
    const poeArma = (id: string, sobra: number) => {
      const it = new ItemStack(id, 1);
      const dur = it.getComponent("minecraft:durability")!;
      dur.damage = dur.maxDurability - sobra;
      eq.setEquipment(EquipmentSlot.Mainhand, it);
      return dur.damage;
    };
    inv(p).clearAll();
    p.selectedSlotIndex = 0;
    await T.poe(T.eu, 0, 0);
    let e = await T.alvo(0, 2);
    let gasto = poeArma("fendas:celeste_sword", 3);
    efeitosDoAtaque(p, e, mao(), gasto);
    const um = uso();
    check("especial: gasta até a folga", !!um && um.maxDurability - um.damage === 2 && estaGasta(mao()), `${um?.damage}/${um?.maxDurability}`);
    for (let i = 0; i < 3; i++) efeitosDoAtaque(p, e, mao(), uso()!.damage);
    const dois = uso();
    check("especial: não passa da folga nem some", mao()?.typeId === "fendas:celeste_sword" && !!dois && dois.maxDurability - dois.damage === 2, `${mao()?.typeId} ${dois?.damage}`);
    check("especial: gasta não fere", (await T.fere(e, p, 8)) === 0);
    await T.olha(e);
    const h0 = T.vida(e);
    T.s.attackEntity(e);
    await wait(20);
    check("especial: golpe do jogo também não fere nem gasta", T.vida(e) === h0 && mao()?.typeId === "fendas:celeste_sword" && estaGasta(mao()), `${h0 - T.vida(e)} ${uso()?.damage}`);
    const consertada = mao()!;
    consertada.getComponent("minecraft:durability")!.damage = 0;
    eq.setEquipment(EquipmentSlot.Mainhand, consertada);
    const voltou = await T.fere(e, p, 8);
    check("especial: consertada volta a ferir", voltou > 0, String(voltou));
    gasto = poeArma("fendas:arco_roldanas", 2);
    gastaUso(p);
    check("especial de tiro: fica na mão", mao()?.typeId === "fendas:arco_roldanas" && uso()!.damage === gasto, `${mao()?.typeId}`);
    gasto = poeArma("minecraft:iron_sword", 1);
    efeitosDoAtaque(p, e, mao(), gasto);
    check("comum: quebra", !mao(), String(mao()?.typeId));

    // ---- marca de dano extra ----
    eq.setEquipment(EquipmentSlot.Mainhand, undefined);
    T.limpa();
    await T.poe(T.eu, 0, 0);
    e = await T.alvo(0, 2);
    marcaTeste(e);
    await wait(12);
    getRT(p).doMod = true; // como no impacto do golpe corpo a corpo
    dealDamage(e, 4, p, "entityAttack");
    getRT(p).doMod = false;
    check("marca: golpe da arma não gasta", isFated(e));
    await wait(12);
    semHabilidade(() => dealDamage(e, 4, p, "magic"));
    check("marca: passiva e tiro comum não gastam", isFated(e));
    await wait(12);
    e.applyDamage(4, { cause: "fall" as never });
    check("marca: queda não gasta", isFated(e));
    await T.olha(e);
    T.s.attackEntity(e);
    await wait(12);
    check("marca: golpe do jogo não gasta", isFated(e));
    health(e)!.resetToMaxValue();
    const antes = T.vida(e);
    await wait(12);
    dealDamage(e, 4, p, "magic");
    check("marca: magia gasta", !isFated(e), `${antes - T.vida(e)}`);
    log("[simrevisao] fim");
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simrevisao") void run();
});
