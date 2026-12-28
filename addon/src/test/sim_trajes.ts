/** Trajes de mago (0.15.53). scriptevent fendas:simtrajes */
import { EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { custoDeCorrida, deCorrida } from "../combat/combat";
import { getRT } from "../combat/state";
import { getData } from "../core/data";
import { log, now } from "../core/util";
import { ajusteDe, fatorRegen, soltou } from "../magia/ajustes";
import { LUA, desconto, descontoDoLugar, fingeLua, luaDaMagia, grupoDaFase } from "../magia/favores";
import { PECAS, atualiza, conjuntoDe, itemDe, kitArmaduras } from "../realm/armaduras";
import { CONJUNTOS } from "../realm/armaduras_dados";
import { ARQUIMAGO, ASTRONOMO, BAUS, PECAS_DE_TRAJE, REGRAS, VIAJANTE, bauDeTraje, descansaDoArquimago, entregaPecas, premioDoReitor, sorteio, temPeca, trajeTeste } from "../realm/trajes";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const SLOT = { elmo: EquipmentSlot.Head, peito: EquipmentSlot.Chest, calca: EquipmentSlot.Legs, bota: EquipmentSlot.Feet };
const TRAJES = [ASTRONOMO, VIAJANTE, ARQUIMAGO];
const MAGIAS = ["brasa", "labareda", "muralha_chamas", "garra_sombra", "poco_sombra", "raizes_vivas", "orbe", "luz", "lanca_gelo", "lanca_raios", "bola_fogo"];

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x: unknown = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simtrajes]", n, String(x)));
  log("----- sim trajes começou -----");
  const dim = world.getDimension("overworld");
  const X = TEST_ZONE_X + 1700, Y = 180, Z = TEST_ZONE_Z + 2600;
  const p = spawnSimulatedPlayer({ dimension: dim, x: X, y: Y + 1, z: Z }, "Trajado" + (now() % 1000), GameMode.Survival) as unknown as Player;
  const rnd = sorteio.rnd;
  try {
    dim.runCommand(`tickingarea add ${X - 16} ${Y - 5} ${Z - 16} ${X + 16} ${Y + 5} ${Z + 16} simtraje true`);
    await wait(40);
    dim.runCommand(`fill ${X - 8} ${Y - 1} ${Z - 8} ${X + 8} ${Y - 1} ${Z + 8} minecraft:stone`);
    p.teleport({ x: X + 0.5, y: Y, z: Z + 0.5 });
    await wait(20);
    const eq = p.getComponent("minecraft:equippable")!, inv = p.getComponent("minecraft:inventory")!.container!;
    const d = getData(p);
    const limpa = () => {
      inv.clearAll();
      for (const q of PECAS) eq.setEquipment(SLOT[q], undefined);
      d.premios = [];
      d.visuais = [];
      atualiza(p);
    };

    // ---- os três: corte f e m, quatro contra três, proteção abaixo do ferro
    const ferro = 2 + 6 + 5 + 2;
    for (const id of TRAJES) {
      const c = CONJUNTOS[id];
      check(`${id}: está no jogo, com os dois cortes, e protege menos que o ferro`, !!c && c.fem?.length === 1 && c.prot!.reduce((a, b) => a + b, 0) < ferro && c.dureza === 0, JSON.stringify(c?.prot));
      kitArmaduras(p, id, "f");
      await wait(8);
      check(`${id}: veste o corte feminino`, PECAS.every((q) => Number(p.getProperty(`fendas:arm_${q}`)) === c.fem![0]), PECAS.map((q) => p.getProperty(`fendas:arm_${q}`)).join("/"));
      kitArmaduras(p, id, "m");
      await wait(8);
      check(`${id}: veste o corte masculino e a ajuda liga com quatro`, PECAS.every((q) => Number(p.getProperty(`fendas:arm_${q}`)) === c.n) && conjuntoDe(p) === id, conjuntoDe(p));
      eq.setEquipment(EquipmentSlot.Feet, new ItemStack("minecraft:leather_boots", 1));
      atualiza(p);
      check(`${id}: com três peças não há ajuda`, conjuntoDe(p) === "", conjuntoDe(p));
    }
    const veste = async (id: string, quantas = 4) => {
      limpa();
      PECAS.slice(0, quantas).forEach((q) => eq.setEquipment(SLOT[q], new ItemStack(itemDe(id, q), 1)));
      atualiza(p);
      await wait(2);
    };

    // ---- Astrônomo: a lua ajuda mais, dentro do teto
    fingeLua(0);
    const magia = MAGIAS.find((m) => luaDaMagia(m)?.grupo === grupoDaFase(0));
    const lugar = descontoDoLugar.f;
    descontoDoLugar.f = undefined;
    if (magia) {
      await veste(ASTRONOMO, 3);
      const tres = desconto(p, magia);
      await veste(ASTRONOMO);
      const quatro = desconto(p, magia);
      check("Lua Amiga: um pouco mais de desconto na magia favorecida", Math.abs(quatro - tres - REGRAS.lua) < 1e-6 && tres > 0, `${magia} ${tres} > ${quatro}`);
      descontoDoLugar.f = () => 0.5;
      check("Lua Amiga: o teto de desconto continua valendo", desconto(p, magia) === LUA.teto, desconto(p, magia));
      descontoDoLugar.f = undefined;
    } else check("há magia favorecida na lua cheia para medir", false);
    descontoDoLugar.f = lugar;
    fingeLua();

    // ---- Viajante: mana fora de luta e fôlego ao correr
    await veste(VIAJANTE, 3);
    getRT(p).lastCombat = -99999;
    const base = fatorRegen(p);
    check("Viajante com três: fôlego inteiro", deCorrida(p, 20) === 20, deCorrida(p, 20));
    await veste(VIAJANTE);
    getRT(p).lastCombat = -99999;
    check("Pé na Estrada: mana mais depressa fora de luta", Math.abs(fatorRegen(p) / base - REGRAS.mana) < 1e-6, `${base} > ${fatorRegen(p)}`);
    getRT(p).lastCombat = now();
    check("Pé na Estrada: em luta, a mana volta como sempre", Math.abs(fatorRegen(p) - base) < 1e-6, fatorRegen(p));
    check("Pé na Estrada: correr gasta menos fôlego", Math.abs(deCorrida(p, 20) - 20 * REGRAS.corrida) < 1e-6 && custoDeCorrida.length > 0, deCorrida(p, 20));

    // ---- Arquimago: a primeira magia depois de descansar
    await veste(ARQUIMAGO);
    trajeTeste.descansado.clear();
    trajeTeste.usadoEm.clear();
    getRT(p).lastCombat = -99999;
    const normal = ajusteDe(p, "brasa").tempo;
    check("sem descanso, a magia leva o tempo de sempre", !descansaDoArquimago(p) && ajusteDe(p, "brasa").tempo === normal, normal);
    dim.runCommand(`setblock ${X + 2} ${Y} ${Z} minecraft:bed`);
    descansaDoArquimago(p);
    // a paz tem de durar: intruso sai, e o que quebrar a paz fica anotado
    for (let i = 0, antes = getRT(p).lastCombat; i < REGRAS.paz + 30; i += 5) {
      for (const m of dim.getEntities({ families: ["monster"], location: p.location, maxDistance: 40 })) if (!m.hasTag("fendas_teste")) m.remove();
      if (getRT(p).lastCombat !== antes) {
        log("[simtrajes] DIÁRIO: a paz foi quebrada no passo", i, "vida", p.getComponent("minecraft:health")?.currentValue, "perto:", dim.getEntities({ location: p.location, maxDistance: 16 }).map((e) => e.typeId).join(","));
        getRT(p).lastCombat = antes;
      }
      await wait(5);
    }
    descansaDoArquimago(p);
    check("Mente Descansada: em paz perto da cama, a magia sai mais rápida", trajeTeste.descansado.has(p.id) && Math.abs(ajusteDe(p, "brasa").tempo / normal - REGRAS.pressa) < 1e-6, ajusteDe(p, "brasa").tempo);
    soltou(p, "brasa");
    check("Mente Descansada: vale só para a primeira", ajusteDe(p, "brasa").tempo === normal, ajusteDe(p, "brasa").tempo);
    await wait(REGRAS.paz + 30);
    check("Mente Descansada: não volta logo em seguida", !descansaDoArquimago(p) && !trajeTeste.descansado.has(p.id));
    dim.runCommand(`setblock ${X + 2} ${Y} ${Z} minecraft:air`);

    // ---- prêmios: sem repetir
    limpa();
    const vistas = new Set<string>();
    for (let i = 0; i < 6; i++) for (const q of entregaPecas(p, VIAJANTE, 1)) vistas.add(q);
    const naMochila = () => Array.from({ length: inv.size }, (_, i) => inv.getItem(i)?.typeId).filter(Boolean) as string[];
    check("quatro peças, nenhuma repetida, e depois mais nada", vistas.size === 4 && naMochila().length === 4 && new Set(naMochila()).size === 4, naMochila().join(","));
    check("cada peça traz a sua linha de história", Array.from({ length: 4 }, (_, i) => inv.getItem(i)?.getLore()[0] ?? "").every((l) => l.length > 10));
    check("nomes e histórias das doze peças", TRAJES.every((id) => PECAS.every((q) => PECAS_DE_TRAJE[id][q][0] && PECAS_DE_TRAJE[id][q][1])));
    inv.clearAll();
    check("peça já recebida conta mesmo fora da mochila", PECAS.every((q) => temPeca(p, VIAJANTE, q)) && !entregaPecas(p, VIAJANTE, 1).length);

    // ---- baús: onde cada um vem, uma tentativa por lugar
    limpa();
    sorteio.rnd = () => 0;
    const obra = (tipo: string, n: number) => ({ tipo, chave: `${tipo}:${n},0` });
    const um = bauDeTraje(p, obra("torre_mago", 1)), outra = bauDeTraje(p, obra("torre_mago", 1)), dois = bauDeTraje(p, obra("dungeon_cripta_neve", 1)), tres = bauDeTraje(p, obra("casa_bruxa_toco", 1));
    check("torre, masmorra e casa de bruxa dão o Viajante, sem repetir", um.length === 1 && !outra.length && dois.length === 1 && tres.length === 1 && new Set([...um, ...dois, ...tres]).size === 3, [um, outra, dois, tres].join(" | "));
    check("a Academia dá o Astrônomo", bauDeTraje(p, obra("academia_magia", 1)).length === 1 && PECAS.filter((q) => temPeca(p, ASTRONOMO, q)).length === 1);
    check("nenhum baú dá o Arquimago", Object.values(BAUS).every((f) => f.id !== ARQUIMAGO) && !bauDeTraje(p, obra("laboratorio", 1)).length);

    // ---- duas vitórias no Reitor
    limpa();
    sorteio.rnd = Math.random;
    const v1 = premioDoReitor(p), meio = PECAS.filter((q) => temPeca(p, ARQUIMAGO, q)).length, v2 = premioDoReitor(p), v3 = premioDoReitor(p);
    check("Reitor: duas vitórias fecham o conjunto, sem repetir", v1.length === 2 && meio === 2 && v2.length === 2 && !v3.length && new Set([...v1, ...v2]).size === 4, `${v1} | ${v2} | ${v3}`);
  } catch (e) {
    fails++;
    log("ERRO [simtrajes]", String(e), (e as Error)?.stack ?? "");
  }
  sorteio.rnd = rnd;
  fingeLua();
  try {
    dim.runCommand("tickingarea remove simtraje");
  } catch {}
  (p as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (trajes) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simtrajes") void run();
});
