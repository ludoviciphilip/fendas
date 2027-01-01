import { Player, system, world } from "@minecraft/server";
import { log, msg } from "./util";

export type AttrKey = "vig" | "fol" | "men" | "for" | "des" | "int" | "fe" | "pre";
export const ATTR_KEYS: AttrKey[] = ["vig", "fol", "men", "for", "des", "int", "fe", "pre"];
export const ATTR_NAMES: Record<AttrKey, string> = {
  vig: "Vigor",
  fol: "Fôlego",
  men: "Mente",
  for: "Força",
  des: "Destreza",
  int: "Intelecto",
  fe: "Fé",
  pre: "Presságio",
};

export interface Quest {
  id: string;
  type: "caca" | "coleta" | "exploracao" | "nomeado" | "expedicao";
  giver: string;
  title: string;
  desc: string;
  target: string; // tipo de mob, item, ilha, id do nomeado, nível mínimo
  need: number;
  have: number;
  rewardXp: number;
  rewardPenas: number;
  rewardKey: number; // 0 = sem chave; >0 = nível da chave
  chain: number; // profundidade na cadeia
  done: boolean;
}

/** índices das opções do corpo (listas em realm/corpos_dados.ts): porte e altura 0..2 */
export interface CorpoFendas {
  porte: number;
  altura: number;
  pele: number;
  rosto: number;
  olhos: number;
  tatuagem: number; // 0 = nenhuma
}

export interface PlayerData {
  /** lua escolhida no conjunto da Rainha (magia/rainha_lua.ts) */
  rainha?: "radiante" | "sangue";
  v: number;
  cls: string; // "" = sem classe
  race: string; // "" = sem raça (escolhe no Emblema)
  rep: Record<string, number>; // reputação por raça (0..100)
  ofi: Record<string, { lvl: number; xp: number }>; // ofícios
  mestre: string; // ofício de Mestre ("" = nenhum)
  mestreTroca: number; // quantas vezes trocou de Mestre
  ofOff: string[]; // técnicas desligadas ("lenhador:3")
  lvl: number;
  xp: number;
  pts: number;
  /** magias já aprendidas quando o Presságio chegou (0.15.51): não passam a exigi-lo */
  preLivre?: string[];
  attr: Record<AttrKey, number>;
  bonus: Record<AttrKey, number>; // pontos distribuídos pelo jogador (separados da base da classe)
  rest: number;
  lastSeen: number;
  abil: number;
  dodge: "sj" | "dd";
  hud: boolean;
  /** a fita de N, L, S e O no alto da tela; ausente = ligada */
  bussola?: boolean;
  quests: Quest[];
  questDay: string;
  rerolls: number;
  questsDone: number;
  visited: string[];
  home?: { x: number; y: number; z: number; d: string };
  kit: boolean;
  rested: boolean[]; // (reservado)
  // v0.8 — sem classes: habilidades aprendidas / equipadas (Memória) e Pedras da Memória
  learned?: string[];
  equip?: string[];
  memStones?: number;
  originKit?: boolean;
  /** técnicas próprias de armas à distância já aprendidas (build/tecnicas_tiro.ts); fora de FICA: povo novo, do zero */
  tecTiro?: string[];
  /** o que já contou para uma técnica que se aprende fazendo (quests/feitos_tiro.ts) */
  tecFeito?: Record<string, string[]>;
  ato1?: number;
  abilSel?: Record<string, string>; // v0.10.1: habilidade escolhida por conjunto (emblema/cajado/selo/arma) // passo da trilha principal (v0.10)
  // v0.11 — "O Mundo Vivo": cadeias de missões secundárias das vilas (quests/chains.ts)
  chains?: Record<string, { step: number; have: number; done: boolean; recado?: boolean; resp?: Record<number, number> }>;
  // v0.11 — dungeons/castelos (world/dungeons.ts, world/castles.ts): ids de sítios já
  // descobertos (showTitle "NOVA ÁREA DESCOBERTA" uma vez), para o Diário listar depois.
  discoveries?: string[];
  /** Academia: aulas pagas e não concluídas, livros achados por academia, supremas já entregues */
  ensino?: { pagas?: string[]; livros?: Record<string, number[]>; supremas?: string[] };
  /** habilidades já conquistadas, por id (quests/concede.ts) */
  conquistas?: string[];
  /** marcas de "primeira vez" (1º baú, 1ª vitória), chaves curtas */
  premios?: string[];
  /** Cinzas conquistadas que esperam vaga na mochila */
  entregas?: string[];
  /** missão aceita e ainda não cumprida (quests/etapas.ts); a tentativa em si vive só na memória */
  missao?: string;
  /** armas especiais já ganhas de chefes de área */
  especiais?: string[];
  /** 0.16.19: prêmios únicos já recebidos (quests/guardadas.ts) */
  guardadas?: string[];
  /** armaduras: aparências liberadas ("ferro:elmo") e a escolhida por peça ("nada" = escondida) */
  visuais?: string[];
  aparencia?: Partial<Record<"elmo" | "peito" | "calca" | "bota", string>>;
  /** corpo escolhido na criação: define o corte padrão das armaduras, e mais nada */
  corpo?: "m" | "f";
  /** corpo do Fendas (realm/corpos.ts); sem isto, vale a skin da pessoa. O tipo (m/f) é `corpo` */
  corpoFendas?: CorpoFendas;
  /** cabelo 3D (realm/cabelos.ts): corte e cor; sem corte, vale o da skin */
  cabelo?: string;
  cabeloCor?: string;
  /** corte das armaduras quando não é o do corpo */
  corte?: "m" | "f";
  /** conjunto com mais de um visual: qual aparece (0 = o primeiro) */
  visual?: Record<string, number>;
  /** Grimório: páginas lidas, combinações já feitas e o dia do último sorteio de página por lugar. Fora da lista FICA */
  grimorio?: { paginas?: string[]; combos?: string[]; baus?: Record<string, number> };
  /** alquimia (magia/caldeirao.ts): ingredientes conhecidos, receitas (combinação e vezes feitas) e pontos de maestria */
  alquimia?: { ing?: string[]; rec?: Record<string, { c: string[]; n: number }>; xp?: number };
  /** v0.11: partículas ambiente de bioma (world/ambient.ts) ligadas/desligadas em Opções */
  ambient?: boolean;
  /** conversas na janela padrão do Minecraft em vez da tela do Fendas (Opções) */
  uiPadrao?: boolean;
  /** 0.16.1: número de dano nos golpes (combat/numeros.ts); ausente = desligado */
  numeroDano?: boolean;
  /** pistas descobertas e ainda não lidas (quests/pistas.ts) */
  pistas?: string[];
  pistasNovas?: string[];
  /** forças e fraquezas já descobertas: tipo de inimigo -> "+fogo", "-gelo" (realm/afinidades.ts) */
  afin?: Record<string, string[]>;
  /** noites dormidas desde o último sonho (quests/sonhos.ts) */
  noitesSecas?: number;
  /** poderes de povo cuja provação foi concluída, do povo atual (races/poderes.ts) */
  provas?: string[];
  /** /fendas:poderes tudo: libera sem nível, reputação nem provação (teste) */
  poderesLivres?: boolean;
  /** maestria por magia (magia/maestria.ts): pontos e caminho do quinto nível */
  maestria?: Record<string, { xp: number; via?: "a" | "b" }>;
  /** familiares conquistados (magia/familiares.ts). Fora da lista FICA: trocar de povo é começar do zero */
  familiares?: {
    meus: string[];
    ativo?: string;
    /** caídos que ainda não voltaram: id -> relógio (ms) a partir de quando atendem */
    caidos: Record<string, number>;
    /** fração da mana máxima presa até descansar */
    presa: number;
    /** andamento das conquistas (material já entregue) */
    feito?: Record<string, number>;
  };
  /** respeito perdido com os povos por necromancia (magia/reacao_mortos.ts) */
  necro?: { dia: string; hoje: Record<string, number>; devido: Record<string, number>; avisado?: boolean };
}

export const DATA_VERSION = 2;
const KEY = "fendas:p";

const base = (): Record<AttrKey, number> => ({ vig: 3, fol: 3, men: 3, for: 3, des: 3, int: 3, fe: 3, pre: 3 });
const zero = (): Record<AttrKey, number> => ({ vig: 0, fol: 0, men: 0, for: 0, des: 0, int: 0, fe: 0, pre: 0 });

export function freshData(): PlayerData {
  return {
    v: DATA_VERSION,
    cls: "",
    race: "",
    rep: {},
    ofi: {},
    mestre: "",
    mestreTroca: 0,
    ofOff: [],
    lvl: 1,
    xp: 0,
    pts: 0,
    attr: base(),
    bonus: zero(),
    rest: 0,
    lastSeen: Date.now(),
    abil: 0,
    dodge: "sj",
    hud: true,
    quests: [],
    questDay: "",
    rerolls: 1,
    questsDone: 0,
    visited: [],
    kit: false,
    rested: [],
    ambient: true,
  };
}

function migrate(d: any): PlayerData {
  const f = freshData();
  const out = { ...f, ...d };
  out.attr = { ...f.attr, ...(d.attr || {}) };
  out.bonus = { ...f.bonus, ...(d.bonus || {}) };
  // ficha de antes do Presságio: quem tem origem começa com 1, como qualquer atributo sem afinidade; nada mais muda
  if (d.attr && d.attr.pre === undefined) {
    if (out.cls) out.attr.pre = 1;
    // antes do 0.8 não havia lista de aprendidas: o Bruxo já tinha as duas dele
    out.preLivre = Array.isArray(d.learned) ? [...d.learned] : ["maldicao", "fogo_fatuo"];
  }
  out.v = DATA_VERSION;
  for (const k of ["conquistas", "premios", "entregas"]) if (out[k] !== undefined && !Array.isArray(out[k])) delete out[k];
  if (out.missao !== undefined && typeof out.missao !== "string") delete out.missao;
  return out;
}

const cache = new Map<string, PlayerData>();
const dirty = new Set<string>();

// ---------- personagem que não se lê ----------
// O texto cru fica onde está (e uma cópia em KEY_QUEBRADO): nada é gravado por cima até alguém decidir
// (recomeçar o personagem, ou consertar a propriedade e a pessoa entrar de novo).
export const KEY_QUEBRADO = KEY + "_quebrado";
const quebrados = new Set<string>();
export const estaQuebrado = (p: Player) => quebrados.has(p.id);

function marcaQuebrado(p: Player, raw: string, e: unknown) {
  quebrados.add(p.id);
  log("dados do jogador ilegíveis, nada será gravado por cima:", p.name, String(e));
  try {
    if (p.getDynamicProperty(KEY_QUEBRADO) === undefined) p.setDynamicProperty(KEY_QUEBRADO, raw);
  } catch (x) {
    log("não guardei a cópia dos dados de", p.name, String(x));
  }
  system.runTimeout(() => {
    if (p.isValid && quebrados.has(p.id)) msg(p, "§cNão consegui ler o seu personagem. §fEle está guardado, e o que fizer agora não será salvo: avise quem cuida do servidor.");
  }, 100);
}
/** a decisão de começar de novo: volta a gravar (a cópia ilegível continua guardada) */
export function aceitaRecomeco(p: Player) {
  if (!quebrados.delete(p.id)) return;
  dirty.add(p.id);
}

export function getData(p: Player): PlayerData {
  let d = cache.get(p.id);
  if (d) return d;
  const raw = p.getDynamicProperty(KEY);
  if (typeof raw === "string") {
    try {
      const lido = JSON.parse(raw);
      if (!lido || typeof lido !== "object" || Array.isArray(lido)) throw new Error("não é um personagem");
      d = migrate(lido);
    } catch (e) {
      marcaQuebrado(p, raw, e);
      d = freshData();
    }
  } else d = freshData();
  cache.set(p.id, d);
  return d;
}

export function markDirty(p: Player) {
  dirty.add(p.id);
}

export function saveData(p: Player) {
  const d = cache.get(p.id);
  if (!d) return;
  if (quebrados.has(p.id)) return void dirty.delete(p.id);
  try {
    p.setDynamicProperty(KEY, JSON.stringify(d));
    dirty.delete(p.id);
  } catch (e) {
    log("falha ao salvar", p.name, String(e));
  }
}

export function flushDirty() {
  for (const p of world.getAllPlayers()) if (dirty.has(p.id)) saveData(p);
}

export function forget(id: string) {
  quebrados.delete(id);
  cache.delete(id);
  dirty.delete(id);
}

// ---------- estado do mundo ----------
// Dynamic properties do mundo têm limite de 32767 caracteres por string; alguns registros (ex.
// a lista de vilas em world/villages.ts) crescem sem limite e eventualmente estourariam isso
// (visto no sim: "String length for dynamic property 'fendas:villages', Value: 33438, Argument
// max: 32767"). worldGet/worldSet fragmentam valores grandes em várias propriedades
// (`fendas:<key>#0`, `#1`, ...) de forma transparente; valores pequenos continuam indo direto em
// `fendas:<key>` como antes (compatível com mundos salvos antes dessa mudança).
const CHUNK_SIZE = 30000;
function chunkKey(prop: string, i: number) {
  return `${prop}#${i}`;
}
/** fendas:<key> (inteiro ou em fragmentos): undefined = nunca gravado, ILEGIVEL = está lá e não se lê */
const ILEGIVEL = Symbol("ilegivel");
function leMundo(prop: string): unknown {
  const raw = world.getDynamicProperty(prop);
  if (typeof raw !== "string") return undefined;
  try {
    if (!raw.startsWith("#CHUNKED#")) return JSON.parse(raw);
    const n = parseInt(raw.slice(9), 10) || 0;
    let full = "";
    for (let i = 0; i < n; i++) {
      const c = world.getDynamicProperty(chunkKey(prop, i));
      if (typeof c !== "string") return ILEGIVEL; // fragmento ausente: não arrisca JSON pela metade
      full += c;
    }
    return JSON.parse(full);
  } catch {
    return ILEGIVEL;
  }
}
// registro do mundo ilegível: o original nunca é gravado por cima; o que o jogo anotar depois vai para "<prop>!novo"
const ruins = new Map<string, boolean>();
function marcaRuim(prop: string) {
  if (ruins.get(prop)) return;
  ruins.set(prop, true);
  log("registro do mundo ilegível, guardado como está:", prop);
  system.runTimeout(() => {
    for (const p of world.getAllPlayers()) msg(p, "§cUm registro do mundo não pôde ser lido. §fEle está guardado: avise quem cuida do servidor.");
  }, 100);
}
/** o original deste registro não se lê: quem constrói a partir dele deve esperar */
export function mundoIlegivel(key: string): boolean {
  const prop = "fendas:" + key;
  if (!ruins.has(prop)) {
    if (leMundo(prop) === ILEGIVEL) marcaRuim(prop);
    else ruins.set(prop, false);
  }
  return !!ruins.get(prop);
}
export function worldGet<T>(key: string, def: T): T {
  const prop = "fendas:" + key;
  let v = leMundo(prop);
  if (v === ILEGIVEL) {
    marcaRuim(prop);
    v = leMundo(prop + "!novo");
  }
  return v === undefined || v === ILEGIVEL ? def : (v as T);
}
export function worldSet(key: string, val: unknown) {
  const prop = "fendas:" + key + (mundoIlegivel(key) ? "!novo" : "");
  const raw = JSON.stringify(val);
  const old = world.getDynamicProperty(prop);
  const oldChunks = typeof old === "string" && old.startsWith("#CHUNKED#") ? parseInt(old.slice(9), 10) || 0 : 0;
  if (raw.length <= CHUNK_SIZE) {
    world.setDynamicProperty(prop, raw);
    for (let i = 0; i < oldChunks; i++) world.setDynamicProperty(chunkKey(prop, i), undefined);
    return;
  }
  const n = Math.ceil(raw.length / CHUNK_SIZE);
  world.setDynamicProperty(prop, `#CHUNKED#${n}`);
  for (let i = 0; i < n; i++) world.setDynamicProperty(chunkKey(prop, i), raw.slice(i * CHUNK_SIZE, (i + 1) * CHUNK_SIZE));
  for (let i = n; i < oldChunks; i++) world.setDynamicProperty(chunkKey(prop, i), undefined);
}
