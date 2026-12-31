/**
 * O Reitor, chefe da ala em ruínas da Academia (regras de docs/CHEFES.md). Ele espera sentado no salão do fundo; a luta
 * começa quando alguém mexe na vela diante do trono. Três fases, uma escola de magia por fase; as velas acesas nele contam
 * de longe em que ponto a luta está. Golpes em boss/reitor_golpes.ts, medidas em boss/reitor_pontas.ts.
 * Nada é gravado: depois de um reinício o que sobrou é varrido e a próxima tentativa é com vida cheia.
 */
import { entregaDoLugar } from "../magia/artefatos_dados";
import { Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { CONQUISTA } from "../build/fontes";
import { depoisDasBarreiras, getMarks } from "../combat/combat";
import { getRT } from "../combat/state";
import { xpDeChefe } from "../combat/xp";
import { saveData } from "../core/data";
import { add, dealDamage, distXZ, golpeAgora, hashStr, health, living, log, msg, mul, now, rand, rng, showTitle, sound, up, vidaNoGolpe } from "../core/util";
import { apaga as tiraDesenho } from "../core/vfx";
import { premioDoChefe } from "../magia/supremas";
import { premioDoReitor } from "../realm/trajes";
import { leva } from "../magia/vfx_segue";
import { spawnMob } from "../realm/mobs";
import { TAG_GUARDA, academias, alaEmLuta, pontoNoMundo } from "../world/academia";
import { ACADEMIA } from "../world/academia_dados";
import { voando } from "./antiaereo";
import { rumo } from "./irmas_golpes";
import { FOLGA_LUTA, Porta, abreNevoa, registraForma, vigiaArena } from "./nevoa";
import { CADEIAS, Corpo, DANO, EST, GOLPES, IMPACTO, LUZ, MEIO, REPERTORIO, anota, clareia, desenho, enfeite, particulas, em, mostra, ponta, redondo, toca, tomDe, vira } from "./reitor_golpes";

export const TAG = "fendas_reitor";
/** o Reitor sentado, à espera, e a vela diante dele */
export const TAG_SENTADO = "fendas_reitor_sentado";
export const VELA = "fendas:reitor_vela";
export const CERA = "fendas:cera_do_reitor";

export const REGRAS = {
  abandono: 200, // 10 s sem ninguém de pé na arena
  parada: 3600, // 3 min sem ninguém ferir ninguém
  vidaPorPessoa: 0.85,
  posturaPorPessoa: 0.6,
  /** blocos por passo do jogo, por fase: perto ele anda; a mais de `longe` blocos ele corre (o jogador anda a 0,216) */
  passo: [0, 0.07, 0.08, 0.1],
  corre: [0, 0.17, 0.19, 0.24],
  longe: 6,
  /** respiro depois de um golpe solto, e entre os golpes de uma sequência */
  respiro: [0, 10, 8, 4],
  emenda: 2,
  /** chance de começar uma sequência em vez de um golpe só */
  cadeia: [0, 0.45, 0.55, 0.7],
  /** brecha no fim de uma sequência */
  brechaCadeia: 30,
  /** cura de uma vez que ele castiga, e o descanso entre dois castigos */
  curaVista: 4,
  castigoEspera: 260,
  /** fração de vida em que começa a fase 2 e a 3 */
  fase2: 0.66,
  fase3: 0.3,
  /** velas acesas no começo de cada fase e o mínimo a que os golpes a levam */
  velas: [0, 8, 4, 0],
  velasMin: [0, 5, 1, 0],
  /** golpe forte: pesado, carregado, técnica, ou que tire ao menos esta fração da vida */
  forte: 0.015,
  /** uma vela só se apaga com dano juntado (0.16.7): esta fração da vida; um golpe conta no máximo `velaTeto` */
  velaDano: 0.1,
  velaTeto: 0.03,
  /** golpe fraco junta só esta parte; parado este tempo sem feri-lo, o juntado se perde */
  velaFraco: 0.5,
  velaSolta: 160,
  velaEspera: 200,
  /** por vela apagada na fase, ele sofre tanto a mais */
  porVela: 0.06,
  janela: 60,
  canto: 100,
  cantoDepois: 160,
  cantoEspera: 500,
  /** fração da vida que, tirada durante o canto, o interrompe */
  cantoCorta: 0.02,
  cantoCura: 0.03,
  perguntaPrimeira: 340,
  perguntaEntre: [480, 660],
  /** até responder */
  perguntaTempo: 40,
  /** tempo de parar, antes de "parado" valer */
  perguntaParar: 18,
  perguntaSaida: 3,
  perguntaJanela: 80,
  morre: 70,
  /** depois de vencido, o trono fica vazio um tempo (só nas arenas do mundo) */
  quieto: 12000,
};
export const vidaPara = (n: number) => 1 + REGRAS.vidaPorPessoa * (Math.min(6, Math.max(1, n)) - 1);
const posturaPara = (n: number) => 1 + REGRAS.posturaPorPessoa * (Math.min(6, Math.max(1, n)) - 1);
function ajusta(e: Entity, de: number, para: number) {
  e.setDynamicProperty("fendas:hpmul", (Number(e.getDynamicProperty("fendas:hpmul") ?? 1) * vidaPara(para)) / vidaPara(de));
  e.setDynamicProperty("fendas:postmax", (Number(e.getDynamicProperty("fendas:postmax") ?? 200) * posturaPara(para)) / posturaPara(de));
}

export interface Sitio {
  key: string;
  /** centro do salão, na altura em que se pisa */
  center: Vector3;
  /** a academia a que pertence (os guardas dela não renascem durante a luta) */
  ala?: string;
}
export const tronoDe = (s: Sitio): Vector3 => ({ x: s.center.x, y: s.center.y, z: s.center.z + 7 });
export const velaDe = (s: Sitio): Vector3 => ({ x: s.center.x, y: s.center.y, z: s.center.z + 4 });
/** as duas passagens de 5 x 5: a da frente (galeria) e a do fundo (santuário) */
export function portasDe(s: Sitio): Porta[] {
  const c = s.center;
  return [c.z - MEIO.z - 1, c.z + MEIO.z].map((z) => {
    const min = { x: Math.floor(c.x - 2), y: Math.floor(c.y), z: Math.floor(z + 0.01) };
    return { min, max: { x: min.x + 4, y: min.y + 4, z: min.z }, eixo: "x" as const };
  });
}
export function sitioDaAcademia(a: { key: string; center: Vector3 }): Sitio {
  const A = ACADEMIA.arena;
  const q = pontoNoMundo(a.center, { dx: A.x0, dy: A.y0, dz: A.z0 });
  return { key: "acad_" + a.key, ala: a.key, center: { x: q.x + (A.x1 - A.x0 + 1) / 2, y: q.y, z: q.z + (A.z1 - A.z0 + 1) / 2 } };
}

export type Resposta = "parado" | "sair" | "agachar";
export const PERGUNTAS: Record<Resposta, string> = { parado: "Parado.", sair: "Para fora.", agachar: "Abaixe-se." };
interface Pergunta {
  tipo: Resposta;
  alvo: Player;
  desde: number;
  ate: number;
  onde: Vector3;
  /** onde estava quando "parado" passou a valer */
  fixo?: Vector3;
  errou: boolean;
  giz?: Entity;
}

export interface Luta extends Corpo {
  key: string;
  sitio: Sitio;
  id: string;
  dimensao: string;
  grupo: number;
  fase: number;
  velas: number;
  velaEm: number;
  /** dano juntado para a próxima vela (fração da vida) e quando entrou o último */
  brasa: number;
  brasaEm: number;
  /** em canto: até quando e quanto já tiraram dele nele */
  canto?: { ate: number; dano: number };
  cantoEm: number;
  pergunta?: Pergunta;
  perguntaEm: number;
  ultimaPergunta?: Resposta;
  /** quem está pagando uma resposta errada neste instante */
  cobrando?: string;
  atordoado: number;
  /** vida lida fora do evento de dano (dentro dele o motor mente) */
  vida: number;
  livreEm: number;
  ocupadaAte: number;
  intocavelAte: number;
  golpe?: string;
  /** os últimos golpes, do mais novo ao mais velho */
  historia: string[];
  recarga: Record<string, number>;
  participantes: Set<string>;
  vazioDesde?: number;
  ultimoDano: number;
  vigiaEm: number;
  caiu?: number;
  fim?: boolean;
  /** o que falta da sequência em andamento */
  seq: string[];
  /** a última sequência começada, e se o golpe atual é de uma */
  cadeia?: string;
  emCadeia: boolean;
  /** quem ele vai castigar: curou na frente dele ou ficou sempre à mesma distância */
  castigo?: Player;
  castigoEm: number;
  distancias: number[];
  curaDe: Map<string, number>;
  antes: Map<string, Vector3>;
}

const lutas = new Map<string, Luta>();
const quieto = new Map<string, number>();
export const reitorTeste = {
  lutas,
  quieto,
  /** arenas de teste; as das academias do mundo vêm sozinhas */
  sitios: [] as Sitio[],
  pausa: false,
  comeca: (s: Sitio) => comeca(s),
  acaba: (L: Luta) => acaba(L, false),
  usa: (L: Luta, g: string, alvo: Player) => usa(L, g, alvo),
  /** começa uma sequência, como a IA faz */
  cadeia: (L: Luta, c: string[], alvo: Player) => ((L.seq = c.slice(1)), (L.emCadeia = true), (L.livreEm = 0), usa(L, c[0], alvo)),
  pergunta: (L: Luta, tipo: Resposta, alvo: Player) => pergunta(L, alvo, tipo),
  apaga: (L: Luta) => apaga(L),
  canta: (L: Luta) => canta(L),
  muda: (L: Luta, fase: number) => muda(L, fase),
  /** o que o gancho decidiu no último golpe nele */
  golpe: undefined as undefined | { motivo: string; bruto: number; dano: number; vida: number },
  esquece: () => lutas.clear(),
  cuida: () => cuidaSalas(),
  varre: () => varre(),
};

const dimDe = (L: { dimensao: string }) => world.getDimension(L.dimensao);
export function caixaDe(s: Sitio) {
  return { x0: s.center.x - MEIO.x, x1: s.center.x + MEIO.x, z0: s.center.z - MEIO.z, z1: s.center.z + MEIO.z };
}
const naArena = (s: Sitio, p: Vector3, folga = 0) => {
  const c = caixaDe(s);
  return p.x >= c.x0 - folga && p.x <= c.x1 + folga && p.z >= c.z0 - folga && p.z <= c.z1 + folga && p.y > s.center.y - 4 && p.y < s.center.y + 16;
};
const daArena = (s: Sitio, dimensao: string) =>
  world.getDimension(dimensao).getPlayers({ location: s.center, maxDistance: 30 }).filter((p) => living(p) && naArena(s, p.location, FOLGA_LUTA));

/** uma fala de professor para quem está na sala */
function diz(L: Luta, texto: string) {
  anota("fala");
  for (const p of L.gente) msg(p, "§7§o" + texto);
}
function titulo(L: Luta, sub: string) {
  for (const p of L.gente) showTitle(p, "§5O Reitor", { subtitle: sub, fadeInDuration: 8, stayDuration: 40, fadeOutDuration: 12 });
}
function acende(L: Luta, n: number) {
  L.velas = n;
  if (L.e.isValid) L.e.setProperty("fendas:velas", n);
  anota("velas", n);
}

/** começa a luta nesta sala; devolve o motivo quando não dá */
export function comeca(s: Sitio, dimensao = "overworld"): string | Luta {
  if (lutas.has(s.key)) return "Ele já está acordado.";
  const dim = world.getDimension(dimensao);
  if (!dim.isChunkLoaded(s.center)) return "O lugar ainda está adormecido.";
  const gente = daArena(s, dimensao);
  if (!gente.length) return "Entre no salão.";
  const grupo = Math.max(1, Math.min(6, gente.length));
  const e = spawnMob(dim, "reitor", tronoDe(s), { name: "§5O Reitor" });
  if (!e) return "Alguma coisa emperrou.";
  for (const q of sentados(dim, s)) q.remove();
  e.addTag(TAG);
  e.addTag("fendas_inimigo");
  e.triggerEvent("fendas:luta");
  e.setProperty("fendas:fase", 1);
  ajusta(e, 1, grupo);
  const t = now();
  const L: Luta = {
    key: s.key,
    sitio: s,
    id: "reitor:" + s.key,
    dimensao,
    e,
    chao: s.center.y,
    centro: s.center,
    dir: { x: 0, y: 0, z: -1 },
    estado: -1,
    vez: 0,
    fila: [],
    zonas: [],
    batido: new Map(),
    gente,
    grupo,
    fase: 1,
    velas: 8,
    velaEm: t + 60,
    brasa: 0,
    brasaEm: 0,
    cantoEm: 0,
    perguntaEm: t + REGRAS.perguntaPrimeira,
    atordoado: 0,
    vida: health(e)!.currentValue,
    livreEm: t + 80,
    ocupadaAte: t + 52,
    abertaAte: 0,
    intocavelAte: t + 52,
    historia: [],
    recarga: {},
    participantes: new Set(gente.map((p) => p.id)),
    ultimoDano: t,
    vigiaEm: 0,
    vel: new Map(),
    marcas: [],
    seq: [],
    emCadeia: false,
    castigoEm: t + 200,
    distancias: [],
    curaDe: new Map(),
    antes: new Map(),
  };
  lutas.set(s.key, L);
  if (s.ala) alaEmLuta.add(s.ala);
  acende(L, 8);
  mostra(L, EST.acorda);
  vira(L, velaDe(s));
  em(L, 52, () => mostra(L, EST.idle));
  registraForma(L.id, { t: "caixa", ...caixaDe(s), y0: s.center.y - 3, y1: s.center.y + 12, chao: s.center.y });
  vigia(L);
  apagaVela(dim, s);
  sound(dim, "block.bell.hit", e.location, 4, 0.4);
  anota("comeco", grupo);
  titulo(L, "§7A aula começa.");
  desenho(L, "rt_paginas_luz", up(e.location, 1.8), 2.4);
  diz(L, "Sentem-se.");
  log("reitor: luta começa", s.key, "grupo", grupo);
  return L;
}

function vigia(L: Luta) {
  if (L.e.isValid) vigiaArena({ siteId: L.id, centro: L.centro, raio: 16, chefe: L.e, portas: portasDe(L.sitio) });
}
function acaba(L: Luta, venceu: boolean) {
  if (L.fim) return;
  L.fim = true;
  L.fila = [];
  L.zonas = [];
  limpa(L);
  L.pergunta = undefined;
  abreNevoa(L.id, venceu ? "vitória" : "luta desfeita");
  if (L.e.isValid) {
    if (!venceu) enfeite(L.e, "fendas:smoke", up(L.e.location, 1.5), { color: [0.3, 0.25, 0.4, 0.8], count: 20, radius: 1, size: 0.8, speed: 0.6 });
    L.e.remove();
  }
  lutas.delete(L.key);
  if (L.sitio.ala) alaEmLuta.delete(L.sitio.ala);
  if (venceu) quieto.set(L.key, now() + REGRAS.quieto);
  anota(venceu ? "vitoria" : "desfeita");
  log("reitor:", venceu ? "vencido" : "luta desfeita", L.key);
}

function premia(L: Luta) {
  xpDeChefe(world.getAllPlayers().filter((p) => L.participantes.has(p.id)), "reitor", 420, "O Reitor");
  for (const id of L.participantes) {
    const p = world.getAllPlayers().find((x) => x.id === id);
    if (!p?.isValid) continue;
    const r = rng((hashStr(L.id + p.id) ^ now()) >>> 0);
    const itens = [new ItemStack(CERA, 1), new ItemStack("fendas:pena_celeste", r.int(14, 20)), new ItemStack("minecraft:diamond", r.int(2, 4)), new ItemStack("minecraft:emerald", r.int(4, 8))];
    const inv = p.getComponent("minecraft:inventory")?.container;
    for (const it of itens) {
      const sobra = inv?.addItem(it);
      if (!inv || sobra) p.dimension.spawnItem(sobra ?? it, p.location);
    }
    msg(p, "§6A §eCera que Não Esfria§6 ficou na sua mão.");
    if (CONQUISTA.ligada) premioDoChefe(p, "reitor");
    entregaDoLugar(p, "reitor");
    premioDoReitor(p);
    saveData(p);
    anota("premio:" + p.id);
  }
}

/** o fim: as raízes largam o trono, e some */
function morre(L: Luta) {
  corta(L);
  L.fila = [];
  L.caiu = now();
  L.pergunta = undefined;
  L.canto = undefined;
  anota("morre");
  // o clipe "morre" apaga a última chama: tem de haver uma
  acende(L, Math.max(1, L.velas));
  mostra(L, EST.morre);
  sound(dimDe(L), "block.beacon.deactivate", L.e.location, 3, 0.5);
  for (let t = 1; t < REGRAS.morre - 16; t += 18) em(L, t, () => desenho(L, "rt_paginas_luz", up(L.e.location, 1.5), 2));
  for (let t = 6; t < REGRAS.morre; t += 10)
    em(L, t, () => enfeite(L.e, "fendas:smoke", up(L.e.location, 2.5 - t / 40), { color: [0.3, 0.25, 0.4, 0.6], count: 6, radius: 0.8, size: 0.6, speed: 0.3 }));
  em(L, 24, () => diz(L, "...Dispensados."));
  premia(L);
}

// ------------------------------------------------------------------ condução
function corta(L: Luta) {
  L.vez++;
  L.golpe = undefined;
  L.canto = undefined;
  L.ocupadaAte = 0;
  L.zonas = [];
  limpa(L);
  L.fila = L.fila.filter((s) => s.vez === -1);
}
/** tira os avisos desenhados do chão */
function limpa(L: Luta) {
  for (const e of L.marcas) tiraDesenho(e);
  L.marcas = [];
}
function fimDaSequencia(L: Luta) {
  L.seq = [];
  L.emCadeia = false;
}
/** parado, sofrendo mais: a vez de quem bate */
function brecha(L: Luta, t: number) {
  anota("brecha");
  mostra(L, EST.cansado);
  L.abertaAte = L.ocupadaAte = L.livreEm = now() + t;
  desenho(L, "rt_brecha", up(ponta(L, "coroa"), 0.3), 1.2);
  em(L, t, () => mostra(L, EST.idle));
}
/** pose longa: cansado, mudando de fase */
function ocupa(L: Luta, estado: number, t: number, aberta = false) {
  corta(L);
  fimDaSequencia(L);
  toca(L, estado);
  L.ocupadaAte = L.livreEm = now() + t;
  if (aberta) {
    L.abertaAte = now() + t;
    desenho(L, "rt_brecha", up(ponta(L, "coroa"), 0.3), 1.2);
  }
  em(L, t, () => mostra(L, EST.idle));
}

export function usa(L: Luta, g: string, alvo: Player) {
  const G = GOLPES[g];
  corta(L);
  L.golpe = g;
  particulas.golpe = g;
  L.historia = [g, ...L.historia].slice(0, 3);
  anota("usa:" + g);
  if (G.recarga) L.recarga[g] = now() + G.recarga;
  const dura = G.faz(L, alvo) || G.dura;
  L.ocupadaAte = now() + dura;
  L.livreEm = L.ocupadaAte + (L.seq.length ? REGRAS.emenda : REGRAS.respiro[L.fase]);
  em(L, dura, () => {
    L.golpe = undefined;
    mostra(L, EST.idle);
    if (L.seq.length) return;
    const t = G.brecha ?? (L.emCadeia ? REGRAS.brechaCadeia : 0);
    L.emCadeia = false;
    if (t) brecha(L, t);
  });
}
function escolheGolpe(L: Luta, alvo: Player): string | undefined {
  const d = distXZ(alvo.location, L.e.location);
  let op = REPERTORIO[L.fase].filter((g) => now() >= (L.recarga[g] ?? 0) && d <= GOLPES[g].longe && d >= (GOLPES[g].minimo ?? 0));
  // nada de repetir o último, nem o mesmo par em seguida; se não sobrar nada há 2 s, vale o que houver
  const [a, b, c] = L.historia;
  const novo = op.filter((g) => g !== a && !(g === b && a === c));
  if (novo.length || now() < L.livreEm + 40) op = novo;
  // de longe, o que aproxima e o que castiga a distância pesam o dobro
  const peso = (g: string) => GOLPES[g].peso * (d > REGRAS.longe && (g === "folheada" || g === "ditado") ? 2 : 1);
  let s = rand.next() * op.reduce((x, g) => x + peso(g), 0);
  for (const g of op) if ((s -= peso(g)) <= 0) return g;
  return undefined;
}
/** estes golpes, em seguida, fariam o jogador ver o mesmo par duas vezes? */
export function repetePar(historia: string[], seq: string[]): boolean {
  const [a, b, c] = historia;
  return seq[0] === b && (a === c || seq[1] === a);
}
/** uma sequência da fase que comece ao alcance e não repita a anterior nem o par que acabou de sair */
function escolheCadeia(L: Luta, alvo: Player): string[] | undefined {
  const d = distXZ(alvo.location, L.e.location);
  const op = CADEIAS[L.fase].filter((c) => {
    const g = c[0];
    return c.join() !== L.cadeia && !repetePar(L.historia, c) && g !== L.historia[0] && now() >= (L.recarga[g] ?? 0) && (g === "folheada" || d <= GOLPES[g].longe);
  });
  if (!op.length) return undefined;
  const c = op[rand.int(0, op.length - 1)];
  L.cadeia = c.join();
  return [...c];
}
/** o que ele emenda depois de reaparecer junto de quem o provocou */
const CASTIGOS: Record<number, string[]> = { 1: ["reguada", "falsa"], 2: ["eco", "suspensas"], 3: ["chicote", "falsa"] };
/** o próximo golpe: o que falta da sequência, o castigo, uma sequência nova ou um golpe só */
function ataca(L: Luta, alvo: Player): boolean {
  if (L.seq.length) {
    let g = L.seq.shift()!;
    // quem abriu distância no meio da sequência é alcançado: perto ele reaparece junto, longe manda as marcas
    const d = distXZ(alvo.location, L.e.location);
    if (d > GOLPES[g].longe) g = d > 9 || L.historia[0] === "folheada" ? "ditado" : "folheada";
    if (g !== L.historia[0] && !repetePar(L.historia, [g])) {
      usa(L, g, alvo);
      return true;
    }
    // a troca faria o jogador ver o mesmo de novo: larga a sequência e escolhe outra coisa
    L.seq = [];
  }
  let c: string[] | undefined;
  const castigado = L.castigo && L.gente.find((p) => p.id === L.castigo!.id);
  if (castigado) {
    anota("castigo");
    alvo = castigado;
    const outros = CASTIGOS[L.fase].filter((g) => !repetePar(L.historia, ["folheada", g]));
    const depois = outros.length ? outros[rand.int(0, outros.length - 1)] : CASTIGOS[L.fase][rand.int(0, 1)];
    c = distXZ(alvo.location, L.e.location) > REGRAS.longe ? (repetePar(L.historia, ["ditado", "folheada"]) ? ["ditado"] : ["ditado", "folheada"]) : ["folheada", depois];
    L.castigo = undefined;
    if (c[0] === L.historia[0]) c.shift();
  } else if (rand.next() < REGRAS.cadeia[L.fase]) c = escolheCadeia(L, alvo);
  if (c) {
    L.seq = c.slice(1);
    L.emCadeia = true;
    usa(L, c[0], alvo);
    return true;
  }
  const g = escolheGolpe(L, alvo);
  if (g) usa(L, g, alvo);
  return !!g;
}

/** quanto cada um andou neste passo (a mira adiantada usa), quem curou e quem não muda de distância */
function observa(L: Luta) {
  const t = now();
  for (const p of L.gente) {
    const q = p.location;
    const a = L.antes.get(p.id);
    let x = a ? q.x - a.x : 0,
      z = a ? q.z - a.z : 0;
    // um teleporte não é correria
    if (Math.hypot(x, z) > 0.8) x = z = 0;
    const v = L.vel.get(p.id) ?? { x: 0, y: 0, z: 0 };
    L.vel.set(p.id, { x: v.x * 0.6 + x * 0.4, y: 0, z: v.z * 0.6 + z * 0.4 });
    L.antes.set(p.id, { ...q });
    const vida = health(p)?.currentValue ?? 0;
    if (vida - (L.curaDe.get(p.id) ?? vida) >= REGRAS.curaVista && distXZ(q, L.e.location) < 16) pune(L, p);
    L.curaDe.set(p.id, vida);
  }
  if (t % 20 || !L.gente.length) return;
  const perto = [...L.gente].sort((a, b) => distXZ(a.location, L.e.location) - distXZ(b.location, L.e.location))[0];
  L.distancias = [...L.distancias, distXZ(perto.location, L.e.location)].slice(-7);
  const d = L.distancias;
  if (d.length === 7 && (Math.min(...d) > 8 || Math.max(...d) - Math.min(...d) < 1.5)) pune(L, perto);
}
function pune(L: Luta, p: Player) {
  if (now() < L.castigoEm) return;
  L.castigoEm = now() + REGRAS.castigoEspera;
  L.castigo = p;
  L.distancias = [];
}

function anda(L: Luta, para: Vector3, vel: number): boolean {
  const q = clareia(L, para);
  const o = L.e.location;
  const d = distXZ(o, q);
  if (d < 0.4) return false;
  const r = rumo(o, q);
  const k = Math.min(vel, d);
  L.e.teleport(clareia(L, { x: o.x + r.x * k, y: L.chao, z: o.z + r.z * k }));
  return true;
}

// ------------------------------------------------------------------ velas
/** uma vela se apaga: ele sente, e há uma brecha */
function apaga(L: Luta): boolean {
  if (L.velas <= REGRAS.velasMin[L.fase] || L.caiu !== undefined) return false;
  L.brasa = 0;
  acende(L, L.velas - 1);
  anota("vela:apagada", L.velas);
  L.velaEm = now() + REGRAS.velaEspera;
  L.cantoEm = Math.max(L.cantoEm, now() + REGRAS.cantoDepois);
  const q = ponta(L, "coroa");
  sound(dimDe(L), "random.fizz", L.e.location, 2, 1.3);
  sound(dimDe(L), "block.bell.hit", L.e.location, 2, 1.7);
  enfeite(L.e, "fendas:smoke", q, { color: [0.75, 0.75, 0.78, 0.9], count: 10, radius: 0.4, size: 0.35, speed: 1.2 });
  L.pergunta = undefined;
  ocupa(L, EST.cansado, REGRAS.janela, true);
  return true;
}
/** o canto longo que reacende; bater o bastante o interrompe */
function canta(L: Luta) {
  corta(L);
  fimDaSequencia(L);
  L.canto = { ate: now() + REGRAS.canto, dano: 0 };
  L.ocupadaAte = L.livreEm = now() + REGRAS.canto + 10;
  anota("canto");
  anota("aviso:canto");
  mostra(L, EST.canta);
  sound(dimDe(L), "note.harp", L.e.location, 4, 0.5);
  const roda = desenho(L, "rt_canto", L.e.location, 1);
  if (roda) L.marcas.push(roda);
}
function conduzCanto(L: Luta) {
  const C = L.canto!;
  const t = now();
  if (C.dano >= REGRAS.cantoCorta) {
    anota("canto:interrompido");
    L.cantoEm = t + REGRAS.cantoEspera;
    sound(dimDe(L), "random.glass", L.e.location, 2, 0.6);
    diz(L, "Silêncio!");
    return ocupa(L, EST.cansado, REGRAS.janela + 10, true);
  }
  if (t % 10 === 0) {
    sound(dimDe(L), "note.harp", L.e.location, 4, 0.5 + ((REGRAS.canto - (C.ate - t)) / REGRAS.canto) * 0.9);
    desenho(L, "rt_clarao_luz", ponta(L, "coroa"), 0.8);
  }
  if (t < C.ate) return;
  L.canto = undefined;
  limpa(L);
  L.cantoEm = t + REGRAS.cantoEspera;
  acende(L, Math.min(REGRAS.velas[L.fase], L.velas + 1));
  anota("vela:reacesa", L.velas);
  const h = health(L.e)!;
  const teto = L.fase === 1 ? h.effectiveMax : h.effectiveMax * REGRAS.fase2;
  h.setCurrentValue((L.vida = Math.min(teto, L.vida + h.effectiveMax * REGRAS.cantoCura)));
  sound(dimDe(L), "fire.ignite", L.e.location, 3, 1);
  enfeite(L.e, "fendas:burst", ponta(L, "coroa"), { color: LUZ, count: 12, speed: 2, size: 0.2 });
  L.ocupadaAte = 0;
  L.livreEm = t + 20;
  mostra(L, EST.idle);
}

// ------------------------------------------------------------------ a pergunta
function pergunta(L: Luta, alvo: Player, tipo?: Resposta) {
  if (L.pergunta) return;
  const opcoes = (Object.keys(PERGUNTAS) as Resposta[]).filter((x) => x !== L.ultimaPergunta);
  const q = tipo ?? opcoes[rand.int(0, opcoes.length - 1)];
  const t = now();
  corta(L);
  fimDaSequencia(L);
  L.ultimaPergunta = q;
  L.pergunta = { tipo: q, alvo, desde: t, ate: t + REGRAS.perguntaTempo, onde: { ...alvo.location }, errou: false };
  L.ocupadaAte = L.livreEm = t + REGRAS.perguntaTempo + 16;
  anota("pergunta:" + q);
  anota("aviso:pergunta");
  vira(L, alvo.location);
  toca(L, EST.aponta);
  em(L, IMPACTO.aponta, () => desenho(L, `rt_clarao_${tomDe(L)}`, ponta(L, "aponta"), 1.2));
  // a resposta em giz sobre a cabeça; "para fora" também marca o círculo
  const giz = desenho(L, `rt_marca_${q === "agachar" ? "abaixar" : q}`, up(alvo.location, 2.3), 1);
  if (giz) L.marcas.push(giz);
  L.pergunta.giz = giz;
  if (q === "sair") redondo(L, "luz", alvo.location, REGRAS.perguntaSaida, REGRAS.perguntaTempo);
  sound(dimDe(L), "note.bass", L.e.location, 4, 0.6);
  sound(dimDe(L), "note.bell", alvo.location, 1.5, q === "parado" ? 0.7 : q === "sair" ? 1.1 : 1.5);
  showTitle(alvo, "§eVocê.", { subtitle: "§f" + PERGUNTAS[q], fadeInDuration: 0, stayDuration: 34, fadeOutDuration: 6 });
  for (const p of L.gente) if (p.id !== alvo.id) msg(p, `§7§oA ${alvo.name}: ${PERGUNTAS[q]}`);
}
function conduzPergunta(L: Luta) {
  const q = L.pergunta!;
  const t = now();
  if (!q.alvo.isValid || !living(q.alvo) || !L.gente.some((p) => p.id === q.alvo.id)) {
    L.pergunta = undefined;
    L.ocupadaAte = 0;
    return void mostra(L, EST.idle);
  }
  leva(q.giz, up(q.alvo.location, 2.3));
  if (q.tipo === "parado" && t >= q.desde + REGRAS.perguntaParar) {
    q.fixo ??= { ...q.alvo.location };
    if (Math.hypot(q.alvo.location.x - q.fixo.x, q.alvo.location.y - q.fixo.y, q.alvo.location.z - q.fixo.z) > 0.6) q.errou = true;
  }
  if (t < q.ate) return;
  L.pergunta = undefined;
  limpa(L);
  L.perguntaEm = t + rand.int(REGRAS.perguntaEntre[0], REGRAS.perguntaEntre[1]) + (L.fase === 3 ? 220 : 0);
  const certo = q.tipo === "parado" ? !q.errou : q.tipo === "sair" ? distXZ(q.alvo.location, q.onde) > REGRAS.perguntaSaida : q.alvo.isSneaking;
  if (certo) {
    anota("resposta:certa");
    sound(dimDe(L), "random.orb", q.alvo.location, 1, 1.2);
    diz(L, "Correto.");
    return ocupa(L, EST.cansado, REGRAS.perguntaJanela, true);
  }
  anota("resposta:errada");
  diz(L, "Errado.");
  sound(dimDe(L), "item.trident.thunder", q.alvo.location, 0.5, 1.8);
  desenho(L, `rt_impacto_${tomDe(L)}`, up(q.alvo.location, 1), 1.2);
  const cobra = Math.min(DANO.errou, (health(q.alvo)?.currentValue ?? 0) - 1);
  if (cobra > 0) {
    L.cobrando = q.alvo.id;
    dealDamage(q.alvo, cobra, undefined, "magic");
    L.cobrando = undefined;
  }
  L.ocupadaAte = 0;
  L.livreEm = t + 24;
  mostra(L, EST.idle);
}

// ------------------------------------------------------------------ fases
const FALA = ["", "", "Atenção ao relógio.", "...Chega."];
const LEGENDA = ["", "", "§7A aula continua.", "§7As velas se foram."];
function muda(L: Luta, fase: number) {
  corta(L);
  L.fila = [];
  L.pergunta = undefined;
  L.fase = fase;
  L.brasa = 0;
  L.recarga = {};
  L.historia = [];
  L.distancias = [];
  L.e.setProperty("fendas:fase", fase);
  anota("fase", fase);
  acende(L, REGRAS.velas[fase]);
  L.intocavelAte = now() + 40;
  L.cantoEm = now() + REGRAS.cantoEspera;
  L.velaEm = now() + 60;
  L.perguntaEm = now() + REGRAS.perguntaPrimeira;
  ocupa(L, EST.muda, 40);
  sound(dimDe(L), "random.fizz", L.e.location, 3, 0.6);
  sound(dimDe(L), "block.bell.hit", L.e.location, 4, 0.3);
  enfeite(L.e, "fendas:smoke", ponta(L, "coroa"), { color: [0.7, 0.7, 0.75, 0.9], count: 20, radius: 0.6, size: 0.45, speed: 1.4 });
  desenho(L, `rt_paginas_${tomDe(L)}`, up(L.e.location, 1.8), 2.6);
  desenho(L, `rt_onda_${tomDe(L)}`, up(L.e.location, 0.1), 1.5);
  titulo(L, LEGENDA[fase]);
  diz(L, FALA[fase]);
}
const piso = (L: Luta, max: number) => (L.fase === 1 ? max * REGRAS.fase2 : L.fase === 2 ? max * REGRAS.fase3 : 1);

// ------------------------------------------------------------------ passo
function conduz(L: Luta) {
  const t = now();
  const m = getMarks(L.e);
  if (t < m.stunUntil) {
    // postura quebrada: apaga uma vela (se ainda houver o que apagar), corta o que fazia e abre a brecha
    if (L.atordoado !== m.stunUntil) {
      L.atordoado = m.stunUntil;
      anota("quebrado");
      L.pergunta = undefined;
      L.velaEm = 0;
      if (!apaga(L)) ocupa(L, EST.cansado, Math.max(REGRAS.janela, m.stunUntil - t), true);
    }
    return;
  }
  if (L.canto) return conduzCanto(L);
  if (L.pergunta) return conduzPergunta(L);
  const alvo = [...L.gente].sort((a, b) => distXZ(a.location, L.e.location) - distXZ(b.location, L.e.location))[0];
  if (t < L.ocupadaAte) {
    // enquanto conjura de longe, continua vindo
    if (alvo && L.golpe && GOLPES[L.golpe].anda && distXZ(alvo.location, L.e.location) > 2.6) anda(L, alvo.location, REGRAS.passo[L.fase]);
    return;
  }
  if (reitorTeste.pausa) return void mostra(L, EST.idle);
  if (!alvo) return;
  // quem voa a lanterna alcança
  const alto = L.gente.find((p) => p.location.y > L.chao + 3.5 || voando(p));
  if (alto && t >= L.livreEm && L.historia[0] !== "lanterna") return (fimDaSequencia(L), usa(L, "lanterna", alto));
  if (t >= L.livreEm) {
    if (!L.seq.length) {
      if (L.velas < REGRAS.velas[L.fase] && t >= L.cantoEm) return canta(L);
      if (t >= L.perguntaEm) return pergunta(L, L.gente[rand.int(0, L.gente.length - 1)]);
    }
    const vez = !L.seq.length && L.gente.length > 1 && rand.next() < 0.45 ? L.gente[rand.int(0, L.gente.length - 1)] : alvo;
    if (ataca(L, vez)) return;
  }
  const d = distXZ(alvo.location, L.e.location);
  const corre = d > REGRAS.longe;
  let andou = false;
  if (d > 2.6) andou = anda(L, add(alvo.location, mul(rumo(alvo.location, L.e.location), 2.2)), (corre ? REGRAS.corre : REGRAS.passo)[L.fase]);
  vira(L, alvo.location);
  mostra(L, andou ? (corre || L.fase === 3 ? EST.corre : EST.anda) : EST.idle);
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
        log("reitor: passo falhou", String(e), (e as Error).stack ?? "");
      }
    }
    if (L.fim) return;
  }
  L.fila = depois.concat(L.fila);
}

/** os guardas da ala ficam fora do salão enquanto a luta dura */
function barraGuardas(L: Luta) {
  for (const g of dimDe(L).getEntities({ tags: [TAG_GUARDA], location: L.centro, maxDistance: 40 })) {
    if (!naArena(L.sitio, g.location, 1)) continue;
    const posto = g.getDynamicProperty("fendas:acad_posto") as Vector3 | undefined;
    g.teleport(posto && !naArena(L.sitio, posto, 1) ? posto : { x: L.centro.x, y: L.chao, z: L.centro.z - MEIO.z - 3 });
    anota("guarda:fora");
  }
}

function passo(L: Luta) {
  const t = now();
  // caindo: só o fim acontece
  if (L.caiu !== undefined) {
    corre(L);
    if (t - L.caiu >= REGRAS.morre) acaba(L, true);
    return;
  }
  if (!L.e.isValid || !living(L.e)) return void (log("reitor: sumiu ou morreu por fora da luta"), acaba(L, false)); // tirado do mundo por fora da luta
  L.gente = daArena(L.sitio, L.dimensao);
  if (!L.gente.length) {
    L.pergunta = undefined;
    L.vazioDesde ??= t;
    if (t - L.vazioDesde >= REGRAS.abandono) log("reitor: ninguém de pé na arena por", t - L.vazioDesde, "ticks"), acaba(L, false);
    return;
  }
  L.vazioDesde = undefined;
  for (const p of L.gente) L.participantes.add(p.id);
  if (t - L.ultimoDano >= REGRAS.parada) return void (log("reitor: luta parada"), acaba(L, false));
  if (L.gente.length > L.grupo && L.grupo < 6) {
    const n = Math.min(6, L.gente.length);
    ajusta(L.e, L.grupo, n);
    L.grupo = n;
    anota("grupo", n);
  }
  const h = health(L.e)!;
  L.vida = h.currentValue;
  if (L.vida <= 1.001) return morre(L);
  const f = L.vida / h.effectiveMax;
  if (L.fase === 1 && f <= REGRAS.fase2 + 0.001) muda(L, 2);
  else if (L.fase === 2 && f <= REGRAS.fase3 + 0.001) muda(L, 3);
  if (L.fase === 3 && t % 8 === 0) enfeite(L.e, "fendas:smoke", up(L.e.location, 0.4), { color: [0.2, 0.08, 0.3, 0.8], count: 4, radius: 1.2, size: 0.6, speed: 0.4 });
  if (t % 5 === 0) barraGuardas(L);
  observa(L);
  corre(L);
  if (L.fim) return;
  L.zonas = L.zonas.filter((z) => z.ate > t);
  const o = L.e.location;
  if (!naArena(L.sitio, o, -0.5) || Math.abs(o.y - L.chao) > 4) L.e.teleport(clareia(L, o));
  conduz(L);
  if (t >= L.vigiaEm) {
    L.vigiaEm = t + 10;
    vigia(L);
  }
}

// ------------------------------------------------------------------ dano
/**
 * Roda por último, com o dano já fechado. NÃO ler a vida da entidade aqui: dentro do beforeEvents o motor já a entrega com
 * o dano bruto descontado. A vida dele é `L.vida`, lida fora do evento a cada passo e descontada aqui golpe a golpe.
 */
depoisDasBarreiras.push((ev) => {
  const alvo = ev.hurtEntity;
  const autor = ev.damageSource.damagingEntity;
  const causa = ev.damageSource.cause as string;
  if (causa === "override" || causa === "selfDestruct" || causa === "void") return;
  if (alvo.hasTag(TAG_SENTADO)) return void (ev.cancel = true); // sentado, nada o toca
  if (!lutas.size) return;
  if (!alvo.hasTag(TAG)) {
    for (const L of lutas.values()) {
      // a resposta errada dói, mas não mata
      if (L.cobrando === alvo.id) ev.damage = Math.min(ev.damage, Math.max(0, vidaNoGolpe(alvo) - 1));
      // os guardas não entram na luta nem de longe
      if (autor?.hasTag(TAG_GUARDA) && L.gente.some((p) => p.id === alvo.id)) return void (ev.cancel = true);
      if (autor?.id === L.e.id) L.ultimoDano = now();
    }
    return;
  }
  for (const L of lutas.values()) {
    if (L.e.id !== alvo.id) continue;
    const t = now();
    const nota = (motivo: string) => (reitorTeste.golpe = { motivo, bruto: golpeAgora.bruto, dano: ev.cancel ? 0 : ev.damage, vida: L.vida });
    if (L.caiu !== undefined || t < L.intocavelAte) {
      ev.cancel = true;
      return void nota(L.caiu !== undefined ? "recusado: caindo" : "recusado: levantando");
    }
    L.ultimoDano = t;
    const porque: string[] = [];
    const vezes = (n: number, motivo: string) => ((ev.damage *= n), porque.push(motivo));
    if (t < L.abertaAte) vezes(1.25, "brecha");
    const apagadas = REGRAS.velas[L.fase] - L.velas;
    if (apagadas > 0) vezes(1 + REGRAS.porVela * apagadas, "velas apagadas");
    const max = health(alvo)!.effectiveMax;
    const chao = piso(L, max);
    const golpe = ev.damage;
    if (ev.damage > L.vida - chao) {
      ev.damage = Math.max(0, L.vida - chao);
      porque.push("segurado no piso da fase");
    }
    nota("aceito" + (porque.length ? ": " + porque.join(", ") : ""));
    L.vida -= ev.damage;
    if (L.canto) L.canto.dano += golpe / max;
    else if (autor?.typeId === "minecraft:player" && t >= L.velaEm && t >= L.abertaAte && !L.pergunta && L.velas > REGRAS.velasMin[L.fase]) {
      const r = getRT(autor as Player);
      const forte = t <= r.heavyUntil || (r.especial !== undefined && t <= r.especial.ate) || golpe >= max * REGRAS.forte;
      if (t - L.brasaEm > REGRAS.velaSolta) L.brasa = 0;
      L.brasaEm = t;
      L.brasa += Math.min(REGRAS.velaTeto, golpe / max) * (forte ? 1 : REGRAS.velaFraco);
      if (L.brasa >= REGRAS.velaDano) {
        L.brasa = 0;
        L.velaEm = t + REGRAS.velaEspera;
        system.run(() => !L.fim && apaga(L));
      }
    }
    return;
  }
});

// ------------------------------------------------------------------ o trono parado e a vela
const marcaDe = (s: Sitio) => `reitor_sala:${s.key}`;
const sentados = (dim: import("@minecraft/server").Dimension, s: Sitio) => dim.getEntities({ tags: [marcaDe(s), TAG_SENTADO] });
const velas = (dim: import("@minecraft/server").Dimension, s: Sitio) => dim.getEntities({ type: VELA, tags: [marcaDe(s)] });
function apagaVela(dim: import("@minecraft/server").Dimension, s: Sitio) {
  for (const v of velas(dim, s)) v.setProperty("fendas:acesa", 0);
}
export const todasAsSalas = (): Sitio[] => [...reitorTeste.sitios, ...academias().map(sitioDaAcademia)];

/** onde não há luta, o Reitor está sentado com a vela acesa diante dele */
function cuidaSalas() {
  const dim = world.getDimension("overworld");
  for (const s of todasAsSalas()) {
    try {
      const onde = tronoDe(s);
      if (!dim.isChunkLoaded(onde) || !dim.getPlayers({ location: onde, maxDistance: 96 }).length) continue;
      const luta = lutas.has(s.key);
      const vazio = now() < (quieto.get(s.key) ?? 0);
      let [vela, ...sobra] = velas(dim, s);
      sobra.forEach((e) => e.remove());
      if (!vela) {
        vela = dim.spawnEntity(VELA, velaDe(s));
        vela.addTag(marcaDe(s));
        vela.nameTag = "§6Vela";
      } else if (distXZ(vela.location, velaDe(s)) > 0.3) vela.teleport(velaDe(s));
      vela.setProperty("fendas:acesa", luta || vazio ? 0 : 1);
      if (!luta && !vazio && now() % 40 < 20) enfeite(vela, "fendas:mote", up(velaDe(s), 0.8), { color: LUZ, count: 2, size: 0.14, life: 0.8, speed: 0.1 });
      const [quem, ...mais] = sentados(dim, s);
      mais.forEach((e) => e.remove());
      if (luta || vazio) quem?.remove();
      else if (!quem) {
        const e = dim.spawnEntity("fendas:reitor", onde);
        e.addTag(TAG_SENTADO);
        e.addTag(marcaDe(s));
        e.setRotation({ x: 0, y: 180 });
        e.setProperty("fendas:fase", 1);
        e.setProperty("fendas:velas", 8);
        e.setProperty("fendas:estado", EST.idle);
      } else if (distXZ(quem.location, onde) > 0.3) quem.teleport(onde);
    } catch (e) {
      log("reitor: sala", s.key, String(e));
    }
  }
}

/** mexeram na vela: se houver sala para ela, ele acorda */
export function tocaVela(p: Player, vela: Entity): boolean {
  const s = todasAsSalas().find((q) => vela.hasTag(marcaDe(q)));
  if (!s) return false;
  const r = now() < (quieto.get(s.key) ?? 0) ? "A vela está fria. Volte daqui a pouco." : comeca(s, p.dimension.id);
  if (typeof r === "string") msg(p, "§7" + r);
  return true;
}

/** sem luta (mundo recarregado, chunk que voltou) o que sobrou de pé sai; trono e vela de sala que sumiu (teste), também */
function varre() {
  const minhas = new Set([...lutas.values()].map((L) => L.e.id));
  const dim = world.getDimension("overworld");
  for (const e of dim.getEntities({ tags: [TAG] })) if (!minhas.has(e.id)) e.remove();
  const salas = new Set(todasAsSalas().map(marcaDe));
  for (const e of [...dim.getEntities({ tags: [TAG_SENTADO] }), ...dim.getEntities({ type: VELA })]) if (!e.getTags().some((m) => salas.has(m))) e.remove();
}

let ligado = false;
export function startReitor() {
  if (ligado) return;
  ligado = true;
  system.runInterval(() => {
    for (const L of [...lutas.values()]) {
      try {
        passo(L);
      } catch (e) {
        log("reitor: luta falhou, desfeita", String(e), (e as Error).stack ?? "");
        acaba(L, false);
      }
    }
  }, 1);
  system.runInterval(() => cuidaSalas(), 20);
  system.runInterval(() => {
    try {
      varre();
    } catch (e) {
      log("reitor: varrer", String(e));
    }
  }, 100);
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    if (ev.target.typeId !== VELA) return;
    ev.cancel = true;
    const p = ev.player,
      vela = ev.target;
    system.run(() => vela.isValid && p.isValid && tocaVela(p, vela));
  });
}
