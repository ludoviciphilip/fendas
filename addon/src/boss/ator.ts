/**
 * O Último Ator, chefe do anfiteatro (regras de docs/CHEFES.md). Três máscaras, três perguntas: no riso, você espera o golpe
 * de verdade?; no choro, onde você pisa?; na fúria, você mantém a calma? Começa quando alguém pisa na arena. Golpes em
 * boss/ator_golpes.ts, medidas do corpo em boss/ator_pontas.ts, arena em boss/ator_arena.ts. A IA do jogo não tem alvo: quem
 * anda e vira o corpo é o script. Depois de um reinício o que sobrou é varrido; só o descanso de 10 min fica gravado.
 */
import { Dimension, Entity, GameMode, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { depoisDasBarreiras, getMarks } from "../combat/combat";
import { xpDeChefe } from "../combat/xp";
import { saveData, worldGet, worldSet } from "../core/data";
import { add, danoDoMod, distXZ, golpeAgora, hashStr, health, living, log, mul, now, rand, rng, showTitle, sound, up } from "../core/util";
import { apaga } from "../core/vfx";
import { spawnMob } from "../realm/mobs";
import { entregaDoLugar } from "../magia/artefatos_dados";
import { voando } from "./antiaereo";
import { guinada, rumo } from "./irmas_golpes";
import { Arena, Mascara, acendeMascara, anfiteatros, arenaDe, gancho } from "./ator_arena";
import { ACAO, CLIPE, IMPACTO } from "./ator_pontas";
import { Corpo, GOLPES, REPERTORIO, TOM, anota, clareia, conduzPoca, conduzVoo, desenho, recolheVoo, em, mostra, secaPoca, solo, toca, vira } from "./ator_golpes";
import { abreNevoa, registraForma, vigiaArena } from "./nevoa";

export const TAG = "fendas_ator";
/** a figura sentada no palco, à espera: sem barra, sem família, intocável */
export const TAG_SENTADO = "fendas_ator_sentado";
export const RETALHO = "fendas:retalho_do_ator";
/** quem já venceu (abre o baú atrás do palco); nunca é apagada */
export const VENCEU = "fendas:venceu_ator";

export const REGRAS = {
  abandono: 200, // 10 s sem ninguém de pé na arena
  parada: 3600, // 3 min sem ninguém ferir ninguém
  vidaPorPessoa: 0.85,
  posturaPorPessoa: 0.6,
  /** blocos por passo do jogo, por fase (2,2 / 1,4 / 3,2 blocos por segundo) */
  passo: [0, 0.11, 0.07, 0.16],
  /** respiro depois de um golpe */
  respiro: [0, 14, 18, 8],
  fase2: 0.66,
  fase3: 0.33,
  /** a troca de máscara: sem sofrer dano por 3 s */
  troca: 60,
  /** na fúria, parado depois de todo golpe */
  brechaFuria: 40,
  /** castigo de quem fica longe ou se cura: no máximo um a cada 13 s */
  castigoEspera: 260,
  curaVista: 4,
  /** golpe "de perto" para a mesura */
  perto: 4.5,
  /** depois de dois golpes de longe ele só atira de novo perto ou passado este tempo */
  cacando: 60,
  quieto: 12000,
};
export const vidaPara = (n: number) => 1 + REGRAS.vidaPorPessoa * (Math.min(6, Math.max(1, n)) - 1);
const posturaPara = (n: number) => 1 + REGRAS.posturaPorPessoa * (Math.min(6, Math.max(1, n)) - 1);
function ajusta(e: Entity, de: number, para: number) {
  e.setDynamicProperty("fendas:hpmul", (Number(e.getDynamicProperty("fendas:hpmul") ?? 1) * vidaPara(para)) / vidaPara(de));
  e.setDynamicProperty("fendas:postmax", (Number(e.getDynamicProperty("fendas:postmax") ?? 200) * posturaPara(para)) / posturaPara(de));
}

export interface Luta extends Corpo {
  key: string;
  arena: Arena;
  id: string;
  dimensao: string;
  grupo: number;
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
  castigo?: string;
  castigoEm: number;
  ultimoCastigo?: string;
  distancias: number[];
  curaDe: Map<string, number>;
  antes: Map<string, Vector3>;
  /** o clipe curto de quem sentiu o golpe */
  sentiuAte: number;
  sentiuDeNovo: number;
}

const lutas = new Map<string, Luta>();
export const atorTeste = {
  lutas,
  /** arenas de teste; as do mundo vêm de anfiteatros() */
  arenas: [] as Arena[],
  pausa: false,
  /** começa sozinho quando alguém entra */
  auto: true,
  comeca: (A: Arena) => comeca(A),
  acaba: (L: Luta) => acaba(L, false),
  usa: (L: Luta, g: string, alvo: Player) => usa(L, g, alvo),
  muda: (L: Luta, fase: number) => muda(L, fase),
  castigo: (L: Luta, p: Player) => pune(L, p),
  /** o que o gancho decidiu no último golpe nele */
  golpe: undefined as undefined | { motivo: string; bruto: number; dano: number; vida: number },
  esquece: () => lutas.clear(),
  descansa: (key: string) => quietoAte(key) > world.getAbsoluteTime(),
  acorda: (key: string) => poeQuieto(key, undefined),
  cuida: () => cuida(),
  varre: () => varre(),
};

const quietos = () => worldGet<Record<string, number>>("ator_quieto", {});
const quietoAte = (key: string) => quietos()[key] ?? 0;
function poeQuieto(key: string, ate: number | undefined) {
  const q = quietos();
  if (ate === undefined) delete q[key];
  else q[key] = ate;
  worldSet("ator_quieto", q);
}

const dimDe = (L: { dimensao: string }) => world.getDimension(L.dimensao);
const daArena = (A: Arena, dimensao: string) =>
  world
    .getDimension(dimensao)
    .getPlayers({ location: A.center, maxDistance: A.raio + 18 })
    .filter((p) => living(p) && distXZ(p.location, A.center) <= A.raio + 0.5 && p.location.y > A.center.y - 4 && p.location.y < A.center.y + 16);

const NOME = "§6O Último Ator";
const LEGENDA = ["", "§7Abrem-se as cortinas.", "§7As luzes baixam.", "§7Não há mais plateia."];
function titulo(L: Luta, fase: number) {
  for (const p of L.gente) showTitle(p, NOME, { subtitle: LEGENDA[fase], fadeInDuration: 8, stayDuration: 40, fadeOutDuration: 12 });
}
/** a máscara de pedra da parede: a da fase acende, as outras apagam */
function acende(L: Luta, qual: Mascara | undefined) {
  anota("mascara:" + (qual ?? "apagada"));
  try {
    if (L.arena.sitio) acendeMascara(L.arena.sitio, qual);
  } catch (e) {
    log("ator: máscara de pedra", String(e));
  }
}
function anda(L: Luta, sim: boolean) {
  if (L.e.isValid && L.e.getProperty("fendas:anda") !== sim) L.e.setProperty("fendas:anda", sim);
}

/** começa a luta nesta arena; devolve o motivo quando não dá */
export function comeca(A: Arena, dimensao = "overworld"): string | Luta {
  if (lutas.has(A.key)) return "Ele já está em cena.";
  const dim = world.getDimension(dimensao);
  if (!dim.isChunkLoaded(A.center)) return "O lugar ainda está adormecido.";
  const gente = daArena(A, dimensao);
  if (!gente.length) return "Entre no anfiteatro.";
  for (const q of sentados(dim, A)) q.remove();
  const grupo = Math.max(1, Math.min(6, gente.length));
  const e = spawnMob(dim, "ator", A.inicio, { name: NOME });
  if (!e) return "Alguma coisa emperrou.";
  e.addTag(TAG);
  e.addTag("fendas_inimigo");
  e.triggerEvent("fendas:luta");
  e.setProperty("fendas:mascara", 0);
  ajusta(e, 1, grupo);
  const t = now();
  const L: Luta = {
    key: A.key,
    arena: A,
    id: "ator:" + A.key,
    dimensao,
    e,
    chao: A.center.y,
    centro: A.center,
    raio: A.raio,
    dir: { x: 0, y: 0, z: -1 },
    fase: 1,
    estado: -1,
    vez: 0,
    fila: [],
    zonas: [],
    batido: new Map(),
    gente,
    grupo,
    atordoado: 0,
    vida: health(e)!.currentValue,
    livreEm: t + CLIPE.intro + 10,
    ocupadaAte: t + CLIPE.intro,
    abertaAte: 0,
    intocavelAte: t + CLIPE.intro,
    historia: [],
    recarga: {},
    participantes: new Set(gente.map((p) => p.id)),
    ultimoDano: t,
    vigiaEm: 0,
    vel: new Map(),
    marcas: [],
    vivos: [],
    castigoEm: t + 260,
    distancias: [],
    curaDe: new Map(),
    antes: new Map(),
    sentiuAte: 0,
    sentiuDeNovo: 0,
  };
  lutas.set(A.key, L);
  acende(L, "riso");
  mostra(L, ACAO.intro);
  vira(L, A.center);
  em(L, CLIPE.intro, () => mostra(L, ACAO.livre));
  registraForma(L.id, { t: "circulo", x: A.center.x, z: A.center.z, r: A.raio, y0: A.center.y - 3, y1: A.center.y + 12, chao: A.center.y });
  vigia(L);
  sound(dim, "note.harp", e.location, 4, 0.5);
  em(L, 56, () => (desenho(L, "at_troca_riso", up(e.location, 1.8), 1), sound(dim, "mob.witch.celebrate", e.location, 2, 0.6)));
  anota("comeco", grupo);
  titulo(L, 1);
  log("ator: luta começa", A.key, "grupo", grupo);
  return L;
}

function vigia(L: Luta) {
  if (L.e.isValid) vigiaArena({ siteId: L.id, centro: L.centro, raio: L.raio, chefe: L.e, porta: L.arena.porta });
}
/** corta o golpe e tira tudo o que ele desenhou, inclusive a água */
function limpaTudo(L: Luta) {
  corta(L);
  L.fila = [];
  secaPoca(L);
  recolheVoo(L);
  L.idaAte = 0;
  L.zonas = [];
  for (const e of L.vivos) apaga(e);
  L.vivos = [];
}
function acaba(L: Luta, venceu: boolean) {
  if (L.fim) return;
  L.fim = true;
  if (!venceu) limpaTudo(L);
  acende(L, undefined);
  abreNevoa(L.id, venceu ? "vitória" : "luta desfeita");
  if (L.e.isValid) L.e.remove();
  lutas.delete(L.key);
  anota(venceu ? "vitoria" : "desfeita");
  log("ator:", venceu ? "vencido" : "luta desfeita", L.key);
}

function premia(L: Luta) {
  const todos = world.getAllPlayers().filter((p) => L.participantes.has(p.id));
  xpDeChefe(todos, "ator", 420, "O Último Ator");
  for (const p of todos) {
    if (!p.isValid) continue;
    const r = rng((hashStr(L.id + p.id) ^ now()) >>> 0);
    const itens = [new ItemStack(RETALHO, 1), new ItemStack("fendas:pena_celeste", r.int(14, 20)), new ItemStack("minecraft:diamond", r.int(2, 4)), new ItemStack("minecraft:emerald", r.int(4, 8))];
    const inv = p.getComponent("minecraft:inventory")?.container;
    for (const it of itens) {
      const sobra = inv?.addItem(it);
      if (!inv || sobra) p.dimension.spawnItem(sobra ?? it, p.location);
    }
    p.sendMessage("§6Um §eRetalho do Último Ato§6 ficou na sua mão.");
    // o Rosto do Último Ato: um por pessoa, na primeira vitória (quem já tem não ganha outro)
    if (entregaDoLugar(p, "ator")) anota("artefato:" + p.id);
    p.setDynamicProperty(VENCEU, true);
    saveData(p);
    anota("premio:" + p.id);
  }
}

/** o fim: a máscara cai e não há rosto atrás. O prêmio e o descanso são gravados aqui, uma vez só */
function morre(L: Luta) {
  limpaTudo(L);
  L.caiu = now();
  anota("morre");
  anda(L, false);
  mostra(L, ACAO.morte);
  poeQuieto(L.key, world.getAbsoluteTime() + REGRAS.quieto);
  sound(dimDe(L), "block.beacon.deactivate", L.e.location, 3, 0.5);
  em(L, 30, () => (desenho(L, "at_morte", up(L.e.location, 2.4), 1.2), sound(dimDe(L), "random.glass", L.e.location, 2, 0.5)));
  em(L, 66, () => desenho(L, "at_troca_riso", up(L.e.location, 1.2), 0.8));
  premia(L);
}

// ------------------------------------------------------------------ condução
function corta(L: Luta) {
  L.vez++;
  L.golpe = undefined;
  L.mesura = undefined;
  L.ocupadaAte = 0;
  // a água e as máscaras no ar não são do golpe: seguem
  L.zonas = L.zonas.filter((z) => z.oque === "poca_agua" || (!!L.voo && z.oque === "arremesso"));
  for (const e of L.marcas) apaga(e);
  L.marcas = [];
  L.fila = L.fila.filter((s) => s.vez === -1);
}
/** parado, sofrendo mais: a vez de quem bate */
function brecha(L: Luta, t: number) {
  anota("brecha", t);
  mostra(L, ACAO.livre);
  anda(L, false);
  L.abertaAte = L.ocupadaAte = L.livreEm = now() + t;
  const e = desenho(L, "at_brecha", up(L.e.location, 3.5), 1);
  em(L, Math.min(t, 58), () => apaga(e), true);
}

export function usa(L: Luta, g: string, alvo: Player) {
  const G = GOLPES[g];
  corta(L);
  anda(L, false);
  L.golpe = g;
  L.historia = [g, ...L.historia].slice(0, 3);
  L.sentiuAte = 0;
  anota("usa:" + g);
  if (G.recarga) L.recarga[g] = now() + G.recarga;
  const dura = G.faz(L, alvo) || G.dura;
  L.ocupadaAte = now() + dura;
  L.livreEm = Math.max(L.ocupadaAte + REGRAS.respiro[L.fase], L.idaAte ?? 0);
  em(L, dura, () => {
    L.golpe = undefined;
    mostra(L, ACAO.livre);
    const t = L.fase === 3 ? (G.solto ? 0 : REGRAS.brechaFuria) : G.brecha;
    if (t) brecha(L, t);
  });
}
/** feriram a mesura de perto */
function responde(L: Luta, quem: Player) {
  if (L.fim || L.caiu !== undefined || !living(quem) || L.golpe !== "mesura") return;
  usa(L, "resposta", quem);
}

const DE_LONGE = ["arremesso", "lagrimas", "poca"];
function escolheGolpe(L: Luta, alvo: Player): string | undefined {
  const d = distXZ(alvo.location, L.e.location);
  let op = REPERTORIO[L.fase].filter((g) => now() >= (L.recarga[g] ?? 0) && d <= GOLPES[g].longe && d >= (GOLPES[g].minimo ?? 0) && !(L.poca && GOLPES[g].chao) && !(L.voo && g === "arremesso"));
  // nunca o último de novo: espera o outro recarregar ou chega mais perto. Só depois de 5 s sem nada é que vale repetir
  const novo = op.filter((g) => g !== L.historia[0]);
  if (novo.length || now() < L.livreEm + 100) op = novo;
  const peso = (g: string) => GOLPES[g].peso * (d > 6 && (g === "estocada" || g === "mergulho" || g === "arremesso") ? 2 : 1);
  let s = rand.next() * op.reduce((x, g) => x + peso(g), 0);
  for (const g of op) if ((s -= peso(g)) <= 0) return g;
  return undefined;
}
/** com que ele castiga em cada máscara (no choro não há avanço: máscaras ou lágrimas, alternando) */
const CASTIGOS: Record<number, string[]> = { 1: ["estocada"], 2: ["arremesso", "lagrimas"], 3: ["mergulho", "estocada"] };
/** o castigo de quem ficou longe ou se curou: chega junto */
function ataca(L: Luta, alvo: Player): boolean {
  const punido = L.castigo ? L.gente.find((p) => p.id === L.castigo) : undefined;
  if (punido) {
    const d = distXZ(punido.location, L.e.location);
    const lista = L.fase === 3 && d < 3 ? [...CASTIGOS[3]].reverse() : CASTIGOS[L.fase];
    const op = lista.filter((g) => d <= GOLPES[g].longe && !(L.poca && GOLPES[g].chao) && !(L.voo && g === "arremesso"));
    if (!op.length) return false; // primeiro chega mais perto
    const outros = op.filter((g) => g !== L.historia[0]);
    // o último golpe só se repete se a máscara não tiver outro castigo
    const g = outros.find((x) => x !== L.ultimoCastigo) ?? outros[0] ?? (lista.length === 1 ? op[0] : undefined);
    if (g) {
      L.castigo = undefined;
      L.castigoEm = now() + REGRAS.castigoEspera;
      L.ultimoCastigo = g;
      anota("castigo:" + g);
      usa(L, g, punido);
      return true;
    }
  }
  const g = escolheGolpe(L, alvo);
  if (g) usa(L, g, alvo);
  return !!g;
}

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
    if (vida - (L.curaDe.get(p.id) ?? vida) >= REGRAS.curaVista) pune(L, p);
    L.curaDe.set(p.id, vida);
  }
  if (t % 20 || !L.gente.length) return;
  const perto = [...L.gente].sort((a, b) => distXZ(a.location, L.e.location) - distXZ(b.location, L.e.location))[0];
  L.distancias = [...L.distancias, distXZ(perto.location, L.e.location)].slice(-6);
  if (L.distancias.length === 6 && Math.min(...L.distancias) > 8) pune(L, perto);
}
function pune(L: Luta, p: Player) {
  if (now() < L.castigoEm) return;
  L.castigoEm = now() + REGRAS.castigoEspera;
  L.castigo = p.id;
  L.distancias = [];
}

// ------------------------------------------------------------------ fases
function muda(L: Luta, fase: number) {
  limpaTudo(L);
  L.fase = fase;
  L.recarga = {};
  L.historia = [];
  L.distancias = [];
  L.castigo = undefined;
  L.abertaAte = 0;
  L.sentiuAte = 0;
  anota("fase", fase);
  anda(L, false);
  L.intocavelAte = L.ocupadaAte = now() + REGRAS.troca;
  L.livreEm = L.ocupadaAte + 10;
  toca(L, fase === 2 ? ACAO.troca_choro : ACAO.troca_furia);
  sound(dimDe(L), "item.armor.equip_leather", L.e.location, 4, 0.6);
  em(L, IMPACTO.troca, () => {
    const tom = TOM[fase];
    L.e.setProperty("fendas:mascara", fase - 1);
    acende(L, tom);
    desenho(L, `at_troca_${tom === "furia" ? "furia" : "choro"}`, up(L.e.location, 1.8), 1.4);
    sound(dimDe(L), fase === 2 ? "bubble.down" : "random.glass", L.e.location, 4, 0.6);
    sound(dimDe(L), fase === 2 ? "mob.ghast.moan" : "mob.ravager.roar", L.e.location, 3, fase === 2 ? 0.7 : 0.9);
  });
  em(L, REGRAS.troca, () => mostra(L, ACAO.livre));
  titulo(L, fase);
}
const piso = (L: Luta, max: number) => (L.fase === 1 ? max * REGRAS.fase2 : L.fase === 2 ? max * REGRAS.fase3 : 1);

// ------------------------------------------------------------------ passo
function caminha(L: Luta, para: Vector3, vel: number): boolean {
  const q = clareia(L, para);
  const o = L.e.location;
  const d = distXZ(o, q);
  if (d < 0.3) return false;
  const r = rumo(o, q);
  const k = Math.min(vel, d);
  const n = { x: o.x + r.x * k, y: L.chao, z: o.z + r.z * k };
  // saindo do assento ele está além da folga de sempre: anda para dentro, sem salto
  L.e.teleport(distXZ(n, L.centro) < distXZ(o, L.centro) ? solo(L, n) : clareia(L, n));
  return true;
}

function conduz(L: Luta) {
  const t = now();
  const m = getMarks(L.e);
  if (t < m.stunUntil && L.atordoado !== m.stunUntil && t >= L.intocavelAte) {
    // postura quebrada: corta o que fazia, cai de joelho e sofre mais
    L.atordoado = m.stunUntil;
    anota("quebrado");
    const dura = Math.max(CLIPE.abalo, m.stunUntil - t);
    corta(L);
    recolheVoo(L);
    anda(L, false);
    toca(L, ACAO.abalo);
    L.abertaAte = L.ocupadaAte = L.livreEm = t + dura;
    const e = desenho(L, "at_brecha", up(L.e.location, 2.6), 1);
    em(L, Math.min(dura, 58), () => apaga(e), true);
    em(L, dura, () => mostra(L, ACAO.livre));
    return;
  }
  if (t < L.ocupadaAte) return;
  const alvo = [...L.gente].sort((a, b) => distXZ(a.location, L.e.location) - distXZ(b.location, L.e.location))[0];
  if (!alvo) return;
  if (atorTeste.pausa) return void (anda(L, false), mostra(L, t < L.sentiuAte ? ACAO.hit : ACAO.livre));
  const alto = L.gente.find((p) => p.location.y > L.chao + 3.5 || voando(p));
  if (alto && t >= L.livreEm && !L.voo && L.historia[0] !== "arremesso") return usa(L, "arremesso", alto);
  const d = distXZ(alvo.location, L.e.location);
  const cacando = L.historia.length > 1 && DE_LONGE.includes(L.historia[0]) && DE_LONGE.includes(L.historia[1]) && d > 5 && t < L.livreEm + REGRAS.cacando;
  if (t >= L.livreEm && (!cacando || L.castigo)) {
    const vez = L.gente.length > 1 && rand.next() < 0.4 ? L.gente[rand.int(0, L.gente.length - 1)] : alvo;
    if (ataca(L, vez)) return;
  }
  let andou = false;
  if (d > 2.4) andou = caminha(L, add(alvo.location, mul(rumo(alvo.location, L.e.location), 2)), REGRAS.passo[L.fase]);
  vira(L, alvo.location);
  anda(L, andou);
  mostra(L, t < L.sentiuAte ? ACAO.hit : ACAO.livre);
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
        log("ator: passo falhou", String(e), (e as Error).stack ?? "");
      }
    }
    if (L.fim) return;
  }
  L.fila = depois.concat(L.fila);
}

function passo(L: Luta) {
  const t = now();
  if (L.caiu !== undefined) {
    corre(L);
    if (t - L.caiu >= CLIPE.morte + 10) acaba(L, true);
    return;
  }
  if (!L.e.isValid || !living(L.e)) return void (log("ator: sumiu ou morreu por fora da luta"), acaba(L, false));
  L.gente = daArena(L.arena, L.dimensao);
  if (!L.gente.length) {
    L.vazioDesde ??= t;
    if (t - L.vazioDesde >= REGRAS.abandono) return acaba(L, false);
    return;
  }
  L.vazioDesde = undefined;
  for (const p of L.gente) L.participantes.add(p.id);
  if (t - L.ultimoDano >= REGRAS.parada) return void (log("ator: luta parada"), acaba(L, false));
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
  observa(L);
  corre(L);
  if (L.fim) return;
  conduzPoca(L);
  conduzVoo(L);
  L.zonas = L.zonas.filter((z) => z.ate > t);
  const o = L.e.location;
  if (L.golpe !== "mergulho" && (distXZ(o, L.centro) > L.raio - 0.4 || Math.abs(o.y - L.chao) > 2) && t >= L.intocavelAte) L.e.teleport(clareia(L, o));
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
  const causa = ev.damageSource.cause as string;
  if (causa === "override" || causa === "selfDestruct" || causa === "void") return;
  if (alvo.hasTag(TAG_SENTADO)) return void (ev.cancel = true); // sentado, nada o toca
  if (!lutas.size) return;
  const autor = ev.damageSource.damagingEntity;
  if (!alvo.hasTag(TAG)) {
    for (const L of lutas.values()) if (autor?.id === L.e.id) L.ultimoDano = now();
    return;
  }
  for (const L of lutas.values()) {
    if (L.e.id !== alvo.id) continue;
    const t = now();
    const nota = (motivo: string) => (atorTeste.golpe = { motivo, bruto: golpeAgora.bruto, dano: ev.cancel ? 0 : ev.damage, vida: L.vida });
    if (L.caiu !== undefined || t < L.intocavelAte) {
      ev.cancel = true;
      return void nota(L.caiu !== undefined ? "recusado: caindo" : "recusado: em cena");
    }
    L.ultimoDano = t;
    const porque: string[] = [];
    if (t < L.abertaAte) (ev.damage *= 1.25), porque.push("brecha");
    const chao = piso(L, health(alvo)!.effectiveMax);
    if (ev.damage > L.vida - chao) {
      ev.damage = Math.max(0, L.vida - chao);
      porque.push("segurado no piso da fase");
    }
    nota("aceito" + (porque.length ? ": " + porque.join(", ") : ""));
    L.vida -= ev.damage;
    const jogador = autor?.typeId === "minecraft:player";
    // a mesura: só golpe de perto, de arma na mão (tiro e magia à distância não contam)
    if (L.mesura && t < L.mesura.ate && jogador && causa === "entityAttack" && !ev.damageSource.damagingProjectile && !danoDoMod.tiro && distXZ(autor!.location, alvo.location) <= REGRAS.perto) {
      L.mesura = undefined;
      system.run(() => responde(L, autor as Player));
    } else if (jogador && !L.golpe && t >= L.ocupadaAte && t >= L.sentiuDeNovo) {
      L.sentiuAte = t + CLIPE.hit;
      L.sentiuDeNovo = t + 40;
    }
    return;
  }
});

// ------------------------------------------------------------------ quando começa
export const todasAsArenas = (): Arena[] => [...atorTeste.arenas, ...anfiteatros().map(arenaDe)];
const marcaDe = (A: Arena) => `ator_palco:${A.key}`;
const sentados = (dim: Dimension, A: Arena) => dim.getEntities({ tags: [marcaDe(A), TAG_SENTADO] });
/** uma figura só por arena: senta se falta, sai se há luta ou descanso; a que sobrou (mundo recarregado) é reaproveitada */
function senta(dim: Dimension, A: Arena, vazio: boolean) {
  const [quem, ...mais] = sentados(dim, A);
  mais.forEach((e) => e.remove());
  if (vazio) return void quem?.remove();
  let e = quem;
  if (!e) {
    e = dim.spawnEntity("fendas:ator", A.inicio);
    e.addTag(TAG_SENTADO);
    e.addTag(marcaDe(A));
  } else if (distXZ(e.location, A.inicio) > 0.3 || Math.abs(e.location.y - A.inicio.y) > 1.5) e.teleport(A.inicio);
  e.setRotation(guinada(rumo(A.inicio, A.center)));
  e.setProperty("fendas:acao", ACAO.espera);
  e.setProperty("fendas:mascara", 0);
  e.setProperty("fendas:anda", false);
  e.setProperty("fendas:sem_mascaras", false);
}
/** quem chega perto vê a figura; quem pisa na arena começa o espetáculo */
function cuida() {
  const dim = world.getDimension("overworld");
  varre();
  for (const A of todasAsArenas()) {
    try {
      if (!dim.isChunkLoaded(A.inicio) || !dim.getPlayers({ location: A.inicio, maxDistance: 96 }).length) continue;
      const vazio = lutas.has(A.key) || quietoAte(A.key) > world.getAbsoluteTime();
      senta(dim, A, vazio);
      if (vazio || !atorTeste.auto) continue;
      const entrou = daArena(A, "overworld").some((p) => p.getGameMode() !== GameMode.Spectator && distXZ(p.location, A.center) <= A.raio - 2 && Math.abs(p.location.y - A.center.y) < 3);
      if (entrou) comeca(A);
    } catch (e) {
      log("ator: arena", A.key, String(e));
    }
  }
}
/** sem luta (mundo recarregado, chunk que voltou) o que sobrou de pé sai; figura de arena que sumiu, também */
function varre() {
  const dim = world.getDimension("overworld");
  const meus = new Set([...lutas.values()].map((L) => L.e.id));
  for (const e of dim.getEntities({ tags: [TAG] })) if (!meus.has(e.id)) e.remove();
  const palcos = new Set(todasAsArenas().map(marcaDe));
  for (const e of dim.getEntities({ tags: [TAG_SENTADO] })) if (!e.getTags().some((m) => palcos.has(m))) e.remove();
}

let ligado = false;
export function startAtor() {
  if (ligado) return;
  ligado = true;
  gancho.podeAbrir = (p) => p.getDynamicProperty(VENCEU) === true;
  system.runInterval(() => {
    for (const L of [...lutas.values()]) {
      try {
        passo(L);
      } catch (e) {
        log("ator: luta falhou, desfeita", String(e), (e as Error).stack ?? "");
        acaba(L, false);
      }
    }
  }, 1);
  system.runInterval(() => cuida(), 20);
  system.runInterval(() => {
    try {
      varre();
    } catch (e) {
      log("ator: varrer", String(e));
    }
  }, 100);
}
