/**
 * O Experimento, chefe que muda de elemento (regras de docs/CHEFES.md). Fogo avança, gelo fecha o espaço, raio salta.
 * Ele troca indo beber numa poça, e essa é a grande janela. A luta começa quando alguém mexe na alavanca da arena; os
 * golpes estão em boss/experimento_golpes.ts e os lugares da arena em world/laboratorio_dados.ts.
 * Nada é gravado: depois de um reinício o que sobrou é varrido e a próxima tentativa é com vida cheia.
 */
import { Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { CONQUISTA } from "../build/fontes";
import { depoisDasBarreiras, getMarks } from "../combat/combat";
import { xpDeChefe } from "../combat/xp";
import { saveData } from "../core/data";
import { add, distXZ, golpeAgora, hashStr, health, living, log, msg, mul, now, rand, rng, showTitle, sound, up } from "../core/util";
import { premioDoChefe } from "../magia/supremas";
import { spawnMob } from "../realm/mobs";
import { Elemento, LABORATORIO, Marco } from "../world/laboratorio_dados";
import { COR, Corpo, EL, EST, GOLPES, MAX_EFEITOS, NOME_EL, REPERTORIO, Tom, anota, clareia, desenho, em, impacto, limpaAvisos, mostra, passaRastros, semRastros, solo, toca, tomDe, vira } from "./experimento_golpes";
import { Desenhos } from "./chefe_vfx";
import { poe, rumo } from "./irmas_golpes";
import { FOLGA_LUTA, Porta, abreNevoa, registraForma, vigiaArena } from "./nevoa";
import { voando } from "./antiaereo";

export const TAG = "fendas_experimento";
export const CACO = "fendas:caco_cambiante";
export const REGRAS = {
  abandono: 200, // 10 s sem ninguém de pé na arena
  parada: 3600, // 3 min sem ninguém ferir ninguém
  vidaPorPessoa: 0.85,
  posturaPorPessoa: 0.6,
  /** quanto um elemento dura: tempo ou pedaço da vida, o que vier primeiro */
  trocaTempo: 700,
  trocaVida: 0.18,
  /** bebendo: quanto tempo leva, quanto de vida tirada estraga, e o peso de acertar as mangueiras (por trás) */
  bebe: 100,
  /** passo de quem sai do tanque */
  sai: 0.14,
  /** tanque quieto depois da vitória: 10 min */
  quieto: 12000,
  estraga: 0.07,
  mangueiras: 3,
  atraso: 40,
  depoisDeEstragar: 300,
  rachaEm: 0.6,
  finalEm: 0.25,
  /** na fase final ele também se gasta sozinho, sem passar deste piso */
  gasta: 0.004,
  gastaAte: 0.08,
  instavel: 1.2,
  cristal: 0.06,
  cristalRaio: 2.1,
  cristalVolta: 600,
  casca: 0.25,
  cascaVida: 0.07,
  cascaVolta: 420,
  /** a casca que ninguém quebra derrete sozinha */
  cascaDura: 240,
  /** no gelo, depois de dois golpes de longe ele vem até você (no máximo por este tempo) */
  aproxima: 110,
  passoAproxima: 0.13,
};
export const vidaPara = (n: number) => 1 + REGRAS.vidaPorPessoa * (Math.min(6, Math.max(1, n)) - 1);
const posturaPara = (n: number) => 1 + REGRAS.posturaPorPessoa * (Math.min(6, Math.max(1, n)) - 1);
function ajusta(e: Entity, de: number, para: number) {
  e.setDynamicProperty("fendas:hpmul", (Number(e.getDynamicProperty("fendas:hpmul") ?? 1) * vidaPara(para)) / vidaPara(de));
  e.setDynamicProperty("fendas:postmax", (Number(e.getDynamicProperty("fendas:postmax") ?? 200) * posturaPara(para)) / posturaPara(de));
}

export interface Sitio {
  key: string;
  /** centro da arena, na altura em que se pisa */
  center: Vector3;
  /** o que conta como dentro, quando é mais que o quadrado livre (a obra de verdade) */
  limites?: { x0: number; x1: number; z0: number; z1: number };
  /** a boca da arena: a névoa fecha ali */
  porta?: Porta;
}
/** quem sabe das arenas prontas no mundo (world/laboratorio.ts) */
export const fontesDeSitios: (() => Sitio[])[] = [];
/** depois de vencido, o tanque fica quieto um tempo (só nas arenas do mundo) */
const quieto = new Map<string, number>();
export const ponto = (s: Sitio, m: Marco): Vector3 => ({ x: s.center.x + m.dx, y: s.center.y + (m.dy ?? 0), z: s.center.z + m.dz });

const VELOCIDADE: Record<number, number> = { 0: 0.1, 1: 0.13, 2: 0.08, 3: 0.18, 4: 0.16 };
const DESCANSO: Record<number, number> = { 0: 24, 1: 16, 2: 30, 3: 10, 4: 8 };
const ORDEM = [EL.fogo, EL.gelo, EL.raio];
/** o cristal que o fere em cada estado */
export const CRISTAL_CONTRA: Record<number, Elemento | undefined> = { 1: "gelo", 2: "fogo", 3: "raio" };

interface Troca {
  para: number;
  bebendo: boolean;
  ate: number;
  estrago: number;
  atrasado: number;
  limite: number;
}
export interface Luta extends Corpo {
  key: string;
  sitio: Sitio;
  id: string;
  dimensao: string;
  grupo: number;
  elemento: number;
  /** quantos elementos já vieram: os três primeiros em ordem fixa */
  voltas: number;
  racha: number;
  /** vida lida fora do evento de dano (dentro dele o motor mente) */
  vida: number;
  livreEm: number;
  ocupadaAte: number;
  intocavelAte: number;
  golpe?: string;
  ultimo?: string;
  golpes: number;
  /** os últimos golpes, do mais novo ao mais velho */
  historia: string[];
  ultimoPerto?: string;
  /** até quando insiste em chegar perto */
  aproximaAte?: number;
  cascaAte: number;
  recarga: Record<string, number>;
  trocaEm: number;
  trocaNaVida: number;
  troca?: Troca;
  /** ainda saindo do tanque grande */
  entrando: boolean;
  estragadas: number;
  /** vida que a casca de gelo ainda aguenta */
  casca: number;
  cascaEm: number;
  /** o desenho da casca em volta dele */
  cascaArte?: Entity;
  cristalEm: Record<string, number>;
  cristalGeral: number;
  participantes: Set<string>;
  vazioDesde?: number;
  ultimoDano: number;
  vigiaEm: number;
  caiu?: number;
  fim?: boolean;
}

const lutas = new Map<string, Luta>();
export const experimentoTeste = {
  lutas,
  /** arenas de teste; as do mundo entram aqui quando a estrutura existir */
  sitios: [] as Sitio[],
  pausa: false,
  comeca: (s: Sitio) => comeca(s),
  acaba: (L: Luta) => acaba(L, false),
  usa: (L: Luta, g: string, alvo: Player) => usa(L, g, alvo),
  troca: (L: Luta) => comecaTroca(L),
  define: (L: Luta, el: number) => define(L, el),
  casca: (L: Luta) => cobre(L),
  /** o que o gancho decidiu no último golpe nele */
  golpe: undefined as undefined | { motivo: string; bruto: number; dano: number; vida: number },
  esquece: () => lutas.clear(),
  varre: () => varre(),
};

const dimDe = (L: { dimensao: string }) => world.getDimension(L.dimensao);
/** o retângulo em que a luta acontece, no mundo */
export function caixaDe(s: Sitio) {
  const m = LABORATORIO.meio + 0.5;
  const l = s.limites ?? { x0: -m, x1: m, z0: -m, z1: m };
  return { x0: s.center.x + l.x0, x1: s.center.x + l.x1, z0: s.center.z + l.z0, z1: s.center.z + l.z1 };
}
const naArena = (s: Sitio, p: Vector3) => {
  const c = caixaDe(s), f = FOLGA_LUTA;
  return p.x >= c.x0 - f && p.x <= c.x1 + f && p.z >= c.z0 - f && p.z <= c.z1 + f && p.y > s.center.y - 4 && p.y < s.center.y + LABORATORIO.altura + 4;
};
/** dentro do quadrado livre, onde ele anda */
const noPiso = (s: Sitio, p: Vector3, folga = 0) => Math.abs(p.x - s.center.x) <= LABORATORIO.meio + folga && Math.abs(p.z - s.center.z) <= LABORATORIO.meio + folga;
/** fora do alcance dos golpes de chão (2,2): parado em cima de algo ou no voo. Pulo não conta, nem o reforçado */
export const noAlto = (chao: number, p: Player) =>
  p.location.y - chao > 2.1 && (p.isOnGround || p.isGliding || !!p.getEffect("levitation") || p.getProperty("fendas:forma") === 2 || p.hasTag("fendas_na_vassoura") || voando(p));
const daArena = (s: Sitio, dimensao: string) =>
  world.getDimension(dimensao).getPlayers({ location: s.center, maxDistance: LABORATORIO.meio * 3 }).filter((p) => living(p) && naArena(s, p.location));

function diz(L: Luta, texto: string) {
  anota("fala");
  for (const p of L.gente) msg(p, "§7§o" + texto);
}
function titulo(L: Luta, sub: string) {
  for (const p of L.gente) showTitle(p, "§3O Experimento", { subtitle: sub, fadeInDuration: 8, stayDuration: 45, fadeOutDuration: 12 });
}
function define(L: Luta, el: number) {
  L.elemento = el;
  if (L.e.isValid) L.e.setProperty("fendas:elemento", el);
  anota("elemento", el);
  if (el !== EL.gelo) L.casca = 0;
  L.trocaEm = now() + REGRAS.trocaTempo;
  L.trocaNaVida = health(L.e) ? L.vida - health(L.e)!.effectiveMax * REGRAS.trocaVida : 0;
}
function racha(L: Luta, n: number) {
  L.racha = n;
  L.e.setProperty("fendas:racha", n);
  impacto(L, n > 1 ? "misto" : tomDe(L), up(L.e.location, 2), 3);
  if (n > 1) desenho(L, "ex_misto_onda", up(L.e.location, 0.1), { tam: 2 });
  anota("racha", n);
  sound(dimDe(L), "random.glass", L.e.location, 2, 0.6);
  poe(L.e, "fendas:shards", up(L.e.location, 2), { color: [0.75, 0.9, 0.95, 1], count: 24, speed: 4, size: 0.14 });
}

/** começa a luta nesta arena; devolve o motivo quando não dá */
export function comeca(s: Sitio, dimensao = "overworld"): string | Luta {
  if (lutas.has(s.key)) return "Ele já está de pé.";
  const dim = world.getDimension(dimensao);
  if (!dim.isChunkLoaded(s.center)) return "O lugar ainda está adormecido.";
  const gente = daArena(s, dimensao);
  const grupo = Math.max(1, Math.min(6, gente.length));
  const tanque = ponto(s, LABORATORIO.tanque);
  const e = spawnMob(dim, "experimento", tanque, { name: "§3O Experimento" });
  if (!e) return "Alguma coisa emperrou.";
  e.addTag(TAG);
  e.addTag("fendas_inimigo");
  ajusta(e, 1, grupo);
  const vida = health(e)!.currentValue;
  const t = now();
  const L: Luta = {
    key: s.key,
    sitio: s,
    id: "experimento:" + s.key,
    dimensao,
    e,
    chao: s.center.y,
    centro: s.center,
    dir: { x: 0, y: 0, z: -1 },
    estado: -1,
    vez: 0,
    fila: [],
    rastros: [],
    zonas: [],
    arte: new Desenhos(MAX_EFEITOS, 14),
    avisos: [],
    batido: new Map(),
    gente,
    grupo,
    elemento: 0,
    voltas: 1,
    racha: 0,
    vida,
    livreEm: t + 70,
    ocupadaAte: t + 48,
    abertaAte: 0,
    intocavelAte: t + 48,
    golpes: 0,
    historia: [],
    cascaAte: 0,
    entrando: true,
    recarga: {},
    trocaEm: 0,
    trocaNaVida: 0,
    estragadas: 0,
    casca: 0,
    cascaEm: 0,
    cristalEm: {},
    cristalGeral: 0,
    participantes: new Set(gente.map((p) => p.id)),
    ultimoDano: t,
    vigiaEm: 0,
  };
  lutas.set(s.key, L);
  define(L, EL.fogo);
  mostra(L, EST.desperta);
  vira(L, s.center);
  em(L, 48, () => mostra(L, EST.idle));
  registraForma(L.id, { t: "caixa", ...caixaDe(s), y0: s.center.y - 3, y1: s.center.y + LABORATORIO.altura, chao: s.center.y });
  vigia(L);
  // o tanque grande arrebenta
  sound(dim, "random.glass", tanque, 3, 0.5);
  sound(dim, "random.explode", tanque, 1, 0.8);
  poe(e, "fendas:shards", up(tanque, 2), { color: [0.75, 0.9, 0.95, 1], count: 40, radius: 1.5, speed: 5, size: 0.2 });
  poe(e, "fendas:smoke", up(tanque, 1), { color: [0.4, 0.55, 0.55, 0.8], count: 24, radius: 2, size: 0.9, speed: 1 });
  anota("comeco", grupo);
  titulo(L, "§7Algo se mexe atrás do vidro.");
  log("experimento: luta começa", s.key, "grupo", grupo);
  return L;
}

function vigia(L: Luta) {
  if (L.e.isValid) vigiaArena({ siteId: L.id, centro: L.centro, raio: LABORATORIO.meio + 3, chefe: L.e, porta: L.sitio.porta });
}
function acaba(L: Luta, venceu: boolean) {
  if (L.fim) return;
  L.fim = true;
  L.fila = [];
  L.rastros = [];
  L.zonas = [];
  L.avisos = [];
  L.arte.limpa();
  abreNevoa(L.id, venceu ? "vitória" : "luta desfeita");
  if (L.e.isValid) {
    if (!venceu) poe(L.e, "fendas:smoke", up(L.e.location, 1.2), { color: [0.4, 0.55, 0.55, 0.8], count: 20, radius: 1, size: 0.8, speed: 0.6 });
    L.e.remove();
  }
  lutas.delete(L.key);
  if (venceu) quieto.set(L.key, now() + REGRAS.quieto);
  anota(venceu ? "vitoria" : "desfeita");
  log("experimento:", venceu ? "parou" : "luta desfeita", L.key);
}

function premia(L: Luta) {
  xpDeChefe(world.getAllPlayers().filter((p) => L.participantes.has(p.id)), "experimento", 320, "O Experimento");
  for (const id of L.participantes) {
    const p = world.getAllPlayers().find((x) => x.id === id);
    if (!p?.isValid) continue;
    const r = rng((hashStr(L.id + p.id) ^ now()) >>> 0);
    const itens = [new ItemStack(CACO, 1), new ItemStack("fendas:pena_celeste", r.int(12, 18)), new ItemStack("minecraft:diamond", r.int(2, 4)), new ItemStack("minecraft:emerald", r.int(4, 8))];
    const inv = p.getComponent("minecraft:inventory")?.container;
    for (const it of itens) {
      const sobra = inv?.addItem(it);
      if (!inv || sobra) p.dimension.spawnItem(sobra ?? it, p.location);
    }
    msg(p, "§3Um §bCaco que Muda de Cor§3 ficou na sua mão.");
    if (CONQUISTA.ligada) premioDoChefe(p, "experimento");
    saveData(p);
    anota("premio:" + p.id);
  }
}

/** o tanque para: três segundos sem nada mais, e some */
function para(L: Luta) {
  corta(L);
  L.caiu = now();
  L.troca = undefined;
  L.casca = 0;
  semRastros(L);
  L.arte.limpa();
  impacto(L, "misto", up(L.e.location, 1.6), 2);
  anota("para");
  mostra(L, EST.para);
  // o que havia dentro se apaga
  L.elemento = EL.vazio;
  L.e.setProperty("fendas:elemento", EL.vazio);
  sound(dimDe(L), "block.beacon.deactivate", L.e.location, 2, 0.5);
  for (let t = 4; t < 56; t += 8)
    em(L, t, () => poe(L.e, "fendas:smoke", up(L.e.location, 2.2 - t / 40), { color: [0.5, 0.55, 0.6, 0.6], count: 5, radius: 0.5, size: 0.5, speed: 0.3 }));
  em(L, 30, () => diz(L, "...quie... to..."));
  premia(L);
}

// ------------------------------------------------------------------ condução
function corta(L: Luta) {
  L.vez++;
  L.golpe = undefined;
  L.ocupadaAte = 0;
  L.zonas = [];
  limpaAvisos(L);
  L.fila = L.fila.filter((s) => s.vez === -1);
}
/** pose longa: cansado, travado, rugindo */
function ocupa(L: Luta, estado: number, t: number, aberta = false) {
  corta(L);
  toca(L, estado);
  L.ocupadaAte = L.livreEm = now() + t;
  if (aberta) L.abertaAte = now() + t;
  em(L, t, () => mostra(L, EST.idle));
}

export function usa(L: Luta, g: string, alvo: Player) {
  const G = GOLPES[g];
  corta(L);
  L.golpe = L.ultimo = g;
  L.golpes++;
  L.historia = [g, ...L.historia].slice(0, 3);
  L.aproximaAte = undefined;
  if (PERTO.includes(g)) L.ultimoPerto = g;
  anota("usa:" + g);
  if (G.recarga) L.recarga[g] = now() + G.recarga;
  G.faz(L, alvo);
  L.ocupadaAte = now() + G.dura;
  L.livreEm = L.ocupadaAte + DESCANSO[L.elemento];
  // o vidro rachado: às vezes o corpo emenda outro golpe contra a vontade dela (o aviso do próximo é inteiro)
  if (L.racha && rand.next() < 0.15) (L.livreEm = L.ocupadaAte), anota("contra");
  em(L, G.dura, () => {
    L.golpe = undefined;
    mostra(L, EST.idle);
    // instável: na mistura, de três em três o corpo trava sozinho
    if (L.elemento === EL.misto && L.golpes % 3 === 0) ocupa(L, EST.luta, 40, true);
  });
}
function cobre(L: Luta) {
  corta(L);
  anota("aviso:casca");
  mostra(L, EST.idle);
  sound(dimDe(L), "block.amethyst_block.place", L.e.location, 2, 0.5);
  L.ocupadaAte = L.livreEm = now() + 40;
  for (let t = 2; t < 30; t += 5) em(L, t, () => poe(L.e, "fendas:converge", up(L.e.location, 1.4), { color: COR[2], count: 12, radius: 2 }));
  desenho(L, "ex_gelo_clarao", up(L.e.location, 2), { tam: 2.6 });
  em(L, 30, () => {
    const h = health(L.e)!;
    L.casca = h.effectiveMax * REGRAS.cascaVida;
    L.cascaAte = now() + REGRAS.cascaDura;
    anota("casca", L.casca);
    sound(dimDe(L), "random.glass", L.e.location, 1, 0.5);
    L.cascaArte = L.arte.segue(desenho(L, "ex_casca", L.e.location, { ticks: REGRAS.cascaDura, aviso: true }), () => (L.casca ? { pos: L.e.location } : undefined));
  });
}
function quebraCasca(L: Luta) {
  L.casca = 0;
  L.cascaEm = now() + REGRAS.cascaVolta;
  anota("casca:quebrada");
  L.arte.apaga(L.cascaArte);
  impacto(L, "gelo", up(L.e.location, 1.4), 3);
  sound(dimDe(L), "random.glass", L.e.location, 2, 1.2);
  poe(L.e, "fendas:shards", up(L.e.location, 1.4), { color: COR[2], count: 30, radius: 0.8, speed: 5, size: 0.18 });
  ocupa(L, EST.cansado, 50, true);
}

const PERTO = ["pisada", "mangueira"];
const DE_LONGE = ["lascas", "espinhos"];
/** no gelo, depois de dois golpes de longe ele quer o corpo a corpo */
function querPerto(L: Luta): boolean {
  if (L.elemento !== EL.gelo || !DE_LONGE.includes(L.historia[0]) || !DE_LONGE.includes(L.historia[1])) return false;
  L.aproximaAte ??= now() + REGRAS.aproxima;
  return now() < L.aproximaAte;
}
function escolheGolpe(L: Luta, alvo: Player): string | undefined {
  const d = distXZ(alvo.location, L.e.location);
  let op = REPERTORIO[L.elemento].filter((g) => now() >= (L.recarga[g] ?? 0) && d <= GOLPES[g].longe);
  if (querPerto(L)) {
    op = op.filter((g) => PERTO.includes(g));
    const outro = op.filter((g) => g !== L.ultimoPerto);
    if (outro.length) op = outro;
  }
  // nada de repetir o último, nem o mesmo par em seguida; se não sobrar nada há 2 s, vale o que houver
  const [a, b, c] = L.historia;
  const novo = op.filter((g) => g !== a && !(g === b && a === c));
  if (novo.length || now() < L.livreEm + 40) op = novo;
  const peso = (g: string) => GOLPES[g].peso;
  let s = rand.next() * op.reduce((x, g) => x + peso(g), 0);
  for (const g of op) if ((s -= peso(g)) <= 0) return g;
  return undefined;
}

function anda(L: Luta, para: Vector3, vel: number): boolean {
  const q = clareia(L, para);
  const o = L.e.location;
  const d = distXZ(o, q);
  if (d < 0.4) return false;
  const r = rumo(o, q);
  const k = Math.min(vel, d);
  let p = clareia(L, { x: o.x + r.x * k, y: L.chao, z: o.z + r.z * k });
  // de frente para uma cobertura: contorna
  for (const a of [1.2, -1.2]) {
    if (distXZ(o, p) >= k * 0.5) break;
    p = clareia(L, { x: o.x + (r.x * Math.cos(a) - r.z * Math.sin(a)) * k, y: L.chao, z: o.z + (r.x * Math.sin(a) + r.z * Math.cos(a)) * k });
  }
  L.e.teleport(p);
  return true;
}

// ------------------------------------------------------------------ a troca
const proximo = (L: Luta) => {
  if (L.voltas < ORDEM.length) return ORDEM[L.voltas];
  const outros = ORDEM.filter((x) => x !== L.elemento);
  return outros[rand.int(0, outros.length - 1)];
};
export const pocaDe = (s: Sitio, el: number) => ponto(s, LABORATORIO.pocas[NOME_EL[el] as Elemento]);
function comecaTroca(L: Luta) {
  if (L.troca || L.elemento === EL.misto) return;
  corta(L);
  L.casca = 0;
  L.troca = { para: proximo(L), bebendo: false, ate: now() + 240, estrago: 0, atrasado: 0, limite: REGRAS.estraga * (L.estragadas ? 1.5 : 1) };
  anota("troca", L.troca.para);
  anota("aviso:troca");
  mostra(L, EST.anda);
  sound(dimDe(L), "block.beacon.deactivate", L.e.location, 2, 0.7);
}
function conduzTroca(L: Luta) {
  const T = L.troca!;
  const t = now();
  const poca = pocaDe(L.sitio, T.para);
  if (t % 6 === 0) poe(L.e, "fendas:converge", up(poca, 0.5), { color: COR[T.para], count: 10, radius: 1.6 });
  if (!T.bebendo) {
    // mancando: anda, para, anda
    const chegou = distXZ(L.e.location, clareia(L, poca)) < 0.6;
    if (!chegou && t < T.ate) {
      mostra(L, EST.anda);
      vira(L, poca);
      if (t % 14 < 10) anda(L, poca, 0.17);
      if (t % 14 === 0) sound(dimDe(L), "step.copper", L.e.location, 1.5, 0.6);
      return;
    }
    T.bebendo = true;
    T.ate = t + REGRAS.bebe;
    anota("bebe", T.para);
    mostra(L, EST.bebe);
    return;
  }
  if (t % 10 === 0) sound(dimDe(L), "random.drink", L.e.location, 1.5, 0.5);
  if (t % 8 === 0) L.arte.fio(dimDe(L), `ex_${NOME_EL[T.para] as Tom}_fio`, up(poca, 0.4), up(L.e.location, 1.4), 9, 2);
  for (let f = 0.2; f < 1; f += 0.3) poe(L.e, "fendas:mote", up(add(poca, mul({ x: L.e.location.x - poca.x, y: 0, z: L.e.location.z - poca.z }, f)), 0.6), { color: COR[T.para], count: 1, size: 0.2, life: 0.2, speed: 0.2 });
  if (t < T.ate) return;
  L.troca = undefined;
  L.voltas++;
  L.estragadas = 0;
  define(L, T.para);
  mostra(L, EST.idle);
  L.livreEm = t + 30;
  sound(dimDe(L), "respawn_anchor.charge", L.e.location, 2, 1);
  impacto(L, NOME_EL[T.para] as Tom, up(L.e.location, 1.8), 3);
  desenho(L, `ex_${NOME_EL[T.para]}_onda`, up(L.e.location, 0.1), { tam: 1.2 });
  poe(L.e, "fendas:burst", up(L.e.location, 1.8), { color: COR[T.para], count: 30, speed: 5, size: 0.2 });
}
function estraga(L: Luta) {
  if (!L.troca) return;
  L.troca = undefined;
  L.estragadas++;
  anota("troca:estragada");
  ocupa(L, EST.cansado, 80, true);
  L.trocaEm = now() + REGRAS.depoisDeEstragar;
  L.trocaNaVida = L.vida - health(L.e)!.effectiveMax * REGRAS.trocaVida;
  sound(dimDe(L), "random.fizz", L.e.location, 2, 0.6);
  impacto(L, "misto", up(L.e.location, 1.4), 2);
  poe(L.e, "fendas:smoke", up(L.e.location, 1.2), { color: [0.8, 0.8, 0.85, 0.8], count: 20, radius: 1, size: 0.7, speed: 1.2 });
}

// ------------------------------------------------------------------ cristais
function cristais(L: Luta) {
  const t = now();
  for (const el of ["fogo", "gelo", "raio"] as const) {
    const q = ponto(L.sitio, LABORATORIO.cristais[el]);
    const pronto = t >= (L.cristalEm[el] ?? 0);
    if (t % 10 === 0) {
      poe(L.e, "fendas:mote", up(q, 0.8), { color: COR[EL[el]], count: pronto ? 5 : 1, size: pronto ? 0.24 : 0.1, life: 0.6, speed: 0.2 });
      poe(L.e, "fendas:mote", up(pocaDe(L.sitio, EL[el]), 0.15), { color: COR[EL[el]], count: 3, size: 0.2, life: 0.6, speed: 0.1 });
    }
    if (!pronto || t < L.cristalGeral || L.troca || CRISTAL_CONTRA[L.elemento] !== el || distXZ(L.e.location, q) > REGRAS.cristalRaio) continue;
    L.cristalEm[el] = t + REGRAS.cristalVolta;
    L.cristalGeral = t + 200;
    anota("cristal:" + el);
    sound(dimDe(L), "random.glass", q, 2, 0.8);
    sound(dimDe(L), "item.trident.thunder", q, 0.8, 1);
    L.arte.fio(dimDe(L), `ex_${el}_fio`, up(q, 1), up(L.e.location, 1.6), 12, 2.4);
    impacto(L, el, up(L.e.location, 1.6), 3);
    poe(L.e, "fendas:burst", up(q, 1), { color: COR[EL[el]], count: 30, speed: 6, size: 0.2 });
    const h = health(L.e)!;
    h.setCurrentValue((L.vida = Math.max(Math.min(L.vida, piso(L, h.effectiveMax)), L.vida - h.effectiveMax * REGRAS.cristal)));
    L.casca = 0;
    ocupa(L, EST.cansado, 80, true);
  }
}

// ------------------------------------------------------------------ passo
const piso = (L: Luta, max: number) => (L.racha === 0 ? max * REGRAS.rachaEm : L.elemento !== EL.misto ? max * REGRAS.finalEm : 1);

function fases(L: Luta, max: number) {
  const f = L.vida / max;
  if (L.racha === 0 && f <= REGRAS.rachaEm + 0.001) {
    racha(L, 1);
    L.troca = undefined;
    ocupa(L, EST.luta, 40);
    L.abertaAte = now() + 40;
    titulo(L, "§7O vidro cede.");
    diz(L, "...não... eu... não...");
  } else if (L.racha === 1 && f <= REGRAS.finalEm + 0.001) {
    racha(L, 2);
    L.troca = undefined;
    semRastros(L);
    define(L, EL.misto);
    L.intocavelAte = now() + 30;
    ocupa(L, EST.luta, 30);
    titulo(L, "§7Já não cabe tudo ali.");
    diz(L, "...jun... to... não...");
  }
}

function conduz(L: Luta) {
  const t = now();
  const m = getMarks(L.e);
  if (t < m.stunUntil) {
    // postura quebrada: corta o golpe e abre a brecha; bebendo, estraga a troca
    if (L.troca) return estraga(L);
    if (L.golpe) {
      ocupa(L, EST.cansado, m.stunUntil - t, true);
      L.livreEm = m.stunUntil + 10;
    }
    return;
  }
  if (t < L.ocupadaAte) return;
  if (L.entrando) return sai(L);
  if (L.troca) return conduzTroca(L);
  if (experimentoTeste.pausa) return void mostra(L, EST.idle);
  if (L.elemento !== EL.misto && (t >= L.trocaEm || L.vida <= L.trocaNaVida)) return comecaTroca(L);
  const alvo = [...L.gente].sort((a, b) => distXZ(a.location, L.e.location) - distXZ(b.location, L.e.location))[0];
  if (!alvo) return;
  // quem voa ou se esconde na beira, fora do piso, o raio alcança
  const longe = L.gente.find((p) => noAlto(L.chao, p) || !noPiso(L.sitio, p.location, 1.5));
  if (longe && t >= L.livreEm && L.ultimo !== "cadeia") return usa(L, "cadeia", longe);
  if (t >= L.livreEm) {
    if (L.elemento === EL.gelo && !L.casca && t >= L.cascaEm && L.golpes >= 2) {
      L.cascaEm = t + REGRAS.cascaVolta;
      return cobre(L);
    }
    // depois do vidro rachado, a figura às vezes segura o corpo antes de um golpe
    if (L.racha && rand.next() < 0.18 && now() >= (L.recarga.luta ?? 0)) {
      L.recarga.luta = t + 260;
      anota("hesita");
      return ocupa(L, EST.luta, 24, true);
    }
    const vez = L.gente.length > 1 && rand.next() < 0.45 ? L.gente[rand.int(0, L.gente.length - 1)] : alvo;
    const g = escolheGolpe(L, vez);
    if (g) return usa(L, g, vez);
  }
  const d = distXZ(alvo.location, L.e.location);
  let andou = false;
  if (d > 2.1) andou = anda(L, add(alvo.location, mul(rumo(alvo.location, L.e.location), 1.7)), querPerto(L) ? REGRAS.passoAproxima : VELOCIDADE[L.elemento]);
  vira(L, alvo.location);
  mostra(L, andou ? EST.anda : EST.idle);
}

/** do tanque até o piso: enquanto não chega, nada o fere */
function sai(L: Luta) {
  const o = L.e.location;
  if (noPiso(L.sitio, o, -1)) {
    L.entrando = false;
    L.livreEm = now() + 20;
    return void mostra(L, EST.idle);
  }
  const m = LABORATORIO.meio - 2;
  const alvo = { x: o.x + (L.centro.x - o.x) * 0.1, y: L.chao, z: Math.min(L.centro.z + m, Math.max(L.centro.z - m, o.z)) };
  const r = rumo(o, alvo);
  vira(L, alvo);
  mostra(L, EST.anda);
  L.e.teleport(solo(L, { x: o.x + r.x * REGRAS.sai, y: L.chao, z: o.z + r.z * REGRAS.sai }));
  L.intocavelAte = now() + 2;
}

function corre(L: Luta) {
  const fila = L.fila;
  L.fila = [];
  const depois: typeof fila = [];
  const t = now();
  for (const s of fila) {
    if (s.t > t) depois.push(s);
    else if (s.vez === -1 || s.vez === L.vez) {
      try {
        s.f();
      } catch (e) {
        log("experimento: passo falhou", String(e), (e as Error).stack ?? "");
      }
    }
    if (L.fim) return;
  }
  L.fila = depois.concat(L.fila);
}

function passo(L: Luta) {
  const t = now();
  // parando: só o fim acontece
  if (L.caiu !== undefined) {
    corre(L);
    if (t - L.caiu >= 60) acaba(L, true);
    return;
  }
  if (!L.e.isValid || !living(L.e)) return acaba(L, false); // tirado do mundo por fora da luta
  L.gente = daArena(L.sitio, L.dimensao);
  if (!L.gente.length) {
    L.vazioDesde ??= t;
    if (t - L.vazioDesde >= REGRAS.abandono) acaba(L, false);
    return;
  }
  L.vazioDesde = undefined;
  for (const p of L.gente) L.participantes.add(p.id);
  if (t - L.ultimoDano >= REGRAS.parada) return acaba(L, false);
  if (L.gente.length > L.grupo && L.grupo < 6) {
    const n = Math.min(6, L.gente.length);
    ajusta(L.e, L.grupo, n);
    L.grupo = n;
    anota("grupo", n);
  }
  const h = health(L.e)!;
  L.vida = h.currentValue;
  if (L.vida <= 1.001) return para(L);
  fases(L, h.effectiveMax);
  if (L.elemento === EL.misto) {
    if (t % 20 === 0 && L.vida > h.effectiveMax * REGRAS.gastaAte) h.setCurrentValue((L.vida = Math.max(h.effectiveMax * REGRAS.gastaAte, L.vida - h.effectiveMax * REGRAS.gasta)));
    if (t % 5 === 0) poe(L.e, "fendas:burst", up(L.e.location, 1.9), { color: COR[1 + ((t / 5) % 3 | 0)], count: 6, speed: 4, size: 0.14 });
  } else if (t % 6 === 0) poe(L.e, "fendas:mote", up(L.e.location, 2), { color: COR[L.elemento], count: 4, size: 0.2, life: 0.4, speed: 0.6 });
  if (!L.casca && L.cascaArte) (L.arte.apaga(L.cascaArte), (L.cascaArte = undefined));
  if (L.casca && t >= L.cascaAte) {
    L.casca = 0;
    anota("casca:derrete");
    poe(L.e, "fendas:shards", up(L.e.location, 1.2), { color: COR[2], count: 12, radius: 0.8, speed: 1, size: 0.12 });
  }
  if (L.casca && t % 8 === 0) poe(L.e, "fendas:shards", up(L.e.location, 1.3), { color: COR[2], count: 6, radius: 1.1, speed: 0.2, size: 0.18 });
  corre(L);
  if (L.fim) return;
  passaRastros(L);
  cristais(L);
  const o = L.e.location;
  if (!L.entrando && (!noPiso(L.sitio, o, 0.5) || Math.abs(o.y - L.chao) > 4)) L.e.teleport(clareia(L, o));
  conduz(L);
  if (t >= L.vigiaEm) {
    L.vigiaEm = t + 10;
    vigia(L);
  }
}

// ------------------------------------------------------------------ dano nele
/**
 * Roda por último, com o dano já fechado. NÃO ler a vida da entidade aqui: dentro do beforeEvents o motor já a entrega com
 * o dano bruto descontado. A vida é `L.vida`, lida fora do evento a cada passo e descontada aqui golpe a golpe.
 */
depoisDasBarreiras.push((ev) => {
  if (!lutas.size) return;
  const alvo = ev.hurtEntity;
  const autor = ev.damageSource.damagingEntity;
  const causa = ev.damageSource.cause as string;
  if (causa === "override" || causa === "selfDestruct" || causa === "void") return;
  if (!alvo.hasTag(TAG)) {
    if (autor?.hasTag(TAG)) for (const L of lutas.values()) L.ultimoDano = now();
    return;
  }
  for (const L of lutas.values()) {
    if (L.e.id !== alvo.id) continue;
    const t = now();
    const nota = (motivo: string) => (experimentoTeste.golpe = { motivo, bruto: golpeAgora.bruto, dano: ev.cancel ? 0 : ev.damage, vida: L.vida });
    if (L.caiu !== undefined || t < L.intocavelAte) {
      ev.cancel = true;
      return void nota(L.caiu !== undefined ? "recusado: parando" : "recusado: ainda se erguendo");
    }
    L.ultimoDano = t;
    const porque: string[] = [];
    const vezes = (n: number, motivo: string) => ((ev.damage *= n), porque.push(motivo));
    if (L.casca > 0) {
      // a casca gasta com o golpe inteiro, e o corpo sente só um quarto
      L.casca -= ev.damage;
      vezes(REGRAS.casca, "casca");
      if (L.casca <= 0) {
        L.casca = 0.001;
        system.run(() => !L.fim && L.casca > 0 && L.caiu === undefined && quebraCasca(L));
      }
    } else if (t < L.abertaAte) vezes(1.25, "brecha");
    if (L.elemento === EL.misto) vezes(REGRAS.instavel, "instável");
    const max = health(alvo)!.effectiveMax;
    const chao = piso(L, max);
    if (ev.damage > L.vida - chao) {
      ev.damage = Math.max(0, L.vida - chao);
      porque.push("segurado no piso da fase");
    }
    // bebendo: cada golpe atrasa; bastante dano (as mangueiras, por trás, contam mais) estraga a troca
    const T = L.troca;
    if (T?.bebendo && autor?.typeId === "minecraft:player") {
      const r = rumo(L.e.location, autor.location);
      const atras = r.x * L.dir.x + r.z * L.dir.z < -0.3 && distXZ(autor.location, L.e.location) < 5;
      if (atras) porque.push("nas mangueiras");
      T.estrago += (ev.damage * (atras ? REGRAS.mangueiras : 1)) / max;
      const mais = Math.min(3, REGRAS.atraso - T.atrasado);
      T.atrasado += mais;
      T.ate += mais;
      if (T.estrago >= T.limite) system.run(() => !L.fim && L.troca === T && L.caiu === undefined && estraga(L));
    }
    nota("aceito" + (porque.length ? ": " + porque.join(", ") : ""));
    L.vida -= ev.damage;
    return;
  }
});

// ------------------------------------------------------------------ a alavanca
/** alguém mexeu num bloco: se for a alavanca de uma arena, o tanque grande quebra */
export function puxaAlavanca(p: Player, bloco: Vector3): boolean {
  for (const s of [...experimentoTeste.sitios, ...fontesDeSitios.flatMap((f) => f())]) {
    const a = ponto(s, LABORATORIO.alavanca);
    if (Math.floor(a.x) !== Math.floor(bloco.x) || Math.floor(a.y) !== Math.floor(bloco.y) || Math.floor(a.z) !== Math.floor(bloco.z)) continue;
    const r = now() < (quieto.get(s.key) ?? 0) && !experimentoTeste.sitios.includes(s) ? "O tanque está quieto. Volte daqui a pouco." : comeca(s, p.dimension.id);
    if (typeof r === "string") msg(p, "§7" + r);
    return true;
  }
  return false;
}

/** sem luta (mundo recarregado, chunk que voltou) o que sobrou sai */
function varre() {
  const minhas = new Set([...lutas.values()].map((L) => L.e.id));
  for (const e of world.getDimension("overworld").getEntities({ tags: [TAG] })) if (!minhas.has(e.id)) e.remove();
}

let ligado = false;
export function startExperimento() {
  if (ligado) return;
  ligado = true;
  system.runInterval(() => {
    for (const L of [...lutas.values()]) {
      try {
        passo(L);
      } catch (e) {
        log("experimento: luta falhou, desfeita", String(e), (e as Error).stack ?? "");
        acaba(L, false);
      }
    }
  }, 1);
  system.runInterval(() => {
    try {
      varre();
    } catch (e) {
      log("experimento: varrer", String(e));
    }
  }, 100);
  world.afterEvents.playerInteractWithBlock.subscribe((ev) => {
    if (experimentoTeste.sitios.length) puxaAlavanca(ev.player, ev.block.location);
  });
}
