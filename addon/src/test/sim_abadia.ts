/** Abadia Alagada no motor: obra encaixada no terreno, água sem vazar, caminho a pé, luz, Mestre e aulas,
 *  zona de paz, guardas presos à capela, baú por jogador e Diário. scriptevent fendas:simabadia (SÓ no mundo de teste) */
import { CAJADO } from "../magia/varinhas_dados";
import { BlockVolume, Dimension, EquipmentSlot, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { semRequisito } from "../build/memory";
import { castSelected } from "../classes/abilities";
import { getRT, maxMp } from "../combat/state";
import { getData } from "../core/data";
import { living, log } from "../core/util";
import { TAG_ALVO } from "../magia/aula";
import { noRitmo, conjuracaoDe } from "../magia/conjuracao";
import { magiasDe, precoDaAula } from "../magia/onde_aprende";
import { withArea } from "../realm/arquipelago";
import { spawnMob } from "../realm/mobs";
import { countItem, rumores } from "../ui/menu";
import { ABADIA_ID, NOME_ABADIA, Sitio, TAG_ABADIA, TAG_GUARDA_ABADIA, TAG_MESTRE, abreBau, acendePetalas, acendeSino, areaPacifica, bauDe, cuidaMestre, forcaDaLuz, meio, naCaixa, pecasDeLuz, pontoNoMundo, prendeGuardas, temConstrucao } from "../world/abadia";
import { ABADIA, type Caixa } from "../world/abadia_dados";
import { CASA_ABADIA, TAG_FERIDO, comecaNaAbadia, vendePocao } from "../world/abadia_ensino";
import * as E from "../world/academia_ensino";
import { clearForceSites, forceGenerateStructure, sampleTerrain, terrenoRuim, tipoDeEstrutura } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";
import { CONQUISTA, FONTE } from "../build/fontes";
import { temporariosTeste } from "../magia/temporarios";
import { desistir, missaoDe } from "../quests/etapas";
import { CasaDeLicao, comecaAula, devolvePenas, licoesDe, pedeLicao } from "../world/academia_ensino";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const PASSA = /:air$|water|luz_|carpet|short_grass|fern|dry_grass|waterlily|lily_pad|candle/;
const NAO_PISA = /_fence$|_wall$/;
const R = ABADIA.raio;

/** células alcançadas a pé da entrada (degrau 1, queda até 3, 2 blocos de folga; a água se atravessa) */
async function andar(dim: Dimension, ini: Vector3, c: Vector3): Promise<Set<string>> {
  const tipos = new Map<string, string>();
  const tipo = (x: number, y: number, z: number) => {
    const k = `${x},${y},${z}`;
    let t = tipos.get(k);
    if (t === undefined) {
      try {
        t = dim.getBlock({ x, y, z })?.typeId ?? "?";
      } catch {
        t = "?";
      }
      tipos.set(k, t);
    }
    return t;
  };
  const livre = (x: number, y: number, z: number) => PASSA.test(tipo(x, y, z));
  const emPe = (x: number, y: number, z: number) => {
    if (!livre(x, y, z) || !livre(x, y + 1, z)) return false;
    const chao = tipo(x, y - 1, z);
    return chao !== "?" && !PASSA.test(chao) && !NAO_PISA.test(chao);
  };
  const alc = new Set<string>([`${ini.x},${ini.y},${ini.z}`]);
  const fila = [ini];
  let i = 0;
  while (fila.length) {
    const p = fila.pop()!;
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const x = p.x + dx, z = p.z + dz;
      if (Math.abs(x - c.x) > R || Math.abs(z - c.z) > R) continue;
      for (let y = p.y + 1; y >= p.y - 3; y--) {
        if (y > p.y && !livre(p.x, p.y + 2, p.z)) continue;
        if (!emPe(x, y, z)) continue;
        const k = `${x},${y},${z}`;
        if (!alc.has(k)) {
          alc.add(k);
          fila.push({ x, y, z });
        }
      }
    }
    if (++i % 150 === 0) await wait(1);
  }
  return alc;
}

/** a casa com a chave CONQUISTA ligada: a lista do Mestre, a recusa, as Penas devolvidas e cada lição montada no prédio */
export async function confereAbadiaLigada(p: Player, casa: CasaDeLicao, ids: number, check: (n: string, ok: boolean, x?: string) => void) {
  const antes = CONQUISTA.ligada;
  const d = getData(p);
  const limpo = { ...d.attr };
  const pena = () => countItem(p, "fendas:pena_celeste");
  const atributos = (n: number) => {
    for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = n;
  };
  try {
    // o resto da sim usa o modo livre; aqui a regra dos atributos tem de valer
    semRequisito.delete(p.id);
    desistir(p);
    check("chave desligada: nada volta a quem pagou", ((d.ensino = { pagas: ["bencao_amparo"] }), !devolvePenas(p) && d.ensino.pagas!.length === 1));
    CONQUISTA.ligada = true;
    d.learned = [];
    d.equip = [];
    delete d.conquistas;
    p.getComponent("minecraft:inventory")!.container!.clearAll();
    const voltou = devolvePenas(p);
    check("chave ligada: as Penas da aula não terminada voltam", voltou > 0 && pena() === voltou, `${voltou} / ${pena()}`);
    check("e só uma vez", !devolvePenas(p) && pena() === voltou);
    atributos(0);
    let l = licoesDe(p, casa.onde);
    check("a lista tem todas as lições da casa", l.length === ids, `${l.length}`);
    check("sem atributos, tudo ainda falta", l.every((x) => x.falta.length));
    check("surpresa aparece só como a pista", l.every((x) => (x.surpresa ? x.rotulo === FONTE[x.id].pista : x.rotulo !== FONTE[x.id].pista)));
    const nao = pedeLicao(p, casa, l[0].id);
    check("recusa com fala própria, sem começar", nao !== "ok" && nao.includes("Ainda não") && !missaoDe(p) && pena() === voltou, nao);
    desistir(p);
    atributos(60);
    l = licoesDe(p, casa.onde);
    const falta = l.filter((x) => x.falta.length).map((x) => x.id);
    check("com os atributos, o que dá para tentar vem antes", l.slice(0, l.length - falta.length).every((x) => !x.falta.length), falta.join());
    check("a prova final pede repertório", casa.onde === "milagre" || falta.join() === "meteoro", falta.join());
    check("a aula paga não existe mais", comecaAula(p, { key: casa.key, center: p.location }, "bencao_amparo") !== "ok" && pena() === voltou);
    const naoMontou: string[] = [];
    semRequisito.add(p.id);
    for (const x of l) {
      const res = pedeLicao(p, casa, x.id);
      if (res !== "ok") naoMontou.push(`${x.id}: ${res}`);
      else log("[lição]", x.id, missaoDe(p)!.lugar);
      await wait(10);
      desistir(p);
      await wait(4);
    }
    semRequisito.delete(p.id);
    check("toda lição monta na casa", !naoMontou.length, naoMontou.join(" | "));
    check("e não sobra bloco nem boneco", !temporariosTeste.cenario.size && !world.getDimension("overworld").getEntities({ tags: ["fendas_missao"] }).length, `${temporariosTeste.cenario.size}`);
  } finally {
    CONQUISTA.ligada = antes;
    semRequisito.delete(p.id);
    desistir(p);
    Object.assign(d.attr, limpo);
  }
}

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simabadia]", n, x ? "— " + x : ""));
  log("===== SIM (abadia) =====");
  // as conferências de antes das lições valem com a chave desligada; o fim de cada sim confere a ligada
  const chaveDoJogo = CONQUISTA.ligada;
  CONQUISTA.ligada = false;
  const dim = world.getDimension("overworld");
  const gente: Player[] = [];
  const cria = async (nome: string, x: number, y: number, z: number) => {
    const p = spawnSimulatedPlayer({ dimension: dim, x, y, z }, nome + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
    gente.push(p);
    await wait(30);
    return p;
  };
  try {
    // terra firme e baixa
    let alvo: { x: number; z: number } | undefined;
    const def = tipoDeEstrutura(ABADIA_ID)!;
    const rt = (def.footprint ?? 24) + 8;
    for (let t = 0; t < 40 && !alvo; t++) {
      const q = { x: TEST_ZONE_X + 18000 + (t % 8) * 700, z: TEST_ZONE_Z + 6000 + Math.floor(t / 8) * 700 };
      await withArea(dim, "simabad_p", { x: q.x - rt, y: 0, z: q.z - rt }, { x: q.x + rt, y: 100, z: q.z + rt }, async () => {
        await wait(4);
        const am = /ocean|river|beach|frozen|snow|ice|mountain|peak|hill/.test(dim.getBiome({ x: q.x, y: 64, z: q.z }).id) ? undefined : sampleTerrain(dim, q.x, q.z, rt);
        if (am && !terrenoRuim(def, am)) alvo = q;
      });
    }
    check("achou terreno baixo", !!alvo, JSON.stringify(alvo));
    if (!alvo) throw new Error("sem terreno");
    await withArea(dim, "simabad_v", { x: alvo.x - 60, y: 60, z: alvo.z - 60 }, { x: alvo.x + 60, y: 90, z: alvo.z + 60 }, async () => {
      await wait(10);
      const q = { x: alvo!.x + 20, z: alvo!.z + 20 };
      const y = (dim.getTopmostBlock(q)?.y ?? 63) + 1;
      const antes = temConstrucao(dim, alvo!.x, y - 1, alvo!.z);
      dim.getBlock({ ...q, y })?.setType("minecraft:crafting_table");
      check("construção de jogador no terreno é vista", !antes && temConstrucao(dim, alvo!.x, y - 1, alvo!.z), `antes ${antes}`);
      dim.getBlock({ ...q, y })?.setType("minecraft:air");
    });
    const t0 = system.currentTick;
    const c = await forceGenerateStructure(ABADIA_ID, { ...alvo, y: 80 });
    check("gerou", !!c, c ? `${c.x},${c.y},${c.z} em ${((system.currentTick - t0) / 20).toFixed(1)} s` : "");
    if (!c) throw new Error("sem Abadia");
    const s: Sitio = { key: `${Math.round(c.x)}_${Math.round(c.z)}`, center: c };
    const b = { x: Math.floor(c.x), y: Math.round(c.y) - 1 - ABADIA.na, z: Math.floor(c.z) };
    const g = b.y + ABADIA.na;
    const tipo = (p: Vector3) => dim.getBlock(p)?.typeId ?? "?";
    const celulas = (cx: Caixa) => {
      const out: Vector3[] = [];
      for (let x = cx.x0; x <= cx.x1; x++) for (let y = cx.y0; y <= cx.y1; y++) for (let z = cx.z0; z <= cx.z1; z++) out.push({ x: b.x + x, y: b.y + y, z: b.z + z });
      return out;
    };
    const no = (p: { dx: number; dy: number; dz: number }) => pontoNoMundo(c, p);
    const de = { x: b.x - R - 14, y: b.y - 4, z: b.z - R - 14 }, ate = { x: b.x + R + 14, y: b.y + 56, z: b.z + R + 14 };

    await withArea(dim, "simabad", de, ate, async () => {
      await wait(200); // a água, se fosse vazar, já teria corrido
      // ---- água ----
      let correndo = 0, soltas = 0, total = 0, n = 0;
      for (let dx = -R - 10; dx <= R + 10; dx++)
        for (let dz = -R - 10; dz <= R + 10; dz++) {
          for (let y = g - 2; y <= g + 2; y++) {
            const q = { x: b.x + dx, y, z: b.z + dz };
            const bl = dim.getBlock(q);
            if (!bl || !bl.typeId.endsWith("water")) continue;
            total++;
            const forma = Math.cbrt(Math.abs(dx / R) ** 3 + Math.abs(dz / R) ** 3);
            if (forma <= 1.1 && bl.permutation.getState("liquid_depth") !== 0) correndo++;
            if (forma > 1) continue;
            if (y > g || [[1, 0, 0], [-1, 0, 0], [0, 0, 1], [0, 0, -1], [0, -1, 0]].some(([a, h, d]) => dim.getBlock({ x: q.x + a, y: q.y + h, z: q.z + d })?.isAir)) soltas++;
          }
          if (++n % 200 === 0) await wait(1);
        }
      check("o lago existe", total > 2000, String(total));
      check("água sem vazar: nada escorrendo, nada solto no ar", correndo === 0 && soltas === 0, `escorrendo ${correndo}, com ar ao lado ou acima do nível ${soltas}`);

      // ---- caminho ----
      cuidaMestre(dim, s);
      await wait(10);
      const alc = await andar(dim, no(ABADIA.entrada), b);
      const chegou = (p: Vector3) => alc.has(`${p.x},${p.y},${p.z}`);
      const pontos: [string, Vector3][] = [
        ["mestre", no(ABADIA.mestre)], ["ferido", no(ABADIA.ferido)], ["altar", no(ABADIA.altar)], ["chefe", no(ABADIA.chefe)],
        ...ABADIA.bonecos.map((q, i) => [`boneco${i}`, no(q)] as [string, Vector3]),
        ...ABADIA.guardas.map((q, i) => [`guarda${i}`, no(q)] as [string, Vector3]),
      ];
      const falta = pontos.filter(([, p]) => !chegou(p)).map(([k]) => k);
      check("a pé da margem a cada marco", !falta.length, `${falta.join(",")} (${alc.size} células)`);
      const bau = bauDe(s);
      check("baú no lugar e alcançável", tipo(bau) === "minecraft:chest" && [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([a, d]) => [0, -1].some((h) => chegou({ x: bau.x + a, y: bau.y + h, z: bau.z + d }))), tipo(bau));

      // ---- luz ----
      const fontes: Vector3[] = [];
      for (let y = b.y; y <= b.y + 30; y += 8) {
        const v = new BlockVolume({ x: b.x - R, y, z: b.z - R }, { x: b.x + R, y: y + 7, z: b.z + R });
        fontes.push(...dim.getBlocks(v, { includeTypes: ["fendas:luz_ambar", "fendas:luz_fria", "fendas:luz_teal", "minecraft:lantern", "minecraft:sea_lantern", "minecraft:soul_lantern", "minecraft:candle"] }, true).getBlockLocationIterator());
        await wait(1);
      }
      const paz = [...alc].map((k) => k.split(",").map(Number)).map(([x, y, z]) => ({ x, y, z })).filter((p) => {
        // nave, claustro e ponte (a margem e o entulho de fora ficam com a noite)
        const x = p.x - b.x, z = p.z - b.z;
        const dentro = (x0: number, x1: number, z0: number, z1: number) => x >= x0 && x <= x1 && z >= z0 && z <= z1;
        return p.y >= g + 3 && areaPacifica(p) && (dentro(-9, 9, -9, 29) || dentro(10, 40, 1, 27) || dentro(-3, 3, -40, -5));
      });
      const escuras = paz.filter((p) => !fontes.some((f) => Math.abs(f.x - p.x) + Math.abs(f.y - p.y) + Math.abs(f.z - p.z) <= 8));
      check("chão seco da nave, do claustro e da ponte com luz", paz.length > 400 && !escuras.length, `${escuras.length}/${paz.length} ${JSON.stringify(escuras.slice(0, 4))}`);

      // ---- iluminação da rosácea e do sino ----
      acendeSino(dim, s);
      const apagadas = () => ABADIA.petalas.filter(([dx, dy, dz]) => tipo(no({ dx, dy, dz })) !== "minecraft:sea_lantern").length;
      check("rosácea nasce inteira acesa", ABADIA.petalas.length > 20 && apagadas() === 0, `${apagadas()} de ${ABADIA.petalas.length} apagadas`);
      for (const [dx, dy, dz] of ABADIA.petalas) dim.setBlockType(no({ dx, dy, dz }), "minecraft:air");
      acendePetalas(dim, s);
      check("rosácea antiga acende de novo", apagadas() === 0, `${apagadas()} apagadas`);
      const luzSino = tipo(no(ABADIA.luzSino));
      check("luz fraca sob o sino", luzSino === "fendas:luz_sino" && tipo(no(ABADIA.sino)) === "minecraft:bell", `${luzSino} sob ${tipo(no(ABADIA.sino))}`);
      const cel = (x: number, y: number, z: number) => ({ x: b.x + Math.floor(x), y: b.y + Math.floor(y), z: b.z + Math.floor(z) });
      const emAr = (q: Vector3) => /:air$|luz_|carpet/.test(tipo(q));
      const feixes = ABADIA.feixes.flatMap((f) => Array.from({ length: 21 }, (_, k) => cel(f.x + f.dx * f.meio * (k / 10 - 1), f.y + f.dy * f.meio * (k / 10 - 1), f.z + f.dz * f.meio * (k / 10 - 1))));
      const petalas = ABADIA.reflexos.flatMap((r) => [cel(r.x, r.y, r.z), ...Array.from({ length: 16 }, (_, k) => {
        const a = ((k % 8) * Math.PI) / 4, q = k < 8 ? 0.35 : 0.62;
        return cel(r.x + Math.cos(a) * r.rx * q, r.y, r.z + Math.sin(a) * r.rz * q);
      })]);
      const tapados = [...feixes, ...petalas].filter((q) => !emAr(q));
      check("feixes e reflexo caem em ar", !tapados.length, `${tapados.length} ${tapados.slice(0, 4).map(tipo).join()}`);
      const semPiso = petalas.filter((q) => /:air$|water|luz_/.test(tipo({ ...q, y: q.y - 1 })));
      check("reflexo sobre o piso da nave e da ponte", ABADIA.reflexos.length === 2 && !semPiso.length, `${semPiso.length}/${petalas.length}`);
      check("uma partícula por peça, poucas peças", pecasDeLuz(c).length <= 8, String(pecasDeLuz(c).length));
      check("luz mais forte à noite e na chuva", forcaDaLuz(18000, false, 0) > 2 * forcaDaLuz(6000, false, 0) && forcaDaLuz(18000, true, 0) > forcaDaLuz(18000, false, 0));

      // ---- Mestre ----
      const mestres = () => dim.getEntities({ tags: [TAG_MESTRE + s.key] });
      cuidaMestre(dim, s);
      await wait(5);
      check("um Mestre, no lugar e com nome flutuante", mestres().length === 1 && mestres()[0].nameTag.includes("Mestre da Abadia"), mestres().map((e) => e.nameTag).join());

      // ---- guardas e arena ----
      const guardas = () => dim.getEntities({ tags: [TAG_GUARDA_ABADIA], location: c, maxDistance: 90 }).filter(living);
      check("guardas na capela", guardas().length === ABADIA.guardas.length && guardas().every((e) => naCaixa(c, ABADIA.capela, e.location, 1)), `${guardas().length}/${ABADIA.guardas.length}`);
      const g0 = guardas()[0];
      if (g0) {
        g0.teleport(no(ABADIA.altar));
        const voltou = prendeGuardas(dim, s);
        await wait(2);
        check("guarda que sai da capela volta", voltou >= 1 && naCaixa(c, ABADIA.capela, g0.location, 1), String(voltou));
      }
      const arena = celulas(ABADIA.arena);
      const ocupada = arena.filter((p) => !/:air$|water|luz_/.test(tipo(p)));
      const a = ABADIA.arena;
      check("arena do chefe livre", a.x1 - a.x0 >= 20 && a.z1 - a.z0 >= 20 && !ocupada.length, `${a.x1 - a.x0 + 1}x${a.z1 - a.z0 + 1}, ocupados ${ocupada.length} ${ocupada.slice(0, 4).map(tipo).join()}`);
      const fundo = celulas({ ...a, y1: a.y0 });
      const acima = celulas({ ...a, y0: a.y0 + 1, y1: a.y0 + 2 }).filter((p) => tipo(p) === "minecraft:water").length;
      check("só um bloco de água na arena", acima === 0 && g >= 62, `${acima} de água acima, lago em ${g}`);
      check("água na cintura onde se luta", fundo.every((p) => tipo(p) === "minecraft:water" && !PASSA.test(tipo({ ...p, y: p.y - 1 }))), `${fundo.filter((p) => tipo(p) !== "minecraft:water").length} secos`);

      // ---- zona de paz ----
      const paz1 = no(ABADIA.altar), dentro = no(ABADIA.chefe);
      const z = dim.spawnEntity("minecraft:zombie", paz1);
      const cultista = spawnMob(dim, "cultista_iniciado", paz1);
      const lobo = dim.spawnEntity("minecraft:zombie", dentro);
      await wait(10);
      check("nada de monstro na nave", !z.isValid && !cultista?.isValid, `zumbi ${z.isValid} cultista ${cultista?.isValid}`);
      check("na capela o monstro fica", lobo.isValid);
      if (lobo.isValid) lobo.remove();

      // ---- aulas ----
      const sala = no(ABADIA.mestre);
      const p = await cria("Coroinha", sala.x + 1.5, sala.y, sala.z - 1.5);
      const prepara = (q: Player) => {
        const d = getData(q);
        d.learned = [];
        d.equip = [];
        d.ensino = undefined;
        semRequisito.add(q.id);
        const inv = q.getComponent("minecraft:inventory")!.container!;
        inv.clearAll();
        for (let i = 0; i < 12; i++) inv.addItem(new ItemStack("fendas:pena_celeste", 64));
        q.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("fendas:selo_sagrado", 1));
        getRT(q).mp = maxMp(d);
        getRT(q).cd.clear();
      };
      prepara(p);
      const milagres = magiasDe("milagre");
      // regra antiga (chave desligada): todo milagre acima de 10 cai aqui, também as Sementes Travessas, que no jogo são só da Aroeira
      check("o Mestre lista os 13 milagres da regra antiga", milagres.length === 13 && E.linhasDoMestre(p, CASA_ABADIA).length === 13, `${milagres.length}`);
      const recusados = milagres.filter((id) => {
        const ok = comecaNaAbadia(p, s, id) === "ok";
        E.encerraAula(p, false);
        return !ok;
      });
      check("os 13 começam aula", !recusados.length, recusados.join());
      const lanca = async (id: string) => {
        getRT(p).mp = maxMp(getData(p));
        getRT(p).cd.delete(id);
        castSelected(p);
        await wait(noRitmo(conjuracaoDe(id).tempo, CAJADO.tempo) + 25);
      };
      prepara(p);
      const penas = countItem(p, "fendas:pena_celeste");
      check("aula cobra uma vez", comecaNaAbadia(p, s, "bencao_amparo") === "ok" && countItem(p, "fendas:pena_celeste") === penas - precoDaAula("bencao_amparo"));
      for (let i = 0; i < 3 && E.aulas.has(p.id); i++) await lanca("bencao_amparo");
      check("milagre de proteção: praticado e aprendido ali", getData(p).learned!.includes("bencao_amparo"), `acertos ${E.aulas.get(p.id)?.acertos}`);
      E.encerraAula(p, false);
      prepara(p);
      comecaNaAbadia(p, s, "dom_vida");
      await wait(20);
      const ferido = dim.getEntities({ tags: [TAG_FERIDO] })[0];
      const vida = () => ferido?.getComponent("minecraft:health")?.currentValue ?? 0;
      const antes = vida();
      check("Dom da Vida: há um peregrino ferido", !!ferido && antes < ferido.getComponent("minecraft:health")!.effectiveMax, String(antes));
      if (ferido) p.teleport(p.location, { facingLocation: { x: ferido.location.x, y: ferido.location.y + 1, z: ferido.location.z } });
      await lanca("dom_vida");
      check("Dom da Vida cura o peregrino", (ferido?.isValid ? vida() > antes : false) || getData(p).learned!.includes("dom_vida"), `${antes} -> ${ferido?.isValid ? vida() : "?"}`);
      E.encerraAula(p, false);
      prepara(p);
      comecaNaAbadia(p, s, "julgamento");
      await wait(5);
      check("milagre que fere: bonecos no claustro", dim.getEntities({ tags: [TAG_ALVO] }).length === 2, String(dim.getEntities({ tags: [TAG_ALVO] }).length));
      E.encerraAula(p, false);
      await wait(5);
      check("alvos somem com a aula", !dim.getEntities({ tags: [TAG_ALVO] }).length);

      // ---- poções ----
      prepara(p);
      const tinha = countItem(p, "fendas:pena_celeste");
      check("Mestre vende poção de cura", vendePocao(p, "fendas:pocao_cura_1") && countItem(p, "fendas:pocao_cura_1") === 1 && countItem(p, "fendas:pena_celeste") < tinha);
      check("e só as de cura", !vendePocao(p, "fendas:pocao_mana"));

      // ---- baú por jogador ----
      const q = await cria("Parceiro", sala.x + 2.5, sala.y, sala.z - 1.5);
      prepara(p);
      prepara(q);
      const cheia = guardas().length;
      check("baú trancado com guardas de pé", cheia > 0 && !abreBau(p, s) && countItem(p, "minecraft:diamond") === 0, `${cheia} guardas`);
      guardas()[0]?.remove();
      cuidaMestre(dim, s);
      check("guardas não voltam", guardas().length === cheia - 1, `${cheia} -> ${guardas().length}`);
      check("baú ainda trancado com os que restam", !abreBau(p, s));
      for (const e of guardas()) e.remove();
      const um = abreBau(p, s), dois = abreBau(p, s), outro = abreBau(q, s);
      check("baú: uma parte por jogador", um && !dois && outro && countItem(p, "minecraft:diamond") >= 3 && countItem(q, "minecraft:diamond") >= 3, `${um}/${dois}/${outro}`);

      check("Diário aponta a Abadia", rumores(p).includes(NOME_ABADIA), rumores(p).split("\n").filter((l) => l.includes(NOME_ABADIA)).join());
      // ---- chave ligada ----
      p.teleport(meio(pontoNoMundo(c, ABADIA.mestre)));
      await wait(10);
      await confereAbadiaLigada(p, { onde: "milagre", key: s.key, no: (a) => pontoNoMundo(c, a) }, 11, check);
      for (const e of dim.getEntities({ tags: [TAG_ABADIA], location: c, maxDistance: 100 })) e.remove();
    });
  } catch (e) {
    fails++;
    log("ERRO [simabadia]", String(e));
  }
  for (const p of gente) {
    try {
      semRequisito.delete(p.id);
      (p as unknown as { disconnect(): void }).disconnect();
    } catch {}
  }
  clearForceSites();
  CONQUISTA.ligada = chaveDoJogo;
  log(`===== SIM (abadia) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simabadia") void run();
});
