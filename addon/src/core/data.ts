import { Player, world } from "@minecraft/server";
import { log } from "./util";

export type AttrKey = "vig" | "fol" | "men" | "for" | "des" | "int" | "fe";
export const ATTR_KEYS: AttrKey[] = ["vig", "fol", "men", "for", "des", "int", "fe"];
export const ATTR_NAMES: Record<AttrKey, string> = {
  vig: "Vigor",
  fol: "Fôlego",
  men: "Mente",
  for: "Força",
  des: "Destreza",
  int: "Intelecto",
  fe: "Fé",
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

export interface PlayerData {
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
  attr: Record<AttrKey, number>;
  bonus: Record<AttrKey, number>; // pontos distribuídos pelo jogador (separados da base da classe)
  rest: number;
  lastSeen: number;
  abil: number;
  dodge: "sj" | "dd";
  hud: boolean;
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
  ato1?: number;
  abilSel?: Record<string, string>; // v0.10.1: habilidade escolhida por conjunto (emblema/cajado/selo/arma) // passo da trilha principal (v0.10)
  // v0.11 — "O Mundo Vivo": cadeias de missões secundárias das vilas (quests/chains.ts)
  chains?: Record<string, { step: number; have: number; done: boolean }>;
  // v0.11 — dungeons/castelos (world/dungeons.ts, world/castles.ts): ids de sítios já
  // descobertos (showTitle "NOVA ÁREA DESCOBERTA" uma vez), para o Diário listar depois.
  discoveries?: string[];
  /** v0.11: partículas ambiente de bioma (world/ambient.ts) ligadas/desligadas em Opções */
  ambient?: boolean;
}

export const DATA_VERSION = 1;
const KEY = "fendas:p";

const base = (): Record<AttrKey, number> => ({ vig: 3, fol: 3, men: 3, for: 3, des: 3, int: 3, fe: 3 });
const zero = (): Record<AttrKey, number> => ({ vig: 0, fol: 0, men: 0, for: 0, des: 0, int: 0, fe: 0 });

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
  out.v = DATA_VERSION;
  return out;
}

const cache = new Map<string, PlayerData>();
const dirty = new Set<string>();

export function getData(p: Player): PlayerData {
  let d = cache.get(p.id);
  if (d) return d;
  const raw = p.getDynamicProperty(KEY);
  if (typeof raw === "string") {
    try {
      d = migrate(JSON.parse(raw));
    } catch (e) {
      log("dados corrompidos de", p.name, String(e));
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
  cache.delete(id);
  dirty.delete(id);
}

// ---------- estado do mundo ----------
export function worldGet<T>(key: string, def: T): T {
  const raw = world.getDynamicProperty("fendas:" + key);
  if (typeof raw !== "string") return def;
  try {
    return JSON.parse(raw) as T;
  } catch {
    return def;
  }
}
export function worldSet(key: string, val: unknown) {
  world.setDynamicProperty("fendas:" + key, JSON.stringify(val));
}
