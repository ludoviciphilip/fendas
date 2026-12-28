/** Vassouras voadoras (magia/vassouras.ts). scriptevent fendas:simvassouras (SÓ no mundo de teste) */
import { Entity, EntityTypes, EquipmentSlot, ItemStack, ItemTypes, system } from "@minecraft/server";
import { voando } from "../boss/antiaereo";
import { abreNevoa, vigiaArena } from "../boss/nevoa";
import { castSelected } from "../classes/abilities";
import { getRT, maxMp, maxSt } from "../combat/state";
import { getData } from "../core/data";
import { dealDamage, health, living, log } from "../core/util";
import { VASSOURAS, VOO, makeVassoura } from "../magia/vassouras_dados";
import { decola, gasto, guarda, motivoNaoDecola, protege, usaVassoura, varre, vassouraTeste, voltouAoJogo } from "../magia/vassouras";
import { SHOP_FICHA } from "../ui/menu";
import { temLore } from "../ui/ficha";
import { palco, wait } from "./sim_poderes_shadar";

async function run() {
  const faltam = VASSOURAS.flatMap((v) => [!EntityTypes.get(v.entidade) && v.entidade, !ItemTypes.get(v.item) && v.item]).filter(Boolean);
  if (faltam.length) {
    log("FALHA [simvassouras] o pacote ainda não tem:", faltam.join(", "), "— as regras não foram testadas");
    log("===== SIM (vassouras) FALHOU (sem entidade/item) =====");
    return;
  }
  await palco("vassouras", "herdeiro", 11200, async (T) => {
    const { check, p, s, amigo, C } = T;
    const q = amigo.p;
    const [bruxa, lua, vento, viva] = VASSOURAS;
    const inv = p.getComponent("minecraft:inventory")!.container!;
    const voo = () => vassouraTeste.voos.get(p.id);
    const mana = () => getRT(p).mp;
    const cheia = () => maxMp(getData(p));
    const pronto = async () => {
      guarda(p.id, 0);
      vassouraTeste.semQueda.clear();
      vassouraTeste.volta.clear();
      T.limpa();
      p.removeEffect("slow_falling");
      await T.poe(T.eu, 0, 0);
      await wait(10);
      T.cura();
      Object.assign(getRT(p), { st: maxSt(getData(p)), mp: cheia(), lastCombat: -9999, exhaustedUntil: 0, livreEm: 0 });
    };
    const sobe = async (v = bruxa) => {
      await pronto();
      usaVassoura(p, v.item);
      await wait(8);
      return voo();
    };
    /** o teleporte pode derrubar quem monta: repõe no mesmo tick */
    const leva = (y: number) => {
      const e = voo()?.e;
      if (!e) return;
      e.teleport({ x: C.x, y: C.y + y, z: C.z });
      e.getComponent("minecraft:rideable")?.addRider(p);
    };
    /** quem bate: um bicho parado longe (os bonecos começam com o PvP desligado) */
    const apanha = async (fracao: number, de?: Entity) => {
      await wait(12);
      T.cura();
      const bicho = de ?? (await T.alvo(-6, 6));
      dealDamage(p, health(p)!.effectiveMax * fracao, bicho, "entityAttack");
      await wait(3);
    };
    inv.clearAll();
    for (const v of VASSOURAS) inv.addItem(makeVassoura(v.tipo)!);
    p.selectedSlotIndex = 8; // o que o teste põe na mão não pode apagar uma vassoura: sem o item o voo acaba
    const itens = () => VASSOURAS.every((v) => Array.from({ length: inv.size }, (_, i) => inv.getItem(i)?.typeId).includes(v.item));

    // ---- surgir, montar, uma por jogador, guardar ----
    let V = await sobe();
    check("surge e monta", !!V && V.e.isValid && !!p.getComponent("minecraft:riding"), motivoNaoDecola(p) ?? "");
    if (!V) return;
    check("os guardas antiaéreos enxergam o montado (etiqueta)", p.hasTag("fendas_na_vassoura"));
    check("segunda pessoa não monta", (() => {
      const r = V!.e.getComponent("minecraft:rideable")!;
      r.addRider(q);
      return r.getRiders().length <= 1 && !r.getRiders().some((x) => x.id === q.id);
    })());
    const antiga = V.e;
    usaVassoura(p, lua.item);
    await wait(3);
    check("usar de novo guarda (uma por jogador)", !voo() && !antiga.isValid && !p.getComponent("minecraft:riding"));
    check("o item continua na mochila", itens());
    V = await sobe();
    V?.e.getComponent("minecraft:rideable")?.ejectRider(p);
    await wait(15);
    check("descer guarda", !voo());

    // ---- montado não conjura nem ataca ----
    V = await sobe();
    p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:emblema", 1));
    const antes = mana();
    const st = getRT(p).st;
    castSelected(p);
    await wait(10);
    check("montado não conjura", getRT(p).st >= st && mana() >= antes - 10);
    const bicho = await T.alvo(0, 2);
    const h = T.vida(bicho);
    s.attackEntity(bicho);
    await wait(10);
    check("montado não ataca", T.vida(bicho) >= h, `${h} → ${T.vida(bicho)}`);
    bicho.remove();

    // ---- gasto ----
    const ar = { chao: false, parada: false, subindo: false, noite: false };
    check("parada gasta metade, no chão nada", gasto("bruxa", { ...ar, parada: true }) === VOO.consumo * VOO.remendada * VOO.parada && gasto("bruxa", { ...ar, chao: true }) === 0);
    check("Remendada sobe gastando menos", gasto("bruxa", { ...ar, subindo: true }) < gasto("viva", { ...ar, subindo: true }));
    check("Seis Luas gasta 30% menos à noite", Math.abs(gasto("lua", { ...ar, noite: true }) - gasto("lua", ar) * 0.7) < 1e-9);
    check("Gavião gasta um pouco mais", gasto("vento", ar) > gasto("viva", ar));
    // ---- velocidade: Remendada < Outono < Seis Luas < Gavião, lida na vassoura já voando ----
    const vel: number[] = [];
    for (const v of [bruxa, viva, lua, vento]) {
      const e = (await sobe(v))?.e;
      await wait(4);
      vel.push(e?.isValid ? e.getComponent("minecraft:movement")?.currentValue ?? -1 : -1);
    }
    check("cada vassoura com a sua velocidade", [0.04, 0.05, 0.055, 0.07].every((x, i) => Math.abs(vel[i] - x) < 0.0005), vel.map((x) => x.toFixed(4)).join(" < "));
    V = await sobe();
    if (V) {
      leva(8);
      const m0 = mana();
      await wait(60);
      check("no ar a mana desce e não volta", mana() < m0, `${m0.toFixed(1)} → ${mana().toFixed(1)}`);

      // ---- fim da mana: desce sem dano ----
      leva(10);
      getRT(p).mp = 1;
      const vida = health(p)!.currentValue;
      for (let i = 0; i < 40 && voo() && voo()!.sem !== "mana"; i++) await wait(2);
      check("sem mana pousa", !voo() || voo()!.sem === "mana");
      for (let i = 0; i < 100 && voo(); i++) await wait(2);
      const alto = () => p.location.y - C.y;
      const solto = alto();
      let levou = 0;
      let perdeu: number | undefined; // altura em que a proteção acabou
      for (; levou < 400 && perdeu === undefined; levou += 2) {
        await wait(2);
        if (!vassouraTeste.semQueda.has(p.id)) perdeu = alto();
      }
      await wait(20);
      check("desce sem dano e a vassoura some", !voo() && living(p) && health(p)!.currentValue >= vida, `${vida} → ${health(p)!.currentValue}`);
      check("a proteção acaba no chão, e só nele", perdeu !== undefined && perdeu < 0.6, `solto a ${solto.toFixed(1)}, acabou a ${perdeu?.toFixed(1)} em ${levou} ticks`);
    }
    // decolando em ticks pares e ímpares: as conferências valem sempre
    for (const resto of [0, 1]) {
      await pronto();
      while (system.currentTick % 2 !== resto) await wait(1);
      usaVassoura(p, bruxa.item);
      await wait(2);
      leva(8);
      const m0 = mana();
      await wait(40);
      check(`a mana desce decolando em tick ${resto ? "ímpar" : "par"}`, !!voo() && mana() < m0, `${m0.toFixed(1)} → ${mana().toFixed(1)}`);
    }
    await pronto();
    getRT(p).mp = cheia() * 0.05;
    check("com menos de 10% não decola", !decola(p, bruxa));

    // ---- golpe fraco e forte ----
    V = await sobe();
    await apanha(0.05);
    check("golpe fraco não derruba", voo()?.estado === "voa");
    await wait(12);
    T.cura();
    p.applyDamage(health(p)!.effectiveMax * 0.6);
    await wait(5);
    check("dano sem autor (fome, veneno) não derruba", voo()?.estado === "voa");
    await apanha(0.6);
    check("golpe forte derruba (estado 2)", voo()?.estado === "derruba", `${voo()?.estado}`);
    await wait(VOO.desmonta + 4);
    check("desmonta meio segundo depois", !voo() && !p.getComponent("minecraft:riding"));
    check("a vassoura só volta em 8 s", !!motivoNaoDecola(p)?.includes("atordoada"), motivoNaoDecola(p) ?? "podia");
    await wait(VOO.quedaDerrubado + 10);
    check("a proteção do derrubado não fica para sempre", !vassouraTeste.semQueda.has(p.id));

    V = await sobe();
    for (const x of [p, q]) x.setDynamicProperty("fendas:pvp", true);
    await apanha(1.5, q);
    check("golpe de jogador (PvP) também derruba", voo()?.estado === "derruba", `${voo()?.estado}`);
    for (const x of [p, q]) x.setDynamicProperty("fendas:pvp", false);

    V = await sobe(viva);
    await apanha(0.6);
    check("Outono aguenta o primeiro golpe forte", voo()?.estado === "voa");
    await apanha(0.6);
    check("o segundo derruba", !voo() || voo()!.estado === "derruba");

    // ---- altura ----
    V = await sobe();
    if (V) {
      leva(VOO.altura + 20);
      await wait(14);
      check("acima do limite perde a subida", voo()?.sem === "alto", `${voo()?.sem}`);
      leva(20);
      await wait(14);
      check("mais baixo, a subida volta", !!voo() && !voo()!.sem, `${voo()?.sem}`);
    }

    // ---- onde não decola ----
    await pronto();
    getRT(p).lastCombat = system.currentTick;
    check("em combate não decola", !decola(p, bruxa));
    await pronto();
    p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:emblema", 1));
    const d = getData(p);
    d.abilSel = { ...(d.abilSel ?? {}), emblema: "rajada" };
    getRT(p).cd.clear();
    castSelected(p);
    const motivo = motivoNaoDecola(p) ?? "";
    check("conjurando ou lutando não decola", !!motivo, motivo);
    await wait(40);
    await pronto();
    const chefe = await T.alvo(8, 8, true);
    vigiaArena({ siteId: "simvassouras", centro: { x: C.x + 8, y: C.y, z: C.z + 8 }, raio: 10, chefe });
    check("perto de arena de chefe não decola", !!motivoNaoDecola(p)?.includes("chefe"), motivoNaoDecola(p) ?? "podia");
    abreNevoa("simvassouras", "teste");
    chefe.remove();
    V = await sobe();
    if (V) {
      const longe = await T.alvo(18, 0, true);
      vigiaArena({ siteId: "simvassouras", centro: { x: C.x + 12, y: C.y, z: C.z }, raio: 8, chefe: longe });
      await wait(10);
      check("chegar voando à beira da arena desmonta", !voo());
      check("do lado de fora e sem dano", p.location.x < C.x + 4 && health(p)!.currentValue >= health(p)!.effectiveMax - 0.01, `${(p.location.x - C.x).toFixed(1)}`);
      abreNevoa("simvassouras", "teste");
      longe.remove();
    }

    // ---- limpeza ----
    V = await sobe();
    if (V) {
      inv.clearAll();
      await wait(14);
      check("largar o item guarda", !voo());
      for (const v of VASSOURAS) inv.addItem(makeVassoura(v.tipo)!);
    }
    V = await sobe(vento);
    if (V) {
      const e = V.e;
      vassouraTeste.voos.delete(p.id); // como num reinício: a vassoura ficou sem dono
      getRT(p).voando = false;
      varre();
      await wait(3);
      check("vassoura órfã some na varredura", !e.isValid);
      check("quem estava nela fica protegido da queda", vassouraTeste.semQueda.has(p.id));
    }
    await pronto();
    protege(p, 600, true);
    vassouraTeste.semQueda.clear();
    voltouAoJogo(p);
    check("entrar no jogo com a marca de voo protege", vassouraTeste.semQueda.has(p.id));
    V = await sobe();
    if (V) {
      health(p)!.setCurrentValue(1);
      p.kill();
      await wait(10);
      check("morrer recolhe", !voo() && !V.e.isValid);
      await T.renasce(T.eu, 0, 0);
    }

    // ---- loja ----
    const naLoja = VASSOURAS.filter((v) => SHOP_FICHA.includes(v.item));
    check("as quatro no Mercador, com ficha", naLoja.length === 4 && naLoja.every((v) => temLore(v.item)));
    check("a Remendada serve para o nível 1 e é a mais barata", VASSOURAS.every((v) => (v.tipo === "bruxa" ? v.nivel === 1 : v.nivel === 8 && v.preco > 45)));
    check("a Remendada gasta menos que todas", (["lua", "vento", "viva"] as const).every((t) => gasto("bruxa", ar) < gasto(t, { ...ar, noite: true })));
    // já conhecida (o graveto a ensina sozinho), "give" não conta como sucesso: esquecer também prova que ela existe. Um nome inventado tem de falhar nos dois
    const receita = (id: string) => {
      const tirou = p.runCommand(`recipe take @s fendas:${id}`).successCount;
      return [tirou, p.runCommand(`recipe give @s fendas:${id}`).successCount];
    };
    const [tirou, deu] = receita("item_vassoura_bruxa");
    check("receita da Remendada registrada", tirou + deu > 0, `tirou ${tirou}, deu ${deu}`);
    let falsa = 0;
    try {
      falsa = receita("receita_inventada").reduce((x, y) => x + y);
    } catch {}
    check("nome inventado não passa por receita", falsa === 0, `${falsa}`);
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simvassouras") void run().catch((e) => log("ERRO [simvassouras]", String(e), (e as Error).stack ?? ""));
});
