/** O salão do chefe das masmorras: medidas, miolo, chão, entrada única, caminho, luz, chefe e ampliação da sala antiga.
 *  scriptevent fendas:simarenas (SÓ no mundo de teste) */
import { BlockVolume, Dimension, GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { worldGet } from "../core/data";
import { living, log, rng } from "../core/util";
import { ARRASTA, noDisco } from "../boss/zefira";
import { TRONO, awaitJob, withArea } from "../realm/arquipelago";
import { CAPA, CELL, H, MEIO, PAREDE, SALAO_RAIO, TEMAS_SALAO, arenaDe, montaAndar, planejaSalao, portaDe, volumes, type Salao } from "../world/arenas";
import {
  THEMES, bossSiteOf, buildDRoom, buildDungeon, clearStaleSitesNear, limitesDaArena, marcaSalao, plantas, portaDaArena, registraSalaAntiga,
} from "../world/dungeons";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
const PASSA = /:air$|candle|^minecraft:vine$|carpet|hanging_roots|pressure_plate|snow_layer|:web$/;
const LUZ: Record<string, number> = { "minecraft:sea_lantern": 15, "minecraft:shroomlight": 15, "minecraft:ochre_froglight": 15, "minecraft:verdant_froglight": 15 };
const VIZ = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
const igual = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);

let fails = 0;
function check(n: string, ok: boolean, x = "") {
  if (!ok) fails++;
  log(ok ? "OK  " : "FALHA", "[simarenas]", n, x ? "— " + x : "");
}
const id = (d: Dimension, x: number, y: number, z: number) => d.getBlock({ x, y, z })?.typeId ?? "?";
const passa = (d: Dimension, x: number, y: number, z: number) => PASSA.test(id(d, x, y, z));

/** planta pura, muitas sementes: o salão e o corredor nunca entram numa sala */
function checaPlantas() {
  let cortes = 0, longe = 0;
  for (let s = 0; s < 400; s++) {
    const R = rng(s * 7919 + 13);
    const { salas, fim } = montaAndar(R, true);
    const S = planejaSalao(salas, fim, { x: -4, z: -4 }, 40, { x: 0, z: 0 }, R);
    const [hall, corr] = volumes(S, TEMAS_SALAO.dungeon_cripta_afundada);
    for (const r of salas) {
      const x = -4 + r.i * CELL, z = -4 + r.j * CELL;
      const toca = ([a, b]: [Vector3, Vector3], m: number) =>
        Math.max(a.x, b.x) >= x + m && Math.min(a.x, b.x) <= x + CELL - m && Math.max(a.z, b.z) >= z + m && Math.min(a.z, b.z) <= z + CELL - m;
      if (toca(hall, 0) || toca(corr, 1)) cortes++;
    }
    longe = Math.max(longe, Math.abs(S.cx), Math.abs(S.cz));
  }
  check("400 plantas: nenhuma sala cortada", cortes === 0, `cortes ${cortes}, salão até ${longe} do 1º poço`);
}

/** abre-se para fora o bloco da parede que não tem nada maciço atrás (os nichos têm) */
function entradas(d: Dimension, S: Salao, altura: number): Vector3[] {
  const out: Vector3[] = [];
  for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]])
    for (let k = -MEIO; k <= MEIO; k++)
      for (let h = 1; h <= altura; h++) {
        const x = S.cx + a * PAREDE + Math.abs(b) * k, z = S.cz + b * PAREDE + Math.abs(a) * k;
        if (passa(d, x, S.y + h, z) && passa(d, x + a, S.y + h, z + b)) out.push({ x, y: S.y + h, z });
      }
  return out;
}

function checaSalao(d: Dimension, nome: string, siteId: string, S: Salao, altura: number) {
  let obst = 0, buraco = 0, parede = 0, teto = 0;
  for (let u = -MEIO; u <= MEIO; u++)
    for (let v = -MEIO; v <= MEIO; v++) {
      const x = S.cx + u, z = S.cz + v;
      if (passa(d, x, S.y, z) || /water|lava|powder/.test(id(d, x, S.y, z))) buraco++;
      if (PASSA.test(id(d, x, S.y + altura + 1, z))) teto++;
      if (Math.hypot(u, v) <= MEIO - 1) for (let h = 1; h <= altura; h++) if (id(d, x, S.y + h, z) !== "minecraft:air") obst++;
    }
  for (let k = -CAPA; k <= CAPA; k++)
    for (let h = 1; h <= altura; h++)
      for (const [x, z] of [[S.cx + k, S.cz - CAPA], [S.cx + k, S.cz + CAPA], [S.cx - CAPA, S.cz + k], [S.cx + CAPA, S.cz + k]]) {
        const corredor = Math.abs((x - S.cx) * S.dz) + Math.abs((z - S.cz) * S.dx) <= 1 && (x - S.cx) * S.dx + (z - S.cz) * S.dz < 0 && h <= 4;
        if (!corredor && (passa(d, x, S.y + h, z) || /water|lava/.test(id(d, x, S.y + h, z)))) parede++;
      }
  check(`${nome}: ${2 * MEIO + 1}×${2 * MEIO + 1}, teto a ${altura}, casca fechada`, !teto && !parede, `furos no teto ${teto}, na casca ${parede}`);
  check(`${nome}: miolo livre num raio de ${MEIO - 1}`, obst === 0, String(obst));
  check(`${nome}: chão contínuo`, buraco === 0, String(buraco));
  const alto = maisAlto(d, S, altura);
  check(`${nome}: pulando não se passa de 2 blocos do chão`, alto.h <= 2, `${alto.h} em ${alto.onde}`);
  let lado = 0;
  const q = new Map<string, number>();
  for (let u = -MEIO; u <= MEIO; u++)
    for (let v = -MEIO; v <= MEIO; v++) {
      const x = S.cx + u, z = S.cz + v;
      if (!passa(d, x, S.y + 1, z) && !id(d, x, S.y + 1, z).endsWith("_slab")) continue;
      const n = 1 + Math.min(q.get(`${u - 1},${v}`) ?? 0, q.get(`${u},${v - 1}`) ?? 0, q.get(`${u - 1},${v - 1}`) ?? 0);
      q.set(`${u},${v}`, n);
      lado = Math.max(lado, n);
    }
  check(`${nome}: quadrado de 21 ou mais sem nada acima de meia laje`, lado >= 21, `${lado}`);

  const porta = portaDaArena(siteId), abertas = entradas(d, S, altura);
  const bate = !!porta && abertas.length === 12 && abertas.every((p) =>
    p.x >= porta.min.x && p.x <= porta.max.x && p.y >= porta.min.y && p.y <= porta.max.y && p.z >= porta.min.z && p.z <= porta.max.z);
  check(`${nome}: uma entrada só (3 × 4) e é a salva`, bate && igual(porta, portaDe(S)), `${abertas.length} blocos abertos, porta ${JSON.stringify(porta)}`);
  const lim = limitesDaArena(siteId);
  check(`${nome}: limites salvos`, igual(lim, { min: { x: S.cx - MEIO, y: S.y + 1, z: S.cz - MEIO }, max: { x: S.cx + MEIO, y: S.y + altura, z: S.cz + MEIO } }), JSON.stringify(lim));

  // luz de bloco por inundação (a API estável não informa o nível)
  const luz = new Map<string, number>(), fila: [number, number, number, number][] = [];
  for (let x = S.cx - MEIO - 1; x <= S.cx + MEIO + 1; x++)
    for (let z = S.cz - MEIO - 1; z <= S.cz + MEIO + 1; z++)
      for (let y = S.y; y <= S.y + altura + 1; y++) {
        const b = d.getBlock({ x, y, z });
        if (!b) continue;
        const l = LUZ[b.typeId] ?? (b.typeId.endsWith("candle") ? 3 * (Number(b.permutation.getAllStates().candles) + 1) : 0);
        if (l) luz.set(`${x},${y},${z}`, l), fila.push([x, y, z, l]);
      }
  for (let i = 0; i < fila.length; i++) {
    const [x, y, z, l] = fila[i];
    for (const [a, b, c] of VIZ) {
      const p = { x: x + a, y: y + b, z: z + c }, k = `${p.x},${p.y},${p.z}`;
      if (Math.abs(p.x - S.cx) > MEIO || Math.abs(p.z - S.cz) > MEIO || p.y <= S.y || p.y > S.y + altura || l - 1 <= (luz.get(k) ?? 0)) continue;
      const t = id(d, p.x, p.y, p.z);
      if (!PASSA.test(t) && !t.endsWith("slab")) continue;
      luz.set(k, l - 1);
      fila.push([p.x, p.y, p.z, l - 1]);
    }
  }
  let min = 15;
  for (let u = -MEIO; u <= MEIO; u++)
    for (let v = -MEIO; v <= MEIO; v++) if (passa(d, S.cx + u, S.y + 1, S.cz + v)) min = Math.min(min, luz.get(`${S.cx + u},${S.y + 1},${S.cz + v}`) ?? 0);
  check(`${nome}: luz mínima no chão`, min >= 7, String(min));
}

/** o lugar mais alto a que se chega só pulando (1,25) a partir do chão do salão, e onde fica */
function maisAlto(d: Dimension, S: Salao, altura: number): { h: number; onde: string } {
  const topo = (x: number, y: number, z: number) => {
    const t = id(d, x, y, z);
    return PASSA.test(t) ? 0 : t.endsWith("_slab") ? 0.5 : 1;
  };
  const apoios = new Map<string, number[]>();
  for (let u = -MEIO; u <= MEIO; u++)
    for (let v = -MEIO; v <= MEIO; v++) {
      const lista: number[] = [];
      for (let y = S.y; y <= S.y + altura; y++) {
        const h = topo(S.cx + u, y, S.cz + v);
        if (h && !topo(S.cx + u, y + 1, S.cz + v) && !topo(S.cx + u, y + 2, S.cz + v)) lista.push(y - S.y - 1 + h);
      }
      apoios.set(`${u},${v}`, lista);
    }
  const fila: [number, number, number][] = [], visto = new Set<string>();
  const entra = (u: number, v: number, h: number) => {
    const k = `${u},${v},${h}`;
    if (!visto.has(k)) visto.add(k), fila.push([u, v, h]);
  };
  for (const [k, l] of apoios) if (l.includes(0)) entra(...(k.split(",").map(Number) as [number, number]), 0);
  let max = 0, onde = "";
  for (let i = 0; i < fila.length; i++) {
    const [u, v, h] = fila[i];
    if (h > max) (max = h), (onde = `u ${u} v ${v}`);
    for (let a = -1; a <= 1; a++)
      for (let b = -1; b <= 1; b++) for (const t of apoios.get(`${u + a},${v + b}`) ?? []) if (t - h <= 1.25) entra(u + a, v + b, t);
  }
  return { h: max, onde };
}

/** a pé e sem pular, no mesmo nível */
function caminho(d: Dimension, ini: Vector3, alvo: Vector3): boolean {
  const y = Math.floor(ini.y);
  const fila: [number, number][] = [[Math.floor(ini.x), Math.floor(ini.z)]];
  const visto = new Set([fila[0].join()]);
  for (let i = 0; i < fila.length && i < 20000; i++) {
    const [x, z] = fila[i];
    if (x === Math.floor(alvo.x) && z === Math.floor(alvo.z)) return true;
    for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const p: [number, number] = [x + a, z + b];
      if (visto.has(p.join()) || Math.abs(p[0] - ini.x) > 90 || Math.abs(p[1] - ini.z) > 90) continue;
      visto.add(p.join());
      if (passa(d, p[0], y, p[1]) && passa(d, p[0], y + 1, p[1]) && !passa(d, p[0], y - 1, p[1])) fila.push(p);
    }
  }
  return false;
}

const chefes = (d: Dimension, at: Vector3) => d.getEntities({ location: at, maxDistance: 40 }).filter((e) => living(e) && e.getTags().some((t) => t.startsWith("bossof_")));
function boneco(d: Dimension, at: Vector3): Player {
  const p = spawnSimulatedPlayer({ dimension: d, ...at }, "Arena" + (system.currentTick % 10000), GameMode.Creative);
  return p as unknown as Player;
}
const sai = (p: Player) => (p as unknown as { disconnect(): void }).disconnect();

async function novas(d: Dimension) {
  let k = 0;
  for (const T of THEMES) {
    const arte = T.id.slice("dungeon_".length), altura = TEMAS_SALAO[T.id].altura;
    for (let semente = 0; semente < 3; semente++) {
      const c = { x: TEST_ZONE_X + 12000.5 + k++ * 260, y: 100, z: TEST_ZONE_Z + 7000.5 };
      const siteId = `${T.id}:sim${semente},0`, nome = `${arte}#${semente}`;
      await withArea(d, "simarenas", { x: c.x - 90, y: 40, z: c.z - 90 }, { x: c.x + 90, y: 130, z: c.z + 90 }, async () => {
        await wait(20);
        await awaitJob(buildDungeon(d, c, siteId, T));
        const P = plantas.get(siteId), site = bossSiteOf(siteId);
        if (!P?.salao || !site) return check(`${nome}: salão construído`, false);
        const S = P.salao;
        check(`${nome}: arena registrada no centro`, igual(site.arena, arenaDe(S)) && site.radius === SALAO_RAIO && marcaSalao(siteId)?.estado === "feito", `${JSON.stringify(site.arena)} raio ${site.radius}`);
        check(`${nome}: abaixo da superfície`, S.y + altura + 2 < c.y - 7, `teto ${S.y + altura + 2}, chão de cima ${c.y - 1}`);
        checaSalao(d, nome, siteId, S, altura);
        check(`${nome}: andável da chegada ao centro`, caminho(d, P.chegada, site.arena));
        let cortadas = 0;
        const [hall] = volumes(S, TEMAS_SALAO[T.id]);
        for (const r of P.salas) {
          const dentro = Math.max(hall[0].x, r.x) <= Math.min(hall[1].x, r.x + CELL) && Math.max(hall[0].z, r.z) <= Math.min(hall[1].z, r.z + CELL) && Math.max(hall[0].y, r.y) <= Math.min(hall[1].y, r.y + H);
          const quinas = [[0, 0], [CELL, 0], [0, CELL], [CELL, CELL]].every(([a, b]) => !passa(d, r.x + a, r.y + 2, r.z + b));
          if (dentro || !quinas) cortadas++;
        }
        check(`${nome}: nenhuma outra sala cortada`, cortadas === 0, `${cortadas} de ${P.salas.length}`);
        if (semente) return;
        // chefe: nada do lado de fora, nasce no centro ao entrar
        const em = (n: number) => ({ x: site.arena.x - S.dx * n, y: site.arena.y, z: site.arena.z - S.dz * n });
        const p = boneco(d, em(PAREDE + 2));
        await wait(100);
        check(`${nome}: do lado de fora o chefe não nasce`, !chefes(d, site.arena).length);
        p.teleport(em(MEIO), { dimension: d });
        let e = chefes(d, site.arena)[0];
        for (let t = 0; t < 40 && !e; t++) (await wait(5), (e = chefes(d, site.arena)[0]));
        const longe = e ? Math.hypot(e.location.x - site.arena.x, e.location.z - site.arena.z) : -1;
        check(`${nome}: ao entrar o chefe nasce no centro`, !!e && longe < 3, longe.toFixed(1));
        sai(p);
        for (const b of chefes(d, site.arena)) b.remove();
      });
      clearStaleSitesNear(c, 120);
    }
  }
}

/** sala antiga (8 × 8) no meio da pedra, com uma sala em cima e um baú ao lado; `cercada` = tábuas em volta */
async function antiga(d: Dimension, k: number, cercada: boolean) {
  const T = THEMES[k % THEMES.length], nome = `antiga ${cercada ? "cercada" : "livre"}`;
  const c = { x: TEST_ZONE_X + 12000 + k * 300, y: 30, z: TEST_ZONE_Z + 8000 };
  const siteId = `${T.id}:velha${Date.now().toString(36)},${k}`;
  await withArea(d, "simarenas_v", { x: c.x - 70, y: 20, z: c.z - 70 }, { x: c.x + 70, y: 60, z: c.z + 70 }, async () => {
    await wait(20);
    for (let y = c.y - 2; y <= c.y + 16; y++)
      for (let x = c.x - 64; x <= c.x + 64; x += 43) d.fillBlocks(new BlockVolume({ x, y, z: c.z - 64 }, { x: Math.min(x + 42, c.x + 64), y, z: c.z + 64 }), "minecraft:stone");
    const origem = { x: c.x, y: 0, z: c.z };
    const R = rng(7);
    await awaitJob(buildDRoom(d, origem, c.y, { i: 0, j: 0, type: "arena", doors: new Set(["W"]) }, T, R, [], 1, c));
    await awaitJob(buildDRoom(d, origem, c.y, { i: -1, j: 0, type: "tesouro", doors: new Set(["E"]) }, T, R, [], 1, c));
    await awaitJob(buildDRoom(d, origem, c.y + H + 2, { i: 0, j: 0, type: "combate", doors: new Set() }, T, R, [], 0, c));
    const bau = { x: c.x - CELL + 4, y: c.y, z: c.z + 4 };
    const itens = () => d.getBlock(bau)?.getComponent("minecraft:inventory")?.container;
    const antes = itens() ? itens()!.size - itens()!.emptySlotsCount : -1;
    const tabuas = () => [...d.getBlocks(new BlockVolume({ x: c.x - 2, y: c.y + 1, z: c.z - 2 }, { x: c.x + 11, y: c.y + 4, z: c.z + 11 }), { includeTypes: ["minecraft:oak_planks"] }, true).getBlockLocationIterator()].length;
    if (cercada) {
      for (const [a, b] of [[[-2, -2], [11, -2]], [[-2, 11], [11, 11]], [[-2, -2], [-2, 11]], [[11, -2], [11, 11]]])
        d.fillBlocks(new BlockVolume({ x: c.x + a[0], y: c.y + 1, z: c.z + a[1] }, { x: c.x + b[0], y: c.y + 4, z: c.z + b[1] }), "minecraft:oak_planks");
    }
    const n0 = tabuas();
    const arena = { x: c.x + 4.5, y: c.y + 1, z: c.z + 4.5 };
    const p = boneco(d, { x: c.x - 3.5, y: c.y + 1, z: c.z + 4.5 }); // na sala do baú, a 8 blocos
    registraSalaAntiga(siteId, T, arena);
    for (let t = 0; t < 120 && !["feito", "recusado"].includes(marcaSalao(siteId)?.estado ?? ""); t++) await wait(10);
    await wait(10);
    const m = marcaSalao(siteId), site = bossSiteOf(siteId);
    check(`${nome}: baú intacto`, antes > 0 && !!itens() && itens()!.size - itens()!.emptySlotsCount === antes, String(antes));
    if (cercada) {
      check(`${nome}: recusada, arena e construção intactas`, m?.estado === "recusado" && igual(site?.arena, arena) && site?.radius === 6 && tabuas() === n0 && !portaDaArena(siteId), `${m?.estado} ${m?.motivo ?? ""}`);
    } else {
      const S = m?.salao;
      check(`${nome}: ampliada uma vez`, m?.estado === "feito" && !!S && igual(site?.arena, arenaDe(S)) && site?.radius === SALAO_RAIO && igual(worldGet("dungeon_arena:" + siteId, undefined), site?.arena), `${m?.estado} ${m?.motivo ?? ""}`);
      if (S) {
        checaSalao(d, nome, siteId, S, TEMAS_SALAO[T.id].altura);
        check(`${nome}: andável da sala do baú ao centro`, caminho(d, { x: c.x - 4, y: c.y + 1, z: c.z + 4 }, arenaDe(S)));
        check(`${nome}: sala de cima intacta`, !passa(d, c.x + 4, c.y + H + 2, c.z + 4) && !passa(d, c.x, c.y + H + 4, c.z));
      }
    }
    sai(p);
  });
  clearStaleSitesNear({ x: c.x, y: c.y, z: c.z }, 120);
}

/** Zéfira: nenhum empurrão termina fora do disco; no meio dele nada muda */
function checaEmpurrao() {
  let fora = 0, pior = 0;
  for (let r = 0; r <= 21.5; r += 0.5)
    for (let a = 0; a < 16; a++)
      for (let d = 0; d < 16; d++)
        for (const f of [0.45, 1.4, 1.6]) {
          const pos = { x: TRONO.c.x + r * Math.cos(a * 0.3927), y: TRONO.c.y + 1, z: TRONO.c.z + r * Math.sin(a * 0.3927) };
          const v = noDisco(pos, f * Math.cos(d * 0.3927), f * Math.sin(d * 0.3927));
          const fim = Math.hypot(pos.x + v.x * ARRASTA - TRONO.c.x, pos.z + v.z * ARRASTA - TRONO.c.z);
          // quem já estava na beira é puxado para dentro
          if (fim > Math.max(21, r) + 0.01) fora++;
          pior = Math.max(pior, fim);
        }
  check("Zéfira: empurrão não leva para fora do disco", fora === 0, `${fora} casos, pior fim a ${pior.toFixed(1)} do centro`);
  const meio = noDisco({ x: TRONO.c.x + 3, y: TRONO.c.y + 1, z: TRONO.c.z }, 1.6, 0);
  check("Zéfira: no meio o empurrão é o mesmo", meio.x === 1.6 && meio.z === 0, JSON.stringify(meio));
}

async function run() {
  fails = 0;
  log("===== SIM (arenas) =====");
  const d = world.getDimension("overworld");
  checaPlantas();
  checaEmpurrao();
  await novas(d);
  await antiga(d, 0, false);
  await antiga(d, 1, true);
  log(`===== SIM (arenas) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simarenas") run().catch((e) => log("===== SIM (arenas) FALHOU =====", String(e)));
});
