// ======================= SALÃO DO CHEFE DAS MASMORRAS =======================
// Planta do andar (grafo de salas), escolha do lugar do salão e os desenhos por tema.
// Só usa o Dimension recebido: nada de estado do mundo aqui (dungeons.ts cuida das marcas e do registro).
import { BlockPermutation, BlockVolume, Dimension, Vector3 } from "@minecraft/server";

export type Dir = "N" | "S" | "E" | "W";
export const DIRS: [number, number, Dir, Dir][] = [
  [0, -1, "N", "S"],
  [0, 1, "S", "N"],
  [1, 0, "E", "W"],
  [-1, 0, "W", "E"],
];
export type RoomType = "entrada" | "combate" | "armadilha" | "tesouro" | "descida" | "arena";
export interface DRoom {
  i: number;
  j: number;
  type: RoomType;
  doors: Set<Dir>;
}
export const CELL = 9;
export const H = 5;
const GRID_HALF = 2; // caminho fica dentro de um grid 5×5 (±2 células) por andar, como em expedicao.ts

interface Sorte {
  next(): number;
  int(a: number, b: number): number;
  pick<T>(a: readonly T[]): T;
  weighted<T>(a: [T, number][]): T;
}

function genPath(R: Sorte, L: number): [number, number][] {
  let best: [number, number][] = [[0, 0]];
  for (let attempt = 0; attempt < 150 && best.length < L; attempt++) {
    const p: [number, number][] = [[0, 0]];
    const seen = new Set(["0,0"]);
    while (p.length < L) {
      const [ci, cj] = p[p.length - 1];
      const opts = DIRS.map(([di, dj]) => [ci + di, cj + dj] as [number, number]).filter(
        ([a, b]) => a >= -GRID_HALF && a <= GRID_HALF && b >= -GRID_HALF && b <= GRID_HALF && !seen.has(`${a},${b}`)
      );
      if (!opts.length) break;
      const n = R.pick(opts);
      p.push(n);
      seen.add(`${n[0]},${n[1]}`);
    }
    if (p.length > best.length) best = p;
  }
  return best;
}

/** liga duas salas adjacentes por um buraco na parede comum (aberto em buildDRoom via r.doors) */
function link(a: DRoom, b: DRoom) {
  for (const [di, dj, d, od] of DIRS)
    if (a.i + di === b.i && a.j + dj === b.j) {
      a.doors.add(d);
      b.doors.add(od);
    }
}

/** salas de um andar: caminho principal (entrada -> descida ou fim) e, se couber, um ramo de tesouro.
 *  `fim` é o índice do fim do caminho principal. */
export function montaAndar(R: Sorte, ultimo: boolean): { salas: DRoom[]; fim: number } {
  const path = genPath(R, R.int(4, 6));
  const salas: DRoom[] = path.map(([i, j], idx) => ({
    i,
    j,
    type: idx === 0 ? "entrada" : idx === path.length - 1 ? (ultimo ? "arena" : "descida") : R.weighted<RoomType>([
      ["combate", 5],
      ["armadilha", 2],
      ["tesouro", 2],
    ]),
    doors: new Set<Dir>(),
  }));
  for (let idx = 1; idx < salas.length; idx++) link(salas[idx - 1], salas[idx]);
  for (let tries = 0; tries < 12; tries++) {
    const host = salas[R.int(0, salas.length - 1)];
    const [di, dj] = R.pick(DIRS);
    const ni = host.i + di;
    const nj = host.j + dj;
    if (salas.some((r) => r.i === ni && r.j === nj)) continue;
    const ramo: DRoom = { i: ni, j: nj, type: "tesouro", doors: new Set() };
    link(host, ramo);
    salas.push(ramo);
    break;
  }
  return { salas, fim: path.length - 1 };
}

// ---------------------------------------------------------------- medidas do salão
/** miolo livre: de -12 a +12 do centro (25 × 25); parede em ±13; capa de proteção em ±14 */
export const MEIO = 12;
export const PAREDE = MEIO + 1;
export const CAPA = MEIO + 2;
export const ALTURA_MAX = 10;
/** quanto o andar do chefe desce abaixo do anterior: o teto do salão não encosta nas salas de cima */
export const QUEDA_SALAO = ALTURA_MAX + 3;
/** raio do registro: percebe quem cruza a entrada (no eixo, a face interna da parede fica a 12,5) e ninguém do lado de fora */
export const SALAO_RAIO = MEIO + 0.6;

export interface Salao {
  /** bloco do centro (o chefe nasce em cx+0,5 / cz+0,5) */
  cx: number;
  cz: number;
  /** bloco do chão */
  y: number;
  /** direção do corredor para o salão (da antecâmara para o fundo) */
  dx: number;
  dz: number;
  /** distância do centro da antecâmara ao centro do salão */
  dist: number;
}
export const arenaDe = (s: Salao): Vector3 => ({ x: s.cx + 0.5, y: s.y + 1, z: s.cz + 0.5 });
/** parede da antecâmara voltada para (dx,dz), medida do centro da célula (a célula não é simétrica) */
const paredeDaCela = (dx: number, dz: number) => (dx + dz > 0 ? CELL - Math.floor(CELL / 2) : Math.floor(CELL / 2));
export const distMinima = (dx: number, dz: number) => paredeDaCela(dx, dz) + PAREDE + 4;

/** escolhe de onde sai o corredor e onde fica o salão, sem tocar em nenhuma sala do andar.
 *  Entre as direções livres ganha a que deixa o salão mais perto do centro da estrutura. */
export function planejaSalao(salas: { i: number; j: number }[], fim: number, origem: { x: number; z: number }, y: number, base: { x: number; z: number }, R: Sorte): Salao & { ancora: number } {
  const meio = Math.floor(CELL / 2);
  // primeiro o fim do caminho; se ele estiver cercado, outra sala (a entrada por último)
  const ordem = [fim, ...salas.map((_, k) => k).filter((k) => k !== fim && k !== 0).reverse(), 0];
  for (const ancora of ordem) {
    const a = salas[ancora];
    const ax = origem.x + a.i * CELL + meio;
    const az = origem.z + a.j * CELL + meio;
    let melhor: (Salao & { ancora: number; nota: number }) | undefined;
    for (const [dx, dz] of DIRS) {
      let livre = true;
      let dist = distMinima(dx, dz);
      for (const r of salas) {
        const ao = (r.i - a.i) * dx + (r.j - a.j) * dz; // células à frente
        const lado = dx ? r.j - a.j : r.i - a.i;
        if (lado === 0 && ao > 0) livre = false; // o corredor passaria por dentro dela
        if (lado * CELL - meio > CAPA || lado * CELL + CELL - meio < -CAPA) continue; // não alcança de lado
        dist = Math.max(dist, ao * CELL + paredeDaCela(dx, dz) + CAPA + 1);
      }
      if (!livre) continue;
      const cx = ax + dx * dist;
      const cz = az + dz * dist;
      const nota = Math.max(Math.abs(cx - base.x), Math.abs(cz - base.z)) * 1000 + dist * 10 + R.next();
      if (!melhor || nota < melhor.nota) melhor = { cx, cz, y, dx, dz, dist, ancora, nota };
    }
    if (melhor) return melhor;
  }
  throw new Error("salão sem lugar"); // impossível: sempre há uma sala na borda que não é a entrada
}

/** a única entrada do salão: 3 de largura × 4 de altura no plano da parede (blocos, cantos inclusivos).
 *  `eixo` é o eixo em que a LARGURA corre (min e max só diferem nele e em y); quem atravessa anda no outro. */
export interface Porta {
  min: Vector3;
  max: Vector3;
  eixo: "x" | "z";
}
export function portaDe(S: Salao): Porta {
  const x = S.cx - S.dx * PAREDE, z = S.cz - S.dz * PAREDE;
  const lx = S.dx ? 0 : 1, lz = S.dx ? 1 : 0;
  return { min: { x: x - lx, y: S.y + 1, z: z - lz }, max: { x: x + lx, y: S.y + 4, z: z + lz }, eixo: S.dx ? "z" : "x" };
}
/** espaço livre do salão (blocos, cantos inclusivos) */
export function limitesDe(S: Salao, altura: number): { min: Vector3; max: Vector3 } {
  return { min: { x: S.cx - MEIO, y: S.y + 1, z: S.cz - MEIO }, max: { x: S.cx + MEIO, y: S.y + altura, z: S.cz + MEIO } };
}

// ---------------------------------------------------------------- temas
export interface TemaSalao {
  parede: string;
  chao: string;
  destaque: string;
  luz: string;
  altura: number;
  enfeite: (o: Obra) => void;
}

/** desenho em coordenadas do salão: u = de lado, v = para o fundo (a entrada fica em v = -PAREDE), h = acima do chão */
export interface Obra {
  poe(u: number, v: number, h: number, id: string, estados?: Record<string, string | number | boolean>): void;
  /** direção do mundo de um passo (du, dv), para blocos com face */
  rumo(du: number, dv: number): { x: number; z: number };
  altura: number;
}

/** colunas dos quatro cantos + nichos nas paredes: a base de todos os desenhos */
function nichos(o: Obra, luz: string | undefined, fundo: string, vela?: boolean) {
  const lugares: [number, number, number, number][] = [];
  for (const k of [-5, 5]) lugares.push([-PAREDE, k, 1, 0], [PAREDE, k, -1, 0], [k, PAREDE, 0, -1]);
  for (const [u, v] of lugares) {
    o.poe(u, v, 2, "minecraft:air");
    o.poe(u, v, 3, "minecraft:air");
    o.poe(u, v, 1, fundo);
    o.poe(u, v, 4, fundo);
    if (vela) o.poe(u, v, 2, "minecraft:candle", { candles: 2, lit: true });
    else if (luz) o.poe(u, v, 2, luz);
  }
}

function coluna(o: Obra, u: number, v: number, alto: number, id: string, faixa?: string) {
  for (let h = 1; h <= alto; h++) o.poe(u, v, h, h === 4 && faixa ? faixa : id);
}

const CANTOS: [number, number][] = [[-1, -1], [1, -1], [-1, 1], [1, 1]];
// Dentro da área de luta nada passa de meia laje; só as colunas, e elas ficam nos cantos, encostadas na parede.

/** Cripta Afundada: capela alagada que secou. Altar baixo no fundo, bancos partidos, velas, teto alto. */
function capela(o: Obra) {
  const lama = "minecraft:mud_bricks", ardosia = "minecraft:deepslate_bricks";
  nichos(o, undefined, ardosia, true);
  for (const [su, sv] of CANTOS) {
    coluna(o, su * MEIO, sv * MEIO, o.altura, ardosia, "minecraft:verdant_froglight");
    for (const [du, dv] of [[-su, 0], [0, -sv]]) o.poe(su * MEIO + du, sv * MEIO + dv, o.altura, lama);
  }
  for (const [su, sv] of CANTOS) o.poe(su * PAREDE, sv * 10, 2, "minecraft:verdant_froglight"); // os cantos ficavam no escuro
  // altar: um degrau baixo no fundo e as velas num vão da parede
  for (let u = -3; u <= 3; u++) o.poe(u, MEIO, 1, "minecraft:deepslate_brick_slab");
  for (const [u, n] of [[-3, 1], [-2, 3], [-1, 1], [1, 1], [2, 2], [3, 0]]) {
    o.poe(u, PAREDE, 1, ardosia);
    o.poe(u, PAREDE, 2, "minecraft:candle", { candles: n, lit: true });
  }
  for (let h = 3; h <= 7; h++) o.poe(0, PAREDE, h, "minecraft:verdant_froglight"); // cruz de luz atrás do altar
  for (const u of [-1, 1]) o.poe(u, PAREDE, 5, "minecraft:verdant_froglight");
  // bancos partidos junto às paredes, com os vãos de onde a água os arrancou
  for (const su of [-1, 1]) {
    for (const v of [-6, -5, -2, 0, 1, 4, 5, 6]) o.poe(su * MEIO, v, 1, "minecraft:mud_brick_slab");
    for (const v of [-6, 5]) o.poe(su * (MEIO - 1), v, 1, "minecraft:mud_brick_slab");
    o.poe(su * MEIO, -3, 1, "minecraft:mud_brick_slab");
    o.poe(su * MEIO, 2, 0, "minecraft:packed_mud");
    o.poe(su * MEIO, 2, 1, "minecraft:candle", { candles: 1, lit: true });
  }
}

/** Cripta de Neve: colunas de gelo quebradas, montes de neve, pingentes no teto. */
function geleira(o: Obra) {
  const gelo = "minecraft:packed_ice", neve = "minecraft:snow", pedra = "minecraft:deepslate_bricks";
  nichos(o, "minecraft:sea_lantern", pedra);
  const monte = (u: number, v: number) => o.poe(u, v, 1, "minecraft:snow_layer", { height: 3 });
  const altos = [o.altura, 6, 3, o.altura];
  CANTOS.forEach(([su, sv], k) => {
    coluna(o, su * MEIO, sv * MEIO, altos[k], gelo, pedra);
    if (altos[k] < o.altura) {
      monte(su * 9, sv * (MEIO - 1)); // onde o pedaço caiu
      monte(su * 7, sv * MEIO);
      o.poe(su * MEIO, sv * MEIO, altos[k] + 1, neve);
    }
    for (const [du, dv] of [[-1, 0], [-2, 0], [0, -1], [0, -2], [-1, -1]]) monte(su * (MEIO + du), sv * (MEIO + dv));
  });
  for (const su of [-1, 1]) {
    for (let h = 1; h <= 2; h++) o.poe(su * PAREDE, 2, h, gelo); // o toco fica na parede
    monte(su * MEIO, 2);
    monte(su * MEIO, 3);
    o.poe(su * PAREDE, 1, 1, pedra);
  }
  for (let k = -MEIO; k <= MEIO; k += 2) {
    const n = 1 + (Math.abs(k * 7) % 3);
    for (let h = 0; h < n; h++) for (const [u, v] of [[k, MEIO], [-MEIO, k], [MEIO, k]]) o.poe(u, v, o.altura - h, gelo);
  }
}

/** Templo da Selva: a mata entrou. Troncos de raízes, musgo pelo rodapé, cipós nas paredes. */
function raizes(o: Obra) {
  const raiz = "minecraft:mangrove_roots", lamaRaiz = "minecraft:muddy_mangrove_roots", musgo = "minecraft:moss_block";
  nichos(o, "minecraft:shroomlight", "minecraft:chiseled_stone_bricks");
  for (const [su, sv] of CANTOS) {
    coluna(o, su * MEIO, sv * MEIO, o.altura, raiz, "minecraft:shroomlight");
    // as raízes correm rente ao chão: em degraus, viravam escada até um lugar que golpe nenhum alcança
    for (const [u, v] of [[11, MEIO], [MEIO, 11], [11, 11], [10, MEIO], [MEIO, 10]]) o.poe(su * u, sv * v, 0, lamaRaiz);
    for (const [u, v] of [[9, MEIO], [MEIO, 9], [9, 11], [11, 9]]) o.poe(su * u, sv * v, 0, musgo);
    for (const [u, v] of [[11, MEIO], [MEIO, 11], [9, MEIO], [MEIO, 9]]) o.poe(su * u, sv * v, 1, "minecraft:moss_carpet");
    for (const [u, v] of [[8, MEIO], [MEIO, 8], [11, 11]]) o.poe(su * u, sv * v, 1, "minecraft:moss_carpet");
    for (let k = 8; k < MEIO; k++) o.poe(su * k, sv * MEIO, o.altura, raiz); // galhos no alto
  }
  // cipós: presos à parede (um bit por lado), com comprimentos diferentes
  const BITS: Record<string, number> = { "0,1": 1, "-1,0": 2, "0,-1": 4, "1,0": 8 };
  for (let k = -9; k <= 9; k++) {
    if (Math.abs(k) === 5 || (k * 5 + 40) % 3 === 0) continue;
    const n = 2 + ((k * k + 3 * k + 90) % 5);
    for (const [u, v, du, dv] of [[-MEIO, k, -1, 0], [MEIO, k, 1, 0], [k, MEIO, 0, 1]]) {
      const r = o.rumo(du, dv);
      for (let h = 0; h < n; h++) o.poe(u, v, o.altura - h, "minecraft:vine", { vine_direction_bits: BITS[`${r.x},${r.z}`] });
    }
  }
  for (const [u, v] of [[-11, -3], [8, -8], [-7, 9], [3, 11], [11, 2], [-9, -8], [0, 12], [-3, -11]]) o.poe(u, v, o.altura, "minecraft:hanging_roots");
}

/** Mina do Deserto: galeria de pedra talhada, colunas partidas e entulho. */
function galeria(o: Obra) {
  const liso = "minecraft:smooth_sandstone", talhado = "minecraft:chiseled_sandstone", arenito = "minecraft:sandstone";
  nichos(o, "minecraft:ochre_froglight", talhado);
  const altos = [o.altura, o.altura, 5, 3];
  CANTOS.forEach(([su, sv], k) => {
    coluna(o, su * MEIO, sv * MEIO, altos[k], arenito, "minecraft:ochre_froglight");
    o.poe(su * MEIO, sv * MEIO, 1, talhado);
    o.poe(su * MEIO, sv * MEIO, altos[k], talhado);
    for (const [u, v] of [[11, MEIO], [MEIO, 11], [MEIO, 10], [9, MEIO]]) o.poe(su * u, sv * v, 1, "minecraft:smooth_sandstone_slab");
    o.poe(su * 9, sv * (MEIO - 1), 1, "minecraft:sandstone_slab");
  });
  // vigas da mina encostadas nas paredes
  for (const su of [-1, 1]) for (const v of [-2, 2]) coluna(o, su * MEIO, v, o.altura, talhado);
  for (let u = -MEIO; u <= MEIO; u++) if (Math.abs(u) > 1) o.poe(u, MEIO, o.altura, talhado);
}

export const TEMAS_SALAO: Record<string, TemaSalao> = {
  dungeon_cripta_neve: { parede: "minecraft:packed_ice", chao: "minecraft:packed_ice", destaque: "minecraft:blue_ice", luz: "minecraft:sea_lantern", altura: 9, enfeite: geleira },
  dungeon_templo_selva: { parede: "minecraft:mossy_cobblestone", chao: "minecraft:chiseled_stone_bricks", destaque: "minecraft:cracked_stone_bricks", luz: "minecraft:shroomlight", altura: 9, enfeite: raizes },
  dungeon_mina_deserto: { parede: "minecraft:sandstone", chao: "minecraft:smooth_sandstone", destaque: "minecraft:chiseled_sandstone", luz: "minecraft:ochre_froglight", altura: 9, enfeite: galeria },
  dungeon_cripta_afundada: { parede: "minecraft:mud_bricks", chao: "minecraft:packed_mud", destaque: "minecraft:deepslate_bricks", luz: "minecraft:verdant_froglight", altura: ALTURA_MAX, enfeite: capela },
};

// ---------------------------------------------------------------- obra
export type Falha = (o_que: string, erro: string) => void;

/** caixa em (s = distância da antecâmara, l = lado), usada pelo corredor */
function faixa(S: Salao, s0: number, s1: number, l0: number, l1: number, h0: number, h1: number): [Vector3, Vector3] {
  const ax = S.cx - S.dx * S.dist, az = S.cz - S.dz * S.dist;
  const em = (s: number, l: number, h: number) => ({ x: ax + S.dx * s - S.dz * l, y: S.y + h, z: az + S.dz * s + S.dx * l });
  return [em(s0, l0, h0), em(s1, l1, h1)];
}

/** os volumes que a obra toca (salão com a capa e o corredor), para carregar a área e examinar o terreno */
export function volumes(S: Salao, T: TemaSalao): [Vector3, Vector3][] {
  return [
    [
      { x: S.cx - CAPA, y: S.y - 1, z: S.cz - CAPA },
      { x: S.cx + CAPA, y: S.y + T.altura + 2, z: S.cz + CAPA },
    ],
    faixa(S, paredeDaCela(S.dx, S.dz), S.dist - CAPA, -2, 2, -1, 5),
  ];
}

export function* obraSalao(dim: Dimension, T: TemaSalao, S: Salao, falha: Falha): Generator<void, void, void> {
  let falhas = 0, primeira = "";
  const erro = (e: unknown) => {
    falhas++;
    primeira ||= String(e);
  };
  const enche = (a: Vector3, b: Vector3, id: string) => {
    try {
      dim.fillBlocks(new BlockVolume(a, b), id);
    } catch (e) {
      erro(e);
    }
  };
  const poeEm = (x: number, y: number, z: number, id: string, estados?: Record<string, string | number | boolean>) => {
    try {
      if (estados) dim.setBlockPermutation({ x, y, z }, BlockPermutation.resolve(id, estados));
      else dim.setBlockType({ x, y, z }, id);
    } catch (e) {
      erro(`${id} em ${x},${y},${z}: ${String(e)}`);
    }
  };
  const A = T.altura;
  const caixa = (r: number, h0: number, h1: number, id: string) => enche({ x: S.cx - r, y: S.y + h0, z: S.cz - r }, { x: S.cx + r, y: S.y + h1, z: S.cz + r }, id);

  // casca maciça (tira água, lava, areia e caverna de perto) e depois o vão; camada por camada
  for (let h = -1; h <= A + 2; h++) {
    caixa(CAPA, h, h, T.parede);
    yield;
  }
  for (let h = 1; h <= A; h++) {
    caixa(MEIO, h, h, "minecraft:air");
    yield;
  }
  caixa(MEIO, 0, 0, T.chao);
  yield;

  const rx = -S.dz, rz = S.dx;
  const obra: Obra = {
    altura: A,
    rumo: (du, dv) => ({ x: du * rx + dv * S.dx, z: du * rz + dv * S.dz }),
    poe: (u, v, h, id, estados) => poeEm(S.cx + u * rx + v * S.dx, S.y + h, S.cz + u * rz + v * S.dz, id, estados),
  };

  // desenho do chão (plano): anel no destaque e luzes embutidas a cada 5 ou 6 blocos
  for (let u = -MEIO; u <= MEIO; u++) {
    for (let v = -MEIO; v <= MEIO; v++) {
      const d = Math.hypot(u, v);
      if (Math.abs(d - 11) < 0.5 || (Math.abs(d - 3) < 0.5) || (u === 0 && v < -3)) obra.poe(u, v, 0, T.destaque);
    }
    yield;
  }
  for (const u of [-8, -3, 3, 8]) for (const v of [-8, -3, 3, 8]) obra.poe(u, v, 0, T.luz);
  for (const u of [-8, 0, 8]) for (const v of [-8, 0, 8]) obra.poe(u, v, A + 1, T.luz);
  yield;
  // pilastras e cornija em destaque, para as paredes não ficarem lisas
  for (let k = -MEIO; k <= MEIO; k++) {
    const pilar = Math.abs(k) === 2 || Math.abs(k) === 11;
    for (const [u, v] of [[-PAREDE, k], [PAREDE, k], [k, -PAREDE], [k, PAREDE]]) {
      obra.poe(u, v, A, T.destaque);
      if (pilar) for (let h = 1; h < A; h++) obra.poe(u, v, h, T.destaque);
    }
    yield;
  }
  T.enfeite(obra);
  yield;

  // corredor curto e largo (3 de vão) da antecâmara até o salão
  const parede = paredeDaCela(S.dx, S.dz);
  const fim = S.dist - PAREDE; // a parede do salão
  if (fim - 1 > parede) {
    enche(...faixa(S, parede + 1, fim - 1, -2, 2, -1, 5), T.parede);
    enche(...faixa(S, parede + 1, fim - 1, -1, 1, 0, 0), T.chao);
  }
  enche(...faixa(S, parede, fim, -1, 1, 1, 4), "minecraft:air");
  enche(...faixa(S, parede, parede, -1, 1, 0, 0), T.chao);
  enche(...faixa(S, fim, fim, -1, 1, 0, 0), T.destaque);
  for (let s = parede + 2; s < fim; s += 4) enche(...faixa(S, s, s, 0, 0, 0, 0), T.luz);
  // moldura da entrada, visível de longe
  for (const l of [-2, 2]) {
    enche(...faixa(S, fim, fim, l, l, 1, 5), T.destaque);
    enche(...faixa(S, fim, fim, l, l, 3, 3), T.luz);
  }
  enche(...faixa(S, fim, fim, -1, 1, 5, 5), T.destaque);
  enche(...faixa(S, fim, fim, 0, 0, 5, 5), T.luz);
  yield;
  if (falhas) falha(`salão: ${falhas} blocos não foram postos`, primeira);
}

// ---------------------------------------------------------------- exame do terreno (ampliação de masmorra antiga)
/** só o que o mundo gera sozinho debaixo da terra; qualquer outra coisa (baú, escada, tábua, sala vizinha) barra a obra */
const NATURAL =
  /^minecraft:(air|cave_air|stone|deepslate|granite|diorite|andesite|tuff|calcite|smooth_basalt|dripstone_block|pointed_dripstone|dirt|coarse_dirt|grass_block|podzol|dirt_with_roots|gravel|sand|red_sand|sandstone|red_sandstone|clay|mud|water|flowing_water|lava|flowing_lava|obsidian|magma|glow_lichen|moss_block|moss_carpet|azalea|flowering_azalea|azalea_leaves|azalea_leaves_flowered|hanging_roots|cave_vines|cave_vines_body_with_berries|cave_vines_head_with_berries|spore_blossom|big_dripleaf|small_dripleaf_block|sculk|sculk_vein|snow|powder_snow|ice|hardened_clay|seagrass|kelp|brown_mushroom|red_mushroom|short_grass|tall_grass|vine|amethyst_block|budding_amethyst|amethyst_cluster|small_amethyst_bud|medium_amethyst_bud|large_amethyst_bud|infested_stone|infested_deepslate|\w+_ore)$/;

/** devolve o primeiro bloco que impede a obra, ou "" se o terreno é todo natural.
 *  `propria` diz se o ponto é da própria sala antiga (onde os blocos do tema são aceitos). */
export function* examina(dim: Dimension, T: TemaSalao, S: Salao, propria: (p: Vector3) => boolean): Generator<void, string, void> {
  const daSala = new Set(["minecraft:air", T.parede, T.destaque, T.luz, T.chao]);
  let n = 0;
  for (const [a, b] of volumes(S, T)) {
    for (let x = Math.min(a.x, b.x); x <= Math.max(a.x, b.x); x++)
      for (let z = Math.min(a.z, b.z); z <= Math.max(a.z, b.z); z++)
        for (let y = a.y; y <= b.y; y++) {
          if (++n % 200 === 0) yield;
          let id: string | undefined;
          try {
            id = dim.getBlock({ x, y, z })?.typeId;
          } catch {}
          if (!id) return `área não carregada em ${x},${y},${z}`;
          if (NATURAL.test(id) || (propria({ x, y, z }) && daSala.has(id))) continue;
          return `${id} em ${x},${y},${z}`;
        }
  }
  return "";
}
