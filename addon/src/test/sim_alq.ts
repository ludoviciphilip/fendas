/** Casa alquímica e círculo druida no motor. A obra é erguida num terreno montado pelo teste (plano e em encosta):
 *  apoio, água parada, neve e folhas, morador (uma vez só, e volta), caminho a pé, lições no lugar, baús, loja e
 *  pedido, partículas no teto. scriptevent fendas:simalquimista e fendas:simdruida (SÓ no mundo de teste) */
import { BlockVolume, Dimension, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { CONQUISTA, porDestino } from "../build/fontes";
import { getData } from "../core/data";
import { living, log } from "../core/util";
import { temporariosTeste } from "../magia/temporarios";
import { LOJAS_DE_ENSINO, MORADORES, falaComMorador, lugarDaLicao, noLugar } from "../quests/alquimia";
import { PENA, compra } from "../quests/bruxas";
import { chainState } from "../quests/chains";
import { pedeAula } from "../quests/ensino";
import { desistir, missaoDe } from "../quests/etapas";
import { withArea } from "../realm/arquipelago";
import { countItem, rumores } from "../ui/menu";
import { IdLugar, LUGARES_DE_ENSINO, Sitio, TAG_MORADOR, abreBau, bausDe, cenaDe, cuidaMorador, dentroDe, expulsa, meio, pontoNoMundo, prontos, sitioEm } from "../world/alq";
import { TETO, efeitos } from "../world/alq_luz";
import { clearForceSites, forceGenerateStructure } from "../world/placement";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const PASSA = /:air$|snow_layer|water|luz_|carpet|_door|short_grass|fern|deadbush|hanging_roots|waterlily|candle|_mushroom$|orchid|allium|fungus|_roots$|petals|leaf_litter|brewing_stand|flower_pot|amethyst_cluster/;
const NAO_PISA = /_fence$|_wall$|_bars$/;
/** altura do chão dos terrenos montados pelo teste, bem acima do relevo natural */
const ALTO = 150;
const MEIO_LADO = 42;

type Check = (n: string, ok: boolean, x?: string) => void;

/** enche um volume em pedaços que o motor aceita */
async function enche(dim: Dimension, a: Vector3, b: Vector3, tipo: string) {
  for (let x = a.x; x <= b.x; x += 16) {
    dim.fillBlocks(new BlockVolume({ x, y: a.y, z: a.z }, { x: Math.min(b.x, x + 15), y: b.y, z: b.z }), tipo);
    await wait(1);
  }
}
/** um tabuleiro de terra: plano, ou subindo um bloco a cada quatro (encosta) */
async function terrenoDeTeste(dim: Dimension, c: { x: number; z: number }, encosta: boolean) {
  for (let dx = -MEIO_LADO; dx <= MEIO_LADO; dx += 4) {
    const y = ALTO + (encosta ? Math.floor(dx / 8) : 0);
    await enche(dim, { x: c.x + dx, y: y - 2, z: c.z - MEIO_LADO }, { x: c.x + dx + 3, y: y - 1, z: c.z + MEIO_LADO }, "minecraft:dirt");
    await enche(dim, { x: c.x + dx, y, z: c.z - MEIO_LADO }, { x: c.x + dx + 3, y, z: c.z + MEIO_LADO }, "minecraft:grass_block");
  }
}

/** células alcançadas a pé da chegada (degrau 1, queda até 3, 2 blocos de folga) */
async function andar(dim: Dimension, ini: Vector3, c: Vector3): Promise<Set<string>> {
  const tipo = (x: number, y: number, z: number) => dim.getBlock({ x, y, z })?.typeId ?? "?";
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
      const x = p.x + dx,
        z = p.z + dz;
      if (Math.abs(x - c.x) > 30 || Math.abs(z - c.z) > 30) continue;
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
    if (++i % 100 === 0) await wait(1);
  }
  return alc;
}

/** o que há na célula e embaixo dela, luz, bioma e a luz invisível mais próxima: para saber por que uma neve sumiu */
function retratoDaNeve(dim: Dimension, p: Vector3): string {
  try {
    const nome = (y: number) => dim.getBlock({ x: p.x, y: p.y + y, z: p.z })?.typeId.replace("minecraft:", "");
    return `${nome(0)} sobre ${nome(-1)}, luz ${dim.getLightLevel(p)}, céu ${dim.getSkyLightLevel(p)}, bioma ${dim.getBiome(p).id}`;
  } catch (e) {
    return `sem leitura: ${e}`;
  }
}
/** água (parada e caindo), neve e folhas dentro da obra */
async function conta(dim: Dimension, s: Sitio) {
  const P = s.lugar.planta;
  const o = pontoNoMundo(s.center, { dx: 0, dy: 0, dz: 0 });
  const n = { agua: 0, neve: 0, blocosDeNeve: 0, folhas: 0, ondeNeve: new Map<string, string>() };
  let i = 0;
  for (let x = P.x0 - 4; x < P.x0 + P.tamanho[0] + 4; x++)
    for (let z = P.z0 - 4; z < P.z0 + P.tamanho[2] + 4; z++) {
      for (let y = -P.fundo - 1; y < P.tamanho[1] - P.fundo; y++) {
        const t = dim.getBlock({ x: o.x + x, y: o.y + y, z: o.z + z })?.typeId ?? "";
        if (t.endsWith("water")) n.agua++;
        else if (t === "minecraft:snow_layer" || t === "minecraft:white_carpet") {
          n.neve++;
          n.ondeNeve.set(`${x},${y},${z}`, retratoDaNeve(dim, { x: o.x + x, y: o.y + y, z: o.z + z }));
        }
        else if (t === "minecraft:snow") n.blocosDeNeve++;
        else if (t.endsWith("leaves") || t.endsWith("leaves_flowered")) n.folhas++;
      }
      if (++i % 40 === 0) await wait(1);
    }
  return n;
}

async function terreno(dim: Dimension, id: IdLugar, encosta: boolean, k: number, check: Check): Promise<Sitio | undefined> {
  const lugar = LUGARES_DE_ENSINO[id];
  const nome = encosta ? "encosta" : "plano";
  const c = { x: TEST_ZONE_X + 31000 + k * 400 + (id === "alquimista" ? 0 : 1200), z: TEST_ZONE_Z + 21000 };
  let s: Sitio | undefined;
  await withArea(dim, `simens_${id}${k}`, { x: c.x - 48, y: ALTO - 30, z: c.z - 48 }, { x: c.x + 48, y: ALTO + 60, z: c.z + 48 }, async () => {
    await terrenoDeTeste(dim, c, encosta);
    const t0 = system.currentTick;
    const centro = await forceGenerateStructure(lugar.tipo, { x: c.x, y: ALTO, z: c.z });
    check(`${nome}: gerou`, !!centro, centro ? `${centro.x},${centro.y},${centro.z} em ${((system.currentTick - t0) / 20).toFixed(1)} s` : "");
    if (!centro) return;
    s = sitioEm(lugar, centro);
    const P = lugar.planta;
    const o = pontoNoMundo(centro, { dx: 0, dy: 0, dz: 0 });
    const antes = await conta(dim, s);
    // apoio: nenhuma coluna da obra fica sobre o vazio
    let soltas = 0;
    P.base.forEach((linha, z) => {
      for (let x = 0; x < linha.length; x++) {
        if (linha[x] !== "#") continue;
        const b = dim.getBlock({ x: o.x + P.x0 + x, y: o.y - P.fundo - 1, z: o.z + P.z0 + z });
        if (!b || b.isAir || b.isLiquid) soltas++;
      }
    });
    check(`${nome}: preenchido por baixo`, !soltas, String(soltas));
    await wait(300);
    const depois = await conta(dim, s);
    check(`${nome}: a água fica parada`, depois.agua === antes.agua && antes.agua > 0, `${antes.agua} -> ${depois.agua}`);
    check(`${nome}: folhas ficam`, depois.folhas === antes.folhas && antes.folhas > (id === "circulo_druida" ? 100 : 20), `${antes.folhas} -> ${depois.folhas}`);
    for (const [k, era] of antes.ondeNeve)
      if (!depois.ondeNeve.has(k)) {
        const [x, y, z] = k.split(",").map(Number);
        const p = { x: o.x + x, y: o.y + y, z: o.z + z };
        const perto = dim.getEntities({ location: p, maxDistance: 4 }).map((e) => e.typeId.replace("minecraft:", ""));
        log(`[simdruida] ${nome}: neve sumiu em ${k}: era ${era}; agora ${retratoDaNeve(dim, p)}; perto: ${perto.join() || "ninguém"}`);
      }
    if (id === "circulo_druida")
      check(`${nome}: a neve do inverno não derrete`, depois.neve === antes.neve && depois.blocosDeNeve === antes.blocosDeNeve && antes.neve > 20, `fina ${antes.neve} -> ${depois.neve}, blocos ${antes.blocosDeNeve} -> ${depois.blocosDeNeve}`);
    // caminho a pé
    const alc = await andar(dim, pontoNoMundo(centro, lugar.entrada), o);
    const chega = (q: Vector3) => [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]].some(([a, b]) => [0, -1, 1].some((h) => alc.has(`${q.x + a},${q.y + h},${q.z + b}`)));
    const alvos: [string, Vector3][] = [["porta", pontoNoMundo(centro, lugar.porta)], ["morador", pontoNoMundo(centro, lugar.posto)], ...bausDe(s).map((b, i) => [`baú ${i + 1}`, b] as [string, Vector3])];
    const falta = alvos.filter(([, q]) => !chega(q)).map(([n]) => n);
    check(`${nome}: caminho a pé até a porta, o morador e os baús`, !falta.length, `${falta.join()} (${alc.size} células)`);
    check(`${nome}: baús no lugar`, bausDe(s).every((b) => dim.getBlock(b)?.typeId === "minecraft:chest"));
  });
  return s;
}

async function joga(dim: Dimension, s: Sitio, check: Check, cria: (nome: string, at: Vector3) => Promise<Player>) {
  const l = s.lugar;
  const no = (q: { dx: number; dy: number; dz: number }) => pontoNoMundo(s.center, q);
  const c = s.center;
  await withArea(dim, `simens_joga`, { x: c.x - 40, y: c.y - 16, z: c.z - 40 }, { x: c.x + 40, y: c.y + 40, z: c.z + 40 }, async () => {
    // o registro em memória pode ter sido lido antes de a obra ficar pronta
    prontos(true);
    // ---- morador: nasce uma vez, não some, volta depois de reiniciar ----
    const todos = () => dim.getEntities({ type: l.entidade, location: c, maxDistance: 60 }).filter(living);
    cuidaMorador(dim, s);
    await wait(10);
    const e = cuidaMorador(dim, s);
    check("um morador, no lugar e com nome", todos().length === 1 && !!e && e.nameTag.includes(l.morador), `${todos().length} ${e?.nameTag}`);
    e?.remove();
    await wait(5);
    cuidaMorador(dim, s);
    await wait(5);
    cuidaMorador(dim, s);
    check("se sumir, volta um só", todos().length === 1, String(todos().length));
    const volta = todos()[0];
    if (volta) {
      volta.applyDamage(100);
      await wait(5);
      check("não morre", volta.isValid);
    }

    const posto = meio(no(l.posto));
    const p = await cria("Muda", meio(no(l.entrada)));
    // ---- lugar pacífico ----
    const nasce = dim.spawnEntity("minecraft:zombie", posto);
    await wait(10);
    check("nada de monstro nasce dentro", !nasce.isValid);
    const fora = dim.spawnEntity("minecraft:zombie", meio(no(l.entrada)));
    await wait(5);
    if (fora.isValid) {
      fora.teleport(posto);
      expulsa(dim, s);
      await wait(2);
      check("quem entra volta para fora, sem morrer", fora.isValid && !dentroDe(s, fora.location));
      if (fora.isValid) fora.remove();
    }

    // ---- lições montadas no lugar ----
    const d = getData(p);
    for (const k of Object.keys(d.attr)) (d.attr as Record<string, number>)[k] = 60;
    d.learned = [];
    delete d.conquistas;
    const chave = CONQUISTA.ligada;
    CONQUISTA.ligada = true;
    const onde = lugarDaLicao(s);
    const licoes = porDestino(l.id);
    check("há lições aqui", licoes.length >= 3, String(licoes.length));
    for (const [i, lic] of licoes.entries()) {
      // o nome da lição não vai para o registro
      p.teleport(meio(no(l.entrada)));
      await wait(10);
      const r = pedeAula(p, lic, onde);
      const t = missaoDe(p);
      const proprio = noLugar(s, lic)?.quadro;
      const q = t?.m.q ?? t?.m.cena;
      check(`lição ${i + 1}: monta`, r === "ok" && !!t, r);
      if (proprio) check(`lição ${i + 1}: no lugar de verdade`, !!q && q.base.x === proprio.base.x && q.base.y === proprio.base.y && q.base.z === proprio.base.z, JSON.stringify(q?.base));
      await wait(20);
      check(`lição ${i + 1}: continua de pé`, !!missaoDe(p));
      desistir(p);
      await wait(10);
      check(`lição ${i + 1}: desfaz tudo`, !temporariosTeste.cenario.size && !dim.getEntities({ tags: ["fendas_missao"] }).length, `${temporariosTeste.cenario.size}`);
    }

    // ---- conversa, loja, pedido ----
    const inv = p.getComponent("minecraft:inventory")!.container!;
    for (const liga of [false, true]) {
      CONQUISTA.ligada = liga;
      let botoes: string[] = [];
      await falaComMorador(p, s, async (_f, r) => ((botoes = r), -1));
      check(`conversa com a chave ${liga ? "ligada oferece a lição" : "desligada não oferece"}`, botoes.includes(MORADORES[l.id].voz.botao) === liga && botoes.includes("Ver o que você tem"), botoes.join(" / "));
    }
    CONQUISTA.ligada = chave;
    const artigos = LOJAS_DE_ENSINO[l.id]();
    const ruins = artigos.filter((a) => {
      try {
        return !a.entrega();
      } catch {
        return true;
      }
    });
    check("tudo o que se vende existe, e nada é magia", artigos.length >= 5 && !ruins.length && artigos.every((a) => !a.ficha.startsWith("skill:")), `${artigos.length}; faltam ${ruins.map((a) => a.nome).join()}`);
    inv.clearAll();
    check("sem penas não vende", !!compra(p, undefined, artigos[0]));
    inv.addItem(new ItemStack(PENA, 20));
    check("vende por penas", !compra(p, undefined, artigos[0]) && countItem(p, artigos[0].ficha) === 1 && countItem(p, PENA) === 20 - artigos[0].penas!);
    inv.clearAll();
    const m = MORADORES[l.id];
    let n = 0;
    await falaComMorador(p, s, async () => [1, 0, -1][n++] ?? -1);
    check("pedido aceito na conversa", !!chainState(p, m.id));
    inv.addItem(new ItemStack(m.item, m.need));
    n = 0;
    await falaComMorador(p, s, async () => [1, -1][n++] ?? -1);
    check("entrega conclui e paga", !!chainState(p, m.id)?.done && countItem(p, PENA) === 8, String(countItem(p, PENA)));

    // ---- baús ----
    const amigo = await cria("Broto", meio(no(l.entrada)));
    for (const [i] of bausDe(s).entries()) {
      inv.clearAll();
      check(`baú ${i + 1}: dá a parte de quem abre`, abreBau(p, s, i) && countItem(p, PENA) >= 5);
      check(`baú ${i + 1}: uma vez só`, !abreBau(p, s, i));
      check(`baú ${i + 1}: o outro também leva`, abreBau(amigo, s, i));
    }

    // ---- ar ----
    p.teleport(meio(no(l.entrada)));
    await wait(10);
    let soma = 0;
    for (const hora of [6000, 18000]) {
      world.setTimeOfDay(hora);
      await wait(2);
      soma = 0;
      for (let v = 1; v <= 60; v++) soma += efeitos(p, c, cenaDe(s), v);
      check(`partículas vivas dentro do teto (${hora === 6000 ? "dia" : "noite"})`, soma / 30 <= TETO && soma > 0, `${(soma / 30).toFixed(1)} de ${TETO}`);
    }
    world.setTimeOfDay(6000);
    check("o Diário aponta o lugar", rumores(p).includes(l.nome));
    for (const x of dim.getEntities({ tags: [TAG_MORADOR], location: c, maxDistance: 60 })) x.remove();
  });
}

async function run(id: IdLugar, rotulo: string) {
  let fails = 0;
  const check: Check = (n, ok, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", `[sim${rotulo}]`, n, x ? "— " + x : ""));
  log(`----- sim ${rotulo} -----`);
  const dim = world.getDimension("overworld");
  const gente: Player[] = [];
  const cria = async (nome: string, at: Vector3) => {
    const p = spawnSimulatedPlayer({ dimension: dim, ...at }, nome + ((system.currentTick + gente.length) % 1000), GameMode.Creative) as unknown as Player;
    gente.push(p);
    await wait(30);
    return p;
  };
  try {
    await terreno(dim, id, true, 1, check);
    const s = await terreno(dim, id, false, 0, check);
    if (s) await joga(dim, s, check, cria);
  } catch (e) {
    fails++;
    log(`ERRO [sim${rotulo}]`, String(e), (e as Error).stack ?? "");
  } finally {
    for (const p of gente) {
      try {
        desistir(p);
        (p as unknown as { disconnect(): void }).disconnect();
      } catch {}
    }
    clearForceSites();
  }
  log(`===== SIM (${rotulo}) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simalquimista") void run("alquimista", "alquimista");
  if (ev.id === "fendas:simdruida") void run("circulo_druida", "druida");
});
