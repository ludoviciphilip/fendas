var __create = Object.create;
var __defProp = Object.defineProperty;
var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
var __getOwnPropNames = Object.getOwnPropertyNames;
var __getProtoOf = Object.getPrototypeOf;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __esm = (fn, res, err) => function __init() {
  if (err) throw err[0];
  try {
    return fn && (res = (0, fn[__getOwnPropNames(fn)[0]])(fn = 0)), res;
  } catch (e) {
    throw err = [e], e;
  }
};
var __commonJS = (cb, mod) => function __require() {
  try {
    return mod || (0, cb[__getOwnPropNames(cb)[0]])((mod = { exports: {} }).exports, mod), mod.exports;
  } catch (e) {
    throw mod = 0, e;
  }
};
var __copyProps = (to, from, except, desc) => {
  if (from && typeof from === "object" || typeof from === "function") {
    for (let key3 of __getOwnPropNames(from))
      if (!__hasOwnProp.call(to, key3) && key3 !== except)
        __defProp(to, key3, { get: () => from[key3], enumerable: !(desc = __getOwnPropDesc(from, key3)) || desc.enumerable });
  }
  return to;
};
var __toESM = (mod, isNodeMode, target) => (target = mod != null ? __create(__getProtoOf(mod)) : {}, __copyProps(
  // If the importer is in node compatibility mode or this is not an ESM
  // file that has been converted to a CommonJS file using a Babel-
  // compatible transform (i.e. "__esModule" has not been set), then set
  // "default" to the CommonJS "module.exports" for node compatibility.
  isNodeMode || !mod || !mod.__esModule ? __defProp(target, "default", { value: mod, enumerable: true }) : target,
  mod
));

// src/core/util.ts
import { MolangVariableMap, system, world } from "@minecraft/server";
function log(...a) {
  console.warn("[Fendas] " + a.map((x) => typeof x === "string" ? x : JSON.stringify(x)).join(" "));
}
function showTitle(p, title, opts) {
  const total2 = (opts?.fadeInDuration ?? 10) + (opts?.stayDuration ?? 50) + (opts?.fadeOutDuration ?? 10) + 4;
  titleSuppressUntil.set(p.id, now() + total2);
  try {
    p.onScreenDisplay.setTitle(title, opts);
  } catch {
  }
}
function hudTitleSuppressed(p) {
  return now() < (titleSuppressUntil.get(p.id) ?? 0);
}
function basisFromYaw(yawDeg) {
  const r = yawDeg * Math.PI / 180;
  const fwd = { x: -Math.sin(r), y: 0, z: Math.cos(r) };
  const right = { x: -Math.cos(r), y: 0, z: -Math.sin(r) };
  return { fwd, right };
}
function hashStr(s) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}
function rng(seed) {
  let a = seed >>> 0;
  const next = () => {
    a = a + 1831565813 >>> 0;
    let t = a;
    t = Math.imul(t ^ t >>> 15, t | 1);
    t ^= t + Math.imul(t ^ t >>> 7, t | 61);
    return ((t ^ t >>> 14) >>> 0) / 4294967296;
  };
  return {
    next,
    int: (lo, hi) => lo + Math.floor(next() * (hi - lo + 1)),
    pick: (arr) => arr[Math.floor(next() * arr.length)],
    chance: (p) => next() < p,
    weighted: (items) => {
      const tot = items.reduce((s, i) => s + i[1], 0);
      let r = next() * tot;
      for (const [it, w] of items) {
        r -= w;
        if (r <= 0) return it;
      }
      return items[items.length - 1][0];
    }
  };
}
function particle(dim2, id, loc) {
  if (badParticles.has(id)) return;
  try {
    dim2.spawnParticle(id, loc);
  } catch (e) {
    const m = String(e);
    if (m.includes("Unloaded") || m.includes("unloaded")) return;
    badParticles.add(id);
    log("part\xEDcula inv\xE1lida:", id, m);
  }
}
function fxFor(viewers, id, loc, o = {}) {
  if (badParticles.has(id)) return;
  const m = new MolangVariableMap();
  const c = o.color ?? FX_DEFAULT_COLOR[id] ?? COL.branco;
  m.setColorRGBA("variable.color", { red: c[0], green: c[1], blue: c[2], alpha: c[3] ?? 1 });
  if (o.radius !== void 0) m.setFloat("variable.radius", o.radius);
  if (o.count !== void 0) m.setFloat("variable.count", o.count);
  if (o.speed !== void 0) m.setFloat("variable.speed", o.speed);
  if (o.size !== void 0) m.setFloat("variable.size", o.size);
  if (o.life !== void 0) m.setFloat("variable.life", o.life);
  if (o.dir) {
    m.setFloat("variable.dx", o.dir.x);
    m.setFloat("variable.dy", o.dir.y);
    m.setFloat("variable.dz", o.dir.z);
  }
  for (const v of viewers)
    try {
      v.spawnParticle(id, loc, m);
    } catch {
    }
}
function fx(dim2, id, loc, o = {}) {
  if (badParticles.has(id)) return;
  try {
    const m = new MolangVariableMap();
    const c = o.color ?? FX_DEFAULT_COLOR[id] ?? COL.branco;
    m.setColorRGBA("variable.color", { red: c[0], green: c[1], blue: c[2], alpha: c[3] ?? 1 });
    if (o.radius !== void 0) m.setFloat("variable.radius", o.radius);
    if (o.count !== void 0) m.setFloat("variable.count", o.count);
    if (o.speed !== void 0) m.setFloat("variable.speed", o.speed);
    if (o.size !== void 0) m.setFloat("variable.size", o.size);
    if (o.life !== void 0) m.setFloat("variable.life", o.life);
    if (o.dir) {
      m.setFloat("variable.dx", o.dir.x);
      m.setFloat("variable.dy", o.dir.y);
      m.setFloat("variable.dz", o.dir.z);
    }
    dim2.spawnParticle(id, loc, m);
  } catch (e) {
    const s = String(e);
    if (s.includes("nload")) return;
    badParticles.add(id);
    log("efeito inv\xE1lido:", id, s);
  }
}
function anim(e, name, blend = 0.15) {
  try {
    e.playAnimation("animation.fendas." + name, { blendOutTime: blend });
  } catch {
  }
}
function line(dim2, id, a, b, step, o = {}) {
  const d = sub(b, a);
  const L = len(d);
  for (let t = 0; t <= L; t += step) fx(dim2, id, add(a, mul(d, t / (L || 1))), o);
}
function sound(dim2, id, loc, volume = 1, pitch = 1) {
  try {
    dim2.playSound(id, loc, { volume, pitch });
  } catch {
  }
}
function ring(dim2, id, c, r, n = 16) {
  for (let i = 0; i < n; i++) {
    const a = i / n * Math.PI * 2;
    particle(dim2, id, { x: c.x + Math.cos(a) * r, y: c.y, z: c.z + Math.sin(a) * r });
  }
}
function alive(e) {
  try {
    return !!e && e.isValid;
  } catch {
    return false;
  }
}
function living(e) {
  try {
    const h = e.getComponent("minecraft:health");
    return e.isValid && (!h || h.currentValue > 0);
  } catch {
    return false;
  }
}
function isEnemy(e) {
  if (!alive(e) || e.typeId === "minecraft:player") return false;
  if (e.hasTag("fendas_inimigo")) return true;
  try {
    return e.matches({ families: ["monster"] });
  } catch {
    return false;
  }
}
function isTarget(e) {
  if (isEnemy(e)) return true;
  if (!alive(e) || e.typeId === "minecraft:player" || NEVER_HIT.has(e.typeId) || e.typeId.startsWith("fendas:npc")) return false;
  try {
    if (!e.matches({ families: ["mob"] })) return false;
    if (e.nameTag) return false;
    const tm = e.getComponent("minecraft:tameable");
    if (tm?.isTamed) return false;
    if (e.getComponent("minecraft:is_tamed")) return false;
  } catch {
    return false;
  }
  return true;
}
function enemiesNear(dim2, loc, r) {
  return dim2.getEntities({ location: loc, maxDistance: r }).filter(isTarget);
}
function playersNear(dim2, loc, r) {
  return dim2.getPlayers({ location: loc, maxDistance: r });
}
function msg(p, text) {
  try {
    p.sendMessage(text);
  } catch {
  }
}
function broadcast(text) {
  world.sendMessage(text);
}
function dimId(e) {
  try {
    return e.dimension.id;
  } catch {
    return "";
  }
}
function todayKey() {
  const d = /* @__PURE__ */ new Date();
  return `${d.getUTCFullYear()}-${d.getUTCMonth() + 1}-${d.getUTCDate()}`;
}
function dealDamage(target, amount, source, cause = "magic") {
  if (!alive(target)) return false;
  try {
    return target.applyDamage(amount, { cause, damagingEntity: source });
  } catch {
    return false;
  }
}
var DIM_ARQ, DIM_EXP, now, titleSuppressUntil, add, sub, mul, len, dist, distXZ, norm, dot, rand, badParticles, COL, FX_DEFAULT_COLOR, up, clamp, NEVER_HIT, inFendas;
var init_util = __esm({
  "src/core/util.ts"() {
    "use strict";
    DIM_ARQ = "fendas:arquipelago";
    DIM_EXP = "fendas:expedicoes";
    now = () => system.currentTick;
    titleSuppressUntil = /* @__PURE__ */ new Map();
    add = (a, b) => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z });
    sub = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
    mul = (a, s) => ({ x: a.x * s, y: a.y * s, z: a.z * s });
    len = (a) => Math.hypot(a.x, a.y, a.z);
    dist = (a, b) => len(sub(a, b));
    distXZ = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
    norm = (a) => {
      const l = len(a) || 1;
      return mul(a, 1 / l);
    };
    dot = (a, b) => a.x * b.x + a.y * b.y + a.z * b.z;
    rand = rng((Date.now() ^ 2654435769) >>> 0);
    badParticles = /* @__PURE__ */ new Set();
    COL = {
      arcano: [0.55, 0.45, 1, 1],
      arcanoClaro: [0.8, 0.75, 1, 1],
      sagrado: [1, 0.85, 0.35, 1],
      sangue: [1, 0.25, 0.15, 1],
      natureza: [0.45, 1, 0.4, 1],
      sombra: [0.45, 0.2, 0.7, 1],
      maldicao: [0.4, 0.95, 0.35, 1],
      raio: [0.45, 0.9, 1, 1],
      sobrecarga: [1, 0.35, 0.9, 1],
      vento: [0.9, 0.97, 1, 1],
      fogo: [1, 0.55, 0.15, 1],
      alma: [0.35, 0.8, 1, 1],
      esmeralda: [0.3, 1, 0.5, 1],
      gelo: [0.7, 0.95, 1, 1],
      feerico: [1, 0.6, 0.95, 1],
      cobre: [0.35, 0.95, 0.85, 1],
      branco: [1, 1, 1, 1],
      alerta: [1, 0.2, 0.15, 0.9]
    };
    FX_DEFAULT_COLOR = {
      "fendas:smoke": [0.2, 0.1, 0.25, 0.85],
      "fendas:alert": COL.alerta
    };
    up = (l, dy) => ({ x: l.x, y: l.y + dy, z: l.z });
    clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
    NEVER_HIT = /* @__PURE__ */ new Set([
      "minecraft:villager",
      "minecraft:villager_v2",
      "minecraft:wandering_trader",
      "minecraft:iron_golem",
      "minecraft:snow_golem",
      "minecraft:allay",
      "minecraft:armor_stand",
      "minecraft:npc"
    ]);
    inFendas = (e) => {
      const d = dimId(e);
      return d === DIM_ARQ || d === DIM_EXP;
    };
  }
});

// src/core/data.ts
import { world as world2 } from "@minecraft/server";
function freshData() {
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
    ambient: true
  };
}
function migrate(d) {
  const f = freshData();
  const out = { ...f, ...d };
  out.attr = { ...f.attr, ...d.attr || {} };
  out.bonus = { ...f.bonus, ...d.bonus || {} };
  out.v = DATA_VERSION;
  return out;
}
function getData(p) {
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
function markDirty(p) {
  dirty.add(p.id);
}
function saveData(p) {
  const d = cache.get(p.id);
  if (!d) return;
  try {
    p.setDynamicProperty(KEY, JSON.stringify(d));
    dirty.delete(p.id);
  } catch (e) {
    log("falha ao salvar", p.name, String(e));
  }
}
function flushDirty() {
  for (const p of world2.getAllPlayers()) if (dirty.has(p.id)) saveData(p);
}
function forget(id) {
  cache.delete(id);
  dirty.delete(id);
}
function chunkKey(prop, i) {
  return `${prop}#${i}`;
}
function worldGet(key3, def2) {
  const prop = "fendas:" + key3;
  const raw = world2.getDynamicProperty(prop);
  if (typeof raw !== "string") return def2;
  if (raw.startsWith("#CHUNKED#")) {
    const n = parseInt(raw.slice(9), 10) || 0;
    let full = "";
    for (let i = 0; i < n; i++) {
      const c = world2.getDynamicProperty(chunkKey(prop, i));
      if (typeof c !== "string") return def2;
      full += c;
    }
    try {
      return JSON.parse(full);
    } catch {
      return def2;
    }
  }
  try {
    return JSON.parse(raw);
  } catch {
    return def2;
  }
}
function worldSet(key3, val) {
  const prop = "fendas:" + key3;
  const raw = JSON.stringify(val);
  const old = world2.getDynamicProperty(prop);
  const oldChunks = typeof old === "string" && old.startsWith("#CHUNKED#") ? parseInt(old.slice(9), 10) || 0 : 0;
  if (raw.length <= CHUNK_SIZE) {
    world2.setDynamicProperty(prop, raw);
    for (let i = 0; i < oldChunks; i++) world2.setDynamicProperty(chunkKey(prop, i), void 0);
    return;
  }
  const n = Math.ceil(raw.length / CHUNK_SIZE);
  world2.setDynamicProperty(prop, `#CHUNKED#${n}`);
  for (let i = 0; i < n; i++) world2.setDynamicProperty(chunkKey(prop, i), raw.slice(i * CHUNK_SIZE, (i + 1) * CHUNK_SIZE));
  for (let i = n; i < oldChunks; i++) world2.setDynamicProperty(chunkKey(prop, i), void 0);
}
var ATTR_KEYS, ATTR_NAMES, DATA_VERSION, KEY, base, zero, cache, dirty, CHUNK_SIZE;
var init_data = __esm({
  "src/core/data.ts"() {
    "use strict";
    init_util();
    ATTR_KEYS = ["vig", "fol", "men", "for", "des", "int", "fe"];
    ATTR_NAMES = {
      vig: "Vigor",
      fol: "F\xF4lego",
      men: "Mente",
      for: "For\xE7a",
      des: "Destreza",
      int: "Intelecto",
      fe: "F\xE9"
    };
    DATA_VERSION = 1;
    KEY = "fendas:p";
    base = () => ({ vig: 3, fol: 3, men: 3, for: 3, des: 3, int: 3, fe: 3 });
    zero = () => ({ vig: 0, fol: 0, men: 0, for: 0, des: 0, int: 0, fe: 0 });
    cache = /* @__PURE__ */ new Map();
    dirty = /* @__PURE__ */ new Set();
    CHUNK_SIZE = 3e4;
  }
});

// src/combat/blade_paths.ts
var BLADE, ANIM_TICKS;
var init_blade_paths = __esm({
  "src/combat/blade_paths.ts"() {
    "use strict";
    BLADE = { "s_c1": [[0.12, 0.818, 0.459, -0.274, 0.887, 1.142], [-0.15, 1.201, 0.555, -0.647, 1.621, 1.004], [-0.191, 1.61, 0.393, -0.561, 2.289, 0.559], [0.093, 1.399, 0.622, -0.183, 1.834, 1.222], [0.631, 0.822, 0.083, 1.211, 0.454, 0.476], [0.489, 0.713, -0.142, 1.066, 0.181, -0.041], [0.392, 0.677, -0.196, 0.952, 0.117, -0.196], [0.481, 0.688, -0.074, 1.073, 0.235, 0.189], [0.506, 0.709, 0.093, 0.986, 0.374, 0.625], [0.449, 0.737, 0.266, 0.685, 0.533, 0.993], [0.311, 0.774, 0.401, 0.228, 0.705, 1.185], [0.12, 0.818, 0.459, -0.274, 0.887, 1.142]], "s_c2": [[0.12, 0.818, 0.459, -0.274, 0.887, 1.142], [0.541, 0.803, 0.289, 0.919, 0.653, 0.967], [0.637, 0.805, -0.177, 1.343, 0.448, -0.154], [0.512, 1.044, 0.483, 0.748, 1.029, 1.238], [-0.322, 1.416, 0.228, -0.968, 1.87, 0.273], [-0.309, 1.536, 0.139, -0.808, 2.147, 0.087], [-0.315, 1.544, 0.138, -0.762, 2.195, 0.091], [-0.342, 1.376, 0.276, -0.905, 1.925, 0.365], [-0.278, 1.197, 0.411, -0.887, 1.622, 0.682], [-0.135, 1.023, 0.493, -0.709, 1.307, 0.958], [0.047, 0.87, 0.489, -0.411, 1.002, 1.12]], "s_c3": [[0.12, 0.818, 0.459, -0.274, 0.887, 1.142], [-0.177, 0.922, 0.362, -0.9, 0.972, 0.679], [-0.307, 1.048, 0.08, -1.078, 1.079, -0.094], [0.244, 1.055, 0.563, 0.093, 1.055, 1.339], [0.795, 1.028, -0.22, 1.585, 0.99, -0.237], [0.726, 0.993, -0.38, 1.476, 0.904, -0.616], [0.757, 0.956, -0.267, 1.538, 0.868, -0.359], [0.764, 0.92, 0.029, 1.495, 0.867, 0.326], [0.642, 0.886, 0.283, 1.141, 0.869, 0.896], [0.435, 0.855, 0.439, 0.576, 0.874, 1.217], [0.205, 0.828, 0.476, -0.045, 0.883, 1.224]], "s_fin": [[0.12, 0.818, 0.459, -0.274, 0.887, 1.142], [0.101, 1.203, 0.651, -0.152, 1.666, 1.241], [0.2, 1.622, 0.565, 0.104, 2.348, 0.863], [0.313, 1.872, 0.226, 0.313, 2.656, 0.12], [0.319, 1.656, 0.486, 0.293, 2.343, 0.877], [0.337, 0.861, 0.399, 0.314, 0.556, 1.129], [0.352, 0.74, -0.276, 0.352, -0.051, -0.266], [0.352, 0.747, -0.292, 0.352, -0.044, -0.304], [0.352, 0.754, -0.308, 0.352, -0.036, -0.342], [0.352, 0.762, -0.324, 0.352, -0.027, -0.379], [0.354, 0.708, -0.212, 0.329, -0.07, -0.074], [0.344, 0.674, -0.091, 0.274, -0.046, 0.228], [0.321, 0.661, 0.033, 0.19, 0.043, 0.509], [0.285, 0.669, 0.155, 0.084, 0.191, 0.753], [0.238, 0.699, 0.271, -0.036, 0.389, 0.945], [0.182, 0.75, 0.373, -0.158, 0.626, 1.076], [0.12, 0.818, 0.459, -0.274, 0.887, 1.142]], "s_heavy": [[0.12, 0.818, 0.459, -0.274, 0.887, 1.142], [-0.035, 0.857, 0.44, -0.623, 0.926, 0.964], [-0.171, 0.9, 0.363, -0.895, 0.969, 0.675], [-0.268, 0.947, 0.24, -1.053, 1.016, 0.309], [-0.309, 0.998, 0.09, -1.076, 1.067, -0.092], [-0.287, 1.05, -0.064, -0.958, 1.119, -0.477], [-0.207, 1.104, -0.196, -0.714, 1.173, -0.799], [0.142, 1.075, 0.575, -0.145, 1.104, 1.312], [0.783, 1.047, -0.295, 1.567, 1.035, -0.398], [0.44, 1.028, -0.711, 0.878, 0.99, -1.369], [0.416, 1.016, -0.718, 0.828, 0.961, -1.391], [0.392, 1.005, -0.723, 0.777, 0.932, -1.41], [0.471, 0.986, -0.673, 0.954, 0.912, -1.294], [0.659, 0.958, -0.483, 1.359, 0.904, -0.848], [0.759, 0.931, -0.24, 1.548, 0.898, -0.281], [0.758, 0.905, 0.014, 1.493, 0.892, 0.306], [0.664, 0.881, 0.237, 1.212, 0.888, 0.808], [0.502, 0.858, 0.395, 0.762, 0.886, 1.141], [0.308, 0.837, 0.469, 0.234, 0.886, 1.255], [0.12, 0.818, 0.459, -0.274, 0.887, 1.142]], "a_c1": [[0.118, 0.871, 0.522, -0.24, 0.94, 1.224], [-0.11, 1.179, 0.588, -0.592, 1.558, 1.087], [-0.216, 1.508, 0.458, -0.653, 2.129, 0.682], [-0.122, 1.759, 0.266, -0.342, 2.519, 0.262], [0.084, 1.331, 0.615, -0.215, 1.69, 1.254], [0.551, 0.768, 0.028, 1.002, 0.269, 0.445], [0.317, 0.722, -0.349, 0.672, 0.019, -0.417], [0.238, 0.731, -0.393, 0.521, 8e-3, -0.541], [0.307, 0.711, -0.333, 0.662, 5e-3, -0.364], [0.429, 0.688, -0.146, 0.839, 0.069, 0.127], [0.458, 0.698, 0.09, 0.756, 0.231, 0.654], [0.378, 0.746, 0.319, 0.429, 0.484, 1.064], [0.204, 0.83, 0.484, -0.043, 0.803, 1.235]], "a_c2": [[0.118, 0.871, 0.522, -0.24, 0.94, 1.224], [-0.137, 0.937, 0.438, -0.798, 1.006, 0.868], [-0.297, 1.011, 0.226, -1.084, 1.08, 0.268], [-0.302, 1.088, -0.035, -1.004, 1.157, -0.392], [0.044, 1.084, 0.558, -0.368, 1.126, 1.233], [0.819, 1.06, -0.131, 1.604, 1.066, -0.036], [0.717, 1.035, -0.442, 1.447, 1.008, -0.743], [0.659, 1.012, -0.509, 1.339, 0.95, -0.908], [0.764, 0.984, -0.297, 1.544, 0.936, -0.422], [0.787, 0.956, 0.011, 1.532, 0.934, 0.276], [0.675, 0.929, 0.287, 1.202, 0.934, 0.876], [0.465, 0.903, 0.47, 0.644, 0.935, 1.24], [0.214, 0.88, 0.532, 3e-3, 0.938, 1.292]], "a_fin": [[0.118, 0.871, 0.522, -0.24, 0.94, 1.224], [0.12, 1.183, 0.663, -0.126, 1.588, 1.296], [0.194, 1.521, 0.629, 0.074, 2.183, 1.046], [0.286, 1.785, 0.421, 0.261, 2.569, 0.519], [0.345, 1.898, 0.101, 0.352, 2.648, -0.152], [0.352, 1.675, 0.47, 0.352, 2.376, 0.835], [0.352, 0.802, 0.317, 0.352, 0.387, 0.99], [0.352, 0.845, -0.451, 0.352, 0.09, -0.686], [0.352, 0.855, -0.463, 0.352, 0.106, -0.717], [0.352, 0.866, -0.475, 0.352, 0.123, -0.747], [0.352, 0.876, -0.487, 0.352, 0.14, -0.776], [0.36, 0.819, -0.42, 0.358, 0.046, -0.588], [0.363, 0.736, -0.283, 0.338, -0.053, -0.23], [0.351, 0.683, -0.131, 0.281, -0.058, 0.137], [0.323, 0.663, 0.029, 0.192, 0.029, 0.483], [0.279, 0.679, 0.187, 0.078, 0.202, 0.785], [0.224, 0.728, 0.333, -0.047, 0.447, 1.021], [0.159, 0.809, 0.459, -0.172, 0.745, 1.174], [0.118, 0.871, 0.522, -0.24, 0.94, 1.224]], "a_heavy": [[0.118, 0.871, 0.522, -0.24, 0.94, 1.224], [0.107, 1.072, 0.635, -0.183, 1.375, 1.305], [0.133, 1.3, 0.674, -0.074, 1.809, 1.243], [0.185, 1.525, 0.631, 0.06, 2.193, 1.036], [0.247, 1.716, 0.51, 0.192, 2.48, 0.704], [0.303, 1.847, 0.325, 0.295, 2.637, 0.285], [0.34, 1.903, 0.104, 0.351, 2.645, -0.172], [0.352, 1.878, -0.122, 0.352, 2.501, -0.609], [0.352, 1.4, 0.587, 0.352, 1.835, 1.247], [0.352, 0.699, 0.013, 0.352, 6e-3, 0.393], [0.352, 0.936, -0.543, 0.352, 0.24, -0.919], [0.352, 0.944, -0.55, 0.352, 0.254, -0.937], [0.352, 0.952, -0.556, 0.352, 0.268, -0.954], [0.352, 0.96, -0.563, 0.352, 0.283, -0.971], [0.352, 0.969, -0.569, 0.352, 0.298, -0.988], [0.352, 0.875, -0.514, 0.352, 0.109, -0.713], [0.352, 0.793, -0.438, 0.352, 3e-3, -0.398], [0.352, 0.729, -0.344, 0.352, -0.013, -0.07], [0.352, 0.686, -0.238, 0.352, 0.061, 0.246], [0.352, 0.668, -0.127, 0.352, 0.216, 0.523], [0.352, 0.674, -0.016, 0.352, 0.437, 0.739], [0.352, 0.703, 0.088, 0.352, 0.703, 0.879]], "m_c1": [[0.134, 0.795, 0.435, -0.26, 0.864, 1.118], [-0.022, 1.101, 0.605, -0.428, 1.488, 1.163], [-0.081, 1.467, 0.582, -0.406, 2.102, 0.923], [4e-3, 1.76, 0.407, -0.15, 2.531, 0.493], [0.056, 1.685, 0.478, -0.16, 2.393, 0.755], [0.347, 0.971, 0.492, 0.341, 0.846, 1.273], [0.304, 0.723, -0.311, 0.457, -0.051, -0.261], [0.287, 0.732, -0.34, 0.426, -0.046, -0.329], [0.269, 0.743, -0.369, 0.393, -0.037, -0.397], [0.314, 0.708, -0.288, 0.472, -0.057, -0.163], [0.363, 0.668, -0.105, 0.497, 1e-3, 0.299], [0.352, 0.666, 0.093, 0.363, 0.178, 0.715], [0.281, 0.703, 0.275, 0.109, 0.453, 1.005], [0.162, 0.777, 0.414, -0.199, 0.793, 1.118]], "m_fin": [[0.134, 0.795, 0.435, -0.26, 0.864, 1.118], [0.1, 1.07, 0.624, -0.186, 1.452, 1.255], [0.15, 1.407, 0.659, -0.01, 2.038, 1.109], [0.241, 1.706, 0.516, 0.188, 2.477, 0.688], [0.322, 1.881, 0.235, 0.326, 2.657, 0.084], [0.352, 1.883, -0.097, 0.352, 2.531, -0.551], [0.352, 1.369, 0.589, 0.352, 1.769, 1.272], [0.352, 0.696, -0.017, 0.352, -0.016, 0.327], [0.352, 0.957, -0.558, 0.352, 0.28, -0.967], [0.352, 0.961, -0.561, 0.352, 0.288, -0.976], [0.352, 0.966, -0.565, 0.352, 0.296, -0.985], [0.352, 0.97, -0.568, 0.352, 0.303, -0.994], [0.352, 0.975, -0.572, 0.352, 0.311, -1.003], [0.368, 0.85, -0.466, 0.361, 0.085, -0.667], [0.37, 0.75, -0.33, 0.327, -0.039, -0.285], [0.354, 0.682, -0.174, 0.251, -0.049, 0.108], [0.32, 0.653, -8e-3, 0.141, 0.052, 0.474], [0.27, 0.662, 0.156, 8e-3, 0.253, 0.78], [0.207, 0.711, 0.308, -0.131, 0.533, 1], [0.134, 0.795, 0.435, -0.26, 0.864, 1.118]], "m_heavy": [[0.134, 0.795, 0.435, -0.26, 0.864, 1.118], [0.098, 0.996, 0.592, -0.221, 1.31, 1.244], [0.112, 1.245, 0.666, -0.115, 1.774, 1.209], [0.163, 1.501, 0.639, 0.03, 2.189, 1.005], [0.232, 1.719, 0.512, 0.177, 2.496, 0.652], [0.297, 1.864, 0.306, 0.294, 2.647, 0.197], [0.341, 1.911, 0.058, 0.356, 2.619, -0.294], [0.352, 1.855, -0.188, 0.352, 2.415, -0.747], [0.352, 1.533, 0.552, 0.352, 2.108, 1.095], [0.352, 0.751, 0.22, 0.352, 0.225, 0.811], [0.352, 1.041, -0.613, 0.352, 0.435, -1.121], [0.352, 1.045, -0.615, 0.352, 0.443, -1.128], [0.352, 1.049, -0.618, 0.352, 0.451, -1.135], [0.352, 1.054, -0.62, 0.352, 0.458, -1.141], [0.352, 1.058, -0.623, 0.352, 0.466, -1.148], [0.352, 1.062, -0.625, 0.352, 0.474, -1.154], [0.352, 0.948, -0.577, 0.352, 0.221, -0.887], [0.352, 0.846, -0.501, 0.352, 0.057, -0.56], [0.352, 0.762, -0.401, 0.352, -3e-3, -0.202], [0.352, 0.704, -0.285, 0.352, 0.044, 0.151], [0.352, 0.674, -0.159, 0.352, 0.19, 0.467], [0.352, 0.674, -0.032, 0.352, 0.419, 0.717], [0.352, 0.703, 0.088, 0.352, 0.703, 0.879]], "sp_c1": [[0.059, 0.878, 0.52, -0.367, 0.608, 1.129], [-0.011, 0.919, 0.538, -0.513, 0.714, 1.115], [-0.083, 0.962, 0.544, -0.652, 0.824, 1.075], [0.276, 0.973, 0.534, 0.163, 0.853, 1.308], [0.48, 0.983, 0.414, 0.683, 0.873, 1.171], [0.48, 0.983, 0.414, 0.683, 0.873, 1.171], [0.391, 0.958, 0.469, 0.452, 0.814, 1.244], [0.276, 0.93, 0.511, 0.159, 0.743, 1.271], [0.163, 0.903, 0.527, -0.12, 0.674, 1.23], [0.059, 0.878, 0.52, -0.367, 0.608, 1.129]], "sp_c2": [[0.059, 0.878, 0.52, -0.367, 0.608, 1.129], [-0.04, 0.9, 0.512, -0.585, 0.666, 1.035], [-0.046, 0.931, 0.519, -0.592, 0.746, 1.061], [0.386, 0.995, 0.477, 0.443, 0.906, 1.261], [0.205, 0.984, 0.553, -5e-3, 0.881, 1.309], [0.02, 0.969, 0.565, -0.432, 0.844, 1.202], [0.47, 1.011, 0.442, 0.651, 0.945, 1.209], [0.435, 0.984, 0.456, 0.563, 0.877, 1.229], [0.284, 0.94, 0.516, 0.18, 0.77, 1.282], [0.138, 0.901, 0.53, -0.18, 0.667, 1.216], [0.059, 0.878, 0.52, -0.367, 0.608, 1.129]], "sp_c3": [[0.059, 0.878, 0.52, -0.367, 0.608, 1.129], [-0.203, 0.954, 0.376, -0.935, 0.806, 0.636], [-0.312, 1.039, 0.085, -1.073, 1.016, -0.131], [-0.084, 1.061, 0.502, -0.659, 1.07, 1.045], [0.809, 1.04, -0.051, 1.575, 1.018, 0.146], [0.731, 1.021, -0.397, 1.484, 0.973, -0.634], [0.718, 1.001, -0.401, 1.465, 0.923, -0.65], [0.782, 0.971, -0.046, 1.54, 0.849, 0.145], [0.671, 0.943, 0.275, 1.201, 0.776, 0.838], [0.437, 0.915, 0.482, 0.578, 0.704, 1.231], [0.162, 0.889, 0.538, -0.118, 0.635, 1.233]], "sp_fin": [[0.059, 0.878, 0.52, -0.367, 0.608, 1.129], [-0.022, 0.893, 0.517, -0.546, 0.646, 1.056], [-0.1, 0.908, 0.502, -0.708, 0.684, 0.955], [-0.172, 0.923, 0.476, -0.85, 0.72, 0.83], [0.115, 0.917, 0.519, -0.234, 0.711, 1.198], [0.504, 0.915, 0.305, 0.773, 0.689, 1.014], [0.561, 0.918, 0.224, 0.944, 0.691, 0.878], [0.561, 0.918, 0.224, 0.944, 0.691, 0.878], [0.561, 0.918, 0.224, 0.944, 0.691, 0.878], [0.469, 0.904, 0.343, 0.67, 0.665, 1.069], [0.357, 0.894, 0.432, 0.363, 0.645, 1.183], [0.233, 0.886, 0.49, 0.047, 0.628, 1.214], [0.108, 0.88, 0.517, -0.255, 0.614, 1.167]], "sp_heavy": [[0.059, 0.878, 0.52, -0.367, 0.608, 1.129], [-0.125, 0.927, 0.452, -0.776, 0.736, 0.859], [-0.263, 0.979, 0.307, -1.037, 0.869, 0.43], [-0.322, 1.035, 0.113, -1.089, 1.008, -0.079], [-0.285, 1.094, -0.09, -0.915, 1.149, -0.565], [-0.157, 1.155, -0.256, -0.546, 1.292, -0.931], [0.029, 1.096, 0.562, -0.397, 1.155, 1.226], [0.805, 1.04, -0.157, 1.592, 1.019, -0.082], [0.332, 1.003, -0.75, 0.654, 0.928, -1.468], [0.309, 0.993, -0.752, 0.603, 0.904, -1.48], [0.286, 0.983, -0.752, 0.553, 0.879, -1.49], [0.483, 0.968, -0.645, 0.984, 0.84, -1.243], [0.713, 0.949, -0.345, 1.462, 0.792, -0.545], [0.755, 0.931, 0.019, 1.477, 0.745, 0.282], [0.611, 0.913, 0.333, 1.048, 0.698, 0.957], [0.347, 0.895, 0.512, 0.347, 0.653, 1.264], [0.059, 0.878, 0.52, -0.367, 0.608, 1.129]], "t_c1": [[0.059, 0.878, 0.52, -0.367, 0.608, 1.129], [-0.019, 0.907, 0.526, -0.534, 0.685, 1.084], [-0.096, 0.938, 0.518, -0.691, 0.764, 1.01], [0.158, 0.96, 0.551, -0.121, 0.82, 1.278], [0.503, 0.984, 0.389, 0.746, 0.875, 1.134], [0.503, 0.984, 0.389, 0.746, 0.875, 1.134], [0.464, 0.973, 0.419, 0.643, 0.849, 1.18], [0.362, 0.947, 0.478, 0.378, 0.785, 1.252], [0.257, 0.923, 0.513, 0.111, 0.724, 1.264], [0.154, 0.9, 0.526, -0.141, 0.665, 1.221], [0.059, 0.878, 0.52, -0.367, 0.608, 1.129]], "t_c2": [[0.059, 0.878, 0.52, -0.367, 0.608, 1.129], [-0.187, 1.181, 0.532, -0.815, 1.352, 0.982], [-0.272, 1.513, 0.355, -0.822, 2.064, 0.492], [-0.155, 1.474, 0.481, -0.643, 1.99, 0.831], [0.534, 0.888, 0.318, 0.839, 0.626, 0.999], [0.441, 0.732, -0.282, 0.929, 0.109, -0.26], [0.371, 0.729, -0.345, 0.807, 0.073, -0.424], [0.429, 0.722, -0.252, 0.876, 0.071, -0.199], [0.497, 0.726, -0.015, 0.886, 0.128, 0.327], [0.447, 0.754, 0.232, 0.635, 0.24, 0.804], [0.288, 0.806, 0.427, 0.179, 0.405, 1.1], [0.059, 0.878, 0.52, -0.367, 0.608, 1.129]], "t_fin": [[0.059, 0.878, 0.52, -0.367, 0.608, 1.129], [0.067, 1.173, 0.658, -0.277, 1.334, 1.352], [0.168, 1.503, 0.631, -9e-3, 2.047, 1.178], [0.288, 1.769, 0.423, 0.252, 2.534, 0.621], [0.352, 1.892, 0.086, 0.352, 2.649, -0.146], [0.352, 1.442, 0.573, 0.352, 1.922, 1.202], [0.352, 0.804, 0.301, 0.352, 0.383, 0.97], [0.352, 0.705, 0.013, 0.352, 0.018, 0.405], [0.352, 0.704, 7e-3, 0.352, 0.013, 0.392], [0.352, 0.704, 2e-3, 0.352, 9e-3, 0.38], [0.352, 0.703, -4e-3, 0.352, 5e-3, 0.367], [0.334, 0.709, 0.104, 0.281, 0.061, 0.555], [0.303, 0.725, 0.207, 0.186, 0.137, 0.724], [0.257, 0.75, 0.302, 0.068, 0.232, 0.869], [0.2, 0.785, 0.388, -0.067, 0.343, 0.987], [0.134, 0.828, 0.461, -0.214, 0.469, 1.075], [0.059, 0.878, 0.52, -0.367, 0.608, 1.129]], "t_heavy": [[0.059, 0.878, 0.52, -0.367, 0.608, 1.129], [6e-3, 0.876, 0.51, -0.49, 0.6, 1.061], [-0.044, 0.873, 0.495, -0.601, 0.592, 0.98], [-0.089, 0.87, 0.476, -0.699, 0.582, 0.89], [-0.13, 0.867, 0.454, -0.781, 0.572, 0.793], [-0.167, 0.864, 0.43, -0.849, 0.56, 0.69], [-0.084, 0.87, 0.46, -0.697, 0.585, 0.871], [0.264, 0.892, 0.456, 0.127, 0.642, 1.194], [0.593, 0.933, 0.17, 1.044, 0.723, 0.785], [0.593, 0.933, 0.17, 1.044, 0.723, 0.785], [0.593, 0.933, 0.17, 1.044, 0.723, 0.785], [0.593, 0.933, 0.17, 1.044, 0.723, 0.785], [0.576, 0.896, 0.185, 0.999, 0.7, 0.823], [0.523, 0.814, 0.205, 0.872, 0.655, 0.897], [0.465, 0.751, 0.203, 0.733, 0.63, 0.937], [0.412, 0.711, 0.178, 0.593, 0.629, 0.943], [0.372, 0.694, 0.137, 0.464, 0.653, 0.921], [0.352, 0.703, 0.088, 0.352, 0.703, 0.879]], "f_c1": [[0.518, 1.171, 0.513, 0.597, 1.915, 0.771], [0.4, 1.288, 0.595, 0.41, 2.07, 0.713], [0.271, 1.405, 0.628, 0.276, 2.195, 0.59], [0.246, 1.428, 0.628, 0.258, 2.216, 0.56], [0.246, 1.428, 0.628, 0.258, 2.216, 0.56], [0.359, 1.326, 0.611, 0.36, 2.114, 0.68], [0.494, 1.197, 0.535, 0.553, 1.951, 0.765], [0.518, 1.171, 0.513, 0.597, 1.915, 0.771], [0.518, 1.171, 0.513, 0.597, 1.915, 0.771]], "f_c2": [[0.518, 1.171, 0.513, 0.597, 1.915, 0.771], [0.478, 0.956, 0.41, 0.622, 1.537, 0.927], [0.422, 0.793, 0.232, 0.599, 1.121, 0.929], [0.41, 0.769, 0.19, 0.589, 1.039, 0.911], [0.41, 0.769, 0.19, 0.589, 1.039, 0.911], [0.461, 0.897, 0.36, 0.62, 1.405, 0.945], [0.511, 1.121, 0.497, 0.607, 1.838, 0.817], [0.518, 1.171, 0.513, 0.597, 1.915, 0.771], [0.518, 1.171, 0.513, 0.597, 1.915, 0.771]], "f_c3": [[0.518, 1.171, 0.513, 0.597, 1.915, 0.771], [0.549, 1.043, 0.506, 0.937, 1.68, 0.77], [0.487, 0.853, 0.432, 1.087, 1.246, 0.767], [0.387, 0.734, 0.3, 1.055, 0.881, 0.697], [0.387, 0.734, 0.3, 1.055, 0.881, 0.697], [0.424, 0.768, 0.354, 1.079, 1.003, 0.731], [0.547, 1.021, 0.502, 0.967, 1.635, 0.772], [0.518, 1.171, 0.513, 0.597, 1.915, 0.771], [0.518, 1.171, 0.513, 0.597, 1.915, 0.771]], "f_fin": [[0.518, 1.171, 0.513, 0.597, 1.915, 0.771], [0.18, 1.038, 0.572, 0.044, 1.696, 0.989], [-0.063, 0.918, 0.436, -0.527, 1.455, 0.786], [0.084, 1.153, 0.577, -0.039, 1.888, 0.843], [0.483, 1.511, 0.437, 0.433, 2.28, 0.261], [0.565, 1.64, 0.257, 0.36, 2.341, -0.047], [0.565, 1.64, 0.257, 0.36, 2.341, -0.047], [0.579, 1.549, 0.339, 0.456, 2.304, 0.137], [0.571, 1.382, 0.447, 0.562, 2.173, 0.444], [0.529, 1.206, 0.507, 0.598, 1.964, 0.722], [0.518, 1.171, 0.513, 0.597, 1.915, 0.771], [0.518, 1.171, 0.513, 0.597, 1.915, 0.771], [0.518, 1.171, 0.513, 0.597, 1.915, 0.771]], "f_heavy": [[0.352, 0.703, 0.088, 0.352, 0.703, 0.879], [0.305, 0.695, 0.025, 0.302, 0.62, 0.813], [0.257, 0.696, -0.038, 0.248, 0.547, 0.739], [0.21, 0.707, -0.1, 0.188, 0.486, 0.66], [0.164, 0.726, -0.16, 0.125, 0.438, 0.576], [0.251, 0.807, 0.333, 0.351, 1.158, 1.035], [0.358, 1.594, 0.519, 0.379, 2.324, 0.215], [0.249, 1.826, -0.229, 0.249, 1.582, -0.981], [0.249, 1.826, -0.229, 0.249, 1.582, -0.981], [0.249, 1.826, -0.229, 0.249, 1.582, -0.981], [0.272, 1.883, 0.108, 0.213, 2.099, -0.651], [0.311, 1.738, 0.418, 0.231, 2.342, -0.087], [0.347, 1.44, 0.592, 0.28, 2.224, 0.515], [0.365, 1.09, 0.568, 0.33, 1.784, 0.946], [0.363, 0.81, 0.352, 0.355, 1.173, 1.055], [0.352, 0.703, 0.088, 0.352, 0.703, 0.879]], "dodge": [[0.352, 0.703, 0.088, 0.352, 0.703, 0.879], [0.271, 0.731, -0.221, 0.24, 0.36, 0.477], [0.206, 0.903, -0.481, 0.085, 0.26, -0.035], [0.174, 1.173, -0.631, -0.072, 0.429, -0.526], [0.174, 1.233, -0.645, -0.1, 0.492, -0.611], [0.174, 1.233, -0.645, -0.1, 0.492, -0.611], [0.176, 1.138, -0.62, -0.054, 0.396, -0.472], [0.185, 1.024, -0.569, 8e-3, 0.309, -0.281], [0.202, 0.921, -0.497, 0.072, 0.264, -0.077], [0.224, 0.834, -0.407, 0.137, 0.263, 0.133], [0.251, 0.765, -0.302, 0.199, 0.305, 0.339], [0.281, 0.719, -0.186, 0.256, 0.389, 0.533], [0.313, 0.697, -0.062, 0.305, 0.512, 0.707], [0.345, 0.7, 0.063, 0.345, 0.668, 0.853]], "dash": [[0.352, 0.703, 0.088, 0.352, 0.703, 0.879], [0.316, 0.701, 0.064, 0.322, 0.691, 0.855], [0.283, 0.703, 0.041, 0.307, 0.681, 0.831], [0.26, 0.707, 0.023, 0.307, 0.675, 0.812], [0.26, 0.707, 0.023, 0.307, 0.675, 0.812], [0.263, 0.706, 0.025, 0.307, 0.676, 0.814], [0.279, 0.703, 0.037, 0.307, 0.68, 0.827], [0.295, 0.701, 0.05, 0.311, 0.685, 0.84], [0.313, 0.701, 0.062, 0.32, 0.69, 0.853], [0.332, 0.701, 0.075, 0.334, 0.696, 0.866], [0.352, 0.703, 0.088, 0.352, 0.703, 0.879]], "slide": [[0.352, 0.703, 0.088, 0.352, 0.703, 0.879], [0.287, 0.707, -0.134, 0.28, 0.453, 0.615], [0.222, 0.786, -0.342, 0.194, 0.307, 0.287], [0.159, 0.93, -0.509, 0.097, 0.28, -0.062], [0.147, 0.965, -0.535, 0.077, 0.289, -0.131], [0.147, 0.965, -0.535, 0.077, 0.289, -0.131], [0.163, 0.948, -0.526, 0.104, 0.282, -0.103], [0.184, 0.926, -0.513, 0.137, 0.275, -0.066], [0.205, 0.906, -0.498, 0.169, 0.271, -0.028], [0.226, 0.887, -0.483, 0.2, 0.27, 0.011], [0.248, 0.87, -0.466, 0.23, 0.271, 0.05], [0.269, 0.853, -0.448, 0.258, 0.274, 0.09], [0.291, 0.838, -0.429, 0.285, 0.28, 0.131], [0.313, 0.798, -0.369, 0.31, 0.302, 0.247], [0.334, 0.707, -0.123, 0.334, 0.472, 0.633], [0.352, 0.703, 0.088, 0.352, 0.703, 0.879]], "mantle": [[0.352, 0.703, 0.088, 0.352, 0.703, 0.879], [0.352, 0.942, 0.489, 0.352, 1.506, 1.044], [0.352, 1.389, 0.604, 0.352, 2.18, 0.589], [0.352, 1.779, 0.368, 0.352, 2.322, -0.207], [0.352, 1.887, 0.02, 0.352, 1.983, -0.765], [0.352, 1.887, 0.02, 0.352, 1.983, -0.765], [0.352, 1.885, 0.081, 0.352, 2.063, -0.69], [0.352, 1.782, 0.362, 0.352, 2.32, -0.218], [0.352, 1.55, 0.556, 0.352, 2.305, 0.319], [0.352, 1.25, 0.608, 0.352, 2.022, 0.778], [0.352, 0.96, 0.503, 0.352, 1.546, 1.035], [0.352, 0.759, 0.268, 0.352, 1.002, 1.02], [0.352, 0.703, 0.088, 0.352, 0.703, 0.879]], "parry": [[0.352, 0.703, 0.088, 0.352, 0.703, 0.879], [0.441, 0.813, 0.32, 0.476, 1.161, 1.029], [0.517, 1.037, 0.48, 0.467, 1.66, 0.965], [0.516, 1.326, 0.536, 0.287, 2.063, 0.707], [0.503, 1.385, 0.533, 0.232, 2.121, 0.636], [0.503, 1.385, 0.533, 0.232, 2.121, 0.636], [0.504, 1.368, 0.535, 0.247, 2.106, 0.655], [0.505, 1.347, 0.537, 0.265, 2.088, 0.678], [0.505, 1.327, 0.539, 0.281, 2.068, 0.701], [0.504, 1.306, 0.54, 0.297, 2.047, 0.723], [0.503, 1.285, 0.541, 0.311, 2.025, 0.745], [0.501, 1.264, 0.541, 0.325, 2.002, 0.766], [0.5, 1.252, 0.541, 0.332, 1.988, 0.778]], "hold_s_guard": [[0.23, 0.826, 0.42, 0.019, 1.221, 1.072]], "hold_a_guard": [[0.215, 0.826, 0.428, -0.019, 1.221, 1.072]], "hold_m_guard": [[0.23, 0.826, 0.42, 0.019, 1.221, 1.072]], "hold_sp_guard": [[0.114, 0.826, 0.465, -0.259, 1.221, 1.04]], "hold_t_guard": [[0.114, 0.826, 0.465, -0.259, 1.221, 1.04]], "hold_f_guard": [[0.518, 1.171, 0.513, 0.597, 1.915, 0.771]], "calib_a": [[0.338, 1.129, 0.155, 0.382, 1.635, -0.451]], "calib_b": [[0.44, 0.712, 0.199, 1.168, 0.513, -0.035]], "calib_c": [[0.493, 1.011, 0.251, 0.528, 1.405, 0.936]], "calib_d": [[0.164, 1.04, 0.251, 0.199, 1.434, 0.936]], "calib_e": [[0.165, 0.736, 0.199, -0.587, 0.666, -0.035]], "calib_f": [[0.303, 0.727, 7e-3, 0.235, -0.049, 0.144]] };
    ANIM_TICKS = { "s_c1": 11, "s_c2": 10, "s_c3": 10, "s_fin": 16, "s_heavy": 19, "a_c1": 12, "a_c2": 12, "a_fin": 18, "a_heavy": 21, "m_c1": 13, "m_fin": 19, "m_heavy": 22, "sp_c1": 9, "sp_c2": 10, "sp_c3": 10, "sp_fin": 12, "sp_heavy": 16, "t_c1": 10, "t_c2": 11, "t_fin": 16, "t_heavy": 17, "f_c1": 8, "f_c2": 8, "f_c3": 8, "f_fin": 12, "f_heavy": 15, "dodge": 13, "dash": 10, "slide": 15, "mantle": 12, "parry": 12, "clear": 1, "react_flinch": 6, "react_heavy": 11, "react_stagger": 28, "cast_forward": 12, "cast_raise": 16, "channel": 9, "roar": 18, "slam": 14, "palm": 10, "volley": 13 };
  }
});

// src/combat/anim.ts
import { Player as Player3, system as system2 } from "@minecraft/server";
function comboActId(familyId, step) {
  const pfx = FAM_PREFIX[familyId] ?? "f";
  return `${pfx}_c${step}`;
}
function finisherActId(familyId) {
  const pfx = FAM_PREFIX[familyId] ?? "f";
  return `${pfx}_fin`;
}
function heavyActId(familyId) {
  const pfx = FAM_PREFIX[familyId] ?? "f";
  return `${pfx}_heavy`;
}
function setAnimEnabled(p, enabled) {
  try {
    p.setDynamicProperty(ANIM_KEY, enabled ? void 0 : true);
  } catch {
  }
}
function isAnimEnabled(p) {
  try {
    return p.getDynamicProperty(ANIM_KEY) !== true;
  } catch {
    return true;
  }
}
function playAct(e, name) {
  if (!(e instanceof Player3)) {
    anim(e, name);
    return;
  }
  if (!isAnimEnabled(e)) return;
  lastAct.set(e.id, name);
  const t = system2.currentTick;
  actNow.set(e.id, { name, start: t, until: t + (ANIM_TICKS[name] ?? 14) });
  try {
    e.runCommand(`playanimation @s animation.fendas.${name} none 0.12 "query.any_animation_finished" fendas_act`);
  } catch {
  }
}
function playHold(p, name) {
  if (!isAnimEnabled(p)) return;
  try {
    if (name === "none") p.runCommand(`playanimation @s animation.fendas.clear none 0.3 "query.any_animation_finished" fendas_act`);
    else p.runCommand(`playanimation @s animation.fendas.${name} none 0.25 "query.is_sleeping || query.is_riding || query.is_swimming || query.is_gliding" fendas_act`);
  } catch {
  }
}
var ACTS, ACT_INDEX, FAM_PREFIX, ANIM_KEY, lastAct, actNow;
var init_anim = __esm({
  "src/combat/anim.ts"() {
    "use strict";
    init_blade_paths();
    init_util();
    ACTS = [
      "none",
      "s_c1",
      "s_c2",
      "s_c3",
      "s_fin",
      "s_heavy",
      "a_c1",
      "a_c2",
      "a_fin",
      "a_heavy",
      "m_c1",
      "m_fin",
      "m_heavy",
      "sp_c1",
      "sp_c2",
      "sp_c3",
      "sp_fin",
      "sp_heavy",
      "t_c1",
      "t_c2",
      "t_fin",
      "t_heavy",
      "f_c1",
      "f_c2",
      "f_c3",
      "f_fin",
      "f_heavy",
      "dodge",
      "dash",
      "slide",
      "mantle",
      "parry",
      "cast_forward",
      "cast_raise",
      "roar",
      "slam",
      "palm",
      "volley"
    ];
    ACT_INDEX = Object.fromEntries(ACTS.map((a, i) => [a, i]));
    FAM_PREFIX = {
      sword: "s",
      axe: "a",
      mace: "m",
      spear: "sp",
      trident: "t",
      fists: "f"
    };
    ANIM_KEY = "fendas:animOff";
    lastAct = /* @__PURE__ */ new Map();
    actNow = /* @__PURE__ */ new Map();
  }
});

// src/combat/feel.ts
import { CameraShakeType, system as system3 } from "@minecraft/server";
function feelEnabled(p) {
  try {
    const v = p.getDynamicProperty(FEEL_KEY);
    return v !== false;
  } catch {
    return true;
  }
}
function setFeelEnabled(p, enabled) {
  try {
    p.setDynamicProperty(FEEL_KEY, enabled);
  } catch (e) {
    log("feel: setDynamicProperty falhou", String(e));
  }
}
function shake(p, positional, rotational, durationSec) {
  if (!feelEnabled(p)) return;
  try {
    if (positional > 0) p.camera.addShake({ intensity: clamp(positional, 0, 4), duration: durationSec, type: CameraShakeType.Positional });
    if (rotational > 0) p.camera.addShake({ intensity: clamp(rotational, 0, 4), duration: durationSec, type: CameraShakeType.Rotational });
  } catch (e) {
  }
}
function flash(p) {
  if (!feelEnabled(p)) return;
  try {
    p.camera.fade({ fadeColor: { red: 1, green: 1, blue: 1 }, fadeTime: { fadeInTime: 0.02, holdTime: 0.03, fadeOutTime: 0.14 } });
  } catch {
  }
}
function microHitStop(target) {
  try {
    target.addEffect("slowness", 2, { amplifier: 3, showParticles: false });
  } catch {
  }
}
function hitFeel(p, kind) {
  const cfg = CFG[kind];
  if (!cfg) return;
  shake(p, cfg.positional, cfg.rotational, cfg.dur);
  for (const [id, vol, pitch] of cfg.sounds) sound(p.dimension, id, p.location, vol, pitch);
  if (kind === "perfectDodge") flash(p);
  if (kind === "hurtBig") system3.run(() => microHitStop(p));
}
function dodgeFeel(_p) {
}
function dashFeel(_p) {
}
var FEEL_KEY, CFG;
var init_feel = __esm({
  "src/combat/feel.ts"() {
    "use strict";
    init_util();
    FEEL_KEY = "fendas:feelShake";
    CFG = {
      // ⚖ v0.5.7: bem mais sutil (o tremor escondia as animações)
      light: { positional: 0, rotational: 0, dur: 0, sounds: [] },
      combo: { positional: 0, rotational: 0, dur: 0, sounds: [["hit", 0.25, 1.15]] },
      finisher: { positional: 0.05, rotational: 0.03, dur: 0.1, sounds: [["mace.smash_ground", 0.45, 1.05]] },
      heavy: { positional: 0.08, rotational: 0.04, dur: 0.12, sounds: [["mace.heavy_smash_ground", 0.5, 0.95]] },
      crit: { positional: 0.04, rotational: 0.04, dur: 0.08, sounds: [["item.trident.hit", 0.5, 1.2]] },
      parry: { positional: 0.03, rotational: 0.06, dur: 0.1, sounds: [["item.shield.block", 0.6, 1.1]] },
      perfectDodge: { positional: 0, rotational: 0, dur: 0, sounds: [] },
      hurtBig: { positional: 0.1, rotational: 0.05, dur: 0.15, sounds: [["game.player.hurt", 0.6, 0.85]] }
    };
  }
});

// src/classes/defs.ts
var UNLOCK_LEVELS, CLASSES, CLASS_BY_ID;
var init_defs = __esm({
  "src/classes/defs.ts"() {
    "use strict";
    UNLOCK_LEVELS = [1, 5, 10, 15];
    CLASSES = [
      {
        id: "guerreiro",
        name: "Guerreiro",
        color: "\xA7c",
        role: "Tanque / corpo a corpo",
        fantasy: "A muralha que bate de volta.",
        magic: false,
        attrs: { vig: 6, fol: 5, for: 7, des: 2 },
        passive: "Coura\xE7a: -10% de dano recebido; golpes pesados custam 20% menos stamina.",
        abilities: ["brado", "investida", "pisotao", "trincheira"]
      },
      {
        id: "mago",
        name: "Mago",
        color: "\xA79",
        role: "Dano m\xE1gico em \xE1rea / controle",
        fantasy: "Controle e \xE1rea, com efici\xEAncia.",
        magic: true,
        attrs: { men: 7, int: 9, fol: 2, vig: 2 },
        passive: "Erudi\xE7\xE3o: +25% de regenera\xE7\xE3o de mana; magias que acertam 3+ alvos devolvem 10% do custo.",
        abilities: ["orbe", "lanca_gelo", "teleporte", "meteoro"]
      },
      {
        id: "paladino",
        name: "Paladino",
        color: "\xA7e",
        role: "Tanque / suporte",
        fantasy: "O escudo do grupo.",
        magic: true,
        attrs: { vig: 6, for: 5, fe: 6, men: 3 },
        passive: "Aura Sagrada: aliados a 6 blocos recebem -8% de dano; dano x1,5 contra mortos-vivos.",
        abilities: ["luz", "julgamento", "escudo_fe", "ressurreicao"]
      },
      {
        id: "arqueiro",
        name: "Arqueiro",
        color: "\xA7a",
        role: "Dano \xE0 dist\xE2ncia",
        fantasy: "Precis\xE3o \xE0 dist\xE2ncia.",
        magic: false,
        attrs: { des: 9, fol: 5, vig: 3, men: 3 },
        passive: "Olho de Falc\xE3o: flechas a 20+ blocos causam +25%; esquiva custa 20% menos.",
        abilities: ["saraivada", "flecha_marcadora", "salto_tras", "chuva_flechas"]
      },
      {
        id: "assassino",
        name: "Assassino",
        color: "\xA78",
        role: "Dano explosivo em alvo \xFAnico",
        fantasy: "Quem voc\xEA n\xE3o v\xEA.",
        magic: false,
        attrs: { des: 8, for: 4, fol: 6, vig: 2 },
        passive: "L\xE2mina Oculta: cr\xEDtico pelas costas x2,2; i-frames da esquiva +50%.",
        abilities: ["passo_sombrio", "veneno", "fumaca", "execucao"]
      },
      {
        id: "druida",
        name: "Druida",
        color: "\xA72",
        role: "Suporte / cura em \xE1rea",
        fantasy: "A natureza como arma e rem\xE9dio.",
        magic: true,
        attrs: { fe: 7, men: 6, vig: 4, fol: 3 },
        passive: "Ra\xEDzes: regenera vida pisando em grama ou folhas.",
        abilities: ["bosque", "matilha", "espinhos", "urso"]
      },
      {
        id: "monge",
        name: "Monge",
        color: "\xA76",
        role: "Corpo a corpo veloz / mobilidade",
        fantasy: "O corpo \xE9 a arma.",
        magic: false,
        attrs: { des: 6, fol: 8, for: 4, vig: 2 },
        passive: "Disciplina: socos causam dano de espada (escala com Destreza); 1 esquiva gr\xE1tis a cada 4 s.",
        abilities: ["palma", "rajada_golpes", "passo_vento", "iluminacao"]
      },
      {
        id: "bruxo",
        name: "Bruxo",
        color: "\xA75",
        role: "Dano ao longo do tempo / maldi\xE7\xF5es",
        fantasy: "Pactos e maldi\xE7\xF5es.",
        magic: true,
        attrs: { fe: 7, men: 5, vig: 5, int: 3 },
        passive: "Pacto: sem mana, magias consomem vida (2 de vida = 10 de mana). Amaldi\xE7oados que morrem devolvem 5 de mana.",
        abilities: ["maldicao", "dreno", "servo", "pacto_final"]
      },
      {
        id: "feiticeiro",
        name: "Feiticeiro",
        color: "\xA7d",
        role: "Dano m\xE1gico explosivo / alto risco",
        fantasy: "Poder bruto, risco bruto.",
        magic: true,
        attrs: { int: 8, men: 6, fol: 3, vig: 3 },
        passive: "Sangue Arcano: cada magia gera Sobrecarga (+12% de dano por ponto, m\xE1x. 5). Em 5, a magia \xE9 cr\xEDtica e te queima.",
        abilities: ["lanca_raios", "explosao_arcana", "pele_mana", "tempestade"]
      }
    ];
    CLASS_BY_ID = new Map(CLASSES.map((c) => [c.id, c]));
  }
});

// src/races/defs.ts
var RACES, RACE_BY_ID;
var init_defs2 = __esm({
  "src/races/defs.ts"() {
    "use strict";
    RACES = [
      {
        id: "herdeiro",
        idx: 0,
        name: "Herdeiro do Ch\xE3o",
        plural: "Herdeiros do Ch\xE3o",
        color: "\xA76",
        tagline: "Humanos do Overworld. Teimosia, ferramentas e um ao outro.",
        lore: 'Os \xFAnicos que nunca cruzaram uma Fenda, at\xE9 agora. Constru\xEDram cidades, esqueceram as lendas e chamam todos os outros povos de "os de fora". N\xE3o t\xEAm magia no sangue; t\xEAm teimosia.',
        attrs: { vig: 1, fol: 1 },
        traits: [
          ["Vers\xE1teis", "+1 ponto de atributo extra a cada 5 n\xEDveis."],
          ["Teimosos", "Ser derrubado nas Fendas tira s\xF3 10% do XP do n\xEDvel."]
        ],
        ability: "segundo_folego",
        home: "Caravanas pelo Overworld",
        speech: "Direta, desconfiada, humor seco.",
        names: ["Tom\xE9", "Rosa", "Bento", "Clara", "Joaquim", "In\xEAs", "Martim", "Benedita", "Aur\xE9lio", "Leonor"],
        roles: ["caravaneira", "mascate", "cart\xF3grafo", "ca\xE7adora", "ferreiro ambulante", "cozinheiro de estrada"],
        greet: [
          ["Hm. Mais um aventureiro. S\xF3 n\xE3o mexe na carro\xE7a.", "Se veio pedir fiado, a resposta \xE9 n\xE3o."],
          ["Ah, voc\xEA de novo. Senta, tem caf\xE9.", "Ouvi falar de voc\xEA na estrada. Coisa boa, at\xE9."],
          ["Olha s\xF3 quem chegou! Guardei o melhor pra voc\xEA.", "Se todo mundo fosse como voc\xEA, eu largava a estrada."]
        ],
        talk: [
          "Ilhas voando no c\xE9u. Meu av\xF4 dizia que isso era conversa de b\xEAbado. Meu av\xF4 estava certo, s\xF3 que errado.",
          "Os de fora acham a gente simples. Simples \xE9 quem sobrevive sem asa, sem sombra, sem magia.",
          "Sabe o que mata mais aventureiro que drag\xE3o? Fome. Leva p\xE3o.",
          "Vi um elfo cinza ontem. Olhou pra mim como quem olha pra um quadro velho.",
          "As caravanas se ajudam. Se achar uma carro\xE7a tombada, avisa."
        ],
        shop: [
          { name: "6 P\xE3es", item: "minecraft:bread", amount: 6, price: 2 },
          { name: "16 Tochas", item: "minecraft:torch", amount: 16, price: 2 },
          { name: "4 Lingotes de Ferro", item: "minecraft:iron_ingot", amount: 4, price: 6 },
          { name: "Fragmento de Fenda", item: "fendas:fragmento_fenda", amount: 1, price: 13 },
          { name: "Sela", item: "minecraft:saddle", amount: 1, price: 12, rep: 25 },
          { name: "Ma\xE7\xE3 Dourada", item: "minecraft:golden_apple", amount: 1, price: 9, rep: 50 },
          { name: "Capa de Caravaneiro \xA78(Honrado)", item: "minecraft:leather_horse_armor", amount: 1, price: 30, rep: 70 }
        ]
      },
      {
        id: "shadar",
        idx: 1,
        name: "Shadar-kai",
        plural: "Shadar-kai",
        color: "\xA75",
        tagline: "Elfos que a Sombra engoliu. Marcados com dor e beleza.",
        lore: "Entraram numa Fenda para a Sombra h\xE1 mil anos, fugindo de uma guerra, e nunca sa\xEDram por inteiro. L\xE1, cores e emo\xE7\xF5es desbotam; para n\xE3o sumir, se marcam com tatuagens de prata, correntes e cicatrizes rituais. Cada um carrega um V\xE9u: um peda\xE7o de sombra costurado \xE0 alma.",
        attrs: { des: 1, int: 1 },
        traits: [
          ["Vis\xE3o do V\xE9u", "Vis\xE3o noturna autom\xE1tica no escuro."],
          ["Pacto Sombrio", "Esquiva com +2 ticks de invencibilidade e rastro de sombra que fere (2)."],
          ["Desbotar", "Sob sol direto no Overworld: -5% de dano causado."]
        ],
        ability: "passo_veu",
        home: "Enclave do V\xE9u",
        speech: "Pausada, po\xE9tica, fatalista.",
        names: ["Vaelith", "Sereth", "Nyxara", "Kaelan", "Ithrae", "Moriel", "Zyrrin", "Thessaly", "Auren", "Valdris"],
        roles: ["tecel\xE3 de v\xE9us", "guardi\xE3o do enclave", "tatuadora de prata", "ca\xE7ador de ecos", "cantora do crep\xFAsculo"],
        greet: [
          ["Voc\xEA ainda tem cores demais. Isso passa.", "Fale baixo. A sombra escuta."],
          ["Andarilho. Sua presen\xE7a desbota menos que a dos outros.", "Voltou. Interessante."],
          ["Para voc\xEA, abro o V\xE9u. Pouco. Mas abro.", "H\xE1 mil anos n\xE3o digo isto: bem-vindo."]
        ],
        talk: [
          "Tudo desbota, andarilho. At\xE9 a tempestade. S\xF3 a dor fica n\xEDtida \u2014 por isso a guardamos na pele.",
          "N\xE3o confie em quem promete para sempre. Para sempre \xE9 o lugar de onde viemos.",
          "A prata nas nossas peles n\xE3o \xE9 enfeite. \xC9 \xE2ncora. Sem ela, a Sombra nos leva de volta.",
          "Z\xE9fira lembra-me de n\xF3s: presa por quem tinha medo dela.",
          "Os humanos riem alto. \xC0s vezes, \xE0 noite, tento lembrar como se faz."
        ],
        shop: [
          { name: "P\xE9rola do Fim", item: "minecraft:ender_pearl", amount: 1, price: 4 },
          { name: "4 Fragmentos de Ametista", item: "minecraft:amethyst_shard", amount: 4, price: 3 },
          { name: "8 Pedras-negras Polidas", item: "minecraft:polished_blackstone", amount: 8, price: 2 },
          { name: "Lanterna de Alma \xD74", item: "minecraft:soul_lantern", amount: 4, price: 4, rep: 25 },
          { name: "Fragmento de Eco", item: "minecraft:echo_shard", amount: 1, price: 18, rep: 50 },
          { name: "Fragmentos de Eco \xD72 \xA78(Honrado)", item: "minecraft:echo_shard", amount: 2, price: 32, rep: 70 }
        ]
      },
      {
        id: "mudapele",
        idx: 2,
        name: "Mudapele",
        plural: "Mudapeles",
        color: "\xA72",
        tagline: "Metamorfos da Selva-Que-Muda. Nunca a mesma forma duas vezes.",
        lore: 'Nascidos na Selva-Que-Muda, onde nada tem forma fixa por mais de uma esta\xE7\xE3o. Todo Mudapele tem uma pele-m\xE3e \u2014 o animal que o sonhou \u2014 e passa a vida tentando n\xE3o perder a forma de gente. Vivem em bandos e acham os outros povos "duros demais".',
        attrs: { for: 1, fol: 1 },
        traits: [
          ["Instinto", "Abaixo de 30% de vida: Velocidade I e stamina regenera 30% mais r\xE1pido."],
          ["Faro", "Nomeados a at\xE9 32 blocos ficam marcados."]
        ],
        ability: "forma_bestial",
        home: "Bosque Mutante",
        speech: "R\xE1pida, sensorial, cheia de cheiros.",
        names: ["Rauk", "Ysha", "Garrafunda", "Tsuli", "Mohr", "Kiva", "Brann-de-Lua", "Ossa", "Fen", "Uurak"],
        roles: ["farejadora", "contador de hist\xF3rias", "ca\xE7adora do bando", "xam\xE3 de ossos", "rastreador"],
        greet: [
          ["*fareja* Ferro e medo. Voc\xEA cheira a cidade.", "Pare. Deixa eu sentir seu cheiro primeiro."],
          ["Ahh, o cheiro conhecido! Venha, venha.", "O bando lembra de voc\xEA. Bom cheiro."],
          ["Irm\xE3o-de-bando! Corre com a gente esta noite?", "Pra voc\xEA, at\xE9 a pele-m\xE3e abre os olhos."]
        ],
        talk: [
          "Voc\xEAs ficam presos numa forma s\xF3 a vida toda? Que coisa triste.",
          "Minha pele-m\xE3e \xE9 uma raposa. \xC0s vezes acordo com vontade de cavar. Normal.",
          "Os Nomeados t\xEAm cheiro de raiva velha. D\xE1 pra sentir de longe.",
          "No Bosque, as \xE1rvores mudam de lugar quando ningu\xE9m olha. Aqui elas s\xE3o\u2026 teimosas.",
          "Uma hist\xF3ria n\xE3o se conta, se dan\xE7a. Mas voc\xEA n\xE3o ia aguentar a dan\xE7a."
        ],
        shop: [
          { name: "6 Bifes Assados", item: "minecraft:cooked_beef", amount: 6, price: 3 },
          { name: "8 Couros", item: "minecraft:leather", amount: 8, price: 3 },
          { name: "12 Ossos", item: "minecraft:bone", amount: 12, price: 2 },
          { name: "P\xE9 de Coelho", item: "minecraft:rabbit_foot", amount: 1, price: 5, rep: 25 },
          { name: "Armadura de Lobo", item: "minecraft:wolf_armor", amount: 1, price: 16, rep: 50 },
          { name: "Garra Ritual da Pele-M\xE3e \xA78(Honrado)", item: "minecraft:bone_block", amount: 2, price: 22, rep: 70 }
        ]
      },
      {
        id: "feerico",
        idx: 3,
        name: "Fe\xE9rico",
        plural: "Fe\xE9ricos da Corte do Orvalho",
        color: "\xA7d",
        tagline: "Fadas que vivem enquanto algu\xE9m lembrar seus nomes.",
        lore: "V\xEAm da Corte do Orvalho, onde o tempo \xE9 feito de promessas. Um fe\xE9rico vive enquanto houver algu\xE9m que lembre o seu nome \u2014 por isso colecionam favores, hist\xF3rias e d\xEDvidas. Ferro frio queima a pele deles. Nunca mentem; s\xF3 escolhem muito bem as verdades.",
        attrs: { men: 1, fe: 1 },
        traits: [
          ["Asas de Orvalho", "Agachar no ar = planar. Dano de queda pela metade."],
          ["Glamour", "8% de chance de um golpe inimigo errar."],
          ["Ferro Frio", "Segurando arma de ferro: -15% de dano."]
        ],
        ability: "encanto_feerico",
        ability2: "laco_espinhos",
        home: "Corte do Orvalho",
        speech: "Musical, enigm\xE1tica, sempre falando de trocas.",
        names: ["Pervinca", "Orvalhina", "Lumbrel", "Cardo", "S\xE1lvia-que-Ri", "Fiandeira", "Tremo\xE7o", "Bris\xE9lia", "Musgoso", "Nen\xFAfar"],
        roles: ["guardi\xE3 de promessas", "colhedor de orvalho", "contadora de d\xEDvidas", "bardo da Corte", "jardineira de cogumelos"],
        greet: [
          ["Um nome novo! Diga-o devagar, quero guard\xE1-lo.", "Cuidado com o ferro, querido. E com o que promete."],
          ["Voc\xEA voltou \u2014 e eu me lembro de voc\xEA. Isso nos torna pr\xF3ximos.", "Tem favor para trocar hoje?"],
          ["Seu nome est\xE1 escrito no meu orvalho. Que honra m\xFAtua!", "Para voc\xEA, uma verdade inteira. Raro, raro."]
        ],
        talk: [
          "Um favor por um favor. Justo, n\xE3o \xE9? Sempre \xE9, at\xE9 voc\xEA descobrir o pre\xE7o.",
          "Se esquecerem meu nome, eu viro n\xE9voa. Ent\xE3o, por favor: Pervinca. Repita.",
          "Ferro frio \xE9 a \xFAnica coisa honesta neste mundo. D\xF3i exatamente o quanto promete.",
          "Os Shadar-kai s\xE3o lindos e tristes. Como orvalho \xE0s tr\xEAs da manh\xE3.",
          "Nunca aceite comida da Corte sem perguntar quanto ela custa em lembran\xE7as."
        ],
        shop: [
          { name: "8 Bagas Brilhantes", item: "minecraft:glow_berries", amount: 8, price: 3 },
          { name: "3 Garrafas de Mel", item: "minecraft:honey_bottle", amount: 3, price: 3 },
          { name: "4 Cenouras Douradas", item: "minecraft:golden_carrot", amount: 4, price: 5 },
          { name: "8 Frascos de Experi\xEAncia", item: "minecraft:experience_bottle", amount: 8, price: 8, rep: 25 },
          { name: "Totem da Imortalidade", item: "minecraft:totem_of_undying", amount: 1, price: 40, rep: 50 },
          { name: "Fio de Orvalhim \xA78(Honrado)", item: "minecraft:string", amount: 1, price: 20, rep: 70 }
        ]
      },
      {
        id: "ventano",
        idx: 4,
        name: "Ventano",
        plural: "Ventanos",
        color: "\xA7b",
        tagline: "Aeromantes do Arquip\xE9lago. Netos de quem acorrentou a tempestade.",
        lore: "Descendentes da civiliza\xE7\xE3o que prendeu a tempestade e construiu o Santu\xE1rio. Quando Z\xE9fira despertou, entenderam que seus av\xF3s n\xE3o a derrotaram: a acorrentaram \u2014 e ela tinha motivos. Carregam culpa e penas nos cabelos.",
        attrs: { des: 1, men: 1 },
        traits: [
          ["P\xE9s de Vento", "Salto I permanente; sem dano de queda no Arquip\xE9lago."],
          ["Herdeiros da Corrente", "-15% de dano vindo de Z\xE9fira e dos Brisantes."]
        ],
        ability: "lufada",
        home: "Santu\xE1rio dos Ventos",
        speech: "Calma, ritual\xEDstica; fala do vento como pessoa.",
        names: ["Aerin", "Soraya", "Tavi", "Nimbo", "Isaura", "Ventura", "Ciro", "Halina", "Zaqueu", "Or\xE1culo Ventana"],
        roles: ["guardi\xE3 do Santu\xE1rio", "leitor de correntes", "tecel\xE3 de penas", "sineiro", "piloto de rajadas"],
        greet: [
          ["O vento trouxe voc\xEA. Ainda n\xE3o sei se \xE9 boa not\xEDcia.", "Respire fundo. Aqui, o ar tem mem\xF3ria."],
          ["As correntes falam bem de voc\xEA, andarilho.", "Seja bem-vindo de volta ao Santu\xE1rio."],
          ["O vento canta seu nome. Isso n\xE3o acontece com qualquer um.", "Voc\xEA \xE9 da corrente agora. Fam\xEDlia de ar."]
        ],
        talk: [
          "O vento lembra de tudo. At\xE9 do que fizemos com ela.",
          "Nossos av\xF3s chamaram de vit\xF3ria. Eram correntes. Z\xE9fira gritou por cem anos dentro do Trono.",
          "Os Forjados eram nossos guardas. Agora t\xEAm almas \u2014 e perguntas. Merecem respostas.",
          "Cada pena no cabelo \xE9 um nome de quem caiu no vazio. Eu tenho onze.",
          "Se um dia derrotarem Z\xE9fira, perguntem a ela o que queria. Ningu\xE9m nunca perguntou."
        ],
        shop: [
          { name: "12 Penas", item: "minecraft:feather", amount: 12, price: 2 },
          { name: "Cristal de Brisa", item: "fendas:cristal_brisa", amount: 1, price: 5 },
          { name: "4 Cargas de Vento", item: "minecraft:wind_charge", amount: 4, price: 4 },
          { name: "Chave de Expedi\xE7\xE3o Nv 2", item: "chave:2", amount: 1, price: 12, rep: 25 },
          { name: "Selo do Vento", item: "fendas:selo_vento", amount: 1, price: 40, rep: 50 },
          { name: "Cristais de Brisa \xD73 \xA78(Honrado)", item: "fendas:cristal_brisa", amount: 3, price: 28, rep: 70 }
        ]
      },
      {
        id: "forjado",
        idx: 5,
        name: "Forjado",
        plural: "Forjados",
        color: "\xA73",
        tagline: "Construtos de pedra e cobre que ganharam alma por acidente.",
        lore: "Corpos de pedra, cobre e cristal constru\xEDdos pelos Ventanos para guardar a pris\xE3o de Z\xE9fira. Quando ela acordou, o vento entrou neles tamb\xE9m: cada Forjado tem um Cora\xE7\xE3o de Brisa no peito e, com ele, uma alma que ningu\xE9m planejou. Ainda est\xE3o descobrindo o que \xE9 querer coisas.",
        attrs: { vig: 2, for: 1, des: -1 },
        traits: [
          ["Corpo de Pedra", "-10% de dano recebido; stamina m\xE1xima -10."],
          ["Resson\xE2ncia", "Regenera vida devagar sobre cobre, ferro ou pedra lapidada."]
        ],
        ability: "nucleo",
        home: "Forja Desperta (Mina Flutuante)",
        speech: "Literal, curiosa, solene.",
        names: ["Unidade Brosk", "Cobre-7", "Martelo", "Pedrina", "Guarda Orvan", "Ressoa", "Bigorna", "Vig\xEDlia", "Crisol", "T\xE1lus"],
        roles: ["ferreiro de cobre", "guarda desperto", "estudante de sentimentos", "minerador ressonante", "arquivista de runas"],
        greet: [
          ["Sauda\xE7\xE3o. Classifica\xE7\xE3o de voc\xEA: desconhecida.", "Pergunta: voc\xEA veio consertar ou quebrar?"],
          ["Reconhecimento: amigo prov\xE1vel. N\xFAcleo aquecido 2%.", "Voc\xEA retornou. Registro: isto \xE9 agrad\xE1vel."],
          ["Registro: voc\xEA \xE9 'amigo'. Defini\xE7\xE3o atualizada.", "N\xFAcleo aquecido. Hip\xF3tese: isto \xE9 felicidade."]
        ],
        talk: [
          "Pergunta: o que \xE9 'saudade'? Resposta pendente. Suspeito que \xE9 o que sinto pela forja quando saio.",
          "Fomos feitos para guardar uma pris\xE3o. A pris\xE3o abriu. Prop\xF3sito: indefinido. Isto \xE9 liberdade?",
          "Os Ventanos nos fizeram. N\xE3o sei se devo raiva ou gratid\xE3o. Calculando h\xE1 40 anos.",
          "Cobre fica verde com o tempo. N\xF3s tamb\xE9m. Chamamos de 'envelhecer com dignidade'.",
          "Observa\xE7\xE3o: humanos dormem um ter\xE7o da vida. Ineficiente. Invej\xE1vel."
        ],
        shop: [
          { name: "8 Lingotes de Cobre", item: "minecraft:copper_ingot", amount: 8, price: 2 },
          { name: "6 Lingotes de Ferro", item: "minecraft:iron_ingot", amount: 6, price: 8 },
          { name: "Bloco de Carv\xE3o \xD72", item: "minecraft:coal_block", amount: 2, price: 3 },
          { name: "Bigorna", item: "minecraft:anvil", amount: 1, price: 14, rep: 25 },
          { name: "Fragmento de Netherite", item: "minecraft:netherite_scrap", amount: 1, price: 45, rep: 50 },
          { name: "Placa de Cobre Viva \xD74 \xA78(Honrado)", item: "minecraft:copper_block", amount: 4, price: 24, rep: 70 }
        ]
      }
    ];
    RACE_BY_ID = new Map(RACES.map((r) => [r.id, r]));
  }
});

// src/combat/state.ts
import { EntityDamageCause, world as world3 } from "@minecraft/server";
function getRT(p) {
  let r = rts.get(p.id);
  if (!r) {
    r = {
      st: 100,
      mp: 50,
      lastSpend: 0,
      lastCombat: -9999,
      dodgeUntil: 0,
      exhaustedUntil: 0,
      heavyUntil: 0,
      weakUntil: 0,
      lastSneak: -100,
      freeDodgeAt: 0,
      overcharge: 0,
      overchargeDecay: 0,
      cd: /* @__PURE__ */ new Map(),
      vigorApplied: -1,
      lastY: 0,
      beastUntil: 0,
      comboStep: 0,
      comboFamily: "",
      comboDeadline: 0,
      lastSwingTick: -9999,
      pendingStep: 0,
      pendingFamily: "",
      pendingExpiry: 0,
      dodgeStartTick: -9999,
      perfectBonusUntil: 0,
      airDashUsed: false,
      lastJumpTapTick: -9999,
      dashCdUntil: 0,
      slideUntil: 0,
      mantleCdUntil: 0
    };
    rts.set(p.id, r);
  }
  return r;
}
function dropRT(id) {
  rts.delete(id);
}
function mpRegenPerSec(d, inCombat) {
  let r = (inCombat ? 1.5 : 3) * (1 + 0.04 * (total(d, "men") - 1));
  if (d.cls === "mago") r *= 1.25;
  return r;
}
function spendSt(p, amount) {
  const r = getRT(p);
  r.lastSpend = now();
  if (r.st >= amount) {
    r.st -= amount;
    if (r.st <= 0.01) exhaust(p);
    return true;
  }
  r.st = 0;
  exhaust(p);
  return false;
}
function exhaust(p) {
  const r = getRT(p);
  r.st = 0;
  r.exhaustedUntil = now() + 30;
  try {
    p.addEffect("slowness", 30, { amplifier: 0, showParticles: false });
  } catch {
  }
  try {
    p.playSound("random.breath", { volume: 0.6, pitch: 0.7 });
  } catch {
  }
}
function spendMp(p, amount) {
  const r = getRT(p);
  const d = getData(p);
  if (r.mp >= amount) {
    r.mp -= amount;
    return true;
  }
  if (d.cls === "bruxo") {
    const falta = amount - r.mp;
    const vida = Math.ceil(falta / 10 * 2);
    const h = p.getComponent("minecraft:health");
    if (h && h.currentValue > vida + 1) {
      r.mp = 0;
      p.applyDamage(vida, { cause: EntityDamageCause.magic });
      particle(p.dimension, "minecraft:soul_particle", { ...p.location, y: p.location.y + 1 });
      return true;
    }
  }
  msg(p, "\xA7bMana insuficiente.");
  return false;
}
function applyVigor(p) {
  const d = getData(p);
  const r = getRT(p);
  const extraHp = 2 * (total(d, "vig") - 1);
  const levels = Math.floor(extraHp / 4);
  const has2 = p.getEffect("health_boost");
  if (r.vigorApplied === levels && (levels === 0 || has2 && has2.amplifier === levels - 1)) return;
  r.vigorApplied = levels;
  try {
    p.removeEffect("health_boost");
    if (levels > 0) p.addEffect("health_boost", 2e7, { amplifier: levels - 1, showParticles: false });
  } catch {
  }
}
function levelCap() {
  return worldGet("zefira_derrotada", false) ? 35 : 20;
}
function addXp(p, amount, reason = "") {
  const d = getData(p);
  let amt = Math.round(amount);
  if (d.rest > 0) {
    const bonus = Math.min(d.rest, amt);
    d.rest -= bonus;
    amt += bonus;
  }
  const cap = levelCap();
  if (d.lvl >= cap) {
    d.xp = Math.min(d.xp + amt, xpToNext(d.lvl));
    markDirty(p);
    return;
  }
  d.xp += amt;
  let up2 = 0;
  while (d.lvl < cap && d.xp >= xpToNext(d.lvl)) {
    d.xp -= xpToNext(d.lvl);
    d.lvl++;
    d.pts += 2;
    up2++;
  }
  markDirty(p);
  if (reason) {
    try {
      p.onScreenDisplay.updateSubtitle(`\xA7a+${amt} XP \xA77${reason}`);
    } catch {
    }
  }
  if (up2 > 0) {
    sound(p.dimension, "random.levelup", p.location);
    for (let i = 0; i < 6; i++)
      particle(p.dimension, "minecraft:totem_particle", {
        x: p.location.x + Math.cos(i) * 0.8,
        y: p.location.y + 1 + i % 3 * 0.3,
        z: p.location.z + Math.sin(i) * 0.8
      });
    fx(p.dimension, "fendas:circle", { ...p.location, y: p.location.y + 0.05 }, { color: COL.sagrado, radius: 4, life: 1.6 });
    fx(p.dimension, "fendas:column", p.location, { color: COL.sagrado, radius: 0.7, count: 50, speed: 4 });
    fx(p.dimension, "fendas:spiral", p.location, { color: COL.branco, radius: 1, count: 40, speed: 3 });
    try {
      showTitle(p, `\xA76N\xEDvel ${d.lvl}`, {
        subtitle: `\xA7e+${2 * up2} pontos de atributo \xA77(Di\xE1rio \u2192 Atributos)`,
        fadeInDuration: 5,
        stayDuration: 50,
        fadeOutDuration: 10
      });
    } catch {
    }
    const cls = CLASS_BY_ID.get(d.cls);
    if (cls) {
      for (const lv of [5, 10, 15]) {
        if (d.lvl >= lv && d.lvl - up2 < lv)
          msg(p, `\xA76Novo marco de habilidade (n\xEDvel ${lv}) \u2014 chega numa pr\xF3xima vers\xE3o do Fendas.`);
      }
    }
  }
}
function xpPenalty(p) {
  const d = getData(p);
  const loss = Math.floor(d.xp * 0.2);
  d.xp -= loss;
  markDirty(p);
  return loss;
}
function setClass(p, id) {
  const d = getData(p);
  const c = CLASS_BY_ID.get(id);
  if (!c) return;
  d.cls = id;
  for (const k of ATTR_KEYS) d.attr[k] = 1 + (c.attrs[k] ?? 0);
  d.abil = 0;
  markDirty(p);
  const r = getRT(p);
  r.st = maxSt(d);
  r.mp = maxMp(d);
  r.vigorApplied = -1;
  applyVigor(p);
}
var rts, total, isMagic, maxSt, maxMp, stRegenPerSec, exhausted, xpToNext;
var init_state = __esm({
  "src/combat/state.ts"() {
    "use strict";
    init_data();
    init_defs();
    init_util();
    init_defs2();
    rts = /* @__PURE__ */ new Map();
    total = (d, k) => d.attr[k] + d.bonus[k] + (RACE_BY_ID.get(d.race)?.attrs[k] ?? 0);
    isMagic = (d) => !!CLASS_BY_ID.get(d.cls)?.magic;
    maxSt = (d) => 100 + 8 * (total(d, "fol") - 1) - (d.race === "forjado" ? 10 : 0);
    maxMp = (d) => 50 + 10 * (total(d, "men") - 1) + (isMagic(d) ? 50 : 0);
    stRegenPerSec = (d) => 22 * (1 + 0.03 * (total(d, "fol") - 1));
    exhausted = (p) => now() < getRT(p).exhaustedUntil;
    xpToNext = (n) => 60 + 40 * n + 6 * n * n;
  }
});

// src/build/scaling.ts
import { EquipmentSlot } from "@minecraft/server";
function curve(attr) {
  const p = Math.max(0, attr - 1);
  return Math.min(p, 19) * 0.025 + Math.max(0, Math.min(p, 39) - 19) * 0.0125 + Math.max(0, p - 39) * 4e-3;
}
function scaleBonus(p, sc) {
  const d = getData(p);
  let b = 0;
  for (const [k, L] of Object.entries(sc)) b += COEF[L] * curve(total(d, k));
  return b;
}
function fmtScaling(sc) {
  const NAMES2 = { vig: "VIG", fol: "FOL", men: "MEN", for: "FOR", des: "DES", int: "INT", fe: "F\xC9" };
  const parts = Object.entries(sc).map(([k, L]) => `${NAMES2[k]} ${LETTER_COLOR[L]}${L}\xA7r`);
  return parts.length ? parts.join("  ") : "\xA77\u2014";
}
function weaponKind(item) {
  const id = item?.typeId ?? "";
  if (!item) return "fists";
  if (CUSTOM_WEAPONS[id]) return CUSTOM_WEAPONS[id].kind;
  if (id.includes("_sword") || id.includes("fendas:lamina")) return "sword";
  if (id.endsWith("_axe")) return "axe";
  if (id === "minecraft:mace") return "mace";
  if (id.includes("_spear")) return "spear";
  if (id === "minecraft:trident") return "trident";
  if (id === "minecraft:bow" || id === "minecraft:crossbow") return "bow";
  return "";
}
function weaponScaling(item) {
  try {
    const lore2 = item?.getLore().join(" ") ?? "";
    for (const [tag, name, sc] of LORE_SCALING) if (lore2.includes(tag)) return { name, sc };
  } catch {
  }
  const cw = item ? CUSTOM_WEAPONS[item.typeId] : void 0;
  if (cw) return cw;
  const k = weaponKind(item);
  return k ? WEAPON_SCALING[k] : void 0;
}
function weaponMult(p, item) {
  const it = item ?? mainhand(p);
  const ws = weaponScaling(it);
  return 1 + (ws ? scaleBonus(p, ws.sc) : 0);
}
function mainhand(p) {
  try {
    return p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
  } catch {
    return void 0;
  }
}
function offhand(p) {
  try {
    return p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Offhand);
  } catch {
    return void 0;
  }
}
function fits(c, school) {
  if (school === "feitico") return c.kind === "cajado";
  if (school === "milagre") return c.kind === "selo";
  if (school === "encantamento") return true;
  return false;
}
function catalystFor(p, school) {
  let best;
  for (const it of [mainhand(p), offhand(p)]) {
    const c = it ? CATALYSTS[it.typeId] : void 0;
    if (!c || !fits(c, school)) continue;
    const m = 1 + scaleBonus(p, c.sc);
    if (!best || m > best.mult) best = { cat: c, mult: m };
  }
  return best;
}
var COEF, LETTER_COLOR, WEAPON_SCALING, LORE_SCALING, CUSTOM_WEAPONS, SCHOOL_NAME, CATALYSTS;
var init_scaling = __esm({
  "src/build/scaling.ts"() {
    "use strict";
    init_data();
    init_state();
    COEF = { E: 0.3, D: 0.55, C: 0.8, B: 1, A: 1.25, S: 1.5, "S+": 1.75 };
    LETTER_COLOR = { E: "\xA77", D: "\xA7f", C: "\xA7a", B: "\xA7b", A: "\xA7d", S: "\xA76", "S+": "\xA7c" };
    WEAPON_SCALING = {
      sword: { name: "Espada", sc: { for: "C", des: "C" } },
      axe: { name: "Machado", sc: { for: "B", des: "E" } },
      mace: { name: "Ma\xE7a", sc: { for: "A" } },
      spear: { name: "Lan\xE7a", sc: { des: "B", for: "D" } },
      trident: { name: "Tridente", sc: { des: "C", fe: "D" } },
      fists: { name: "Punhos", sc: { des: "B", for: "D" } },
      bow: { name: "Arco", sc: { des: "B" } }
    };
    LORE_SCALING = [
      ["fendas:lamina", "L\xE2mina Tempestuosa", { des: "B", fe: "S+" }],
      ["fendas:arco", "Arco do C\xE9u Partido", { des: "S" }]
    ];
    CUSTOM_WEAPONS = {
      "fendas:celeste_sword": { kind: "sword", name: "Espada Celeste", sc: { for: "D", des: "B" } },
      "fendas:runic_axe": { kind: "axe", name: "Machado R\xFAnico", sc: { for: "A", int: "D" } },
      "fendas:gale_spear": { kind: "spear", name: "Lan\xE7a dos Ventos", sc: { des: "A" } },
      "fendas:dawn_mace": { kind: "mace", name: "Ma\xE7a da Aurora", sc: { for: "B", fe: "B" } }
    };
    SCHOOL_NAME = {
      tecnica: "\xA7eT\xE9cnica",
      feitico: "\xA79Feiti\xE7o",
      milagre: "\xA76Milagre",
      encantamento: "\xA7dEncantamento",
      racial: "\xA7aRacial"
    };
    CATALYSTS = {
      "fendas:cajado_aprendiz": { id: "fendas:cajado_aprendiz", name: "Cajado do Aprendiz", kind: "cajado", sc: { int: "C", fe: "E" } },
      "fendas:selo_sagrado": { id: "fendas:selo_sagrado", name: "Selo Sagrado", kind: "selo", sc: { fe: "C", int: "E" } },
      "fendas:cajado_erudito": { id: "fendas:cajado_erudito", name: "Cajado do Erudito", kind: "cajado", sc: { int: "A" } },
      "fendas:cajado_tormenta": { id: "fendas:cajado_tormenta", name: "Cajado da Tormenta", kind: "cajado", sc: { int: "B", fe: "B" } },
      "fendas:selo_aurora": { id: "fendas:selo_aurora", name: "Selo da Aurora", kind: "selo", sc: { fe: "A" } },
      "fendas:selo_eclipse": { id: "fendas:selo_eclipse", name: "Selo do Eclipse", kind: "selo", sc: { fe: "B", int: "B" } },
      "fendas:cajado_ventania": { id: "fendas:cajado_ventania", name: "Cajado da Ventania", kind: "cajado", sc: { int: "B", fe: "D" }, costMult: 0.85 }
    };
  }
});

// src/combat/lockon.ts
import { AimAssistCategorySettings, AimAssistPresetSettings, AimAssistTargetMode, MolangVariableMap as MolangVariableMap2, system as system4, world as world4 } from "@minecraft/server";
function aimDir(p) {
  const t = lockTarget(p);
  if (t && living(t)) {
    const eye = p.getHeadLocation();
    const a = aimPoint(t);
    const d = { x: a.x - eye.x, y: a.y - eye.y, z: a.z - eye.z };
    const l = Math.hypot(d.x, d.y, d.z) || 1;
    return { x: d.x / l, y: d.y / l, z: d.z / l };
  }
  return p.getViewDirection();
}
function aimPoint(e) {
  try {
    const h = e.getHeadLocation();
    return { x: h.x, y: (h.y + e.location.y) / 2 + 0.3, z: h.z };
  } catch {
    return { ...e.location, y: e.location.y + 1 };
  }
}
function pickTarget(p) {
  const eye = p.getHeadLocation();
  const v = p.getViewDirection();
  let best;
  let bestScore = 1e9;
  for (const e of p.dimension.getEntities({ location: p.location, maxDistance: LOCK_CFG.range })) {
    if (e.id === p.id || !isTarget(e) || !living(e)) continue;
    const a = aimPoint(e);
    const d = { x: a.x - eye.x, y: a.y - eye.y, z: a.z - eye.z };
    const len2 = Math.hypot(d.x, d.y, d.z) || 1;
    const cos = (d.x * v.x + d.y * v.y + d.z * v.z) / len2;
    const ang = Math.acos(Math.max(-1, Math.min(1, cos))) * 180 / Math.PI;
    if (ang > LOCK_CFG.coneDeg) continue;
    const score = ang * 2 + len2;
    if (score < bestScore) {
      bestScore = score;
      best = e;
    }
  }
  return best;
}
function toggleLock(p) {
  if (locks.has(p.id)) {
    release(p, "\xA77Mira solta.");
    return;
  }
  const t = pickTarget(p);
  if (!t) {
    p.onScreenDisplay.setActionBar("\xA77Nenhum inimigo na mira para travar.");
    return;
  }
  locks.set(p.id, { target: t, lostTicks: 0 });
  let name = t.typeId.replace(/^\w+:/, "");
  try {
    if (t.nameTag) name = t.nameTag;
  } catch {
  }
  p.onScreenDisplay.setActionBar(`\xA7c\u25CE \xA7fAlvo: \xA7e${name} \xA77(habilidades e investidas miram nele)`);
  try {
    p.playSound("random.click", { pitch: 1.6, volume: 0.6 });
  } catch {
  }
}
function registerAssist() {
  try {
    const reg2 = world4.getAimAssist();
    if (!reg2.getCategory("fendas:inimigos")) {
      const c = new AimAssistCategorySettings("fendas:inimigos");
      c.defaultEntityPriority = 0;
      c.defaultBlockPriority = 0;
      c.setEntityTypeFamilyPriorities({ monster: 100, fendas_inimigo: 100, boss: 120 });
      reg2.addCategory(c);
    }
    if (!reg2.getPreset("fendas:trava")) {
      const ps = new AimAssistPresetSettings("fendas:trava");
      ps.defaultItemSettings = "fendas:inimigos";
      ps.handSettings = "fendas:inimigos";
      ps.setExcludedEntityTypeFamilyTargets(["player"]);
      reg2.addPreset(ps);
    }
    assistReady = true;
  } catch (e) {
    console.warn("[Fendas] aim assist indispon\xEDvel:", String(e));
  }
}
function setAssist(p, on) {
  if (!assistReady) return;
  try {
    p.getAimAssist().set(on ? { presetId: "fendas:trava", targetMode: AimAssistTargetMode.Angle, viewAngle: { x: 30, y: 30 }, distance: LOCK_CFG.range } : void 0);
  } catch {
  }
}
function release(p, why) {
  locks.delete(p.id);
  setAssist(p, false);
  if (why)
    try {
      p.onScreenDisplay.setActionBar(why);
    } catch {
    }
}
function onSneakTap(p) {
  const t = system4.currentTick;
  const need = getData(p).dodge === "dd" ? 3 : 2;
  const arr = (taps.get(p.id) ?? []).filter((x) => t - x <= LOCK_CFG.tapWindow * (need - 1));
  arr.push(t);
  if (arr.length >= need) {
    taps.set(p.id, []);
    toggleLock(p);
    return true;
  }
  taps.set(p.id, arr);
  return false;
}
function marker(p, e) {
  try {
    const m = new MolangVariableMap2();
    m.setColorRGBA("variable.color", { red: COL.sangue[0], green: COL.sangue[1], blue: COL.sangue[2], alpha: 1 });
    m.setFloat("variable.size", 0.35);
    m.setFloat("variable.life", 0.12);
    const h = e.getHeadLocation();
    p.spawnParticle("fendas:orb", { x: h.x, y: h.y + 0.9, z: h.z }, m);
  } catch {
  }
}
function startLockOn() {
  void registerAssist;
  system4.runInterval(() => {
    for (const [id, L] of locks) {
      const p = world4.getEntity(id);
      if (!p || !p.isValid) {
        locks.delete(id);
        continue;
      }
      const e = L.target;
      if (!living(e) || e.dimension.id !== p.dimension.id) {
        release(p, "\xA77Alvo perdido.");
        continue;
      }
      const dist2 = Math.hypot(e.location.x - p.location.x, e.location.y - p.location.y, e.location.z - p.location.z);
      if (dist2 > LOCK_CFG.breakRange) {
        release(p, "\xA77Alvo longe demais.");
        continue;
      }
      let visible = true;
      try {
        const eye = p.getHeadLocation();
        const a = aimPoint(e);
        const dir = { x: a.x - eye.x, y: a.y - eye.y, z: a.z - eye.z };
        const len2 = Math.hypot(dir.x, dir.y, dir.z);
        const hit = p.dimension.getBlockFromRay(eye, { x: dir.x / len2, y: dir.y / len2, z: dir.z / len2 }, { maxDistance: len2, includePassableBlocks: false });
        if (hit) visible = false;
      } catch {
      }
      L.lostTicks = visible ? 0 : L.lostTicks + 1;
      if (L.lostTicks > LOCK_CFG.losGrace) {
        release(p, "\xA77Alvo fora de vista.");
        continue;
      }
      if (system4.currentTick % 2 === 0) marker(p, e);
    }
  }, 1);
  world4.afterEvents.playerLeave.subscribe((ev) => locks.delete(ev.playerId));
}
var LOCK_CFG, locks, taps, lockTarget, assistReady;
var init_lockon = __esm({
  "src/combat/lockon.ts"() {
    "use strict";
    init_data();
    init_util();
    LOCK_CFG = {
      range: 20,
      breakRange: 26,
      coneDeg: 40,
      tapWindow: 8,
      // ticks entre toques
      smooth: 0.7,
      // 0..1 por correção (1 = instantâneo)
      losGrace: 40
    };
    locks = /* @__PURE__ */ new Map();
    taps = /* @__PURE__ */ new Map();
    lockTarget = (p) => locks.get(p.id)?.target;
    assistReady = false;
  }
});

// src/core/camera.ts
import { system as system5, world as world5 } from "@minecraft/server";
import { EasingType } from "@minecraft/server";
function isCameraMode(v) {
  return v === "vanilla" || v === "ombro" || v === "ombro_esq" || v === "batalha";
}
function getCameraMode(p) {
  try {
    const v = p.getDynamicProperty(MODE_KEY);
    if (isCameraMode(v)) return v;
  } catch {
  }
  return DEFAULT_MODE;
}
function applyPreset(p, mode) {
  try {
    const id = PRESET_ID[mode];
    if (!id) p.camera.clear();
    else p.camera.setCamera(id);
    return true;
  } catch (e) {
    log("c\xE2mera: setCamera falhou", mode, String(e));
    return false;
  }
}
function reapplyCameraMode(p) {
  applyPreset(p, getCameraMode(p));
}
function setCameraMode(p, mode) {
  try {
    p.setDynamicProperty(MODE_KEY, mode);
  } catch (e) {
    log("c\xE2mera: setDynamicProperty falhou", String(e));
    return false;
  }
  return applyPreset(p, mode);
}
function startCameraSystem() {
  world5.afterEvents.playerSpawn.subscribe((ev) => {
    system5.runTimeout(() => {
      try {
        if (ev.player.isValid) reapplyCameraMode(ev.player);
      } catch {
      }
    }, 5);
  });
  world5.afterEvents.playerDimensionChange.subscribe((ev) => {
    system5.runTimeout(() => {
      try {
        if (ev.player.isValid) reapplyCameraMode(ev.player);
      } catch {
      }
    }, 5);
  });
}
function zefiraIntroCam(players, bossLoc, opts = {}) {
  const totalSec = opts.seconds ?? 2;
  const wide = /* @__PURE__ */ new Map();
  for (const p of players) {
    try {
      if (!p.isValid) continue;
      const dir = norm(sub(bossLoc, p.location));
      const camPos = { x: bossLoc.x - dir.x * 9, y: bossLoc.y + 5.5, z: bossLoc.z - dir.z * 9 };
      wide.set(p.id, camPos);
      p.camera.setCamera("minecraft:free", { location: camPos, facingLocation: bossLoc });
    } catch (e) {
      log("c\xE2mera z\xE9fira: setCamera inicial falhou", String(e));
    }
  }
  system5.runTimeout(() => {
    for (const p of players) {
      try {
        if (!p.isValid) continue;
        const start2 = wide.get(p.id);
        if (!start2) continue;
        const dir = norm(sub(bossLoc, p.location));
        const closer = { x: bossLoc.x - dir.x * 4.5, y: bossLoc.y + 2.5, z: bossLoc.z - dir.z * 4.5 };
        p.camera.setCamera("minecraft:free", {
          location: closer,
          facingLocation: bossLoc,
          easeOptions: { easeTime: Math.max(0.3, totalSec - 0.5), easeType: EasingType.OutSine }
        });
      } catch (e) {
        log("c\xE2mera z\xE9fira: ease falhou", String(e));
      }
    }
  }, 4);
  system5.runTimeout(() => {
    for (const p of players) {
      try {
        if (!p.isValid) continue;
        p.camera.clear();
        reapplyCameraMode(p);
      } catch {
      }
    }
  }, Math.round(totalSec * 20));
}
var MODE_KEY, DEFAULT_MODE, PRESET_ID, CAMERA_LABEL;
var init_camera = __esm({
  "src/core/camera.ts"() {
    "use strict";
    init_util();
    MODE_KEY = "fendas:camMode";
    DEFAULT_MODE = "vanilla";
    PRESET_ID = {
      vanilla: null,
      ombro: "fendas:ombro",
      ombro_esq: "fendas:ombro_esq",
      batalha: "fendas:batalha"
    };
    CAMERA_LABEL = {
      vanilla: "Padr\xE3o",
      ombro: "Ombro (direita)",
      ombro_esq: "Ombro (esquerda)",
      batalha: "Batalha (larga)"
    };
  }
});

// src/core/light.ts
import { BlockPermutation, BlockTypes, EquipmentSlot as EquipmentSlot2, system as system6, world as world6 } from "@minecraft/server";
function resolvePerm() {
  if (perm) return perm;
  const cache2 = /* @__PURE__ */ new Map();
  const flat = !!BlockTypes.get("minecraft:light_block_15");
  perm = (lvl) => {
    const L = Math.max(1, Math.min(15, Math.round(lvl)));
    if (cache2.has(L)) return cache2.get(L);
    let p;
    try {
      p = flat ? BlockPermutation.resolve(`minecraft:light_block_${L}`) : BlockPermutation.resolve("minecraft:light_block", { block_light_level: L });
    } catch {
      p = void 0;
    }
    cache2.set(L, p);
    return p;
  };
  return perm;
}
function lightAt(dim2, pos, level, ticks) {
  const x = Math.floor(pos.x), y = Math.floor(pos.y), z = Math.floor(pos.z);
  const k = keyOf(dim2, x, y, z);
  const t = system6.currentTick;
  const cur = lights.get(k);
  if (cur) {
    cur.until = Math.max(cur.until, t + ticks);
    if (level > cur.level) {
      const p = resolvePerm()(level);
      try {
        const b = dim2.getBlock({ x, y, z });
        if (p && b && isLight(b.typeId)) {
          b.setPermutation(p);
          cur.level = level;
        }
      } catch {
      }
    }
    return k;
  }
  if (lights.size >= MAX_LIGHTS) return void 0;
  try {
    const b = dim2.getBlock({ x, y, z });
    if (!b || !b.isAir) return void 0;
    const p = resolvePerm()(level);
    if (!p) return void 0;
    b.setPermutation(p);
    lights.set(k, { dim: dim2, x, y, z, level, until: t + ticks });
    dirty2 = true;
    return k;
  } catch {
    return void 0;
  }
}
function lightNear(dim2, pos, level, ticks) {
  for (const dy of [0, 1, -1]) {
    const k = lightAt(dim2, { x: pos.x, y: pos.y + dy, z: pos.z }, level, ticks);
    if (k) return k;
  }
  return void 0;
}
function remove(k, L) {
  lights.delete(k);
  dirty2 = true;
  try {
    const b = L.dim.getBlock({ x: L.x, y: L.y, z: L.z });
    if (b && isLight(b.typeId)) b.setType("minecraft:air");
  } catch {
  }
}
function setWeaponLight(fn) {
  weaponLight = fn;
}
function heldLevel(p) {
  let lvl = 0;
  try {
    const eq = p.getComponent("minecraft:equippable");
    for (const slot of [EquipmentSlot2.Mainhand, EquipmentSlot2.Offhand]) {
      const it = eq?.getEquipment(slot);
      if (it) lvl = Math.max(lvl, HELD[it.typeId] ?? 0);
    }
  } catch {
  }
  return Math.max(lvl, weaponLight(p));
}
function startLights() {
  system6.runTimeout(() => {
    try {
      const raw = world6.getDynamicProperty(PROP);
      if (typeof raw === "string" && raw.length) {
        let n = 0;
        for (const k of raw.split(";")) {
          const [dimId2, xs, ys, zs] = k.split("|");
          try {
            const dim2 = world6.getDimension(dimId2);
            const b = dim2.getBlock({ x: +xs, y: +ys, z: +zs });
            if (b && isLight(b.typeId)) {
              b.setType("minecraft:air");
              n++;
            }
          } catch {
          }
        }
        if (n) console.warn(`[Fendas] luz din\xE2mica: ${n} luz(es) \xF3rf\xE3(s) removida(s)`);
      }
      world6.setDynamicProperty(PROP, "");
    } catch {
    }
  }, 40);
  system6.runInterval(() => {
    const t = system6.currentTick;
    if (t % 2 === 0) {
      for (const p of world6.getAllPlayers()) {
        const lvl = p.isValid ? heldLevel(p) : 0;
        const old = follow.get(p.id);
        if (!lvl) {
          if (old) {
            const L = lights.get(old);
            if (L) L.until = t;
            follow.delete(p.id);
          }
          continue;
        }
        const h = p.getHeadLocation();
        const k = lightNear(p.dimension, { x: h.x, y: h.y - 0.6, z: h.z }, lvl, 6);
        if (k && k !== old) {
          const L = old ? lights.get(old) : void 0;
          if (L) L.until = t + 2;
          follow.set(p.id, k);
        } else if (k) {
          const L = lights.get(k);
          if (L) L.until = t + 6;
        }
      }
    }
    for (const [k, L] of lights) if (t >= L.until) remove(k, L);
    if (dirty2 && t % 20 === 0) {
      dirty2 = false;
      try {
        const s = [...lights.keys()].join(";");
        world6.setDynamicProperty(PROP, s.length < 3e4 ? s : "");
      } catch {
      }
    }
  }, 1);
  world6.afterEvents.playerLeave.subscribe((ev) => follow.delete(ev.playerId));
}
var MAX_LIGHTS, PROP, lights, perm, dirty2, isLight, keyOf, flash2, HELD, weaponLight, follow;
var init_light = __esm({
  "src/core/light.ts"() {
    "use strict";
    MAX_LIGHTS = 220;
    PROP = "fendas:lights";
    lights = /* @__PURE__ */ new Map();
    dirty2 = false;
    isLight = (id) => id === "minecraft:light_block" || id.startsWith("minecraft:light_block_");
    keyOf = (dim2, x, y, z) => `${dim2.id}|${x}|${y}|${z}`;
    flash2 = (dim2, pos, level = 15, ticks = 3) => lightNear(dim2, pos, level, ticks);
    HELD = {
      "minecraft:torch": 13,
      "minecraft:soul_torch": 10,
      "minecraft:copper_torch": 13,
      "minecraft:lantern": 14,
      "minecraft:soul_lantern": 10,
      "minecraft:glowstone": 14,
      "minecraft:sea_lantern": 14,
      "minecraft:shroomlight": 14,
      "minecraft:lava_bucket": 14,
      "minecraft:end_rod": 13,
      "minecraft:glow_berries": 8,
      "minecraft:blaze_rod": 10,
      "minecraft:jack_o_lantern": 14,
      "minecraft:ochre_froglight": 14,
      "minecraft:verdant_froglight": 14,
      "minecraft:pearlescent_froglight": 14,
      "minecraft:redstone_torch": 7,
      "minecraft:glow_ink_sac": 6,
      "minecraft:nether_star": 12
    };
    weaponLight = () => 0;
    follow = /* @__PURE__ */ new Map();
  }
});

// src/combat/weaponfx.ts
import { EquipmentSlot as EquipmentSlot3, system as system7, world as world7 } from "@minecraft/server";
function weaponStyle(item) {
  if (!item) return { lvl: 0 };
  try {
    const lore2 = item.getLore().join(" ").toLowerCase();
    if (lore2.includes("fendas:lamina") || lore2.includes("tempestade")) return { st: ST.raio, lvl: 3 };
    const list2 = item.getComponent("minecraft:enchantable")?.getEnchantments() ?? [];
    for (const [id, st] of ENCH) {
      const e = list2.find((x) => x.type.id.replace(/^minecraft:/, "") === id);
      if (e) return { st: ST[st], lvl: e.level };
    }
  } catch {
  }
  return { lvl: 0 };
}
function relToWorld(p, r, o) {
  const { fwd, right } = basisFromYaw(p.getRotation().y);
  const l = p.location;
  const sneak = p.isSneaking ? -0.28 : 0;
  return {
    x: l.x + right.x * r[o] + fwd.x * r[o + 2],
    y: l.y + r[o + 1] + sneak,
    z: l.z + right.z * r[o] + fwd.z * r[o + 2]
  };
}
function bladeNow(p, hold) {
  const a = actNow.get(p.id);
  const t = system7.currentTick;
  if (a && t < a.until && BLADE[a.name]) {
    const s = BLADE[a.name];
    return s[Math.min(s.length - 1, t - a.start)];
  }
  if (hold && BLADE[hold]) return BLADE[hold][0];
  return void 0;
}
function wantedHold(p, fam) {
  if (!fam) return "none";
  if (p.isSleeping || p.isSwimming || p.isGliding || p.isFlying) return "none";
  try {
    if (p.getComponent("minecraft:riding")) return "none";
  } catch {
  }
  const r = getRT(p);
  const t = now();
  const fight = !!lockTarget(p) || t - r.lastCombat < 140 || t - r.lastSwingTick < 140;
  const pf = PFX[fam];
  if (fam === "fists") return fight ? "hold_f_guard" : "none";
  return fight ? `hold_${pf}_guard` : "none";
}
function familyOf(item) {
  const k = weaponKind(item);
  return k && k !== "bow" ? k : void 0;
}
function startWeaponFx() {
  setWeaponLight((p) => {
    try {
      const it = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot3.Mainhand);
      if (!it || !familyOf(it) || familyOf(it) === "fists") return 0;
      const { st, lvl } = weaponStyle(it);
      if (!st) return 0;
      const base2 = LIGHT_BY_STYLE[st.id] ?? 0;
      const flick = st.id === "fogo" ? Math.round(Math.random() * 2) : st.id === "raio" && Math.random() < 0.15 ? 5 : 0;
      return base2 ? Math.min(15, base2 + Math.min(2, lvl >> 1) - flick + (st.id === "raio" ? flick : 0)) : 0;
    } catch {
      return 0;
    }
  });
  system7.runInterval(() => {
    const t = system7.currentTick;
    for (const p of world7.getAllPlayers()) {
      let main;
      try {
        main = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot3.Mainhand);
      } catch {
        continue;
      }
      const fam = familyOf(main);
      if (t % 4 === 0) {
        const want = wantedHold(p, fam);
        const a2 = actNow.get(p.id);
        const cur = holdNow.get(p.id) ?? "none";
        if (a2 && t < a2.until) {
        } else if (a2) {
          actNow.delete(p.id);
          if (want !== "none" || cur !== "none") playHold(p, want);
          holdNow.set(p.id, want);
        } else if (want !== cur) {
          playHold(p, want);
          holdNow.set(p.id, want);
        }
      }
      if (t % 40 === 0) syncRaceProp(p);
      if (t % 6 === 0) raceAura(p);
      if (t % 2 !== 0 || !fam || fam === "fists") continue;
      const { st, lvl } = weaponStyle(main);
      if (!st) continue;
      const hold = holdNow.get(p.id) ?? "";
      const bl = bladeNow(p, hold);
      if (!bl) continue;
      const a = actNow.get(p.id);
      const moving = !!a && t < a.until;
      if (moving) continue;
      const base2 = relToWorld(p, bl, 0);
      const tip = relToWorld(p, bl, 3);
      const ownerSees = getCameraMode(p) !== "vanilla";
      const draw = ownerSees ? drawIn(p.dimension) : drawFor(p.dimension.getPlayers({ location: p.location, maxDistance: 48 }).filter((v) => v.id !== p.id));
      const strength = 0.8 + 0.12 * Math.min(5, lvl);
      const n = 2 + Math.min(3, lvl);
      if (st.ambient && t % 4 === 0) {
        const l = p.location;
        for (let k = 0; k < 1 + Math.min(2, lvl >> 1); k++) st.ambient(draw, { x: l.x + (Math.random() - 0.5) * 1.6, y: l.y + 0.3 + Math.random() * 1.6, z: l.z + (Math.random() - 0.5) * 1.6 });
      }
      for (let i = 0; i < n; i++) {
        const f = 0.25 + Math.random() * 0.8;
        st.along(draw, { x: base2.x + (tip.x - base2.x) * f, y: base2.y + (tip.y - base2.y) * f, z: base2.z + (tip.z - base2.z) * f }, strength, false);
      }
    }
  }, 1);
  world7.afterEvents.playerLeave.subscribe((ev) => {
    holdNow.delete(ev.playerId);
    actNow.delete(ev.playerId);
  });
}
function raceAura(p) {
  try {
    if (String(p.getGameMode()).toLowerCase() === "spectator" || p.isSneaking || p.getEffect("invisibility")) return;
    RACE_FX[getData(p).race]?.(p);
  } catch {
  }
}
function syncRaceProp(p) {
  if (!raceProp) return;
  try {
    const r = RACE_BY_ID.get(getData(p).race);
    const v = r ? r.idx + 1 : 0;
    if (p.getProperty("fendas:race") !== v) p.setProperty("fendas:race", v);
  } catch {
    raceProp = false;
  }
}
var PFX, drawIn, ST, ENCH, holdNow, LIGHT_BY_STYLE, drawFor, RACE_FX, raceProp;
var init_weaponfx = __esm({
  "src/combat/weaponfx.ts"() {
    "use strict";
    init_util();
    init_state();
    init_data();
    init_defs2();
    init_scaling();
    init_blade_paths();
    init_anim();
    init_lockon();
    init_camera();
    init_light();
    PFX = { sword: "s", axe: "a", mace: "m", spear: "sp", trident: "t", fists: "f" };
    drawIn = (dim2) => (id, pos, o) => fx(dim2, id, pos, o);
    ST = {
      fogo: {
        id: "fogo",
        color: COL.fogo,
        along: (draw, pos, s, moving) => {
          draw("fendas:flame", pos, { color: [1, 0.5, 0.12, 1], size: (moving ? 0.34 : 0.24) * s, life: moving ? 0.35 : 0.45, speed: 0.3, radius: 0.06 });
          if (Math.random() < 0.35) draw("fendas:embers", pos, { count: 1, size: 0.05 });
        },
        ambient: (draw, pos) => draw("fendas:drift", pos, { color: [1, 0.35 + Math.random() * 0.25, 0.08, 1], radius: 1.1, size: 0.045, speed: 0.2, life: 1.6 }),
        edge: (draw, pos, tan, big) => {
          draw("fendas:flame", pos, { color: [1, 0.45, 0.1, 1], size: big ? 0.6 : 0.42, life: 0.45, speed: 0.5, radius: 0.12 });
          if (Math.random() < 0.6) draw("fendas:burst", pos, { color: [1, 0.55, 0.15, 1], count: 2, speed: 3.5, size: 0.06 });
        }
      },
      sagrado: {
        id: "sagrado",
        color: COL.sagrado,
        along: (draw, pos, s, moving) => {
          draw("fendas:flame", pos, { color: [1, 0.85, 0.35, 0.8], size: 0.2 * s, life: 0.35, speed: 0.2 });
          if (Math.random() < (moving ? 0.5 : 0.2)) draw("fendas:twinkle", pos, { color: [1, 0.95, 0.7, 1], size: 0.2, life: 0.4, radius: 0.12 });
        },
        ambient: (draw, pos) => draw("fendas:drift", pos, { color: [1, 0.9, 0.55, 1], radius: 1, size: 0.05, speed: 0.15, life: 1.5 }),
        edge: (draw, pos, tan, big) => draw("fendas:flame", pos, { color: [1, 0.88, 0.4, 0.9], size: big ? 0.45 : 0.3, life: 0.35, speed: 0.3 })
      },
      arcano: {
        id: "arcano",
        color: COL.arcano,
        along: (draw, pos, s, moving) => {
          draw("fendas:glow", pos, { color: [0.55, 0.45, 1, 0.45], size: 0.35 * s, life: moving ? 0.2 : 0.12 });
          if (Math.random() < 0.35) draw("fendas:twinkle", pos, { color: COL.arcanoClaro, size: 0.16, life: 0.35, radius: 0.1 });
        },
        ambient: (draw, pos) => draw("fendas:drift", pos, { color: [0.55, 0.6, 1, 1], radius: 1.3, size: 0.04, speed: 0.1, life: 1.8 }),
        edge: (draw, pos) => draw("fendas:twinkle", pos, { color: [0.75, 0.7, 1, 1], size: 0.22, life: 0.45, radius: 0.15 })
      },
      veneno: {
        id: "veneno",
        color: COL.maldicao,
        along: (draw, pos, s) => {
          draw("fendas:wisp", pos, { color: [0.4, 0.95, 0.35, 0.8], count: 1, size: 0.18 * s, radius: 0.05 });
          if (Math.random() < 0.25) draw("fendas:mote", pos, { color: [0.6, 1, 0.3, 1], size: 0.06, speed: 0.2 });
        },
        ambient: (draw, pos) => draw("fendas:drift", pos, { color: [0.5, 1, 0.3, 1], radius: 1, size: 0.04, speed: 0.1, life: 1.4 })
      },
      vento: {
        id: "vento",
        color: COL.vento,
        along: (draw, pos, s, moving) => {
          if (moving || Math.random() < 0.4) draw("fendas:mote", pos, { color: [0.85, 0.95, 1, 0.8], size: 0.07 * s, speed: 0.9, life: 0.35 });
        }
      },
      sorte: {
        id: "sorte",
        color: COL.esmeralda,
        along: (draw, pos) => {
          if (Math.random() < 0.45) draw("fendas:twinkle", pos, { color: [0.4, 1, 0.55, 1], size: 0.17, life: 0.4, radius: 0.12 });
        },
        ambient: (draw, pos) => draw("fendas:drift", pos, { color: [0.4, 1, 0.55, 1], radius: 1.1, size: 0.04, speed: 0.1, life: 1.5 })
      },
      raio: {
        id: "raio",
        color: COL.raio,
        along: (draw, pos, s, moving) => {
          draw("fendas:glow", pos, { color: [0.45, 0.9, 1, 0.35], size: 0.3 * s, life: 0.1 });
          if (Math.random() < (moving ? 0.6 : 0.15)) draw("fendas:bolt", pos, { color: COL.raio, size: 0.22, count: 1 });
        },
        ambient: (draw, pos) => draw("fendas:drift", pos, { color: [0.5, 0.9, 1, 1], radius: 1.2, size: 0.04, speed: 0.3, life: 0.9 }),
        edge: (draw, pos) => draw("fendas:bolt", pos, { color: COL.raio, size: 0.35, count: 1 })
      },
      gelo: {
        id: "gelo",
        color: COL.gelo,
        along: (draw, pos, s) => {
          draw("fendas:glow", pos, { color: [0.7, 0.95, 1, 0.3], size: 0.28 * s, life: 0.12 });
          if (Math.random() < 0.3) draw("fendas:flakes", pos, { color: COL.gelo, count: 1, size: 0.1, speed: 0.3 });
        },
        ambient: (draw, pos) => draw("fendas:drift", pos, { color: [0.5, 0.8, 1, 1], radius: 1.3, size: 0.04, speed: 0.1, life: 1.8 }),
        edge: (draw, pos, tan, big) => {
          draw("fendas:mist", pos, { color: [0.75, 0.92, 1, 0.45], size: big ? 0.8 : 0.55, speed: 0.4, life: 1 });
          if (Math.random() < 0.5) draw("fendas:twinkle", pos, { color: [0.7, 0.9, 1, 1], size: 0.18, life: 0.5, radius: 0.2 });
        }
      },
      agua: {
        id: "agua",
        color: COL.alma,
        along: (draw, pos) => {
          if (Math.random() < 0.5) draw("fendas:mote", pos, { color: [0.35, 0.75, 1, 0.9], size: 0.07, speed: 0.1, life: 0.5 });
        }
      },
      sombra: {
        id: "sombra",
        color: COL.sombra,
        along: (draw, pos, s) => {
          draw("fendas:smoke", pos, { color: [0.18, 0.06, 0.28, 0.55], count: 1, size: 0.2 * s, radius: 0.04, speed: 0.1 });
        },
        ambient: (draw, pos) => draw("fendas:mist", pos, { color: [0.2, 0.07, 0.3, 0.35], size: 0.5, speed: 0.1, life: 1.2, radius: 0.8 }),
        edge: (draw, pos) => draw("fendas:mist", pos, { color: [0.25, 0.08, 0.35, 0.5], size: 0.6, speed: 0.3, life: 0.8 })
      }
    };
    ENCH = [
      ["fire_aspect", "fogo"],
      ["flame", "fogo"],
      ["channeling", "raio"],
      ["smite", "sagrado"],
      ["bane_of_arthropods", "veneno"],
      ["sharpness", "arcano"],
      ["impaling", "gelo"],
      ["riptide", "agua"],
      ["density", "sombra"],
      ["breach", "sombra"],
      ["wind_burst", "vento"],
      ["knockback", "vento"],
      ["punch", "vento"],
      ["looting", "sorte"],
      ["loyalty", "agua"]
    ];
    holdNow = /* @__PURE__ */ new Map();
    LIGHT_BY_STYLE = { fogo: 12, sagrado: 11, raio: 9, arcano: 8, gelo: 7, agua: 6, veneno: 6, sorte: 5 };
    drawFor = (viewers) => (id, pos, o) => {
      if (viewers.length) fxFor(viewers, id, pos, o);
    };
    RACE_FX = {
      shadar: (p) => {
        const l = p.location;
        fx(p.dimension, "fendas:mist", { x: l.x + (Math.random() - 0.5) * 0.8, y: l.y + 0.15, z: l.z + (Math.random() - 0.5) * 0.8 }, { color: [0.16, 0.05, 0.25, 0.45], size: 0.45, speed: 0.15, life: 1.1 });
        if (Math.random() < 0.2) fx(p.dimension, "fendas:wisp", { x: l.x, y: l.y + 1, z: l.z }, { color: [0.45, 0.2, 0.7, 0.6], count: 1, size: 0.16, radius: 0.4 });
      },
      feerico: (p) => {
        const l = p.location;
        fx(p.dimension, "fendas:twinkle", { x: l.x + (Math.random() - 0.5) * 1, y: l.y + 0.4 + Math.random() * 1.5, z: l.z + (Math.random() - 0.5) * 1 }, { color: [1, 0.6, 0.95, 1], size: 0.14, life: 0.5 });
        if (Math.random() < 0.12) fx(p.dimension, "fendas:petals", { x: l.x, y: l.y + 1.6, z: l.z }, { color: [1, 0.75, 0.9, 1], count: 1, size: 0.12, speed: 0.4 });
      },
      forjado: (p) => {
        const l = p.location;
        fx(p.dimension, "fendas:embers", { x: l.x + (Math.random() - 0.5) * 0.6, y: l.y + 0.8 + Math.random() * 0.6, z: l.z + (Math.random() - 0.5) * 0.6 }, { count: 1, size: 0.05 });
        if (Math.random() < 0.15) fx(p.dimension, "fendas:mist", { x: l.x, y: l.y + 1.6, z: l.z }, { color: [0.9, 0.9, 0.95, 0.3], size: 0.3, speed: 0.3, life: 0.9 });
      },
      ventano: (p) => {
        const l = p.location;
        fx(p.dimension, "fendas:mote", { x: l.x + (Math.random() - 0.5) * 1, y: l.y + 0.3 + Math.random() * 1.4, z: l.z + (Math.random() - 0.5) * 1 }, { color: [0.9, 0.97, 1, 0.8], size: 0.06, speed: 0.6, life: 0.5 });
        if (Math.random() < 0.1) fx(p.dimension, "fendas:feathers", { x: l.x, y: l.y + 1.4, z: l.z }, { color: [0.95, 0.97, 1, 1], count: 1, size: 0.14, speed: 0.4 });
      },
      mudapele: (p) => {
        const l = p.location;
        if (Math.random() < 0.35) fx(p.dimension, "fendas:leaves", { x: l.x, y: l.y + 1.3, z: l.z }, { color: [0.45, 0.8, 0.3, 1], count: 1, size: 0.12, speed: 0.3 });
        if (Math.random() < 0.3) fx(p.dimension, "fendas:drift", { x: l.x, y: l.y + 0.6, z: l.z }, { color: [0.6, 1, 0.4, 1], radius: 0.7, size: 0.035, life: 1.2 });
      }
    };
    raceProp = true;
  }
});

// src/combat/trails.ts
import { EquipmentSlot as EquipmentSlot4, system as system8 } from "@minecraft/server";
function swingTrail(p, act, color, big) {
  const path2 = BLADE[act];
  if (!path2 || act.startsWith("f_")) return legacyTrail(p, act, color, big);
  let main;
  try {
    main = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot4.Mainhand);
  } catch {
  }
  const { st, lvl } = weaponStyle(main);
  const col = st ? st.color : color;
  const core = light(col);
  const strength = 1 + 0.12 * Math.min(5, lvl) + (big ? 0.25 : 0);
  const lerp6 = (a, b, f) => a.map((v, i) => v + (b[i] - v) * f);
  for (let k = 1; k < path2.length; k++) {
    const A0 = path2[k - 1];
    const B0 = path2[k];
    const sp = Math.hypot(B0[3] - A0[3], B0[4] - A0[4], B0[5] - A0[5]);
    if (sp < 0.16) continue;
    system8.runTimeout(() => {
      if (!p.isValid) return;
      const dim2 = p.dimension;
      const draw = drawIn(dim2);
      for (const sub2 of [1 / 3, 2 / 3, 1]) {
        const s0 = lerp6(A0, B0, sub2 - 1 / 3);
        const s1 = lerp6(A0, B0, sub2);
        const base2 = relToWorld(p, s1, 0);
        const tip = relToWorld(p, s1, 3);
        const tipPrev = relToWorld(p, s0, 3);
        const tan = norm(sub3(tip, tipPrev));
        const segLen = Math.hypot(tip.x - tipPrev.x, tip.y - tipPrev.y, tip.z - tipPrev.z);
        const life = big ? 0.42 : 0.3;
        for (const f of [0.2, 0.35, 0.5, 0.64, 0.77, 0.89, 1]) {
          const pt = add(base2, mul(sub3(tip, base2), f));
          fx(dim2, "fendas:streak", pt, { color: col, dir: tan, radius: Math.max(0.35, segLen * 1.7 * f), size: (big ? 0.24 : 0.16) * (0.45 + f * 0.7), life: life * (0.6 + 0.4 * f) });
        }
        fx(dim2, "fendas:glow", add(base2, mul(sub3(tip, base2), 0.7)), { color: [col[0], col[1], col[2], big ? 0.35 : 0.22], size: big ? 1.3 : 0.9, life: 0.18 });
        fx(dim2, "fendas:streak", tip, { color: [1, 1, 1, 1], dir: tan, radius: Math.max(0.3, segLen * 1.8), size: big ? 0.09 : 0.06, life: 0.22 });
        fx(dim2, "fendas:trail", tip, { color: core, size: big ? 0.22 : 0.14, life: 0.22 });
        if (st) {
          for (const f of [0.5, 0.8]) st.along(draw, add(base2, mul(sub3(tip, base2), f)), strength, true);
          if (st.edge) st.edge(draw, add(tip, mul(sub3(tip, base2), 0.12)), tan, big);
          if (sub2 === 1) flash2(dim2, tip, big ? 14 : 11, 3);
        }
        if (Math.random() < (big ? 0.8 : 0.35)) fx(dim2, "fendas:burst", tip, { color: col, count: big ? 4 : 2, speed: 3.5, size: 0.07 });
      }
    }, k);
  }
}
function sub3(a, b) {
  return { x: a.x - b.x, y: a.y - b.y, z: a.z - b.z };
}
function legacyTrail(p, act, color, big) {
  const sw = SWINGS[act];
  if (!sw) return;
  const yaw = p.getRotation().y;
  const { fwd, right } = basisFromYaw(yaw);
  const upv = { x: 0, y: 1, z: 0 };
  const core = light(color);
  for (const s of sw) {
    const steps = s.dur * 3;
    for (let i = 0; i <= steps; i++) {
      const tick4 = s.delay + Math.floor(i / 3);
      system8.runTimeout(() => {
        if (!p.isValid) return;
        const eye = p.getHeadLocation();
        const c = add(add({ x: eye.x, y: eye.y - 0.45, z: eye.z }, mul(right, 0.3)), mul(fwd, 0.2));
        let pt;
        let tan;
        const f = i / steps;
        if (s.kind === "arc") {
          const tl = s.tilt * Math.PI / 180;
          const u = add(mul(right, Math.cos(tl)), mul(upv, Math.sin(tl)));
          const th = (s.from + (s.to - s.from) * f) * Math.PI / 180;
          const R = (s.r ?? 1.6) * (big ? 1.12 : 1);
          pt = add(c, add(mul(fwd, Math.cos(th) * R), mul(u, Math.sin(th) * R)));
          const sgn = s.to > s.from ? 1 : -1;
          tan = norm(add(mul(fwd, -Math.sin(th) * sgn), mul(u, Math.cos(th) * sgn)));
        } else {
          const L = s.len ?? 2.2;
          const sc = add(c, mul(right, (s.side ?? 0.05) - 0.3));
          pt = add(sc, mul(fwd, 0.5 + L * f));
          tan = fwd;
        }
        const dim2 = p.dimension;
        fx(dim2, "fendas:streak", pt, { color, dir: tan, radius: big ? 0.75 : 0.55, size: big ? 0.2 : 0.14, life: 0.24 });
        fx(dim2, "fendas:trail", pt, { color: core, size: big ? 0.16 : 0.11, life: 0.18 });
        if (big && i % 2 === 0) fx(dim2, "fendas:mote", pt, { color, count: 1, speed: 0.6, size: 0.06, life: 0.4 });
      }, Math.max(1, tick4));
    }
  }
}
function speedTrail(p, color, ticks = 7, strong = true) {
  let last = { ...p.location };
  for (let k = 1; k <= ticks; k++) {
    system8.runTimeout(() => {
      if (!p.isValid) return;
      const now2 = p.location;
      const mv = sub(now2, last);
      const l = Math.hypot(mv.x, mv.y, mv.z);
      const dir = l > 0.01 ? mul(mv, 1 / l) : basisFromYaw(p.getRotation().y).fwd;
      const dim3 = p.dimension;
      const fade = 1 - k / (ticks + 1);
      const col = [color[0], color[1], color[2], 0.9 * fade + 0.1];
      for (const h of [1.25, 0.55]) {
        for (let s = 0; s <= 2; s++) {
          const at = add(add(last, mul(sub(now2, last), s / 2)), { x: 0, y: h, z: 0 });
          fx(dim3, "fendas:trail", at, { color: col, size: 0.22 * fade + 0.06, life: 0.3 });
        }
      }
      if (strong) {
        for (let j = 0; j < 3; j++) {
          const off = { x: (Math.random() - 0.5) * 0.9, y: 0.2 + Math.random() * 1.5, z: (Math.random() - 0.5) * 0.9 };
          fx(dim3, "fendas:streak", add(now2, off), { color: light(color), dir: mul(dir, -1), radius: 0.9, size: 0.05, life: 0.18 });
        }
      }
      last = { ...now2 };
    }, k);
  }
  const dim2 = p.dimension;
  fx(dim2, "fendas:ring", { ...p.location, y: p.location.y + 0.1 }, { color, radius: 1.1, count: 18 });
  fx(dim2, "fendas:smoke", { ...p.location, y: p.location.y + 0.3 }, { color: [0.85, 0.9, 1, 0.5], count: 6, radius: 0.35, size: 0.35, speed: 0.3 });
}
var A, T, SWINGS, light, TRAIL_COLORS;
var init_trails = __esm({
  "src/combat/trails.ts"() {
    "use strict";
    init_util();
    init_blade_paths();
    init_weaponfx();
    init_light();
    A = (tilt, from, to, delay, dur = 3, r) => ({ kind: "arc", tilt, from, to, delay, dur, r });
    T = (delay, dur = 2, len2, side) => ({ kind: "thrust", delay, dur, len: len2, side });
    SWINGS = {
      s_c1: [A(50, 110, -70, 2)],
      s_c2: [A(40, -90, 100, 2)],
      s_c3: [A(5, 105, -95, 2)],
      s_fin: [A(90, 110, -55, 3, 3, 1.9)],
      s_heavy: [A(0, 140, -140, 6, 4, 2.1)],
      a_c1: [A(55, 110, -60, 3)],
      a_c2: [A(5, 105, -90, 3)],
      a_fin: [A(90, 115, -60, 4, 3, 1.9)],
      a_heavy: [A(90, 120, -70, 7, 3, 2.1)],
      m_c1: [A(70, 110, -50, 4)],
      m_fin: [A(90, 120, -70, 5, 3, 1.9)],
      m_heavy: [A(90, 125, -75, 7, 3, 2.1)],
      sp_c1: [T(2)],
      sp_c2: [T(2), T(5)],
      sp_c3: [A(5, 100, -80, 2, 3, 2.2)],
      sp_fin: [T(3, 3, 3)],
      sp_heavy: [A(0, 120, -120, 5, 4, 2.4)],
      t_c1: [T(2)],
      t_c2: [A(50, 100, -60, 3)],
      t_fin: [A(90, 115, -40, 4, 3, 2)],
      t_heavy: [T(6, 3, 3)],
      f_c1: [T(1, 2, 1.2, 0.25)],
      f_c2: [T(1, 2, 1.2, -0.25)],
      f_c3: [A(10, 70, -40, 1, 2, 1.1)],
      f_fin: [T(2, 2, 1.5, 0)],
      f_heavy: [A(80, -60, 80, 3, 3, 1.2)]
    };
    light = (c) => [c[0] + (1 - c[0]) * 0.55, c[1] + (1 - c[1]) * 0.55, c[2] + (1 - c[2]) * 0.55, 1];
    TRAIL_COLORS = { dash: COL.vento, airdash: COL.gelo, dodge: COL.branco };
  }
});

// src/combat/reactions.ts
import { EntityDamageCause as EntityDamageCause2, EquipmentSlot as EquipmentSlot5, Player as Player12, system as system9, world as world8 } from "@minecraft/server";
function react(e, kind) {
  try {
    if (!e.isValid || e.typeId === "minecraft:player") return;
    const t = now();
    if (kind !== "stagger" && (stagUntil.get(e.id) ?? 0) > t) return;
    if (kind === "stagger") stagUntil.set(e.id, t + 28);
    e.playAnimation(`animation.fendas.react_${kind}`, { controller: "fendas_react", blendOutTime: 0.12, stopExpression: "query.any_animation_finished" });
  } catch {
  }
}
function impactFx(attacker, target, color, big) {
  try {
    const eye = attacker.getHeadLocation();
    const c = { x: target.location.x, y: target.location.y + 1.1, z: target.location.z };
    const dx = eye.x - c.x;
    const dz = eye.z - c.z;
    const l = Math.hypot(dx, dz) || 1;
    const at = { x: c.x + dx / l * 0.45, y: c.y, z: c.z + dz / l * 0.45 };
    const dim2 = target.dimension;
    fx(dim2, "fendas:glow", at, { color: [1, 1, 1, 0.9], size: big ? 1.3 : 0.8, life: 0.08 });
    fx(dim2, "fendas:glow", at, { color: [color[0], color[1], color[2], 0.6], size: big ? 2 : 1.3, life: 0.14 });
    fx(dim2, "fendas:burst", at, { color, count: big ? 22 : 10, speed: big ? 6 : 4.5, size: big ? 0.11 : 0.08 });
    flash2(dim2, at, big ? 13 : 9, big ? 4 : 2);
    if (big) fx(dim2, "fendas:ring", { ...target.location, y: target.location.y + 0.15 }, { color, radius: 1.6, count: 24 });
  } catch {
  }
}
function startReactions() {
  world8.afterEvents.entityHurt.subscribe((ev) => {
    const src = ev.damageSource.damagingEntity;
    const tgt = ev.hurtEntity;
    if (!(src instanceof Player12) || tgt.typeId === "minecraft:player") return;
    const melee = ev.damageSource.cause === EntityDamageCause2.entityAttack;
    const r = getRT(src);
    const big = melee && now() < r.heavyUntil || ev.damage >= 9;
    react(tgt, big ? "heavy" : "flinch");
    if (!melee) return;
    let col = COL.branco;
    try {
      const { st } = weaponStyle(src.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot5.Mainhand));
      if (st) col = st.color;
    } catch {
    }
    impactFx(src, tgt, col, big);
  });
  world8.afterEvents.entityDie.subscribe((ev) => stagUntil.delete(ev.deadEntity.id));
  void system9;
}
var stagUntil;
var init_reactions = __esm({
  "src/combat/reactions.ts"() {
    "use strict";
    init_util();
    init_state();
    init_weaponfx();
    init_light();
    stagUntil = /* @__PURE__ */ new Map();
  }
});

// src/oficios/oficios.ts
import { EquipmentSlot as EquipmentSlot6, ItemStack as ItemStack3, system as system10, world as world9 } from "@minecraft/server";
function ofLvl(p, id) {
  return getData(p).ofi[id]?.lvl ?? 1;
}
function ofCap(p, id) {
  return getData(p).mestre === id ? CFG2.capMestre : CFG2.capNormal;
}
function hasPerk(p, id, lvl) {
  const d = getData(p);
  if (d.ofOff.includes(`${id}:${lvl}`)) return false;
  return ofLvl(p, id) >= lvl && (lvl <= CFG2.capNormal || d.mestre === id);
}
function addOfXp(p, id, amount) {
  const d = getData(p);
  const o = d.ofi[id] ??= { lvl: 1, xp: 0 };
  const cap = ofCap(p, id);
  if (o.lvl >= cap) {
    o.xp = Math.min(o.xp + amount, CFG2.xpTo(o.lvl));
    markDirty(p);
    return;
  }
  o.xp += amount;
  const def2 = OFICIO_BY_ID.get(id);
  while (o.lvl < cap && o.xp >= CFG2.xpTo(o.lvl)) {
    o.xp -= CFG2.xpTo(o.lvl);
    o.lvl++;
    const perk = def2.perks.find((k) => k.lvl === o.lvl && (k.lvl <= CFG2.capNormal || d.mestre === id));
    msg(p, `${def2.color}\xA7l${def2.name} ${o.lvl}\xA7r${perk ? ` \xA77\u2014 t\xE9cnica nova: \xA7f${perk.name}\xA77 (${perk.desc})` : ""}`);
    fx(p.dimension, "fendas:column", p.location, { color: COL.sagrado, radius: 0.5, count: 24, speed: 2.5 });
    sound(p.dimension, "random.levelup", p.location, 0.6, 1.5);
  }
  markDirty(p);
  try {
    p.onScreenDisplay.setActionBar(`${def2.color}${def2.name} ${o.lvl} \xA77+${amount} \xA78(${Math.floor(o.xp)}/${CFG2.xpTo(o.lvl)})`);
  } catch {
  }
}
function heldTool(p) {
  return p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot6.Mainhand);
}
function toolKind(it) {
  const t = it?.typeId ?? "";
  if (t.endsWith("_axe")) return "axe";
  if (t.endsWith("_pickaxe")) return "pickaxe";
  if (t.endsWith("_hoe")) return "hoe";
  return "";
}
function wearTool(p, n) {
  const eq = p.getComponent("minecraft:equippable");
  const it = eq?.getEquipment(EquipmentSlot6.Mainhand);
  if (!it) return false;
  const dur = it.getComponent("minecraft:durability");
  if (!dur) return true;
  let unb = 0;
  try {
    unb = it.getComponent("minecraft:enchantable")?.getEnchantment("unbreaking")?.level ?? 0;
  } catch {
  }
  let dmg = 0;
  const chance = dur.getDamageChance(unb) / 100;
  for (let i = 0; i < n; i++) if (Math.random() < chance) dmg++;
  if (dur.damage + dmg >= dur.maxDurability) return false;
  dur.damage += dmg;
  eq.setEquipment(EquipmentSlot6.Mainhand, it);
  return true;
}
function flood(dim2, start2, match, max, upOnly = false) {
  const seen = /* @__PURE__ */ new Set([`${start2.x},${start2.y},${start2.z}`]);
  const out = [];
  const q = [start2];
  while (q.length && out.length < max) {
    const c = q.shift();
    for (const n of NEIGH) {
      if (upOnly && n.y < 0) continue;
      const v = { x: c.x + n.x, y: c.y + n.y, z: c.z + n.z };
      const k = `${v.x},${v.y},${v.z}`;
      if (seen.has(k)) continue;
      seen.add(k);
      let b;
      try {
        b = dim2.getBlock(v);
      } catch {
      }
      if (!b || !match(b.typeId)) continue;
      out.push(b);
      q.push(v);
      if (out.length >= max) break;
    }
  }
  return out;
}
function isNaturalTree(dim2, logs, start2) {
  const top = [start2, ...logs.map((l) => l.location)].reduce((a, b) => b.y > a.y ? b : a);
  for (let dx = -2; dx <= 2; dx++)
    for (let dy = -1; dy <= 2; dy++)
      for (let dz = -2; dz <= 2; dz++) {
        try {
          const b = dim2.getBlock({ x: top.x + dx, y: top.y + dy, z: top.z + dz });
          if (!b || !isLeaves(b.typeId)) continue;
          const persistent = b.permutation.getState("persistent_bit");
          if (persistent !== true) return true;
        } catch {
        }
      }
  return false;
}
function breakWithLoot(p, b, tool, mod) {
  const dim2 = b.dimension;
  let items = [];
  try {
    items = world9.getLootTableManager().generateLootFromBlock(b, tool) ?? [];
  } catch {
  }
  const at = { x: b.location.x + 0.5, y: b.location.y + 0.5, z: b.location.z + 0.5 };
  b.setType("minecraft:air");
  if (mod) items = mod(items);
  for (const it of items) dim2.spawnItem(it, at);
  return at;
}
function orbs(dim2, at, ore) {
  const key3 = Object.keys(ORE_ORBS).find((k) => ore.includes(k));
  if (!key3) return;
  const [lo, hi] = ORE_ORBS[key3];
  const n = lo + Math.floor(Math.random() * (hi - lo + 1));
  for (let i = 0; i < n; i++)
    try {
      dim2.spawnEntity("minecraft:xp_orb", at);
    } catch {
    }
}
function onBreak(p, b, broken) {
  const t = broken.type.id;
  const dim2 = b.dimension;
  const loc = b.location;
  if (isLog(t)) {
    const logs = flood(dim2, loc, isLog, CFG2.maxTree, true);
    const natural = isNaturalTree(dim2, logs, loc);
    if (!natural) return;
    addOfXp(p, "lenhador", 4);
    if (!hasPerk(p, "lenhador", 3) || toolKind(heldTool(p)) !== "axe" || p.isSneaking || !logs.length) return;
    const tool = heldTool(p);
    let n = 0;
    const extra = hasPerk(p, "lenhador", 20);
    for (const lb of logs.sort((a, c) => a.location.y - c.location.y)) {
      if (!wearTool(p, 1)) {
        msg(p, "\xA77Seu machado est\xE1 quase quebrando \u2014 derrubada interrompida.");
        break;
      }
      breakWithLoot(p, lb, tool, (it) => extra && Math.random() < 0.25 ? [...it, new ItemStack3(lb.typeId, 1)] : it);
      n++;
    }
    if (n) {
      addOfXp(p, "lenhador", Math.min(60, n * 2));
      fx(dim2, "fendas:leaves", up(loc, 2), { color: COL.natureza, count: 20, radius: 1.5, speed: 2 });
      sound(dim2, "dig.wood", loc, 1, 0.7);
    }
    if (hasPerk(p, "lenhador", 7)) {
      const sap = SAPLING[woodOf(t)];
      const below = dim2.getBlock({ x: loc.x, y: loc.y - 1, z: loc.z })?.typeId ?? "";
      if (sap && /dirt|grass_block|podzol|moss_block|mud|rooted_dirt/.test(below))
        system10.runTimeout(() => {
          try {
            const here = dim2.getBlock(loc);
            if (here?.isAir) here.setType(sap);
          } catch {
          }
        }, 5);
    }
    if (hasPerk(p, "lenhador", 12)) p.addEffect("haste", 160, { amplifier: 1, showParticles: false });
    return;
  }
  if (isOre(t)) {
    addOfXp(p, "minerador", ORE_XP[short(t)]);
    if (!hasPerk(p, "minerador", 3) || toolKind(heldTool(p)) !== "pickaxe" || p.isSneaking) return;
    const base2 = short(t).replace(/^(deepslate_|lit_)+/, "").replace(/^lit_/, "");
    const vein = flood(dim2, loc, (x) => isOre(x) && short(x).replace(/^(deepslate_|lit_)+/, "") === base2, CFG2.maxVein - 1);
    const tool = heldTool(p);
    const dbl = hasPerk(p, "minerador", 7);
    const smelt = hasPerk(p, "minerador", 20);
    let n = 0;
    for (const ob of vein) {
      if (!wearTool(p, 1)) {
        msg(p, "\xA77Sua picareta est\xE1 quase quebrando \u2014 veio interrompido.");
        break;
      }
      const ot = ob.typeId;
      const at = breakWithLoot(p, ob, tool, (items) => {
        let out = items;
        if (dbl && Math.random() < 0.15) out = [...out, ...out.map((i) => i.clone())];
        if (smelt) out = out.map((i) => SMELT[i.typeId] ? new ItemStack3(SMELT[i.typeId], i.amount) : i);
        return out;
      });
      orbs(dim2, at, short(ot));
      addOfXp(p, "minerador", Math.ceil(ORE_XP[short(ot)] / 2));
      n++;
    }
    if (n) {
      fx(dim2, "fendas:shards", up(loc, 0.5), { color: COL.branco, count: 16, speed: 3 });
      sound(dim2, "random.orb", loc, 0.5, 0.8);
    }
    return;
  }
  const crop = CROPS[t];
  if (crop) {
    const [state, mature, seed] = crop;
    if (broken.getState(state) !== mature) return;
    addOfXp(p, "agricultor", 3);
    const replant = (blk, perm2) => {
      system10.runTimeout(() => {
        try {
          const below = blk.dimension.getBlock({ x: blk.location.x, y: blk.location.y - 1, z: blk.location.z });
          const okSoil = t === "minecraft:nether_wart" ? below?.typeId === "minecraft:soul_sand" : below?.typeId === "minecraft:farmland";
          if (blk.isAir && okSoil) blk.setPermutation(perm2.withState(state, 0));
        } catch {
        }
      }, 2);
    };
    const takeSeed = () => {
      try {
        for (const e of dim2.getEntities({ type: "minecraft:item", location: { x: loc.x + 0.5, y: loc.y + 0.5, z: loc.z + 0.5 }, maxDistance: 1.5 })) {
          const it = e.getComponent("minecraft:item")?.itemStack;
          if (it?.typeId !== seed) continue;
          if (it.amount <= 1) e.remove();
          else {
            const nit = it.clone();
            nit.amount--;
            dim2.spawnItem(nit, e.location);
            e.remove();
          }
          return;
        }
      } catch {
      }
    };
    if (hasPerk(p, "agricultor", 3)) {
      replant(b, broken);
      system10.runTimeout(takeSeed, 1);
    }
    if (hasPerk(p, "agricultor", 12) && Math.random() < 0.3)
      try {
        dim2.spawnItem(new ItemStack3(t === "minecraft:wheat" ? "minecraft:wheat" : seed, 1), { x: loc.x + 0.5, y: loc.y + 0.5, z: loc.z + 0.5 });
      } catch {
      }
    if (hasPerk(p, "agricultor", 7) && toolKind(heldTool(p)) === "hoe" && !busy.has(p.id)) {
      busy.add(p.id);
      try {
        for (let dx = -1; dx <= 1; dx++)
          for (let dz = -1; dz <= 1; dz++) {
            if (!dx && !dz) continue;
            const nb = dim2.getBlock({ x: loc.x + dx, y: loc.y, z: loc.z + dz });
            const c2 = nb && CROPS[nb.typeId];
            if (!nb || !c2 || nb.permutation.getState(c2[0]) !== c2[1]) continue;
            const perm2 = nb.permutation;
            breakWithLoot(p, nb, heldTool(p));
            addOfXp(p, "agricultor", 3);
            if (hasPerk(p, "agricultor", 3)) replant(nb, perm2);
          }
      } finally {
        busy.delete(p.id);
      }
      fx(dim2, "fendas:leaves", up(loc, 0.8), { color: COL.natureza, count: 12, radius: 1.5, speed: 1 });
    }
  }
}
function startOficios() {
  world9.afterEvents.playerBreakBlock.subscribe((ev) => {
    const p = ev.player;
    if (busy.has(p.id)) return;
    busy.add(p.id);
    try {
      onBreak(p, ev.block, ev.brokenBlockPermutation);
    } catch (e) {
      console.warn("[Fendas] of\xEDcio", String(e));
    } finally {
      busy.delete(p.id);
    }
  });
  world9.afterEvents.entityDie.subscribe((ev) => {
    const k = ev.damageSource.damagingEntity;
    if (k?.typeId !== "minecraft:player") return;
    const p = k;
    const dead = ev.deadEntity;
    let t, dim2, loc, fam = false;
    try {
      t = dead.typeId;
      if (!t.startsWith("minecraft:") || t === "minecraft:player") return;
      if (dead.getDynamicProperty("fendas:kind")) return;
      dim2 = dead.dimension;
      loc = dead.location;
      fam = dead.matches({ families: ["monster"] });
    } catch {
      return;
    }
    addOfXp(p, "cacador", fam ? 4 : 5);
    const cook = hasPerk(p, "cacador", 7);
    const skin = hasPerk(p, "cacador", 3) && Math.random() < 0.5;
    if (cook || skin)
      system10.run(() => {
        try {
          for (const e of dim2.getEntities({ type: "minecraft:item", location: loc, maxDistance: 2.5 })) {
            const comp = e.getComponent("minecraft:item");
            const it = comp?.itemStack;
            if (!it) continue;
            let out = it;
            if (cook && COOK[it.typeId]) out = new ItemStack3(COOK[it.typeId], it.amount);
            if (skin && it.maxAmount > 1) out = new ItemStack3(out.typeId, Math.min(out.maxAmount, out.amount + 1));
            if (out !== it) {
              dim2.spawnItem(out, e.location);
              e.remove();
            }
          }
        } catch {
        }
      });
    if (hasPerk(p, "cacador", 20) && HEADS[t] && Math.random() < 0.05)
      try {
        dim2.spawnItem(new ItemStack3(HEADS[t], 1), loc);
      } catch {
      }
  });
  let tick4 = 0;
  system10.runInterval(() => {
    tick4++;
    for (const p of world9.getAllPlayers()) {
      try {
        if (hasPerk(p, "minerador", 12) && p.location.y < 40 && toolKind(heldTool(p)) === "pickaxe" && p.dimension.id === "minecraft:overworld")
          p.addEffect("haste", 60, { amplifier: 0, showParticles: false });
        if (tick4 % 5 === 0 && hasPerk(p, "agricultor", 20)) blessCrops(p);
      } catch {
      }
    }
  }, 40);
}
function blessCrops(p) {
  const dim2 = p.dimension;
  const c = p.location;
  let n = 0;
  for (let dx = -6; dx <= 6; dx++)
    for (let dz = -6; dz <= 6; dz++)
      for (let dy = -2; dy <= 1; dy++) {
        const b = dim2.getBlock({ x: Math.floor(c.x) + dx, y: Math.floor(c.y) + dy, z: Math.floor(c.z) + dz });
        const crop = b && CROPS[b.typeId];
        if (!b || !crop) continue;
        const age = b.permutation.getState(crop[0]);
        if (age >= crop[1]) continue;
        b.setPermutation(b.permutation.withState(crop[0], age + 1));
        if (n++ < 6) fx(dim2, "fendas:mote", { x: b.location.x + 0.5, y: b.location.y + 0.6, z: b.location.z + 0.5 }, { color: COL.natureza, count: 3, speed: 0.4 });
      }
}
function predatorMult(p, target) {
  if (!hasPerk(p, "cacador", 12)) return 1;
  try {
    if (target.getDynamicProperty("fendas:kind")) return 1;
  } catch {
  }
  return target.typeId.startsWith("minecraft:") ? 1.15 : 1;
}
var CFG2, OFICIOS, OFICIO_BY_ID, ORE_XP, ORE_ORBS, SMELT, CROPS, SAPLING, COOK, HEADS, short, isLog, isLeaves, isOre, woodOf, NEIGH, busy;
var init_oficios = __esm({
  "src/oficios/oficios.ts"() {
    "use strict";
    init_data();
    init_util();
    CFG2 = {
      capNormal: 10,
      capMestre: 20,
      xpTo: (l) => 30 + 20 * l,
      // ⚖ nv1→2 = 50 xp
      maxTree: 96,
      maxVein: 32,
      mestreChangeCost: "fendas:cristal_brisa"
    };
    OFICIOS = [
      {
        id: "lenhador",
        name: "Lenhador",
        color: "\xA76",
        icon: "textures/items/iron_axe",
        how: "Corte troncos de \xE1rvores naturais.",
        perks: [
          { lvl: 3, name: "Derrubada", desc: "Cortar um tronco com machado derruba a \xE1rvore inteira (at\xE9 96 troncos). N\xE3o afeta constru\xE7\xF5es." },
          { lvl: 7, name: "Replantio", desc: "Depois da derrubada, uma muda \xE9 replantada sozinha na base." },
          { lvl: 12, name: "Bra\xE7o de Lenhador", desc: "Derrubar d\xE1 Pressa II por 8 s. \xA78(Mestre)" },
          { lvl: 20, name: "Floresta Generosa", desc: "25% de chance de tora extra por tronco. \xA78(Mestre)" }
        ]
      },
      {
        id: "minerador",
        name: "Minerador",
        color: "\xA77",
        icon: "textures/items/iron_pickaxe",
        how: "Quebre min\xE9rios com picareta.",
        perks: [
          { lvl: 3, name: "Veio", desc: "Quebrar um min\xE9rio com picareta extrai o veio inteiro (at\xE9 32 blocos). Fortuna e Toque Suave valem." },
          { lvl: 7, name: "Olho de Garimpeiro", desc: "15% de chance de drop dobrado nos min\xE9rios do veio." },
          { lvl: 12, name: "F\xF4lego de Mina", desc: "Abaixo da altura 40 com picareta na m\xE3o: Pressa I. \xA78(Mestre)" },
          { lvl: 20, name: "Fundi\xE7\xE3o", desc: "Ferro, ouro e cobre brutos saem j\xE1 em lingote. \xA78(Mestre)" }
        ]
      },
      {
        id: "agricultor",
        name: "Agricultor",
        color: "\xA7a",
        icon: "textures/items/wheat",
        how: "Colha planta\xE7\xF5es maduras.",
        perks: [
          { lvl: 3, name: "Replantio Autom\xE1tico", desc: "Colher uma planta madura replanta a semente sozinho." },
          { lvl: 7, name: "Colheita em \xC1rea", desc: "Colher com uma enxada na m\xE3o colhe 3\xD73 (e replanta)." },
          { lvl: 12, name: "M\xE3o Verde", desc: "30% de chance de colheita extra. \xA78(Mestre)" },
          { lvl: 20, name: "B\xEAn\xE7\xE3o da Terra", desc: "A cada 10 s, planta\xE7\xF5es a at\xE9 6 blocos crescem um est\xE1gio. \xA78(Mestre)" }
        ]
      },
      {
        id: "cacador",
        name: "Ca\xE7ador",
        color: "\xA7c",
        icon: "textures/items/bow_standby",
        how: "Abata animais e monstros do Overworld.",
        perks: [
          { lvl: 3, name: "Esfolar", desc: "50% de chance de drop extra (carne, couro, penas, l\xE3\u2026)." },
          { lvl: 7, name: "Fogueira de Campo", desc: "Carnes caem j\xE1 assadas." },
          { lvl: 12, name: "Predador", desc: "+15% de dano em criaturas do Overworld. \xA78(Mestre)" },
          { lvl: 20, name: "Trof\xE9u", desc: "5% de chance de dropar a cabe\xE7a do monstro (zumbi, esqueleto, creeper\u2026). \xA78(Mestre)" }
        ]
      }
    ];
    OFICIO_BY_ID = new Map(OFICIOS.map((o) => [o.id, o]));
    ORE_XP = {
      coal_ore: 4,
      deepslate_coal_ore: 4,
      copper_ore: 4,
      deepslate_copper_ore: 4,
      iron_ore: 8,
      deepslate_iron_ore: 8,
      gold_ore: 10,
      deepslate_gold_ore: 10,
      nether_gold_ore: 5,
      redstone_ore: 6,
      deepslate_redstone_ore: 6,
      lit_redstone_ore: 6,
      lit_deepslate_redstone_ore: 6,
      lapis_ore: 7,
      deepslate_lapis_ore: 7,
      diamond_ore: 30,
      deepslate_diamond_ore: 30,
      emerald_ore: 30,
      deepslate_emerald_ore: 30,
      quartz_ore: 4,
      ancient_debris: 50
    };
    ORE_ORBS = {
      coal: [0, 2],
      diamond: [3, 7],
      emerald: [3, 7],
      lapis: [2, 5],
      redstone: [1, 5],
      quartz: [2, 5],
      nether_gold: [0, 1]
    };
    SMELT = {
      "minecraft:raw_iron": "minecraft:iron_ingot",
      "minecraft:raw_gold": "minecraft:gold_ingot",
      "minecraft:raw_copper": "minecraft:copper_ingot"
    };
    CROPS = {
      "minecraft:wheat": ["growth", 7, "minecraft:wheat_seeds"],
      "minecraft:carrots": ["growth", 7, "minecraft:carrot"],
      "minecraft:potatoes": ["growth", 7, "minecraft:potato"],
      "minecraft:beetroot": ["growth", 7, "minecraft:beetroot_seeds"],
      "minecraft:nether_wart": ["age", 3, "minecraft:nether_wart"]
    };
    SAPLING = {
      oak: "minecraft:oak_sapling",
      spruce: "minecraft:spruce_sapling",
      birch: "minecraft:birch_sapling",
      jungle: "minecraft:jungle_sapling",
      acacia: "minecraft:acacia_sapling",
      dark_oak: "minecraft:dark_oak_sapling",
      cherry: "minecraft:cherry_sapling",
      mangrove: "minecraft:mangrove_propagule",
      pale_oak: "minecraft:pale_oak_sapling"
    };
    COOK = {
      "minecraft:beef": "minecraft:cooked_beef",
      "minecraft:porkchop": "minecraft:cooked_porkchop",
      "minecraft:chicken": "minecraft:cooked_chicken",
      "minecraft:mutton": "minecraft:cooked_mutton",
      "minecraft:rabbit": "minecraft:cooked_rabbit",
      "minecraft:cod": "minecraft:cooked_cod",
      "minecraft:salmon": "minecraft:cooked_salmon"
    };
    HEADS = {
      "minecraft:zombie": "minecraft:zombie_head",
      "minecraft:skeleton": "minecraft:skeleton_skull",
      "minecraft:creeper": "minecraft:creeper_head",
      "minecraft:wither_skeleton": "minecraft:wither_skeleton_skull",
      "minecraft:piglin": "minecraft:piglin_head"
    };
    short = (t) => t.replace("minecraft:", "");
    isLog = (t) => /_(log|stem)$/.test(t) && !t.includes("stripped");
    isLeaves = (t) => t.endsWith("_leaves") || t.endsWith("wart_block") || t === "minecraft:shroomlight";
    isOre = (t) => short(t) in ORE_XP;
    woodOf = (t) => short(t).replace(/_(log|stem)$/, "");
    NEIGH = [];
    for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) for (let dz = -1; dz <= 1; dz++) if (dx || dy || dz) NEIGH.push({ x: dx, y: dy, z: dz });
    busy = /* @__PURE__ */ new Set();
  }
});

// src/combat/projectiles.ts
import { system as system11 } from "@minecraft/server";
function launch(p) {
  p.age = 0;
  p.hitSet = /* @__PURE__ */ new Set();
  list.push(p);
}
function findTarget(p) {
  try {
    const cands = p.dim.getEntities({ location: p.pos, maxDistance: p.radius + 3 });
    let best;
    let bd = 1e9;
    for (const e of cands) {
      if (!alive(e)) continue;
      if (p.owner && e.id === p.owner.id) continue;
      if (p.hitSet.has(e.id)) continue;
      if (p.hits === "inimigos" && !isTarget(e)) continue;
      if (p.hits === "jogadores" && e.typeId !== "minecraft:player") continue;
      const feet = e.location;
      let top = feet.y + 1.8;
      try {
        top = e.getHeadLocation().y + 0.3;
      } catch {
      }
      if (p.pos.y < feet.y - 0.3 || p.pos.y > top) continue;
      const h = Math.hypot(p.pos.x - feet.x, p.pos.z - feet.z);
      if (h > p.radius + 0.45) continue;
      if (h < bd) {
        bd = h;
        best = e;
      }
    }
    return best;
  } catch {
  }
  return void 0;
}
function homingTarget(p) {
  try {
    if (p.owner && p.hits !== "jogadores") {
      const lt = lockTarget(p.owner);
      if (lt && lt.isValid) return lt;
    }
    const opts = { location: p.pos, maxDistance: 10 };
    const cands = p.hits === "jogadores" ? p.dim.getPlayers(opts) : p.dim.getEntities(opts).filter((e) => isEnemy(e));
    let best;
    let bd = 1e9;
    for (const e of cands) {
      const d = dist(e.location, p.pos);
      if (d < bd) {
        bd = d;
        best = e;
      }
    }
    return best;
  } catch {
    return void 0;
  }
}
function startProjectiles() {
  system11.runInterval(() => {
    for (let i = list.length - 1; i >= 0; i--) {
      const p = list[i];
      p.age++;
      p.ttl--;
      let dead = p.ttl <= 0;
      if (!dead && p.homing) {
        const t = homingTarget(p);
        if (t) {
          const speed2 = Math.hypot(p.vel.x, p.vel.y, p.vel.z);
          const want = mul(norm(sub({ ...t.location, y: t.location.y + 1 }, p.pos)), speed2);
          p.vel = add(mul(p.vel, 1 - p.homing), mul(want, p.homing));
        }
      }
      const speed = Math.hypot(p.vel.x, p.vel.y, p.vel.z);
      const steps = Math.max(1, Math.ceil(speed / 0.5));
      const step = mul(p.vel, 1 / steps);
      for (let s = 0; s < steps && !dead; s++) {
        p.pos = add(p.pos, step);
        let block;
        try {
          block = p.dim.getBlock(p.pos);
        } catch {
          block = void 0;
        }
        if (!block) {
          dead = true;
          break;
        }
        if (!block.isAir && !block.isLiquid && !block.typeId.startsWith("minecraft:light_block") && !block.typeId.includes("grass") && !block.typeId.includes("flower")) {
          p.onHit(p.pos);
          dead = true;
          break;
        }
        const t = findTarget(p);
        if (t) {
          p.hitSet.add(t.id);
          p.onHit(p.pos, t);
          if (!p.pierce) {
            dead = true;
            break;
          }
        }
      }
      if (!dead && (!p.trailEvery || p.age % p.trailEvery === 0)) {
        if (p.trail) {
          try {
            p.trail(p.pos, p.age);
          } catch {
          }
        } else if (p.particle) particle(p.dim, p.particle, p.pos);
      }
      if (dead) list.splice(i, 1);
    }
  }, 1);
}
var list;
var init_projectiles = __esm({
  "src/combat/projectiles.ts"() {
    "use strict";
    init_lockon();
    init_util();
    list = [];
  }
});

// src/build/memory.ts
import { ItemStack as ItemStack4, system as system12 } from "@minecraft/server";
function slots(d) {
  return 3 + MEM_LEVELS.filter((l) => d.lvl >= l).length + Math.min(MAX_STONES, d.memStones ?? 0);
}
function migrate2(p) {
  const d = getData(p);
  if (d.learned) return false;
  d.learned = [];
  d.equip = [];
  d.memStones = 0;
  const s = ORIGIN_SKILL[d.cls];
  if (s) {
    d.learned.push(s);
    d.equip.push(s);
  }
  if (d.cls && !d.originKit) {
    d.originKit = true;
    const cats = (ORIGIN_KIT[d.cls] ?? []).filter((id) => CATALYSTS[id]);
    system12.runTimeout(() => {
      for (const id of cats)
        try {
          const left = p.getComponent("minecraft:inventory")?.container?.addItem(new ItemStack4(id, 1));
          if (left) p.dimension.spawnItem(left, p.location);
        } catch {
        }
      msg(p, "\xA7b\xA7lFendas v0.8 \u2014 Sem Classes!\xA7r \xA77Sua classe virou sua \xA7fOrigem\xA77. Agora qualquer um aprende qualquer habilidade: veja \xA7fDi\xE1rio \u2192 Habilidades e Mem\xF3ria\xA77." + (cats.length ? " \xA77Voc\xEA recebeu um \xA7fcatalisador\xA77: magias exigem \xA79cajado\xA77 ou \xA76selo\xA77 na m\xE3o (vale a secund\xE1ria)." : ""));
    }, 60);
  }
  markDirty(p);
  return true;
}
function learn(p, id) {
  const d = getData(p);
  migrate2(p);
  if (!SKILLS[id] || d.learned.includes(id)) return false;
  d.learned.push(id);
  if (d.equip.length < slots(d)) d.equip.push(id);
  markDirty(p);
  return true;
}
function missingReq(p, id) {
  const m = SKILLS[id];
  if (!m) return [];
  const d = getData(p);
  const out = [];
  for (const [k, v] of Object.entries(m.req)) if (total(d, k) < v) out.push(`${ATTR_NAMES[k]} ${total(d, k)}/${v}`);
  return out;
}
function canUse(p, id) {
  const m = SKILLS[id];
  if (!m) return { why: "", power: 1 };
  const miss = missingReq(p, id);
  if (miss.length) return { why: `\xA7cRequisitos: ${miss.join(", ")}`, power: 1 };
  if (m.school === "tecnica") {
    const wk = mainhand(p)?.typeId === "fendas:emblema" ? "fists" : weaponKind(mainhand(p));
    if (!weaponOk(m.weapon, wk)) return { why: `\xA77Precisa de ${WEAPON_NAMES[m.weapon] ?? m.weapon} na m\xE3o.`, power: 1 };
    return { why: "", power: 1 };
  }
  if (m.school === "racial") return { why: "", power: 1 };
  const c = catalystFor(p, m.school);
  if (!c) {
    const need = m.school === "feitico" ? "um \xA79cajado" : m.school === "milagre" ? "um \xA76selo sagrado" : "um \xA79cajado\xA77 ou \xA76selo";
    return { why: `\xA77Precisa de ${need}\xA77 na m\xE3o (principal ou secund\xE1ria).`, power: 1 };
  }
  return { why: "", power: c.mult };
}
function atRestPlace(p) {
  if (p.dimension.id === DIM_ARQ && distXZ(p.location, { x: 0.5, y: 101, z: 3.5 }) < 30) return true;
  const l = p.location;
  for (let dx = -3; dx <= 3; dx++)
    for (let dy = -1; dy <= 1; dy++)
      for (let dz = -3; dz <= 3; dz++) {
        try {
          const b = p.dimension.getBlock({ x: Math.floor(l.x) + dx, y: Math.floor(l.y) + dy, z: Math.floor(l.z) + dz });
          if (b?.typeId.endsWith("_bed") || b?.typeId === "minecraft:bed") return true;
        } catch {
        }
      }
  return false;
}
function makeScroll(id, name) {
  const it = new ItemStack4("fendas:pergaminho", 1);
  const m = SKILLS[id];
  it.nameTag = `\xA7fPergaminho: \xA7e${name}`;
  const req = m ? Object.entries(m.req).map(([k, v]) => `${ATTR_NAMES[k]} ${v}`).join(", ") : "";
  it.setLore([`\xA77Use para aprender.`, req ? `\xA78Requer ${req}` : "", `\xA70sk:${id}`].filter(Boolean));
  return it;
}
function scrollSkill(it) {
  if (!it || it.typeId !== "fendas:pergaminho") return void 0;
  const tag = it.getLore().find((l) => l.startsWith("\xA70sk:"));
  return tag?.slice(5);
}
function originKit(cls) {
  const out = [];
  for (const id of ORIGIN_KIT[cls] ?? []) {
    try {
      out.push(new ItemStack4(id, id === "minecraft:arrow" ? 32 : 1));
    } catch {
    }
  }
  return out;
}
function makeAsh(id, name) {
  const it = new ItemStack4("fendas:cinza_guerra", 1);
  const m = SKILLS[id];
  it.nameTag = `\xA76Cinza de Guerra: \xA7e${name}`;
  const req = m ? Object.entries(m.req).map(([k, v]) => `${ATTR_NAMES[k]} ${v}`).join(", ") : "";
  it.setLore([`\xA77Use para gravar numa arma (${WEAPON_NAMES[m?.weapon ?? ""] ?? m?.weapon}).`, "\xA77A t\xE9cnica vem com a arma e n\xE3o ocupa vaga.", req ? `\xA78Requer ${req}` : "", `\xA70ash:${id}`].filter(Boolean));
  return it;
}
function weaponArt(it) {
  try {
    return it?.getLore().find((l) => l.startsWith("\xA70art:"))?.slice(6);
  } catch {
    return void 0;
  }
}
function engrave(it, id, name) {
  const lore2 = it.getLore().filter((l) => !l.startsWith("\xA70art:") && !l.startsWith("\xA76Cinza:"));
  lore2.push(`\xA76Cinza: \xA7e${name}`, `\xA70art:${id}`);
  it.setLore(lore2);
}
var SKILLS, ORIGIN_SKILL, ORIGIN_KIT, WEAPON_NAMES, MELEE, weaponOk, MEM_LEVELS, MAX_STONES, ashSkill;
var init_memory = __esm({
  "src/build/memory.ts"() {
    "use strict";
    init_data();
    init_util();
    init_state();
    init_defs();
    init_scaling();
    SKILLS = {
      brado: { school: "tecnica", req: { for: 8 }, base: 0 },
      orbe: { school: "feitico", req: { int: 10 }, base: 8 },
      luz: { school: "milagre", req: { fe: 7 }, base: 7 },
      saraivada: { school: "tecnica", req: { des: 10 }, weapon: "bow", base: 4 },
      passo_sombrio: { school: "tecnica", req: { des: 9 }, base: 0 },
      bosque: { school: "milagre", req: { fe: 8 }, base: 0 },
      palma: { school: "tecnica", req: { des: 7 }, weapon: "fists", base: 8 },
      maldicao: { school: "encantamento", req: { fe: 8, int: 4 }, base: 0 },
      lanca_raios: { school: "encantamento", req: { int: 9 }, base: 9 },
      // v0.9 — técnicas vêm de Cinzas de Guerra (presas à arma, não ocupam vaga)
      giro_lamina: { school: "tecnica", req: { for: 10, des: 10 }, weapon: "melee", base: 6, art: true },
      investida: { school: "tecnica", req: { for: 12 }, weapon: "melee", base: 7, art: true },
      pisotao: { school: "tecnica", req: { for: 16 }, weapon: "melee", base: 8, art: true },
      chuva_flechas: { school: "tecnica", req: { des: 16 }, weapon: "bow", base: 3, art: true },
      lanca_gelo: { school: "feitico", req: { int: 14 }, base: 9 },
      teleporte: { school: "feitico", req: { int: 12 }, base: 0 },
      meteoro: { school: "feitico", req: { int: 24 }, base: 18 },
      julgamento: { school: "milagre", req: { fe: 14 }, base: 11 },
      escudo_fe: { school: "milagre", req: { fe: 12 }, base: 0 },
      dreno: { school: "encantamento", req: { int: 8, fe: 10 }, base: 2 },
      tempestade: { school: "encantamento", req: { int: 18, fe: 12 }, base: 5 },
      explosao_arcana: { school: "encantamento", req: { int: 16, fe: 8 }, base: 10 },
      // v0.11 — TOP-12 primeira leva do catálogo v2 (docs/concept/skills_v2.md §7)
      fio_execucao: { school: "tecnica", req: { for: 14, des: 14 }, weapon: "sword", base: 9, art: true },
      fenda_terrestre: { school: "tecnica", req: { for: 18 }, weapon: "mace", base: 9, art: true },
      lamina_vendaval: { school: "tecnica", req: { for: 10, des: 14 }, weapon: "sword", base: 7 },
      investida_perfurante: { school: "tecnica", req: { des: 12, for: 8 }, weapon: "spear", base: 8 },
      lanca_gancho: { school: "tecnica", req: { des: 14 }, weapon: "spear", base: 5, art: true },
      flecha_perfurante: { school: "tecnica", req: { des: 14 }, weapon: "bow", base: 5 },
      prisao_gelo: { school: "feitico", req: { int: 20 }, base: 0 },
      // [v0.11] Fogo do Juízo: doc pede Cinza de Guerra, mas art/engrave só sabe prender
      // técnicas a ARMAS (weaponArt); um milagre não tem arma própria pra gravar — vira
      // Pergaminho (vendido pelo Mestre Feérico, escola milagre) em vez de drop de chefe.
      fogo_juizo: { school: "milagre", req: { fe: 20, int: 6 }, base: 10 },
      marca_destino: { school: "encantamento", req: { int: 12, fe: 12 }, base: 0 },
      punho_fe: { school: "milagre", req: { fe: 14 }, base: 8 },
      // [v0.11] Combo das Cem Mãos: mesmo motivo — técnica de punho não tem item de arma
      // pra gravar a Cinza (Emblema não conta como "arma" pra weaponKind/weaponArt); vira
      // Pergaminho normal (escola técnica, peso punhos).
      combo_cem_maos: { school: "tecnica", req: { des: 16 }, weapon: "fists", base: 0.8 }
    };
    ORIGIN_SKILL = {
      guerreiro: "brado",
      mago: "orbe",
      paladino: "luz",
      arqueiro: "saraivada",
      assassino: "passo_sombrio",
      druida: "bosque",
      monge: "palma",
      bruxo: "maldicao",
      feiticeiro: "lanca_raios"
    };
    ORIGIN_KIT = {
      guerreiro: ["minecraft:iron_sword", "minecraft:shield"],
      mago: ["fendas:cajado_aprendiz"],
      paladino: ["minecraft:iron_sword", "fendas:selo_sagrado"],
      arqueiro: ["minecraft:bow", "minecraft:arrow"],
      assassino: ["minecraft:iron_sword"],
      druida: ["fendas:selo_sagrado"],
      monge: ["minecraft:leather_chestplate"],
      bruxo: ["fendas:selo_sagrado"],
      feiticeiro: ["fendas:cajado_aprendiz"]
    };
    WEAPON_NAMES = { bow: "arco ou besta", fists: "m\xE3os vazias", melee: "arma corpo a corpo", sword: "espada", axe: "machado", mace: "ma\xE7a", spear: "lan\xE7a", trident: "tridente" };
    MELEE = ["sword", "axe", "mace", "spear", "trident"];
    weaponOk = (need, kind) => !need || (need === "melee" ? MELEE.includes(kind) : need === kind);
    MEM_LEVELS = [10, 20, 30, 40];
    MAX_STONES = 4;
    ashSkill = (it) => it?.typeId === "fendas:cinza_guerra" ? it.getLore().find((l) => l.startsWith("\xA70ash:"))?.slice(6) : void 0;
  }
});

// src/classes/abilities.ts
import { EquipmentSlot as EquipmentSlot7, system as system13, world as world10 } from "@minecraft/server";
function eyeRay(p, maxDistance) {
  const lt = lockTarget(p);
  if (lt && living(lt)) {
    const d = Math.hypot(lt.location.x - p.location.x, lt.location.y - p.location.y, lt.location.z - p.location.z);
    if (d <= maxDistance + 1) return lt;
    msg(p, `\xA77Alvo travado longe demais (${d.toFixed(0)}/${maxDistance} blocos).`);
    return void 0;
  }
  try {
    const hits = p.getEntitiesFromViewDirection({ maxDistance });
    for (const h of hits) if (isTarget(h.entity)) return h.entity;
  } catch {
  }
  return void 0;
}
function rayReach(p, from, dir, max) {
  try {
    const b = p.dimension.getBlockFromRay(from, dir, { maxDistance: max, includePassableBlocks: false });
    if (b) return Math.min(max, Math.hypot(b.block.x + 0.5 - from.x, b.block.y + 0.5 - from.y, b.block.z + 0.5 - from.z));
  } catch {
  }
  return max;
}
function enemiesAlong(dim2, from, dir, len2, w) {
  const mid = add(from, mul(dir, len2 / 2));
  return enemiesNear(dim2, mid, len2 / 2 + w + 1).filter((e) => {
    const c = up(e.location, 0.9);
    const rel = sub(c, from);
    const along = rel.x * dir.x + rel.y * dir.y + rel.z * dir.z;
    if (along < 0 || along > len2 + w) return false;
    const perp = sub(rel, mul(dir, along));
    return Math.hypot(perp.x, perp.y, perp.z) <= w;
  });
}
function heal(e, amt) {
  const h = e.getComponent("minecraft:health");
  if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + amt));
}
function rotateY(v, deg) {
  const r = deg * Math.PI / 180;
  const c = Math.cos(r), s = Math.sin(r);
  return { x: v.x * c + v.z * s, y: v.y, z: -v.x * s + v.z * c };
}
function overchargeMult(p) {
  const d = getData(p);
  if (d.cls !== "feiticeiro") return { mult: 1, crit: false };
  const r = getRT(p);
  const crit = r.overcharge >= 5;
  return { mult: (1 + 0.12 * r.overcharge) * (crit ? 1.5 : 1), crit };
}
function afterSpell(p) {
  const d = getData(p);
  if (d.cls !== "feiticeiro") return;
  const r = getRT(p);
  if (r.overcharge >= 5) {
    r.overcharge = 0;
    try {
      p.setOnFire(2, true);
    } catch {
    }
    fx(p.dimension, "fendas:burst", up(p.location, 1), { color: COL.sobrecarga, count: 40, speed: 6 });
    msg(p, "\xA7dSobrecarga liberada!");
  } else r.overcharge++;
  r.overchargeDecay = now() + 80;
  for (let i = 0; i < r.overcharge; i++) {
    const a = i / 5 * Math.PI * 2;
    fx(p.dimension, "fendas:orb", { x: p.location.x + Math.cos(a) * 0.8, y: p.location.y + 1.2, z: p.location.z + Math.sin(a) * 0.8 }, { color: COL.sobrecarga, size: 0.2, life: 0.5 });
  }
}
function castCircle(p, color, radius = 1.6) {
  const dim2 = p.dimension;
  fx(dim2, "fendas:circle", up(p.location, 0.05), { color, radius: radius * 2, life: 0.9 });
  fx(dim2, "fendas:runes", up(p.location, 0.1), { color, radius, count: 8 });
}
function targetPoint(p, max) {
  const t = eyeRay(p, max);
  if (t) return { ...t.location };
  const head = p.getHeadLocation();
  const dir = aimDir(p);
  try {
    const b = p.dimension.getBlockFromRay(head, dir, { maxDistance: max, includePassableBlocks: false });
    if (b) return { x: b.block.x + 0.5, y: b.block.y + 1, z: b.block.z + 0.5 };
  } catch {
  }
  return add(head, mul(dir, max));
}
function telegraph(dim2, c, r, col, ticks) {
  for (let k = 0; k < ticks; k += 4) system13.runTimeout(() => fx(dim2, "fendas:alert", { ...c, y: c.y + 0.05 }, { color: [col[0], col[1], col[2], 0.8], radius: r * 2, life: 0.25 }), k);
}
function handSet(p) {
  const it = mainhand(p);
  const id = it?.typeId ?? "";
  if (id === "fendas:emblema") return { set: "emblema", kind: "fists" };
  const c = CATALYSTS[id];
  if (c) return { set: c.kind, kind: c.kind };
  const k = weaponKind(it);
  if (k && k !== "fists") return { set: "arma", kind: k };
  if (!it) {
    try {
      const off = CATALYSTS[p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot7.Offhand)?.typeId ?? ""];
      if (off) return { set: off.kind, kind: off.kind };
    } catch {
    }
  }
  return void 0;
}
function abilitiesFor(p, hs = handSet(p)) {
  if (!hs) return [];
  const d = getData(p);
  migrate2(p);
  const out = [];
  const push = (id) => {
    const ab = A2.get(id);
    if (ab && !out.includes(ab)) out.push(ab);
  };
  if (hs.set === "arma") {
    try {
      const art = weaponArt(mainhand(p));
      if (art) push(art);
    } catch {
    }
  }
  if (hs.set === "emblema") {
    const race = RACE_BY_ID.get(d.race);
    if (race) {
      push(race.ability);
      if (race.ability2) push(race.ability2);
    }
  }
  for (const id of d.equip ?? []) {
    const m = SKILLS[id];
    if (!m) continue;
    if (hs.set === "cajado" && (m.school === "feitico" || m.school === "encantamento")) push(id);
    else if (hs.set === "selo" && (m.school === "milagre" || m.school === "encantamento")) push(id);
    else if (hs.set === "arma" && m.school === "tecnica" && m.weapon !== "fists" && weaponOk(m.weapon, hs.kind)) push(id);
    else if (hs.set === "emblema" && m.school === "tecnica" && m.weapon === "fists") push(id);
  }
  if (hs.set === "arma") {
    try {
      const off = CATALYSTS[p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot7.Offhand)?.typeId ?? ""];
      if (off)
        for (const id of d.equip ?? []) {
          const m = SKILLS[id];
          if (m && (m.school === "encantamento" || (off.kind === "cajado" ? m.school === "feitico" : m.school === "milagre"))) push(id);
        }
    } catch {
    }
  }
  return out;
}
function selectedFor(p, hs = handSet(p)) {
  const list2 = abilitiesFor(p, hs);
  if (!list2.length || !hs) return void 0;
  const d = getData(p);
  const want = d.abilSel?.[hs.set];
  return list2.find((a) => a.id === want) ?? list2[0];
}
function cycleAbility(p) {
  const hs = handSet(p);
  if (!hs) return;
  const list2 = abilitiesFor(p, hs);
  if (!list2.length) {
    p.onScreenDisplay.setActionBar(SET_EMPTY[hs.set]);
    return;
  }
  const d = getData(p);
  const cur = selectedFor(p, hs);
  const a = list2[(list2.indexOf(cur) + 1) % list2.length];
  d.abilSel = { ...d.abilSel ?? {}, [hs.set]: a.id };
  markDirty(p);
  try {
    p.onScreenDisplay.setActionBar(list2.length > 1 ? `\xA7eHabilidade: \xA7f${a.name} \xA78(${list2.indexOf(a) + 1}/${list2.length})` : `\xA7eHabilidade: \xA7f${a.name} \xA77(s\xF3 uma neste item)`);
  } catch {
  }
  fx(p.dimension, "fendas:mote", up(p.location, 1.2), { color: a.racial ? COL.sagrado : COL.arcanoClaro, count: 6, speed: 0.6 });
}
function handPoint(p) {
  const { fwd, right } = basisFromYaw(p.getRotation().y);
  const l = p.location;
  return { x: l.x + right.x * 0.25 + fwd.x * 0.55, y: l.y + 1.25, z: l.z + right.z * 0.25 + fwd.z * 0.55 };
}
function ritualStart(p, col) {
  const dim2 = p.dimension;
  playAct(p, "channel");
  fx(dim2, "fendas:circle", up(p.location, 0.06), { color: col, radius: 3.2, life: 1.1 });
  fx(dim2, "fendas:runes", up(p.location, 0.1), { color: col, radius: 1.3, count: 10 });
  fx(dim2, "fendas:spiral", p.location, { color: col, radius: 0.9, count: 24, speed: 2.4 });
  const h = handPoint(p);
  fx(dim2, "fendas:converge", h, { color: col, radius: 1.7, life: CHANNEL / 20, count: 70 });
  for (let k = 0; k < CHANNEL; k += 2)
    system13.runTimeout(() => {
      if (!p.isValid) return;
      const hp = handPoint(p);
      fx(p.dimension, "fendas:glow", hp, { color: [col[0], col[1], col[2], 0.7], size: 0.4 + k * 0.09, life: 0.12 });
      fx(p.dimension, "fendas:glow", hp, { color: [1, 1, 1, 0.8], size: 0.15 + k * 0.03, life: 0.1 });
      lightNear(p.dimension, hp, 6 + k, 3);
    }, k);
  sound(dim2, "mob.evocation_illager.prepare_attack", p.location, 0.5, 1.5);
}
function ritualRelease(p, col) {
  const dim2 = p.dimension;
  const dir = aimDir(p);
  const at = add(p.getHeadLocation(), add(mul(dir, 1.1), { x: 0, y: -0.25, z: 0 }));
  fx(dim2, "fendas:sigil", at, { color: col, dir, radius: 1.5, life: 0.5 });
  fx(dim2, "fendas:glow", at, { color: [1, 1, 1, 0.9], size: 1.2, life: 0.08 });
  fx(dim2, "fendas:glow", at, { color: [col[0], col[1], col[2], 0.7], size: 2, life: 0.2 });
  fx(dim2, "fendas:burst", at, { color: col, count: 16, speed: 4, size: 0.08 });
  flash2(dim2, at, 15, 4);
}
function castSelected(p) {
  const hs = handSet(p);
  if (!hs) return;
  const a = selectedFor(p, hs);
  if (!a) {
    p.onScreenDisplay.setActionBar(SET_EMPTY[hs.set]);
    return;
  }
  const d = getData(p);
  const r = getRT(p);
  const t = now();
  if (!a.racial && t < r.beastUntil) {
    p.onScreenDisplay.setActionBar("\xA72Em Forma Bestial: s\xF3 instinto, sem t\xE9cnicas.");
    return;
  }
  const ready = r.cd.get(a.id) ?? 0;
  if (t < ready) {
    p.onScreenDisplay.setActionBar(`\xA77${a.name}: \xA7c${((ready - t) / 20).toFixed(1)} s`);
    return;
  }
  let power = 1;
  let costMult = 1;
  if (!a.racial) {
    const u = canUse(p, a.id);
    if (u.why) {
      p.onScreenDisplay.setActionBar(u.why);
      return;
    }
    const meta = SKILLS[a.id];
    if (meta?.school === "tecnica") power = weaponMult(p);
    else if (meta) {
      power = u.power;
      costMult = catalystFor(p, meta.school)?.cat.costMult ?? 1;
    }
  }
  curPower = power;
  let mpCost = (a.mp ?? 0) * costMult;
  if (mpCost && r.mp < mpCost && d.cls !== "bruxo") {
    p.onScreenDisplay.setActionBar("\xA7bMana insuficiente");
    return;
  }
  if (a.st && r.st < a.st) {
    p.onScreenDisplay.setActionBar("\xA7eStamina insuficiente");
    return;
  }
  if ((a.mp ?? 0) > 0 && !channeling.has(p.id)) {
    channeling.add(p.id);
    r.cd.set(a.id, t + CHANNEL + 2);
    const col = RITUAL_COL[a.id] ?? COL.arcano;
    ritualStart(p, col);
    system13.runTimeout(() => {
      channeling.delete(p.id);
      if (!p.isValid) return;
      r.cd.delete(a.id);
      if (mpCost && r.mp < mpCost && d.cls !== "bruxo") {
        p.onScreenDisplay.setActionBar("\xA7bMana insuficiente");
        return;
      }
      ritualRelease(p, col);
      curPower = power;
      let ok2 = false;
      try {
        ok2 = a.cast(p);
      } catch (e) {
        console.warn("[Fendas] erro na habilidade", a.id, String(e));
      }
      if (!ok2) return;
      if (mpCost) spendMp(p, mpCost);
      if (a.st) spendSt(p, a.st);
      r.cd.set(a.id, now() + a.cd);
      r.lastCombat = now();
    }, CHANNEL);
    return;
  }
  if (channeling.has(p.id)) return;
  let ok = false;
  try {
    ok = a.cast(p);
  } catch (e) {
    console.warn("[Fendas] erro na habilidade", a.id, String(e));
  }
  if (!ok) return;
  if (mpCost) spendMp(p, mpCost);
  if (a.st) spendSt(p, a.st);
  r.cd.set(a.id, t + a.cd);
  r.lastCombat = t;
}
function startAbilities() {
  hurtHooks.push((ev) => {
    const id = ev.hurtEntity.id;
    const until = fateMarks.get(id);
    if (until === void 0) return;
    if (now() < until) ev.damage *= 1.25;
    fateMarks.delete(id);
  });
  system13.runInterval(() => {
    const t = now();
    for (let i = zones.length - 1; i >= 0; i--) {
      const z = zones[i];
      if (t >= z.until) {
        zones.splice(i, 1);
        continue;
      }
      try {
        fx(z.dim, "fendas:circle", up(z.c, 0.05), { color: COL.natureza, radius: z.r * 2, life: 1.05 });
        fx(z.dim, "fendas:leaves", up(z.c, 2), { color: COL.natureza, count: 6, radius: z.r * 0.7, speed: 0.5 });
        fx(z.dim, "fendas:mote", up(z.c, 0.5), { color: COL.natureza, count: 10, speed: 1 });
        for (const a of playersNear(z.dim, z.c, z.r)) a.addEffect("regeneration", 40, { amplifier: 1, showParticles: false });
        for (const e of enemiesNear(z.dim, z.c, z.r)) e.addEffect("slowness", 40, { amplifier: 1 });
      } catch {
      }
    }
  }, 20);
  world10.afterEvents.entityDie.subscribe((ev) => {
    const e = ev.deadEntity;
    let m;
    try {
      m = getMarks(e);
    } catch {
      return;
    }
    if (now() >= m.cursedUntil || !m.cursedBy) return;
    const owner = world10.getAllPlayers().find((pl) => pl.id === m.cursedBy);
    let loc, dim2;
    try {
      loc = e.location;
      dim2 = e.dimension;
    } catch {
      return;
    }
    fx(dim2, "fendas:wisp", up(loc, 1), { color: COL.maldicao, count: 10, radius: 0.8 });
    fx(dim2, "fendas:burst", up(loc, 1), { color: COL.sombra, count: 30, speed: 5 });
    fx(dim2, "fendas:ring", up(loc, 0.3), { color: COL.maldicao, radius: 3, count: 30 });
    for (const o of enemiesNear(dim2, loc, 3)) if (alive(o)) dealDamage(o, 4, owner);
    if (owner) getRT(owner).mp = Math.min(maxMp(getData(owner)), getRT(owner).mp + 5);
  });
}
var A2, def, ABILITIES, fateMarks, zones, FUTURE, FUTURE_NAMES, NATIVE_USE, nativeUse, SET_EMPTY, curPower, P, CHANNEL, channeling, RITUAL_COL;
var init_abilities = __esm({
  "src/classes/abilities.ts"() {
    "use strict";
    init_data();
    init_util();
    init_state();
    init_combat();
    init_anim();
    init_projectiles();
    init_trails();
    init_defs2();
    init_lockon();
    init_light();
    init_memory();
    init_scaling();
    A2 = /* @__PURE__ */ new Map();
    def = (a) => A2.set(a.id, a);
    ABILITIES = A2;
    fateMarks = /* @__PURE__ */ new Map();
    zones = [];
    def({
      id: "brado",
      name: "Brado de Guerra",
      desc: "Resist\xEAncia I para voc\xEA, For\xE7a I para aliados e Fraqueza para inimigos em 8 blocos (6 s).",
      st: 40,
      cd: 400,
      cast: (p) => {
        playAct(p, "roar");
        const dim2 = p.dimension;
        p.addEffect("resistance", 120, { amplifier: 0 });
        for (const a of playersNear(dim2, p.location, 8))
          if (a.id !== p.id) {
            a.addEffect("strength", 120, { amplifier: 0 });
            fx(dim2, "fendas:column", a.location, { color: COL.sangue, radius: 0.5, count: 14 });
          }
        for (const e of enemiesNear(dim2, p.location, 8)) {
          e.addEffect("weakness", 120, { amplifier: 0 });
          e.addEffect("slowness", 40, { amplifier: 0 });
          fx(dim2, "fendas:burst", up(e.location, 1), { color: COL.sangue, count: 10, speed: 2 });
        }
        fx(dim2, "fendas:ring", up(p.location, 0.2), { color: COL.sangue, radius: 8, count: 60, size: 0.3 });
        const c = { ...p.location };
        system13.runTimeout(() => fx(dim2, "fendas:ring", up(c, 0.4), { color: COL.fogo, radius: 5, count: 40 }), 4);
        fx(dim2, "fendas:embers", up(p.location, 1), { count: 30, radius: 0.8 });
        sound(dim2, "mob.ravager.roar", p.location, 0.8, 1.3);
        return true;
      }
    });
    def({
      id: "orbe",
      name: "Orbe Arcana",
      desc: "Proj\xE9til teleguiado que explode (3 blocos). Dano 4 + 0,5\xD7INT.",
      mp: 20,
      cd: 30,
      cast: (p) => {
        playAct(p, "cast_forward");
        castCircle(p, COL.arcano, 1.2);
        const d = getData(p);
        const head = p.getHeadLocation();
        const dir = aimDir(p);
        const { mult, crit } = overchargeMult(p);
        const color = crit ? COL.sobrecarga : COL.arcano;
        const dmg = SKILLS.orbe.base * P() * mult;
        const dim2 = p.dimension;
        launch({
          dim: dim2,
          pos: add(head, mul(dir, 0.9)),
          vel: mul(dir, 0.9),
          owner: p,
          ttl: 60,
          radius: 0.6,
          particle: "",
          trail: (pos, age) => {
            fx(dim2, "fendas:glow", pos, { color: [color[0], color[1], color[2], 0.55], size: 1.3 + 0.15 * Math.sin(age * 0.8), life: 0.1 });
            lightAt(dim2, pos, 12, 3);
            fx(dim2, "fendas:orb", pos, { color, size: 0.45 + 0.06 * Math.sin(age), life: 0.1 });
            const oa = age * 0.9;
            fx(dim2, "fendas:twinkle", add(pos, { x: Math.cos(oa) * 0.45, y: Math.sin(oa * 1.3) * 0.3, z: Math.sin(oa) * 0.45 }), { color: COL.arcanoClaro, size: 0.16, life: 0.25 });
            fx(dim2, "fendas:mote", pos, { color: COL.arcanoClaro, count: 2, speed: 0.4, size: 0.09 });
            if (age % 3 === 0) fx(dim2, "fendas:runes", pos, { color, radius: 0.35, count: 1, size: 0.14 });
          },
          hits: "inimigos",
          homing: 0.12,
          onHit: (pos) => {
            fx(dim2, "fendas:burst", pos, { color, count: 40, speed: 6 });
            fx(dim2, "fendas:ring", pos, { color: COL.arcanoClaro, radius: 3, count: 36 });
            fx(dim2, "fendas:orb", pos, { color: COL.branco, size: 1.6, life: 0.12 });
            flash2(dim2, pos, 15, 6);
            sound(dim2, "random.explode", pos, 0.35, 1.7);
            sound(dim2, "mob.allay.item_given", pos, 1, 0.6);
            let n = 0;
            for (const e of enemiesNear(dim2, pos, 3)) if (dealDamage(e, dmg, p)) n++;
            if (n >= 3 && d.cls === "mago") getRT(p).mp += 2;
          }
        });
        sound(dim2, "mob.evocation_illager.cast_spell", p.location, 0.5, 1.6);
        afterSpell(p);
        return true;
      }
    });
    def({
      id: "luz",
      name: "Luz Restauradora",
      desc: "Cura 4 + 0,4\xD7F\xC9 de voc\xEA e aliados em 6 blocos e remove Veneno/Wither.",
      mp: 30,
      cd: 300,
      cast: (p) => {
        playAct(p, "cast_raise");
        const d = getData(p);
        const dim2 = p.dimension;
        const amt = SKILLS.luz.base * P();
        castCircle(p, COL.sagrado, 3);
        fx(dim2, "fendas:ring", up(p.location, 0.2), { color: COL.sagrado, radius: 6, count: 70, size: 0.25 });
        for (const a of playersNear(dim2, p.location, 6)) {
          heal(a, amt);
          a.removeEffect("poison");
          a.removeEffect("wither");
          fx(dim2, "fendas:column", a.location, { color: COL.sagrado, radius: 0.6, count: 26, speed: 3 });
          const al = { ...a.location };
          system13.runTimeout(() => fx(dim2, "fendas:mote", up(al, 2.2), { color: COL.branco, count: 8, speed: 0.6, size: 0.15 }), 6);
        }
        sound(dim2, "beacon.power", p.location, 0.7, 1.5);
        sound(dim2, "random.orb", p.location, 1, 0.6);
        return true;
      }
    });
    def({
      id: "saraivada",
      name: "Saraivada",
      desc: "5 flechas em leque. Dano por flecha 3 + 0,3\xD7DES.",
      st: 35,
      cd: 200,
      cast: (p) => {
        playAct(p, "volley");
        const d = getData(p);
        const dim2 = p.dimension;
        const dmg = SKILLS.saraivada.base * P();
        const head = p.getHeadLocation();
        const ad = aimDir(p);
        const baseYaw = Math.atan2(-ad.x, ad.z);
        const basePitch = -Math.asin(Math.max(-1, Math.min(1, ad.y)));
        for (const off of [-20, -10, 0, 10, 20]) {
          const yaw = baseYaw + off * Math.PI / 180;
          const pitch = basePitch;
          const dir = { x: -Math.sin(yaw) * Math.cos(pitch), y: -Math.sin(pitch), z: Math.cos(yaw) * Math.cos(pitch) };
          launch({
            dim: dim2,
            pos: add(head, mul(dir, 0.8)),
            vel: mul(dir, 2.2),
            owner: p,
            ttl: 25,
            radius: 0.5,
            particle: "",
            trail: (pos) => {
              fx(dim2, "fendas:mote", pos, { color: COL.vento, size: 0.1, life: 0.3, speed: 0 });
              fx(dim2, "fendas:mote", add(pos, mul(dir, -0.6)), { color: COL.esmeralda, size: 0.06, life: 0.25, speed: 0 });
            },
            hits: "inimigos",
            onHit: (pos, t) => {
              fx(dim2, "fendas:burst", pos, { color: COL.vento, count: 10, speed: 3, size: 0.1 });
              if (t) dealDamage(t, dmg, p);
            }
          });
        }
        fx(dim2, "fendas:feathers", add(head, mul(p.getViewDirection(), 1)), { color: COL.branco, count: 6, speed: 2 });
        sound(dim2, "random.bow", p.location, 1, 1.2);
        sound(dim2, "crossbow.shoot", p.location, 0.8, 1.4);
        return true;
      }
    });
    def({
      id: "passo_sombrio",
      name: "Passo Sombrio",
      desc: "Teleporta para as costas do alvo (at\xE9 12 blocos) e fica invis\xEDvel por 2 s.",
      st: 30,
      cd: 240,
      cast: (p) => {
        const t = eyeRay(p, 12);
        if (!t) {
          msg(p, "\xA77Nenhum alvo \xE0 vista.");
          return false;
        }
        const dim2 = p.dimension;
        const tv = t.getViewDirection();
        const back = norm({ x: tv.x, y: 0, z: tv.z });
        const dest = { x: t.location.x - back.x * 1.4, y: t.location.y, z: t.location.z - back.z * 1.4 };
        fx(dim2, "fendas:smoke", up(p.location, 1), { count: 18, radius: 0.6, size: 0.6 });
        fx(dim2, "fendas:wisp", up(p.location, 0.5), { color: COL.sombra, count: 4 });
        line(dim2, "fendas:mote", up(p.location, 1), up(dest, 1), 0.7, { color: COL.sombra, size: 0.14, life: 0.4, speed: 0 });
        p.teleport(dest, { facingLocation: { ...t.location, y: t.location.y + 1 } });
        p.addEffect("invisibility", 40, { amplifier: 0, showParticles: false });
        fx(dim2, "fendas:smoke", up(dest, 1), { count: 14, radius: 0.4 });
        fx(dim2, "fendas:burst", up(t.location, 1.2), { color: COL.sombra, count: 16, speed: 2 });
        sound(dim2, "mob.endermen.portal", dest, 0.6, 1.4);
        return true;
      }
    });
    def({
      id: "bosque",
      name: "Bosque Vivo",
      desc: "C\xEDrculo de 5 blocos por 8 s: Regenera\xE7\xE3o II para aliados, Lentid\xE3o II para inimigos.",
      mp: 35,
      cd: 360,
      cast: (p) => {
        playAct(p, "slam");
        const dim2 = p.dimension;
        zones.push({ dim: dim2, c: { ...p.location }, r: 5, until: now() + 160, owner: p.id });
        fx(dim2, "fendas:circle", up(p.location, 0.05), { color: COL.natureza, radius: 10, life: 1.4 });
        fx(dim2, "fendas:leaves", up(p.location, 1), { color: COL.natureza, count: 30, radius: 2, speed: 2 });
        sound(dim2, "block.azalea_leaves.place", p.location, 1, 0.8);
        sound(dim2, "mob.allay.idle_holding", p.location, 1, 0.7);
        return true;
      }
    });
    def({
      id: "palma",
      name: "Palma Trovejante",
      desc: "Soco que arremessa o alvo e quebra a postura dele. Dano 6 + 0,4\xD7DES.",
      st: 30,
      cd: 160,
      cast: (p) => {
        const t = eyeRay(p, 4.5);
        if (!t) {
          msg(p, "\xA77Chegue mais perto do alvo.");
          return false;
        }
        playAct(p, "palm");
        const d = getData(p);
        const dim2 = p.dimension;
        dealDamage(t, SKILLS.palma.base * P(), p);
        const dir = norm(sub(t.location, p.location));
        try {
          t.applyKnockback({ x: dir.x * 2.2, z: dir.z * 2.2 }, 0.45);
        } catch {
        }
        addPostureExt(t, 9999);
        const hit = up(t.location, 1);
        fx(dim2, "fendas:orb", hit, { color: COL.sagrado, size: 1.4, life: 0.1 });
        fx(dim2, "fendas:ring", hit, { color: COL.vento, radius: 2.2, count: 30 });
        fx(dim2, "fendas:burst", hit, { color: COL.sagrado, count: 24, speed: 5 });
        fx(dim2, "fendas:bolt", hit, { color: COL.raio, count: 4 });
        sound(dim2, "random.explode", t.location, 0.35, 1.9);
        sound(dim2, "mob.irongolem.hit", t.location, 1, 0.8);
        return true;
      }
    });
    def({
      id: "maldicao",
      name: "Maldi\xE7\xE3o Definhante",
      desc: "Amaldi\xE7oa o alvo por 8 s: Wither, +15% de dano recebido do grupo e explode em sombras ao morrer.",
      mp: 25,
      cd: 120,
      cast: (p) => {
        const t = eyeRay(p, 16);
        if (!t) {
          msg(p, "\xA77Nenhum alvo \xE0 vista.");
          return false;
        }
        playAct(p, "cast_forward");
        const dim2 = p.dimension;
        const m = getMarks(t);
        m.cursedUntil = now() + 160;
        m.cursedBy = p.id;
        t.addEffect("wither", 160, { amplifier: 0 });
        line(dim2, "fendas:mote", p.getHeadLocation(), up(t.location, 1), 0.6, { color: COL.maldicao, size: 0.1, life: 0.5, speed: 0.1 });
        fx(dim2, "fendas:wisp", up(t.location, 1), { color: COL.maldicao, count: 6, radius: 0.6 });
        fx(dim2, "fendas:runes", up(t.location, 0.2), { color: COL.sombra, radius: 1, count: 6 });
        sound(dim2, "mob.wither.ambient", t.location, 0.4, 1.5);
        afterSpell(p);
        return true;
      }
    });
    def({
      id: "lanca_raios",
      name: "Lan\xE7a de Raios",
      desc: "Raio instant\xE2neo em linha (16 blocos) que atravessa alvos. Dano 5 + 0,6\xD7INT.",
      mp: 25,
      cd: 40,
      cast: (p) => {
        playAct(p, "cast_forward");
        const d = getData(p);
        const dim2 = p.dimension;
        const { mult, crit } = overchargeMult(p);
        const color = crit ? COL.sobrecarga : COL.raio;
        const dmg = SKILLS.lanca_raios.base * P() * mult;
        const head = p.getHeadLocation();
        const dir = aimDir(p);
        const reach = rayReach(p, head, dir, 16);
        for (const e of enemiesAlong(dim2, head, dir, reach, 1.2)) {
          dealDamage(e, dmg, p);
          fx(dim2, "fendas:burst", up(e.location, 1), { color, count: 18, speed: 4 });
        }
        const start2 = add(head, mul(dir, 0.8));
        const end = add(head, mul(dir, reach));
        for (let s = 0.8; s < reach; s += 0.9) {
          const at = add(head, mul(dir, s + 0.45));
          fx(dim2, "fendas:streak", at, { color: [1, 1, 1, 1], dir, radius: 1.3, size: crit ? 0.16 : 0.11, life: 0.28 });
          fx(dim2, "fendas:streak", at, { color: [color[0], color[1], color[2], 0.7], dir, radius: 1.4, size: crit ? 0.6 : 0.42, life: 0.36 });
        }
        let prev = start2;
        for (let s = 1.5; s < reach; s += 1.1) {
          const jitter = { x: (Math.random() - 0.5) * 0.7, y: (Math.random() - 0.5) * 0.7, z: (Math.random() - 0.5) * 0.7 };
          const cur = add(add(head, mul(dir, s)), jitter);
          const seg = sub(cur, prev);
          const sl = Math.hypot(seg.x, seg.y, seg.z) || 1;
          fx(dim2, "fendas:streak", add(prev, mul(seg, 0.5)), { color, dir: mul(seg, 1 / sl), radius: sl, size: 0.09, life: 0.2 });
          if (Math.random() < 0.35) {
            const bd = norm(add(dir, { x: (Math.random() - 0.5) * 1.6, y: (Math.random() - 0.3) * 1.4, z: (Math.random() - 0.5) * 1.6 }));
            fx(dim2, "fendas:streak", add(cur, mul(bd, 0.5)), { color, dir: bd, radius: 1, size: 0.06, life: 0.18 });
          }
          if (Math.random() < 0.5) fx(dim2, "fendas:bolt", cur, { color, count: 1, size: 0.3 });
          prev = cur;
        }
        fx(dim2, "fendas:glow", start2, { color: [color[0], color[1], color[2], 0.8], size: 1.4, life: 0.18 });
        fx(dim2, "fendas:glow", end, { color: [1, 1, 1, 0.9], size: 1.2, life: 0.1 });
        for (let s = 1.5; s < reach; s += 3) flash2(dim2, add(head, mul(dir, s)), 15, 4);
        flash2(dim2, end, 15, 6);
        fx(dim2, "fendas:glow", end, { color: [color[0], color[1], color[2], 0.7], size: 2.4, life: 0.25 });
        fx(dim2, "fendas:burst", end, { color, count: 26, speed: 6, size: 0.1 });
        fx(dim2, "fendas:ring", end, { color, radius: 2, count: 24 });
        sound(dim2, "ambient.weather.lightning.impact", p.location, 0.3, crit ? 0.8 : 1.6);
        afterSpell(p);
        return true;
      }
    });
    def({
      id: "segundo_folego",
      name: "Segundo F\xF4lego",
      desc: "Recupera 60% da stamina e 6 de vida na hora.",
      cd: 1800,
      racial: true,
      cast: (p) => {
        const r = getRT(p);
        const ms = maxSt(getData(p));
        r.st = Math.min(ms, r.st + ms * 0.6);
        r.exhaustedUntil = 0;
        heal(p, 6);
        fx(p.dimension, "fendas:column", p.location, { color: COL.sagrado, radius: 0.5, count: 18, speed: 2 });
        fx(p.dimension, "fendas:ring", up(p.location, 0.2), { color: COL.fogo, radius: 2, count: 24 });
        sound(p.dimension, "random.drink", p.location, 1, 0.8);
        return true;
      }
    });
    def({
      id: "passo_veu",
      name: "Passo do V\xE9u",
      desc: "Teletransporte de at\xE9 8 blocos para onde olha, atravessando e ferindo inimigos no caminho (4 + 0,3\xD7DES).",
      st: 20,
      cd: 360,
      racial: true,
      cast: (p) => {
        const dim2 = p.dimension;
        const head = p.getHeadLocation();
        const dir = aimDir(p);
        const flat = norm({ x: dir.x, y: 0, z: dir.z });
        let dist2 = 8;
        try {
          const b = dim2.getBlockFromRay(head, flat, { maxDistance: 8, includePassableBlocks: false });
          if (b) dist2 = Math.max(0, Math.hypot(b.block.x + 0.5 - head.x, b.block.z + 0.5 - head.z) - 1.2);
        } catch {
        }
        const from = { ...p.location };
        const to = { x: from.x + flat.x * dist2, y: from.y + 0.1, z: from.z + flat.z * dist2 };
        const dmg = 4 + 0.3 * total(getData(p), "des");
        for (const e of enemiesNear(dim2, { x: (from.x + to.x) / 2, y: from.y, z: (from.z + to.z) / 2 }, dist2 / 2 + 1.5)) {
          const rel = sub(e.location, from);
          const along = rel.x * flat.x + rel.z * flat.z;
          const perp = Math.abs(rel.x * flat.z - rel.z * flat.x);
          if (along > 0 && along < dist2 + 1 && perp < 1.5) {
            dealDamage(e, dmg, p);
            fx(dim2, "fendas:burst", up(e.location, 1), { color: COL.sombra, count: 14, speed: 3 });
          }
        }
        line(dim2, "fendas:smoke", up(from, 1), up(to, 1), 1, { count: 3, radius: 0.2, size: 0.4 });
        line(dim2, "fendas:mote", up(from, 1), up(to, 1), 0.4, { color: COL.sombra, size: 0.14, life: 0.5, speed: 0 });
        p.teleport(to, { keepVelocity: false });
        getRT(p).dodgeUntil = now() + 6;
        fx(dim2, "fendas:wisp", up(to, 0.5), { color: COL.sombra, count: 5 });
        sound(dim2, "mob.endermen.portal", to, 0.6, 0.7);
        return true;
      }
    });
    def({
      id: "forma_bestial",
      name: "Forma Bestial",
      desc: "12 s de For\xE7a I, Velocidade II e Salto II; golpes leves custam metade. Habilidades de classe bloqueadas durante a forma.",
      cd: 1200,
      racial: true,
      cast: (p) => {
        const r = getRT(p);
        r.beastUntil = now() + 240;
        p.addEffect("strength", 240, { amplifier: 0 });
        p.addEffect("speed", 240, { amplifier: 1 });
        p.addEffect("jump_boost", 240, { amplifier: 1 });
        playAct(p, "roar");
        fx(p.dimension, "fendas:spiral", p.location, { color: COL.natureza, radius: 1.2, count: 50, speed: 2.5 });
        fx(p.dimension, "fendas:burst", up(p.location, 1), { color: COL.fogo, count: 30, speed: 3 });
        fx(p.dimension, "fendas:leaves", up(p.location, 1), { color: COL.natureza, count: 16, speed: 2 });
        sound(p.dimension, "mob.wolf.growl", p.location, 1, 0.6);
        sound(p.dimension, "mob.ravager.roar", p.location, 0.4, 1.6);
        return true;
      }
    });
    def({
      id: "encanto_feerico",
      name: "Encanto Fe\xE9rico",
      desc: "Inimigos em 6 blocos ficam enfeiti\xE7ados (lentos e fracos, 5 s); aliados ganham Regenera\xE7\xE3o I.",
      mp: 25,
      cd: 800,
      racial: true,
      cast: (p) => {
        playAct(p, "cast_raise");
        const dim2 = p.dimension;
        for (const e of enemiesNear(dim2, p.location, 6)) {
          e.addEffect("slowness", 100, { amplifier: 2 });
          e.addEffect("weakness", 100, { amplifier: 1 });
          fx(dim2, "fendas:petals", up(e.location, 2), { color: COL.feerico, count: 8, speed: 0.8, radius: 0.3 });
          fx(dim2, "fendas:mote", up(e.location, 2.2), { color: COL.feerico, count: 6, speed: 0.5 });
        }
        for (const a of playersNear(dim2, p.location, 6)) a.addEffect("regeneration", 100, { amplifier: 0 });
        fx(dim2, "fendas:circle", up(p.location, 0.05), { color: COL.feerico, radius: 12, life: 1.2 });
        fx(dim2, "fendas:petals", up(p.location, 1.5), { color: COL.feerico, count: 40, radius: 3, speed: 2 });
        fx(dim2, "fendas:spiral", p.location, { color: COL.feerico, radius: 2, count: 40 });
        sound(dim2, "mob.allay.item_thrown", p.location, 1, 1.3);
        sound(dim2, "random.orb", p.location, 0.6, 1.8);
        return true;
      }
    });
    def({
      id: "lufada",
      name: "Lufada",
      desc: "Impulso para cima e para frente que empurra inimigos pr\xF3ximos \u2014 salva de quedas no vazio.",
      st: 20,
      cd: 280,
      racial: true,
      cast: (p) => {
        const dim2 = p.dimension;
        const dir = p.getViewDirection();
        const flat = norm({ x: dir.x, y: 0, z: dir.z });
        try {
          p.applyKnockback({ x: flat.x * 1.6, z: flat.z * 1.6 }, 1);
        } catch {
        }
        p.addEffect("slow_falling", 50, { amplifier: 0, showParticles: false });
        for (const e of enemiesNear(dim2, p.location, 4)) {
          const dd = norm(sub(e.location, p.location));
          try {
            e.applyKnockback({ x: dd.x * 1.6, z: dd.z * 1.6 }, 0.5);
          } catch {
          }
        }
        fx(dim2, "fendas:spiral", p.location, { color: COL.vento, radius: 1.5, count: 60, speed: 4 });
        fx(dim2, "fendas:ring", up(p.location, 0.2), { color: COL.vento, radius: 4, count: 40 });
        fx(dim2, "fendas:feathers", up(p.location, 1), { color: COL.branco, count: 12, speed: 2.5 });
        sound(dim2, "mob.breeze.wind_burst", p.location, 1, 1.2);
        return true;
      }
    });
    def({
      id: "nucleo",
      name: "N\xFAcleo Sobrecarregado",
      desc: "6 s de Resist\xEAncia II e um pulso que empurra e fere todos ao redor (raio 4, dano 4 + 0,3\xD7FOR).",
      st: 30,
      cd: 900,
      racial: true,
      cast: (p) => {
        playAct(p, "slam");
        const dim2 = p.dimension;
        p.addEffect("resistance", 120, { amplifier: 1 });
        const dmg = 4 + 0.3 * total(getData(p), "for");
        for (const e of enemiesNear(dim2, p.location, 4)) {
          dealDamage(e, dmg, p);
          const dd = norm(sub(e.location, p.location));
          try {
            e.applyKnockback({ x: dd.x * 1.8, z: dd.z * 1.8 }, 0.45);
          } catch {
          }
        }
        fx(dim2, "fendas:orb", up(p.location, 1.1), { color: COL.cobre, size: 2.2, life: 0.15 });
        fx(dim2, "fendas:shards", up(p.location, 1), { color: COL.cobre, count: 30, speed: 6, radius: 0.5 });
        fx(dim2, "fendas:ring", up(p.location, 0.3), { color: COL.cobre, radius: 4, count: 50, size: 0.3 });
        sound(dim2, "random.anvil_land", p.location, 0.6, 0.6);
        sound(dim2, "mob.irongolem.repair", p.location, 1, 0.8);
        return true;
      }
    });
    def({
      id: "giro_lamina",
      name: "Giro da L\xE2mina",
      desc: "Gira a arma em volta de si: atinge todos a 3,5 blocos, empurra e abala a postura. Dano 6 \xD7 arma.",
      st: 30,
      cd: 160,
      cast: (p) => {
        playAct(p, "s_heavy");
        const dim2 = p.dimension;
        const dmg = SKILLS.giro_lamina.base * P();
        system13.runTimeout(() => {
          if (!p.isValid) return;
          const c = p.location;
          for (let k = 0; k < 28; k++) {
            const a = k / 28 * Math.PI * 2;
            const pt = { x: c.x + Math.cos(a) * 2.3, y: c.y + 1.05, z: c.z + Math.sin(a) * 2.3 };
            system13.runTimeout(() => {
              fx(dim2, "fendas:streak", pt, { color: COL.branco, dir: { x: -Math.sin(a), y: 0, z: Math.cos(a) }, radius: 0.9, size: 0.2, life: 0.32 });
              fx(dim2, "fendas:streak", pt, { color: [0.7, 0.85, 1, 0.6], dir: { x: -Math.sin(a), y: 0, z: Math.cos(a) }, radius: 1.1, size: 0.5, life: 0.25 });
            }, Math.floor(k / 7));
          }
          for (const e of enemiesNear(dim2, c, 3.5)) {
            dealDamage(e, dmg, p);
            addPostureExt(e, 14);
            const dd = norm(sub(e.location, c));
            try {
              e.applyKnockback({ x: dd.x * 1.1, z: dd.z * 1.1 }, 0.3);
            } catch {
            }
            fx(dim2, "fendas:burst", up(e.location, 1), { color: COL.branco, count: 10, speed: 4, size: 0.08 });
          }
          fx(dim2, "fendas:ring", up(c, 0.2), { color: COL.vento, radius: 3.5, count: 40 });
          flash2(dim2, up(c, 1), 11, 3);
          sound(dim2, "item.trident.throw", c, 1, 0.7);
          sound(dim2, "mob.breeze.wind_burst", c, 0.6, 1.4);
        }, 5);
        return true;
      }
    });
    def({
      id: "investida",
      name: "Investida Brutal",
      desc: "Avan\xE7a ~6 blocos (rumo ao alvo travado) atropelando inimigos no caminho. Dano 7 \xD7 arma e quebra de postura.",
      st: 28,
      cd: 140,
      cast: (p) => {
        const dim2 = p.dimension;
        const d = aimDir(p);
        const flat = norm({ x: d.x, y: 0, z: d.z });
        const dmg = SKILLS.investida.base * P();
        playAct(p, "dash");
        try {
          p.clearVelocity();
          p.applyImpulse({ x: flat.x * 2.2, y: 0.1, z: flat.z * 2.2 });
        } catch {
        }
        speedTrail(p, COL.sangue, 8, true);
        const hit = /* @__PURE__ */ new Set();
        for (const k of [2, 4, 6, 8])
          system13.runTimeout(() => {
            if (!p.isValid) return;
            for (const e of enemiesNear(dim2, p.location, 2.2)) {
              if (hit.has(e.id)) continue;
              hit.add(e.id);
              dealDamage(e, dmg, p);
              addPostureExt(e, 22);
              try {
                e.applyKnockback({ x: flat.x * 1.6, z: flat.z * 1.6 }, 0.45);
              } catch {
              }
              fx(dim2, "fendas:burst", up(e.location, 1), { color: COL.sangue, count: 16, speed: 5, size: 0.1 });
              flash2(dim2, up(e.location, 1), 12, 3);
              sound(dim2, "random.anvil_land", e.location, 0.3, 1.6);
            }
          }, k);
        sound(dim2, "mob.ravager.roar", p.location, 0.4, 1.4);
        return true;
      }
    });
    def({
      id: "pisotao",
      name: "Pisot\xE3o",
      desc: "Golpe no ch\xE3o que gera uma onda de choque de 5 blocos: dano 8 \xD7 arma, lentid\xE3o e muita postura.",
      st: 38,
      cd: 260,
      cast: (p) => {
        playAct(p, "slam");
        const dim2 = p.dimension;
        const dmg = SKILLS.pisotao.base * P();
        system13.runTimeout(() => {
          if (!p.isValid) return;
          const c = p.location;
          for (const r of [1.5, 3, 4.5]) system13.runTimeout(() => fx(dim2, "fendas:ring", up(c, 0.15), { color: COL.cobre, radius: r, count: 30, size: 0.3 }), Math.round(r));
          fx(dim2, "fendas:shards", up(c, 0.4), { color: [0.55, 0.45, 0.35, 1], count: 30, speed: 6, radius: 0.6 });
          fx(dim2, "fendas:smoke", up(c, 0.3), { color: [0.55, 0.5, 0.45, 0.6], count: 14, radius: 1.2, size: 0.6, speed: 1.4 });
          flash2(dim2, up(c, 1), 13, 4);
          for (const e of enemiesNear(dim2, c, 5)) {
            const f = 1 - Math.min(0.5, Math.hypot(e.location.x - c.x, e.location.z - c.z) / 10);
            dealDamage(e, dmg * f, p);
            addPostureExt(e, 30);
            e.addEffect("slowness", 60, { amplifier: 2, showParticles: false });
            try {
              e.applyKnockback({ x: 0, z: 0 }, 0.5);
            } catch {
            }
          }
          sound(dim2, "mace.heavy_smash_ground", c, 1, 0.8);
          sound(dim2, "random.explode", c, 0.4, 1.4);
        }, 7);
        return true;
      }
    });
    def({
      id: "chuva_flechas",
      name: "Chuva de Flechas",
      desc: "Dispara para o c\xE9u e faz chover flechas de luz numa \xE1rea de 3 blocos por 1,5 s. Dano 3 \xD7 arco por flecha.",
      st: 40,
      cd: 360,
      cast: (p) => {
        playAct(p, "volley");
        const dim2 = p.dimension;
        const c = targetPoint(p, 28);
        const dmg = SKILLS.chuva_flechas.base * P();
        telegraph(dim2, c, 3, COL.vento, 12);
        line(dim2, "fendas:mote", up(p.getHeadLocation(), 0.3), { ...p.location, y: p.location.y + 9 }, 0.6, { color: COL.vento, size: 0.08, life: 0.4, speed: 0 });
        sound(dim2, "random.bow", p.location, 1, 0.6);
        for (let k = 0; k < 30; k += 2)
          system13.runTimeout(() => {
            for (let j = 0; j < 2; j++) {
              const a = Math.random() * Math.PI * 2;
              const r = Math.sqrt(Math.random()) * 3;
              const start2 = { x: c.x + Math.cos(a) * r - 1, y: c.y + 11, z: c.z + Math.sin(a) * r - 1 };
              launch({
                dim: dim2,
                pos: start2,
                vel: { x: 0.1, y: -1.1, z: 0.1 },
                owner: p,
                ttl: 20,
                radius: 0.6,
                particle: "",
                trail: (pos) => fx(dim2, "fendas:streak", pos, { color: [0.85, 1, 0.9, 1], dir: { x: 0.09, y: -1, z: 0.09 }, radius: 0.9, size: 0.06, life: 0.12 }),
                hits: "inimigos",
                onHit: (pos, t) => {
                  if (t) dealDamage(t, dmg, p);
                  fx(dim2, "fendas:burst", pos, { color: COL.vento, count: 4, speed: 2.5, size: 0.06 });
                }
              });
            }
          }, 12 + k);
        return true;
      }
    });
    def({
      id: "lanca_gelo",
      name: "Lan\xE7a de Gelo",
      desc: "Proj\xE9til r\xE1pido que atravessa inimigos e os deixa lentos. Dano 9 \xD7 pot\xEAncia.",
      mp: 22,
      cd: 50,
      cast: (p) => {
        playAct(p, "cast_forward");
        const dim2 = p.dimension;
        const head = p.getHeadLocation();
        const dir = aimDir(p);
        const { mult } = overchargeMult(p);
        const dmg = SKILLS.lanca_gelo.base * P() * mult;
        launch({
          dim: dim2,
          pos: add(head, mul(dir, 0.9)),
          vel: mul(dir, 1.6),
          owner: p,
          ttl: 30,
          radius: 0.55,
          particle: "",
          pierce: true,
          trail: (pos, age) => {
            fx(dim2, "fendas:streak", pos, { color: [0.85, 0.97, 1, 1], dir, radius: 1.4, size: 0.14, life: 0.18 });
            fx(dim2, "fendas:streak", pos, { color: [0.5, 0.8, 1, 0.6], dir, radius: 1.6, size: 0.42, life: 0.22 });
            if (age % 2 === 0) fx(dim2, "fendas:mist", pos, { color: [0.75, 0.92, 1, 0.35], size: 0.35, speed: 0.2, life: 0.7 });
            if (age % 3 === 0) fx(dim2, "fendas:flakes", pos, { color: COL.gelo, count: 1, size: 0.1, speed: 0.3 });
            lightAt(dim2, pos, 8, 2);
          },
          hits: "inimigos",
          onHit: (pos, t) => {
            fx(dim2, "fendas:shards", pos, { color: COL.gelo, count: 14, speed: 4, radius: 0.3 });
            fx(dim2, "fendas:mist", pos, { color: [0.75, 0.92, 1, 0.5], size: 0.7, speed: 0.5, life: 1 });
            if (t) {
              dealDamage(t, dmg, p);
              t.addEffect("slowness", 60, { amplifier: 1, showParticles: false });
            }
            sound(dim2, "random.glass", pos, 0.5, 1.6);
          }
        });
        sound(dim2, "mob.player.hurt_freeze", p.location, 0.6, 1.6);
        afterSpell(p);
        return true;
      }
    });
    def({
      id: "teleporte",
      name: "Passo Arcano",
      desc: "Teleporte curto de at\xE9 8 blocos (rumo ao alvo travado ou para onde olha).",
      mp: 18,
      cd: 120,
      cast: (p) => {
        const dim2 = p.dimension;
        const head = p.getHeadLocation();
        const dir = aimDir(p);
        const flat = norm({ x: dir.x, y: 0, z: dir.z });
        const dist2 = Math.max(0, rayReach(p, head, flat, 8) - 1);
        if (dist2 < 1) return false;
        const from = { ...p.location };
        const to = { x: from.x + flat.x * dist2, y: from.y + 0.05, z: from.z + flat.z * dist2 };
        fx(dim2, "fendas:converge", up(from, 1), { color: COL.arcano, radius: 1.2, life: 0.2, count: 50 });
        fx(dim2, "fendas:sigil", up(from, 1), { color: COL.arcano, dir: flat, radius: 1.6, life: 0.4 });
        line(dim2, "fendas:twinkle", up(from, 1), up(to, 1), 0.6, { color: COL.arcanoClaro, size: 0.15, life: 0.35 });
        p.teleport(to, { keepVelocity: false });
        fx(dim2, "fendas:burst", up(to, 1), { color: COL.arcano, count: 20, speed: 3, size: 0.08 });
        fx(dim2, "fendas:glow", up(to, 1), { color: [0.55, 0.45, 1, 0.6], size: 2, life: 0.2 });
        flash2(dim2, up(to, 1), 12, 3);
        sound(dim2, "mob.endermen.portal", to, 0.6, 1.3);
        afterSpell(p);
        return true;
      }
    });
    def({
      id: "meteoro",
      name: "Meteoro",
      desc: "Invoca um meteoro sobre o alvo: 1,5 s de aviso e explos\xE3o de 4 blocos que incendeia. Dano 18 \xD7 pot\xEAncia.",
      mp: 60,
      cd: 600,
      cast: (p) => {
        playAct(p, "cast_raise");
        const dim2 = p.dimension;
        const c = targetPoint(p, 30);
        const { mult } = overchargeMult(p);
        const dmg = SKILLS.meteoro.base * P() * mult;
        telegraph(dim2, c, 4, COL.fogo, 30);
        const start2 = { x: c.x - 7, y: c.y + 20, z: c.z - 7 };
        const steps = 30;
        for (let k = 0; k <= steps; k++)
          system13.runTimeout(() => {
            const f = k / steps;
            const pos = { x: start2.x + (c.x - start2.x) * f, y: start2.y + (c.y + 0.5 - start2.y) * f, z: start2.z + (c.z - start2.z) * f };
            const dv = norm(sub(c, start2));
            fx(dim2, "fendas:glow", pos, { color: [1, 0.55, 0.15, 0.8], size: 2.2, life: 0.1 });
            fx(dim2, "fendas:orb", pos, { color: [1, 0.85, 0.5, 1], size: 1, life: 0.1 });
            fx(dim2, "fendas:flame", pos, { color: [1, 0.45, 0.1, 1], size: 0.9, life: 0.5, speed: 0.6, radius: 0.4 });
            fx(dim2, "fendas:streak", sub(pos, mul(dv, 1.2)), { color: [1, 0.5, 0.15, 0.8], dir: dv, radius: 3, size: 0.6, life: 0.2 });
            if (k % 2 === 0) fx(dim2, "fendas:smoke", pos, { color: [0.2, 0.15, 0.12, 0.7], count: 2, size: 0.7, radius: 0.3 });
            lightAt(dim2, pos, 14, 2);
          }, k);
        system13.runTimeout(() => {
          fx(dim2, "fendas:glow", up(c, 1), { color: [1, 1, 1, 1], size: 5, life: 0.12 });
          fx(dim2, "fendas:glow", up(c, 1), { color: [1, 0.5, 0.1, 0.8], size: 9, life: 0.35 });
          fx(dim2, "fendas:burst", up(c, 1), { color: COL.fogo, count: 60, speed: 9, size: 0.14 });
          fx(dim2, "fendas:ring", up(c, 0.2), { color: COL.fogo, radius: 5, count: 70, size: 0.35 });
          fx(dim2, "fendas:embers", up(c, 0.5), { count: 40, radius: 2 });
          for (let j = 0; j < 10; j++) fx(dim2, "fendas:flame", { x: c.x + (Math.random() - 0.5) * 6, y: c.y + 0.2, z: c.z + (Math.random() - 0.5) * 6 }, { color: [1, 0.45, 0.1, 1], size: 0.8, life: 0.8, speed: 0.8 });
          fx(dim2, "fendas:smoke", up(c, 1), { color: [0.25, 0.2, 0.18, 0.8], count: 20, radius: 2, size: 1.2, speed: 1.5 });
          for (let k = 0; k < 4; k++) system13.runTimeout(() => flash2(dim2, up(c, 1.5), k % 2 ? 8 : 15, 3), k * 3);
          for (const e of enemiesNear(dim2, c, 4.5)) {
            const f = 1 - Math.min(0.6, Math.hypot(e.location.x - c.x, e.location.z - c.z) / 8);
            dealDamage(e, dmg * f, p);
            try {
              e.setOnFire(4, true);
              const dd = norm(sub(e.location, c));
              e.applyKnockback({ x: dd.x * 1.4, z: dd.z * 1.4 }, 0.6);
            } catch {
            }
          }
          sound(dim2, "random.explode", c, 1.2, 0.7);
          sound(dim2, "mob.blaze.shoot", c, 1, 0.5);
        }, steps);
        sound(dim2, "mob.ghast.fireball", p.location, 0.8, 0.6);
        afterSpell(p);
        return true;
      }
    });
    def({
      id: "julgamento",
      name: "Julgamento",
      desc: "Uma coluna de luz desce sobre o alvo ap\xF3s 0,6 s. Dano 11 \xD7 pot\xEAncia (+50% contra mortos-vivos).",
      mp: 30,
      cd: 160,
      cast: (p) => {
        playAct(p, "cast_raise");
        const dim2 = p.dimension;
        const t = eyeRay(p, 22);
        const c = t ? { ...t.location } : targetPoint(p, 22);
        const dmg = SKILLS.julgamento.base * P();
        fx(dim2, "fendas:circle", up(c, 0.06), { color: COL.sagrado, radius: 3.2, life: 0.9 });
        telegraph(dim2, c, 1.5, COL.sagrado, 12);
        system13.runTimeout(() => {
          for (let y = 0; y < 14; y += 0.8) {
            fx(dim2, "fendas:streak", { x: c.x, y: c.y + y, z: c.z }, { color: [1, 1, 0.9, 1], dir: { x: 0, y: -1, z: 0 }, radius: 1.2, size: 0.35, life: 0.35 });
            fx(dim2, "fendas:streak", { x: c.x, y: c.y + y, z: c.z }, { color: [1, 0.85, 0.35, 0.6], dir: { x: 0, y: -1, z: 0 }, radius: 1.4, size: 1.3, life: 0.45 });
          }
          fx(dim2, "fendas:column", c, { color: COL.sagrado, radius: 1.2, count: 40, speed: 4 });
          fx(dim2, "fendas:glow", up(c, 1), { color: [1, 1, 1, 1], size: 3, life: 0.12 });
          fx(dim2, "fendas:ring", up(c, 0.2), { color: COL.sagrado, radius: 2.5, count: 36 });
          fx(dim2, "fendas:twinkle", up(c, 1), { color: [1, 0.95, 0.7, 1], size: 0.3, life: 0.6, radius: 1.2 });
          flash2(dim2, up(c, 1), 15, 6);
          for (const e of enemiesNear(dim2, c, 2)) {
            let dm = dmg;
            try {
              if (e.matches({ families: ["undead"] })) dm *= 1.5;
            } catch {
            }
            dealDamage(e, dm, p);
          }
          sound(dim2, "ambient.weather.thunder", c, 0.4, 1.8);
          sound(dim2, "random.orb", c, 1, 0.6);
        }, 12);
        return true;
      }
    });
    def({
      id: "escudo_fe",
      name: "Escudo de F\xE9",
      desc: "Voc\xEA e aliados a 8 blocos ganham Absor\xE7\xE3o II (15 s) e Resist\xEAncia I (6 s).",
      mp: 35,
      cd: 500,
      cast: (p) => {
        playAct(p, "cast_raise");
        const dim2 = p.dimension;
        for (const a of playersNear(dim2, p.location, 8)) {
          a.addEffect("absorption", 300, { amplifier: 1, showParticles: false });
          a.addEffect("resistance", 120, { amplifier: 0, showParticles: false });
          fx(dim2, "fendas:column", a.location, { color: COL.sagrado, radius: 0.7, count: 20, speed: 2.5 });
          for (let k = 0; k < 16; k++) {
            const ang = k / 16 * Math.PI * 2;
            fx(dim2, "fendas:twinkle", { x: a.location.x + Math.cos(ang) * 0.9, y: a.location.y + 0.2 + k % 4 * 0.5, z: a.location.z + Math.sin(ang) * 0.9 }, { color: [1, 0.9, 0.5, 1], size: 0.22, life: 0.8 });
          }
          fx(dim2, "fendas:glow", up(a.location, 1), { color: [1, 0.85, 0.4, 0.5], size: 2.4, life: 0.4 });
        }
        fx(dim2, "fendas:ring", up(p.location, 0.2), { color: COL.sagrado, radius: 8, count: 60 });
        flash2(dim2, up(p.location, 1.5), 13, 5);
        sound(dim2, "beacon.power", p.location, 1, 1.4);
        return true;
      }
    });
    def({
      id: "dreno",
      name: "Dreno de Alma",
      desc: "Feixe por 1 s que tira vida do alvo (at\xE9 12 blocos) e devolve metade para voc\xEA. 5 \xD7 2 \xD7 pot\xEAncia.",
      mp: 20,
      cd: 100,
      cast: (p) => {
        const t = eyeRay(p, 12);
        if (!t) {
          msg(p, "\xA77Nenhum alvo \xE0 vista.");
          return false;
        }
        playAct(p, "cast_forward");
        const dim2 = p.dimension;
        const dmg = SKILLS.dreno.base * P();
        for (let k = 0; k < 5; k++)
          system13.runTimeout(() => {
            if (!p.isValid || !alive(t)) return;
            const from = up(t.location, 1);
            const to = add(p.getHeadLocation(), { x: 0, y: -0.4, z: 0 });
            const seg = sub(to, from);
            const L = Math.hypot(seg.x, seg.y, seg.z) || 1;
            const dv = mul(seg, 1 / L);
            for (let s = 0.5; s < L; s += 0.9) {
              const w = Math.sin(s * 2 + k) * 0.15;
              fx(dim2, "fendas:streak", add(add(from, mul(dv, s)), { x: 0, y: w, z: 0 }), { color: [0.9, 0.15, 0.3, 1], dir: dv, radius: 1, size: 0.12, life: 0.22 });
            }
            fx(dim2, "fendas:wisp", from, { color: [0.85, 0.2, 0.35, 1], count: 2, size: 0.2, radius: 0.3 });
            fx(dim2, "fendas:glow", to, { color: [0.9, 0.2, 0.35, 0.6], size: 0.8, life: 0.15 });
            if (dealDamage(t, dmg, p)) heal(p, dmg * 0.5);
            sound(dim2, "mob.vex.hurt", t.location, 0.3, 0.6);
          }, k * 4);
        afterSpell(p);
        return true;
      }
    });
    def({
      id: "tempestade",
      name: "Tempestade",
      desc: "Por 3 s, 10 raios caem numa \xE1rea de 4 blocos em volta do alvo. Dano 5 \xD7 pot\xEAncia por raio.",
      mp: 55,
      cd: 500,
      cast: (p) => {
        playAct(p, "cast_raise");
        const dim2 = p.dimension;
        const c = targetPoint(p, 26);
        const { mult } = overchargeMult(p);
        const dmg = SKILLS.tempestade.base * P() * mult;
        fx(dim2, "fendas:circle", up(c, 0.06), { color: COL.raio, radius: 8, life: 3.2 });
        fx(dim2, "fendas:smoke", { ...c, y: c.y + 12 }, { color: [0.2, 0.22, 0.3, 0.8], count: 30, radius: 4, size: 2, speed: 0.4 });
        for (let k = 0; k < 10; k++)
          system13.runTimeout(() => {
            const a = Math.random() * Math.PI * 2;
            const r = Math.sqrt(Math.random()) * 4;
            const at = { x: c.x + Math.cos(a) * r, y: c.y, z: c.z + Math.sin(a) * r };
            let prev = { ...at, y: at.y + 13 };
            for (let y = 12; y >= 0; y -= 1.3) {
              const cur = { x: at.x + (Math.random() - 0.5) * 0.8, y: at.y + y, z: at.z + (Math.random() - 0.5) * 0.8 };
              const seg = sub(cur, prev);
              const sl = Math.hypot(seg.x, seg.y, seg.z) || 1;
              fx(dim2, "fendas:streak", add(prev, mul(seg, 0.5)), { color: [0.9, 0.97, 1, 1], dir: mul(seg, 1 / sl), radius: sl, size: 0.12, life: 0.2 });
              fx(dim2, "fendas:streak", add(prev, mul(seg, 0.5)), { color: [0.45, 0.8, 1, 0.6], dir: mul(seg, 1 / sl), radius: sl, size: 0.45, life: 0.25 });
              prev = cur;
            }
            fx(dim2, "fendas:burst", up(at, 0.3), { color: COL.raio, count: 16, speed: 5, size: 0.08 });
            fx(dim2, "fendas:ring", up(at, 0.1), { color: COL.raio, radius: 1.5, count: 16 });
            flash2(dim2, up(at, 1), 15, 3);
            for (const e of enemiesNear(dim2, at, 1.6)) dealDamage(e, dmg, p);
            sound(dim2, "ambient.weather.lightning.impact", at, 0.4, 1.3);
          }, 6 + k * 6);
        afterSpell(p);
        return true;
      }
    });
    def({
      id: "explosao_arcana",
      name: "Explos\xE3o Arcana",
      desc: "Concentra energia por 0,4 s e explode em volta de voc\xEA (5 blocos), empurrando. Dano 10 \xD7 pot\xEAncia.",
      mp: 40,
      cd: 240,
      cast: (p) => {
        const dim2 = p.dimension;
        const { mult } = overchargeMult(p);
        const dmg = SKILLS.explosao_arcana.base * P() * mult;
        fx(dim2, "fendas:converge", up(p.location, 1), { color: COL.arcano, radius: 4, life: 0.4, count: 90, size: 0.09 });
        fx(dim2, "fendas:circle", up(p.location, 0.06), { color: COL.arcano, radius: 6, life: 0.8 });
        system13.runTimeout(() => {
          if (!p.isValid) return;
          const c = p.location;
          playAct(p, "roar");
          fx(dim2, "fendas:glow", up(c, 1), { color: [1, 1, 1, 1], size: 4, life: 0.1 });
          fx(dim2, "fendas:glow", up(c, 1), { color: [0.55, 0.45, 1, 0.7], size: 8, life: 0.3 });
          for (const r of [2, 3.5, 5]) system13.runTimeout(() => fx(dim2, "fendas:ring", up(c, 0.8), { color: r > 3 ? COL.arcanoClaro : COL.arcano, radius: r, count: 50, size: 0.3 }), Math.round(r / 2));
          fx(dim2, "fendas:burst", up(c, 1), { color: COL.arcano, count: 50, speed: 8, size: 0.12 });
          fx(dim2, "fendas:runes", up(c, 0.2), { color: COL.arcano, radius: 3, count: 14 });
          flash2(dim2, up(c, 1), 15, 5);
          for (const e of enemiesNear(dim2, c, 5)) {
            dealDamage(e, dmg, p);
            const dd = norm(sub(e.location, c));
            try {
              e.applyKnockback({ x: dd.x * 2, z: dd.z * 2 }, 0.55);
            } catch {
            }
          }
          sound(dim2, "random.explode", c, 0.7, 1.5);
          sound(dim2, "mob.evocation_illager.cast_spell", c, 1, 0.8);
        }, 8);
        afterSpell(p);
        return true;
      }
    });
    def({
      id: "fio_execucao",
      name: "Fio da Execu\xE7\xE3o",
      desc: "Finalizador: consome a postura acumulada do alvo (dobra o dano com +50%) e executa quem estiver abaixo de 25% de vida (2,5\xD7 em elites/chefes).",
      st: 36,
      cd: 320,
      cast: (p) => {
        const t = eyeRay(p, 3.5);
        if (!t) {
          msg(p, "\xA77Chegue mais perto do alvo.");
          return false;
        }
        playAct(p, "s_fin");
        const dim2 = p.dimension;
        const base2 = SKILLS.fio_execucao.base * P();
        const m = getMarks(t);
        const highPosture = m.post >= 50;
        m.post = 0;
        let dmg = highPosture ? base2 * 2 : base2;
        const h = t.getComponent("minecraft:health");
        const frac = h ? h.currentValue / h.effectiveMax : 1;
        const elite = typeof t.getDynamicProperty("fendas:hpmul") === "number";
        let executed = false;
        if (frac <= 0.25) {
          if (elite) dmg = base2 * 2.5;
          else {
            dmg = (h?.currentValue ?? dmg) + 999;
            executed = true;
          }
        }
        const hit = up(t.location, 1);
        dealDamage(t, dmg, p);
        fx(dim2, "fendas:glow", hit, { color: COL.branco, size: 1.2, life: 0.12 });
        fx(dim2, "fendas:burst", hit, { color: COL.sangue, count: executed ? 44 : 30, speed: 7 });
        fx(dim2, "fendas:ring", hit, { color: COL.sangue, radius: 1.6, count: 30 });
        fx(dim2, "fendas:ring", hit, { color: COL.branco, radius: 3.2, count: 36 });
        flash2(dim2, hit, 15, 4);
        sound(dim2, "random.explode", hit, 0.3, 2);
        sound(dim2, "mob.irongolem.hit", hit, 1, 0.8);
        return true;
      }
    });
    def({
      id: "fenda_terrestre",
      name: "Fenda Terrestre",
      desc: "Abre 3 fissuras retas (6 blocos) que causam dano e Lentid\xE3o II a quem pisar nelas por 1,5 s.",
      st: 40,
      cd: 360,
      cast: (p) => {
        playAct(p, "slam");
        const dim2 = p.dimension;
        const dmg = SKILLS.fenda_terrestre.base * P();
        system13.runTimeout(() => {
          if (!p.isValid) return;
          const c = { ...p.location };
          const lt = lockTarget(p);
          const baseDir = lt ? norm(sub(lt.location, c)) : norm({ x: aimDir(p).x, y: 0, z: aimDir(p).z });
          const dirs = [baseDir, rotateY(baseDir, 125), rotateY(baseDir, -125)];
          const lines = [];
          for (const d of dirs) {
            const pts = [];
            for (let s = 0.3; s <= 6; s += 0.3) pts.push(add(c, mul(d, s)));
            lines.push(pts);
            for (const pt of pts) fx(dim2, "fendas:crack", pt, { color: COL.cobre, radius: 0.55 });
            fx(dim2, "fendas:burst", up(pts[pts.length - 1], 0.1), { color: COL.cobre, count: 16, speed: 4 });
          }
          for (const r of [1.4, 2.6, 4]) fx(dim2, "fendas:ring", up(c, 0.15), { color: COL.cobre, radius: r, count: 30 });
          fx(dim2, "fendas:shards", up(c, 0.3), { color: [0.5, 0.5, 0.5, 1], count: 24, speed: 5, radius: 0.5 });
          flash2(dim2, up(c, 1), 13, 4);
          sound(dim2, "mace.heavy_smash_ground", c, 1, 0.8);
          sound(dim2, "random.explode", c, 0.4, 0.6);
          const hitOnce = /* @__PURE__ */ new Set();
          const dmgAt = (pts) => {
            for (const e of enemiesNear(dim2, c, 7)) {
              if (hitOnce.has(e.id)) continue;
              for (const pt of pts)
                if (distXZ(e.location, pt) < 0.9) {
                  dealDamage(e, dmg, p);
                  addPostureExt(e, 10);
                  e.addEffect("slowness", 30, { amplifier: 1 });
                  hitOnce.add(e.id);
                  break;
                }
            }
          };
          for (const pts of lines) dmgAt(pts);
          let k = 0;
          const iv = system13.runInterval(() => {
            k += 4;
            if (k > 30 || !p.isValid) {
              system13.clearRun(iv);
              return;
            }
            for (const pts of lines)
              for (const e of enemiesNear(dim2, c, 7))
                for (const pt of pts)
                  if (distXZ(e.location, pt) < 0.9) {
                    e.addEffect("slowness", 10, { amplifier: 1, showParticles: false });
                    fx(dim2, "fendas:crack", pt, { color: COL.cobre, radius: 0.4 });
                    break;
                  }
          }, 4);
        }, 7);
        return true;
      }
    });
    def({
      id: "lamina_vendaval",
      name: "L\xE2mina do Vendaval",
      desc: "3 cortes rapid\xEDssimos avan\xE7ando, ignorando a janela do combo. Cada corte 0,6\xD7 dano da arma; o 3\xBA quebra postura.",
      st: 32,
      cd: 280,
      cast: (p) => {
        const dim2 = p.dimension;
        const dmg = SKILLS.lamina_vendaval.base * P() * 0.6;
        const dir = norm({ x: aimDir(p).x, y: 0, z: aimDir(p).z });
        for (let i = 0; i < 3; i++)
          system13.runTimeout(() => {
            if (!p.isValid) return;
            playAct(p, i === 0 ? "s_c1" : i === 1 ? "s_c2" : "s_c3");
            try {
              p.applyImpulse({ x: dir.x * 0.3, y: 0, z: dir.z * 0.3 });
            } catch {
            }
            const c = p.location;
            for (const e of enemiesNear(dim2, c, 2.4)) {
              dealDamage(e, dmg, p);
              if (i === 2) addPostureExt(e, 10);
              fx(dim2, "fendas:burst", up(e.location, 1), { color: COL.vento, count: 10, speed: 4, size: 0.08 });
            }
            fx(dim2, "fendas:streak", up(c, 1), { color: COL.vento, dir, radius: 1.3, size: 0.4, life: 0.3 });
            fx(dim2, "fendas:streak", up(c, 1), { color: COL.branco, dir, radius: 1.1, size: 0.15, life: 0.22 });
            fx(dim2, "fendas:drift", up(c, 0.8), { color: COL.vento, count: 6, speed: 0.4 });
            sound(dim2, "mob.breeze.wind_burst", c, 0.4, 1.4);
            sound(dim2, "item.trident.riptide_1", c, 0.6, 1.2);
            if (i === 2) fx(dim2, "fendas:ring", up(c, 0.2), { color: COL.vento, radius: 1.6, count: 24 });
          }, i * 4);
        return true;
      }
    });
    def({
      id: "investida_perfurante",
      name: "Investida Perfurante",
      desc: "Avan\xE7a 8 blocos perfurando tudo na linha (1,2 de largura). Aplica Sangramento leve.",
      st: 28,
      cd: 240,
      cast: (p) => {
        const dim2 = p.dimension;
        const d = aimDir(p);
        const flat = norm({ x: d.x, y: 0, z: d.z });
        const dmg = SKILLS.investida_perfurante.base * P();
        playAct(p, "dash");
        try {
          p.clearVelocity();
          p.applyImpulse({ x: flat.x * 2.4, y: 0.08, z: flat.z * 2.4 });
        } catch {
        }
        speedTrail(p, COL.vento, 9, true);
        const head = p.getHeadLocation();
        const hitOrigin = up(p.location, 0.9);
        for (const e of enemiesAlong(dim2, hitOrigin, flat, 8, 0.6)) {
          dealDamage(e, dmg, p);
          fx(dim2, "fendas:burst", up(e.location, 1), { color: COL.vento, count: 10, speed: 3, size: 0.08 });
          for (const k of [10, 20, 30]) system13.runTimeout(() => alive(e) && dealDamage(e, dmg * 0.15, p), k);
        }
        line(dim2, "fendas:streak", add(head, mul(flat, 0.3)), add(head, mul(flat, 8)), 0.5, { color: COL.vento, dir: flat, radius: 1, size: 0.16, life: 0.25 });
        line(dim2, "fendas:mote", add(head, mul(flat, 1)), add(head, mul(flat, 8)), 0.4, { color: COL.vento, size: 0.08, life: 0.3, speed: 0 });
        fx(dim2, "fendas:burst", add(head, mul(flat, 8)), { color: COL.branco, count: 16, speed: 3 });
        sound(dim2, "item.trident.riptide_1", p.location, 1, 1.1);
        return true;
      }
    });
    def({
      id: "lanca_gancho",
      name: "Lan\xE7a-Gancho",
      desc: "Arremessa a lan\xE7a at\xE9 o alvo (at\xE9 10 blocos): puxa inimigos at\xE9 voc\xEA, ou puxa voc\xEA at\xE9 um ponto s\xF3lido mirado.",
      st: 24,
      cd: 280,
      cast: (p) => {
        const dim2 = p.dimension;
        const t = eyeRay(p, 10);
        const head = p.getHeadLocation();
        playAct(p, "sp_c1");
        if (t) {
          line(dim2, "fendas:chain", head, up(t.location, 1), 0.5, { color: COL.cobre });
          fx(dim2, "fendas:burst", up(t.location, 1), { color: COL.cobre, count: 14, speed: 3 });
          fx(dim2, "fendas:glow", up(t.location, 1), { color: COL.branco, size: 0.8, life: 0.15 });
          sound(dim2, "item.trident.throw", p.location, 1, 1.2);
          system13.runTimeout(() => {
            if (!alive(t) || !p.isValid) return;
            const dir2 = norm(sub(p.location, t.location));
            try {
              t.applyKnockback({ x: dir2.x * 2.2, z: dir2.z * 2.2 }, 0.3);
            } catch {
            }
            dealDamage(t, SKILLS.lanca_gancho.base * P(), p);
            addPostureExt(t, 8);
            sound(dim2, "item.trident.return", t.location, 1, 1);
            sound(dim2, "random.anvil_land", t.location, 0.3, 1.6);
          }, 4);
          return true;
        }
        const dir = aimDir(p);
        const reach = rayReach(p, head, dir, 10);
        if (reach < 2) {
          msg(p, "\xA77Nenhum ponto s\xF3lido \xE0 vista.");
          return false;
        }
        const dest = add(head, mul(dir, reach - 1.2));
        line(dim2, "fendas:chain", head, add(head, mul(dir, reach)), 0.5, { color: COL.cobre });
        fx(dim2, "fendas:burst", add(head, mul(dir, reach)), { color: COL.cobre, count: 14, speed: 3 });
        sound(dim2, "item.trident.throw", p.location, 1, 1.2);
        system13.runTimeout(() => {
          if (!p.isValid) return;
          p.teleport(dest, { keepVelocity: false });
          fx(dim2, "fendas:glow", up(dest, 1), { color: COL.branco, size: 1.5, life: 0.15 });
          fx(dim2, "fendas:burst", up(dest, 1), { color: COL.cobre, count: 18, speed: 3 });
          sound(dim2, "item.trident.return", dest, 1, 1);
          sound(dim2, "random.anvil_land", dest, 0.4, 1.3);
          speedTrail(p, COL.cobre, 5, true);
        }, 5);
        return true;
      }
    });
    def({
      id: "flecha_perfurante",
      name: "Flecha Perfurante",
      desc: "Flecha que atravessa todos os inimigos em linha; cada alvo al\xE9m do 1\xBA recebe +20% de dano.",
      st: 24,
      cd: 200,
      cast: (p) => {
        playAct(p, "volley");
        const dim2 = p.dimension;
        const head = p.getHeadLocation();
        const dir = aimDir(p);
        const dmg = SKILLS.flecha_perfurante.base * P();
        let n = 0;
        launch({
          dim: dim2,
          pos: add(head, mul(dir, 0.8)),
          vel: mul(dir, 2.6),
          owner: p,
          ttl: 30,
          radius: 0.4,
          particle: "",
          pierce: true,
          trail: (pos) => {
            fx(dim2, "fendas:streak", pos, { color: COL.sagrado, dir, radius: 1.6, size: 0.1, life: 0.16 });
            fx(dim2, "fendas:streak", pos, { color: COL.branco, dir, radius: 1.2, size: 0.05, life: 0.14 });
          },
          hits: "inimigos",
          onHit: (pos, t) => {
            fx(dim2, "fendas:burst", pos, { color: COL.sagrado, count: 10, speed: 3, size: 0.07 });
            if (t) {
              dealDamage(t, dmg * (1 + 0.2 * n), p);
              fx(dim2, "fendas:twinkle", up(t.location, 1.2), { color: COL.sagrado, size: 0.25, life: 0.5 });
              n++;
            }
          }
        });
        sound(dim2, "random.bow", p.location, 1, 1.6);
        return true;
      }
    });
    def({
      id: "prisao_gelo",
      name: "Pris\xE3o de Gelo",
      desc: "Congela um alvo por 2,5 s (im\xF3vel); em elites/chefes, Lentid\xE3o III e +dano recebido em vez de congelar.",
      mp: 30,
      cd: 320,
      cast: (p) => {
        const t = eyeRay(p, 16);
        if (!t) {
          msg(p, "\xA77Nenhum alvo \xE0 vista.");
          return false;
        }
        playAct(p, "cast_forward");
        const dim2 = p.dimension;
        const elite = typeof t.getDynamicProperty("fendas:hpmul") === "number";
        const m = getMarks(t);
        m.markedUntil = now() + 50;
        if (elite) t.addEffect("slowness", 50, { amplifier: 2 });
        else {
          t.addEffect("slowness", 50, { amplifier: 250, showParticles: false });
          t.addEffect("weakness", 50, { amplifier: 250, showParticles: false });
        }
        fx(dim2, "fendas:mist", up(t.location, 1), { color: COL.gelo, size: 1.1, speed: 0.1, life: 1.2 });
        for (let k = 0; k < 10; k++) fx(dim2, "fendas:shards", up(t.location, 0.4 + k % 4 * 0.5), { color: COL.gelo, count: 2, speed: 0.05, radius: 0.5 });
        fx(dim2, "fendas:glow", up(t.location, 1), { color: [0.7, 0.95, 1, 0.6], size: 1.8, life: 0.4 });
        sound(dim2, "random.glass", t.location, 0.7, 0.6);
        afterSpell(p);
        return true;
      }
    });
    def({
      id: "fogo_juizo",
      name: "Fogo do Ju\xEDzo",
      desc: "Feixe sustentado por 1,5 s na dire\xE7\xE3o do alvo (cancela se voc\xEA se mover). Dano por tick.",
      mp: 40,
      cd: 320,
      cast: (p) => {
        playAct(p, "channel");
        const dim2 = p.dimension;
        const dmg = SKILLS.fogo_juizo.base * P();
        const startLoc = { ...p.location };
        sound(dim2, "beacon.activate", p.location, 0.6, 1.2);
        let k = 0;
        const iv = system13.runInterval(() => {
          k += 2;
          if (k > 30 || !p.isValid || distXZ(p.location, startLoc) > 0.7 || Math.abs(p.location.y - startLoc.y) > 0.7) {
            system13.clearRun(iv);
            return;
          }
          const head = p.getHeadLocation();
          const dir = aimDir(p);
          const reach = rayReach(p, head, dir, 10);
          const end = add(head, mul(dir, reach));
          const mid = add(head, mul(dir, reach / 2));
          fx(dim2, "fendas:beam", mid, { color: [1, 1, 0.9, 1], dir, radius: reach, size: 0.1, life: 0.14 });
          fx(dim2, "fendas:beam", mid, { color: COL.sagrado, dir, radius: reach, size: 0.32, life: 0.16 });
          if (k % 4 === 0) fx(dim2, "fendas:embers", add(head, mul(dir, reach * Math.random())), { count: 2, radius: 0.3 });
          lightAt(dim2, end, 12, 2);
          if (k % 10 === 0)
            for (const e of enemiesAlong(dim2, head, dir, reach, 0.9)) {
              dealDamage(e, dmg, p);
              fx(dim2, "fendas:burst", up(e.location, 1), { color: COL.sagrado, count: 14, speed: 3 });
            }
          sound(dim2, "ambient.weather.thunder", p.location, 0.15, 1.9);
        }, 2);
        return true;
      }
    });
    def({
      id: "marca_destino",
      name: "Marca do Destino",
      desc: "Marca um alvo por 10 s: a pr\xF3xima habilidade que acert\xE1-lo causa +25% de dano e consome a marca.",
      mp: 22,
      cd: 200,
      cast: (p) => {
        const t = eyeRay(p, 16);
        if (!t) {
          msg(p, "\xA77Nenhum alvo \xE0 vista.");
          return false;
        }
        playAct(p, "cast_forward");
        const dim2 = p.dimension;
        fateMarks.set(t.id, now() + 200);
        fx(dim2, "fendas:runes", up(t.location, 2.1), { color: COL.arcano, radius: 0.4, count: 6 });
        fx(dim2, "fendas:glow", up(t.location, 1.8), { color: COL.sagrado, size: 0.5, life: 0.3 });
        sound(dim2, "random.orb", t.location, 0.6, 1.6);
        afterSpell(p);
        return true;
      }
    });
    def({
      id: "punho_fe",
      name: "Punho da F\xE9",
      desc: "Soco sagrado corpo a corpo que cura voc\xEA em 30% do dano causado.",
      mp: 24,
      cd: 240,
      cast: (p) => {
        const t = eyeRay(p, 4.5);
        if (!t) {
          msg(p, "\xA77Chegue mais perto do alvo.");
          return false;
        }
        playAct(p, "palm");
        const dim2 = p.dimension;
        const dmg = SKILLS.punho_fe.base * P();
        dealDamage(t, dmg, p);
        heal(p, dmg * 0.3);
        const hit = up(t.location, 1);
        fx(dim2, "fendas:orb", hit, { color: COL.sagrado, size: 1.3, life: 0.1 });
        fx(dim2, "fendas:ring", hit, { color: COL.sagrado, radius: 2, count: 28 });
        line(dim2, "fendas:twinkle", hit, up(p.location, 1), 0.5, { color: COL.sagrado, size: 0.18, life: 0.4 });
        sound(dim2, "random.orb", hit, 1, 1.1);
        sound(dim2, "mob.irongolem.hit", hit, 1, 0.9);
        afterSpell(p);
        return true;
      }
    });
    def({
      id: "combo_cem_maos",
      name: "Combo das Cem M\xE3os",
      desc: "6 socos autom\xE1ticos r\xE1pidos (0,15 s cada); o \xFAltimo quebra postura.",
      st: 60,
      cd: 200,
      cast: (p) => {
        const t = eyeRay(p, 3.5);
        if (!t) {
          msg(p, "\xA77Nenhum alvo \xE0 vista.");
          return false;
        }
        const dim2 = p.dimension;
        const dmg = SKILLS.combo_cem_maos.base * P();
        for (let i = 0; i < 6; i++)
          system13.runTimeout(() => {
            if (!p.isValid) return;
            playAct(p, i % 2 === 0 ? "f_c1" : "f_c2");
            if (alive(t) && distXZ(p.location, t.location) < 4) {
              dealDamage(t, dmg, p);
              if (i === 5) addPostureExt(t, 16);
              fx(dim2, "fendas:streak", up(t.location, 1), { color: COL.branco, dir: norm(sub(t.location, p.location)), radius: 0.8, size: 0.12, life: 0.14 });
              sound(dim2, "mob.irongolem.hit", t.location, 0.8, i % 2 === 0 ? 1 : 1.3);
            }
            if (i === 5) fx(dim2, "fendas:burst", up(p.location, 1.1), { color: COL.branco, count: 26, speed: 5 });
          }, i * 3);
        return true;
      }
    });
    def({
      id: "laco_espinhos",
      name: "La\xE7o de Espinhos",
      desc: "Prende um inimigo com espinhos vivos por 3 s (root + 2 de dano/s).",
      mp: 20,
      cd: 400,
      racial: true,
      cast: (p) => {
        const t = eyeRay(p, 10);
        if (!t) {
          msg(p, "\xA77Nenhum alvo \xE0 vista.");
          return false;
        }
        playAct(p, "cast_forward");
        const dim2 = p.dimension;
        for (let k2 = 0; k2 < 8; k2++) {
          const a = k2 / 8 * Math.PI * 2;
          fx(dim2, "fendas:shards", { x: t.location.x + Math.cos(a) * 0.6, y: t.location.y + 0.1, z: t.location.z + Math.sin(a) * 0.6 }, { color: [0.55, 0.85, 0.35, 1], count: 2, speed: 1.2, radius: 0.2 });
        }
        fx(dim2, "fendas:petals", up(t.location, 1), { color: COL.feerico, count: 10, speed: 1, radius: 0.5 });
        sound(dim2, "block.azalea_leaves.place", t.location, 1, 1.3);
        let k = 0;
        const iv = system13.runInterval(() => {
          k += 20;
          if (k > 60 || !alive(t)) {
            system13.clearRun(iv);
            return;
          }
          t.addEffect("slowness", 25, { amplifier: 250, showParticles: false });
          dealDamage(t, 2, p);
          fx(dim2, "fendas:shards", up(t.location, 0.3), { color: [0.55, 0.85, 0.35, 1], count: 2, speed: 0.6, radius: 0.3 });
        }, 20);
        return true;
      }
    });
    FUTURE = [
      ["investida", "Investida"],
      ["pisotao", "Pisot\xE3o"],
      ["trincheira", "\xDAltima Trincheira"],
      ["lanca_gelo", "Lan\xE7a de Gelo"],
      ["teleporte", "Teleporte Curto"],
      ["meteoro", "Meteoro"],
      ["julgamento", "Julgamento"],
      ["escudo_fe", "Escudo de F\xE9"],
      ["ressurreicao", "Ressurrei\xE7\xE3o"],
      ["flecha_marcadora", "Flecha Marcadora"],
      ["salto_tras", "Salto para Tr\xE1s"],
      ["chuva_flechas", "Chuva de Flechas"],
      ["veneno", "Veneno na L\xE2mina"],
      ["fumaca", "Bomba de Fuma\xE7a"],
      ["execucao", "Execu\xE7\xE3o"],
      ["matilha", "Chamado da Matilha"],
      ["espinhos", "Espinhos"],
      ["urso", "Forma de Urso"],
      ["rajada_golpes", "Rajada de Golpes"],
      ["passo_vento", "Passo do Vento"],
      ["iluminacao", "Ilumina\xE7\xE3o"],
      ["dreno", "Dreno de Alma"],
      ["servo", "Servo Sombrio"],
      ["pacto_final", "Pacto Final"],
      ["explosao_arcana", "Explos\xE3o Arcana"],
      ["pele_mana", "Pele de Mana"],
      ["tempestade", "Tempestade"]
    ];
    FUTURE_NAMES = new Map(FUTURE);
    NATIVE_USE = /* @__PURE__ */ new Set(["bow", "spear", "trident"]);
    nativeUse = (kind) => NATIVE_USE.has(kind);
    SET_EMPTY = {
      cajado: "\xA77Nenhum \xA79feiti\xE7o\xA77 ativo. Equipe no \xA7fDi\xE1rio \u2192 Habilidades e Mem\xF3ria\xA77.",
      selo: "\xA77Nenhum \xA76milagre\xA77 ativo. Equipe no \xA7fDi\xE1rio \u2192 Habilidades e Mem\xF3ria\xA77.",
      arma: "\xA77Nenhuma \xA7ft\xE9cnica\xA77 ativa para esta arma.",
      emblema: "\xA77Escolha seu povo primeiro."
    };
    curPower = 1;
    P = () => curPower;
    CHANNEL = 9;
    channeling = /* @__PURE__ */ new Set();
    RITUAL_COL = {
      orbe: COL.arcano,
      luz: COL.sagrado,
      bosque: COL.natureza,
      maldicao: COL.maldicao,
      lanca_raios: COL.raio,
      encanto_feerico: COL.feerico,
      lanca_gelo: COL.gelo,
      teleporte: COL.arcano,
      meteoro: COL.fogo,
      julgamento: COL.sagrado,
      escudo_fe: COL.sagrado,
      dreno: COL.sangue,
      tempestade: COL.raio,
      explosao_arcana: COL.arcano,
      prisao_gelo: COL.gelo,
      fogo_juizo: COL.sagrado,
      marca_destino: COL.arcano,
      punho_fe: COL.sagrado,
      laco_espinhos: COL.feerico
    };
  }
});

// src/ui/hud.ts
function segsFor(max, cfg) {
  const t = Math.max(0, Math.min(1, max / cfg.scaleMax));
  return Math.round(cfg.minSegs + (cfg.maxSegs - cfg.minSegs) * t);
}
function segBar(frac, segs, full, empty) {
  const n = Math.max(0, Math.min(segs, Math.round(frac * segs)));
  return G.capL + full.repeat(n) + empty.repeat(segs - n) + G.capR;
}
function buildHudString(p) {
  const d = getData(p);
  if (!d.hud) return void 0;
  const r = getRT(p);
  const t = now();
  const hpc = p.getComponent("minecraft:health");
  const hp = hpc ? Math.max(0, hpc.currentValue) : 0;
  const hpMax = hpc ? hpc.effectiveMax : 20;
  const mpMax = maxMp(d);
  const stMax = maxSt(d);
  const hpBar = segBar(hpMax > 0 ? hp / hpMax : 0, segsFor(hpMax, BAR_CFG.hp), G.hpFull, G.hpEmpty);
  const mpBar = segBar(mpMax > 0 ? r.mp / mpMax : 0, segsFor(mpMax, BAR_CFG.mp), G.mpFull, G.mpEmpty);
  const exh = exhausted(p);
  const stBar = segBar(stMax > 0 ? r.st / stMax : 0, segsFor(stMax, BAR_CFG.st), exh ? G.stFlash : G.stFull, G.stEmpty);
  let line4 = `${G.lvl}\xA7fNv${d.lvl} `;
  const a = selectedFor(p);
  if (a) {
    const ready = r.cd.get(a.id) ?? 0;
    const mark = a.racial ? G.racial : G.ready;
    line4 += t < ready ? `${mark}\xA7c${Math.ceil((ready - t) / 20)}s ` : `${mark}\xA7a${a.name.slice(0, 12)} `;
  }
  if (d.cls === "feiticeiro" && r.overcharge > 0) {
    const n = Math.max(0, Math.min(5, r.overcharge));
    line4 += G.ocFull.repeat(n) + G.ocEmpty.repeat(5 - n) + " ";
  }
  if (t < r.beastUntil) line4 += `${G.beast}\xA72Fera `;
  const lt = lockTarget(p);
  if (lt)
    try {
      const h = lt.getComponent("minecraft:health");
      line4 += `\xA7c\u25CE ${h ? Math.ceil(h.currentValue) + "\u2665" : ""} `;
    } catch {
    }
  return `${HUD_MARK}${hpBar}\xA7f ${Math.ceil(hp)}/${Math.round(hpMax)}
${mpBar}\xA7f ${Math.round(r.mp)}/${Math.round(mpMax)}
${stBar}\xA7f ${Math.round(r.st)}/${Math.round(stMax)}
` + line4;
}
function hud(p) {
  if (hudTitleSuppressed(p)) return;
  const text = buildHudString(p);
  try {
    p.onScreenDisplay.setTitle(text ?? "", { fadeInDuration: 0, stayDuration: 100, fadeOutDuration: 0 });
  } catch {
  }
}
var HUD_MARK, G, BAR_CFG;
var init_hud = __esm({
  "src/ui/hud.ts"() {
    "use strict";
    init_data();
    init_state();
    init_abilities();
    init_util();
    init_lockon();
    HUD_MARK = "fhud:";
    G = {
      capL: "\uE100",
      capR: "\uE101",
      hpFull: "\uE102",
      hpEmpty: "\uE103",
      mpFull: "\uE104",
      mpEmpty: "\uE105",
      stFull: "\uE106",
      stEmpty: "\uE107",
      stFlash: "\uE108",
      ocFull: "\uE109",
      ocEmpty: "\uE10A",
      lvl: "\uE10B",
      racial: "\uE10C",
      ready: "\uE10D",
      beast: "\uE10E"
    };
    BAR_CFG = {
      hp: { minSegs: 10, maxSegs: 20, scaleMax: 40 },
      mp: { minSegs: 8, maxSegs: 16, scaleMax: 150 },
      st: { minSegs: 10, maxSegs: 18, scaleMax: 180 }
    };
  }
});

// src/combat/combat.ts
import {
  EntityDamageCause as EntityDamageCause3,
  EquipmentSlot as EquipmentSlot8,
  InputButton,
  ButtonState,
  system as system14,
  world as world11
} from "@minecraft/server";
function weaponFamily(item) {
  const k = weaponKind(item);
  return FAM[k] ?? FAM.fists;
}
function canAct(p) {
  try {
    if (p.isGliding) return false;
    if (p.isFlying) return false;
    if (p.getComponent("minecraft:riding")) return false;
  } catch {
  }
  return true;
}
function getMarks(e) {
  let m = marks.get(e.id);
  if (!m) {
    m = { cursedUntil: 0, markedUntil: 0, post: 0, postT: now(), stunUntil: 0 };
    marks.set(e.id, m);
  }
  return m;
}
function forgetMarks(id) {
  marks.delete(id);
}
function postureMax(e) {
  const v = e.getDynamicProperty("fendas:postmax");
  return typeof v === "number" ? v : 100;
}
function addPosture(e, amount) {
  const m = getMarks(e);
  const t = now();
  m.post = Math.max(0, m.post - (t - m.postT) / 20 * 10);
  m.postT = t;
  if (t < m.stunUntil) return;
  m.post += amount;
  if (m.post >= postureMax(e)) {
    m.post = 0;
    m.stunUntil = t + 40;
    system14.run(() => {
      if (!alive(e)) return;
      try {
        e.addEffect("slowness", 40, { amplifier: 6, showParticles: false });
        e.addEffect("weakness", 40, { amplifier: 2, showParticles: false });
        react(e, "stagger");
        const c = { ...e.location, y: e.location.y + 1.2 };
        fx(e.dimension, "fendas:shards", c, { color: COL.sagrado, count: 24, speed: 5, radius: 0.4 });
        fx(e.dimension, "fendas:ring", c, { color: COL.branco, radius: 2.5, count: 32 });
        fx(e.dimension, "fendas:orb", c, { color: COL.sagrado, size: 1.5, life: 0.12 });
        particle(e.dimension, "minecraft:critical_hit_emitter", c);
        sound(e.dimension, "random.anvil_land", e.location, 0.5, 1.6);
      } catch {
      }
    });
  }
}
function addPostureExt(e, amount) {
  addPosture(e, amount);
}
function setFallHandler(f) {
  fallHandler = f;
}
function attackerPlayer(ev) {
  const d = ev.damageSource.damagingEntity;
  if (d && d.typeId === "minecraft:player") return d;
  return void 0;
}
function isBehind(attacker, target) {
  try {
    const tv = target.getViewDirection();
    const toA = norm(sub(attacker.location, target.location));
    return dot({ x: tv.x, y: 0, z: tv.z }, { x: toA.x, y: 0, z: toA.z }) < -0.5;
  } catch {
    return false;
  }
}
function paladinNear(p) {
  try {
    for (const o of p.dimension.getPlayers({ location: p.location, maxDistance: 6 }))
      if (getData(o).cls === "paladino") return true;
  } catch {
  }
  return false;
}
function lore(item) {
  try {
    return item ? item.getLore().join("|") : "";
  } catch {
    return "";
  }
}
function onHurtBefore(ev) {
  const target = ev.hurtEntity;
  const cause = ev.damageSource.cause;
  const t = now();
  if (target.typeId === "minecraft:player") {
    const p = target;
    const r = getRT(p);
    if (t < r.dodgeUntil && DODGEABLE.has(cause)) {
      ev.cancel = true;
      const perfect = t - r.dodgeStartTick <= PERFECT_WINDOW;
      if (perfect) {
        const dmax = maxSt(getData(p));
        r.st = Math.min(dmax, r.st + PERFECT_REFUND);
        r.perfectBonusUntil = t + 60;
      }
      system14.run(() => {
        fx(p.dimension, "fendas:burst", { ...p.location, y: p.location.y + 1 }, { color: COL.branco, count: perfect ? 22 : 14, speed: perfect ? 4.5 : 3, size: 0.1 });
        fx(p.dimension, "fendas:ring", { ...p.location, y: p.location.y + 0.2 }, { color: COL.vento, radius: perfect ? 2 : 1.5, count: 20 });
        sound(p.dimension, "random.orb", p.location, 0.5, perfect ? 2.2 : 2);
        if (perfect) hitFeel(p, "perfectDodge");
      });
      return;
    }
    const d = getData(p);
    let red = Math.min(0.25, 0.01 * (total(d, "vig") - 1));
    if (d.cls === "guerreiro") red += 0.1;
    if (paladinNear(p)) red += 0.08;
    let dmg = ev.damage * (1 - Math.min(0.5, red));
    const src = ev.damageSource.damagingEntity;
    if (src) {
      const dm = src.getDynamicProperty("fendas:dmgmul");
      if (typeof dm === "number") dmg *= dm;
    }
    ev.damage = dmg;
    if (src || cause === EntityDamageCause3.projectile) r.lastCombat = t;
  }
  const ap = attackerPlayer(ev);
  if (ap && target.typeId !== "minecraft:player") {
    const d = getData(ap);
    const r = getRT(ap);
    r.lastCombat = t;
    let mult = 1;
    if (cause === EntityDamageCause3.entityAttack) {
      const mainhand2 = ap.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot8.Mainhand);
      let base2 = ev.damage;
      if (d.cls === "monge" && !mainhand2) base2 = Math.max(base2, 6) * (1 + 0.02 * (total(d, "des") - 1));
      ev.damage = base2;
      mult *= weaponMult(ap, mainhand2);
      const heavy = t < r.heavyUntil;
      if (heavy) mult *= HEAVY_MULT;
      if (t < r.weakUntil || exhausted(ap)) mult *= WEAK_MULT;
      if (isBehind(ap, target)) {
        mult *= d.cls === "assassino" ? 2.2 : 1.5;
        system14.run(() => {
          const c = { ...target.location, y: target.location.y + 1.2 };
          particle(target.dimension, "minecraft:critical_hit_emitter", c);
          fx(target.dimension, "fendas:burst", c, { color: COL.sangue, count: 16, speed: 4, size: 0.1 });
        });
      }
      if (d.cls === "paladino") {
        try {
          if (target.matches({ families: ["undead"] })) mult *= 1.5;
        } catch {
        }
      }
      mult *= predatorMult(ap, target);
      let comboFam;
      let comboStepUsed = 0;
      if (!heavy && t <= r.pendingExpiry && r.pendingFamily) {
        comboFam = FAM[r.pendingFamily];
        comboStepUsed = r.pendingStep;
        if (comboFam) {
          const idx = Math.min(comboStepUsed, comboFam.dmgMult.length) - 1;
          mult *= comboFam.dmgMult[idx];
          addPosture(target, comboFam.postureAdd[idx]);
        }
      } else if (!heavy) {
        addPosture(target, 8);
      }
      if (heavy) addPosture(target, 35 + 2 * total(d, "for"));
      if (t < r.perfectBonusUntil) {
        mult *= PERFECT_DMG_MULT;
        r.perfectBonusUntil = 0;
      }
      const L = lore(mainhand2);
      if (heavy && L.includes("fendas:lamina") && Math.random() < 0.3) {
        system14.run(() => {
          try {
            target.dimension.spawnEntity("minecraft:lightning_bolt", target.location);
          } catch {
          }
        });
      }
      if (heavy) {
        system14.run(() => {
          if (!alive(target) || !alive(ap)) return;
          const dir = norm(sub(target.location, ap.location));
          try {
            target.applyKnockback({ x: dir.x * 0.9, z: dir.z * 0.9 }, 0.25);
          } catch {
          }
          sound(target.dimension, "random.anvil_land", target.location, 0.25, 1.8);
          fx(target.dimension, "fendas:burst", { ...target.location, y: target.location.y + 1 }, { color: COL.branco, count: 12, speed: 4, size: 0.09 });
          try {
            const ench = mainhand2?.getComponent("minecraft:enchantable");
            if (ench?.hasEnchantment("fire_aspect"))
              fx(target.dimension, "fendas:embers", { ...target.location, y: target.location.y + 1 }, { count: 18, radius: 0.5 });
          } catch {
          }
        });
      }
      if (comboFam && comboStepUsed === comboFam.steps) {
        const dmgSnapshot = ev.damage * mult;
        system14.run(() => {
          if (!alive(target) || !alive(ap)) return;
          const dir = norm(sub(target.location, ap.location));
          try {
            ap.clearVelocity();
            ap.applyImpulse({ x: dir.x * comboFam.lungeSpeed, y: 0.05, z: dir.z * comboFam.lungeSpeed });
          } catch {
          }
          try {
            target.applyKnockback({ x: dir.x * 0.5, z: dir.z * 0.5 }, 0.15);
          } catch {
          }
          fx(target.dimension, "fendas:burst", up(target.location, 1), { color: comboFam.color, count: 22, speed: 5, size: 0.13 });
          sound(target.dimension, "random.anvil_land", target.location, 0.3, 1.5);
          if (comboFam.sweepRadius > 0) {
            for (const e of enemiesNear(target.dimension, target.location, comboFam.sweepRadius)) {
              if (e.id === target.id) continue;
              dealDamage(e, Math.max(1, dmgSnapshot * 0.4), ap, "entityAttack");
            }
          }
        });
        r.comboStep = 0;
      }
    } else if (cause === EntityDamageCause3.projectile) {
      const mh = ap.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot8.Mainhand);
      const ws = weaponKind(mh) === "bow" ? weaponScaling(mh) : WEAPON_SCALING.bow;
      mult *= 1 + scaleBonus(ap, ws?.sc ?? {});
      if (d.cls === "arqueiro") {
        try {
          const dx = ap.location.x - target.location.x;
          const dz = ap.location.z - target.location.z;
          if (Math.hypot(dx, dz) >= 20) mult *= 1.25;
        } catch {
        }
      }
    }
    const m = getMarks(target);
    if (t < m.cursedUntil) mult *= 1.15;
    if (t < m.markedUntil) mult *= 1.15;
    if (t < m.stunUntil) mult *= 1.3;
    ev.damage *= mult;
  } else if (target.typeId !== "minecraft:player") {
    const m = marks.get(target.id);
    if (m && t < m.cursedUntil) ev.damage *= 1.15;
  }
  if (target.typeId !== "minecraft:player") {
    const hm = target.getDynamicProperty("fendas:hpmul");
    if (typeof hm === "number" && hm > 0 && cause !== EntityDamageCause3.override && cause !== EntityDamageCause3.void && cause !== EntityDamageCause3.selfDestruct) ev.damage /= hm;
  }
  for (const h of hurtHooks) {
    try {
      h(ev);
    } catch {
    }
    if (ev.cancel) return;
  }
  if (target.typeId === "minecraft:player" && inFendas(target)) {
    const hp = target.getComponent("minecraft:health");
    if (hp && ev.damage >= hp.currentValue) {
      ev.cancel = true;
      const p = target;
      if (!falling.has(p.id)) {
        falling.add(p.id);
        const killer = ev.damageSource.damagingEntity;
        system14.run(() => {
          falling.delete(p.id);
          if (alive(p)) fallHandler(p, alive(killer) ? killer : void 0);
        });
      }
    }
  }
}
function tryDodge(p) {
  if (!canAct(p)) return;
  const d = getData(p);
  const r = getRT(p);
  const t = now();
  if (t < r.dodgeUntil + 4) return;
  if (exhausted(p)) {
    p.onScreenDisplay.setActionBar("\xA7cSem f\xF4lego!");
    return;
  }
  let cost = Math.max(15, COST.dodge * (1 - 0.02 * (total(d, "des") - 1)));
  if (d.cls === "arqueiro") cost *= 0.8;
  const free = d.cls === "monge" && t >= r.freeDodgeAt;
  if (free) r.freeDodgeAt = t + 80;
  else if (!spendSt(p, cost)) return;
  const mv = p.inputInfo.getMovementVector();
  const { fwd, right } = basisFromYaw(p.getRotation().y);
  const sx = STRAFE_X_IS_LEFT ? -mv.x : mv.x;
  let dx = fwd.x * mv.y + right.x * sx;
  let dz = fwd.z * mv.y + right.z * sx;
  const l = Math.hypot(dx, dz);
  if (l < 0.1) {
    dx = -fwd.x;
    dz = -fwd.z;
  } else {
    dx /= l;
    dz /= l;
  }
  try {
    p.clearVelocity();
    p.applyKnockback({ x: dx * 1.4, z: dz * 1.4 }, 0.2);
  } catch {
  }
  r.dodgeStartTick = t;
  r.dodgeUntil = t + (d.cls === "assassino" ? Math.round(IFRAMES * 1.5) : IFRAMES);
  playAct(p, "dodge");
  dodgeFeel(p);
  speedTrail(p, COL.branco, 5, false);
  fx(p.dimension, "fendas:smoke", { ...p.location, y: p.location.y + 0.4 }, { color: [0.85, 0.88, 0.95, 0.6], count: 6, radius: 0.3, size: 0.35, speed: 0.4 });
  fx(p.dimension, "fendas:mote", { ...p.location, y: p.location.y + 1 }, { color: COL.vento, count: 6, speed: 0.8, size: 0.08 });
  fx(p.dimension, "fendas:mote", { x: p.location.x - dx * 0.5, y: p.location.y + 0.9, z: p.location.z - dz * 0.5 }, { color: COL.vento, count: 4, speed: 0.3, size: 0.07 });
  sound(p.dimension, "mob.phantom.swoop", p.location, 0.5, 1.6);
}
function tryDash(p) {
  if (!canAct(p)) return;
  const r = getRT(p);
  const t = now();
  if (t < r.dashCdUntil || exhausted(p)) return;
  if (!spendSt(p, DASH_COST)) return;
  r.dashCdUntil = t + DASH_CD;
  let { fwd } = basisFromYaw(p.getRotation().y);
  const lt = lockTarget(p);
  if (lt) fwd = norm({ x: lt.location.x - p.location.x, y: 0, z: lt.location.z - p.location.z });
  try {
    p.clearVelocity();
    p.applyImpulse({ x: fwd.x * DASH_SPEED, y: 0.08, z: fwd.z * DASH_SPEED });
  } catch {
  }
  playAct(p, "dash");
  dashFeel(p);
  speedTrail(p, COL.vento, 7, true);
  sound(p.dimension, "mob.phantom.swoop", p.location, 0.4, 1.3);
}
function tryAirDash(p) {
  if (!canAct(p)) return;
  const r = getRT(p);
  if (r.airDashUsed || exhausted(p)) return;
  if (!spendSt(p, AIRDASH_COST)) return;
  r.airDashUsed = true;
  const { fwd } = basisFromYaw(p.getRotation().y);
  try {
    p.applyImpulse({ x: fwd.x * AIRDASH_SPEED, y: 0.12, z: fwd.z * AIRDASH_SPEED });
  } catch {
  }
  playAct(p, "dash");
  dashFeel(p);
  speedTrail(p, COL.gelo, 7, true);
}
function trySlide(p) {
  if (!canAct(p)) return;
  const r = getRT(p);
  const t = now();
  if (t < r.slideUntil + SLIDE_CD || exhausted(p) || !p.isOnGround) return;
  if (!spendSt(p, SLIDE_COST)) return;
  r.slideUntil = t;
  const { fwd } = basisFromYaw(p.getRotation().y);
  try {
    p.applyImpulse({ x: fwd.x * SLIDE_SPEED, y: 0, z: fwd.z * SLIDE_SPEED });
  } catch {
  }
  playAct(p, "slide");
  fx(p.dimension, "fendas:smoke", p.location, { color: [0.6, 0.6, 0.6, 0.5], count: 8, radius: 0.4 });
  sound(p.dimension, "mob.rabbit.jump", p.location, 0.5, 0.7);
}
function tryMantle(p) {
  const r = getRT(p);
  const t = now();
  if (t < r.mantleCdUntil || !canAct(p)) return;
  if (p.isOnGround || p.isSwimming) return;
  let v;
  try {
    v = p.getVelocity();
  } catch {
    return;
  }
  if (v.y <= 0 || v.y > 0.7) return;
  const { fwd } = basisFromYaw(p.getRotation().y);
  const loc = p.location;
  const ax = Math.floor(loc.x + fwd.x * 0.65);
  const az = Math.floor(loc.z + fwd.z * 0.65);
  try {
    const feetY = Math.floor(loc.y);
    const wallFeet = p.dimension.getBlock({ x: ax, y: feetY, z: az });
    const wallHead = p.dimension.getBlock({ x: ax, y: feetY + 1, z: az });
    const clearAbove = p.dimension.getBlock({ x: ax, y: feetY + 2, z: az });
    const headroom = p.dimension.getBlock({ x: Math.floor(loc.x), y: feetY + 2, z: Math.floor(loc.z) });
    const solid = (b) => !!b && !b.isAir && !b.isLiquid;
    if (solid(wallFeet) && solid(wallHead) && !solid(clearAbove) && !solid(headroom)) {
      if (!spendSt(p, MANTLE_COST)) return;
      r.mantleCdUntil = t + MANTLE_CD;
      p.clearVelocity();
      p.applyImpulse({ x: fwd.x * 0.35, y: 0.55, z: fwd.z * 0.35 });
      playAct(p, "mantle");
      fx(p.dimension, "fendas:mote", up(loc, 1.2), { color: COL.vento, count: 8, speed: 0.6, size: 0.09 });
    }
  } catch {
  }
}
function startCombat() {
  world11.beforeEvents.entityHurt.subscribe(onHurtBefore);
  world11.afterEvents.entityDie.subscribe((ev) => {
    const id = ev.deadEntity.id;
    system14.runTimeout(() => forgetMarks(id), 5);
  });
  world11.afterEvents.playerSwingStart.subscribe((ev) => {
    if (ev.swingSource !== "Attack") return;
    const p = ev.player;
    const d = getData(p);
    const r = getRT(p);
    const t = now();
    const heavy = p.isSneaking;
    let cost = heavy ? COST.heavy : COST.light;
    if (heavy && d.cls === "guerreiro") cost *= 0.8;
    if (!heavy && t < r.beastUntil) cost *= 0.5;
    if (heavy) {
      r.heavyUntil = t + 8;
      r.comboStep = 0;
      const mainhandHeavy = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot8.Mainhand);
      const heavyFam = weaponFamily(mainhandHeavy);
      system14.run(() => {
        const act = heavyActId(heavyFam.id);
        playAct(p, act);
        swingTrail(p, act, heavyFam.color, true);
        hitFeel(p, "heavy");
      });
    } else {
      r.heavyUntil = 0;
      const mainhand2 = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot8.Mainhand);
      const fam = weaponFamily(mainhand2);
      const gap = t - r.lastSwingTick;
      let step;
      let spam = false;
      if (r.comboStep > 0 && r.comboFamily === fam.id && t <= r.comboDeadline) {
        if (gap < fam.minGap) {
          step = r.comboStep;
          spam = true;
        } else {
          step = r.comboStep >= fam.steps ? 1 : r.comboStep + 1;
        }
      } else {
        step = 1;
      }
      r.comboStep = step;
      r.comboFamily = fam.id;
      r.lastSwingTick = t;
      r.comboDeadline = t + fam.window;
      r.pendingStep = step;
      r.pendingFamily = fam.id;
      r.pendingExpiry = t + 4;
      if (spam) cost *= 1.4;
      const big = step === fam.steps;
      const actId = big ? finisherActId(fam.id) : comboActId(fam.id, step);
      system14.run(() => {
        playAct(p, actId);
        swingTrail(p, actId, fam.color, big);
        hitFeel(p, big ? "finisher" : step > 1 ? "combo" : "light");
      });
    }
    if (exhausted(p) || !spendSt(p, cost)) r.weakUntil = now() + 8;
  });
  world11.afterEvents.playerButtonInput.subscribe((ev) => {
    const p = ev.player;
    if (ev.newButtonState !== ButtonState.Pressed) return;
    const d = getData(p);
    const r = getRT(p);
    const t = now();
    if (ev.button === InputButton.Jump) {
      if (d.dodge === "sj" && p.isSneaking) {
        tryDodge(p);
        return;
      }
      const doubleTap = t - r.lastJumpTapTick <= DOUBLE_TAP_WINDOW;
      r.lastJumpTapTick = t;
      if (doubleTap && !p.isSneaking) {
        if (p.isOnGround) tryDash(p);
        else tryAirDash(p);
      }
    }
    if (ev.button === InputButton.Sneak) {
      if (p.isSprinting) {
        trySlide(p);
        return;
      }
      if (onSneakTap(p)) return;
      if (d.dodge === "dd") {
        if (now() - r.lastSneak <= 7) {
          r.lastSneak = -100;
          tryDodge(p);
        } else r.lastSneak = now();
      }
    }
  });
  let k = 0;
  system14.runInterval(() => {
    const t = now();
    k++;
    for (const p of world11.getAllPlayers()) {
      try {
        const d = getData(p);
        const r = getRT(p);
        const ms = maxSt(d);
        const mm = maxMp(d);
        if (t - r.lastSpend >= REGEN_DELAY && !exhausted(p)) {
          let rate = stRegenPerSec(d) / 10;
          if (p.hasTag("fendas_sem_folego")) rate *= 0.7;
          r.st = Math.min(ms, r.st + rate);
        }
        r.mp = Math.min(mm, r.mp + mpRegenPerSec(d, t - r.lastCombat < 120) / 10);
        if (r.st > ms) r.st = ms;
        if (p.isOnGround) r.airDashUsed = false;
        else tryMantle(p);
        if (d.cls === "feiticeiro" && r.overcharge > 0 && t >= r.overchargeDecay) {
          r.overcharge--;
          r.overchargeDecay = t + 80;
        }
        if (k % 2 === 0) hud(p);
        if (k % 50 === 0) applyVigor(p);
        if (d.cls === "druida" && k % 20 === 0) {
          const b = p.dimension.getBlock({ x: p.location.x, y: p.location.y - 1, z: p.location.z });
          if (b && (b.typeId.includes("grass") || b.typeId.includes("leaves") || b.typeId.includes("moss"))) {
            const h = p.getComponent("minecraft:health");
            if (h && h.currentValue < h.effectiveMax) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + 1));
          }
        }
      } catch {
      }
    }
  }, 2);
}
var COST, HEAVY_MULT, WEAK_MULT, IFRAMES, REGEN_DELAY, STRAFE_X_IS_LEFT, FAM, PERFECT_WINDOW, PERFECT_REFUND, PERFECT_DMG_MULT, DOUBLE_TAP_WINDOW, DASH_COST, DASH_CD, DASH_SPEED, AIRDASH_COST, AIRDASH_SPEED, SLIDE_COST, SLIDE_CD, SLIDE_SPEED, MANTLE_COST, MANTLE_CD, DODGEABLE, marks, hurtHooks, fallHandler, falling;
var init_combat = __esm({
  "src/combat/combat.ts"() {
    "use strict";
    init_data();
    init_util();
    init_anim();
    init_feel();
    init_trails();
    init_reactions();
    init_scaling();
    init_lockon();
    init_state();
    init_oficios();
    init_hud();
    COST = { light: 12, heavy: 28, dodge: 25 };
    HEAVY_MULT = 1.6;
    WEAK_MULT = 0.3;
    IFRAMES = 8;
    REGEN_DELAY = 16;
    STRAFE_X_IS_LEFT = true;
    FAM = {
      sword: { id: "sword", steps: 4, window: 16, minGap: 4, dmgMult: [1, 1.1, 1.22, 1.5], postureAdd: [8, 9, 10, 22], animSteps: ["combo1", "combo2", "combo3", "finisher"], color: COL.branco, lungeSpeed: 0.55, sweepRadius: 2.2 },
      axe: { id: "axe", steps: 3, window: 18, minGap: 5, dmgMult: [1.15, 1.3, 1.7], postureAdd: [12, 14, 30], animSteps: ["combo1", "combo2", "finisher"], color: COL.sangue, lungeSpeed: 0.4, sweepRadius: 1.8 },
      mace: { id: "mace", steps: 2, window: 20, minGap: 6, dmgMult: [1.2, 1.8], postureAdd: [16, 34], animSteps: ["combo1", "finisher"], color: COL.sagrado, lungeSpeed: 0.3, sweepRadius: 1.6 },
      spear: { id: "spear", steps: 4, window: 14, minGap: 3, dmgMult: [1, 1.05, 1.15, 1.35], postureAdd: [6, 7, 8, 16], animSteps: ["combo1", "combo2", "combo3", "finisher"], color: COL.vento, lungeSpeed: 0.7, sweepRadius: 0 },
      trident: { id: "trident", steps: 3, window: 16, minGap: 4, dmgMult: [1.05, 1.2, 1.5], postureAdd: [10, 12, 24], animSteps: ["combo1", "combo2", "finisher"], color: COL.raio, lungeSpeed: 0.5, sweepRadius: 1.5 },
      fists: { id: "fists", steps: 4, window: 12, minGap: 3, dmgMult: [1, 1.1, 1.2, 1.4], postureAdd: [6, 7, 8, 16], animSteps: ["combo1", "combo2", "combo3", "finisher"], color: COL.esmeralda, lungeSpeed: 0.45, sweepRadius: 1.4 }
    };
    PERFECT_WINDOW = 4;
    PERFECT_REFUND = 14;
    PERFECT_DMG_MULT = 1.2;
    DOUBLE_TAP_WINDOW = 6;
    DASH_COST = 20;
    DASH_CD = 20;
    DASH_SPEED = 1.05;
    AIRDASH_COST = 22;
    AIRDASH_SPEED = 0.85;
    SLIDE_COST = 18;
    SLIDE_CD = 16;
    SLIDE_SPEED = 0.95;
    MANTLE_COST = 10;
    MANTLE_CD = 16;
    DODGEABLE = /* @__PURE__ */ new Set([
      EntityDamageCause3.entityAttack,
      EntityDamageCause3.projectile,
      EntityDamageCause3.entityExplosion,
      EntityDamageCause3.blockExplosion,
      EntityDamageCause3.magic,
      EntityDamageCause3.sonicBoom,
      EntityDamageCause3.ramAttack,
      EntityDamageCause3.maceSmash,
      EntityDamageCause3.lightning,
      EntityDamageCause3.fireworks
    ]);
    marks = /* @__PURE__ */ new Map();
    hurtHooks = [];
    fallHandler = () => {
    };
    falling = /* @__PURE__ */ new Set();
  }
});

// src/realm/mobs.ts
import { ItemStack as ItemStack7, system as system18, world as world15 } from "@minecraft/server";
function nemesisAll() {
  return worldGet("nemesis", {});
}
function nemesisSave(all) {
  worldSet("nemesis", all);
}
function createNemesis(kind) {
  const all = nemesisAll();
  const k = kind ?? rand.pick(["harpia_penhasco", "sentinela_marmore", "escavador_automato", "atirador_quartzo", "guardia_favo", "espectro_vento", "brisante"]);
  const affs = Object.keys(AFFIXES);
  const a1 = rand.pick(affs);
  const list2 = [a1];
  if (rand.chance(0.4)) {
    const a2 = rand.pick(affs.filter((x) => x !== a1));
    list2.push(a2);
  }
  const n = {
    id: "n" + Date.now().toString(36) + rand.int(0, 999),
    name: rand.pick(NAMES),
    title: rand.pick(TITLES),
    kind: k,
    rank: 1,
    affixes: list2,
    kills: [],
    defeated: false
  };
  all[n.id] = n;
  nemesisSave(all);
  return n;
}
function nemesisLabel(n) {
  return `\xA76${n.name}, ${n.title}${n.rank > 1 ? ` \xA7e[Rank ${n.rank}]` : ""}`;
}
function nemesisVictory(killer, victim) {
  if (!alive(killer)) return;
  const id = killer.getDynamicProperty("fendas:nemesis");
  if (typeof id !== "string") return;
  const all = nemesisAll();
  const n = all[id];
  if (!n) return;
  n.rank++;
  n.kills.push(victim.name);
  n.title = `Matador de ${victim.name}`;
  nemesisSave(all);
  try {
    killer.nameTag = nemesisLabel(n);
    killer.setDynamicProperty("fendas:hpmul", 4 + n.rank);
    killer.setDynamicProperty("fendas:dmgmul", 1.4 + 0.15 * n.rank);
  } catch {
  }
  broadcast(`\xA74\u2620 ${n.name} derrubou ${victim.name} e agora \xE9 conhecido como \xA76${n.name}, ${n.title}\xA74.`);
}
function spawnMob(dim2, kind, loc, extra) {
  const k = MOBS[kind];
  if (!k) return void 0;
  let e;
  try {
    e = dim2.spawnEntity(k.type, loc);
  } catch (err) {
    log("falha ao spawnar", kind, String(err));
    return void 0;
  }
  e.addTag("fendas_mob");
  if (extra?.tag) e.addTag(extra.tag);
  e.setDynamicProperty("fendas:kind", kind);
  e.setDynamicProperty("fendas:hpmul", k.hpmul * (extra?.hpmul ?? 1));
  e.setDynamicProperty("fendas:dmgmul", k.dmgmul * (extra?.dmgmul ?? 1));
  e.setDynamicProperty("fendas:postmax", k.postmax);
  try {
    e.nameTag = extra?.name ?? "\xA7f" + k.name;
  } catch {
  }
  for (const [eff, amp] of k.effects ?? []) {
    try {
      e.addEffect(eff, 2e7, { amplifier: amp, showParticles: false });
    } catch {
    }
  }
  return e;
}
function spawnNemesis(dim2, n, loc) {
  const e = spawnMob(dim2, n.kind, loc, { hpmul: 4 + n.rank, dmgmul: 1.4 + 0.15 * n.rank, tag: "fendas_nomeado", name: nemesisLabel(n) });
  if (!e) return void 0;
  e.setDynamicProperty("fendas:nemesis", n.id);
  e.setDynamicProperty("fendas:postmax", 300);
  for (const a of n.affixes) {
    try {
      if (a === "veloz") e.addEffect("speed", 2e7, { amplifier: 1, showParticles: false });
      if (a === "blindado") e.addEffect("resistance", 2e7, { amplifier: 0, showParticles: false });
    } catch {
    }
  }
  sound(dim2, "mob.wither.spawn", loc, 0.4, 1.4);
  for (const p of playersNear(dim2, loc, 48)) msg(p, `\xA76Um Nomeado surgiu: ${nemesisLabel(n)} \xA77(${n.affixes.map((a) => AFFIXES[a]).join("\xA77, ")}\xA77)`);
  return e;
}
function livingNemesisEntities(dim2) {
  try {
    return dim2.getEntities({ tags: ["fendas_nomeado"] });
  } catch {
    return [];
  }
}
function killerOf(src) {
  const d = src.damagingEntity;
  if (d && d.typeId === "minecraft:player") return d;
  return void 0;
}
function startMobs() {
  world15.afterEvents.entityDie.subscribe((ev) => {
    const dead = ev.deadEntity;
    const killer = killerOf(ev.damageSource);
    let kind = "";
    let loc;
    let dim2;
    let isNemesis;
    let isMonster = false;
    try {
      const k = dead.getDynamicProperty("fendas:kind");
      kind = typeof k === "string" ? k : "";
      const n = dead.getDynamicProperty("fendas:nemesis");
      isNemesis = typeof n === "string" ? n : void 0;
      loc = dead.location;
      dim2 = dead.dimension;
      isMonster = dead.matches({ families: ["monster"] });
    } catch {
      return;
    }
    const custom = MOBS[kind];
    if (!killer) {
      if (isNemesis) markNemesisLoose(isNemesis);
      return;
    }
    let xp = 0;
    if (custom) xp = custom.xp;
    else if (isMonster) xp = XP_DEFAULT_MONSTER;
    if (isNemesis) xp = 150;
    if (dead.typeId === "fendas:zefira") xp = 0;
    if (xp > 0) {
      addXp(killer, xp);
      for (const o of playersNear(dim2, loc, 32)) if (o.id !== killer.id) addXp(o, xp * 0.7);
    }
    const looters = sharedLooters(killer, dim2, loc);
    for (const pl of looters) {
      const got = [];
      for (const [item, ch, lo, hi] of custom?.drops ?? [])
        if (Math.random() < ch) got.push(new ItemStack7(item, lo + Math.floor(Math.random() * (hi - lo + 1))));
      if (got.length) lootFx(pl, got);
    }
    if (isNemesis) {
      const all = nemesisAll();
      const n = all[isNemesis];
      if (n) {
        n.defeated = true;
        nemesisSave(all);
        broadcast(`\xA76\u2605 ${killer.name} derrotou ${nemesisLabel(n)}\xA76!`);
      }
      for (const pl of looters) lootFx(pl, [new ItemStack7("fendas:selo_vento", 1), new ItemStack7("fendas:pena_celeste", 5 + 2 * (n?.rank ?? 1))]);
    }
    for (const h of killHooks) {
      try {
        h(killer, dead, isNemesis ? "nomeado:" + isNemesis : kind || dead.typeId);
      } catch (e) {
        log("killHook", String(e));
      }
    }
  });
  hurtHooks.push((ev) => {
    const src = ev.damageSource.damagingEntity;
    if (!src || ev.hurtEntity.typeId !== "minecraft:player") return;
    if (!src.hasTag("fendas_nomeado")) return;
    const id = src.getDynamicProperty("fendas:nemesis");
    if (typeof id !== "string") return;
    const n = nemesisAll()[id];
    if (n?.affixes.includes("vampirico")) {
      const amt = ev.damage * 0.5;
      system18.run(() => {
        if (!alive(src)) return;
        const h = src.getComponent("minecraft:health");
        if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + amt));
        particle(src.dimension, "minecraft:heart_particle", { ...src.location, y: src.location.y + 2 });
      });
    }
  });
  system18.runInterval(() => {
    for (const dimId2 of ["fendas:arquipelago", "fendas:expedicoes", "overworld"]) {
      let dim2;
      try {
        dim2 = world15.getDimension(dimId2);
      } catch {
        continue;
      }
      for (const e of livingNemesisEntities(dim2)) {
        try {
          particle(dim2, "minecraft:villager_angry", { ...e.location, y: e.location.y + 2.3 });
          const id = e.getDynamicProperty("fendas:nemesis");
          const n = typeof id === "string" ? nemesisAll()[id] : void 0;
          if (n?.affixes.includes("invocador") && now() % 200 < 20 && playersNear(dim2, e.location, 16).length) {
            for (let i = 0; i < 2; i++) spawnMob(dim2, "enxame", { x: e.location.x + rand.int(-2, 2), y: e.location.y, z: e.location.z + rand.int(-2, 2) });
          }
        } catch {
        }
      }
    }
  }, 20);
  world15.afterEvents.entityDie.subscribe((ev) => {
    const e = ev.deadEntity;
    let id, loc, dim2;
    try {
      id = e.getDynamicProperty("fendas:nemesis");
      loc = e.location;
      dim2 = e.dimension;
    } catch {
      return;
    }
    if (typeof id !== "string") return;
    const n = nemesisAll()[id];
    if (n?.affixes.includes("explosivo")) {
      system18.runTimeout(() => {
        try {
          dim2.createExplosion(loc, 3, { breaksBlocks: false });
        } catch {
        }
      }, 10);
    }
  });
}
function markNemesisLoose(_id) {
}
function sharedLooters(killer, dim2, loc) {
  const out = [killer];
  try {
    for (const o of dim2.getPlayers({ location: loc, maxDistance: 32 })) if (o.id !== killer.id) out.push(o);
  } catch {
  }
  return out;
}
function lootFx(p, items) {
  rewardItems(p, items);
  try {
    fx(p.dimension, "fendas:mote", { ...p.location, y: p.location.y + 1.2 }, { color: COL.sagrado, count: 6, speed: 0.8, size: 0.08 });
    sound(p.dimension, "random.pop", p.location, 0.4, 1.4);
  } catch {
  }
}
function rewardItems(p, items) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  for (const it of items) {
    const left = inv?.addItem(it);
    if (left) p.dimension.spawnItem(left, p.location);
  }
}
var MOBS, XP_DEFAULT_MONSTER, NAMES, TITLES, AFFIXES, killHooks;
var init_mobs = __esm({
  "src/realm/mobs.ts"() {
    "use strict";
    init_data();
    init_util();
    init_state();
    init_combat();
    MOBS = {
      gaivoto: {
        name: "Gaivoto",
        type: "minecraft:phantom",
        hpmul: 1,
        dmgmul: 1,
        postmax: 60,
        xp: 10,
        effects: [["fire_resistance", 0]],
        drops: [["fendas:pena_celeste", 0.45, 1, 2]]
      },
      brisante: {
        name: "Brisante",
        type: "minecraft:breeze",
        hpmul: 1.2,
        dmgmul: 1,
        postmax: 80,
        xp: 14,
        drops: [["fendas:cristal_brisa", 0.55, 1, 2], ["fendas:pena_celeste", 0.2, 1, 1]]
      },
      sentinela: {
        name: "Sentinela de Pedra",
        type: "minecraft:husk",
        hpmul: 2.5,
        dmgmul: 1.5,
        postmax: 220,
        xp: 18,
        effects: [["slowness", 0], ["fire_resistance", 0]],
        drops: [["fendas:pena_celeste", 0.35, 1, 2], ["minecraft:iron_ingot", 0.3, 1, 2]]
      },
      andarilho: {
        name: "Andarilho Partido",
        type: "minecraft:vindicator",
        hpmul: 1.5,
        dmgmul: 1,
        postmax: 140,
        xp: 20,
        drops: [["fendas:pena_celeste", 0.5, 1, 3]]
      },
      arqueiro_partido: {
        name: "Arqueiro Partido",
        type: "minecraft:stray",
        hpmul: 1.2,
        dmgmul: 1,
        postmax: 80,
        xp: 12,
        effects: [["fire_resistance", 0]],
        drops: [["fendas:pena_celeste", 0.3, 1, 1]]
      },
      enxame: {
        name: "Enxame",
        type: "minecraft:cave_spider",
        hpmul: 1,
        dmgmul: 0.8,
        postmax: 30,
        xp: 6,
        drops: [["minecraft:honeycomb", 0.25, 1, 1]]
      },
      // mobs de expedição
      guardiao: { name: "Guardi\xE3o das Ru\xEDnas", type: "minecraft:vindicator", hpmul: 6, dmgmul: 1.3, postmax: 300, xp: 60 },
      colosso: { name: "Colosso das Ru\xEDnas", type: "minecraft:ravager", hpmul: 2.5, dmgmul: 1.2, postmax: 500, xp: 90 },
      morto_ruina: { name: "Morto das Ru\xEDnas", type: "minecraft:zombie", hpmul: 1, dmgmul: 1, postmax: 80, xp: 8, effects: [["fire_resistance", 0]] },
      esqueleto_ruina: { name: "Atirador das Ru\xEDnas", type: "minecraft:skeleton", hpmul: 1, dmgmul: 1, postmax: 60, xp: 8, effects: [["fire_resistance", 0]] },
      // ---------- v0.11 "O Mundo Vivo": roster de inimigos do Overworld (art_enemies.py) ----------
      // hpmul/dmgmul ficam em 1: HP/dano real já vêm do BP; dano melee real é aplicado pelo
      // script (world/enemies.ts), não pelo minecraft:attack vanilla (zerado no BP de propósito).
      bandido_raso: { name: "Bandido Raso", type: "fendas:bandido_raso", hpmul: 1, dmgmul: 1, postmax: 60, xp: 8 },
      bandido_arqueiro: { name: "Bandido Arqueiro", type: "fendas:bandido_arqueiro", hpmul: 1, dmgmul: 0.9, postmax: 50, xp: 8 },
      capitao_bandido: { name: "Capit\xE3o Bandido", type: "fendas:capitao_bandido", hpmul: 1, dmgmul: 1.3, postmax: 300, xp: 60 },
      cultista_iniciado: { name: "Cultista Iniciado", type: "fendas:cultista_iniciado", hpmul: 1, dmgmul: 0.8, postmax: 50, xp: 8 },
      fanatico_adaga: { name: "Fan\xE1tico Ritual", type: "fendas:fanatico_adaga", hpmul: 1, dmgmul: 1.1, postmax: 60, xp: 10 },
      cleriga_corrompida: { name: "Cl\xE9riga Corrompida", type: "fendas:cleriga_corrompida", hpmul: 1, dmgmul: 1.2, postmax: 320, xp: 70 },
      alcateia_sombra: { name: "Alcateia de Sombra", type: "fendas:alcateia_sombra", hpmul: 1, dmgmul: 1, postmax: 50, xp: 9 },
      verme_dunas: { name: "Verme das Dunas", type: "fendas:verme_dunas", hpmul: 1, dmgmul: 1.1, postmax: 70, xp: 12 },
      urso_musgo: { name: "Urso-Musgo", type: "fendas:urso_musgo", hpmul: 1, dmgmul: 1.2, postmax: 160, xp: 20 },
      guardiao_gelo: { name: "Guardi\xE3o de Gelo", type: "fendas:guardiao_gelo", hpmul: 1, dmgmul: 1.3, postmax: 340, xp: 75 },
      devorador_selva: { name: "Devorador da Selva", type: "fendas:devorador_selva", hpmul: 1, dmgmul: 1.3, postmax: 320, xp: 75 },
      rei_sitiado: { name: "O Rei Sitiado", type: "fendas:rei_sitiado", hpmul: 1, dmgmul: 1.4, postmax: 600, xp: 200 },
      // ---------- v0.11: Bestiário próprio do Arquipélago (art_bestiario.py) — substitui os ----------
      // reskins vanilla (gaivoto/sentinela/andarilho/arqueiro_partido/enxame) nos rosters das ilhas.
      // hpmul/dmgmul ficam em 1 pelo mesmo motivo do roster do Overworld: HP/dano reais já vêm do BP
      // (art_bestiario.py), a IA/dano de verdade é scriptada em world/enemies.ts.
      gralha_tempestade: { name: "Gralha-Tempestade", type: "fendas:gralha_tempestade", hpmul: 1, dmgmul: 1, postmax: 50, xp: 10, drops: [["fendas:pena_celeste", 0.45, 1, 2]] },
      harpia_penhasco: { name: "Harpia do Penhasco", type: "fendas:harpia_penhasco", hpmul: 1, dmgmul: 1, postmax: 140, xp: 22, drops: [["fendas:pena_celeste", 0.5, 1, 3], ["fendas:cristal_brisa", 0.15, 1, 1]] },
      matriarca_ninho: { name: "Matriarca do Ninho", type: "fendas:matriarca_ninho", hpmul: 1, dmgmul: 1, postmax: 400, xp: 90, drops: [["fendas:pena_celeste", 1, 3, 5], ["fendas:cristal_brisa", 1, 1, 2], ["fendas:selo_vento", 1, 1, 1]] },
      sentinela_marmore: { name: "Sentinela de M\xE1rmore", type: "fendas:sentinela_marmore", hpmul: 1, dmgmul: 1, postmax: 200, xp: 16, drops: [["fendas:pena_celeste", 0.35, 1, 2], ["minecraft:iron_ingot", 0.3, 1, 2]] },
      atirador_quartzo: { name: "Atirador de Quartzo", type: "fendas:atirador_quartzo", hpmul: 1, dmgmul: 1, postmax: 60, xp: 12, drops: [["fendas:pena_celeste", 0.3, 1, 1], ["fendas:cristal_brisa", 0.1, 1, 1]] },
      escavador_automato: { name: "Escavador Aut\xF4mato", type: "fendas:escavador_automato", hpmul: 1, dmgmul: 1, postmax: 180, xp: 22, drops: [["fendas:pena_celeste", 0.5, 1, 3]] },
      vagoneta_devoradora: { name: "Vagoneta Devoradora", type: "fendas:vagoneta_devoradora", hpmul: 1, dmgmul: 1, postmax: 350, xp: 85, drops: [["minecraft:iron_ingot", 0.6, 1, 2], ["minecraft:gold_ingot", 0.3, 1, 1], ["fendas:cristal_brisa", 1, 1, 2], ["fendas:selo_vento", 1, 1, 1]] },
      zangao_celestial: { name: "Zang\xE3o Celestial", type: "fendas:zangao_celestial", hpmul: 1, dmgmul: 1, postmax: 30, xp: 6, drops: [["minecraft:honeycomb", 0.25, 1, 1]] },
      guardia_favo: { name: "Guardi\xE3 do Favo", type: "fendas:guardia_favo", hpmul: 1, dmgmul: 1, postmax: 150, xp: 20, drops: [["minecraft:honeycomb", 0.4, 1, 2], ["fendas:pena_celeste", 0.25, 1, 1]] },
      rainha_mel_cristal: { name: "Rainha de Mel-Cristal", type: "fendas:rainha_mel_cristal", hpmul: 1, dmgmul: 1, postmax: 450, xp: 100, drops: [["fendas:pena_celeste", 1, 4, 6], ["fendas:cristal_brisa", 1, 2, 3], ["fendas:selo_vento", 1, 1, 1]] },
      espectro_vento: { name: "Espectro do Vento", type: "fendas:espectro_vento", hpmul: 1, dmgmul: 1, postmax: 120, xp: 18, drops: [["fendas:cristal_brisa", 0.35, 1, 1], ["fendas:pena_celeste", 0.25, 1, 1]] }
    };
    XP_DEFAULT_MONSTER = 8;
    NAMES = ["Krag", "Velha Ossa", "Murm\xFArio", "Tarrasco", "Brenna", "Vulto", "Gorvak", "Sibila", "Dente-Torto", "Askel", "Moira", "Rasgo", "Ferrugem", "Halda", "Cinzento"];
    TITLES = ["o Asa-Quebrada", "a Faminta", "o Sem-Rosto", "Quebra-Pontes", "a Tempestuosa", "o Eco do Vazio", "M\xE3o-de-Ferro", "o \xDAltimo Vigia", "a Que N\xE3o Cai"];
    AFFIXES = {
      veloz: "\xA7bVeloz",
      blindado: "\xA77Blindado",
      vampirico: "\xA74Vamp\xEDrico",
      explosivo: "\xA7cExplosivo",
      invocador: "\xA75Invocador"
    };
    killHooks = [];
  }
});

// src/realm/islands_v2.ts
import { BlockVolume, ItemStack as ItemStack8 } from "@minecraft/server";
function edgeFactor(a, ph, jag, jag2, jag3) {
  return 1 + jag * Math.sin(a * 3 + ph) + jag2 * Math.sin(a * 7 + ph * 2) + jag3 * Math.sin(a * 11 - ph);
}
function placeChest(dim2, pos, items, r) {
  try {
    dim2.setBlockType(pos, "minecraft:chest");
    const b = dim2.getBlock(pos);
    const inv = b?.getComponent("minecraft:inventory")?.container;
    if (!inv) return;
    const slots2 = [...items];
    for (let i = slots2.length - 1; i > 0; i--) {
      const j = r.int(0, i);
      [slots2[i], slots2[j]] = [slots2[j], slots2[i]];
    }
    let slot = 0;
    for (const [id, amt] of slots2) {
      try {
        inv.setItem(slot++, new ItemStack8(id, amt));
      } catch {
      }
    }
  } catch (e) {
    log("ba\xFA falhou", String(e));
  }
}
function makePeaks(is, tag, n, hLo, hHi, radLo, radHi, spread = 0.6) {
  const r = rng(hashStr(is.id + ":" + tag));
  const m = Math.round(is.r * spread);
  return Array.from({ length: n }, () => ({
    dx: r.int(-m, m),
    dz: r.int(-m, m),
    h: r.int(hLo, hHi),
    rad: r.int(radLo, radHi)
  }));
}
function peakBump(dx, dz, peaks) {
  let s = 0;
  for (const pk of peaks) {
    const dd = Math.hypot(dx - pk.dx, dz - pk.dz);
    if (dd < pk.rad * 2.4) s += pk.h * Math.exp(-(dd * dd) / (2 * pk.rad * pk.rad));
  }
  return s;
}
function* ninhoTerrain(dim2, is, peaks) {
  const seed = hashStr(is.id);
  const ph = seed % 1e3 / 159;
  const R = Math.ceil(is.r * 1.25);
  let n = 0;
  for (let dx = -R; dx <= R; dx++) {
    for (let dz = -R; dz <= R; dz++) {
      const a = Math.atan2(dz, dx);
      const edge = edgeFactor(a, ph, 0.22, 0.12, 0.06);
      const d = Math.hypot(dx, dz) / is.r;
      if (d > edge) continue;
      const base2 = 1.6 * Math.sin(dx * 0.22 + ph) * Math.cos(dz * 0.19 - ph);
      const bump = base2 + peakBump(dx, dz, peaks);
      const top = is.c.y + Math.round(bump);
      const k = 1 - d / edge;
      const noise = ((Math.sin(dx * 1.7 + ph) + Math.cos(dz * 1.3 - ph)) * 0.5 + 1) * 2;
      const depth = Math.max(1, Math.round(is.depth * Math.pow(k, 0.6) + noise));
      const bottom = top - depth;
      const x = is.c.x + dx, z = is.c.z + dz;
      const cliffy = bump > 7;
      const under = cliffy ? "minecraft:cobblestone" : "fendas:cloudstone";
      const topBlk = cliffy ? Math.floor(Math.abs(dx * 3 + dz)) % 4 === 0 ? "minecraft:mossy_cobblestone" : "minecraft:stone" : "fendas:celestial_turf";
      if (bottom <= top - 4) dim2.fillBlocks(new BlockVolume({ x, y: bottom, z }, { x, y: top - 4, z }), "fendas:cloudstone");
      dim2.fillBlocks(new BlockVolume({ x, y: Math.max(bottom, top - 3), z }, { x, y: top - 1, z }), under);
      dim2.setBlockType({ x, y: top, z }, topBlk);
      if (++n % 30 === 0) yield;
    }
  }
}
function topYAt(dim2, x, z, fallback) {
  try {
    const b = dim2.getTopmostBlock({ x, z });
    if (b) return b.y;
  } catch {
  }
  return fallback;
}
function* ninhoFeatures(dim2, is, peaks) {
  const r = rng(hashStr(is.id + ":feat"));
  let n = 0;
  const top3 = [...peaks].sort((p, q) => q.h - p.h).slice(0, 3);
  for (const pk of top3) {
    const cx = is.c.x + pk.dx, cz = is.c.z + pk.dz;
    const cy = topYAt(dim2, cx, cz, is.c.y);
    const rad = Math.min(5, Math.max(3, Math.round(pk.rad * 0.6)));
    for (let dx = -rad; dx <= rad; dx++) {
      for (let dz = -rad; dz <= rad; dz++) {
        const dd = Math.hypot(dx, dz);
        if (dd > rad) continue;
        const x = cx + dx, z = cz + dz;
        const y = topYAt(dim2, x, z, cy);
        if (dd > rad - 1.3) dim2.setBlockType({ x, y, z }, "minecraft:hay_block");
        else if (y === cy || Math.abs(y - cy) <= 2) dim2.setBlockType({ x, y, z }, "minecraft:dirt");
        if (++n % 25 === 0) yield;
      }
    }
    for (let i = 0; i < 3; i++) {
      const a = r.next() * Math.PI * 2;
      const rr = r.next() * (rad - 1.5);
      const x = cx + Math.round(Math.cos(a) * rr), z = cz + Math.round(Math.sin(a) * rr);
      try {
        dim2.setBlockType({ x, y: cy + 1, z }, "minecraft:turtle_egg");
      } catch {
      }
    }
    for (let i = 0; i < 4; i++) {
      const a = r.next() * Math.PI * 2;
      const rr = r.next() * rad;
      const x = cx + Math.round(Math.cos(a) * rr), z = cz + Math.round(Math.sin(a) * rr);
      try {
        dim2.setBlockType({ x, y: cy + 1, z }, "minecraft:white_carpet");
      } catch {
      }
    }
    yield;
  }
  const archCount = 4;
  for (let i = 0; i < archCount; i++) {
    const a = i / archCount * Math.PI * 2 + r.next();
    const rr = is.r * (0.55 + r.next() * 0.3);
    const cx = is.c.x + Math.round(Math.cos(a) * rr), cz = is.c.z + Math.round(Math.sin(a) * rr);
    const cy = topYAt(dim2, cx, cz, is.c.y) + 1;
    const dirX = -Math.sin(a), dirZ = Math.cos(a);
    const w = 3;
    const broken = r.chance(0.6);
    for (let h = 0; h < 5; h++) {
      for (const s of [-1, 1]) {
        const x = Math.round(cx + dirX * w * s), z = Math.round(cz + dirZ * w * s);
        dim2.setBlockType({ x, y: cy + h, z }, "minecraft:cobblestone_wall");
      }
    }
    if (!broken) {
      for (let s = -1; s <= 1; s++) {
        const x = Math.round(cx + dirX * w * s * 0.6), z = Math.round(cz + dirZ * w * s * 0.6);
        dim2.setBlockType({ x, y: cy + 5, z }, "minecraft:mossy_cobblestone");
      }
    } else {
      const x = Math.round(cx + dirX * w * -0.4), z = Math.round(cz + dirZ * w * -0.4);
      dim2.setBlockType({ x, y: cy + 5, z }, "minecraft:mossy_cobblestone");
    }
    yield;
  }
  for (let i = 0; i < 10; i++) {
    const a = r.next() * Math.PI * 2;
    const rr = r.next() * is.r * 0.85;
    const x = is.c.x + Math.round(Math.cos(a) * rr), z = is.c.z + Math.round(Math.sin(a) * rr);
    const y = topYAt(dim2, x, z, is.c.y);
    try {
      dim2.setBlockType({ x, y: y + 1, z }, r.chance(0.5) ? "minecraft:white_carpet" : "fendas:feather_grass");
    } catch {
    }
    if (++n % 20 === 0) yield;
  }
  const summit = top3[0];
  if (summit) {
    const cx = is.c.x + summit.dx, cz = is.c.z + summit.dz;
    const cy = topYAt(dim2, cx, cz, is.c.y);
    const chestPos = { x: cx + 2, y: cy - 3, z: cz + 1 };
    try {
      dim2.fillBlocks(new BlockVolume({ x: chestPos.x - 1, y: chestPos.y, z: chestPos.z - 1 }, { x: chestPos.x + 1, y: chestPos.y + 2, z: chestPos.z + 1 }), "minecraft:air");
    } catch {
    }
    placeChest(dim2, chestPos, [
      ["minecraft:feather", 12],
      ["minecraft:string", 6],
      ["minecraft:arrow", 16],
      ["minecraft:emerald", 3],
      ["minecraft:bone", 4]
    ], r);
  }
  yield;
}
function* buildNinho(dim2, is) {
  const peaks = makePeaks(is, "peaks", 6, 14, 26, 5, 9, 0.55);
  yield* ninhoTerrain(dim2, is, peaks);
  yield* ninhoFeatures(dim2, is, peaks);
  yield* flourish(dim2, is);
}
function* minaTerrain(dim2, is, peaks) {
  const seed = hashStr(is.id);
  const ph = seed % 1e3 / 159;
  const R = Math.ceil(is.r * 1.25);
  let n = 0;
  for (let dx = -R; dx <= R; dx++) {
    for (let dz = -R; dz <= R; dz++) {
      const a = Math.atan2(dz, dx);
      const edge = edgeFactor(a, ph, 0.18, 0.1, 0.05);
      const d = Math.hypot(dx, dz) / is.r;
      if (d > edge) continue;
      const base2 = 1.1 * Math.sin(dx * 0.2 + ph) * Math.cos(dz * 0.24 - ph);
      const bump = base2 + peakBump(dx, dz, peaks);
      const top = is.c.y + Math.round(bump);
      const k = 1 - d / edge;
      const noise = ((Math.sin(dx * 1.5 + ph) + Math.cos(dz * 1.4 - ph)) * 0.5 + 1) * 2.5;
      const depth = Math.max(1, Math.round(is.depth * Math.pow(k, 0.55) + noise));
      const bottom = top - depth;
      const x = is.c.x + dx, z = is.c.z + dz;
      if (bottom <= top - 3) dim2.fillBlocks(new BlockVolume({ x, y: bottom, z }, { x, y: top - 3, z }), "minecraft:tuff");
      dim2.fillBlocks(new BlockVolume({ x, y: Math.max(bottom, top - 2), z }, { x, y: top - 1, z }), "minecraft:stone");
      const topBlk = bump > 6 ? "minecraft:andesite" : d > edge * 0.8 ? "fendas:celestial_turf" : "minecraft:stone";
      dim2.setBlockType({ x, y: top, z }, topBlk);
      if (++n % 30 === 0) yield;
    }
  }
}
function* carveTunnel(dim2, pts, rad, lanternEvery) {
  let step = 0;
  for (let i = 0; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1];
    const d = Math.hypot(b.x - a.x, b.y - a.y, b.z - a.z);
    const steps = Math.max(1, Math.round(d));
    for (let s = 0; s <= steps; s++) {
      const t = s / steps;
      const px = a.x + (b.x - a.x) * t, py = a.y + (b.y - a.y) * t, pz = a.z + (b.z - a.z) * t;
      const cx = Math.round(px), cy = Math.round(py), cz = Math.round(pz);
      for (let ox = -rad; ox <= rad; ox++)
        for (let oy = -rad; oy <= rad + 1; oy++)
          for (let oz = -rad; oz <= rad; oz++) {
            if (ox * ox + oy * oy + oz * oz > rad * rad + 1) continue;
            try {
              dim2.setBlockType({ x: cx + ox, y: cy + oy, z: cz + oz }, "minecraft:air");
            } catch {
            }
          }
      try {
        dim2.setBlockType({ x: cx, y: cy - rad, z: cz }, "minecraft:spruce_planks");
      } catch {
      }
      if (step % lanternEvery === 0) {
        try {
          dim2.setBlockType({ x: cx + rad, y: cy, z: cz }, "minecraft:lantern");
        } catch {
        }
      }
      if (step % 3 === 0) {
        try {
          dim2.setBlockType({ x: cx, y: cy - rad + 1, z: cz }, "minecraft:rail");
        } catch {
        }
      }
      step++;
      if (step % 14 === 0) yield;
    }
  }
}
function* minaFeatures(dim2, is, peaks) {
  const r = rng(hashStr(is.id + ":feat"));
  const entAngle = Math.atan2(is.c.z - 0, is.c.x - 0) + Math.PI;
  const ex = is.c.x + Math.round(Math.cos(entAngle) * is.r * 0.82);
  const ez = is.c.z + Math.round(Math.sin(entAngle) * is.r * 0.82);
  const ey = topYAt(dim2, ex, ez, is.c.y) - 2;
  for (let h = 0; h < 4; h++) {
    try {
      dim2.setBlockType({ x: ex, y: ey + h, z: ez + 2 }, "minecraft:scaffolding");
      dim2.setBlockType({ x: ex, y: ey + h, z: ez - 2 }, "minecraft:scaffolding");
    } catch {
    }
  }
  yield;
  const waypoints = [{ x: ex, y: ey, z: ez }];
  const legs = 5;
  for (let i = 1; i <= legs; i++) {
    const t = i / legs;
    const wx = ex + (is.c.x - ex) * t * 0.9 + r.int(-4, 4);
    const wz = ez + (is.c.z - ez) * t * 0.9 + r.int(-4, 4);
    const wy = ey - Math.round(is.depth * 0.6 * t);
    waypoints.push({ x: wx, y: wy, z: wz });
  }
  yield* carveTunnel(dim2, waypoints, 2, 6);
  const end = waypoints[waypoints.length - 1];
  const camR = 7;
  let n = 0;
  for (let ox = -camR; ox <= camR; ox++)
    for (let oy = -camR + 1; oy <= camR - 2; oy++)
      for (let oz = -camR; oz <= camR; oz++) {
        if (ox * ox + oy * oy + oz * oz > camR * camR) continue;
        try {
          dim2.setBlockType({ x: end.x + ox, y: end.y + oy, z: end.z + oz }, "minecraft:air");
        } catch {
        }
        if (++n % 200 === 0) yield;
      }
  for (let i = 0; i < 24; i++) {
    const a = r.next() * Math.PI * 2;
    const el = r.next() * Math.PI - Math.PI / 2;
    const rr = camR - r.int(0, 1);
    const x = Math.round(end.x + Math.cos(a) * Math.cos(el) * rr);
    const y = Math.round(end.y + Math.sin(el) * rr);
    const z = Math.round(end.z + Math.sin(a) * Math.cos(el) * rr);
    const ore = r.pick(MINA_ORES);
    try {
      const b = dim2.getBlock({ x, y, z });
      if (b && (b.typeId === "minecraft:tuff" || b.typeId === "minecraft:stone")) b.setType(ore);
    } catch {
    }
    if (i % 8 === 0) yield;
  }
  try {
    dim2.setBlockType({ x: end.x, y: end.y + camR - 3, z: end.z }, "minecraft:lantern");
  } catch {
  }
  placeChest(dim2, { x: end.x + 1, y: end.y - camR + 3, z: end.z }, [
    ["minecraft:raw_iron", 6],
    ["minecraft:raw_copper", 6],
    ["minecraft:raw_gold", 3],
    ["minecraft:lapis_lazuli", 8],
    ["minecraft:diamond", 1],
    ["minecraft:redstone", 6]
  ], r);
  yield;
  for (let i = 0; i < 45; i++) {
    const a = r.next() * Math.PI * 2;
    const rr = r.next() * is.r * 0.9;
    const dx = Math.round(Math.cos(a) * rr), dz = Math.round(Math.sin(a) * rr);
    const topY = topYAt(dim2, is.c.x + dx, is.c.z + dz, is.c.y);
    const y = topY - r.int(3, Math.min(20, is.depth - 3));
    const ore = r.pick(MINA_ORES);
    for (let j = 0; j < r.int(2, 4); j++) {
      const p = { x: is.c.x + dx + r.int(-1, 1), y: y + r.int(-1, 1), z: is.c.z + dz + r.int(-1, 1) };
      try {
        const b = dim2.getBlock(p);
        if (b && (b.typeId === "minecraft:tuff" || b.typeId === "minecraft:stone")) b.setType(ore);
      } catch {
      }
    }
    if (i % 10 === 0) yield;
  }
  const top = [...peaks].sort((p, q) => q.h - p.h)[0];
  if (top) {
    const cx = is.c.x + top.dx, cz = is.c.z + top.dz;
    const cy = topYAt(dim2, cx, cz, is.c.y);
    for (let h = 1; h <= 4; h++) dim2.setBlockType({ x: cx, y: cy + h, z: cz }, "minecraft:cobblestone_wall");
    dim2.setBlockType({ x: cx, y: cy + 5, z: cz }, "minecraft:lantern");
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) dim2.setBlockType({ x: cx + dx, y: cy + 1, z: cz + dz }, "minecraft:spruce_fence");
  }
  yield;
}
function* buildMina(dim2, is) {
  const peaks = makePeaks(is, "peaks", 3, 10, 18, 7, 11, 0.45);
  yield* minaTerrain(dim2, is, peaks);
  yield* minaFeatures(dim2, is, peaks);
  yield* flourish(dim2, is);
}
function* colmeiasTerrain(dim2, is, peaks) {
  const seed = hashStr(is.id);
  const ph = seed % 1e3 / 159;
  const R = Math.ceil(is.r * 1.25);
  let n = 0;
  for (let dx = -R; dx <= R; dx++) {
    for (let dz = -R; dz <= R; dz++) {
      const a = Math.atan2(dz, dx);
      const edge = edgeFactor(a, ph, 0.16, 0.08, 0.04);
      const d = Math.hypot(dx, dz) / is.r;
      if (d > edge) continue;
      const base2 = 0.9 * Math.sin(dx * 0.18 + ph) * Math.cos(dz * 0.21 - ph);
      const bump = base2 + peakBump(dx, dz, peaks) * 0.6;
      const top = is.c.y + Math.round(bump);
      const k = 1 - d / edge;
      const noise = ((Math.sin(dx * 1.6 + ph) + Math.cos(dz * 1.2 - ph)) * 0.5 + 1) * 1.5;
      const depth = Math.max(1, Math.round(is.depth * Math.pow(k, 0.65) + noise));
      const bottom = top - depth;
      const x = is.c.x + dx, z = is.c.z + dz;
      if (bottom <= top - 4) dim2.fillBlocks(new BlockVolume({ x, y: bottom, z }, { x, y: top - 4, z }), "fendas:cloudstone");
      dim2.fillBlocks(new BlockVolume({ x, y: Math.max(bottom, top - 3), z }, { x, y: top - 1, z }), "fendas:cloudstone");
      dim2.setBlockType({ x, y: top, z }, "fendas:celestial_turf");
      if (++n % 30 === 0) yield;
    }
  }
}
function* hiveDome(dim2, cx, cy, cz, rad) {
  let n = 0;
  for (let dx = -rad; dx <= rad; dx++)
    for (let dy = 0; dy <= rad; dy++)
      for (let dz = -rad; dz <= rad; dz++) {
        const dd = Math.sqrt(dx * dx + dy * dy * 1.3 + dz * dz);
        if (dd > rad || dd < rad - 1.6) continue;
        try {
          dim2.setBlockType({ x: cx + dx, y: cy + dy, z: cz + dz }, "minecraft:honeycomb_block");
        } catch {
        }
        if (++n % 60 === 0) yield;
      }
  for (const [dx, dz] of [[rad - 1, 0], [-(rad - 1), 0], [0, rad - 1], [0, -(rad - 1)]]) {
    try {
      dim2.setBlockType({ x: cx + dx, y: cy + Math.round(rad * 0.5), z: cz + dz }, "minecraft:beehive");
      dim2.setBlockType({ x: cx + dx, y: cy + Math.round(rad * 0.5) - 1, z: cz + dz }, "minecraft:honey_block");
    } catch {
    }
  }
  yield;
}
function* colmeiasFeatures(dim2, is, peaks) {
  const r = rng(hashStr(is.id + ":feat"));
  const flowers = ["minecraft:poppy", "minecraft:dandelion", "minecraft:cornflower", "minecraft:oxeye_daisy", "minecraft:azure_bluet", "fendas:starflower"];
  let n = 0;
  for (let i = 0; i < Math.round(is.r * is.r * 0.28); i++) {
    const a = r.next() * Math.PI * 2;
    const rr = r.next() * is.r * 0.92;
    const x = is.c.x + Math.round(Math.cos(a) * rr), z = is.c.z + Math.round(Math.sin(a) * rr);
    const y = topYAt(dim2, x, z, is.c.y);
    try {
      const b = dim2.getBlock({ x, y: y + 1, z });
      if (b && b.typeId === "minecraft:air") b.setType(r.chance(0.35) ? r.pick(flowers) : "fendas:feather_grass");
    } catch {
    }
    if (++n % 30 === 0) yield;
  }
  const top2 = [...peaks].sort((p, q) => q.h - p.h).slice(0, 2);
  for (const pk of top2) {
    const cx = is.c.x + pk.dx, cz = is.c.z + pk.dz;
    const cy = topYAt(dim2, cx, cz, is.c.y);
    yield* hiveDome(dim2, cx, cy + 1, cz, Math.max(4, Math.min(7, Math.round(pk.rad * 0.7))));
  }
  if (top2[0]) {
    const cx = is.c.x + top2[0].dx + 6, cz = is.c.z + top2[0].dz + 6;
    const cy = topYAt(dim2, cx, cz, is.c.y);
    try {
      dim2.fillBlocks(new BlockVolume({ x: cx - 1, y: cy, z: cz - 1 }, { x: cx + 1, y: cy, z: cz + 1 }), "minecraft:honey_block");
    } catch {
    }
  }
  yield;
  const ca = r.next() * Math.PI * 2;
  const crx = is.c.x + Math.round(Math.cos(ca) * is.r * 0.55);
  const crz = is.c.z + Math.round(Math.sin(ca) * is.r * 0.55);
  const topCr = topYAt(dim2, crx, crz, is.c.y);
  const cry = topCr - r.int(5, 8);
  const camR = 6;
  n = 0;
  for (let ox = -camR; ox <= camR; ox++)
    for (let oy = -camR; oy <= camR; oy++)
      for (let oz = -camR; oz <= camR; oz++) {
        const dd = Math.hypot(ox, oy, oz);
        if (dd > camR) continue;
        const p = { x: crx + ox, y: cry + oy, z: crz + oz };
        try {
          if (dd > camR - 1.4) dim2.setBlockType(p, r.chance(0.3) ? "minecraft:amethyst_block" : "minecraft:calcite");
          else dim2.setBlockType(p, "minecraft:air");
        } catch {
        }
        if (++n % 150 === 0) yield;
      }
  for (let i = 0; i < 10; i++) {
    const a = r.next() * Math.PI * 2;
    const el = r.next() * Math.PI - Math.PI / 2;
    const rr = camR - 2;
    const p = {
      x: Math.round(crx + Math.cos(a) * Math.cos(el) * rr),
      y: Math.round(cry + Math.sin(el) * rr),
      z: Math.round(crz + Math.sin(a) * Math.cos(el) * rr)
    };
    try {
      dim2.setBlockType(p, r.chance(0.4) ? "minecraft:large_amethyst_bud" : "minecraft:medium_amethyst_bud");
    } catch {
    }
  }
  try {
    dim2.setBlockType({ x: crx, y: cry + camR - 2, z: crz }, "minecraft:glowstone");
  } catch {
  }
  placeChest(dim2, { x: crx, y: cry - 1, z: crz }, [
    ["minecraft:honeycomb", 6],
    ["minecraft:honey_bottle", 4],
    ["minecraft:amethyst_shard", 6],
    ["minecraft:glow_berries", 8]
  ], r);
  yield;
}
function* buildColmeias(dim2, is) {
  const peaks = makePeaks(is, "peaks", 3, 8, 13, 6, 10, 0.45);
  yield* colmeiasTerrain(dim2, is, peaks);
  yield* colmeiasFeatures(dim2, is, peaks);
  yield* flourish(dim2, is);
}
function* flourish(dim2, is) {
  const r = rng(hashStr(is.id + ":flourish2"));
  let n = 0;
  for (let i = 0; i < Math.round(is.r * 0.6); i++) {
    const a = r.next() * Math.PI * 2;
    const rr = r.next() * is.r * 0.85;
    const dx = Math.round(Math.cos(a) * rr), dz = Math.round(Math.sin(a) * rr);
    const x = is.c.x + dx, z = is.c.z + dz;
    const y = topYAt(dim2, x, z, is.c.y);
    try {
      const b = dim2.getBlock({ x, y: y + 1, z });
      if (b && b.typeId === "minecraft:air") b.setType(r.chance(0.3) ? "fendas:starflower" : "fendas:feather_grass");
    } catch {
    }
    if (++n % 20 === 0) yield;
  }
  for (let i = 0; i < Math.max(2, Math.round(is.r / 5)); i++) {
    const a = r.next() * Math.PI * 2;
    const rr = r.next() * is.r * 0.9;
    const dx = Math.round(Math.cos(a) * rr), dz = Math.round(Math.sin(a) * rr);
    const x = is.c.x + dx, z = is.c.z + dz;
    const topY = topYAt(dim2, x, z, is.c.y);
    const y = topY - is.depth - 2 - Math.floor(r.next() * 4);
    try {
      dim2.setBlockType({ x, y, z }, "fendas:cloud_block");
    } catch {
    }
    if (++n % 10 === 0) yield;
  }
}
function* buildRuinIslet(dim2, is) {
  const seed = hashStr(is.id);
  const ph = seed % 1e3 / 159;
  const r = rng(hashStr(is.id + ":feat"));
  const R = Math.ceil(is.r * 1.25);
  let n = 0;
  for (let dx = -R; dx <= R; dx++) {
    for (let dz = -R; dz <= R; dz++) {
      const a = Math.atan2(dz, dx);
      const edge = edgeFactor(a, ph, 0.18, 0.1, 0);
      const d = Math.hypot(dx, dz) / is.r;
      if (d > edge) continue;
      const top = is.c.y + Math.round(0.8 * Math.sin(dx * 0.4 + ph));
      const k = 1 - d / edge;
      const depth = Math.max(1, Math.round(is.depth * Math.pow(k, 0.7)));
      const bottom = top - depth;
      const x = is.c.x + dx, z = is.c.z + dz;
      if (bottom <= top - 3) dim2.fillBlocks(new BlockVolume({ x, y: bottom, z }, { x, y: top - 3, z }), "fendas:cloudstone");
      dim2.fillBlocks(new BlockVolume({ x, y: Math.max(bottom, top - 2), z }, { x, y: top - 1, z }), "minecraft:mossy_stone_bricks");
      dim2.setBlockType({ x, y: top, z }, "fendas:celestial_turf");
      if (++n % 30 === 0) yield;
    }
  }
  for (let i = 0; i < 3; i++) {
    const a = i / 3 * Math.PI * 2;
    const cx = is.c.x + Math.round(Math.cos(a) * is.r * 0.45);
    const cz = is.c.z + Math.round(Math.sin(a) * is.r * 0.45);
    const cy = topYAt(dim2, cx, cz, is.c.y);
    const h = r.int(1, 4);
    for (let y = 1; y <= h; y++) {
      try {
        dim2.setBlockType({ x: cx, y: cy + y, z: cz }, "minecraft:mossy_stone_bricks");
      } catch {
      }
    }
    try {
      dim2.setBlockType({ x: cx, y: cy + h + 1, z: cz }, "minecraft:stone_brick_slab");
    } catch {
    }
  }
  const chestPos = { x: is.c.x, y: topYAt(dim2, is.c.x, is.c.z, is.c.y) + 1, z: is.c.z };
  placeChest(dim2, chestPos, [["minecraft:emerald", 4], ["minecraft:iron_ingot", 5], ["minecraft:experience_bottle", 3]], r);
  yield;
}
function* buildBridge(dim2, a, b) {
  const d = Math.hypot(b.x - a.x, b.z - a.z);
  const steps = Math.max(2, Math.round(d / 2.5));
  let n = 0;
  for (let i = 0; i <= steps; i++) {
    const t = i / steps;
    const x = Math.round(a.x + (b.x - a.x) * t);
    const z = Math.round(a.z + (b.z - a.z) * t);
    const y = Math.round(a.y + (b.y - a.y) * t - Math.sin(t * Math.PI) * 3);
    try {
      dim2.setBlockType({ x, y, z }, "fendas:cloudstone_bricks");
      if (i % 2 === 0) dim2.setBlockType({ x, y: y + 1, z }, "minecraft:chain");
    } catch {
    }
    if (++n % 8 === 0) yield;
  }
}
var NINHO, MINA, COLMEIAS, RUINA1, RUINA2, NEW_ISLANDS, BRIDGE_PAIRS, MINA_ORES, ISLAND_BUILDERS;
var init_islands_v2 = __esm({
  "src/realm/islands_v2.ts"() {
    "use strict";
    init_util();
    NINHO = {
      id: "ninho",
      name: "Ninho Partido",
      c: { x: 112, y: 128, z: -42 },
      r: 34,
      depth: 30,
      kind: "recurso",
      // v0.11: bestiário próprio do Arquipélago substitui o reskin vanilla (gaivoto) — ver
      // docs/concept/bestiario_arquipelago.md. espectro_vento é roaming raro, entra com peso baixo
      // em todas as ilhas de recurso (não tem ilha fixa).
      mobs: [["gralha_tempestade", 3], ["harpia_penhasco", 1], ["brisante", 2], ["espectro_vento", 1]],
      trees: ["minecraft:birch_tree_feature"],
      ores: 0
    };
    MINA = {
      id: "mina",
      name: "Mina Flutuante",
      c: { x: -112, y: 118, z: -52 },
      r: 36,
      depth: 42,
      kind: "recurso",
      mobs: [["sentinela_marmore", 2], ["atirador_quartzo", 2], ["escavador_automato", 1], ["espectro_vento", 1]],
      ores: 0
    };
    COLMEIAS = {
      id: "colmeias",
      name: "Ilha das Colmeias",
      c: { x: -22, y: 140, z: 122 },
      r: 32,
      depth: 26,
      kind: "recurso",
      mobs: [["zangao_celestial", 3], ["guardia_favo", 1], ["brisante", 1], ["espectro_vento", 1]],
      trees: ["minecraft:oak_tree_with_beehive_feature", "minecraft:oak_tree_feature"],
      ores: 0
    };
    RUINA1 = { id: "d7", name: "Ru\xEDna Suspensa", c: { x: 45, y: 112, z: 45 }, r: 8, depth: 9, kind: "decor" };
    RUINA2 = { id: "d8", name: "Mirante Partido", c: { x: -55, y: 107, z: 65 }, r: 7, depth: 8, kind: "decor" };
    NEW_ISLANDS = [RUINA1, RUINA2];
    BRIDGE_PAIRS = [
      ["d1", { x: 30, y: 110, z: 40 }, "d7", RUINA1.c],
      ["d4", { x: -45, y: 105, z: 70 }, "d8", RUINA2.c]
    ];
    MINA_ORES = [
      "minecraft:coal_ore",
      "minecraft:coal_ore",
      "minecraft:iron_ore",
      "minecraft:iron_ore",
      "minecraft:copper_ore",
      "minecraft:gold_ore",
      "minecraft:lapis_ore",
      "minecraft:redstone_ore",
      "minecraft:diamond_ore"
    ];
    ISLAND_BUILDERS = {
      ninho: buildNinho,
      mina: buildMina,
      colmeias: buildColmeias,
      d7: buildRuinIslet,
      d8: buildRuinIslet
    };
  }
});

// src/realm/arquipelago.ts
import { BlockVolume as BlockVolume2, EquipmentSlot as EquipmentSlot10, ItemStack as ItemStack9, system as system19, world as world16 } from "@minecraft/server";
function arqDim() {
  return world16.getDimension(DIM_ARQ);
}
function awaitJob(gen) {
  return new Promise((resolve) => {
    function* wrap() {
      try {
        yield* gen;
      } catch (e) {
        log("erro no job:", String(e));
      }
      resolve();
    }
    system19.runJob(wrap());
  });
}
async function withArea(dim2, id, from, to, fn) {
  const tam = world16.tickingAreaManager;
  const opts = { dimension: dim2, from, to };
  try {
    if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
    if (!tam.hasCapacity(opts)) log("ticking area sem capacidade:", id, `${tam.chunkCount}/${tam.maxChunkCount}`);
    const t0 = system19.currentTick;
    let timedOut = false;
    await Promise.race([
      tam.createTickingArea(id, opts),
      new Promise((r) => system19.runTimeout(() => (timedOut = true, r()), 60))
    ]);
    if (timedOut) {
      log("ticking area demorou >3 s, tentando de novo:", id);
      tam.removeTickingArea(id);
      await system19.waitTicks(10);
      let again = false;
      await Promise.race([
        tam.createTickingArea(id, opts).then(() => again = true),
        new Promise((r) => system19.runTimeout(() => r(), 400))
      ]);
      if (!again) log("ticking area n\xE3o carregou:", id);
    } else if (system19.currentTick - t0 > 40) log("ticking area lenta:", id, system19.currentTick - t0, "ticks");
  } catch (e) {
    log("ticking area falhou", id, String(e));
  }
  try {
    await fn();
  } finally {
    try {
      tam.removeTickingArea(id);
    } catch {
    }
  }
}
function column(is, dx, dz) {
  const seed = hashStr(is.id);
  const ph = seed % 1e3 / 159;
  const d = Math.hypot(dx, dz) / is.r;
  const a = Math.atan2(dz, dx);
  const edge = 1 + 0.16 * Math.sin(a * 3 + ph) + 0.08 * Math.sin(a * 7 + ph * 2);
  if (d > edge) return void 0;
  const flat = is.kind === "santuario" || is.kind === "trono";
  const bump = flat ? 0 : Math.round(1.4 * Math.sin(dx * 0.31 + ph) * Math.cos(dz * 0.27 - ph));
  const top = is.c.y + bump;
  const k = 1 - d / edge;
  const noise = ((Math.sin(dx * 1.7 + ph) + Math.cos(dz * 1.3 - ph)) * 0.5 + 1) * 1.5;
  const depth = Math.max(1, Math.round(is.depth * Math.pow(k, 0.65) + noise));
  return { top, bottom: top - depth };
}
function* buildIsland(dim2, is) {
  const R = Math.ceil(is.r * 1.25);
  const top = is.kind === "trono" ? "fendas:sky_marble_bricks" : "fendas:celestial_turf";
  const under = is.kind === "trono" ? "fendas:cloudstone_bricks" : "fendas:cloudstone";
  const body = is.id === "mina" ? "minecraft:tuff" : "fendas:cloudstone";
  let n = 0;
  for (let dx = -R; dx <= R; dx++) {
    for (let dz = -R; dz <= R; dz++) {
      const col = column(is, dx, dz);
      if (!col) continue;
      const x = is.c.x + dx;
      const z = is.c.z + dz;
      const { top: t, bottom: b } = col;
      if (b <= t - 4) dim2.fillBlocks(new BlockVolume2({ x, y: b, z }, { x, y: t - 4, z }), body);
      dim2.fillBlocks(new BlockVolume2({ x, y: Math.max(b, t - 3), z }, { x, y: t - 1, z }), under);
      dim2.setBlockType({ x, y: t, z }, top);
      if (++n % 40 === 0) yield;
    }
  }
  const r = rng(hashStr(is.id + ":ores"));
  const ores = is.id === "mina" ? ["minecraft:iron_ore", "minecraft:iron_ore", "minecraft:coal_ore", "minecraft:copper_ore", "minecraft:gold_ore", "minecraft:lapis_ore", "minecraft:diamond_ore", "minecraft:redstone_ore"] : ["minecraft:coal_ore", "minecraft:iron_ore", "minecraft:copper_ore"];
  for (let i = 0; i < (is.ores ?? 0); i++) {
    const dx = r.int(-is.r, is.r);
    const dz = r.int(-is.r, is.r);
    const col = column(is, dx, dz);
    if (!col || col.bottom > col.top - 5) continue;
    const y = r.int(col.bottom, col.top - 4);
    const ore = r.pick(ores);
    for (let j = 0; j < r.int(2, 5); j++) {
      const p = { x: is.c.x + dx + r.int(-1, 1), y: y + r.int(-1, 1), z: is.c.z + dz + r.int(-1, 1) };
      const b = dim2.getBlock(p);
      if (b && (b.typeId === body || b.typeId === "fendas:cloudstone")) b.setType(ore);
    }
    yield;
  }
}
function* decorateSantuario(dim2) {
  const c = SANT.c;
  for (let dx = -10; dx <= 10; dx++)
    for (let dz = -10; dz <= 10; dz++) {
      const d = Math.hypot(dx, dz);
      if (d > 10.4) continue;
      const id = d > 9.2 ? "fendas:gold_trim" : (dx + dz) % 5 === 0 ? "fendas:rune_copper_bricks" : "fendas:sky_marble_bricks";
      dim2.setBlockType({ x: c.x + dx, y: c.y, z: c.z + dz }, id);
    }
  yield;
  for (let i = 0; i < 48; i++) {
    const a = i / 48 * Math.PI * 2;
    const x = Math.round(RING_C.x + Math.cos(a) * 3.4);
    const y = Math.round(RING_C.y + Math.sin(a) * 3.4);
    if (y <= c.y) continue;
    dim2.setBlockType({ x, y, z: RING_C.z }, "minecraft:crying_obsidian");
  }
  dim2.setBlockType({ x: RING_C.x - 4, y: c.y + 1, z: RING_C.z }, "minecraft:soul_lantern");
  dim2.setBlockType({ x: RING_C.x + 4, y: c.y + 1, z: RING_C.z }, "minecraft:soul_lantern");
  yield;
  dim2.setBlockType(BOARD_POS, "minecraft:lectern");
  dim2.setBlockType(ALTAR_POS, "minecraft:lodestone");
  dim2.setBlockType(SHOP_POS, "minecraft:barrel");
  for (const [x, z] of [[-7, -7], [7, -7], [-7, 7], [7, 7]]) {
    dim2.setBlockType({ x, y: c.y + 1, z }, "minecraft:oak_fence");
    dim2.setBlockType({ x, y: c.y + 2, z }, "minecraft:lantern");
  }
  yield;
}
function* decorateTrono(dim2) {
  const c = TRONO.c;
  for (let dx = -TRONO.r - 6; dx <= TRONO.r + 6; dx++) {
    for (let dz = -TRONO.r - 6; dz <= TRONO.r + 6; dz++) {
      const d = Math.hypot(dx, dz);
      if (d <= 22.5) {
        const id = d > 21 ? "fendas:gold_trim" : Math.floor(d) % 6 === 0 ? "fendas:storm_crystal" : "fendas:sky_marble_bricks";
        dim2.setBlockType({ x: c.x + dx, y: c.y, z: c.z + dz }, id);
      }
    }
    yield;
  }
  for (const p of PILLARS) {
    dim2.fillBlocks(new BlockVolume2({ x: p.x - 1, y: c.y, z: p.z - 1 }, { x: p.x + 1, y: c.y, z: p.z + 1 }), "fendas:rune_copper_bricks");
    try {
      dim2.setBlockType({ x: p.x, y: c.y + 1, z: p.z }, "minecraft:waxed_lightning_rod");
    } catch {
      dim2.setBlockType({ x: p.x, y: c.y + 1, z: p.z }, "minecraft:lightning_rod");
    }
    yield;
  }
  dim2.setBlockType(BELL_POS, "minecraft:bell");
}
function* decorateFlourish(dim2, is) {
  if (is.kind === "trono") return;
  const r = rng(hashStr(is.id + ":flourish"));
  let n = 0;
  for (let i = 0; i < Math.round(is.r * 0.8); i++) {
    const a = r.next() * Math.PI * 2;
    const rr = r.next() * is.r * 0.85;
    const dx = Math.round(Math.cos(a) * rr);
    const dz = Math.round(Math.sin(a) * rr);
    const col = column(is, dx, dz);
    if (!col) continue;
    const p = { x: is.c.x + dx, y: col.top + 1, z: is.c.z + dz };
    const b = dim2.getBlock(p);
    if (b && b.typeId === "minecraft:air") b.setType(r.chance(0.3) ? "fendas:starflower" : "fendas:feather_grass");
    if (++n % 20 === 0) yield;
  }
  for (let i = 0; i < Math.max(1, Math.round(is.r / 8)); i++) {
    const a = r.next() * Math.PI * 2;
    const rr = is.r * (0.5 + r.next() * 0.4);
    const dx = Math.round(Math.cos(a) * rr);
    const dz = Math.round(Math.sin(a) * rr);
    const col = column(is, dx, dz);
    if (!col) continue;
    const y = col.top - 1 - Math.floor(r.next() * 2);
    try {
      dim2.setBlockType({ x: is.c.x + dx, y, z: is.c.z + dz }, "fendas:storm_crystal");
    } catch {
    }
    yield;
  }
  for (let i = 0; i < Math.max(2, Math.round(is.r / 4)); i++) {
    const a = r.next() * Math.PI * 2;
    const rr = r.next() * is.r * 0.9;
    const dx = Math.round(Math.cos(a) * rr);
    const dz = Math.round(Math.sin(a) * rr);
    const col = column(is, dx, dz);
    if (!col) continue;
    const y = col.bottom - 2 - Math.floor(r.next() * 4);
    try {
      dim2.setBlockType({ x: is.c.x + dx, y, z: is.c.z + dz }, "fendas:cloud_block");
    } catch {
    }
    if (++n % 10 === 0) yield;
  }
}
function padSurface(dim2, x, z, fallbackY) {
  try {
    const b = dim2.getTopmostBlock({ x, z });
    if (b) return b.y;
  } catch {
  }
  return fallbackY;
}
async function generateAll() {
  const dim2 = arqDim();
  log("gerando o Arquip\xE9lago\u2026");
  const t0 = Date.now();
  const pads = [];
  for (const is of ISLANDS) {
    const R = Math.ceil(is.r * 1.3) + 4;
    const yUp = is.kind === "recurso" ? 42 : 20;
    const from = { x: is.c.x - R, y: is.c.y - is.depth - 10, z: is.c.z - R };
    const to = { x: is.c.x + R, y: is.c.y + yUp, z: is.c.z + R };
    await withArea(dim2, "fendas_gen_" + is.id, from, to, async () => {
      if (!dim2.isChunkLoaded(is.c)) throw new Error(`\xE1rea de gera\xE7\xE3o de ${is.id} n\xE3o carregou`);
      const builder = ISLAND_BUILDERS[is.id];
      if (builder) {
        await awaitJob(builder(dim2, is));
      } else {
        await awaitJob(buildIsland(dim2, is));
        if (is.kind === "santuario") await awaitJob(decorateSantuario(dim2));
        if (is.kind === "trono") await awaitJob(decorateTrono(dim2));
        await awaitJob(decorateFlourish(dim2, is));
      }
      if (is.trees) {
        const r = rng(hashStr(is.id + ":trees"));
        const count = is.kind === "santuario" ? 3 : is.kind === "recurso" ? 10 : 5;
        for (let i = 0; i < count; i++) {
          const a = r.next() * Math.PI * 2;
          const rr = is.kind === "santuario" ? r.int(13, 17) : r.int(5, is.r - 5);
          const x = Math.round(is.c.x + Math.cos(a) * rr);
          const z = Math.round(is.c.z + Math.sin(a) * rr);
          const y = padSurface(dim2, x, z, is.c.y) + 1;
          try {
            dim2.placeFeature(r.pick(is.trees), { x, y, z });
          } catch (e) {
            log("\xE1rvore falhou", String(e));
          }
        }
      }
      for (const [id, isl, ox, oz, to2] of PAD_LAYOUT) {
        if (isl !== is.id) continue;
        const x = is.c.x + ox;
        const z = is.c.z + oz;
        const y = is.kind === "trono" || is.kind === "santuario" ? is.c.y : padSurface(dim2, x, z, is.c.y);
        dim2.fillBlocks(new BlockVolume2({ x: x - 1, y, z: z - 1 }, { x: x + 1, y, z: z + 1 }), "minecraft:light_blue_glazed_terracotta");
        dim2.fillBlocks(new BlockVolume2({ x: x - 1, y: y + 1, z: z - 1 }, { x: x + 1, y: y + 3, z: z + 1 }), "minecraft:air");
        pads.push({ id, x, y, z, to: to2, island: is.id });
      }
    });
  }
  worldSet("arq_pads", pads);
  for (const [, a, , b] of BRIDGE_PAIRS) {
    const x0 = Math.min(a.x, b.x) - 3, x1 = Math.max(a.x, b.x) + 3;
    const z0 = Math.min(a.z, b.z) - 3, z1 = Math.max(a.z, b.z) + 3;
    const y0 = Math.min(a.y, b.y) - 6, y1 = Math.max(a.y, b.y) + 4;
    await withArea(dim2, "fendas_gen_bridge", { x: x0, y: y0, z: z0 }, { x: x1, y: y1, z: z1 }, async () => {
      await awaitJob(buildBridge(dim2, a, b));
    });
  }
  worldSet("arq_gen", GEN_VERSION);
  if (isGenerated()) log(`Arquip\xE9lago gerado em ${((Date.now() - t0) / 1e3).toFixed(1)} s`);
  else log("FALHA ao gerar o Arquip\xE9lago");
}
function ensureGenerated() {
  if (isGenerated()) return Promise.resolve();
  if (!genPromise) genPromise = generateAll().finally(() => genPromise = void 0);
  return genPromise;
}
async function tpCustom(p, dim2, loc) {
  const id = "fendas_tp_" + p.id.replace(/[^a-z0-9]/gi, "");
  await withArea(dim2, id, { x: loc.x - 6, y: loc.y - 4, z: loc.z - 6 }, { x: loc.x + 6, y: loc.y + 4, z: loc.z + 6 }, async () => {
    try {
      p.teleport(loc, { dimension: dim2 });
    } catch (e) {
      log("tp falhou", String(e));
    }
  });
}
async function goArq(p) {
  const d = getData(p);
  const cur = p.dimension.id;
  if (cur !== DIM_ARQ && cur !== DIM_EXP) {
    d.home = { x: p.location.x, y: p.location.y, z: p.location.z, d: cur };
    markDirty(p);
  }
  if (!isGenerated()) {
    msg(p, "\xA7bO Arquip\xE9lago est\xE1 se formando\u2026 \xA77(leva alguns segundos na primeira vez)");
    await ensureGenerated();
  }
  sound(p.dimension, "portal.travel", p.location, 0.3, 1.4);
  await tpCustom(p, arqDim(), SANT_SPAWN);
  try {
    showTitle(p, "\xA7bArquip\xE9lago Celeste", { subtitle: "\xA77Santu\xE1rio dos Ventos", fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 20 });
  } catch {
  }
}
function toSantuario(p) {
  return tpCustom(p, arqDim(), SANT_SPAWN);
}
function goHome(p) {
  const d = getData(p);
  const h = d.home;
  try {
    if (h) {
      p.teleport({ x: h.x, y: h.y, z: h.z }, { dimension: world16.getDimension(h.d) });
    } else {
      const sp = p.getSpawnPoint();
      if (sp) p.teleport({ x: sp.x, y: sp.y, z: sp.z }, { dimension: sp.dimension });
      else {
        const ds = world16.getDefaultSpawnLocation();
        const ow = world16.getDimension("overworld");
        p.teleport({ x: ds.x + 0.5, y: ds.y > 320 ? 100 : ds.y, z: ds.z + 0.5 }, { dimension: ow, checkForBlocks: false });
        if (ds.y > 320) p.addEffect("slow_falling", 400, { amplifier: 0 });
      }
    }
  } catch (e) {
    log("goHome", String(e));
  }
}
function rescue(p, reason) {
  const loss = xpPenalty(p);
  void tpCustom(p, arqDim(), SANT_SPAWN).then(() => {
    try {
      const h = p.getComponent("minecraft:health");
      if (h) h.setCurrentValue(Math.max(h.currentValue, h.effectiveMax * 0.5));
      p.addEffect("slowness", 100, { amplifier: 1 });
      p.addEffect("weakness", 200, { amplifier: 0 });
      p.extinguishFire();
      showTitle(p, "\xA7cVoc\xEA caiu", { subtitle: `\xA77${reason} \xA78(-${loss} XP)`, fadeInDuration: 5, stayDuration: 50, fadeOutDuration: 20 });
    } catch {
    }
  });
}
function padAt(pads, loc) {
  return pads.find((q) => Math.abs(q.x + 0.5 - loc.x) <= 1.8 && Math.abs(q.z + 0.5 - loc.z) <= 1.8 && Math.abs(q.y + 1 - loc.y) <= 1.2);
}
function onPad(p, pads) {
  const t = now();
  const loc = p.location;
  const pad = padAt(pads, loc);
  const ch = padCharge.get(p.id);
  if (!pad) {
    padCharge.delete(p.id);
    return;
  }
  if ((padCd.get(p.id) ?? 0) > t) return;
  const dest = pads.find((q) => q.id === pad.to);
  if (!dest) return;
  if (!p.isSneaking) {
    if (ch) {
      padCharge.delete(p.id);
      p.onScreenDisplay.setActionBar("\xA77Viagem cancelada.");
    } else if ((padHintAt.get(p.id) ?? 0) < t) {
      padHintAt.set(p.id, t + 60);
      p.onScreenDisplay.setActionBar(`\xA7bLadrilho de vento \u2192 \xA7f${ISLAND_BY_ID.get(dest.island).name} \xA77(agache para viajar)`);
    }
    return;
  }
  if (dest.island === "trono" && !canEnterThrone(p)) {
    padCd.set(p.id, t + 60);
    msg(p, "\xA77A corrente de vento te rejeita. \xA7bTraga 3 Selos do Vento \xA77(dropados por Nomeados).");
    return;
  }
  const hp = p.getComponent("minecraft:health")?.currentValue ?? 0;
  if (!ch || ch.pad !== pad.id) {
    padCharge.set(p.id, { pad: pad.id, t0: t, hp });
    sound(p.dimension, "mob.breeze.charge", loc, 0.5, 1.4);
    return;
  }
  if (hp < ch.hp - 0.01) {
    padCharge.delete(p.id);
    padCd.set(p.id, t + 20);
    p.onScreenDisplay.setActionBar("\xA7cViagem interrompida pelo ataque!");
    return;
  }
  const k = (t - ch.t0) / PAD_CHARGE;
  const bar2 = "\xA7b" + "\u25AE".repeat(Math.round(k * 10)) + "\xA78" + "\u25AE".repeat(10 - Math.round(k * 10));
  p.onScreenDisplay.setActionBar(`${bar2} \xA77${ISLAND_BY_ID.get(dest.island).name}`);
  fx(p.dimension, "fendas:spiral", loc, { color: COL.vento, radius: 0.7 + k * 0.6, count: 10, speed: 2 + k * 3 });
  if (t - ch.t0 < PAD_CHARGE) return;
  padCharge.delete(p.id);
  padCd.set(p.id, t + 50);
  const is = ISLAND_BY_ID.get(dest.island);
  const toC = { x: is.c.x - dest.x, z: is.c.z - dest.z };
  const l = Math.hypot(toC.x, toC.z) || 1;
  const arrive = { x: dest.x + 0.5 + toC.x / l * 3, y: dest.y + 1, z: dest.z + 0.5 + toC.z / l * 3 };
  fx(p.dimension, "fendas:spiral", loc, { color: COL.vento, radius: 1, count: 40, speed: 4 });
  fx(p.dimension, "fendas:feathers", { ...loc, y: loc.y + 1 }, { color: COL.branco, count: 8, speed: 2 });
  p.teleport(arrive, { facingLocation: { x: is.c.x, y: arrive.y, z: is.c.z } });
  sound(p.dimension, "mob.breeze.jump", arrive, 0.8, 1.2);
  try {
    showTitle(p, " ", { subtitle: `\xA7b${is.name}`, fadeInDuration: 5, stayDuration: 30, fadeOutDuration: 10 });
  } catch {
  }
}
function canEnterThrone(p) {
  if (worldGet("zefira_derrotada", false)) return true;
  const inv = p.getComponent("minecraft:inventory")?.container;
  let n = 0;
  if (inv)
    for (let i = 0; i < inv.size; i++) {
      const it = inv.getItem(i);
      if (it?.typeId === "fendas:selo_vento") n += it.amount;
    }
  return n >= 3;
}
function setPendingNemesis(f) {
  pendingNemesis = f;
}
function countMobs(dim2, is) {
  try {
    return dim2.getEntities({ location: is.c, maxDistance: is.r + 12, tags: ["fendas_mob"] }).length;
  } catch {
    return 99;
  }
}
function inSafeZone(loc) {
  if (distXZ(loc, SANT.c) < SANT.r + 12 && Math.abs(loc.y - SANT.c.y) < 40) return true;
  for (const q of worldGet("arq_pads", [])) if (q.island !== "santuario" && distXZ(loc, { x: q.x, y: q.y, z: q.z }) < 9) return true;
  return false;
}
function sweepSafe() {
  const dim2 = arqDim();
  if (!dim2.getPlayers().length) return;
  for (const e of dim2.getEntities({ location: SANT.c, maxDistance: SANT.r + 14 })) {
    try {
      if (e.typeId === "minecraft:player" || e.hasTag("fendas_nomeado") || e.hasTag("fendas_teste") || e.typeId === "fendas:zefira") continue;
      if (!e.hasTag("fendas_mob") && !e.matches({ families: ["monster"] })) continue;
      fx(dim2, "fendas:smoke", { ...e.location, y: e.location.y + 1 }, { color: [0.9, 0.95, 1, 0.6], count: 8 });
      e.remove();
    } catch {
    }
  }
}
function spawnTick() {
  if (!isGenerated()) return;
  const dim2 = arqDim();
  const players = dim2.getPlayers();
  if (!players.length) return;
  const alive2 = livingNemesisEntities(dim2);
  for (const is of ISLANDS) {
    if (!is.mobs) continue;
    const near2 = players.filter((p) => distXZ(p.location, is.c) < is.r + 40);
    if (!near2.length) continue;
    for (const pend of pendingNemesis()) {
      if (pend.island !== is.id) continue;
      if (alive2.some((e) => e.getDynamicProperty("fendas:nemesis") === pend.n.id)) continue;
      if (!near2.some((p) => distXZ(p.location, is.c) < is.r + 10)) continue;
      const loc2 = randomSurface(dim2, is);
      if (loc2) spawnNemesis(dim2, pend.n, loc2);
    }
    const cap = 2 + near2.length;
    if (countMobs(dim2, is) >= cap) continue;
    if ((islandCd.get(is.id) ?? 0) > now()) continue;
    const loc = randomSurface(dim2, is);
    if (!loc) continue;
    if (near2.some((p) => distXZ(p.location, loc) < 14)) continue;
    if (inSafeZone(loc)) continue;
    islandCd.set(is.id, now() + 160 + Math.floor(Math.random() * 120));
    if (!alive2.length && Math.random() < 0.03) {
      const all = Object.values(nemesisAll()).filter((n2) => !n2.defeated);
      const n = all.length && Math.random() < 0.6 ? rand.pick(all) : createNemesis();
      spawnNemesis(dim2, n, loc);
      continue;
    }
    const kind = rand.weighted(is.mobs);
    spawnMob(dim2, kind, loc);
  }
}
function randomSurface(dim2, is) {
  for (let i = 0; i < 6; i++) {
    const a = Math.random() * Math.PI * 2;
    const rr = Math.random() * is.r * 0.75;
    const x = Math.round(is.c.x + Math.cos(a) * rr);
    const z = Math.round(is.c.z + Math.sin(a) * rr);
    try {
      const b = dim2.getTopmostBlock({ x, z });
      if (b && b.y > is.c.y - 6 && !b.typeId.includes("leaves") && !b.typeId.includes("log")) return { x: x + 0.5, y: b.y + 1, z: z + 0.5 };
    } catch {
    }
  }
  return void 0;
}
function lairTag(id) {
  return "lairof_" + id;
}
function lairStates() {
  return worldGet("arq_lair_state", {});
}
function setLairState(id, st) {
  const all = lairStates();
  all[id] = st;
  worldSet("arq_lair_state", all);
}
function lairRareReward() {
  return new ItemStack9("fendas:selo_vento", 1);
}
function ensureLairAreasRegistered(dim2) {
  if (lairAreasReady) return;
  lairAreasReady = true;
  const tam = world16.tickingAreaManager;
  for (const lair of LAIRS) {
    const id = "fendas_lair_" + lair.id;
    const from = { x: lair.pos.x - 8, y: lair.pos.y - 8, z: lair.pos.z - 8 };
    const to = { x: lair.pos.x + 8, y: lair.pos.y + 8, z: lair.pos.z + 8 };
    try {
      if (tam.hasTickingArea(id)) tam.removeTickingArea(id);
    } catch {
    }
    tam.createTickingArea(id, { dimension: dim2, from, to }).catch((e) => log("covil do Arquip\xE9lago: ticking area falhou", lair.id, String(e)));
  }
}
function lairTick() {
  if (!isGenerated()) return;
  const dim2 = arqDim();
  ensureLairAreasRegistered(dim2);
  const states2 = lairStates();
  let dirty3 = false;
  for (const lair of LAIRS) {
    const st = states2[lair.id] ?? { conquered: false, conqueredAt: 0 };
    if (st.conquered && now() - st.conqueredAt > LAIR_RESPAWN_TICKS) {
      st.conquered = false;
      states2[lair.id] = st;
      dirty3 = true;
      log("covil do Arquip\xE9lago: timer de respawn expirou:", lair.id);
    }
    if (st.conquered) continue;
    const hasPlayersNear = playersNear(dim2, lair.pos, lair.radius).length > 0;
    if (!dim2.isChunkLoaded(lair.pos)) continue;
    let already = false;
    try {
      already = dim2.getEntities({ tags: [lairTag(lair.id)] }).some(living);
    } catch {
    }
    if (already) continue;
    if (!hasPlayersNear) continue;
    const lastSpawnAt = lastLairSpawn.get(lair.id) ?? -Infinity;
    if (now() - lastSpawnAt < 20) continue;
    lastLairSpawn.set(lair.id, now());
    const e = spawnMob(dim2, lair.kind, lair.pos, { tag: lairTag(lair.id) });
    if (e) {
      e.addTag("fendas_boss_arena");
      log("covil do Arquip\xE9lago: spawn", lair.id, lair.kind, "@", Math.round(lair.pos.x), Math.round(lair.pos.z));
    }
  }
  if (dirty3) worldSet("arq_lair_state", states2);
}
function lairDiscoveryTick() {
  for (const p of world16.getAllPlayers()) {
    if (p.dimension.id !== DIM_ARQ) continue;
    const d = getData(p);
    if (!d.lairDiscoveries) d.lairDiscoveries = [];
    const disc = d.lairDiscoveries;
    for (const lair of LAIRS) {
      if (disc.includes(lair.id)) continue;
      if (distXZ(p.location, lair.pos) > lair.radius) continue;
      disc.push(lair.id);
      markDirty(p);
      try {
        showTitle(p, "\xA7e\xA7lNOVA \xC1REA DESCOBERTA", { subtitle: `\xA7f${lair.label}`, fadeInDuration: 12, stayDuration: 55, fadeOutDuration: 18 });
      } catch {
      }
      sound(p.dimension, "random.levelup", p.location, 0.7, 1.4);
    }
  }
}
function startLairDeathHook() {
  world16.afterEvents.entityDie.subscribe((ev) => {
    const d = ev.deadEntity;
    let loc;
    let tags;
    try {
      tags = d.getTags();
      loc = d.location;
    } catch {
      return;
    }
    for (const lair of LAIRS) {
      if (!tags.includes(lairTag(lair.id))) continue;
      setLairState(lair.id, { conquered: true, conqueredAt: now() });
      const dim2 = arqDim();
      const players = playersNear(dim2, loc, 28);
      for (const p of players) {
        rewardItems(p, [lairRareReward()]);
        try {
          showTitle(p, "\xA76Mini-chefe derrotado", { subtitle: `\xA77${lair.label} \u2014 a \xE1rea poder\xE1 ser refeita em 1 dia`, fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 15 });
        } catch {
        }
        sound(dim2, "random.levelup", p.location, 1, 1.1);
      }
      if (players.length) broadcast_lair(players.map((p) => p.name).join(", "), lair.label);
      fx(dim2, "fendas:ring", { ...loc, y: loc.y + 0.2 }, { color: COL.sagrado, radius: 5, count: 40 });
    }
  });
}
function broadcast_lair(names, label) {
  for (const p of world16.getAllPlayers()) msg(p, `\xA76${names} derrotaram ${label}!`);
}
function startLairs() {
  startLairDeathHook();
  system19.runInterval(() => {
    try {
      lairTick();
    } catch (e) {
      log("covil do Arquip\xE9lago: tick falhou", String(e));
    }
  }, 40);
  system19.runInterval(() => {
    try {
      lairDiscoveryTick();
    } catch (e) {
      log("covil do Arquip\xE9lago: descoberta falhou", String(e));
    }
  }, 30);
}
function startRealm() {
  setFallHandler((p, killer) => {
    if (killer && alive(killer) && killer.hasTag("fendas_nomeado")) nemesisVictory(killer, p);
    if (p.dimension.id === DIM_EXP && expFallHandler(p)) return;
    rescue(p, killer ? "Derrubado em combate" : "Derrubado");
  });
  let k = 0;
  system19.runInterval(() => {
    if (!isGenerated()) return;
    k++;
    const pads = worldGet("arq_pads", []);
    for (const p of world16.getPlayers({})) {
      try {
        if (p.dimension.id !== DIM_ARQ) continue;
        const loc = p.location;
        if (loc.y < 45) {
          rescue(p, "O vazio te engoliu");
          continue;
        }
        onPad(p, pads);
        if (Math.abs(loc.z - (RING_C.z + 0.5)) < 0.9 && Math.abs(loc.x - (RING_C.x + 0.5)) < 2.6 && loc.y < RING_C.y + 3) {
          if ((padCd.get(p.id) ?? 0) <= now()) {
            padCd.set(p.id, now() + 60);
            goHome(p);
            continue;
          }
        }
        const d = getData(p);
        for (const is of ISLANDS) {
          if (is.kind === "decor") continue;
          if (distXZ(loc, is.c) < is.r + 3) {
            if (!d.visited.includes(is.id)) {
              d.visited.push(is.id);
              markDirty(p);
            }
            for (const h of visitHooks) h(p, is.id);
          }
        }
        if (k % 8 === 0) {
          const eq = p.getComponent("minecraft:equippable");
          const chest = eq?.getEquipment(EquipmentSlot10.Chest);
          if (chest && chest.getLore().some((l) => l.includes("fendas:asa"))) {
            const dur = chest.getComponent("minecraft:durability");
            if (dur && dur.damage > 0) {
              dur.damage = 0;
              eq.setEquipment(EquipmentSlot10.Chest, chest);
            }
          }
        }
      } catch {
      }
    }
  }, 5);
  world16.afterEvents.entitySpawn.subscribe((ev) => {
    const e = ev.entity;
    try {
      if (!e.isValid || e.dimension.id !== DIM_ARQ || e.typeId === "minecraft:player" || e.hasTag("fendas_nomeado")) return;
      if (!e.matches({ families: ["monster"] }) && !e.typeId.startsWith("fendas:")) return;
      if (e.typeId.startsWith("fendas:npc") || e.typeId === "fendas:zefira") return;
      if (inSafeZone(e.location)) system19.run(() => e.isValid && !e.hasTag("fendas_nomeado") && !e.hasTag("fendas_teste") && e.remove());
    } catch {
    }
  });
  system19.runInterval(() => {
    try {
      sweepSafe();
    } catch {
    }
  }, 20);
  system19.runInterval(() => {
    try {
      spawnTick();
    } catch (e) {
      log("spawnTick", String(e));
    }
  }, 40);
}
function setExpFallHandler(f) {
  expFallHandler = f;
}
function* reskinIsland(dim2, is, report) {
  const R = Math.ceil(is.r * 1.25);
  let n = 0;
  let changed = 0;
  for (let dx = -R; dx <= R; dx++) {
    for (let dz = -R; dz <= R; dz++) {
      const col = column(is, dx, dz);
      if (!col) continue;
      const x = is.c.x + dx;
      const z = is.c.z + dz;
      for (let y = col.bottom; y <= col.top; y++) {
        const b = dim2.getBlock({ x, y, z });
        if (!b) continue;
        const to = RESKIN_MAP[b.typeId];
        if (to) {
          b.setType(to);
          changed++;
        }
      }
      if (++n % 25 === 0) yield;
    }
  }
  report(`  ${is.name}: ${changed} blocos reconvertidos`);
}
async function reskinArchipelago(report = log) {
  const dim2 = arqDim();
  report("reskin: iniciando convers\xE3o do Arquip\xE9lago para o palete celeste\u2026");
  const t0 = Date.now();
  for (const is of ISLANDS) {
    const R = Math.ceil(is.r * 1.3) + 2;
    const from = { x: is.c.x - R, y: is.c.y - is.depth - 4, z: is.c.z - R };
    const to = { x: is.c.x + R, y: is.c.y + 20, z: is.c.z + R };
    await withArea(dim2, "fendas_reskin_" + is.id, from, to, async () => {
      await awaitJob(reskinIsland(dim2, is, report));
    });
  }
  report(`reskin: conclu\xEDdo em ${((Date.now() - t0) / 1e3).toFixed(1)} s`);
}
var ISLANDS, ISLAND_BY_ID, TRONO, SANT, SANT_SPAWN, BOARD_POS, ALTAR_POS, SHOP_POS, RING_C, BELL_POS, PILLARS, PAD_LAYOUT, GEN_VERSION, genPromise, isGenerated, padCd, padCharge, PAD_CHARGE, padHintAt, visitHooks, pendingNemesis, islandCd, LAIR_RESPAWN_TICKS, LAIRS, lairAreasReady, lastLairSpawn, expFallHandler, RESKIN_MAP;
var init_arquipelago = __esm({
  "src/realm/arquipelago.ts"() {
    "use strict";
    init_data();
    init_util();
    init_state();
    init_combat();
    init_mobs();
    init_islands_v2();
    ISLANDS = [
      { id: "santuario", name: "Santu\xE1rio dos Ventos", c: { x: 0, y: 100, z: 0 }, r: 22, depth: 26, kind: "santuario", trees: ["minecraft:fancy_oak_tree_feature"] },
      // v0.10: ilhas de recurso redesenhadas, bem maiores e com identidade própria — ver realm/islands_v2.ts
      NINHO,
      MINA,
      COLMEIAS,
      { id: "trono", name: "Ilha do Trono", c: { x: 0, y: 176, z: -120 }, r: 24, depth: 20, kind: "trono" },
      { id: "d1", name: "Ilhota", c: { x: 30, y: 110, z: 40 }, r: 5, depth: 7, kind: "decor" },
      { id: "d2", name: "Ilhota", c: { x: -35, y: 140, z: 10 }, r: 4, depth: 6, kind: "decor" },
      { id: "d3", name: "Ilhota", c: { x: 40, y: 150, z: -80 }, r: 6, depth: 8, kind: "decor" },
      { id: "d4", name: "Ilhota", c: { x: -45, y: 105, z: 70 }, r: 5, depth: 7, kind: "decor" },
      { id: "d5", name: "Ilhota", c: { x: 85, y: 135, z: 30 }, r: 4, depth: 6, kind: "decor" },
      { id: "d6", name: "Ilhota", c: { x: -80, y: 128, z: -80 }, r: 5, depth: 7, kind: "decor" },
      ...NEW_ISLANDS
    ];
    ISLAND_BY_ID = new Map(ISLANDS.map((i) => [i.id, i]));
    TRONO = ISLAND_BY_ID.get("trono");
    SANT = ISLAND_BY_ID.get("santuario");
    SANT_SPAWN = { x: 0.5, y: 101, z: 3.5 };
    BOARD_POS = { x: 5, y: 101, z: -3 };
    ALTAR_POS = { x: -5, y: 101, z: -3 };
    SHOP_POS = { x: 6, y: 101, z: 5 };
    RING_C = { x: 0, y: 104, z: -11 };
    BELL_POS = { x: TRONO.c.x, y: TRONO.c.y + 1, z: TRONO.c.z + 15 };
    PILLARS = [
      { x: TRONO.c.x + 17, y: TRONO.c.y + 1, z: TRONO.c.z },
      { x: TRONO.c.x - 17, y: TRONO.c.y + 1, z: TRONO.c.z },
      { x: TRONO.c.x, y: TRONO.c.y + 1, z: TRONO.c.z + 17 },
      { x: TRONO.c.x, y: TRONO.c.y + 1, z: TRONO.c.z - 17 }
    ];
    PAD_LAYOUT = [
      ["s_ninho", "santuario", 15, -4, "ninho_s"],
      ["s_mina", "santuario", -15, -4, "mina_s"],
      ["s_colmeias", "santuario", 0, 15, "colmeias_s"],
      ["s_trono", "santuario", 11, 11, "trono_s"],
      ["ninho_s", "ninho", -16, 6, "s_ninho"],
      ["mina_s", "mina", 16, 6, "s_mina"],
      ["colmeias_s", "colmeias", 3, -16, "s_colmeias"],
      ["trono_s", "trono", 0, 20, "s_trono"]
    ];
    GEN_VERSION = 2;
    isGenerated = () => worldGet("arq_gen", 0) >= GEN_VERSION;
    padCd = /* @__PURE__ */ new Map();
    padCharge = /* @__PURE__ */ new Map();
    PAD_CHARGE = 20;
    padHintAt = /* @__PURE__ */ new Map();
    visitHooks = [];
    pendingNemesis = () => [];
    islandCd = /* @__PURE__ */ new Map();
    LAIR_RESPAWN_TICKS = 24e3;
    LAIRS = [
      { id: "matriarca_ninho", kind: "matriarca_ninho", island: "ninho", pos: { x: NINHO.c.x, y: NINHO.c.y + 3, z: NINHO.c.z }, radius: 40, label: "Ninho da Matriarca" },
      { id: "vagoneta_devoradora", kind: "vagoneta_devoradora", island: "mina", pos: { x: MINA.c.x, y: MINA.c.y + 2, z: MINA.c.z }, radius: 42, label: "Jazida da Vagoneta Devoradora" },
      { id: "rainha_mel_cristal", kind: "rainha_mel_cristal", island: "colmeias", pos: { x: COLMEIAS.c.x, y: COLMEIAS.c.y + 3, z: COLMEIAS.c.z }, radius: 38, label: "Trono da Rainha de Mel-Cristal" }
    ];
    lairAreasReady = false;
    lastLairSpawn = /* @__PURE__ */ new Map();
    expFallHandler = () => false;
    RESKIN_MAP = {
      "minecraft:grass_block": "fendas:celestial_turf",
      "minecraft:dirt": "fendas:cloudstone",
      "minecraft:stone": "fendas:cloudstone",
      "minecraft:polished_deepslate": "fendas:sky_marble_bricks",
      "minecraft:deepslate": "fendas:cloudstone_bricks",
      "minecraft:stone_bricks": "fendas:sky_marble_bricks",
      "minecraft:mossy_stone_bricks": "fendas:rune_copper_bricks",
      "minecraft:chiseled_stone_bricks": "fendas:gold_trim",
      "minecraft:chiseled_quartz_block": "fendas:gold_trim",
      "minecraft:quartz_bricks": "fendas:storm_crystal",
      "minecraft:waxed_copper": "fendas:rune_copper_bricks"
    };
  }
});

// src/world/placement.ts
import { BlockVolume as BlockVolume4, system as system22, world as world20 } from "@minecraft/server";
function registerStructureType(def2) {
  TYPES.set(def2.id, def2);
}
function overworld() {
  return world20.getDimension("overworld");
}
function getSalt() {
  let s = worldGet("struct_salt", 0);
  if (!s) {
    s = (Math.floor(Math.random() * 4294967295) ^ Date.now() & 4294967295) >>> 0;
    worldSet("struct_salt", s);
  }
  return s;
}
function loadSites() {
  return worldGet("struct_sites", {});
}
function saveSites(sites) {
  worldSet("struct_sites", sites);
}
function key2(type, rx, rz) {
  return `${type}:${rx},${rz}`;
}
function regionOf(v, size) {
  return Math.floor(v / size);
}
function candidateFor(type, rx, rz, size, posSeed) {
  const r = rng(hashStr(`${getSalt()}:${posSeed ?? type}:${rx},${rz}`));
  const margin = Math.round(size * 0.1);
  const cx = rx * size + margin + Math.floor(r.next() * (size - margin * 2));
  const cz = rz * size + margin + Math.floor(r.next() * (size - margin * 2));
  return { type, rx, rz, status: "pending", cx, cz };
}
function groupOwnerMap() {
  return worldGet("village_owners", {});
}
function groupOwner(group, rx, rz) {
  return groupOwnerMap()[`${group}:${rx},${rz}`];
}
function setGroupOwner(group, rx, rz, typeId) {
  const map = groupOwnerMap();
  map[`${group}:${rx},${rz}`] = typeId;
  worldSet("village_owners", map);
}
function worldSpawnXZ() {
  const sp = world20.getDefaultSpawnLocation();
  return { x: sp.x, z: sp.z };
}
function wait(t) {
  return new Promise((r) => system22.runTimeout(() => r(), t));
}
async function stableTopmost(dim2, x, z) {
  for (let i = 0; i < 4; i++) {
    let top;
    try {
      top = dim2.getTopmostBlock({ x, z });
    } catch {
      top = void 0;
    }
    if (top && top.y < 310) return top;
    await wait(10);
  }
  try {
    return dim2.getTopmostBlock({ x, z });
  } catch {
    return void 0;
  }
}
function isGroundBlock(id) {
  if (!id || id === "minecraft:air") return false;
  return !IGNORE_SURFACE_SUBSTR.some((s) => id.includes(s));
}
function groundHeightSync(dim2, x, z, fromY) {
  let y = Math.min(Math.floor(fromY), 319);
  for (let i = 0; i < 80 && y > -64; i++) {
    let id;
    try {
      id = dim2.getBlock({ x, y, z })?.typeId;
    } catch {
      return void 0;
    }
    if (isGroundBlock(id ?? "")) return y;
    y--;
  }
  return void 0;
}
function sampleTerrain(dim2, cx, cz, r, stride = 4) {
  const heights = [];
  let waterSamples = 0;
  let total2 = 0;
  let centerIsWater = false;
  for (let dx = -r; dx <= r; dx += stride) {
    for (let dz = -r; dz <= r; dz += stride) {
      if (Math.hypot(dx, dz) > r) continue;
      const x = cx + dx;
      const z = cz + dz;
      let top;
      try {
        top = dim2.getTopmostBlock({ x, z });
      } catch {
        return void 0;
      }
      if (!top) return void 0;
      total2++;
      const isWater = top.typeId.includes("water");
      if (isWater) waterSamples++;
      if (dx === 0 && dz === 0 && isWater) centerIsWater = true;
      const g = groundHeightSync(dim2, x, z, top.y);
      if (g === void 0) return void 0;
      heights.push(g);
    }
  }
  if (!heights.length) return void 0;
  heights.sort((a, b) => a - b);
  const medianY = heights[Math.floor(heights.length / 2)];
  const spread = heights[heights.length - 1] - heights[0];
  return { medianY, waterFraction: total2 ? waterSamples / total2 : 0, spread, centerIsWater };
}
function* flatten(dim2, base2, r, desert = false) {
  const yFlat = Math.round(base2.y);
  const top = desert ? "minecraft:sand" : "minecraft:grass_block";
  const sub2 = desert ? "minecraft:sand" : "minecraft:dirt";
  const R = r;
  const RMAX = r + FLATTEN_RING;
  let n = 0;
  for (let dx = -RMAX; dx <= RMAX; dx++) {
    for (let dz = -RMAX; dz <= RMAX; dz++) {
      const dRad = Math.hypot(dx, dz);
      if (dRad > RMAX) continue;
      const x = base2.x + dx;
      const z = base2.z + dz;
      let topNat;
      try {
        topNat = dim2.getTopmostBlock({ x, z });
      } catch {
        continue;
      }
      if (!topNat) continue;
      const natY = groundHeightSync(dim2, x, z, topNat.y) ?? topNat.y;
      let targetY;
      if (dRad <= R) targetY = yFlat;
      else {
        const t = Math.min(1, (dRad - R) / FLATTEN_RING);
        const smooth = t * t * (3 - 2 * t);
        targetY = Math.round(yFlat + (natY - yFlat) * smooth);
      }
      try {
        const clearTop = Math.max(topNat.y, targetY) + 6;
        if (clearTop > targetY) dim2.fillBlocks(new BlockVolume4({ x, y: targetY + 1, z }, { x, y: clearTop, z }), "minecraft:air");
        if (natY + 1 <= targetY - 4) dim2.fillBlocks(new BlockVolume4({ x, y: natY + 1, z }, { x, y: targetY - 4, z }), sub2);
        const subFrom = Math.max(natY + 1, targetY - 3);
        if (subFrom <= targetY - 1) dim2.fillBlocks(new BlockVolume4({ x, y: subFrom, z }, { x, y: targetY - 1, z }), sub2);
        dim2.setBlockType({ x, y: targetY, z }, top);
      } catch {
      }
      if (++n % 40 === 0) yield;
    }
  }
}
async function tryGenerate(def2, rec, sites) {
  const id = key2(def2.id, rec.rx, rec.rz);
  rec.status = "generating";
  sites[id] = rec;
  saveSites(sites);
  const dim2 = overworld();
  const footprint = def2.footprint ?? 24;
  try {
    const sp = worldSpawnXZ();
    if (Math.hypot(rec.cx - sp.x, rec.cz - sp.z) < (def2.minDistFromSpawn ?? SPAWN_PROTECT_DIST)) {
      rec.status = "skipped";
      sites[id] = rec;
      saveSites(sites);
      log(`placement: ${id} -> skipped (perto do spawn)`);
      return;
    }
    let placed = false;
    const tries = 6;
    for (let i = 0; i < tries && !placed; i++) {
      const jr = i ? rng(hashStr(id + ":try" + i)) : void 0;
      const ox = rec.cx + (jr ? jr.int(-footprint * 2, footprint * 2) : 0);
      const oz = rec.cz + (jr ? jr.int(-footprint * 2, footprint * 2) : 0);
      if (!dim2.isChunkLoaded({ x: ox, y: 64, z: oz })) continue;
      const top = await stableTopmost(dim2, ox, oz);
      if (!top) continue;
      let biome = "";
      try {
        biome = dim2.getBiome({ x: ox, y: top.y, z: oz }).id;
      } catch {
      }
      if (BAD_BIOME.some((b) => biome.includes(b))) continue;
      if (def2.biomeAvoid?.some((b) => biome.includes(b))) continue;
      const prefers = def2.biomePrefer?.length ? def2.biomePrefer.some((b) => biome.includes(b)) : true;
      if (!prefers && i < tries - 1) continue;
      const terrain = sampleTerrain(dim2, ox, oz, footprint + 8);
      if (!terrain || terrain.centerIsWater || terrain.waterFraction > MAX_WATER_FRACTION) continue;
      if (terrain.spread > MAX_HEIGHT_SPREAD && i < tries - 1) continue;
      const groundY = terrain.medianY;
      const center = { x: ox + 0.5, y: groundY + 1, z: oz + 0.5 };
      const R = footprint + 8;
      const areaId = "fendas_struct_" + id.replace(/[^a-z0-9]/gi, "_");
      await withArea(dim2, areaId, { x: ox - R, y: groundY - 10, z: oz - R }, { x: ox + R, y: groundY + 24, z: oz + R }, async () => {
        if (!dim2.isChunkLoaded(center)) throw new Error("\xE1rea de gera\xE7\xE3o n\xE3o carregou");
        await awaitJob(flatten(dim2, { x: ox, y: groundY, z: oz }, footprint, biome.includes("desert")));
        await awaitJob(def2.build(dim2, center, id));
      });
      rec.center = center;
      placed = true;
    }
    rec.status = placed ? "done" : "skipped";
  } catch (e) {
    log("placement: falha ao gerar", id, String(e));
    rec.status = "skipped";
  }
  sites[id] = rec;
  saveSites(sites);
  if (rec.status === "done" && rec.center) {
    try {
      def2.onDone?.(rec.center, id);
    } catch (e) {
      log("placement: onDone falhou", id, String(e));
    }
  }
  log(`placement: ${id} -> ${rec.status}${rec.center ? ` @ ${Math.round(rec.center.x)},${Math.round(rec.center.y)},${Math.round(rec.center.z)}` : ""}`);
}
function tick2() {
  const sites = loadSites();
  const dim2 = overworld();
  let dirty3 = false;
  for (const p of world20.getAllPlayers()) {
    if (p.dimension.id !== "overworld") continue;
    const loc = p.location;
    for (const def2 of TYPES.values()) {
      const size = def2.regionSize ?? DEFAULT_REGION_SIZE;
      const trig = def2.triggerRadius ?? DEFAULT_TRIGGER_RADIUS;
      const prx = regionOf(loc.x, size);
      const prz = regionOf(loc.z, size);
      for (let drx = -1; drx <= 1; drx++) {
        for (let drz = -1; drz <= 1; drz++) {
          const rx = prx + drx;
          const rz = prz + drz;
          const id = key2(def2.id, rx, rz);
          let rec = sites[id];
          if (!rec) {
            rec = candidateFor(def2.id, rx, rz, size, def2.group);
            sites[id] = rec;
            dirty3 = true;
          }
          if (rec.status !== "pending") continue;
          if (distXZ(loc, { x: rec.cx, y: 0, z: rec.cz }) > trig) continue;
          if (def2.group) {
            const owner = groupOwner(def2.group, rx, rz);
            if (owner && owner !== def2.id) {
              rec.status = "skipped";
              sites[id] = rec;
              dirty3 = true;
              continue;
            }
            if (!owner) {
              let biome = "";
              try {
                if (dim2.isChunkLoaded({ x: rec.cx, y: 64, z: rec.cz })) biome = dim2.getBiome({ x: rec.cx, y: 64, z: rec.cz }).id;
              } catch {
              }
              if (biome) {
                const siblings = [...TYPES.values()].filter((d) => d.group === def2.group);
                const matches = siblings.filter((d) => d.biomePrefer?.some((b) => biome.includes(b)));
                const pool = matches.length ? matches : siblings;
                const winner = rng(hashStr(`${getSalt()}:groupowner:${def2.group}:${rx},${rz}`)).pick(pool);
                setGroupOwner(def2.group, rx, rz, winner.id);
                if (winner.id !== def2.id) {
                  rec.status = "skipped";
                  sites[id] = rec;
                  dirty3 = true;
                  continue;
                }
              }
            }
          }
          if (generatingNow.has(id)) continue;
          generatingNow.add(id);
          void tryGenerate(def2, rec, sites).finally(() => generatingNow.delete(id));
        }
      }
    }
  }
  if (dirty3) saveSites(sites);
}
function startPlacement() {
  system22.runInterval(() => {
    try {
      tick2();
    } catch (e) {
      log("placement: tick falhou", String(e));
    }
  }, 60);
}
async function forceGenerateStructure(typeId, loc) {
  const def2 = TYPES.get(typeId);
  if (!def2) {
    log("forceGenerateStructure: tipo desconhecido", typeId);
    return void 0;
  }
  const dim2 = overworld();
  const ox = Math.floor(loc.x);
  const oz = Math.floor(loc.z);
  const footprint = def2.footprint ?? 24;
  const R = footprint + 8;
  const id = `${typeId}:force:${Date.now().toString(36)}${Math.floor(Math.random() * 999)}`;
  const areaId = "fendas_struct_force_" + id.replace(/[^a-z0-9]/gi, "_");
  let center;
  await withArea(dim2, areaId, { x: ox - R, y: -64, z: oz - R }, { x: ox + R, y: 320, z: oz + R }, async () => {
    const top = await stableTopmost(dim2, ox, oz);
    const y = top?.y ?? Math.floor(loc.y);
    let biome = "";
    try {
      biome = dim2.getBiome({ x: ox, y, z: oz }).id;
    } catch {
    }
    const terrain = sampleTerrain(dim2, ox, oz, footprint + 8);
    const groundY = terrain?.medianY ?? y;
    center = { x: ox + 0.5, y: groundY + 1, z: oz + 0.5 };
    await awaitJob(flatten(dim2, { x: ox, y: groundY, z: oz }, footprint, biome.includes("desert")));
    await awaitJob(def2.build(dim2, center, id));
  });
  if (!center) {
    log("forceGenerateStructure: \xE1rea n\xE3o carregou", id);
    return void 0;
  }
  const sites = loadSites();
  sites[id] = { type: typeId, rx: 0, rz: 0, status: "done", cx: ox, cz: oz, center };
  saveSites(sites);
  try {
    def2.onDone?.(center, id);
  } catch (e) {
    log("forceGenerateStructure: onDone falhou", id, String(e));
  }
  return center;
}
function structureSites(opts) {
  const all = loadSites();
  if (opts?.includeForce) return Object.values(all);
  return Object.entries(all).filter(([id]) => !id.includes(":force:")).map(([, r]) => r);
}
function findSafeStandY(dim2, x, z, hintY) {
  let fromY = hintY ?? 319;
  try {
    const top = dim2.getTopmostBlock({ x, z });
    if (top) fromY = Math.max(top.y, hintY ?? top.y);
  } catch {
  }
  let y = Math.min(Math.floor(fromY) + 6, 319);
  for (let i = 0; i < 160 && y > -64; i++) {
    let id;
    let id1;
    let id2;
    try {
      id = dim2.getBlock({ x, y, z })?.typeId;
      id1 = dim2.getBlock({ x, y: y + 1, z })?.typeId;
      id2 = dim2.getBlock({ x, y: y + 2, z })?.typeId;
    } catch {
      y--;
      continue;
    }
    if (isGroundBlock(id ?? "") && (id1 ?? "minecraft:air") === "minecraft:air" && (id2 ?? "minecraft:air") === "minecraft:air") {
      return y + 1;
    }
    y--;
  }
  return void 0;
}
function registeredTypeIds() {
  return [...TYPES.keys()];
}
var DEFAULT_REGION_SIZE, DEFAULT_TRIGGER_RADIUS, SPAWN_PROTECT_DIST, TYPES, BAD_BIOME, MAX_WATER_FRACTION, MAX_HEIGHT_SPREAD, IGNORE_SURFACE_SUBSTR, FLATTEN_RING, generatingNow;
var init_placement = __esm({
  "src/world/placement.ts"() {
    "use strict";
    init_util();
    init_data();
    init_arquipelago();
    DEFAULT_REGION_SIZE = 1500;
    DEFAULT_TRIGGER_RADIUS = 160;
    SPAWN_PROTECT_DIST = 300;
    TYPES = /* @__PURE__ */ new Map();
    BAD_BIOME = ["ocean", "river", "beach", "swamp", "frozen", "deep_dark", "mushroom_fields"];
    MAX_WATER_FRACTION = 0.12;
    MAX_HEIGHT_SPREAD = 16;
    IGNORE_SURFACE_SUBSTR = [
      "water",
      "leaves",
      "log",
      "sapling",
      "snow_layer",
      "vine",
      "lily_pad",
      "kelp",
      "seagrass",
      "bamboo",
      "sugar_cane",
      "flower",
      "tall_grass",
      "short_grass",
      "fern",
      "dead_bush",
      "mushroom",
      "crop",
      "wheat",
      "carrots",
      "potatoes",
      "beetroots",
      "torch",
      "campfire",
      "fire",
      "web",
      "scaffolding",
      "coral",
      "sea_pickle",
      "ice"
      // gelo flutuante de rio/oceano não conta como "chão"
    ];
    FLATTEN_RING = 10;
    generatingNow = /* @__PURE__ */ new Set();
  }
});

// src/world/dungeons.ts
import { BlockVolume as BlockVolume6, ItemStack as ItemStack18, system as system30, world as world27 } from "@minecraft/server";
function dim() {
  return world27.getDimension("overworld");
}
function registerBossSite(site) {
  bossSites.set(site.siteId, site);
}
function chestKey(c) {
  return `${Math.round(c.x)},${Math.round(c.z)}`;
}
function recordChest(center) {
  const k = chestKey(center);
  chestCounts.set(k, (chestCounts.get(k) ?? 0) + 1);
}
function resetChestCount(center) {
  chestCounts.delete(chestKey(center));
}
function registerDiscoverySite(id, label, center) {
  discoverySites.set(id, { label, center });
}
function clearStaleSitesNear(center, radius) {
  const d = dim();
  for (const [id, site] of [...bossSites]) {
    if (Math.hypot(site.arena.x - center.x, site.arena.z - center.z) <= radius) bossSites.delete(id);
  }
  for (const [id, site] of [...discoverySites]) {
    if (Math.hypot(site.center.x - center.x, site.center.z - center.z) <= radius) discoverySites.delete(id);
  }
  try {
    for (const e of d.getEntities({ location: center, maxDistance: radius, tags: ["fendas_boss_arena"] })) e.remove();
  } catch {
  }
}
function bossStates() {
  return worldGet("dungeon_boss_state", {});
}
function setBossState(id, st) {
  const all = bossStates();
  all[id] = st;
  worldSet("dungeon_boss_state", all);
}
function bossTag(siteId) {
  return "bossof_" + siteId.replace(/[^a-z0-9]/gi, "_");
}
function bossTick() {
  const d = dim();
  const states2 = bossStates();
  let dirty3 = false;
  for (const site of bossSites.values()) {
    const st = states2[site.siteId] ?? { conquered: false, conqueredAt: 0 };
    if (st.conquered && now() - st.conqueredAt > RESPAWN_TICKS) {
      st.conquered = false;
      states2[site.siteId] = st;
      dirty3 = true;
      log("dungeon/castelo: timer de respawn expirou, \xE1rea pode ser refeita:", site.siteId);
    }
    if (st.conquered) continue;
    if (!d.isChunkLoaded(site.arena)) continue;
    let already = false;
    try {
      already = d.getEntities({ tags: [bossTag(site.siteId)] }).some(living);
    } catch {
    }
    if (already) continue;
    if (!playersNear(d, site.arena, site.radius).length) continue;
    const e = spawnMob(d, site.kind, site.arena, { tag: bossTag(site.siteId), hpmul: site.hpBoost ?? 1 });
    if (e) {
      e.addTag("fendas_boss_arena");
      log("sala de chefe: spawn", site.siteId, site.kind, "@", Math.round(site.arena.x), Math.round(site.arena.z));
    }
  }
  if (dirty3) worldSet("dungeon_boss_state", states2);
}
function randomRareReward(R) {
  const roll = R.next();
  if (roll < 0.35) {
    const ids = Object.keys(CUSTOM_WEAPONS);
    return new ItemStack18(R.pick(ids), 1);
  } else if (roll < 0.7) {
    const artIds = Object.keys(SKILLS).filter((id2) => SKILLS[id2].art);
    const id = R.pick(artIds.length ? artIds : Object.keys(SKILLS));
    return makeAsh(id, ABILITIES.get(id)?.name ?? id);
  } else {
    const ids = Object.keys(SKILLS);
    const id = R.pick(ids);
    return makeScroll(id, ABILITIES.get(id)?.name ?? id);
  }
}
function startBossDeathHook() {
  world27.afterEvents.entityDie.subscribe((ev) => {
    const d = ev.deadEntity;
    let loc;
    let tags;
    try {
      tags = d.getTags();
      loc = d.location;
    } catch {
      return;
    }
    for (const [id, site] of bossSites) {
      if (!tags.includes(bossTag(id))) continue;
      setBossState(id, { conquered: true, conqueredAt: now() });
      const theDim = world27.getDimension("overworld");
      const players = playersNear(theDim, loc, 28);
      const R = rng((hashStr(id) ^ now()) >>> 0);
      for (const p of players) {
        rewardItems(p, [randomRareReward(rng((hashStr(id + p.id) ^ now()) >>> 0))]);
        try {
          showTitle(p, "\xA76\xC1rea conquistada", { subtitle: `\xA77${site.label} derrotado \u2014 a \xE1rea poder\xE1 ser refeita em alguns dias`, fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 15 });
        } catch {
        }
        sound(theDim, "random.levelup", p.location, 1, 1.1);
      }
      void R;
      if (players.length) broadcast(`\xA76${players.map((p) => p.name).join(", ")} derrotaram ${site.label}!`);
      fx(theDim, "fendas:ring", { ...loc, y: loc.y + 0.2 }, { color: COL.sagrado, radius: 5, count: 40 });
    }
  });
}
function discoveryTick() {
  for (const p of world27.getAllPlayers()) {
    if (p.dimension.id !== "overworld") continue;
    const d = getData(p);
    if (!d.discoveries) d.discoveries = [];
    for (const [id, site] of discoverySites) {
      if (d.discoveries.includes(id)) continue;
      if (distXZ(p.location, site.center) > 48 || Math.abs(p.location.y - site.center.y) > 40) continue;
      d.discoveries.push(id);
      markDirty(p);
      try {
        showTitle(p, "\xA7e\xA7lNOVA \xC1REA DESCOBERTA", { subtitle: `\xA7f${site.label}`, fadeInDuration: 12, stayDuration: 55, fadeOutDuration: 18 });
      } catch {
      }
      sound(p.dimension, "random.levelup", p.location, 0.7, 1.4);
      log("descoberta:", p.name, "->", site.label);
    }
  }
}
function registerRestoreHandler(typeId, fn) {
  restoreHandlers.set(typeId, fn);
}
function rebuildFromPersistedSites() {
  for (const rec of structureSites()) {
    if (rec.status !== "done" || !rec.center) continue;
    const fn = restoreHandlers.get(rec.type);
    if (fn) fn(rec.center, `${rec.type}:${rec.rx},${rec.rz}`);
  }
}
function startStructureSystems() {
  rebuildFromPersistedSites();
  startBossDeathHook();
  system30.runInterval(() => {
    try {
      bossTick();
    } catch (e) {
      log("boss site tick falhou", String(e));
    }
  }, 40);
  system30.runInterval(() => {
    try {
      discoveryTick();
    } catch (e) {
      log("discovery tick falhou", String(e));
    }
  }, 30);
}
function* ring3x3(dim2, c, id) {
  for (let dx = -2; dx <= 2; dx++)
    for (let dz = -2; dz <= 2; dz++) {
      if (Math.abs(dx) < 2 && Math.abs(dz) < 2) continue;
      try {
        dim2.setBlockType({ x: c.x + dx, y: c.y, z: c.z + dz }, id);
        dim2.setBlockType({ x: c.x + dx, y: c.y + 1, z: c.z + dz }, id);
      } catch {
      }
    }
  yield;
}
function genPath(R, L) {
  let best = [[0, 0]];
  for (let attempt = 0; attempt < 150 && best.length < L; attempt++) {
    const p = [[0, 0]];
    const seen = /* @__PURE__ */ new Set(["0,0"]);
    while (p.length < L) {
      const [ci, cj] = p[p.length - 1];
      const opts = DIRS.map(([di, dj]) => [ci + di, cj + dj]).filter(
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
function cellOrigin2(floorOrigin, r, y) {
  return { x: floorOrigin.x + r.i * CELL2, y, z: floorOrigin.z + r.j * CELL2 };
}
function doorBox2(o, d) {
  switch (d) {
    case "N":
      return [{ x: o.x + 3, y: o.y + 1, z: o.z }, { x: o.x + 5, y: o.y + 2, z: o.z }];
    case "S":
      return [{ x: o.x + 3, y: o.y + 1, z: o.z + CELL2 }, { x: o.x + 5, y: o.y + 2, z: o.z + CELL2 }];
    case "W":
      return [{ x: o.x, y: o.y + 1, z: o.z + 3 }, { x: o.x, y: o.y + 2, z: o.z + 5 }];
    default:
      return [{ x: o.x + CELL2, y: o.y + 1, z: o.z + 3 }, { x: o.x + CELL2, y: o.y + 2, z: o.z + 5 }];
  }
}
function box(dim2, a, b, id) {
  try {
    dim2.fillBlocks(new BlockVolume6(a, b), id);
  } catch {
  }
}
function* buildDRoom(dim2, floorOrigin, y, r, theme, R, out, floorIdx, structCenter) {
  const o = cellOrigin2(floorOrigin, r, y);
  const P2 = theme.palette;
  box(dim2, o, { x: o.x + CELL2, y: o.y + H2, z: o.z + CELL2 }, P2.wall);
  yield;
  box(dim2, { x: o.x + 1, y: o.y + 1, z: o.z + 1 }, { x: o.x + CELL2 - 1, y: o.y + H2 - 1, z: o.z + CELL2 - 1 }, "minecraft:air");
  box(dim2, { x: o.x + 1, y: o.y, z: o.z + 1 }, { x: o.x + CELL2 - 1, y: o.y, z: o.z + CELL2 - 1 }, P2.floor);
  for (const [dx, dz] of [[2, 2], [CELL2 - 3, 2], [2, CELL2 - 3], [CELL2 - 3, CELL2 - 3]]) dim2.setBlockType({ x: o.x + dx, y: o.y + H2 - 1, z: o.z + dz }, P2.light);
  for (const d of r.doors) {
    const [a, b] = doorBox2(o, d);
    box(dim2, a, b, "minecraft:air");
  }
  const c = { x: o.x + Math.floor(CELL2 / 2), y: o.y, z: o.z + Math.floor(CELL2 / 2) };
  switch (r.type) {
    case "armadilha":
      if (R.chance(0.5)) {
        box(dim2, { x: c.x - 1, y: o.y, z: c.z - 1 }, { x: c.x + 1, y: o.y, z: c.z + 1 }, theme.trapBlock);
      } else {
        try {
          dim2.setBlockType({ x: c.x, y: o.y + 1, z: c.z - 2 }, "minecraft:dispenser");
          dim2.getBlock({ x: c.x, y: o.y + 1, z: c.z - 2 })?.getComponent("minecraft:inventory")?.container?.setItem(0, new ItemStack18("minecraft:arrow", 64));
          dim2.setBlockType({ x: c.x, y: o.y, z: c.z }, "minecraft:stone_pressure_plate");
        } catch {
        }
      }
      break;
    case "tesouro": {
      try {
        dim2.setBlockType(c, "minecraft:chest");
        const inv = dim2.getBlock(c)?.getComponent("minecraft:inventory")?.container;
        if (inv) {
          inv.addItem(new ItemStack18("fendas:pena_celeste", 4 + R.int(0, 6)));
          inv.addItem(new ItemStack18(R.pick(["minecraft:iron_ingot", "minecraft:gold_ingot", "minecraft:emerald"]), R.int(1, 5)));
          if (R.chance(0.22)) inv.addItem(randomRareReward(R));
        }
      } catch {
      }
      recordChest(structCenter);
      fx(dim2, "fendas:column", { ...c, y: c.y + 1 }, { color: COL.sagrado, radius: 0.5, count: 14, speed: 1.6 });
      break;
    }
    case "arena":
      box(dim2, { x: c.x - 1, y: o.y, z: c.z - 1 }, { x: c.x + 1, y: o.y, z: c.z + 1 }, P2.accent);
      break;
    default:
      break;
  }
  out.push({ type: r.type, center: { x: c.x + 0.5, y: o.y + 1, z: c.z + 0.5 }, floor: floorIdx });
  yield;
}
function link(a, b) {
  for (const [di, dj, d, od] of DIRS)
    if (a.i + di === b.i && a.j + dj === b.j) {
      a.doors.add(d);
      b.doors.add(od);
    }
}
function* digShaft(dim2, at, yTop, yBottom) {
  const x = Math.floor(at.x);
  const z = Math.floor(at.z);
  box(dim2, { x: x - 1, y: yBottom, z }, { x: x + 1, y: yTop, z }, "minecraft:air");
  for (let y = yBottom; y <= yTop; y++) {
    try {
      dim2.getBlock({ x, y, z: z - 1 })?.setPermutation;
    } catch {
    }
    try {
      dim2.setBlockType({ x: x - 1, y, z }, "minecraft:ladder");
    } catch {
    }
    if (y % 6 === 0) yield;
  }
  yield;
}
function* buildDungeon(dim2, center, siteId, theme) {
  const R = rng(hashStr(siteId));
  clearStaleSitesNear(center, 90);
  resetChestCount(center);
  const surfY = Math.floor(center.y) - 1;
  const base2 = { x: Math.floor(center.x), y: surfY, z: Math.floor(center.z) };
  yield* theme.entrance(dim2, base2, R);
  const floors = R.int(2, 3);
  const rooms = [];
  let floorOriginWorld = { x: base2.x, y: 0, z: base2.z };
  let floorY = surfY - 6;
  let firstFloorY = floorY;
  for (let f = 0; f < floors; f++) {
    const isLast = f === floors - 1;
    const L = R.int(4, 6);
    const path2 = genPath(R, L);
    const drooms = path2.map(([i, j], idx) => ({
      i,
      j,
      type: idx === 0 ? "entrada" : idx === path2.length - 1 ? isLast ? "arena" : "descida" : R.weighted([
        ["combate", 5],
        ["armadilha", 2],
        ["tesouro", 2]
      ]),
      doors: /* @__PURE__ */ new Set()
    }));
    for (let idx = 1; idx < drooms.length; idx++) link(drooms[idx - 1], drooms[idx]);
    for (let tries = 0; tries < 12; tries++) {
      const host = drooms[R.int(0, drooms.length - 1)];
      const [di, dj] = R.pick(DIRS);
      const ni = host.i + di;
      const nj = host.j + dj;
      if (drooms.some((r) => r.i === ni && r.j === nj)) continue;
      const branch = { i: ni, j: nj, type: "tesouro", doors: /* @__PURE__ */ new Set() };
      link(host, branch);
      drooms.push(branch);
      break;
    }
    for (const r of drooms) {
      yield* buildDRoom(dim2, floorOriginWorld, floorY, r, theme, R, rooms, f, center);
    }
    const last = drooms[path2.length - 1];
    const lastWorld = cellOrigin2(floorOriginWorld, last, floorY);
    const lastCenter = { x: lastWorld.x + Math.floor(CELL2 / 2), y: floorY, z: lastWorld.z + Math.floor(CELL2 / 2) };
    if (!isLast) {
      const nextFloorY = floorY - (H2 + 2);
      yield* digShaft(dim2, lastCenter, floorY + H2 - 1, nextFloorY + 1);
      floorOriginWorld = { x: lastWorld.x, y: 0, z: lastWorld.z };
      floorY = nextFloorY;
    } else {
      registerBossSite({ siteId, kind: theme.miniboss, label: theme.displayName, arena: { x: lastCenter.x + 0.5, y: floorY + 1, z: lastCenter.z + 0.5 }, radius: 6, hpBoost: theme.hpBoost });
    }
  }
  yield* digShaft(dim2, base2, surfY, firstFloorY + 1);
  for (const ri of rooms) {
    if (ri.type === "combate") {
      const n = 1 + R.int(0, 2);
      for (let k = 0; k < n; k++) {
        const a = R.next() * Math.PI * 2;
        const pt = { x: ri.center.x + Math.cos(a) * 2.5, y: ri.center.y, z: ri.center.z + Math.sin(a) * 2.5 };
        spawnMob(dim2, R.pick(theme.mobPool), pt, { tag: "fendas_dungeon_mob:" + siteId });
      }
    } else if (ri.type === "armadilha" && R.chance(0.5)) {
      spawnMob(dim2, R.pick(theme.mobPool), ri.center, { tag: "fendas_dungeon_mob:" + siteId });
    }
  }
  registerDiscoverySite(siteId, theme.displayName, { x: base2.x + 0.5, y: base2.y, z: base2.z + 0.5 });
  log(`dungeon ${theme.id} (${siteId}) montada: ${floors} andar(es), ${rooms.length} salas`);
}
function restoreDungeon(center, siteId, theme) {
  const base2 = { x: Math.floor(center.x), y: Math.floor(center.y) - 1, z: Math.floor(center.z) };
  registerDiscoverySite(siteId, theme.displayName, { x: base2.x + 0.5, y: base2.y, z: base2.z + 0.5 });
}
var bossSites, chestCounts, discoverySites, RESPAWN_TICKS, restoreHandlers, THEMES, DIRS, CELL2, H2, GRID_HALF;
var init_dungeons = __esm({
  "src/world/dungeons.ts"() {
    "use strict";
    init_util();
    init_data();
    init_placement();
    init_mobs();
    init_abilities();
    init_memory();
    init_scaling();
    bossSites = /* @__PURE__ */ new Map();
    chestCounts = /* @__PURE__ */ new Map();
    discoverySites = /* @__PURE__ */ new Map();
    RESPAWN_TICKS = 72e3;
    restoreHandlers = /* @__PURE__ */ new Map();
    THEMES = [
      {
        id: "dungeon_cripta_neve",
        displayName: "Cripta de Neve",
        biomePrefer: ["snow", "frozen", "ice", "taiga", "cold"],
        biomeAvoid: ["desert", "jungle", "savanna"],
        palette: { wall: "minecraft:packed_ice", floor: "minecraft:blue_ice", accent: "minecraft:deepslate_bricks", light: "minecraft:sea_lantern" },
        miniboss: "guardiao_gelo",
        mobPool: ["arqueiro_partido", "esqueleto_ruina"],
        trapBlock: "minecraft:powder_snow",
        entrance: function* (dim2, base2, R) {
          yield* ring3x3(dim2, base2, "minecraft:snow_block");
          for (let y = 0; y < 2; y++) {
            try {
              dim2.setBlockType({ x: base2.x - 1, y: base2.y + y, z: base2.z }, "minecraft:blue_ice");
              dim2.setBlockType({ x: base2.x + 1, y: base2.y + y, z: base2.z }, "minecraft:blue_ice");
            } catch {
            }
          }
          try {
            dim2.setBlockType({ x: base2.x, y: base2.y + 2, z: base2.z }, "minecraft:packed_ice");
          } catch {
          }
          void R;
          yield;
        }
      },
      {
        id: "dungeon_templo_selva",
        displayName: "Templo da Selva",
        biomePrefer: ["jungle"],
        biomeAvoid: ["desert", "snow", "frozen", "ice"],
        palette: { wall: "minecraft:mossy_cobblestone", floor: "minecraft:chiseled_stone_bricks", accent: "minecraft:cracked_stone_bricks", light: "minecraft:shroomlight" },
        miniboss: "devorador_selva",
        mobPool: ["morto_ruina", "andarilho"],
        trapBlock: "minecraft:cobweb",
        entrance: function* (dim2, base2, R) {
          yield* ring3x3(dim2, base2, "minecraft:mossy_cobblestone");
          for (const [dx, dz] of [[-2, -2], [2, -2], [-2, 2], [2, 2]]) {
            try {
              dim2.setBlockType({ x: base2.x + dx, y: base2.y, z: base2.z + dz }, "minecraft:vine");
              dim2.setBlockType({ x: base2.x + dx, y: base2.y + 1, z: base2.z + dz }, "minecraft:vine");
            } catch {
            }
          }
          void R;
          yield;
        }
      },
      {
        id: "dungeon_mina_deserto",
        displayName: "Mina do Deserto",
        biomePrefer: ["desert"],
        biomeAvoid: ["jungle", "snow", "frozen", "ice", "swamp"],
        palette: { wall: "minecraft:sandstone", floor: "minecraft:smooth_sandstone", accent: "minecraft:chiseled_sandstone", light: "minecraft:lantern" },
        miniboss: "verme_dunas",
        hpBoost: 2.2,
        // verme_dunas não é miniboss "oficial" em enemies.ts — reforçado para servir de guardião da sala final
        mobPool: ["esqueleto_ruina", "morto_ruina"],
        trapBlock: "minecraft:suspicious_sand",
        entrance: function* (dim2, base2, R) {
          yield* ring3x3(dim2, base2, "minecraft:sandstone");
          try {
            dim2.setBlockType({ x: base2.x, y: base2.y, z: base2.z - 1 }, "minecraft:rail");
            dim2.setBlockType({ x: base2.x, y: base2.y, z: base2.z + 1 }, "minecraft:rail");
          } catch {
          }
          void R;
          yield;
        }
      },
      {
        id: "dungeon_cripta_afundada",
        displayName: "Cripta Afundada",
        biomePrefer: ["swamp", "dark_forest", "forest", "plains"],
        // última opção: tema genérico que aceita quase qualquer bioma seco
        palette: { wall: "minecraft:mud_bricks", floor: "minecraft:packed_mud", accent: "minecraft:deepslate_bricks", light: "minecraft:soul_lantern" },
        miniboss: "cleriga_corrompida",
        mobPool: ["cultista_iniciado", "fanatico_adaga"],
        trapBlock: "minecraft:magma",
        entrance: function* (dim2, base2, R) {
          yield* ring3x3(dim2, base2, "minecraft:mud_bricks");
          try {
            dim2.setBlockType({ x: base2.x, y: base2.y + 2, z: base2.z }, "minecraft:cracked_deepslate_bricks");
          } catch {
          }
          void R;
          yield;
        }
      }
    ];
    DIRS = [
      [0, -1, "N", "S"],
      [0, 1, "S", "N"],
      [1, 0, "E", "W"],
      [-1, 0, "W", "E"]
    ];
    CELL2 = 9;
    H2 = 5;
    GRID_HALF = 2;
    for (const theme of THEMES) {
      registerStructureType({
        id: theme.id,
        group: "dungeon_overworld",
        regionSize: 900,
        triggerRadius: 140,
        footprint: 60,
        // cobre o pior caso de deriva lateral acumulada entre andares (ver GRID_HALF)
        biomePrefer: theme.biomePrefer,
        biomeAvoid: theme.biomeAvoid,
        build: (dim2, center, siteId) => buildDungeon(dim2, center, siteId, theme)
      });
      registerRestoreHandler(theme.id, (center, siteId) => restoreDungeon(center, siteId, theme));
    }
  }
});

// src/world/castles.ts
import { BlockVolume as BlockVolume7, ItemStack as ItemStack19 } from "@minecraft/server";
var require_castles = __commonJS({
  "src/world/castles.ts"() {
    "use strict";
    init_util();
    init_placement();
    init_mobs();
    init_abilities();
    init_memory();
    init_dungeons();
    function box2(dim2, a, b, id) {
      try {
        dim2.fillBlocks(new BlockVolume7(a, b), id);
      } catch {
      }
    }
    function set(dim2, p, id) {
      try {
        dim2.setBlockType(p, id);
      } catch {
      }
    }
    function ringXZ(dim2, c, r, id, h, gapAngle, gapWidth = 0.5) {
      const n = Math.max(24, Math.round(r * 3));
      for (let i = 0; i < n; i++) {
        const a = i / n * Math.PI * 2;
        if (gapAngle !== void 0) {
          let d = Math.abs((a - gapAngle + Math.PI) % (Math.PI * 2) - Math.PI);
          if (d < gapWidth) continue;
        }
        const x = Math.round(c.x + Math.cos(a) * r);
        const z = Math.round(c.z + Math.sin(a) * r);
        for (let y = 0; y < h; y++) set(dim2, { x, y: c.y + y, z }, id);
      }
    }
    function* buildCastelo(dim2, center, siteId) {
      const R = rng(hashStr(siteId));
      clearStaleSitesNear(center, 90);
      resetChestCount(center);
      const c = { x: Math.floor(center.x), y: Math.floor(center.y) - 1, z: Math.floor(center.z) };
      const gapAngle = R.next() * Math.PI * 2;
      ringXZ(dim2, c, 40, "minecraft:cobblestone", 1, void 0, 0);
      ringXZ(dim2, c, 40, "minecraft:cracked_stone_bricks", 6, gapAngle, 0.45);
      ringXZ(dim2, c, 40, "minecraft:mossy_stone_bricks", 7, gapAngle, 0.45);
      yield;
      box2(dim2, { x: c.x - 38, y: c.y, z: c.z - 38 }, { x: c.x + 38, y: c.y, z: c.z + 38 }, "minecraft:cobblestone");
      for (let k = 0; k < 18; k++) {
        const x = c.x + R.int(-34, 34);
        const z = c.z + R.int(-34, 34);
        if (Math.hypot(x - c.x, z - c.z) < 16) continue;
        set(dim2, { x, y: c.y + 1, z }, R.pick(["minecraft:cobblestone", "minecraft:mossy_cobblestone", "minecraft:cracked_stone_bricks"]));
      }
      yield;
      for (const [dx, dz] of [[-34, -34], [34, -34], [-34, 34], [34, 34]]) {
        const h = R.int(10, 16);
        box2(dim2, { x: c.x + dx - 2, y: c.y, z: c.z + dz - 2 }, { x: c.x + dx + 2, y: c.y + h, z: c.z + dz + 2 }, "minecraft:stone_bricks");
        box2(dim2, { x: c.x + dx - 1, y: c.y + 1, z: c.z + dz - 1 }, { x: c.x + dx + 1, y: c.y + h - 1, z: c.z + dz + 1 }, "minecraft:air");
        yield;
      }
      box2(dim2, { x: c.x - 16, y: c.y, z: c.z - 16 }, { x: c.x + 16, y: c.y + 8, z: c.z + 16 }, "minecraft:stone_bricks");
      box2(dim2, { x: c.x - 15, y: c.y + 1, z: c.z - 15 }, { x: c.x + 15, y: c.y + 7, z: c.z + 15 }, "minecraft:air");
      box2(dim2, { x: c.x - 15, y: c.y, z: c.z - 15 }, { x: c.x + 15, y: c.y, z: c.z + 15 }, "minecraft:deepslate_tiles");
      for (const [dx, dz] of [[-14, 0], [14, 0], [0, -14], [0, 14]]) box2(dim2, { x: c.x + dx - 1, y: c.y + 1, z: c.z + dz - 1 }, { x: c.x + dx + 1, y: c.y + 3, z: c.z + dz + 1 }, "minecraft:air");
      for (let k = 0; k < 6; k++) set(dim2, { x: c.x + R.int(-13, 13), y: c.y + 1, z: c.z + R.int(-13, 13) }, "minecraft:cobweb");
      yield;
      const throne = { x: c.x, y: c.y + 1, z: c.z };
      box2(dim2, { x: throne.x - 2, y: c.y, z: throne.z - 2 }, { x: throne.x + 2, y: c.y, z: throne.z + 2 }, "minecraft:chiseled_stone_bricks");
      for (const [dx, dz] of [[-9, -9], [9, -9], [-9, 9], [9, 9]]) box2(dim2, { x: c.x + dx - 1, y: c.y, z: c.z + dz - 1 }, { x: c.x + dx + 1, y: c.y + 8, z: c.z + dz + 1 }, "minecraft:cracked_stone_bricks");
      for (let k = 0; k < 4; k++) {
        const a = Math.PI / 2 * k + Math.PI / 4;
        set(dim2, { x: Math.round(c.x + Math.cos(a) * 12), y: c.y + 1, z: Math.round(c.z + Math.sin(a) * 12) }, "minecraft:soul_torch");
      }
      yield;
      const castleChest = { x: c.x + 10, y: c.y + 1, z: c.z + 10 };
      set(dim2, castleChest, "minecraft:chest");
      try {
        const inv = dim2.getBlock(castleChest)?.getComponent("minecraft:inventory")?.container;
        if (inv) {
          inv.addItem(new ItemStack19("fendas:pena_celeste", 10 + R.int(0, 10)));
          inv.addItem(new ItemStack19("minecraft:gold_ingot", R.int(2, 5)));
          inv.addItem(new ItemStack19("minecraft:iron_ingot", R.int(2, 6)));
        }
      } catch {
      }
      recordChest(center);
      yield;
      for (let k = 0; k < 2; k++) {
        const a = R.next() * Math.PI * 2;
        spawnMob(dim2, "bandido_raso", { x: c.x + Math.cos(a) * 24, y: c.y + 1, z: c.z + Math.sin(a) * 24 }, { tag: "fendas_castle_mob:" + siteId });
      }
      registerBossSite({ siteId, kind: "rei_sitiado", label: "O Rei Sitiado (Castelo em Ru\xEDnas)", arena: { x: throne.x + 0.5, y: throne.y, z: throne.z + 0.5 }, radius: 11 });
      registerDiscoverySite(siteId, "Castelo em Ru\xEDnas", { x: c.x + 0.5, y: c.y, z: c.z + 0.5 });
      log(`castelo em ru\xEDnas (${siteId}) montado @ ${c.x},${c.z}`);
      yield;
    }
    function restoreCastelo(center, siteId) {
      const c = { x: Math.floor(center.x), y: Math.floor(center.y) - 1, z: Math.floor(center.z) };
      registerBossSite({ siteId, kind: "rei_sitiado", label: "O Rei Sitiado (Castelo em Ru\xEDnas)", arena: { x: c.x + 0.5, y: c.y + 1, z: c.z + 0.5 }, radius: 11 });
      registerDiscoverySite(siteId, "Castelo em Ru\xEDnas", { x: c.x + 0.5, y: c.y, z: c.z + 0.5 });
    }
    registerStructureType({
      id: "castelo_ruinas",
      regionSize: 3e3,
      triggerRadius: 200,
      footprint: 44,
      biomeAvoid: ["ocean", "river", "beach", "swamp", "jungle", "mushroom_fields"],
      build: buildCastelo
    });
    registerRestoreHandler("castelo_ruinas", restoreCastelo);
    function* buildForte(dim2, center, siteId) {
      const R = rng(hashStr(siteId));
      clearStaleSitesNear(center, 60);
      resetChestCount(center);
      const c = { x: Math.floor(center.x), y: Math.floor(center.y) - 1, z: Math.floor(center.z) };
      const gapAngle = R.next() * Math.PI * 2;
      ringXZ(dim2, c, 16, "minecraft:oak_log", 4, gapAngle, 0.4);
      ringXZ(dim2, c, 16, "minecraft:cobblestone", 1, void 0, 0);
      yield;
      for (const a of [Math.PI / 4, 3 * Math.PI / 4, 5 * Math.PI / 4, 7 * Math.PI / 4]) {
        const x = Math.round(c.x + Math.cos(a) * 16);
        const z = Math.round(c.z + Math.sin(a) * 16);
        box2(dim2, { x: x - 1, y: c.y, z: z - 1 }, { x: x + 1, y: c.y + 6, z: z + 1 }, "minecraft:oak_log");
        box2(dim2, { x: x - 1, y: c.y + 4, z: z - 1 }, { x: x + 1, y: c.y + 4, z: z + 1 }, "minecraft:oak_planks");
      }
      yield;
      box2(dim2, { x: c.x - 8, y: c.y, z: c.z + 4 }, { x: c.x - 4, y: c.y + 2, z: c.z + 8 }, "minecraft:iron_bars");
      box2(dim2, { x: c.x - 7, y: c.y + 1, z: c.z + 5 }, { x: c.x - 5, y: c.y + 1, z: c.z + 7 }, "minecraft:air");
      yield;
      for (let k = 0; k < 4; k++) set(dim2, { x: c.x + R.int(-12, 12), y: c.y + 1, z: c.z + R.int(-12, 12) }, "minecraft:campfire");
      const forteChest = { x: c.x - 8, y: c.y + 1, z: c.z + 2 };
      set(dim2, forteChest, "minecraft:chest");
      try {
        const inv = dim2.getBlock(forteChest)?.getComponent("minecraft:inventory")?.container;
        if (inv) {
          inv.addItem(new ItemStack19("fendas:pena_celeste", 6 + R.int(0, 8)));
          inv.addItem(new ItemStack19("minecraft:arrow", 16));
          inv.addItem(new ItemStack19("minecraft:iron_ingot", R.int(1, 3)));
        }
      } catch {
      }
      recordChest(center);
      const tent = { x: c.x, y: c.y + 1, z: c.z - 6 };
      box2(dim2, { x: tent.x - 5, y: c.y, z: tent.z - 5 }, { x: tent.x + 5, y: c.y, z: tent.z + 5 }, "minecraft:red_wool");
      box2(dim2, { x: tent.x - 4, y: c.y, z: tent.z - 4 }, { x: tent.x + 4, y: c.y, z: tent.z + 4 }, "minecraft:cobblestone");
      yield;
      for (let k = 0; k < 2 + R.int(0, 1); k++) {
        const a = R.next() * Math.PI * 2;
        spawnMob(dim2, R.chance(0.3) ? "bandido_arqueiro" : "bandido_raso", { x: c.x + Math.cos(a) * 12, y: c.y + 1, z: c.z + Math.sin(a) * 12 }, { tag: "fendas_fort_mob:" + siteId });
      }
      registerBossSite({ siteId, kind: "capitao_bandido", label: "Capit\xE3o Bandido (Forte de Bandidos)", arena: { x: tent.x + 0.5, y: tent.y, z: tent.z + 0.5 }, radius: 8 });
      registerDiscoverySite(siteId, "Forte de Bandidos", { x: c.x + 0.5, y: c.y, z: c.z + 0.5 });
      log(`forte de bandidos (${siteId}) montado @ ${c.x},${c.z}`);
      yield;
    }
    function restoreForte(center, siteId) {
      const c = { x: Math.floor(center.x), y: Math.floor(center.y) - 1, z: Math.floor(center.z) };
      const tent = { x: c.x, y: c.y + 1, z: c.z - 6 };
      registerBossSite({ siteId, kind: "capitao_bandido", label: "Capit\xE3o Bandido (Forte de Bandidos)", arena: { x: tent.x + 0.5, y: tent.y, z: tent.z + 0.5 }, radius: 8 });
      registerDiscoverySite(siteId, "Forte de Bandidos", { x: c.x + 0.5, y: c.y, z: c.z + 0.5 });
    }
    registerStructureType({
      id: "forte_bandidos",
      regionSize: 1200,
      triggerRadius: 150,
      footprint: 22,
      biomeAvoid: ["ocean", "river", "beach", "swamp", "jungle", "frozen", "snow", "ice"],
      build: buildForte
    });
    registerRestoreHandler("forte_bandidos", restoreForte);
    var TOWER_FLOORS = 5;
    var TOWER_FLOOR_H = 4;
    function* buildTorre(dim2, center, siteId) {
      const R = rng(hashStr(siteId));
      clearStaleSitesNear(center, 30);
      resetChestCount(center);
      const c = { x: Math.floor(center.x), y: Math.floor(center.y) - 1, z: Math.floor(center.z) };
      const RAD = 5;
      const totalH = TOWER_FLOORS * TOWER_FLOOR_H + 2;
      for (let y = 0; y < totalH; y++) {
        const shell = y % (TOWER_FLOOR_H * 2) < TOWER_FLOOR_H ? "minecraft:quartz_bricks" : "minecraft:purpur_block";
        for (let i = 0; i < 28; i++) {
          const a = i / 28 * Math.PI * 2;
          set(dim2, { x: Math.round(c.x + Math.cos(a) * RAD), y: c.y + y, z: Math.round(c.z + Math.sin(a) * RAD) }, shell);
        }
        if (y % 6 === 0) yield;
      }
      box2(dim2, { x: c.x - RAD + 1, y: c.y, z: c.z - RAD + 1 }, { x: c.x + RAD - 1, y: c.y + totalH, z: c.z + RAD - 1 }, "minecraft:air");
      for (let f = 0; f <= TOWER_FLOORS; f++) {
        const fy = c.y + f * TOWER_FLOOR_H;
        box2(dim2, { x: c.x - RAD + 1, y: fy, z: c.z - RAD + 1 }, { x: c.x + RAD - 1, y: fy, z: c.z + RAD - 1 }, f === TOWER_FLOORS ? "minecraft:purpur_pillar" : "minecraft:end_stone_bricks");
        box2(dim2, { x: c.x - 1, y: fy, z: c.z - 1 }, { x: c.x + 1, y: fy, z: c.z + 1 }, "minecraft:air");
        if (f < TOWER_FLOORS) set(dim2, { x: c.x, y: fy + 1, z: c.z }, "minecraft:end_rod");
        const ang = f * 1.3;
        for (let s = 0; s < TOWER_FLOOR_H; s++) {
          const a = ang + s * 0.5;
          set(dim2, { x: Math.round(c.x + Math.cos(a) * 2), y: fy + s, z: Math.round(c.z + Math.sin(a) * 2) }, "minecraft:purpur_slab");
        }
        for (let k = 0; k < 2; k++) {
          const a = R.next() * Math.PI * 2;
          set(dim2, { x: Math.round(c.x + Math.cos(a) * (RAD - 2)), y: fy + 1, z: Math.round(c.z + Math.sin(a) * (RAD - 2)) }, R.pick(["minecraft:bookshelf", "minecraft:amethyst_block", "minecraft:purple_stained_glass"]));
        }
        if (f === 2) {
          set(dim2, { x: c.x + 2, y: fy + 1, z: c.z }, "minecraft:lever");
        }
        if (f >= 1 && f < TOWER_FLOORS && R.chance(0.6)) spawnMob(dim2, "cultista_iniciado", { x: c.x + 2.5, y: fy + 1, z: c.z }, { tag: "fendas_tower_mob:" + siteId });
        yield;
      }
      const topY = c.y + TOWER_FLOORS * TOWER_FLOOR_H + 1;
      box2(dim2, { x: c.x - RAD + 1, y: topY, z: c.z - RAD + 1 }, { x: c.x + RAD - 1, y: topY, z: c.z + RAD - 1 }, "minecraft:end_stone_bricks");
      box2(dim2, { x: c.x - 1, y: topY - 1, z: c.z - 1 }, { x: c.x + 1, y: topY - 1, z: c.z + 1 }, "minecraft:end_stone_bricks");
      for (let k = 0; k < 4; k++) {
        const a = Math.PI / 2 * k;
        set(dim2, { x: Math.round(c.x + Math.cos(a) * 3), y: topY + 1, z: Math.round(c.z + Math.sin(a) * 3) }, "minecraft:lectern");
      }
      const chestPos = { x: c.x, y: topY + 1, z: c.z };
      set(dim2, chestPos, "minecraft:chest");
      try {
        const inv = dim2.getBlock(chestPos)?.getComponent("minecraft:inventory")?.container;
        if (inv) {
          const spellIds = Object.keys(SKILLS).filter((id) => SKILLS[id].school === "feitico" || SKILLS[id].school === "encantamento");
          const picks = /* @__PURE__ */ new Set();
          while (picks.size < Math.min(2, spellIds.length)) picks.add(R.pick(spellIds));
          let slot = 0;
          for (const id of picks) inv.setItem(slot++, makeScroll(id, ABILITIES.get(id)?.name ?? id));
          inv.setItem(slot, new ItemStack19("minecraft:amethyst_shard", 2 + R.int(0, 3)));
        }
      } catch {
      }
      recordChest(center);
      fx(dim2, "fendas:column", { ...chestPos, y: chestPos.y + 1 }, { color: COL.arcano, radius: 0.8, count: 30, speed: 2 });
      sound(dim2, "random.orb", chestPos, 0.8, 1.2);
      for (let k = 0; k < 2; k++) {
        const a = R.next() * Math.PI * 2;
        spawnMob(dim2, "cultista_iniciado", { x: c.x + Math.cos(a) * 2, y: topY + 1, z: c.z + Math.sin(a) * 2 }, { tag: "fendas_tower_mob:" + siteId });
      }
      registerDiscoverySite(siteId, "Torre do Mago Abandonada", { x: c.x + 0.5, y: c.y, z: c.z + 0.5 });
      log(`torre do mago abandonada (${siteId}) montada @ ${c.x},${c.z}, ba\xFA em ${chestPos.x},${chestPos.y},${chestPos.z}`);
      yield;
    }
    function restoreTorre(center, siteId) {
      const c = { x: Math.floor(center.x), y: Math.floor(center.y) - 1, z: Math.floor(center.z) };
      registerDiscoverySite(siteId, "Torre do Mago Abandonada", { x: c.x + 0.5, y: c.y, z: c.z + 0.5 });
    }
    registerStructureType({
      id: "torre_mago",
      regionSize: 1500,
      triggerRadius: 150,
      footprint: 10,
      biomeAvoid: ["ocean", "river", "beach"],
      build: buildTorre
    });
    registerRestoreHandler("torre_mago", restoreTorre);
  }
});

// src/main.ts
init_util();
init_data();
init_combat();
init_projectiles();
import {
  CommandPermissionLevel,
  CustomCommandParamType,
  CustomCommandStatus,
  EquipmentSlot as EquipmentSlot11,
  system as system32,
  world as world29
} from "@minecraft/server";

// src/combat/vfx.ts
init_util();
import { EquipmentSlot as EquipmentSlot9, system as system15, world as world12 } from "@minecraft/server";
var AURAS = [
  ["fire_aspect", 1, "fendas:embers", COL.fogo, "minecraft:basic_flame_particle", 0.9],
  ["flame", 1, "fendas:embers", COL.fogo, "minecraft:basic_flame_particle", 0.8],
  ["smite", 1, "fendas:mote", COL.alma, "minecraft:blue_flame_particle", 0.8],
  ["bane_of_arthropods", 1, "fendas:mote", COL.maldicao, "", 0.6],
  ["sharpness", 4, "fendas:mote", COL.branco, "", 0.6],
  ["power", 4, "fendas:mote", COL.branco, "", 0.6],
  ["knockback", 1, "fendas:mote", COL.vento, "", 0.4],
  ["punch", 1, "fendas:mote", COL.vento, "", 0.4],
  ["looting", 1, "fendas:mote", COL.esmeralda, "", 0.35],
  ["frost_walker", 1, "fendas:flakes", COL.gelo, "", 0.5],
  ["density", 1, "fendas:mote", COL.cobre, "", 0.4],
  ["wind_burst", 1, "fendas:mote", COL.vento, "", 0.6],
  ["mending", 1, "fendas:mote", COL.sagrado, "", 0.25]
];
var LORE_AURAS = [
  ["fendas:lamina", "fendas:bolt", COL.raio],
  ["fendas:arco", "fendas:feathers", COL.branco],
  ["fendas:cajado", "fendas:runes", COL.arcano]
];
function handPos(p) {
  const head = p.getHeadLocation();
  const { fwd, right } = basisFromYaw(p.getRotation().y);
  return {
    x: head.x + fwd.x * 0.45 + right.x * 0.38,
    y: head.y - 0.55,
    z: head.z + fwd.z * 0.45 + right.z * 0.38
  };
}
function startVfx() {
  system15.runInterval(() => {
    for (const p of world12.getAllPlayers()) {
      try {
        const item = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot9.Mainhand);
        if (!item) continue;
        const parts = [];
        const ench = item.getComponent("minecraft:enchantable");
        if (ench) {
          for (const e of ench.getEnchantments()) {
            for (const [id, lv, eff, col, van, ch] of AURAS) if (e.type.id === id && e.level >= lv) parts.push([eff, col, van, ch]);
          }
        }
        const lore2 = item.getLore().join("|");
        for (const [mark, eff, col] of LORE_AURAS) if (lore2.includes(mark)) parts.push([eff, col, "", 0.7]);
        if (!parts.length) continue;
        const base2 = handPos(p);
        for (const [eff, col, van, ch] of parts) {
          if (Math.random() > ch) continue;
          const k = Math.random() * 0.7;
          const at = { x: base2.x + (Math.random() - 0.5) * 0.15, y: base2.y + k, z: base2.z + (Math.random() - 0.5) * 0.15 };
          const o = { color: col, count: 1, speed: 0.15, size: 0.07, life: 0.5, radius: 0.05 };
          if (eff === "fendas:bolt") o.size = 0.18;
          if (eff === "fendas:runes") o.size = 0.12;
          if (eff === "fendas:feathers") Object.assign(o, { size: 0.12, speed: 0.4 });
          fx(p.dimension, eff, at, o);
          if (van && Math.random() < 0.5) particle(p.dimension, van, at);
        }
      } catch {
      }
    }
  }, 3);
}

// src/test/vitrine.ts
init_util();
import { Player as Player19, system as system16, world as world13 } from "@minecraft/server";
var SHOW = [
  ["C\xEDrculo m\xE1gico", "fendas:circle", { color: COL.arcano, radius: 4, life: 1.5 }, "cast_raise"],
  ["Runas", "fendas:runes", { color: COL.arcano, radius: 1.5, count: 12 }],
  ["Explos\xE3o arcana", "fendas:burst", { color: COL.arcano, count: 50, speed: 6 }, "cast_forward"],
  ["Onda de choque", "fendas:ring", { color: COL.sangue, radius: 6, count: 60, size: 0.3 }, "roar"],
  ["Coluna de luz", "fendas:column", { color: COL.sagrado, radius: 1, count: 50, speed: 4 }],
  ["Espiral de vento", "fendas:spiral", { color: COL.vento, radius: 1.5, count: 60, speed: 4 }],
  ["Fuma\xE7a sombria", "fendas:smoke", { count: 20, radius: 0.8, size: 0.6 }],
  ["Brasas", "fendas:embers", { count: 40, radius: 0.8 }],
  ["Penas", "fendas:feathers", { color: COL.branco, count: 20, speed: 2.5 }],
  ["Folhas", "fendas:leaves", { color: COL.natureza, count: 25, speed: 2 }],
  ["P\xE9talas fe\xE9ricas", "fendas:petals", { color: COL.feerico, count: 30, speed: 2 }],
  ["Cristais", "fendas:shards", { color: COL.cobre, count: 30, speed: 6 }, "slam"],
  ["Flocos", "fendas:flakes", { color: COL.gelo, count: 25, speed: 1.5 }],
  ["Raios", "fendas:bolt", { color: COL.raio, count: 8, size: 0.5 }, "palm"],
  ["Almas", "fendas:wisp", { color: COL.maldicao, count: 8, radius: 0.8 }],
  ["Orbe", "fendas:orb", { color: COL.arcano, size: 1.5, life: 0.8 }],
  ["Alerta de ataque", "fendas:alert", { radius: 5, life: 1.2 }]
];
function show(p, i) {
  const [name, id, o, a] = SHOW[i];
  const v = p.getViewDirection();
  const at = { x: p.location.x + v.x * 4, y: p.location.y, z: p.location.z + v.z * 4 };
  const grounded = id === "fendas:circle" || id === "fendas:alert" || id === "fendas:ring" || id === "fendas:column" || id === "fendas:spiral";
  fx(p.dimension, id, grounded ? up(at, 0.1) : up(at, 1.2), o);
  if (a) anim(p, a);
  try {
    p.onScreenDisplay.setActionBar(`\xA7b${name} \xA77(${id})`);
  } catch {
  }
}
function runVitrine(p, want) {
  want = want.trim().toLowerCase();
  if (want) {
    const i = SHOW.findIndex(([n, id]) => id.endsWith(want) || n.toLowerCase().includes(want));
    if (i >= 0) show(p, i);
    else p.sendMessage("\xA77Efeitos: " + SHOW.map(([, id]) => id.replace("fendas:", "")).join(", "));
    return;
  }
  SHOW.forEach((_, i) => system16.runTimeout(() => show(p, i), i * 40));
}
function startVitrine() {
  system16.afterEvents.scriptEventReceive.subscribe((ev) => {
    if (ev.id !== "fendas:vitrine") return;
    const ps = ev.sourceEntity instanceof Player19 ? [ev.sourceEntity] : world13.getAllPlayers();
    const want = ev.message.trim().toLowerCase();
    for (const p of ps) {
      if (want) {
        const i = SHOW.findIndex(([n, id]) => id.endsWith(want) || n.toLowerCase().includes(want));
        if (i >= 0) show(p, i);
        continue;
      }
      SHOW.forEach((_, i) => system16.runTimeout(() => show(p, i), i * 40));
    }
  });
}

// src/core/soulbound.ts
init_util();
import { ItemStack as ItemStack6, system as system17, world as world14 } from "@minecraft/server";
var ESSENTIAL = /* @__PURE__ */ new Set(["fendas:emblema", "fendas:diario", "fendas:fragmento_fenda"]);
var LEGEND_MARKS = ["fendas:lamina", "fendas:arco", "fendas:cajado", "fendas:asa"];
function isSoulbound(it) {
  if (ESSENTIAL.has(it.typeId)) return true;
  try {
    const lore2 = it.getLore().join("|");
    return LEGEND_MARKS.some((m) => lore2.includes(m));
  } catch {
    return false;
  }
}
function bindInventory(p) {
  const c = p.getComponent("minecraft:inventory")?.container;
  if (!c) return;
  for (let i = 0; i < c.size; i++) {
    const it = c.getItem(i);
    if (!it || it.keepOnDeath || !isSoulbound(it)) continue;
    it.keepOnDeath = true;
    c.setItem(i, it);
  }
}
function has(p, id) {
  const c = p.getComponent("minecraft:inventory")?.container;
  if (!c) return true;
  for (let i = 0; i < c.size; i++) if (c.getItem(i)?.typeId === id) return true;
  return false;
}
function restoreEssentials(p, quiet = false) {
  const back = [];
  for (const [id, name] of [["fendas:emblema", "Emblema"], ["fendas:diario", "Di\xE1rio"]]) {
    if (has(p, id)) continue;
    const it = new ItemStack6(id, 1);
    it.keepOnDeath = true;
    const left = p.getComponent("minecraft:inventory")?.container?.addItem(it);
    if (left) p.dimension.spawnItem(left, p.location);
    back.push(name);
  }
  if (back.length && !quiet) msg(p, `\xA77O vento devolveu seu \xA7f${back.join(" e ")}\xA77.`);
  return back;
}
function startSoulbound() {
  world14.afterEvents.playerSpawn.subscribe((ev) => {
    const p = ev.player;
    system17.runTimeout(() => {
      try {
        if (!p.isValid) return;
        bindInventory(p);
        restoreEssentials(p);
      } catch {
      }
    }, ev.initialSpawn ? 60 : 10);
  });
  system17.runInterval(() => {
    for (const p of world14.getAllPlayers())
      try {
        bindInventory(p);
      } catch {
      }
  }, 100);
}

// src/main.ts
init_oficios();
init_camera();
init_lockon();
init_state();
init_weaponfx();
init_memory();
init_anim();
init_light();

// src/realm/santuario_npcs.ts
init_util();
init_arquipelago();
import { system as system25, world as world22 } from "@minecraft/server";

// src/ui/menu.ts
init_data();
init_util();
init_defs();
init_abilities();
init_state();
import { ItemStack as ItemStack14, system as system24 } from "@minecraft/server";
import { ActionFormData as ActionFormData3, MessageFormData as MessageFormData2, ModalFormData } from "@minecraft/server-ui";

// src/quests/quests.ts
init_data();
init_util();
init_arquipelago();
init_mobs();
import { ItemStack as ItemStack12, world as world18 } from "@minecraft/server";

// src/dungeon/expedicao.ts
init_data();
init_util();
import { BlockPermutation as BlockPermutation3, BlockVolume as BlockVolume3, ItemStack as ItemStack11, system as system20, world as world17 } from "@minecraft/server";

// src/core/items.ts
init_util();
import { ItemStack as ItemStack10 } from "@minecraft/server";
var MODIFIERS = {
  ventos: { name: "Ventos Fortes", desc: "Rajadas peri\xF3dicas empurram", bonus: 0.1 },
  blindados: { name: "Inimigos Blindados", desc: "Mobs com +30% de vida efetiva", bonus: 0.15 },
  sem_folego: { name: "Sem F\xF4lego", desc: "Stamina regenera 30% mais devagar", bonus: 0.2 },
  sangue: { name: "Sangue Fervente", desc: "Mobs explodem ao morrer", bonus: 0.15 },
  escuridao: { name: "Escurid\xE3o", desc: "Escurid\xE3o peri\xF3dica", bonus: 0.1 },
  tempo: { name: "Tempo Contado", desc: "B\xF4nus se terminar a tempo", bonus: 0.25 }
};
function makeKey(lvl, mods, seed) {
  const lv = Math.max(1, Math.min(10, Math.floor(lvl)));
  let m = mods;
  if (!m) {
    const n = lv <= 2 ? rand.int(0, 1) : lv <= 5 ? rand.int(1, 2) : rand.int(2, 3);
    const pool = Object.keys(MODIFIERS);
    m = [];
    while (m.length < n) {
      const x = rand.pick(pool);
      if (!m.includes(x)) m.push(x);
    }
  }
  const s = seed ?? rand.int(1, 2e9);
  const it = new ItemStack10("fendas:chave_expedicao", 1);
  it.nameTag = `\xA7bChave de Expedi\xE7\xE3o \xA7fNv ${lv}`;
  it.setLore([
    ...m.length ? m.map((x) => `\xA7c\u2022 ${MODIFIERS[x].name} \xA77(${MODIFIERS[x].desc})`) : ["\xA77Sem modificadores"],
    "\xA78Use no Altar do Santu\xE1rio",
    `\xA70fk:${lv}:${m.join(",")}:${s}`
  ]);
  return it;
}
function readKey(it) {
  if (!it || it.typeId !== "fendas:chave_expedicao") return void 0;
  const tag = it.getLore().find((l) => l.startsWith("\xA70fk:"));
  if (!tag) return { lvl: 1, mods: [], seed: rand.int(1, 1e9) };
  const [, lvl, mods, seed] = tag.slice(2).split(":");
  return { lvl: parseInt(lvl) || 1, mods: mods ? mods.split(",").filter(Boolean) : [], seed: parseInt(seed) || 1 };
}
function makeLegendary(kind) {
  let it;
  switch (kind) {
    case "lamina":
      it = new ItemStack10("minecraft:diamond_sword", 1);
      it.nameTag = "\xA76L\xE2mina Tempestuosa";
      it.setLore(["\xA77Golpes pesados t\xEAm 30% de chance de", "\xA77invocar um raio.", "\xA78fendas:lamina"]);
      break;
    case "arco":
      it = new ItemStack10("minecraft:bow", 1);
      it.nameTag = "\xA76Arco do C\xE9u Partido";
      it.setLore(["\xA77Flechas empurram os inimigos com for\xE7a.", "\xA78fendas:arco"]);
      break;
    case "cajado":
      it = new ItemStack10("fendas:cajado_ventania", 1);
      it.nameTag = "\xA76Cajado da Ventania";
      it.setLore(["\xA77Na m\xE3o secund\xE1ria: habilidades com mana", "\xA77custam 15% menos.", "\xA78fendas:cajado"]);
      break;
    default:
      it = new ItemStack10("minecraft:elytra", 1);
      it.nameTag = "\xA76Asa de Z\xE9fira";
      it.setLore(["\xA77N\xE3o se desgasta no Arquip\xE9lago.", "\xA78fendas:asa"]);
  }
  try {
    const ench = it.getComponent("minecraft:enchantable");
    if (kind === "lamina") ench?.addEnchantment({ type: "sharpness", level: 3 });
    if (kind === "arco") ench?.addEnchantment({ type: "power", level: 3 });
    if (kind === "asa") ench?.addEnchantment({ type: "unbreaking", level: 3 });
  } catch {
  }
  return it;
}

// src/dungeon/expedicao.ts
init_arquipelago();
init_mobs();
init_state();
init_data();
var PALETTES = [
  { wall: "minecraft:stone_bricks", floor: "minecraft:polished_andesite", light: "minecraft:sea_lantern", accent: "minecraft:mossy_stone_bricks" },
  { wall: "minecraft:quartz_bricks", floor: "minecraft:smooth_quartz", light: "minecraft:sea_lantern", accent: "minecraft:light_blue_stained_glass" },
  { wall: "minecraft:deepslate_bricks", floor: "minecraft:polished_deepslate", light: "minecraft:shroomlight", accent: "minecraft:cracked_deepslate_bricks" },
  { wall: "minecraft:prismarine_bricks", floor: "minecraft:dark_prismarine", light: "minecraft:sea_lantern", accent: "minecraft:prismarine" }
];
var CELL = 16;
var H = 10;
var GRID = 5;
var MOB_POOL = ["morto_ruina", "esqueleto_ruina", "andarilho", "brisante", "arqueiro_partido"];
var exps = /* @__PURE__ */ new Map();
var expeditions = () => [...exps.values()];
var expHooks = [];
var key = (i, j) => `${i},${j}`;
var dimE = () => world17.getDimension(DIM_EXP);
function cellOrigin(e, r) {
  return { x: e.origin.x + r.i * CELL, y: e.origin.y, z: e.origin.z + r.j * CELL };
}
function roomCenter(e, r) {
  const o = cellOrigin(e, r);
  return { x: o.x + 8.5, y: o.y + 1, z: o.z + 8.5 };
}
function planLayout(lvl, seed) {
  const R = rng(seed);
  const L = Math.min(12, 5 + lvl);
  const dirs = [
    [0, -1, "N", "S"],
    [0, 1, "S", "N"],
    [1, 0, "E", "W"],
    [-1, 0, "W", "E"]
  ];
  let path2 = [];
  for (let attempt = 0; attempt < 400 && path2.length < L; attempt++) {
    const start2 = [R.int(0, GRID - 1), R.int(0, GRID - 1)];
    const p = [start2];
    const seen = /* @__PURE__ */ new Set([key(...start2)]);
    while (p.length < L) {
      const [ci, cj] = p[p.length - 1];
      const opts = dirs.map(([di, dj]) => [ci + di, cj + dj]).filter(([a, b]) => a >= 0 && b >= 0 && a < GRID && b < GRID && !seen.has(key(a, b)));
      if (!opts.length) break;
      const n = R.pick(opts);
      p.push(n);
      seen.add(key(...n));
    }
    if (p.length > path2.length) path2 = p;
  }
  const rooms = [];
  const grid = /* @__PURE__ */ new Map();
  const mk = (i, j, type) => {
    const r = { k: rooms.length, i, j, type, doors: /* @__PURE__ */ new Set(), entered: false, cleared: false, sealed: false, wave: 0, rested: /* @__PURE__ */ new Set() };
    rooms.push(r);
    grid.set(key(i, j), r);
    return r;
  };
  const link2 = (a, b) => {
    for (const [di, dj, d, od] of dirs)
      if (a.i + di === b.i && a.j + dj === b.j) {
        a.doors.add(d);
        b.doors.add(od);
      }
  };
  const mid = Math.floor(path2.length / 2);
  path2.forEach(([i, j], idx) => {
    let t;
    if (idx === 0) t = "entrada";
    else if (idx === path2.length - 1) t = "guardiao";
    else if (idx === mid) t = "descanso";
    else
      t = R.weighted([
        ["combate", 5],
        ["elite", lvl >= 2 ? 2 : 0.5],
        ["plataformas", 2],
        ["armadilha", 2]
      ]);
    const r = mk(i, j, t);
    if (idx > 0) link2(rooms[idx - 1], r);
  });
  const branches = lvl >= 3 ? 2 : 1;
  for (let b = 0; b < branches; b++) {
    for (let tries = 0; tries < 20; tries++) {
      const host = rooms[R.int(1, Math.max(1, path2.length - 2))];
      const [di, dj] = R.pick(dirs);
      const ni = host.i + di;
      const nj = host.j + dj;
      if (ni < 0 || nj < 0 || ni >= GRID || nj >= GRID || grid.has(key(ni, nj))) continue;
      const r = mk(ni, nj, R.chance(0.55) ? "tesouro" : "puzzle");
      link2(host, r);
      break;
    }
  }
  return { rooms, grid, palette: R.pick(PALETTES), rand: R };
}
function doorBox(o, d) {
  switch (d) {
    case "N":
      return [{ x: o.x + 7, y: o.y + 1, z: o.z }, { x: o.x + 9, y: o.y + 3, z: o.z }];
    case "S":
      return [{ x: o.x + 7, y: o.y + 1, z: o.z + CELL }, { x: o.x + 9, y: o.y + 3, z: o.z + CELL }];
    case "W":
      return [{ x: o.x, y: o.y + 1, z: o.z + 7 }, { x: o.x, y: o.y + 3, z: o.z + 9 }];
    default:
      return [{ x: o.x + CELL, y: o.y + 1, z: o.z + 7 }, { x: o.x + CELL, y: o.y + 3, z: o.z + 9 }];
  }
}
function setDoors(e, r, block) {
  const dim2 = dimE();
  const o = cellOrigin(e, r);
  for (const d of r.doors) {
    const [a, b] = doorBox(o, d);
    try {
      dim2.fillBlocks(new BlockVolume3(a, b), block);
    } catch {
    }
  }
  r.sealed = block !== "minecraft:air";
}
var LEVER_COLORS = ["minecraft:red_wool", "minecraft:lime_wool", "minecraft:blue_wool"];
function* buildRoom(e, r, R) {
  const dim2 = dimE();
  const o = cellOrigin(e, r);
  const P2 = e.palette;
  const box2 = (a, b, id) => dim2.fillBlocks(new BlockVolume3(a, b), id);
  box2(o, { x: o.x + CELL, y: o.y + H, z: o.z + CELL }, P2.wall);
  yield;
  box2({ x: o.x + 1, y: o.y + 1, z: o.z + 1 }, { x: o.x + CELL - 1, y: o.y + H - 1, z: o.z + CELL - 1 }, "minecraft:air");
  box2({ x: o.x + 1, y: o.y, z: o.z + 1 }, { x: o.x + CELL - 1, y: o.y, z: o.z + CELL - 1 }, P2.floor);
  for (let k = 0; k < 6; k++) {
    const side = R.int(0, 3);
    const t = R.int(2, CELL - 2);
    const y = o.y + R.int(1, 5);
    const pos = side === 0 ? { x: o.x + t, y, z: o.z } : side === 1 ? { x: o.x + t, y, z: o.z + CELL } : side === 2 ? { x: o.x, y, z: o.z + t } : { x: o.x + CELL, y, z: o.z + t };
    dim2.setBlockType(pos, P2.accent);
  }
  for (const [dx, dz] of [[4, 4], [12, 4], [4, 12], [12, 12]]) dim2.setBlockType({ x: o.x + dx, y: o.y + H, z: o.z + dz }, P2.light);
  yield;
  for (const d of r.doors) {
    const [a, b] = doorBox(o, d);
    box2(a, b, "minecraft:air");
  }
  const c = { x: o.x + 8, y: o.y, z: o.z + 8 };
  switch (r.type) {
    case "entrada":
    case "guardiao":
      if (r.type === "entrada") box2({ x: c.x - 1, y: c.y, z: c.z - 1 }, { x: c.x + 1, y: c.y, z: c.z + 1 }, "minecraft:light_blue_glazed_terracotta");
      else box2({ x: c.x - 2, y: c.y, z: c.z - 2 }, { x: c.x + 2, y: c.y, z: c.z + 2 }, "minecraft:chiseled_stone_bricks");
      break;
    case "plataformas": {
      box2({ x: o.x + 2, y: o.y, z: o.z + 2 }, { x: o.x + CELL - 2, y: o.y, z: o.z + CELL - 2 }, "minecraft:air");
      box2({ x: c.x - 1, y: c.y, z: c.z - 1 }, { x: c.x + 1, y: c.y, z: c.z + 1 }, P2.floor);
      for (const d of r.doors) {
        const [a] = doorBox(o, d);
        const sx = Math.sign(c.x - a.x);
        const sz = Math.sign(c.z - (a.z + (d === "W" || d === "E" ? 1 : 0)));
        for (let s = 2; s <= 6; s += 2) {
          const px = d === "W" || d === "E" ? a.x + sx * s : c.x + R.int(-1, 1);
          const pz = d === "N" || d === "S" ? a.z + sz * s : c.z + R.int(-1, 1);
          box2({ x: px, y: c.y, z: pz }, { x: px + 1, y: c.y, z: pz + 1 }, P2.floor);
        }
      }
      break;
    }
    case "armadilha":
      for (let z = o.z + 3; z <= o.z + CELL - 3; z += 4) box2({ x: o.x + 1, y: o.y, z }, { x: o.x + CELL - 1, y: o.y, z }, "minecraft:magma");
      break;
    case "puzzle": {
      const order = [0, 1, 2];
      for (let k = 2; k > 0; k--) {
        const m = R.int(0, k);
        [order[k], order[m]] = [order[m], order[k]];
      }
      r.order = order;
      r.step = 0;
      r.levers = [];
      for (let k = 0; k < 3; k++) {
        const lp = { x: o.x + 5 + k * 3, y: o.y + 1, z: o.z + 9 };
        dim2.setBlockType({ ...lp, y: o.y }, LEVER_COLORS[k]);
        try {
          dim2.getBlock(lp)?.setPermutation(BlockPermutation3.resolve("minecraft:lever", { lever_direction: "up_north_south", open_bit: false }));
        } catch (err) {
          log("alavanca", String(err));
        }
        r.levers.push(lp);
        dim2.setBlockType({ x: o.x + 6 + k * 2, y: o.y + 5, z: o.z + 1 }, LEVER_COLORS[order[k]]);
      }
      dim2.setBlockType({ x: o.x + 8, y: o.y + 6, z: o.z + 1 }, "minecraft:glowstone");
      break;
    }
    case "tesouro":
      r.mimic = R.chance(0.15);
      placeChest2(e, r, R);
      break;
    case "descanso":
      dim2.setBlockType({ x: c.x, y: c.y + 1, z: c.z }, "minecraft:campfire");
      for (const [dx, dz] of [[-2, 0], [2, 0], [0, -2], [0, 2]]) dim2.setBlockType({ x: c.x + dx, y: c.y + 1, z: c.z + dz }, "minecraft:oak_log");
      break;
  }
  yield;
}
function lootFor(lvl, R) {
  const out = [new ItemStack11("fendas:pena_celeste", 3 + lvl * 2 + R.int(0, 3))];
  const pool = [
    ["minecraft:iron_ingot", 3, 8],
    ["minecraft:gold_ingot", 2, 6],
    ["minecraft:diamond", 1, Math.max(1, Math.floor(lvl / 2))],
    ["minecraft:emerald", 2, 6],
    ["minecraft:golden_apple", 1, 2],
    ["minecraft:ender_pearl", 1, 3],
    ["fendas:cristal_brisa", 1, 4],
    ["minecraft:experience_bottle", 3, 8]
  ];
  for (let k = 0; k < 2 + Math.floor(lvl / 3); k++) {
    const [id, lo, hi] = R.pick(pool);
    out.push(new ItemStack11(id, R.int(lo, hi)));
  }
  if (lvl >= 4 && R.chance(0.08 * lvl)) out.push(new ItemStack11("minecraft:netherite_scrap", 1));
  return out;
}
var chests = /* @__PURE__ */ new Map();
var isSharedChest = (v) => chests.has(ckey(v));
var ckey = (v) => `${Math.floor(v.x)},${Math.floor(v.y)},${Math.floor(v.z)}`;
function placeChest2(e, r, R) {
  const dim2 = dimE();
  const c = roomCenter(e, r);
  const pos = { x: Math.floor(c.x), y: Math.floor(c.y), z: Math.floor(c.z) };
  dim2.setBlockType(pos, "minecraft:chest");
  chests.set(ckey(pos), { exp: e.id, lvl: e.lvl, seed: R.int(0, 2147483647), room: r, claimed: /* @__PURE__ */ new Set() });
  fx(dim2, "fendas:column", pos, { color: COL.sagrado, radius: 0.6, count: 20, speed: 2 });
}
function hashId(s) {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}
function openSharedChest(p, pos, ch) {
  const e = exps.get(ch.exp);
  if (ch.room.mimic && e) {
    ch.room.mimic = false;
    spawnWave(e, ch.room, 1, ["andarilho"], { name: "\xA75M\xEDmico", hpmul: 2 });
    for (const pl of dimE().getPlayers({ location: pos, maxDistance: 40 })) msg(pl, "\xA75O ba\xFA tinha dentes! \xA77Derrotem o M\xEDmico e o ba\xFA continua a\xED.");
    return;
  }
  if (ch.claimed.has(p.id)) {
    p.onScreenDisplay.setActionBar("\xA77Voc\xEA j\xE1 pegou a sua parte deste ba\xFA.");
    return;
  }
  ch.claimed.add(p.id);
  const items = lootFor(ch.lvl, rng((ch.seed ^ hashId(p.id)) >>> 0));
  rewardItems(p, items);
  const at = { x: pos.x + 0.5, y: pos.y + 1, z: pos.z + 0.5 };
  fx(p.dimension, "fendas:burst", at, { color: COL.sagrado, count: 24, speed: 3 });
  fx(p.dimension, "fendas:mote", at, { color: COL.branco, count: 10, speed: 1 });
  sound(p.dimension, "random.chestopen", at, 0.8, 1);
  sound(p.dimension, "random.orb", at, 0.6, 1.3);
  const names = items.map((it) => `${it.amount}\xD7 ${it.typeId.replace(/^\w+:/, "").replace(/_/g, " ")}`).join("\xA77, \xA7f");
  msg(p, `\xA76Sua parte do ba\xFA: \xA7f${names}`);
  const party = e?.party.length ?? 1;
  const left = Math.max(0, party - ch.claimed.size);
  p.onScreenDisplay.setActionBar(left ? `\xA7eLoot compartilhado: \xA77faltam ${left} do grupo abrirem` : "\xA7aTodo o grupo pegou sua parte.");
}
function scaling(e) {
  const n = Math.max(1, e.party.length);
  return {
    hpmul: (1 + 0.15 * e.lvl) * (1 + 0.35 * (n - 1)) * (e.mods.includes("blindados") ? 1.3 : 1),
    dmgmul: 1 + 0.1 * e.lvl
  };
}
var building = false;
async function startExpedition(party, info) {
  if (building) {
    for (const p of party) msg(p, "\xA77Outra expedi\xE7\xE3o est\xE1 sendo montada. Tente em alguns segundos.");
    return false;
  }
  building = true;
  try {
    const slot = worldGet("exp_slot", 0);
    worldSet("exp_slot", (slot + 1) % 1024);
    const origin = { x: slot % 32 * 512 + 256, y: 64, z: Math.floor(slot / 32) * 512 + 256 };
    const plan = planLayout(info.lvl, info.seed);
    const e = {
      id: "e" + slot,
      slot,
      origin,
      lvl: info.lvl,
      mods: info.mods,
      seed: info.seed,
      party: party.map((p) => p.id),
      rooms: plan.rooms,
      grid: plan.grid,
      start: now(),
      done: false,
      doneAt: 0,
      absentTicks: 0,
      palette: plan.palette
    };
    const dim2 = dimE();
    const t0 = Date.now();
    await withArea(dim2, "fendas_exp_" + slot, { x: origin.x - 2, y: origin.y - 2, z: origin.z - 2 }, { x: origin.x + GRID * CELL + 2, y: origin.y + H + 2, z: origin.z + GRID * CELL + 2 }, async () => {
      await awaitJob(
        (function* () {
          for (let i = 0; i < GRID; i++)
            for (let j = 0; j < GRID; j++) {
              const o = { x: origin.x + i * CELL, y: origin.y, z: origin.z + j * CELL };
              dim2.fillBlocks(new BlockVolume3(o, { x: o.x + CELL, y: o.y + H, z: o.z + CELL }), "minecraft:air");
              yield;
            }
        })()
      );
      await awaitJob(
        (function* () {
          for (const r of e.rooms) yield* buildRoom(e, r, plan.rand);
        })()
      );
    });
    exps.set(e.id, e);
    log(`expedi\xE7\xE3o ${e.id} Nv${e.lvl} montada: ${e.rooms.length} salas em ${((Date.now() - t0) / 1e3).toFixed(1)} s`, e.rooms.map((r) => r.type).join(","));
    const entrance = e.rooms[0];
    const c = roomCenter(e, entrance);
    for (const p of party) {
      try {
        p.teleport({ x: c.x + 2.5, y: c.y, z: c.z }, { dimension: dim2 });
        if (e.mods.includes("sem_folego")) p.addTag("fendas_sem_folego");
        showTitle(p, `\xA7bExpedi\xE7\xE3o Nv ${e.lvl}`, {
          subtitle: e.mods.length ? "\xA7c" + e.mods.map((m) => MODIFIERS[m].name).join(" \xB7 ") : "\xA77Ru\xEDnas Celestes",
          fadeInDuration: 10,
          stayDuration: 60,
          fadeOutDuration: 20
        });
      } catch {
      }
    }
    return true;
  } catch (err) {
    log("falha ao montar expedi\xE7\xE3o", String(err));
    return false;
  } finally {
    building = false;
  }
}
function roomOf(e, loc) {
  const i = Math.floor((loc.x - e.origin.x) / CELL);
  const j = Math.floor((loc.z - e.origin.z) / CELL);
  const r = e.grid.get(key(i, j));
  if (!r) return void 0;
  const o = cellOrigin(e, r);
  if (loc.x < o.x + 1.5 || loc.x > o.x + CELL - 0.5 || loc.z < o.z + 1.5 || loc.z > o.z + CELL - 0.5) return void 0;
  return r;
}
function expOf(p) {
  for (const e of exps.values()) if (e.party.includes(p.id)) return e;
  for (const e of exps.values()) {
    const l = p.location;
    if (l.x >= e.origin.x - 4 && l.x <= e.origin.x + GRID * CELL + 4 && l.z >= e.origin.z - 4 && l.z <= e.origin.z + GRID * CELL + 4) return e;
  }
  return void 0;
}
function spawnPoints(e, r, n) {
  const c = roomCenter(e, r);
  const out = [];
  for (let k = 0; k < n; k++) {
    const a = k / n * Math.PI * 2 + Math.random();
    const rr = 3 + Math.random() * 3.5;
    out.push({ x: c.x + Math.cos(a) * rr, y: c.y, z: c.z + Math.sin(a) * rr });
  }
  return out;
}
var roomTag = (e, r) => `${e.id}_r${r.k}`;
function spawnWave(e, r, count, kinds, extra) {
  const dim2 = dimE();
  const { hpmul, dmgmul } = scaling(e);
  for (const pt of spawnPoints(e, r, count)) {
    particle(dim2, "minecraft:large_explosion", pt);
    spawnMob(dim2, kinds[Math.floor(Math.random() * kinds.length)], pt, { hpmul: hpmul * (extra?.hpmul ?? 1), dmgmul, tag: roomTag(e, r), name: extra?.name });
  }
  for (const pl of dim2.getEntities({ tags: [roomTag(e, r)] })) pl.addTag("exp_mob");
}
function roomMobs(e, r) {
  try {
    return dimE().getEntities({ tags: [roomTag(e, r)] }).filter(living);
  } catch {
    return [];
  }
}
function onEnter(e, r, p) {
  r.entered = true;
  const n = Math.max(1, e.party.length);
  switch (r.type) {
    case "combate":
      setDoors(e, r, "minecraft:iron_bars");
      spawnWave(e, r, 2 + Math.floor(e.lvl / 2) + n, MOB_POOL);
      r.wave = 1;
      msg(p, "\xA7cEmboscada! \xA77As portas se fecharam.");
      break;
    case "elite":
      setDoors(e, r, "minecraft:iron_bars");
      spawnWave(e, r, 1, [e.lvl >= 5 ? "andarilho" : "sentinela"], { name: "\xA7cElite das Ru\xEDnas", hpmul: 3 });
      r.wave = 1;
      break;
    case "guardiao":
      setDoors(e, r, "minecraft:iron_bars");
      spawnWave(e, r, 1, [e.lvl >= 6 ? "colosso" : "guardiao"], { name: `\xA74Guardi\xE3o Nv ${e.lvl}` });
      spawnWave(e, r, Math.floor(e.lvl / 3), MOB_POOL);
      r.wave = 1;
      for (const pl of playersNear(dimE(), p.location, 40))
        try {
          showTitle(pl, "\xA74Guardi\xE3o", { subtitle: "\xA77Derrote-o para concluir a expedi\xE7\xE3o", fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
        } catch {
        }
      break;
    case "armadilha":
      spawnWave(e, r, 2, ["esqueleto_ruina"]);
      r.cleared = true;
      msg(p, "\xA76Cuidado com o ch\xE3o quente e com as rajadas.");
      break;
    case "puzzle":
      msg(p, "\xA7eAs cores na parede indicam a ordem das alavancas (da esquerda para a direita).");
      break;
    default:
      r.cleared = true;
  }
}
function completeRoom(e, r) {
  r.cleared = true;
  setDoors(e, r, "minecraft:air");
  sound(dimE(), "random.levelup", roomCenter(e, r), 0.6, 1.4);
  if (r.type === "guardiao") completeExpedition(e, r);
}
function completeExpedition(e, r) {
  if (e.done) return;
  e.done = true;
  e.doneAt = now();
  const dim2 = dimE();
  const c = roomCenter(e, r);
  const o = cellOrigin(e, r);
  dim2.fillBlocks(new BlockVolume3({ x: o.x + 7, y: o.y, z: o.z + 11 }, { x: o.x + 9, y: o.y, z: o.z + 13 }), "minecraft:light_blue_glazed_terracotta");
  placeChest2(e, r, rng(e.seed ^ 48879));
  const elapsedMin = (now() - e.start) / 1200;
  const timed = e.mods.includes("tempo") && elapsedMin <= 8 + 2 * e.lvl;
  const bonus = 1 + e.mods.reduce((s, m) => s + (m === "tempo" ? timed ? MODIFIERS[m].bonus : 0 : MODIFIERS[m].bonus), 0);
  const players = dim2.getPlayers({ location: c, maxDistance: 120 }).filter((p) => expOf(p) === e);
  for (const p of players) {
    addXp(p, (100 + 60 * e.lvl) * bonus, "Expedi\xE7\xE3o");
    rewardItems(p, [new ItemStack11("fendas:pena_celeste", Math.round((4 + 2 * e.lvl) * bonus)), makeKey(Math.min(10, e.lvl + 1))]);
    try {
      showTitle(p, "\xA7aExpedi\xE7\xE3o conclu\xEDda", {
        subtitle: `\xA77${((now() - e.start) / 1200).toFixed(1)} min${timed ? " \xA7a(no tempo!)" : ""} \xB7 pise no portal azul para voltar`,
        fadeInDuration: 10,
        stayDuration: 70,
        fadeOutDuration: 20
      });
    } catch {
    }
  }
  for (const h of expHooks) h(players, e);
  broadcast(`\xA7b${players.map((p) => p.name).join(", ")} conclu\xEDram uma Expedi\xE7\xE3o Nv ${e.lvl}.`);
}
function cleanup(e) {
  exps.delete(e.id);
  for (const [k, ch] of chests) if (ch.exp === e.id) chests.delete(k);
  const dim2 = dimE();
  const o = e.origin;
  void withArea(dim2, "fendas_expc_" + e.slot, { x: o.x - 2, y: o.y - 2, z: o.z - 2 }, { x: o.x + GRID * CELL + 2, y: o.y + H + 2, z: o.z + GRID * CELL + 2 }, async () => {
    try {
      for (const ent of dim2.getEntities({ location: { x: o.x + 40, y: o.y + 5, z: o.z + 40 }, maxDistance: 70 }))
        if (ent.typeId !== "minecraft:player") ent.remove();
    } catch {
    }
    await awaitJob(
      (function* () {
        for (const r of e.rooms) {
          const c = cellOrigin(e, r);
          dim2.fillBlocks(new BlockVolume3(c, { x: c.x + CELL, y: c.y + H, z: c.z + CELL }), "minecraft:air");
          yield;
        }
      })()
    );
  });
  log("expedi\xE7\xE3o limpa:", e.id);
}
function leave(p) {
  p.removeTag("fendas_sem_folego");
  void toSantuario(p);
}
var lastSafe = /* @__PURE__ */ new Map();
var tickN = 0;
function tick() {
  tickN++;
  const dim2 = dimE();
  const players = dim2.getPlayers();
  for (const p of players) if (!expOf(p)) leave(p);
  for (const e of [...exps.values()]) {
    const inside = players.filter((p) => expOf(p) === e);
    if (!inside.length) {
      e.absentTicks += 10;
      if (e.absentTicks > (e.done ? 200 : 2400)) cleanup(e);
      continue;
    }
    e.absentTicks = 0;
    for (const p of inside) {
      const l = p.location;
      if (l.y < e.origin.y - 6) {
        const safe = lastSafe.get(p.id) ?? roomCenter(e, e.rooms[0]);
        p.teleport(safe);
        p.applyDamage(3, { cause: "fall" });
        continue;
      }
      if (p.isOnGround) lastSafe.set(p.id, { ...l });
      const r = roomOf(e, l);
      if (!r) continue;
      if (!r.entered) onEnter(e, r, p);
      if ((r.type === "entrada" || r.type === "guardiao" && e.done) && Math.abs(l.y - (e.origin.y + 1)) < 1.2) {
        const c = roomCenter(e, r);
        const pz = r.type === "guardiao" ? c.z + 4 : c.z;
        if (Math.abs(l.x - c.x) < 1.6 && Math.abs(l.z - pz) < 1.6) {
          leave(p);
          continue;
        }
      }
      if (r.type === "descanso" && !r.rested.has(p.id)) {
        const c = roomCenter(e, r);
        if (Math.hypot(l.x - c.x, l.z - c.z) < 3) {
          r.rested.add(p.id);
          const d = getData(p);
          const rt = getRT(p);
          rt.st = maxSt(d);
          rt.mp = maxMp(d);
          const h = p.getComponent("minecraft:health");
          if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * 0.5));
          msg(p, "\xA76A fogueira te aquece. \xA77(+50% vida, stamina e mana cheias)");
          ring(dim2, "minecraft:basic_flame_particle", { ...c, y: c.y + 0.5 }, 1.5, 12);
        }
      }
      if (r.type === "armadilha" && tickN % 6 === 0) {
        const c = roomCenter(e, r);
        ring(dim2, "minecraft:white_smoke_particle", { ...c, y: c.y + 0.5 }, 6, 20);
        system20.runTimeout(() => {
          if (!alive(p)) return;
          try {
            p.applyKnockback({ x: Math.random() < 0.5 ? 0.9 : -0.9, z: 0 }, 0.2);
          } catch {
          }
        }, 15);
      }
    }
    for (const r of e.rooms) {
      if (!r.entered || r.cleared) continue;
      if (r.type === "combate" || r.type === "elite" || r.type === "guardiao") {
        if (roomMobs(e, r).length) continue;
        if (r.type === "combate" && r.wave < 2) {
          r.wave++;
          spawnWave(e, r, 2 + Math.floor(e.lvl / 2) + Math.max(1, e.party.length), MOB_POOL);
        } else completeRoom(e, r);
      }
    }
    if (e.mods.includes("ventos") && tickN % 10 === 0) {
      for (const p of inside) {
        particle(dim2, "minecraft:wind_explosion_emitter", p.location);
        system20.runTimeout(() => {
          if (!alive(p)) return;
          const a = Math.random() * Math.PI * 2;
          try {
            p.applyKnockback({ x: Math.cos(a) * 0.8, z: Math.sin(a) * 0.8 }, 0.25);
          } catch {
          }
        }, 15);
      }
    }
    if (e.mods.includes("escuridao") && tickN % 30 === 0) for (const p of inside) p.addEffect("darkness", 80, { amplifier: 0 });
  }
}
function startExpeditions() {
  setExpFallHandler((p) => {
    const e = expOf(p);
    if (!e) return false;
    const loss = xpPenalty(p);
    const c = roomCenter(e, e.rooms[0]);
    p.teleport({ x: c.x + 2.5, y: c.y, z: c.z });
    const h = p.getComponent("minecraft:health");
    if (h) h.setCurrentValue(h.effectiveMax * 0.5);
    p.addEffect("slowness", 100, { amplifier: 1 });
    try {
      showTitle(p, "\xA7cVoc\xEA caiu", { subtitle: `\xA77De volta \xE0 entrada \xA78(-${loss} XP)`, fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
    } catch {
    }
    return true;
  });
  world17.afterEvents.leverAction.subscribe((ev) => {
    if (ev.dimension.id !== DIM_EXP || !ev.isPowered) return;
    const b = ev.block;
    for (const e of exps.values())
      for (const r of e.rooms) {
        if (r.type !== "puzzle" || r.cleared || !r.levers) continue;
        const idx = r.levers.findIndex((l) => l.x === b.x && l.y === b.y && l.z === b.z);
        if (idx < 0) continue;
        if (r.order[r.step] === idx) {
          r.step++;
          sound(ev.dimension, "note.pling", b.location, 1, 1 + r.step * 0.25);
          if (r.step === 3) {
            r.cleared = true;
            placeChest2(e, r, rng(e.seed ^ r.k));
            sound(ev.dimension, "random.levelup", b.location, 1, 1.2);
            msg(ev.player, "\xA7aO mecanismo destrava. Um ba\xFA aparece!");
          }
        } else {
          r.step = 0;
          sound(ev.dimension, "note.bass", b.location, 1, 0.5);
          system20.runTimeout(() => {
            for (const lp of r.levers)
              try {
                ev.dimension.getBlock(lp)?.setPermutation(BlockPermutation3.resolve("minecraft:lever", { lever_direction: "up_north_south", open_bit: false }));
              } catch {
              }
          }, 10);
          spawnWave(e, r, 2, ["morto_ruina"]);
          msg(ev.player, "\xA7cOrdem errada! \xA77As alavancas voltaram.");
        }
      }
  });
  world17.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    if (ev.block.dimension.id !== DIM_EXP) return;
    const ch = chests.get(ckey(ev.block.location));
    if (!ch) return;
    ev.cancel = true;
    if (!ev.isFirstEvent) return;
    const p = ev.player;
    const pos = { ...ev.block.location };
    system20.run(() => {
      try {
        openSharedChest(p, pos, ch);
      } catch (err) {
        log("ba\xFA", String(err));
      }
    });
  });
  world17.beforeEvents.playerBreakBlock.subscribe((ev) => {
    if (ev.block.dimension.id === DIM_EXP && chests.has(ckey(ev.block.location))) ev.cancel = true;
  });
  world17.afterEvents.entityDie.subscribe((ev) => {
    const d = ev.deadEntity;
    let loc;
    try {
      if (!d.hasTag("exp_mob")) return;
      loc = d.location;
    } catch {
      return;
    }
    for (const e of exps.values()) {
      if (!e.mods.includes("sangue")) continue;
      if (Math.abs(loc.x - e.origin.x - 40) > 60 || Math.abs(loc.z - e.origin.z - 40) > 60) continue;
      particle(dimE(), "minecraft:lava_particle", loc);
      system20.runTimeout(() => {
        try {
          dimE().createExplosion(loc, 2, { breaksBlocks: false });
        } catch {
        }
      }, 20);
    }
  });
  system20.runInterval(() => {
    try {
      tick();
    } catch (err) {
      log("exp tick", String(err));
    }
  }, 10);
}

// src/quests/quests.ts
init_state();
var GIVERS_N = ["Ilda", "Brom", "Sefa", "Odran", "Maelis", "Tib\xFArcio", "Wren", "Ione", "Caspar", "N\xE1dia", "Otto", "L\xFAcia", "Dario", "Fenna"];
var GIVERS_P = ["a cart\xF3grafa", "o ferreiro", "a guardi\xE3 do Santu\xE1rio", "o pescador de nuvens", "a herbalista", "o velho vigia", "a mercadora", "o sineiro", "a arqueira aposentada", "o escriba"];
var GIVERS_T = ["ansiosa", "rabugento", "curiosa", "supersticioso", "generosa", "desconfiado", "sonhadora", "impaciente"];
function giver() {
  const prof = rand.pick(GIVERS_P);
  const fem = prof.startsWith("a ");
  let trait = rand.pick(GIVERS_T);
  trait = fem ? trait.replace(/o$/, "a") : trait.replace(/a$/, "o");
  return `${rand.pick(GIVERS_N)}, ${prof} ${trait}`;
}
var COLLECT = [
  ["fendas:cristal_brisa", "Cristais de Brisa", 3, 8],
  ["minecraft:honeycomb", "Favos de Mel", 2, 5],
  ["minecraft:iron_ingot", "Lingotes de Ferro", 4, 10],
  ["minecraft:coal", "Carv\xF5es", 8, 16]
];
var HOOK_TEXT = [
  "Ao terminar, voc\xEA encontra um bilhete amassado\u2026",
  "Quem te pediu isso ficou aliviado \u2014 e lembrou de outra coisa.",
  "Pegadas estranhas levam para longe dali\u2026"
];
function qid() {
  return Date.now().toString(36) + rand.int(0, 99999).toString(36);
}
function rewardsFor(lvl, mult = 1) {
  return {
    rewardXp: Math.round((60 + 25 * lvl) * mult),
    rewardPenas: Math.round(rand.int(3, 8) * mult),
    rewardKey: rand.chance(0.2) ? Math.min(10, 1 + Math.floor(lvl / 4)) : 0
  };
}
function makeQuest(p, chain = 0, exclude) {
  const d = getData(p);
  const lvl = d.lvl;
  const unvisited = ISLANDS.filter((i) => i.kind === "recurso" && !d.visited.includes(i.id));
  const types = [
    ["caca", 3],
    ["coleta", 2],
    ["exploracao", unvisited.length ? 2 : 0.5],
    ["nomeado", lvl >= 4 ? 1.5 : 0.3],
    ["expedicao", 1.5]
  ];
  const t = rand.weighted(types.filter(([x]) => x !== exclude));
  const g = giver();
  const base2 = { id: qid(), giver: g, have: 0, chain, done: false };
  const recurso = ISLANDS.filter((i) => i.kind === "recurso");
  switch (t) {
    case "caca": {
      const is = rand.pick(recurso);
      const kind = rand.weighted(is.mobs);
      const n = Math.min(12, 3 + Math.floor(lvl / 2) + rand.int(0, 3));
      return { ...base2, type: t, title: `Ca\xE7a: ${n}\xD7 ${MOBS[kind].name}`, desc: `"Eles est\xE3o infestando a ${is.name}. D\xEA um jeito." \u2014 ${g}`, target: kind, need: n, ...rewardsFor(lvl) };
    }
    case "coleta": {
      const [id, name, lo, hi] = rand.pick(COLLECT);
      const n = rand.int(lo, hi);
      return { ...base2, type: t, title: `Coleta: ${n} ${name}`, desc: `"Preciso de ${name.toLowerCase()} para um servi\xE7o. Traga ao Quadro." \u2014 ${g}`, target: id, need: n, ...rewardsFor(lvl, 0.9) };
    }
    case "exploracao": {
      const is = unvisited.length ? rand.pick(unvisited) : rand.pick(recurso);
      return { ...base2, type: t, title: `Explora\xE7\xE3o: ${is.name}`, desc: `"Ningu\xE9m volta de l\xE1 com not\xEDcias. V\xE1 ver o que h\xE1." \u2014 ${g}`, target: is.id, need: 1, ...rewardsFor(lvl, 0.8) };
    }
    case "nomeado": {
      const pool = Object.values(nemesisAll()).filter((n2) => !n2.defeated);
      const n = pool.length && rand.chance(0.7) ? rand.pick(pool) : createNemesis();
      const is = rand.pick(recurso);
      return {
        ...base2,
        type: t,
        title: `Nomeado: ${n.name}`,
        desc: `"${nemesisLabel(n)}\xA7r foi visto na ${is.name}. ${n.kills.length ? `J\xE1 derrubou ${n.kills.join(", ")}.` : "Ningu\xE9m sobreviveu para contar."}" \u2014 ${g}`,
        target: `${n.id}@${is.id}`,
        need: 1,
        ...rewardsFor(lvl, 1.8),
        rewardKey: Math.min(10, 2 + Math.floor(lvl / 4))
      };
    }
    default: {
      const min = Math.max(1, Math.min(5, 1 + Math.floor(lvl / 4)));
      return { ...base2, type: "expedicao", title: `Expedi\xE7\xE3o: conclua uma Nv ${min}+`, desc: `"As ru\xEDnas sob o Altar escondem coisas antigas. Volte com hist\xF3rias." \u2014 ${g}`, target: String(min), need: 1, ...rewardsFor(lvl, 1.4) };
    }
  }
}
function ensureDaily(p) {
  const d = getData(p);
  const today = todayKey();
  if (d.questDay === today && d.quests.length) return;
  d.quests = d.quests.filter((q) => q.done || q.have > 0).slice(0, 3);
  while (d.quests.length < 3) d.quests.push(makeQuest(p));
  d.questDay = today;
  d.rerolls = 1;
  markDirty(p);
}
function progress(p, type, match, amount = 1) {
  const d = getData(p);
  let changed = false;
  for (const q of d.quests) {
    if (q.done || q.type !== type || !match(q)) continue;
    q.have = Math.min(q.need, q.have + amount);
    changed = true;
    if (q.have >= q.need) {
      q.done = true;
      msg(p, `\xA7a\u2714 Miss\xE3o conclu\xEDda: \xA7f${q.title} \xA77\u2014 volte ao Quadro de Miss\xF5es no Santu\xE1rio.`);
      sound(p.dimension, "random.orb", p.location, 1, 1.4);
    } else if (type === "caca") {
      try {
        p.onScreenDisplay.updateSubtitle(`\xA77${q.title}: \xA7f${q.have}/${q.need}`);
      } catch {
      }
    }
  }
  if (changed) markDirty(p);
}
function claimQuest(p, idx) {
  const d = getData(p);
  const q = d.quests[idx];
  if (!q) return "\xA7cMiss\xE3o inexistente.";
  if (q.type === "coleta" && !q.done) {
    const inv = p.getComponent("minecraft:inventory")?.container;
    if (!inv) return "";
    let have = 0;
    for (let i = 0; i < inv.size; i++) {
      const it = inv.getItem(i);
      if (it?.typeId === q.target) have += it.amount;
    }
    if (have < q.need) return `\xA77Voc\xEA tem ${have}/${q.need}.`;
    let left = q.need;
    for (let i = 0; i < inv.size && left > 0; i++) {
      const it = inv.getItem(i);
      if (it?.typeId !== q.target) continue;
      const take = Math.min(left, it.amount);
      left -= take;
      if (take >= it.amount) inv.setItem(i, void 0);
      else {
        it.amount -= take;
        inv.setItem(i, it);
      }
    }
    q.have = q.need;
    q.done = true;
  }
  if (!q.done) return "\xA77Ainda n\xE3o conclu\xEDda.";
  addXp(p, q.rewardXp, "Miss\xE3o");
  const items = [new ItemStack12("fendas:pena_celeste", q.rewardPenas)];
  if (q.rewardKey) items.push(makeKey(q.rewardKey));
  rewardItems(p, items);
  d.quests.splice(idx, 1);
  d.questsDone++;
  let out = `\xA7a+${q.rewardXp} XP, +${q.rewardPenas} Penas${q.rewardKey ? `, Chave Nv ${q.rewardKey}` : ""}`;
  if (q.chain < 2 && rand.chance(0.25)) {
    const next = makeQuest(p, q.chain + 1, q.type);
    next.title = "\xA7d\u21AA " + next.title;
    next.desc = `\xA7d${rand.pick(HOOK_TEXT)}\xA7r ` + next.desc;
    next.rewardXp = Math.round(next.rewardXp * 1.3);
    d.quests.push(next);
    out += "\n\xA7dUma nova pista surgiu! (miss\xE3o encadeada)";
  }
  markDirty(p);
  sound(p.dimension, "random.levelup", p.location, 0.7, 1.3);
  return out;
}
function rerollQuest(p, idx) {
  const d = getData(p);
  if (d.rerolls <= 0) return "\xA77Voc\xEA j\xE1 trocou uma miss\xE3o hoje.";
  if (!d.quests[idx]) return "";
  d.quests[idx] = makeQuest(p, 0, d.quests[idx].type);
  d.rerolls--;
  markDirty(p);
  return "\xA7eMiss\xE3o trocada.";
}
function questProgressText(q) {
  const st = q.done ? "\xA7a[PRONTA]" : `\xA77${q.have}/${q.need}`;
  return `${st} \xA7f${q.title}`;
}
function startQuests() {
  killHooks.push((killer, _dead, kind) => {
    if (kind.startsWith("nomeado:")) {
      const id = kind.slice(8);
      for (const p of world18.getAllPlayers()) progress(p, "nomeado", (q) => q.target.startsWith(id + "@"));
      return;
    }
    progress(killer, "caca", (q) => q.target === kind);
  });
  visitHooks.push((p, island) => progress(p, "exploracao", (q) => q.target === island));
  expHooks.push((players, e) => {
    for (const p of players) progress(p, "expedicao", (q) => e.lvl >= parseInt(q.target));
  });
  setPendingNemesis(() => {
    const out = [];
    const all = nemesisAll();
    for (const p of world18.getAllPlayers()) {
      for (const q of getData(p).quests) {
        if (q.type !== "nomeado" || q.done) continue;
        const [id, island] = q.target.split("@");
        const n = all[id];
        if (n && !n.defeated && ISLAND_BY_ID.has(island) && !out.some((o) => o.n.id === id)) out.push({ n, island });
      }
    }
    return out;
  });
}

// src/ui/menu.ts
init_arquipelago();
init_defs2();

// src/ui/oficios_menu.ts
init_data();
init_util();
init_oficios();
import { ActionFormData, MessageFormData } from "@minecraft/server-ui";
var bar = (v, max, n = 12) => {
  const k = Math.max(0, Math.min(n, Math.round(v / Math.max(1, max) * n)));
  return "\xA7a" + "|".repeat(k) + "\xA78" + "|".repeat(n - k);
};
async function oficiosMenu(p, back) {
  const d = getData(p);
  const f = new ActionFormData().title("Of\xEDcios").body(
    `\xA77Todo of\xEDcio evolui fazendo a atividade. Os comuns v\xE3o at\xE9 o \xA7fn\xEDvel ${CFG2.capNormal}\xA77;
\xA77o seu of\xEDcio de \xA76Mestre\xA77 vai at\xE9 \xA7f${CFG2.capMestre}\xA77 e libera as t\xE9cnicas finais.

\xA76Mestre: \xA7f${d.mestre ? OFICIOS.find((o) => o.id === d.mestre).name : "\xA77nenhum \u2014 escolha um!"}`
  );
  for (const o of OFICIOS) {
    const l = ofLvl(p, o.id);
    const xp = d.ofi[o.id]?.xp ?? 0;
    f.button(`${o.color}${o.name}${d.mestre === o.id ? " \xA76\u2605" : ""} \xA78nv ${l}/${ofCap(p, o.id)}
${bar(xp, CFG2.xpTo(l))}`, o.icon);
  }
  f.button("\xA77Voltar");
  const res = await f.show(p);
  if (res.canceled || res.selection === void 0) return;
  if (res.selection >= OFICIOS.length) return back?.();
  return oficioDetail(p, OFICIOS[res.selection], back);
}
async function oficioDetail(p, o, back) {
  const d = getData(p);
  const l = ofLvl(p, o.id);
  const isM = d.mestre === o.id;
  const lines = o.perks.map((k) => {
    const mestreOnly = k.lvl > CFG2.capNormal;
    const unlocked = l >= k.lvl && (!mestreOnly || isM);
    const off = d.ofOff.includes(`${o.id}:${k.lvl}`);
    const tag = unlocked ? off ? "\xA7c[desligada]" : "\xA7a[ativa]" : mestreOnly && !isM ? "\xA78[s\xF3 Mestre]" : `\xA78[nv ${k.lvl}]`;
    return `${unlocked ? "\xA7f" : "\xA77"}Nv ${k.lvl} \u2014 ${k.name} ${tag}
\xA77${k.desc}`;
  });
  const f = new ActionFormData().title(`${o.color}${o.name}${isM ? " \xA76\u2605 Mestre" : ""}`).body(`\xA77Como evoluir: \xA7f${o.how}
\xA77N\xEDvel \xA7f${l}/${ofCap(p, o.id)}\xA77 \xB7 XP \xA7f${Math.floor(d.ofi[o.id]?.xp ?? 0)}/${CFG2.xpTo(l)}

${lines.join("\n\n")}`);
  const unlockedPerks = o.perks.filter((k) => hasPerkRaw(p, o.id, k.lvl));
  for (const k of unlockedPerks) f.button(`${d.ofOff.includes(`${o.id}:${k.lvl}`) ? "\xA7aLigar" : "\xA7cDesligar"} \xA7r${k.name}`);
  const canMestre = !isM;
  if (canMestre) f.button(d.mestre ? "\xA76Tornar Mestre \xA78(1 Cristal de Brisa)" : "\xA76Tornar Mestre \xA78(gr\xE1tis)", "textures/items/nether_star");
  f.button("\xA77Voltar");
  const res = await f.show(p);
  if (res.canceled || res.selection === void 0) return;
  const s = res.selection;
  if (s < unlockedPerks.length) {
    const key3 = `${o.id}:${unlockedPerks[s].lvl}`;
    d.ofOff = d.ofOff.includes(key3) ? d.ofOff.filter((x) => x !== key3) : [...d.ofOff, key3];
    markDirty(p);
    return oficioDetail(p, o, back);
  }
  if (canMestre && s === unlockedPerks.length) {
    await chooseMestre(p, o);
    return oficioDetail(p, o, back);
  }
  return oficiosMenu(p, back);
}
function hasPerkRaw(p, id, lvl) {
  const d = getData(p);
  return ofLvl(p, id) >= lvl && (lvl <= CFG2.capNormal || d.mestre === id);
}
async function chooseMestre(p, o) {
  const d = getData(p);
  const paid = !!d.mestre;
  if (paid && countItem(p, CFG2.mestreChangeCost) < 1) {
    msg(p, "\xA77Trocar de Mestre custa \xA7b1 Cristal de Brisa\xA77.");
    return;
  }
  const old = OFICIOS.find((x) => x.id === d.mestre);
  const conf = await new MessageFormData().title("Of\xEDcio de Mestre").body(
    `\xA77Tornar-se \xA76Mestre ${o.color}${o.name}\xA77?

\xA77Ele poder\xE1 ir at\xE9 o n\xEDvel \xA7f${CFG2.capMestre}\xA77.` + (old ? `
\xA7c${old.name} volta ao limite ${CFG2.capNormal}\xA77 (o XP acima fica guardado, mas as t\xE9cnicas de Mestre desligam).` : "") + (paid ? "\n\n\xA7bCusto: 1 Cristal de Brisa" : "\n\n\xA7aA primeira escolha \xE9 gr\xE1tis.")
  ).button1("\xA76Confirmar").button2("\xA77Cancelar").show(p);
  if (conf.canceled || conf.selection !== 0) return;
  if (paid && !takeItem(p, CFG2.mestreChangeCost, 1)) return;
  d.mestre = o.id;
  if (paid) d.mestreTroca++;
  markDirty(p);
  msg(p, `\xA76\xA7lVoc\xEA agora \xE9 Mestre ${o.color}${o.name}\xA76!`);
  try {
    showTitle(p, `\xA76Mestre ${o.name}`, { subtitle: `\xA77limite de n\xEDvel: ${CFG2.capMestre}`, fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
  } catch {
  }
}

// src/ui/menu.ts
init_camera();
init_feel();
init_anim();

// src/quests/ato1.ts
init_data();
init_util();
init_arquipelago();
import { system as system21, world as world19 } from "@minecraft/server";
function countItem2(p, id) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  let n = 0;
  if (inv) {
    for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === id) n += inv.getItem(i).amount;
  }
  return n;
}
var resourceIslands = () => ISLANDS.filter((i) => i.kind === "recurso");
var zefiraDown = () => worldGet("zefira_derrotada", false);
var STEPS = [
  { title: "Escolha seu povo e sua origem", how: "Use o \xA7fEmblema\xA77 (clique com ele na m\xE3o).", done: (p) => !!getData(p).race && !!getData(p).cls },
  { title: "Atravesse a Fenda", how: "Use o \xA7fFragmento de Fenda\xA77 para ir ao \xA7bSantu\xE1rio dos Ventos\xA77.", done: (p) => getData(p).visited.includes("santuario") },
  {
    title: "Explore as ilhas do Arquip\xE9lago",
    how: "No Santu\xE1rio, fique sobre um \xA7bladrilho azul\xA77 e \xA7fagache\xA77 para viajar. Visite todas as ilhas de recurso.",
    done: (p) => resourceIslands().every((i) => getData(p).visited.includes(i.id))
  },
  { title: "Fique mais forte (n\xEDvel 5)", how: "Cace nas ilhas, fa\xE7a miss\xF5es do \xA7fQuadro\xA77 no Santu\xE1rio e distribua atributos no Di\xE1rio.", done: (p) => getData(p).lvl >= 5 },
  {
    title: "Arme-se no Santu\xE1rio",
    how: "Fale com o \xA7eMercador\xA77: catalisadores, armas, pergaminhos e Cinzas de Guerra custam \xA7bPenas Celestes\xA77 (drop dos mobs).",
    done: (p) => (getData(p).learned?.length ?? 0) >= 2 || zefiraDown()
  },
  {
    title: "Junte 3 Selos do Vento",
    how: "\xA7cNomeados\xA77 (inimigos com t\xEDtulo, que aparecem nas ilhas) derrubam Selos do Vento. Pe\xE7a miss\xF5es de ca\xE7a no Quadro.",
    done: (p) => countItem2(p, "fendas:selo_vento") >= 3 || zefiraDown()
  },
  {
    title: "Desafie Z\xE9fira, a Rainha da Tempestade",
    how: "Agache no ladrilho do \xA76Trono\xA77 com os 3 Selos e toque o \xA76sino\xA77 da arena com o grupo inteiro dentro.",
    done: () => zefiraDown()
  }
];
function currentStep(p) {
  for (let i = 0; i < STEPS.length; i++) if (!STEPS[i].done(p)) return i;
  return STEPS.length;
}
function ato1Text(p) {
  const cur = currentStep(p);
  const lines = STEPS.map((s, i) => i < cur ? `\xA7a\u2714 \xA77${s.title}` : i === cur ? `\xA7e\u279C \xA7f\xA7l${s.title}\xA7r
   \xA77${s.how}` : `\xA78\u2022 ${s.title}`);
  if (cur >= STEPS.length) lines.push("\n\xA76Ato I conclu\xEDdo! \xA77A Era II est\xE1 aberta (n\xEDvel m\xE1ximo 35).");
  return lines.join("\n");
}
function startAto1() {
  system21.runInterval(() => {
    for (const p of world19.getAllPlayers()) {
      try {
        const d = getData(p);
        const cur = currentStep(p);
        const prev = d.ato1 ?? -1;
        if (cur === prev) continue;
        d.ato1 = cur;
        markDirty(p);
        if (prev < 0) continue;
        if (cur > prev) {
          sound(p.dimension, "random.levelup", p.location, 0.5, 1.6);
          if (cur < STEPS.length) {
            showTitle(p, "\xA7a\u2714 " + STEPS[prev]?.title, { subtitle: `\xA77Pr\xF3ximo: \xA7e${STEPS[cur].title}`, fadeInDuration: 5, stayDuration: 60, fadeOutDuration: 15 });
            msg(p, `\xA76[Ato I] \xA7e${STEPS[cur].title}\xA77 \u2014 ${STEPS[cur].how}`);
          } else showTitle(p, "\xA76Ato I conclu\xEDdo", { subtitle: "\xA77A Era II come\xE7ou", fadeInDuration: 5, stayDuration: 70, fadeOutDuration: 15 });
        }
      } catch {
      }
    }
  }, 100);
}

// src/quests/chains.ts
init_data();
init_util();
init_state();
init_mobs();
init_placement();
import { ItemStack as ItemStack13, system as system23, world as world21 } from "@minecraft/server";
import { ActionFormData as ActionFormData2 } from "@minecraft/server-ui";
var CHAINS = /* @__PURE__ */ new Map();
function chainsOf(p) {
  const d = getData(p);
  if (!d.chains) d.chains = {};
  return d.chains;
}
function startChain(p, chainId, anchor) {
  const def2 = CHAINS.get(chainId);
  if (!def2) return false;
  const st = chainsOf(p);
  if (st[chainId]) return false;
  st[chainId] = { step: 0, have: 0, done: false, loc: anchor };
  markDirty(p);
  msg(p, `\xA76Nova cadeia de miss\xF5es: \xA7f${def2.title}`);
  msg(p, `\xA77${def2.steps[0].text}`);
  if (def2.dialogue?.start) showDialogue(p, def2.title, def2.dialogue.start);
  return true;
}
function chainState(p, chainId) {
  return chainsOf(p)[chainId];
}
function activeChainLines(p) {
  const st = chainsOf(p);
  const out = [];
  for (const [id, s] of Object.entries(st)) {
    if (s.done) continue;
    const def2 = CHAINS.get(id);
    if (!def2) continue;
    const step = def2.steps[s.step];
    if (!step) continue;
    const prog = step.need && step.need > 1 ? ` \xA78(${s.have}/${step.need})` : "";
    out.push(`\xA76${def2.title}\xA77: ${step.text}${prog}`);
  }
  return out;
}
function addChainRep(p, race, amount) {
  const d = getData(p);
  d.rep[race] = Math.max(0, Math.min(100, (d.rep[race] ?? 0) + amount));
  markDirty(p);
}
function give(p, it) {
  const left = p.getComponent("minecraft:inventory")?.container?.addItem(it);
  if (left) p.dimension.spawnItem(left, p.location);
}
function completeChain(p, id, def2) {
  const st = chainsOf(p);
  st[id].done = true;
  markDirty(p);
  addXp(p, def2.rewardXp, "Cadeia de miss\xF5es");
  for (const [item, n] of def2.rewardItems ?? []) {
    try {
      give(p, new ItemStack13(item, n));
    } catch (e) {
      log("chains: item de recompensa inv\xE1lido", item, String(e));
    }
  }
  const reps = Array.isArray(def2.rewardRep) ? def2.rewardRep : def2.rewardRep ? [def2.rewardRep] : [];
  for (const r of reps) addChainRep(p, r.race, r.amount);
  msg(p, `\xA7a\u2714 Cadeia conclu\xEDda: \xA7f${def2.title}\xA77! \xA7a+${def2.rewardXp} XP`);
  if (def2.dialogue?.end) showDialogue(p, def2.title, def2.dialogue.end);
}
function showDialogue(p, title, body) {
  try {
    new ActionFormData2().title(title).body(body).button("\xA77Continuar").show(p).catch((e) => log("chains: di\xE1logo falhou (jogador saiu?)", String(e)));
  } catch (e) {
    log("chains: di\xE1logo falhou", String(e));
  }
}
function nextStep(p, id, def2) {
  const st = chainsOf(p);
  const s = st[id];
  cleanupChainSpawn(p, id);
  s.step++;
  s.have = 0;
  markDirty(p);
  if (s.step >= def2.steps.length) completeChain(p, id, def2);
  else msg(p, `\xA77Pr\xF3ximo passo de "${def2.title}": ${def2.steps[s.step].text}`);
}
function advanceCounted(p, id, def2, amount = 1) {
  const st = chainsOf(p);
  const s = st[id];
  if (!s || s.done) return;
  const step = def2.steps[s.step];
  const need = step.need ?? 1;
  s.have = Math.min(need, s.have + amount);
  if (s.have >= need) nextStep(p, id, def2);
  else markDirty(p);
}
function tryTalkAdvance(p, npcTag) {
  const st = chainsOf(p);
  for (const [id, s] of Object.entries(st)) {
    if (s.done) continue;
    const def2 = CHAINS.get(id);
    if (!def2) continue;
    const step = def2.steps[s.step];
    if (step?.type === "talk" && (step.npcTag === npcTag || step.npcTag === "*")) nextStep(p, id, def2);
  }
}
function tryCollectTurnIn(p, chainId) {
  const def2 = CHAINS.get(chainId);
  const s = chainState(p, chainId);
  if (!def2 || !s || s.done) return void 0;
  const step = def2.steps[s.step];
  if (step.type !== "collect" || !step.item) return void 0;
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return void 0;
  const need = step.need ?? 1;
  let have = 0;
  for (let i = 0; i < inv.size; i++) if (inv.getItem(i)?.typeId === step.item) have += inv.getItem(i).amount;
  if (have < need) return `\xA77Voc\xEA tem ${have}/${need} para entregar.`;
  let left = need;
  for (let i = 0; i < inv.size && left > 0; i++) {
    const it = inv.getItem(i);
    if (it?.typeId !== step.item) continue;
    const take = Math.min(left, it.amount);
    left -= take;
    if (take >= it.amount) inv.setItem(i, void 0);
    else {
      it.amount -= take;
      inv.setItem(i, it);
    }
  }
  nextStep(p, chainId, def2);
  return "\xA7aEntregue!";
}
function startChains() {
  killHooks.push((killer, dead, kind) => {
    const st = chainsOf(killer);
    for (const [id, s] of Object.entries(st)) {
      if (s.done) continue;
      const def2 = CHAINS.get(id);
      if (!def2) continue;
      const step = def2.steps[s.step];
      if (!step || step.type !== "kill") continue;
      let match;
      if (step.spawn) {
        match = (() => {
          try {
            return dead.hasTag(chainSpawnTag(id, killer.id));
          } catch {
            return false;
          }
        })();
      } else {
        if (!step.mobMatch) continue;
        match = step.mobMatch.startsWith("tag:") ? (() => {
          try {
            return dead.hasTag(step.mobMatch.slice(4));
          } catch {
            return false;
          }
        })() : kind === step.mobMatch;
        if (match && (step.loc || step.nearStart)) {
          const anchor = step.loc ?? s.loc;
          if (anchor) {
            let pos;
            try {
              pos = dead.location;
            } catch {
              pos = killer.location;
            }
            const r = step.radius ?? 48;
            if (!pos || distXZ(pos, anchor) > r) match = false;
          }
        }
      }
      if (!match) continue;
      advanceCounted(killer, id, def2);
    }
  });
  system23.runInterval(() => {
    for (const p of world21.getAllPlayers()) {
      const st = chainsOf(p);
      for (const [id, s] of Object.entries(st)) {
        if (s.done) continue;
        const def2 = CHAINS.get(id);
        if (!def2) continue;
        const step = def2.steps[s.step];
        if (step?.type === "kill" && step.spawn) {
          ensureChainSpawn(p, id, s, step.spawn);
        } else if (step?.type === "reach" && step.loc) {
          const r = step.radius ?? 5;
          if (distXZ(p.location, step.loc) < r && Math.abs(p.location.y - step.loc.y) < r) nextStep(p, id, def2);
        } else if (step?.type === "reach_site" && step.siteType) {
          const sites = structureSites().filter((x) => x.type === step.siteType && x.status === "done" && x.center);
          if (sites.length === 0) {
            nextStep(p, id, def2);
            continue;
          }
          let bestD = Infinity;
          for (const site of sites) {
            const dd = distXZ(p.location, site.center);
            if (dd < bestD) bestD = dd;
          }
          if (bestD < (step.siteRadius ?? 16)) nextStep(p, id, def2);
        }
      }
    }
  }, 30);
}
var chainSpawns = /* @__PURE__ */ new Map();
function chainSpawnKey(id, playerId) {
  return `${playerId}|${id}`;
}
function chainSpawnTag(id, playerId) {
  return `fendas_chainspawn_${id}_${playerId}`;
}
function despawnChainMobs(st) {
  for (const e of st.mobs) {
    try {
      if (e.isValid) e.remove();
    } catch {
    }
  }
  st.mobs = [];
}
function cleanupChainSpawn(p, id) {
  const key3 = chainSpawnKey(id, p.id);
  const st = chainSpawns.get(key3);
  if (!st) return;
  despawnChainMobs(st);
  chainSpawns.delete(key3);
}
function ensureChainSpawn(p, id, s, spawn) {
  const key3 = chainSpawnKey(id, p.id);
  let st = chainSpawns.get(key3);
  if (st && st.step !== s.step) {
    despawnChainMobs(st);
    chainSpawns.delete(key3);
    st = void 0;
  }
  if (!st) {
    let anchor;
    try {
      anchor = s.loc ?? p.location;
    } catch {
      return;
    }
    st = { step: s.step, anchor, mobs: [] };
    chainSpawns.set(key3, st);
  }
  st.mobs = st.mobs.filter((e) => {
    try {
      return e.isValid;
    } catch {
      return false;
    }
  });
  const need = spawn.count ?? 1;
  if (st.mobs.length >= need) return;
  let dim2;
  try {
    dim2 = p.dimension;
  } catch {
    return;
  }
  const [dmin, dmax] = spawn.dist ?? [25, 45];
  const tag = chainSpawnTag(id, p.id);
  for (let i = st.mobs.length; i < need; i++) {
    const ang = rand.next() * Math.PI * 2;
    const dist2 = dmin + rand.next() * (dmax - dmin);
    const loc = { x: st.anchor.x + Math.cos(ang) * dist2, y: st.anchor.y, z: st.anchor.z + Math.sin(ang) * dist2 };
    try {
      const e = spawnMob(dim2, spawn.kind, loc, { tag, name: spawn.name });
      if (e) {
        e.addTag("fendas_nomeado");
        st.mobs.push(e);
      }
    } catch (e) {
      log("chains: spawn de alvo da cadeia falhou", id, String(e));
    }
  }
}

// src/races/reputation.ts
var REP_TIER_NAMES = ["Desconhecido", "Conhecido", "Amigo", "Honrado", "Exaltado"];
var REP_TIER_THRESHOLDS = [0, 20, 40, 70, 100];
function repTierIndex(rep) {
  let idx = 0;
  for (let i = 0; i < REP_TIER_THRESHOLDS.length; i++) if (rep >= REP_TIER_THRESHOLDS[i]) idx = i;
  return idx;
}
function repTierName(rep) {
  return REP_TIER_NAMES[repTierIndex(rep)];
}
function repBar(rep, segs = 10) {
  const n = Math.max(0, Math.min(segs, Math.round(rep / 100 * segs)));
  return `\xA7e[${"|".repeat(n)}\xA78${"-".repeat(segs - n)}\xA7e] \xA7f${rep}/100 \xA77(${repTierName(rep)})`;
}

// src/ui/menu.ts
init_memory();
init_scaling();
var T2 = (s) => `\xA7l\xA7b${s}\xA7r`;
var HL = (s) => `\xA7e${s}\xA7r`;
var CLASS_ICON = {
  guerreiro: "textures/items/diamond_sword",
  mago: "textures/items/blaze_rod",
  paladino: "textures/items/iron_chestplate",
  arqueiro: "textures/items/bow_standby",
  assassino: "textures/items/iron_sword",
  druida: "textures/blocks/sapling_oak",
  monge: "textures/items/stick",
  bruxo: "textures/items/spider_eye",
  feiticeiro: "textures/items/nether_star"
};
var RACE_ICON = {
  herdeiro: "textures/items/compass_item",
  shadar: "textures/items/amethyst_shard",
  mudapele: "textures/items/rabbit_foot",
  feerico: "textures/items/glow_berries",
  ventano: "textures/items/feather",
  forjado: "textures/items/copper_ingot"
};
var ICON = {
  atributos: "textures/items/book_enchanted",
  missoes: "textures/items/book_writable",
  opcoes: "textures/items/clock_item",
  ajuda: "textures/items/map_filled",
  chave: "textures/items/chave_expedicao",
  fragmento: "textures/items/fragmento_fenda",
  cristal: "textures/items/cristal_brisa",
  dourada: "textures/items/apple_golden",
  perola: "textures/items/ender_pearl",
  emblema: "textures/items/emblema",
  coracao: "textures/items/coracao_tempestade"
};
function countItem(p, id) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  let n = 0;
  if (inv)
    for (let i = 0; i < inv.size; i++) {
      const it = inv.getItem(i);
      if (it?.typeId === id) n += it.amount;
    }
  return n;
}
function takeItem(p, id, n) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv || countItem(p, id) < n) return false;
  let left = n;
  for (let i = 0; i < inv.size && left > 0; i++) {
    const it = inv.getItem(i);
    if (it?.typeId !== id) continue;
    const take = Math.min(left, it.amount);
    left -= take;
    if (take >= it.amount) inv.setItem(i, void 0);
    else {
      it.amount -= take;
      inv.setItem(i, it);
    }
  }
  return true;
}
function give2(p, it) {
  const left = p.getComponent("minecraft:inventory")?.container?.addItem(it);
  if (left) p.dimension.spawnItem(left, p.location);
}
function applyRace(p, id) {
  const d = getData(p);
  d.race = id;
  markDirty(p);
  const r = getRT(p);
  const ms = maxSt(d);
  const mm = maxMp(d);
  if (r.st > ms) r.st = ms;
  if (r.mp > mm) r.mp = mm;
  applyVigor(p);
}
function raceBody(r) {
  const a = ABILITIES.get(r.ability);
  const attrs = Object.entries(r.attrs).map(([k, v]) => `${ATTR_NAMES[k]} ${v >= 0 ? "+" : ""}${v}`).join(", ");
  const lines = [
    `\xA7o${r.tagline}\xA7r`,
    "",
    r.lore,
    "",
    `${T2("Atributos")} ${attrs}`,
    "",
    T2("Tra\xE7os"),
    ...r.traits.map(([n, desc]) => `\xA76${n}:\xA7r ${desc}`)
  ];
  if (a) lines.push("", `${T2("Habilidade racial")} ${HL(a.name)}`, `\xA77${a.desc}`, `\xA77Custo: ${a.mp ? a.mp + " mana" : a.st ? a.st + " stamina" : "passiva"} \xB7 Recarga ${(a.cd / 20).toFixed(0)} s`);
  lines.push("", `\xA77Onde vivem: \xA7f${r.home}`);
  return lines.join("\n");
}
async function firstRaceMenu(p) {
  return racePicker(p, {
    free: true,
    afterPick: async () => {
      const d = getData(p);
      if (!d.cls) await classMenu(p);
    }
  });
}
async function adminRaceMenu(p) {
  return racePicker(p, { free: true });
}
async function raceChangeMenu(p) {
  const d = getData(p);
  if (!d.race) return firstRaceMenu(p);
  if (countItem(p, "fendas:coracao_tempestade") < 1) {
    msg(p, "\xA77Trocar de povo exige \xA7b1 Cora\xE7\xE3o da Tempestade\xA77.");
    return;
  }
  return racePicker(p, { free: false });
}
async function racePicker(p, opts) {
  const d = getData(p);
  const cur = RACE_BY_ID.get(d.race);
  const f = new ActionFormData3().title(opts.free ? "Escolha seu Povo" : "Or\xE1culo Ventana").body(
    opts.free ? "\xA77Antes de escolher sua classe, escolha de onde voc\xEA vem.\n\xA77Cada povo d\xE1 atributos, tra\xE7os e \xA7b1 habilidade racial\xA77.\n\xA77(d\xE1 para trocar depois com a Or\xE1culo Ventana, custa 1 Cora\xE7\xE3o da Tempestade)" : `\xA77Povo atual: ${cur ? cur.color + cur.name : "\xA77nenhum"}
\xA7cCusto: 1 Cora\xE7\xE3o da Tempestade\xA77. O progresso de n\xEDvel \xE9 mantido.`
  );
  for (const r of RACES) f.button(`${r.color}${r.name}
\xA78${r.tagline}`, RACE_ICON[r.id]);
  if (!opts.free) f.button("\xA77Cancelar");
  const res = await f.show(p);
  if (res.canceled || res.selection === void 0) return;
  if (!opts.free && res.selection === RACES.length) return;
  return raceDetail(p, RACES[res.selection], opts);
}
async function raceDetail(p, r, opts) {
  const conf = await new MessageFormData2().title(r.color + r.name).body(raceBody(r)).button1("\xA7aConfirmar").button2("\xA77Voltar").show(p);
  if (conf.canceled) return;
  if (conf.selection === 1) return racePicker(p, opts);
  if (!opts.free && !takeItem(p, "fendas:coracao_tempestade", 1)) {
    msg(p, "\xA7cVoc\xEA n\xE3o tem mais o Cora\xE7\xE3o da Tempestade.");
    return;
  }
  applyRace(p, r.id);
  msg(p, `${r.color}\xA7lAgora voc\xEA \xE9 ${r.name}.\xA7r \xA77(${opts.free ? "escolha inicial" : "trocado na Or\xE1culo Ventana"})`);
  try {
    showTitle(p, `${r.color}${r.name}`, { subtitle: "\xA77Novo povo, novos tra\xE7os", fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 15 });
  } catch {
  }
  if (opts.afterPick) await opts.afterPick();
}
function ficha(p) {
  const d = getData(p);
  const c = CLASS_BY_ID.get(d.cls);
  const r = getRT(p);
  const race = RACE_BY_ID.get(d.race);
  const lines = [
    `${T2("Povo")} ${race ? race.color + race.name : "\xA77nenhum (use o Emblema)"}`,
    `${T2("Origem")} ${c ? c.color + c.name : "\xA77nenhuma (use o Emblema)"}   ${T2("Mem\xF3ria")} ${(d.equip ?? []).length}/${slots(d)}`,
    weaponLine(p),
    `${T2("N\xEDvel")} ${d.lvl}/${levelCap()}   \xA7lXP:\xA7r ${Math.floor(d.xp)}/${xpToNext(d.lvl)}${d.rest > 0 ? `   \xA7d(descanso: +${Math.floor(d.rest)})` : ""}`,
    `${T2("Recursos")} \xA7cVida \xA77\u2014 \xA7lST\xA7r ${Math.floor(r.st)}/${maxSt(d)}   \xA7lMP\xA7r ${Math.floor(r.mp)}/${maxMp(d)}`,
    "",
    ATTR_KEYS.map((k) => `\xA77${ATTR_NAMES[k]}: \xA7f${total(d, k)}`).join("  "),
    d.pts > 0 ? `
${HL(d.pts + " ponto(s) de atributo para distribuir!")}` : "",
    `
\xA77Miss\xF5es conclu\xEDdas: \xA7f${d.questsDone}`
  ];
  const chains = activeChainLines(p);
  if (chains.length) lines.push("", T2("Cadeias de miss\xF5es"), ...chains);
  return lines.join("\n");
}
async function openDiario(p) {
  const d = getData(p);
  const f = new ActionFormData3().title("Di\xE1rio do Andarilho").body(ficha(p)).button(d.pts > 0 ? `\xA7eAtributos (${d.pts})` : "Atributos", ICON.atributos).button(d.cls ? "Habilidades e Mem\xF3ria" : "\xA7eEscolher Origem", d.cls ? CLASS_ICON[d.cls] : ICON.emblema).button("\xA76Ato I \xA78\u2014 pr\xF3ximo passo", "textures/items/map_filled").button("Miss\xF5es", ICON.missoes).button("Povos \xA78(reputa\xE7\xE3o)", ICON.emblema).button(d.mestre ? "Of\xEDcios" : "\xA7eOf\xEDcios \xA78(novo!)", "textures/items/iron_axe").button("Op\xE7\xF5es", ICON.opcoes).button("Como jogar", ICON.ajuda);
  const res = await f.show(p);
  if (res.canceled || res.selection === void 0) return;
  switch (res.selection) {
    case 0:
      return attrMenu(p);
    case 1:
      return d.cls ? memoryMenu(p) : classMenu(p);
    case 2: {
      await new ActionFormData3().title("Ato I \u2014 A Fenda").body(ato1Text(p)).button("\xA77Voltar").show(p);
      return openDiario(p);
    }
    case 3:
      return questList(p, false);
    case 4:
      return povosMenu(p);
    case 5:
      return oficiosMenu(p, () => openDiario(p));
    case 6:
      return optionsMenu(p);
    case 7:
      return helpMenu(p);
  }
}
async function povosMenu(p) {
  const d = getData(p);
  const lines = RACES.map((r) => `${r.color}${r.name}\xA7r
${repBar(d.rep[r.id] ?? 0)}`);
  await new ActionFormData3().title("Povos \u2014 Reputa\xE7\xE3o").body(lines.join("\n\n") + "\n\n\xA78Tiers: Desconhecido (0) \xB7 Conhecido (20) \xB7 Amigo (40) \xB7 Honrado (70) \xB7 Exaltado (100)\n\xA78Reputa\xE7\xE3o sobe com cadeias de miss\xF5es das vilas (fala com o Posto de Miss\xF5es).").button("\xA77Voltar").show(p);
  return openDiario(p);
}
async function attrMenu(p, prev, warn = "") {
  const d = getData(p);
  const info = "\xA77Vigor: +2 vida, -1% dano \xB7 F\xF4lego: +8 stamina \xB7 Mente: +10 mana \xB7 For\xE7a/Destreza: dano \xB7 Intelecto/F\xE9: magia";
  if (d.pts <= 0) {
    await new ActionFormData3().title("Atributos").body(`\xA77Sem pontos livres agora. \xA78(cada n\xEDvel d\xE1 2)

${ATTR_KEYS.map((k) => `\xA77${ATTR_NAMES[k]}: \xA7f${total(d, k)}`).join("\n")}

${info}`).button("\xA77Voltar").show(p);
    return openDiario(p);
  }
  const f = new ModalFormData().title(`Atributos \u2014 ${d.pts} ponto(s)`);
  ATTR_KEYS.forEach(
    (k, i) => f.slider(`${i === 0 ? (warn ? warn + "\n" : "") + info + "\n\n" : ""}\xA7f${ATTR_NAMES[k]} \xA78(atual ${total(d, k)})\xA7r  +`, 0, d.pts, {
      valueStep: 1,
      defaultValue: Math.min(d.pts, prev?.[i] ?? 0)
    })
  );
  f.submitButton("Distribuir");
  const res = await f.show(p);
  if (res.canceled || !res.formValues) return openDiario(p);
  const add2 = ATTR_KEYS.map((_, i) => Math.max(0, Math.floor(Number(res.formValues[i]) || 0)));
  const sum = add2.reduce((a, b) => a + b, 0);
  if (sum === 0) return openDiario(p);
  if (sum > d.pts) return attrMenu(p, add2, `\xA7cVoc\xEA escolheu ${sum} pontos, mas s\xF3 tem ${d.pts}.`);
  ATTR_KEYS.forEach((k, i) => d.bonus[k] += add2[i]);
  d.pts -= sum;
  markDirty(p);
  if (add2[ATTR_KEYS.indexOf("vig")]) applyVigor(p);
  msg(p, `\xA7aAtributos: ${ATTR_KEYS.filter((_, i) => add2[i]).map((k) => `${ATTR_NAMES[k]} +${add2[ATTR_KEYS.indexOf(k)]}`).join(", ")}${d.pts ? ` \xA77(sobram ${d.pts})` : ""}`);
  return d.pts > 0 ? attrMenu(p) : openDiario(p);
}
async function classMenu(p, free = false) {
  const d = getData(p);
  const changing = !!d.cls && !free;
  if (changing) {
    const inSant = p.dimension.id === DIM_ARQ && distXZ(p.location, SANT.c) < 30;
    if (!inSant || countItem(p, "fendas:cristal_brisa") < 1) {
      msg(p, "\xA77Trocar de origem exige estar no \xA7bSantu\xE1rio dos Ventos\xA77 e pagar \xA7b1 Cristal de Brisa\xA77.");
      return;
    }
  }
  const f = new ActionFormData3().title(changing ? "Trocar de Origem" : "Escolha sua Origem").body(
    (changing ? "\xA77Custo: 1 Cristal de Brisa. N\xEDvel, pontos distribu\xEDdos e habilidades aprendidas s\xE3o mantidos.\n\n" : "") + "\xA77A origem s\xF3 define seus \xA7fatributos iniciais\xA77, o kit e a primeira habilidade. Depois, qualquer um aprende qualquer habilidade \u2014 basta ter os atributos (e o \xA79cajado\xA77/\xA76selo\xA77 nas magias)."
  );
  for (const c2 of CLASSES) f.button(`${c2.color}${c2.name}
\xA78${c2.role}`, CLASS_ICON[c2.id]);
  const res = await f.show(p);
  if (res.canceled || res.selection === void 0) return;
  const c = CLASSES[res.selection];
  const a = ABILITIES.get(c.abilities[0]);
  const conf = await new MessageFormData2().title(c.color + c.name).body(
    `\xA7o${c.fantasy}\xA7r

${T2("Papel")} ${c.role}
${T2("Atributos iniciais")} ${Object.entries(c.attrs).map(([k, v]) => `${ATTR_NAMES[k]} +${v}`).join(", ")}

${T2("Passiva")} ${c.passive}

${T2("Habilidade inicial")} ${HL(a?.name ?? "")}
\xA77${a?.desc}
\xA77Kit: ${(ORIGIN_KIT[c.id] ?? []).map((x) => x.replace(/^\w+:/, "")).join(", ") || "m\xE3os vazias"}
\xA77Custo: ${a?.mp ? a.mp + " mana" : a?.st + " stamina"} \xB7 Recarga ${(a.cd / 20).toFixed(0)} s`
  ).button1("\xA7aEscolher").button2("\xA77Voltar").show(p);
  if (conf.canceled || conf.selection !== 0) return classMenu(p, free);
  if (changing && !takeItem(p, "fendas:cristal_brisa", 1)) return;
  setClass(p, c.id);
  learn(p, ORIGIN_SKILL[c.id]);
  if (!changing && !d.originKit) {
    d.originKit = true;
    markDirty(p);
    for (const it of originKit(c.id)) give2(p, it);
  }
  try {
    showTitle(p, `${c.color}${c.name}`, { subtitle: "\xA77Use o item da sua escola (arma, cajado ou selo) para lan\xE7ar", fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 15 });
  } catch {
  }
}
function weaponLine(p) {
  const mh = mainhand(p);
  const ws = weaponScaling(mh);
  const parts = [];
  if (ws) parts.push(`${T2("Arma")} ${ws.name} ${fmtScaling(ws.sc)} \xA77(+${Math.round(scaleBonus(p, ws.sc) * 100)}%)`);
  for (const sch of ["feitico", "milagre"]) {
    const c = catalystFor(p, sch);
    if (c && !parts.some((x) => x.includes(c.cat.name))) parts.push(`${T2("Catalisador")} ${c.cat.name} ${fmtScaling(c.cat.sc)} \xA77(pot\xEAncia \xD7${c.mult.toFixed(2)})`);
  }
  return parts.join("\n");
}
function skillLine(p, id) {
  const a = ABILITIES.get(id);
  const meta = SKILLS[id];
  if (!a || !meta) return id;
  const miss = missingReq(p, id);
  const req = Object.entries(meta.req).map(([k, v]) => `${ATTR_NAMES[k]} ${v}`).join(", ");
  return `${miss.length ? "\xA7c" : "\xA7a"}${a.name}\xA7r  ${SCHOOL_NAME[meta.school]}\xA7r
\xA78Requer ${req}${meta.weapon ? " \xB7 " + (WEAPON_NAMES[meta.weapon] ?? meta.weapon) : ""} \xB7 ${a.mp ? a.mp + " mana" : a.st + " stamina"}`;
}
async function ashMenu(p, skill) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return;
  const meta = SKILLS[skill];
  const name = ABILITIES.get(skill)?.name ?? skill;
  const opts = [];
  for (let i = 0; i < 9; i++) {
    const it = inv.getItem(i);
    if (it && weaponOk(meta?.weapon, weaponKind(it))) opts.push(i);
  }
  if (!opts.length) {
    msg(p, `\xA77Nenhuma arma compat\xEDvel (${WEAPON_NAMES[meta?.weapon ?? ""] ?? meta?.weapon}) na barra r\xE1pida.`);
    return;
  }
  const f = new ActionFormData3().title("Gravar Cinza de Guerra").body(`\xA77Em qual arma gravar \xA7e${name}\xA77? Substitui a Cinza que j\xE1 estiver nela.`);
  for (const i of opts) {
    const it = inv.getItem(i);
    const cur = weaponArt(it);
    f.button(`${it.nameTag ?? it.typeId.replace(/^\w+:/, "")}${cur ? `
\xA78atual: ${ABILITIES.get(cur)?.name ?? cur}` : ""}`);
  }
  const res = await f.show(p);
  if (res.canceled || res.selection === void 0) return;
  const slot = opts[res.selection];
  const weapon = inv.getItem(slot);
  if (!weapon) return;
  let used = false;
  for (let i = 0; i < inv.size && !used; i++) {
    const it = inv.getItem(i);
    if (ashSkill(it) === skill) {
      if (it.amount > 1) {
        it.amount--;
        inv.setItem(i, it);
      } else inv.setItem(i, void 0);
      used = true;
    }
  }
  if (!used) return;
  engrave(weapon, skill, name);
  inv.setItem(slot, weapon);
  showTitle(p, "\xA76Cinza gravada", { subtitle: `\xA7e${name}`, fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
  const miss = missingReq(p, skill);
  if (miss.length) msg(p, `\xA77Para usar: \xA7c${miss.join(", ")}`);
  else msg(p, "\xA77Com essa arma na m\xE3o, a t\xE9cnica aparece primeiro no Emblema.");
}
async function memoryMenu(p) {
  const d = getData(p);
  migrate2(p);
  const n = slots(d);
  const rest = atRestPlace(p);
  const f = new ActionFormData3().title("Mem\xF3ria").body(
    `\xA77Habilidades ativas: \xA7f${d.equip.length}/${n}\xA77 \xB7 aprendidas: \xA7f${d.learned.length}
\xA77Vagas: 3 + n\xEDveis 10/20/30/40 + Pedras da Mem\xF3ria (${d.memStones ?? 0}/${MAX_STONES}).
` + (rest ? "\xA7aVoc\xEA est\xE1 num lugar de descanso: pode trocar." : "\xA7eTrocar habilidades s\xF3 no \xA7bSantu\xE1rio\xA7e ou perto de uma \xA7fcama\xA7e.") + (weaponArt(mainhand(p)) ? `
\xA76Cinza na arma da m\xE3o: \xA7e${ABILITIES.get(weaponArt(mainhand(p)))?.name ?? "?"} \xA77(extra, n\xE3o ocupa vaga)` : "")
  );
  const btns = [];
  for (let i = 0; i < n; i++) {
    const id = d.equip[i];
    f.button(id ? `\xA7l${i + 1}.\xA7r ${skillLine(p, id).split("\n")[0]}` : `\xA7l${i + 1}.\xA7r \xA78(vazio)`, id ? "textures/items/pergaminho" : void 0);
    btns.push(() => slotMenu(p, i));
  }
  f.button("Habilidades aprendidas", "textures/items/book_writable");
  btns.push(() => learnedMenu(p));
  f.button("Origem", CLASS_ICON[d.cls] ?? ICON.emblema);
  btns.push(() => classInfo(p));
  f.button("\xA77Voltar");
  btns.push(() => openDiario(p));
  const res = await f.show(p);
  if (res.canceled || res.selection === void 0) return;
  return btns[res.selection]();
}
async function slotMenu(p, i) {
  const d = getData(p);
  if (!atRestPlace(p)) {
    msg(p, "\xA7eTrocar habilidades s\xF3 no \xA7bSantu\xE1rio dos Ventos\xA7e ou perto de uma \xA7fcama\xA7e.");
    return memoryMenu(p);
  }
  const opts = d.learned.filter((id) => !d.equip.includes(id) || d.equip[i] === id);
  const f = new ActionFormData3().title(`Vaga ${i + 1}`).body("\xA77Escolha a habilidade desta vaga. Em vermelho: faltam atributos (d\xE1 para equipar, mas s\xF3 usa quando cumprir).");
  for (const id of opts) f.button(skillLine(p, id));
  f.button("\xA78(esvaziar vaga)");
  f.button("\xA77Voltar");
  const res = await f.show(p);
  if (res.canceled || res.selection === void 0) return memoryMenu(p);
  if (res.selection === opts.length + 1) return memoryMenu(p);
  const eq = d.equip;
  if (res.selection === opts.length) {
    if (i < eq.length) eq.splice(i, 1);
  } else {
    const id = opts[res.selection];
    if (i < eq.length) eq[i] = id;
    else eq.push(id);
  }
  d.abil = 0;
  markDirty(p);
  return memoryMenu(p);
}
async function learnedMenu(p) {
  const d = getData(p);
  const lines = d.learned.map((id) => {
    const a = ABILITIES.get(id);
    return `${skillLine(p, id)}
\xA77${a?.desc ?? ""}`;
  });
  const res = await new ActionFormData3().title("Habilidades aprendidas").body((lines.length ? lines.join("\n\n") : "\xA77Nenhuma ainda.") + "\n\n\xA78Novas habilidades: pergaminhos do Mercador do Santu\xE1rio, miss\xF5es e chefes.").button("\xA77Voltar").show(p);
  void res;
  return memoryMenu(p);
}
async function classInfo(p) {
  const d = getData(p);
  const c = CLASS_BY_ID.get(d.cls);
  const lines = c.abilities.map((id, i) => {
    const a = ABILITIES.get(id);
    const lvl = UNLOCK_LEVELS[i];
    if (a) return `${d.lvl >= lvl ? "\xA7a" : "\xA78"}Nv${lvl} \u2014 ${a.name}\xA7r
\xA77${a.desc}`;
    return `\xA78Nv${lvl} \u2014 ${FUTURE_NAMES.get(id) ?? id} (em breve)`;
  });
  const res = await new ActionFormData3().title(c.color + c.name).body(`\xA7o${c.fantasy}\xA7r

${T2("Passiva")} ${c.passive}

${lines.join("\n\n")}`).button("Trocar de origem", ICON.cristal).button("\xA77Voltar").show(p);
  if (res.selection === 0) return classMenu(p);
  if (res.selection === 1) return openDiario(p);
}
var CAM_MODES = ["vanilla", "ombro", "ombro_esq", "batalha"];
async function optionsMenu(p) {
  const d = getData(p);
  const cur = getCameraMode(p);
  const res = await new ModalFormData().title("Op\xE7\xF5es").dropdown("Esquiva", ["Agachar + Pular", "Agachar duas vezes r\xE1pido"], { defaultValueIndex: d.dodge === "sj" ? 0 : 1 }).toggle("Mostrar barras (HUD)", { defaultValue: d.hud }).dropdown("C\xE2mera", CAM_MODES.map((m) => CAMERA_LABEL[m]), { defaultValueIndex: Math.max(0, CAM_MODES.indexOf(cur)) }).toggle("Tremor de c\xE2mera e impacto", { defaultValue: feelEnabled(p) }).toggle("Anima\xE7\xF5es de combate pr\xF3prias", { defaultValue: isAnimEnabled(p) }).toggle("Part\xEDculas ambiente de bioma (vagalumes, folhas, neve...)", { defaultValue: d.ambient !== false }).show(p);
  if (res.canceled || !res.formValues) return;
  const v = res.formValues;
  d.dodge = v[0] === 0 ? "sj" : "dd";
  d.hud = !!v[1];
  d.ambient = !!v[5];
  markDirty(p);
  const mode = CAM_MODES[Number(v[2]) || 0];
  if (mode !== cur) setCameraMode(p, mode);
  setFeelEnabled(p, !!v[3]);
  setAnimEnabled(p, !!v[4]);
  msg(p, "\xA7aOp\xE7\xF5es salvas.");
}
async function helpMenu(p) {
  await new ActionFormData3().title("Como jogar").body(
    [
      T2("Combate"),
      "\xA77\u2022 Atacar = golpe leve (12 stamina)",
      "\xA77\u2022 Agachar + Atacar = golpe pesado (28 stamina, x1,6 de dano, quebra postura)",
      "\xA77\u2022 Agachar + Pular = esquiva com invencibilidade (25 stamina); no come\xE7o dela = esquiva perfeita",
      "\xA77\u2022 Golpes no ritmo encadeiam um combo; o \xFAltimo \xE9 um finalizador em \xE1rea",
      "\xA77\u2022 Pular duas vezes = dash (no ar tamb\xE9m) \xB7 Agachar correndo = deslizar",
      '\xA77\u2022 Agachar 2\xD7 r\xE1pido = trava a mira no inimigo (3\xD7 se a esquiva for "agachar duas vezes")',
      "\xA77\u2022 Stamina zerada = 1,5 s sem f\xF4lego: golpes fracos, sem esquiva",
      "\xA77\u2022 Golpes pelas costas s\xE3o cr\xEDticos",
      "",
      T2("Povo, Origem e Habilidades"),
      "\xA77\u2022 1\xBA uso do Emblema = escolhe seu Povo (ra\xE7a), depois a Origem (atributos e kit iniciais)",
      "\xA77\u2022 Cada item lan\xE7a as SUAS habilidades: \xA79cajado\xA77 = feiti\xE7os, \xA76selo\xA77 = milagres (os dois = encantamentos), \xA7farma\xA77 = t\xE9cnicas dela, \xA7fEmblema\xA77 = habilidade da ra\xE7a",
      "\xA77\u2022 Usar = lan\xE7a a selecionada \xB7 Agachar + Usar = troca (cada item lembra a sua)",
      "\xA77\u2022 Espada, machado e ma\xE7a: use mirando o ch\xE3o ou o inimigo \xB7 Arco, lan\xE7a e tridente: agachar + usar",
      "\xA77\u2022 Catalisador na m\xE3o secund\xE1ria tamb\xE9m lan\xE7a, se a m\xE3o principal estiver vazia",
      "\xA77\u2022 Sem classes: qualquer um aprende qualquer habilidade (pergaminhos no Mercador, chefes)",
      "\xA77\u2022 Para usar: atributos pedidos + \xA79cajado\xA77 (feiti\xE7os), \xA76selo\xA77 (milagres) ou qualquer um (encantamentos)",
      "\xA77\u2022 Mem\xF3ria: 3 vagas ativas (+1 nos n\xEDveis 10/20/30/40 e com Pedras da Mem\xF3ria); troque no Santu\xE1rio ou perto de uma cama",
      "\xA77\u2022 Armas e catalisadores t\xEAm escalonamento E\u2013S: veja no Di\xE1rio",
      "\xA77\u2022 Trocar de Povo: Or\xE1culo Ventana no Santu\xE1rio, custa 1 Cora\xE7\xE3o da Tempestade",
      "",
      T2("Arquip\xE9lago Celeste"),
      "\xA77\u2022 Use o Fragmento de Fenda para ir e voltar",
      "\xA77\u2022 Pise nos ladrilhos azuis para viajar entre ilhas",
      "\xA77\u2022 Cair no vazio ou ser derrubado n\xE3o mata: voc\xEA volta ao Santu\xE1rio e perde parte do XP do n\xEDvel",
      "\xA77\u2022 P\xFAlpito = Quadro de Miss\xF5es \xB7 Magnetita = Altar de Expedi\xE7\xE3o \xB7 Barril = Mercador",
      "\xA77\u2022 Ilha do Trono: toque o sino para invocar Z\xE9fira (fiquem todos na arena)."
    ].join("\n")
  ).button("\xA77Voltar").show(p);
  return openDiario(p);
}
async function questList(p, atBoard) {
  ensureDaily(p);
  const d = getData(p);
  const f = new ActionFormData3().title(atBoard ? "Quadro de Miss\xF5es" : "Miss\xF5es").body(atBoard ? "\xA77Miss\xF5es renovam a cada dia. Voc\xEA pode trocar 1 por dia." : "\xA77Para resgatar recompensas, v\xE1 ao Quadro (p\xFAlpito) no Santu\xE1rio.");
  for (const q2 of d.quests) f.button(questProgressText(q2), ICON.missoes);
  const res = await f.show(p);
  if (res.canceled || res.selection === void 0) return;
  const q = d.quests[res.selection];
  if (!q) return;
  const lines = [`\xA77Pedido por: \xA7f${q.giver}`, "", q.desc, "", `${T2("Progresso")} ${q.have}/${q.need}`, `${T2("Recompensa")} ${q.rewardXp} XP, ${q.rewardPenas} Penas${q.rewardKey ? `, Chave Nv ${q.rewardKey}` : ""}`];
  const g = new ActionFormData3().title(q.title).body(lines.join("\n"));
  const opts = [];
  if (atBoard && (q.done || q.type === "coleta")) {
    g.button(q.type === "coleta" && !q.done ? "\xA7aEntregar itens" : "\xA7aResgatar recompensa", ICON.dourada);
    opts.push("claim");
  }
  if (atBoard && !q.done) {
    g.button(`Trocar miss\xE3o \xA78(${d.rerolls} restante)`);
    opts.push("reroll");
  }
  g.button("\xA77Voltar");
  opts.push("back");
  const r2 = await g.show(p);
  if (r2.canceled || r2.selection === void 0) return;
  const op = opts[r2.selection];
  if (op === "claim") msg(p, claimQuest(p, res.selection));
  if (op === "reroll") msg(p, rerollQuest(p, res.selection));
  return questList(p, atBoard);
}
var SHOP = [
  ["Cajado do Aprendiz \xA78(feiti\xE7os, INT C)", 10, "textures/items/cajado_aprendiz", () => new ItemStack14("fendas:cajado_aprendiz", 1)],
  ["Selo Sagrado \xA78(milagres, F\xC9 C)", 10, "textures/items/selo_sagrado", () => new ItemStack14("fendas:selo_sagrado", 1)],
  ["Cajado do Erudito \xA78(INT A)", 45, "textures/items/cajado_erudito", () => new ItemStack14("fendas:cajado_erudito", 1)],
  ["Cajado da Tormenta \xA78(INT B, F\xC9 B)", 45, "textures/items/cajado_tormenta", () => new ItemStack14("fendas:cajado_tormenta", 1)],
  ["Selo da Aurora \xA78(F\xC9 A)", 45, "textures/items/selo_aurora", () => new ItemStack14("fendas:selo_aurora", 1)],
  ["Selo do Eclipse \xA78(F\xC9 B, INT B)", 45, "textures/items/selo_eclipse", () => new ItemStack14("fendas:selo_eclipse", 1)],
  ["Espada Celeste \xA78(FOR D, DES B)", 55, "textures/items/celeste_sword", () => new ItemStack14("fendas:celeste_sword", 1)],
  ["Machado R\xFAnico \xA78(FOR A, INT D)", 55, "textures/items/runic_axe", () => new ItemStack14("fendas:runic_axe", 1)],
  ["Lan\xE7a dos Ventos \xA78(DES A)", 55, "textures/items/gale_spear", () => new ItemStack14("fendas:gale_spear", 1)],
  ["Ma\xE7a da Aurora \xA78(FOR B, F\xC9 B)", 55, "textures/items/dawn_mace", () => new ItemStack14("fendas:dawn_mace", 1)],
  ...Object.keys(SKILLS).map((id) => {
    const meta = SKILLS[id];
    const name = ABILITIES.get(id)?.name ?? id;
    const top = Math.max(...Object.values(meta.req).map((v) => v ?? 0));
    const price = 15 + Math.max(0, top - 8) * 2;
    return meta.art ? [`Cinza de Guerra: ${name}`, price + 10, "textures/items/cinza_guerra", () => makeAsh(id, name)] : [`Pergaminho: ${name}`, price, "textures/items/pergaminho", () => makeScroll(id, name)];
  }),
  ["Chave de Expedi\xE7\xE3o Nv 1", 8, ICON.chave, () => makeKey(1)],
  ["Chave de Expedi\xE7\xE3o Nv 2", 14, ICON.chave, () => makeKey(2)],
  ["Chave de Expedi\xE7\xE3o Nv 3", 22, ICON.chave, () => makeKey(3)],
  ["Fragmento de Fenda", 15, ICON.fragmento, () => new ItemStack14("fendas:fragmento_fenda", 1)],
  ["Cristal de Brisa", 6, ICON.cristal, () => new ItemStack14("fendas:cristal_brisa", 1)],
  ["Ma\xE7\xE3 Dourada", 12, ICON.dourada, () => new ItemStack14("minecraft:golden_apple", 1)],
  ["P\xE9rola do Fim", 5, ICON.perola, () => new ItemStack14("minecraft:ender_pearl", 1)]
];
async function shopMenu(p) {
  const penas = countItem(p, "fendas:pena_celeste");
  const f = new ActionFormData3().title("Mercador do Santu\xE1rio").body(`\xA77Voc\xEA tem ${HL(penas + " Penas Celestes")}\xA77.`);
  for (const [name2, cost2, icon] of SHOP) f.button(`${name2}
${penas >= cost2 ? "\xA72" : "\xA74"}${cost2} penas`, icon);
  const res = await f.show(p);
  if (res.canceled || res.selection === void 0) return;
  const [name, cost, , make] = SHOP[res.selection];
  if (penas < cost) {
    msg(p, "\xA7cPenas insuficientes.");
    return shopMenu(p);
  }
  const conf = await new MessageFormData2().title("Confirmar compra").body(`Comprar ${HL(name)} \xA77por ${cost} Penas Celestes?`).button1("\xA7aComprar").button2("\xA77Cancelar").show(p);
  if (conf.canceled || conf.selection !== 0) return shopMenu(p);
  if (!takeItem(p, "fendas:pena_celeste", cost)) {
    msg(p, "\xA7cPenas insuficientes.");
    return shopMenu(p);
  }
  give2(p, make());
  msg(p, `\xA7aComprou: ${name}`);
  return shopMenu(p);
}
async function altarMenu(p) {
  const inv = p.getComponent("minecraft:inventory")?.container;
  const slot = p.selectedSlotIndex;
  const item = inv?.getItem(slot);
  const info = readKey(item);
  if (!info) {
    await new ActionFormData3().title("Altar de Expedi\xE7\xE3o").body("\xA77Segure uma \xA7bChave de Expedi\xE7\xE3o\xA77 e use o Altar.\n\nTodos a at\xE9 8 blocos entram juntos.\nChaves v\xEAm de miss\xF5es, do Mercador e de expedi\xE7\xF5es conclu\xEDdas (a pr\xF3xima chave \xE9 sempre um n\xEDvel acima).").button("Ok").show(p);
    return;
  }
  const party = playersNear(p.dimension, p.location, 8);
  const res = await new MessageFormData2().title(`Expedi\xE7\xE3o Nv ${info.lvl}`).body(
    `${T2("Modificadores")} ${info.mods.length ? info.mods.map((m) => `
\xA7c\u2022 ${MODIFIERS[m].name}\xA77 \u2014 ${MODIFIERS[m].desc} (+${Math.round(MODIFIERS[m].bonus * 100)}%)`).join("") : "nenhum"}

${T2("Grupo")} (${party.length}): ${party.map((x) => x.name).join(", ")}

\xA77A chave ser\xE1 consumida.`
  ).button1("\xA7aEntrar").button2("\xA77Cancelar").show(p);
  if (res.canceled || res.selection !== 0) return;
  const now2 = inv?.getItem(slot);
  if (!readKey(now2)) return;
  inv.setItem(slot, void 0);
  for (const x of party) msg(x, "\xA7bO Altar desperta\u2026 as ru\xEDnas se montam.");
  const ok = await startExpedition(party, info);
  if (!ok) {
    give2(p, makeKey(info.lvl, info.mods, info.seed));
    msg(p, "\xA7cA expedi\xE7\xE3o falhou ao se formar. Sua chave foi devolvida.");
  }
}
function starterKit(p) {
  const d = getData(p);
  if (d.kit) return;
  d.kit = true;
  markDirty(p);
  system24.runTimeout(() => {
    give2(p, new ItemStack14("fendas:emblema", 1));
    give2(p, new ItemStack14("fendas:diario", 1));
    give2(p, new ItemStack14("fendas:fragmento_fenda", 1));
    give2(p, makeKey(1));
    msg(p, "\xA7b\xA7lBem-vindo \xE0s Fendas.\xA7r \xA77Voc\xEA recebeu o \xA7fEmblema\xA77 (povo, classe e habilidades), o \xA7fDi\xE1rio\xA77 (ficha e miss\xF5es), um \xA7fFragmento de Fenda\xA77 (viagem ao Arquip\xE9lago) e uma \xA7fChave de Expedi\xE7\xE3o\xA77.");
    msg(p, "\xA77Comece usando o \xA7fEmblema\xA77 para escolher seu povo e sua classe.");
  }, 40);
}

// src/realm/santuario_npcs.ts
var NPCS = [
  { tag: "fendas_mercador", name: "\xA7eMercador do Santu\xE1rio\n\xA77toque para comprar", raceEvent: "fendas:set_raca_0", pos: { x: SHOP_POS.x + 0.5, y: SHOP_POS.y, z: SHOP_POS.z + 1.5 }, open: (p) => void shopMenu(p) },
  { tag: "fendas_oraculo", name: "\xA7bOr\xE1culo Ventana\n\xA77troca de povo", raceEvent: "fendas:set_raca_4", pos: { x: -5.5, y: 101, z: 5.5 }, open: (p) => void raceChangeMenu(p) }
];
function ensure() {
  let dim2;
  try {
    dim2 = world22.getDimension(DIM_ARQ);
  } catch {
    return;
  }
  if (!world22.getAllPlayers().some((p) => p.dimension.id === DIM_ARQ)) return;
  for (const n of NPCS) {
    try {
      if (!dim2.isChunkLoaded(n.pos)) continue;
      const found = dim2.getEntities({ tags: [n.tag] });
      if (found.length > 1) found.slice(1).forEach((e2) => e2.remove());
      let e = found[0];
      if (!e) {
        e = dim2.spawnEntity("fendas:npc", n.pos);
        e.addTag(n.tag);
        e.triggerEvent(n.raceEvent);
      }
      if (!e.hasTag("fendas_papel")) {
        e.triggerEvent(n.tag === "fendas_oraculo" ? "fendas:set_papel_1" : "fendas:set_papel_0");
        e.addTag("fendas_papel");
      }
      if (!e.hasTag("fendas_fixo")) {
        e.triggerEvent("fendas:fixar");
        e.addTag("fendas_fixo");
        e.teleport(n.pos);
      }
      e.nameTag = n.name;
      const d = Math.hypot(e.location.x - n.pos.x, e.location.z - n.pos.z);
      if (d > 2.5) e.teleport(n.pos);
      if (system25.currentTick % 40 === 0) fx(dim2, "fendas:twinkle", { x: e.location.x, y: e.location.y + 2.3, z: e.location.z }, { color: [1, 0.9, 0.5, 1], size: 0.2, life: 0.6 });
    } catch {
    }
  }
}
function startSantuarioNpcs() {
  system25.runInterval(ensure, 20);
  world22.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    const n = NPCS.find((x) => ev.target.hasTag(x.tag));
    if (!n) return;
    ev.cancel = true;
    const p = ev.player;
    system25.run(() => n.open(p));
  });
}

// src/main.ts
init_reactions();
init_abilities();
init_mobs();
init_arquipelago();

// src/boss/zefira.ts
init_light();
init_memory();
init_abilities();
init_util();
init_data();
init_util();
init_arquipelago();
init_combat();
init_projectiles();
init_mobs();
init_state();
import { ItemStack as ItemStack15, system as system26, world as world23 } from "@minecraft/server";
init_camera();
function randomAsh() {
  const arts = Object.keys(SKILLS).filter((k) => SKILLS[k].art);
  const id = arts[Math.floor(Math.random() * arts.length)];
  return makeAsh(id, ABILITIES.get(id)?.name ?? id);
}
var BOSS = "fendas:zefira";
var ARENA_R = 22;
var WIPE_TICKS = 200;
var SHIELD_MAX = 1200;
var S;
var bossState = () => S;
function despawnBoss() {
  try {
    for (const e of arqDim().getEntities({ type: BOSS })) e.remove();
    for (const e of arqDim().getEntities({ tags: ["zefira_add"] })) e.remove();
  } catch {
  }
  S = void 0;
}
var bossHooks = [];
function arenaPlayers() {
  try {
    return arqDim().getPlayers({ location: TRONO.c, maxDistance: 34 }).filter((p) => distXZ(p.location, TRONO.c) <= ARENA_R + 4 && (p.getComponent("minecraft:health")?.currentValue ?? 0) > 0);
  } catch {
    return [];
  }
}
function hpFrac(e) {
  const h = e.getComponent("minecraft:health");
  return h ? h.currentValue / h.effectiveMax : 1;
}
function summonZefira(p) {
  if (S && alive(S.e)) {
    if (p) msg(p, "\xA77Z\xE9fira j\xE1 est\xE1 aqui.");
    return false;
  }
  const cdUntil = worldGet("zefira_cd", 0);
  if (Date.now() < cdUntil) {
    if (p) msg(p, `\xA77O sino est\xE1 mudo. Tente em ${Math.ceil((cdUntil - Date.now()) / 6e4)} min.`);
    return false;
  }
  const dim2 = arqDim();
  try {
    for (const a of dim2.getEntities({ tags: ["zefira_add"] })) a.remove();
  } catch {
  }
  const players = arenaPlayers();
  const n = Math.max(1, players.length);
  let e;
  try {
    e = dim2.spawnEntity(BOSS, { x: TRONO.c.x + 0.5, y: TRONO.c.y + 1, z: TRONO.c.z + 0.5 });
  } catch (err) {
    log("falha ao invocar Z\xE9fira", String(err));
    return false;
  }
  e.setDynamicProperty("fendas:hpmul", 1 + 0.6 * (n - 1));
  e.setDynamicProperty("fendas:postmax", 400);
  e.addTag("fendas_inimigo");
  try {
    e.nameTag = "\xA7bZ\xE9fira, a Rainha da Tempestade";
  } catch {
  }
  S = { e, phase: 1, next: now() + 60, busyUntil: 0, stunUntil: 0, pillarCd: 0, emptyTicks: 0, addsAlive: false, shieldSince: 0 };
  for (const pl of players)
    try {
      showTitle(pl, "\xA7bZ\xE9fira", { subtitle: "\xA77a Rainha da Tempestade", fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 20 });
    } catch {
    }
  sound(dim2, "mob.wither.spawn", TRONO.c, 1, 1.3);
  try {
    zefiraIntroCam(players, e.location);
  } catch {
  }
  ring(dim2, "minecraft:white_smoke_particle", { ...TRONO.c, y: TRONO.c.y + 1.2 }, 4, 30);
  fx(dim2, "fendas:spiral", TRONO.c, { color: COL.raio, radius: 3, count: 80, speed: 6 });
  fx(dim2, "fendas:feathers", { ...TRONO.c, y: TRONO.c.y + 3 }, { color: COL.branco, count: 30, radius: 2, speed: 3 });
  fx(dim2, "fendas:ring", { ...TRONO.c, y: TRONO.c.y + 0.3 }, { color: COL.raio, radius: 14, count: 90, size: 0.3 });
  return true;
}
function nearestPlayer(e) {
  let best;
  let bd = 1e9;
  for (const p of arenaPlayers()) {
    const d = distXZ(p.location, e.location);
    if (d < bd) {
      bd = d;
      best = p;
    }
  }
  return best;
}
function telegraph2(dim2, c, ticks, r, part, done, color = COL.alerta) {
  let t = 0;
  const id = system26.runInterval(() => {
    t += 4;
    fx(dim2, "fendas:alert", { ...c, y: c.y + 0.1 }, { color, radius: r * 2, life: 0.22 });
    fx(dim2, "fendas:circle", { ...c, y: c.y + 0.12 }, { color, radius: Math.max(0.3, r * 2 * (t / ticks)), life: 0.22 });
    if (t % 8 === 0) ring(dim2, part, { ...c, y: c.y + 0.2 }, r * (t / ticks), 12);
    if (t >= ticks) {
      system26.clearRun(id);
      done();
    }
  }, 4);
}
function rajada(st) {
  const e = st.e;
  const t = nearestPlayer(e);
  if (!t) return;
  const dim2 = e.dimension;
  const fwd = norm(sub(t.location, e.location));
  sound(dim2, "mob.breeze.charge", e.location, 1, 0.8);
  st.busyUntil = now() + 26;
  fx(dim2, "fendas:spiral", e.location, { color: COL.vento, radius: 1.5, count: 40, speed: 3 });
  telegraph2(dim2, e.location, 20, 3, "minecraft:white_smoke_particle", () => {
    if (!alive(e)) return;
    for (let i = 1; i < 9; i++) {
      const at = { x: e.location.x + fwd.x * i, y: e.location.y + 1, z: e.location.z + fwd.z * i };
      if (i % 2) particle(dim2, "minecraft:wind_explosion_emitter", at);
      fx(dim2, "fendas:burst", at, { color: COL.vento, count: 8 + i, speed: 2 + i * 0.4, size: 0.12 });
    }
    fx(dim2, "fendas:feathers", { ...e.location, y: e.location.y + 1.5 }, { color: COL.branco, count: 14, speed: 4 });
    for (const p of arenaPlayers()) {
      const to = sub(p.location, e.location);
      const d = Math.hypot(to.x, to.z);
      if (d > 9) continue;
      const n = norm({ x: to.x, y: 0, z: to.z });
      if (dot(n, { x: fwd.x, y: 0, z: fwd.z }) < 0.5) continue;
      if (dealDamage(p, 4, e, "entityAttack")) {
        try {
          p.applyKnockback({ x: n.x * 1.6, z: n.z * 1.6 }, 0.35);
        } catch {
        }
      }
    }
    sound(dim2, "mob.breeze.wind_burst", e.location, 1, 0.9);
  });
}
function plumas(st) {
  const e = st.e;
  const t = nearestPlayer(e);
  if (!t) return;
  const dim2 = e.dimension;
  st.busyUntil = now() + 16;
  sound(dim2, "mob.breeze.shoot", e.location, 1, 1.2);
  fx(dim2, "fendas:feathers", { ...e.location, y: e.location.y + 2.5 }, { color: COL.raio, count: 12, speed: 1.5, radius: 0.8 });
  fx(dim2, "fendas:orb", { ...e.location, y: e.location.y + 2.2 }, { color: COL.raio, size: 1.2, life: 0.6 });
  system26.runTimeout(() => {
    if (!alive(e) || !alive(t)) return;
    const origin = { ...e.location, y: e.location.y + 2 };
    const base2 = norm(sub({ ...t.location, y: t.location.y + 1 }, origin));
    const yaw = Math.atan2(base2.z, base2.x);
    for (const off of [-0.45, -0.27, -0.09, 0.09, 0.27, 0.45]) {
      const a = yaw + off;
      const dir = { x: Math.cos(a), y: base2.y, z: Math.sin(a) };
      launch({
        dim: dim2,
        pos: origin,
        vel: { x: dir.x * 0.8, y: dir.y * 0.8, z: dir.z * 0.8 },
        owner: e,
        ttl: 45,
        radius: 0.6,
        particle: "",
        trail: (pos, age) => {
          fx(dim2, "fendas:feathers", pos, { color: COL.vento, count: 1, speed: 0, size: 0.3, radius: 0.01 });
          if (age % 2 === 0) fx(dim2, "fendas:mote", pos, { color: COL.raio, count: 2, speed: 0.2, size: 0.08 });
        },
        hits: "jogadores",
        onHit: (_pos, target) => {
          if (target) dealDamage(target, 3, e, "projectile");
        }
      });
    }
  }, 12);
}
function olho(st) {
  const e = st.e;
  const dim2 = e.dimension;
  st.busyUntil = now() + 70;
  sound(dim2, "mob.breeze.idle_ground", e.location, 1, 0.5);
  for (const p of arenaPlayers()) msg(p, "\xA7c\xA7lO OLHO DO FURAC\xC3O! \xA7r\xA77Afaste-se ou esquive na hora certa!");
  let t = 0;
  const id = system26.runInterval(() => {
    t += 5;
    if (!alive(e)) {
      system26.clearRun(id);
      return;
    }
    ring(dim2, "minecraft:white_smoke_particle", { ...e.location, y: e.location.y + 0.5 }, 16 - t / 50 * 11, 14);
    fx(dim2, "fendas:alert", { ...e.location, y: e.location.y + 0.1 }, { color: COL.alerta, radius: 10, life: 0.28 });
    fx(dim2, "fendas:spiral", e.location, { color: COL.vento, radius: 4 - t / 50 * 3, count: 50, speed: 5 });
    for (const p of arenaPlayers()) {
      const to = sub(e.location, p.location);
      const n = norm({ x: to.x, y: 0, z: to.z });
      if (Math.hypot(to.x, to.z) > 2.5)
        try {
          p.applyKnockback({ x: n.x * 0.45, z: n.z * 0.45 }, 0);
        } catch {
        }
    }
    if (t >= 50) {
      system26.clearRun(id);
      particle(dim2, "minecraft:huge_explosion_emitter", e.location);
      fx(dim2, "fendas:ring", { ...e.location, y: e.location.y + 0.4 }, { color: COL.raio, radius: 6, count: 80, size: 0.35 });
      fx(dim2, "fendas:burst", { ...e.location, y: e.location.y + 1 }, { color: COL.branco, count: 60, speed: 8 });
      flash2(dim2, { ...e.location, y: e.location.y + 1.5 }, 15, 8);
      sound(dim2, "random.explode", e.location, 1, 0.8);
      for (const p of arenaPlayers()) {
        const to = sub(p.location, e.location);
        if (Math.hypot(to.x, to.z) > 5) continue;
        if (dealDamage(p, 8, e, "entityExplosion")) {
          const n = norm({ x: to.x, y: 0, z: to.z });
          try {
            p.applyKnockback({ x: n.x * 1.4, z: n.z * 1.4 }, 0.5);
          } catch {
          }
        }
      }
    }
  }, 5);
}
function raios(st) {
  const e = st.e;
  const dim2 = e.dimension;
  st.busyUntil = now() + 30;
  const targets = arenaPlayers().slice(0, 3);
  for (const p of targets) {
    const mark = { ...p.location };
    telegraph2(
      dim2,
      mark,
      24,
      2.2,
      "minecraft:electric_spark_particle",
      () => {
        try {
          dim2.spawnEntity("minecraft:lightning_bolt", mark);
        } catch {
        }
        fx(dim2, "fendas:bolt", { ...mark, y: mark.y + 1 }, { color: COL.raio, count: 6, size: 0.6 });
        fx(dim2, "fendas:shards", { ...mark, y: mark.y + 0.5 }, { color: COL.raio, count: 16, speed: 5 });
      },
      COL.raio
    );
  }
  sound(dim2, "ambient.weather.thunder", e.location, 0.6, 1.2);
}
function phaseCheck(st) {
  const f = hpFrac(st.e);
  const dim2 = st.e.dimension;
  if (st.phase === 1 && f <= 0.66) {
    st.phase = 2;
    for (const p of arenaPlayers())
      try {
        showTitle(p, "\xA7bO Vendaval", { subtitle: "\xA77Derrote os Brisantes para romper o escudo", fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
      } catch {
      }
    for (const dx of [-4, 4]) spawnMob(dim2, "brisante", { x: st.e.location.x + dx, y: st.e.location.y + 1, z: st.e.location.z }, { tag: "zefira_add", hpmul: 1.5, name: "\xA7bBrisante da Tempestade" });
    st.addsAlive = true;
  } else if (st.phase === 2 && f <= 0.33) {
    st.phase = 3;
    for (const p of arenaPlayers())
      try {
        showTitle(p, "\xA79A Tempestade", { subtitle: "\xA77Dois de voc\xEAs nos pilares opostos a derrubam!", fadeInDuration: 5, stayDuration: 50, fadeOutDuration: 10 });
      } catch {
      }
    sound(dim2, "ambient.weather.thunder", st.e.location, 1, 0.7);
  }
}
function pillarsTick(st) {
  const dim2 = st.e.dimension;
  const t = now();
  const ps = arenaPlayers();
  const on = PILLARS.map((pl) => ps.some((p) => Math.abs(p.location.x - (pl.x + 0.5)) <= 1.7 && Math.abs(p.location.z - (pl.z + 0.5)) <= 1.7 && p.location.y >= pl.y - 0.2 && p.location.y <= pl.y + 2));
  for (let i = 0; i < 4; i++) {
    const pl = PILLARS[i];
    if (tickN2 % 5 === 0) {
      const at = { x: pl.x + 0.5, y: pl.y + 0.1, z: pl.z + 0.5 };
      fx(dim2, "fendas:circle", at, { color: on[i] ? COL.sagrado : COL.raio, radius: 3.4, life: 0.55 });
      if (on[i]) fx(dim2, "fendas:column", at, { color: COL.sagrado, radius: 0.8, count: 8 });
      else fx(dim2, "fendas:mote", { ...at, y: at.y + 1.3 }, { color: COL.raio, count: 3, speed: 0.6 });
    }
  }
  if (t < st.pillarCd) return;
  if (on[0] && on[1] || on[2] && on[3]) {
    st.pillarCd = t + 400;
    st.stunUntil = t + 120;
    try {
      dim2.spawnEntity("minecraft:lightning_bolt", st.e.location);
      st.e.addEffect("slowness", 120, { amplifier: 10, showParticles: false });
      st.e.addEffect("weakness", 120, { amplifier: 3, showParticles: false });
    } catch {
    }
    for (const p of ps)
      try {
        showTitle(p, "\xA7eDERRUBADA!", { subtitle: "\xA77Dano em dobro por 6 s", fadeInDuration: 2, stayDuration: 30, fadeOutDuration: 6 });
      } catch {
      }
  }
}
var tickN2 = 0;
function tick3() {
  tickN2++;
  if (!S) {
    try {
      const found = arqDim().getEntities({ type: BOSS });
      if (found.length) {
        const e2 = found[0];
        const f = hpFrac(e2);
        S = { e: e2, phase: f <= 0.33 ? 3 : f <= 0.66 ? 2 : 1, next: now() + 40, busyUntil: 0, stunUntil: 0, pillarCd: 0, emptyTicks: 0, addsAlive: false, shieldSince: 0 };
        for (const extra of found.slice(1)) extra.remove();
      } else if (tickN2 % 50 === 0) {
        for (const a of arqDim().getEntities({ tags: ["zefira_add"] })) a.remove();
      }
    } catch {
    }
    return;
  }
  const st = S;
  if (!alive(st.e)) {
    S = void 0;
    return;
  }
  const e = st.e;
  const t = now();
  if (distXZ(e.location, TRONO.c) > ARENA_R - 1 || e.location.y < TRONO.c.y - 2) {
    e.teleport({ x: TRONO.c.x + 0.5, y: TRONO.c.y + 1, z: TRONO.c.z + 0.5 });
  }
  const ps = arenaPlayers();
  if (!ps.length) {
    st.emptyTicks += 2;
    if (st.emptyTicks > WIPE_TICKS) {
      despawnBoss();
      broadcast("\xA77A tempestade se acalma\u2026 \xA7fZ\xE9fira\xA77 voltou ao Trono. \xA78(toque o sino para tentar de novo)");
      return;
    }
  } else st.emptyTicks = 0;
  if (st.addsAlive) {
    const adds = e.dimension.getEntities({ tags: ["zefira_add"] }).filter(living);
    for (const a of adds)
      if (distXZ(a.location, TRONO.c) > ARENA_R - 2 || a.location.y < TRONO.c.y - 2 || a.location.y > TRONO.c.y + 14)
        try {
          a.teleport({ x: TRONO.c.x + (Math.random() * 10 - 5), y: TRONO.c.y + 2, z: TRONO.c.z + (Math.random() * 10 - 5) });
        } catch {
        }
    if (!st.shieldSince) st.shieldSince = t;
    if (t - st.shieldSince > SHIELD_MAX) {
      for (const a of adds)
        try {
          fx(a.dimension, "fendas:burst", { ...a.location, y: a.location.y + 1 }, { color: COL.vento, count: 20, speed: 3 });
          a.remove();
        } catch {
        }
      for (const p of ps) msg(p, "\xA7bOs Brisantes se desfazem no vento \u2014 o escudo caiu!");
      adds.length = 0;
    }
    st.addsAlive = adds.length > 0;
    if (!st.addsAlive) st.shieldSince = 0;
    if (tickN2 % 3 === 0) {
      fx(e.dimension, "fendas:orb", { ...e.location, y: e.location.y + 1.4 }, { color: [0.4, 0.8, 1, 0.35], size: 4, life: 0.35 });
      fx(e.dimension, "fendas:runes", { ...e.location, y: e.location.y + 0.2 }, { color: COL.raio, radius: 1.6, count: 2 });
    }
  }
  phaseCheck(st);
  if (st.phase >= 3) pillarsTick(st);
  if (t < st.stunUntil) {
    if (tickN2 % 3 === 0) {
      particle(e.dimension, "minecraft:critical_hit_emitter", { ...e.location, y: e.location.y + 2.5 });
      fx(e.dimension, "fendas:bolt", { ...e.location, y: e.location.y + 1.2 }, { color: COL.sagrado, count: 2, size: 0.4 });
    }
    return;
  }
  if (t >= st.next && t >= st.busyUntil && ps.length) {
    const pool = [
      [() => rajada(st), 3],
      [() => plumas(st), 3]
    ];
    if (st.phase >= 2) pool.push([() => olho(st), 2]);
    if (st.phase >= 3) pool.push([() => raios(st), 3]);
    const tot = pool.reduce((s, x) => s + x[1], 0);
    let r = Math.random() * tot;
    for (const [fn, w] of pool) {
      r -= w;
      if (r <= 0) {
        fn();
        break;
      }
    }
    st.next = t + (st.phase === 1 ? 80 : st.phase === 2 ? 65 : 50);
  }
}
function onDeath(dead) {
  let loc;
  try {
    loc = dead.location;
  } catch {
    loc = TRONO.c;
  }
  S = void 0;
  const players = arqDim().getPlayers({ location: TRONO.c, maxDistance: 40 });
  const first = !worldGet("zefira_derrotada", false);
  worldSet("zefira_derrotada", true);
  worldSet("zefira_cd", Date.now() + 10 * 60 * 1e3);
  const legs = ["lamina", "arco", "cajado", "asa"];
  for (const p of players) {
    addXp(p, 1500, "Z\xE9fira");
    rewardItems(p, [new ItemStack15("fendas:pena_celeste", 40), new ItemStack15("fendas:coracao_tempestade", 1), new ItemStack15("fendas:pedra_memoria", 1), randomAsh(), makeLegendary(legs[Math.floor(Math.random() * legs.length)]), makeKey(3)]);
    try {
      showTitle(p, "\xA76Tempestade Domada", { subtitle: first ? "\xA7eA Era II come\xE7ou: n\xEDvel m\xE1ximo 35" : "\xA77Z\xE9fira voltar\xE1", fadeInDuration: 10, stayDuration: 80, fadeOutDuration: 20 });
    } catch {
    }
  }
  for (const h of bossHooks) h(players);
  broadcast(`\xA76\u2605 Z\xE9fira, a Rainha da Tempestade, foi derrotada por ${players.map((p) => p.name).join(", ") || "algu\xE9m"}!`);
  if (first) broadcast("\xA7e\xA7lA ERA II COME\xC7OU. \xA7r\xA77O n\xEDvel m\xE1ximo agora \xE9 35. O sino do Trono fica mudo por 10 minutos.");
  try {
    for (let i = 0; i < 20; i++) particle(arqDim(), "minecraft:totem_particle", { x: loc.x + Math.random() * 4 - 2, y: loc.y + Math.random() * 3, z: loc.z + Math.random() * 4 - 2 });
    fx(arqDim(), "fendas:column", loc, { color: COL.sagrado, radius: 2, count: 80, speed: 5 });
    fx(arqDim(), "fendas:feathers", { ...loc, y: loc.y + 2 }, { color: COL.branco, count: 50, radius: 2, speed: 4 });
    fx(arqDim(), "fendas:ring", { ...loc, y: loc.y + 0.4 }, { color: COL.raio, radius: 18, count: 120, size: 0.4 });
    for (let k = 0; k < 6; k++) system26.runTimeout(() => flash2(arqDim(), { ...loc, y: loc.y + 2 }, k % 2 ? 6 : 15, 2), k * 3);
  } catch {
  }
}
function isBellAt(dimId2, x, y, z) {
  return dimId2 === DIM_ARQ && x === BELL_POS.x && y === BELL_POS.y && z === BELL_POS.z;
}
function startBoss() {
  hurtHooks.push((ev) => {
    if (ev.hurtEntity.typeId !== BOSS || !S) return;
    if (S.addsAlive) {
      ev.cancel = true;
      return;
    }
    if (now() < S.stunUntil) ev.damage *= 2;
    const c = ev.damageSource.cause;
    if (c === "fall" || c === "void" || c === "lightning" || c === "suffocation") ev.cancel = true;
  });
  world23.afterEvents.entityDie.subscribe((ev) => {
    if (ev.deadEntity.typeId === BOSS) onDeath(ev.deadEntity);
  });
  system26.runInterval(() => {
    try {
      tick3();
    } catch (e) {
      log("boss tick", String(e));
    }
  }, 2);
}

// src/main.ts
init_placement();

// src/world/villages.ts
init_data();
init_util();
init_defs2();
init_scaling();
init_memory();
init_abilities();
import { BlockVolume as BlockVolume5, ItemStack as ItemStack16, system as system27, world as world24 } from "@minecraft/server";
import { ActionFormData as ActionFormData4, MessageFormData as MessageFormData3 } from "@minecraft/server-ui";
init_placement();

// src/quests/side_quests.ts
function reg(def2) {
  CHAINS.set(def2.id, def2);
}
reg({
  id: "herdeiro:carroca",
  title: "A Carro\xE7a Tombada",
  raceId: "herdeiro",
  dialogue: {
    start: 'Joaquim, o Postigo, no port\xE3o:\n"Ei, andarilho. Vi fuma\xE7a estranha na estrada do norte ontem \xE0 noite. Carro\xE7a de caravana, acho. Ningu\xE9m foi ver. Vai l\xE1?"',
    end: 'Joaquim: "Um mapa... Ent\xE3o n\xE3o eram s\xF3 uns perdidos. Tem um ninho maior. Isso \xE9 trabalho pra levar um grupo, n\xE3o pra ir sozinho se exibir."'
  },
  steps: [
    { type: "talk", text: "Fale com Joaquim sobre a fuma\xE7a na estrada do norte.", npcTag: "*" },
    { type: "kill", text: "Elimine 6 Bandidos Rasos perto da estrada do norte.", mobMatch: "bandido_raso", need: 6, nearStart: true, radius: 80 },
    { type: "reach_site", text: "Visite o Forte de Bandidos marcado no mapa.", siteType: "acampamento_bandidos", siteRadius: 20 }
  ],
  rewardXp: 140,
  rewardItems: [["fendas:pena_celeste", 40]],
  rewardRep: { race: "herdeiro", amount: 15 }
});
reg({
  id: "herdeiro:fome",
  title: "Fome N\xE3o Espera",
  raceId: "herdeiro",
  dialogue: {
    start: 'Rosa, a Padeira: "O moinho n\xE3o t\xE1 moendo direito, o gr\xE3o t\xE1 empedrando. Se n\xE3o resolver isso, a vila come p\xE3o duro o inverno inteiro. E p\xE3o duro deixa todo mundo mal-humorado, inclusive eu."',
    end: 'Rosa, satisfeita: "Moendo que \xE9 uma beleza! Toma, provador oficial. Se passar mal, finge que gostou."'
  },
  steps: [
    { type: "collect", text: "Traga 10 Trigos para o conserto da engrenagem do moinho.", item: "minecraft:wheat", need: 10 },
    { type: "collect", text: "Traga 4 Lingotes de Ferro para a engrenagem nova.", item: "minecraft:iron_ingot", need: 4 },
    { type: "talk", text: "Leve a Engrenagem Nova at\xE9 o Bento e entregue no topo do Moinho.", npcTag: "*" }
  ],
  rewardXp: 90,
  rewardItems: [["minecraft:golden_apple", 1]],
  rewardRep: { race: "herdeiro", amount: 10 }
});
reg({
  id: "herdeiro:elfo",
  title: "O Elfo que Olhou Demais",
  raceId: "herdeiro",
  dialogue: {
    start: 'Joaquim: "Um Shadar-kai passou pela vila ontem. N\xE3o comprou nada, n\xE3o falou nada, s\xF3 olhou pra forja um temp\xE3o e foi embora. Isso me incomoda mais do que devia."',
    end: 'Joaquim: "T\xE1 certo. Talvez nem todo olhar estranho seja amea\xE7a. Mas fico de olho mesmo assim."'
  },
  steps: [
    { type: "talk", text: "Siga os rastros do Shadar-kai at\xE9 onde ele parou.", npcTag: "*" },
    { type: "kill", text: "Afaste os lobos-sombra que seguiram o rastro at\xE9 a vila (3).", mobMatch: "alcateia_sombra", need: 3, nearStart: true, radius: 80 },
    { type: "talk", text: "Volte e conte a Joaquim o que encontrou.", npcTag: "*" }
  ],
  rewardXp: 110,
  rewardItems: [["fendas:pena_celeste", 30]],
  rewardRep: [
    { race: "herdeiro", amount: 10 },
    { race: "shadar", amount: 5 }
  ]
});
reg({
  id: "herdeiro:folego",
  title: "Segundo F\xF4lego",
  raceId: "herdeiro",
  dialogue: {
    start: 'Capit\xE3 Aur\xE9lio: "Testando sua resist\xEAncia, forasteiro. Topa um desafio de verdade, sem magia, s\xF3 f\xF4lego?"',
    end: 'Capit\xE3 Aur\xE9lio: "Teimoso que s\xF3. Gostei. Isso aqui \xE9 meu, mas acho que serve mais pra voc\xEA."'
  },
  steps: [{ type: "kill", text: "Sobreviva 3 ondas: elimine 9 Bandidos Rasos na arena de treino.", mobMatch: "bandido_raso", need: 9, nearStart: true, radius: 60 }],
  rewardXp: 150,
  rewardItems: [
    ["minecraft:leather_horse_armor", 1],
    ["fendas:pena_celeste", 50]
  ],
  rewardRep: { race: "herdeiro", amount: 20 }
});
reg({
  id: "feerico:favor",
  title: "Um Favor por um Favor",
  raceId: "feerico",
  dialogue: {
    start: 'Pervinca: "Ora, ora. Um nome novo na Clareira! Vou te fazer um favor \u2014 e voc\xEA vai me fazer um, depois. \xC9 justo, n\xE3o \xE9? Sempre \xE9, at\xE9 voc\xEA descobrir o pre\xE7o."',
    end: 'Pervinca, ao fim: "Interessante. Voc\xEA escolheu bem a verdade. Isso te faz... memor\xE1vel."'
  },
  steps: [
    { type: "collect", text: "Traga 8 Bagas Brilhantes para o ch\xE1 de boas-vindas da Corte.", item: "minecraft:glow_berries", need: 8 },
    { type: "talk", text: "Algu\xE9m andou roubando orvalho dos cogumelos \xE0 noite. Descubra quem.", npcTag: "*" },
    { type: "kill", text: "Afaste o Mudapele faminto que roubava o orvalho (se preferir n\xE3o negociar).", mobMatch: "minecraft:spider", need: 1, nearStart: true, radius: 40 }
  ],
  rewardXp: 120,
  rewardItems: [["fendas:pena_celeste", 35]],
  rewardRep: [
    { race: "feerico", amount: 15 },
    { race: "mudapele", amount: 5 }
  ]
});
reg({
  id: "feerico:nome",
  title: "O Nome Esquecido",
  raceId: "feerico",
  dialogue: {
    start: 'Fiandeira: "H\xE1 um fio no meu fuso que n\xE3o tem cor. Pertencia a um Fe\xE9rico cujo nome ningu\xE9m mais lembra. Ele est\xE1 prestes a virar n\xE9voa. Voc\xEA se importaria... de aprender o nome dele de volta?"',
    end: 'Fiandeira, tecendo o fio de volta ao tear: "Orvalhim. Eu disse seu nome. Voc\xEA existe de novo, ainda que s\xF3 na minha mem\xF3ria. \xC9 pouco. Mas \xE9 alguma coisa."'
  },
  steps: [
    { type: "talk", text: "Procure runas antigas na borda da Clareira que guardam o nome perdido.", npcTag: "*" },
    { type: "collect", text: "Decifre os s\xEDmbolos: traga 3 Pergaminhos como prova do estudo.", item: "fendas:pergaminho", need: 1 },
    { type: "talk", text: "Volte \xE0 Fiandeira com o nome decifrado: Orvalhim.", npcTag: "*" }
  ],
  rewardXp: 130,
  rewardItems: [["minecraft:string", 1]],
  rewardRep: { race: "feerico", amount: 20 }
});
reg({
  id: "feerico:ferro",
  title: "Ferro Frio",
  raceId: "feerico",
  dialogue: {
    start: 'Tremo\xE7o, o Guarda: "Um bando de bandidos acampou perto demais da Clareira. Eles usam ferro. N\xF3s... n\xE3o podemos chegar perto sem sofrer. Precisamos de algu\xE9m que n\xE3o se importe com ferro frio."',
    end: 'Tremo\xE7o: "Voc\xEA n\xE3o hesitou com o ferro deles. Isso... diz algo sobre voc\xEA. Bom, eu acho."'
  },
  steps: [
    { type: "kill", text: "Afaste os Bandidos Rasos acampados na borda da floresta (4).", mobMatch: "bandido_raso", need: 4, nearStart: true, radius: 70 },
    { type: "talk", text: "Acompanhe Tremo\xE7o at\xE9 o acampamento abandonado.", npcTag: "*" }
  ],
  rewardXp: 110,
  rewardItems: [["minecraft:moss_block", 4]],
  rewardRep: { race: "feerico", amount: 15 }
});
reg({
  id: "feerico:divida",
  title: "A D\xEDvida da Corte",
  raceId: "feerico",
  dialogue: {
    start: 'Pervinca (requer reputa\xE7\xE3o 50+): "Chegou a hora de uma verdade cara. A Corte deve um favor a um Ventano de muito tempo atr\xE1s \u2014 um Selo do Vento emprestado que nunca foi devolvido. Leve isso a ele. Diga que a d\xEDvida est\xE1 paga."',
    end: '"Uma d\xEDvida da Corte do Orvalho, paga depois de gera\xE7\xF5es. Isso \xE9... raro. Avise a Pervinca que o vento lembra dela com carinho."'
  },
  steps: [
    { type: "collect", text: "Leve o Selo do Vento emprestado at\xE9 um NPC Ventano.", item: "fendas:selo_vento", need: 1 },
    { type: "talk", text: "Diga ao Ventano que a d\xEDvida da Corte est\xE1 paga.", npcTag: "*" }
  ],
  rewardXp: 160,
  rewardItems: [["minecraft:totem_of_undying", 1]],
  rewardRep: [
    { race: "feerico", amount: 25 },
    { race: "ventano", amount: 10 }
  ]
});
reg({
  id: "shadar:veu",
  title: "O V\xE9u Rasgado",
  raceId: "shadar",
  dialogue: {
    start: 'Ithrae, Ca\xE7ador de Ecos: "Meu V\xE9u foi roubado por um Cultista que rondava o enclave. Sem ele, come\xE7o a desbotar de verdade. Encontre-o antes que a Sombra decida que j\xE1 esperou demais."',
    end: 'Ithrae: "Trouxe de volta o que era meu. A Sombra vai ter que esperar mais um pouco. Obrigado \u2014 sinceramente, o que \xE9 raro em n\xF3s."'
  },
  steps: [
    { type: "talk", text: "Converse com Ithrae sobre o V\xE9u roubado.", npcTag: "*" },
    { type: "kill", text: "Encontre e elimine o Cultista que levou o V\xE9u (e os que o acompanham).", mobMatch: "cultista_iniciado", need: 3, nearStart: true, radius: 90 },
    { type: "talk", text: "Devolva o V\xE9u a Ithrae.", npcTag: "*" }
  ],
  rewardXp: 130,
  rewardItems: [["minecraft:amethyst_shard", 4]],
  rewardRep: { race: "shadar", amount: 15 }
});
reg({
  id: "shadar:tatuagem",
  title: "Tatuagem de Prata",
  raceId: "shadar",
  dialogue: {
    start: 'A tatuadora de prata: "Um Shadar-kai mais velho precisa renovar uma \xE2ncora de mem\xF3ria. Sem fragmentos de ametista frescos, a tatuagem desbota \u2014 e com ela, a lembran\xE7a de quem ele foi."',
    end: 'A tatuadora: "Pronto. A mem\xF3ria dele fica um pouco mais n\xEDtida, mais um tempo. \xC9 tudo que conseguimos aqui: tempo emprestado."'
  },
  steps: [{ type: "collect", text: "Re\xFAna 6 Fragmentos de Ametista para renovar a \xE2ncora de mem\xF3ria.", item: "minecraft:amethyst_shard", need: 6 }],
  rewardXp: 90,
  rewardItems: [["minecraft:soul_lantern", 2]],
  rewardRep: { race: "shadar", amount: 10 }
});
reg({
  id: "shadar:nome_cruzado",
  title: "O Nome Que N\xE3o Pode Esquecer",
  raceId: "shadar",
  dialogue: {
    start: 'Moriel, Arauto de D\xEDvidas: "Os Fe\xE9ricos t\xEAm um costume estranho: tecem o nome de quem est\xE1 sendo esquecido de volta a um fio. N\xF3s, Shadar-kai, esquecemos por dentro \u2014 eles esquecem por fora. Talvez aprendamos algo um com o outro. Leve isto \xE0 Fiandeira da Clareira."',
    end: 'Moriel, ao ouvir a resposta: "Interessante. Eles lembram tecendo. N\xF3s lembramos doendo. Nenhum dos dois \xE9 melhor. S\xF3 diferente."'
  },
  steps: [
    { type: "talk", text: "Converse com Moriel sobre o costume Fe\xE9rico de lembrar nomes.", npcTag: "*" },
    { type: "talk", text: "Leve a pergunta de Moriel at\xE9 a Fiandeira, na Clareira do Orvalho Eterno.", npcTag: "*" }
  ],
  rewardXp: 100,
  rewardItems: [["fendas:pena_celeste", 25]],
  rewardRep: [
    { race: "shadar", amount: 10 },
    { race: "feerico", amount: 10 }
  ]
});
reg({
  id: "mudapele:faro",
  title: "Faro de Sangue Velho",
  raceId: "mudapele",
  dialogue: {
    start: 'Kiva, Xam\xE3 de Ossos: "*fareja* Um Nomeado cheira a raiva antiga, dessas que n\xE3o passam. O bando quer ele abatido antes que ataque os filhotes. Voc\xEA tem est\xF4mago pra isso?"',
    end: 'Kiva: "O cheiro sumiu. O bando dorme tranquilo esta noite. Isso vale mais que qualquer moeda, forasteiro."'
  },
  // mudapele:faro v0.11.1: Nomeados de verdade só existem no Arquipélago — este passo spawna um
  // alvo exclusivo do jogador no Overworld (perto de onde aceitou a missão) em vez de depender de
  // encontrar um Nomeado "de verdade" que nunca vai aparecer ali.
  steps: [{ type: "kill", text: "Encontre e elimine o Nomeado que ronda o acampamento.", need: 1, spawn: { kind: "andarilho", count: 1, dist: [20, 40], name: "\xA76Faro de Sangue Velho\xA7r, o Nomeado" } }],
  rewardXp: 140,
  rewardItems: [["minecraft:rabbit_foot", 1]],
  rewardRep: { race: "mudapele", amount: 15 }
});
reg({
  id: "mudapele:curtume",
  title: "Curtume Justo",
  raceId: "mudapele",
  dialogue: {
    start: 'Rauk, Farejador-Chefe: "O curtume precisa de mais couro. Podemos ca\xE7ar mais na selva, ou negociar peles com os Herdeiros do Ch\xE3o. Ca\xE7ar \xE9 r\xE1pido. Negociar \xE9... mais nosso jeito, ultimamente."',
    end: 'Rauk: "Boa escolha, seja qual foi. O bando sente o cheiro da sua decis\xE3o \u2014 e gosta dele."'
  },
  steps: [
    { type: "talk", text: "Escolha: ca\xE7ar mais couro ou negociar com os Herdeiros (fale com Rauk).", npcTag: "*" },
    { type: "collect", text: "Traga 8 Couros para o curtume do bando.", item: "minecraft:leather", need: 8 }
  ],
  rewardXp: 100,
  rewardItems: [["minecraft:cooked_beef", 8]],
  rewardRep: [
    { race: "mudapele", amount: 10 },
    { race: "herdeiro", amount: 5 }
  ]
});
reg({
  id: "mudapele:pele",
  title: "A Pele que N\xE3o Volta",
  raceId: "mudapele",
  dialogue: {
    start: 'Garrafunda, Contadora de Hist\xF3rias: "Um dos nossos ficou preso na Forma Bestial tempo demais. Ele esqueceu como voltar a ser gente. Precisamos de algu\xE9m de fora para traz\xEA-lo de volta \u2014 n\xF3s, de dentro, n\xE3o conseguimos ver o problema."',
    end: 'Garrafunda: "Ele lembrou. Devagar, mas lembrou. Obrigada por enxergar o que a gente, por dentro, n\xE3o conseguia."'
  },
  steps: [
    { type: "talk", text: "Converse com Garrafunda sobre o Mudapele preso na Forma Bestial.", npcTag: "*" },
    { type: "kill", text: "Afaste os predadores que rondam o Mudapele perdido na floresta (2 Ursos-de-Musgo).", mobMatch: "urso_musgo", need: 2, nearStart: true, radius: 100 },
    { type: "talk", text: "Ajude-o a lembrar como voltar a ser gente.", npcTag: "*" }
  ],
  rewardXp: 150,
  rewardItems: [["minecraft:bone_block", 2]],
  rewardRep: { race: "mudapele", amount: 20 }
});
reg({
  id: "ventano:pena",
  title: "Pena N\xFAmero Doze",
  raceId: "ventano",
  dialogue: {
    start: 'Isaura, Vigia do Alto: "Algu\xE9m caiu no vazio recentemente perto dos postos. Preciso saber o nome, para adicionar mais uma pena de luto ao meu cabelo. J\xE1 s\xE3o onze. Essa seria a d\xE9cima segunda."',
    end: 'Isaura, prendendo a pena nova no cabelo: "D\xE9cima segunda. O vento vai lembrar dele agora, nem que seja s\xF3 atrav\xE9s de mim."'
  },
  steps: [
    { type: "talk", text: "Converse com Isaura sobre quem caiu no vazio recentemente.", npcTag: "*" },
    { type: "collect", text: "Traga 4 Penas para a tran\xE7a de luto de Isaura.", item: "minecraft:feather", need: 4 }
  ],
  rewardXp: 90,
  rewardItems: [["fendas:cristal_brisa", 1]],
  rewardRep: { race: "ventano", amount: 10 }
});
reg({
  id: "ventano:corrente",
  title: "Reparo de Corrente",
  raceId: "ventano",
  dialogue: {
    start: 'Aerin, Leitor de Correntes: "Uma ponte suspensa foi danificada por Brisantes selvagens. Sem ela, dois postos ficam isolados at\xE9 a pr\xF3xima tempestade passar \u2014 e n\xE3o vai passar t\xE3o cedo."',
    end: 'Aerin: "Pronta. A corrente aguenta mais uma gera\xE7\xE3o de passos. Obrigado por n\xE3o ter medo de altura."'
  },
  steps: [
    { type: "kill", text: "Afaste os esqueletos (fantasmas do vento) que rondam a ponte danificada (4).", mobMatch: "minecraft:skeleton", need: 4, nearStart: true, radius: 90 },
    { type: "collect", text: "Traga 6 Lingotes de Cobre para o reparo da corrente.", item: "minecraft:copper_ingot", need: 6 }
  ],
  rewardXp: 110,
  rewardItems: [["minecraft:wind_charge", 4]],
  rewardRep: { race: "ventano", amount: 15 }
});
reg({
  id: "ventano:culpa",
  title: "Culpa Compartilhada",
  raceId: "ventano",
  dialogue: {
    start: `Ciro, Piloto de Rajadas: "Preciso te mostrar uma coisa que a maioria dos Ventanos prefere n\xE3o discutir: ainda h\xE1 quem defenda manter Z\xE9fira presa 'para sempre, por seguran\xE7a'. Eu n\xE3o sei mais se concordo. Converse com eles."`,
    end: 'Ciro: "Voc\xEA ouviu os dois lados e n\xE3o escolheu f\xE1cil. Isso \xE9 mais do que a maioria de n\xF3s faz. Obrigado por n\xE3o fugir da pergunta dif\xEDcil."'
  },
  steps: [
    { type: "talk", text: "Converse com Ciro sobre a culpa dos Ventanos em rela\xE7\xE3o a Z\xE9fira.", npcTag: "*" },
    { type: "talk", text: "Confronte o guarda que defende manter Z\xE9fira presa para sempre.", npcTag: "*" },
    { type: "talk", text: "Volte a Ciro com o que decidiu pensar sobre o assunto.", npcTag: "*" }
  ],
  rewardXp: 160,
  rewardItems: [["fendas:cristal_brisa", 3]],
  rewardRep: { race: "ventano", amount: 20 }
});
reg({
  id: "forjado:pergunta",
  title: "Pergunta Sem Resposta",
  raceId: "forjado",
  dialogue: {
    start: `Um Forjado jovem: "Pergunta: o que \xE9 'vergonha'? Observei um jogador corar e desviar o olhar depois de errar um golpe em p\xFAblico. Resposta pendente. Poderia... demonstrar a emo\xE7\xE3o de novo, de perto?"`,
    end: 'O Forjado jovem: "Registro atualizado: vergonha \xE9 calor no rosto mais vontade de desaparecer. Obrigado pela demonstra\xE7\xE3o. Isto expande meu vocabul\xE1rio de sentir."'
  },
  steps: [{ type: "talk", text: "Converse com o Forjado jovem sobre a emo\xE7\xE3o que ele est\xE1 tentando entender.", npcTag: "*" }],
  rewardXp: 70,
  rewardItems: [["minecraft:copper_ingot", 6]],
  rewardRep: { race: "forjado", amount: 10 }
});
reg({
  id: "forjado:musgo",
  title: "Musgo na Junta",
  raceId: "forjado",
  dialogue: {
    start: 'Um Forjado veterano: "Minha placa do ombro est\xE1 t\xE3o oxidada que perco 12% de mobilidade ao erguer o bra\xE7o. Preciso de cobre puro, n\xE3o desse j\xE1 oxidado. Os t\xFAneis pr\xF3ximos devem ter mais."',
    end: 'O Forjado veterano: "Mobilidade restaurada: 100%. Classifica\xE7\xE3o da sua ajuda: generosa. Obrigado, de verdade \u2014 aprendi essa palavra h\xE1 pouco tempo."'
  },
  steps: [{ type: "collect", text: "Traga 8 Lingotes de Cobre puro para substituir a placa oxidada.", item: "minecraft:copper_ingot", need: 8 }],
  rewardXp: 90,
  rewardItems: [["minecraft:coal_block", 2]],
  rewardRep: { race: "forjado", amount: 10 }
});
reg({
  id: "forjado:construtor",
  title: "O Construtor Original",
  raceId: "forjado",
  dialogue: {
    start: 'Uma Forjada arquivista de runas: "H\xE1 um rastro de quem nos fabricou, gravado em runas antigas perto da Oficina. Os Ventanos dizem que n\xE3o sabem mais quem foi. Acho que sabem. Acho que t\xEAm medo da resposta."',
    end: 'A arquivista: "O rastro aponta para cima \u2014 para o Santu\xE1rio dos Ventos, n\xE3o para baixo, como eu temia. Isso muda a pergunta que fa\xE7o aos nossos criadores."'
  },
  steps: [
    { type: "talk", text: "Converse com a arquivista de runas sobre o rastro do Construtor Original.", npcTag: "*" },
    { type: "kill", text: "Afaste os zumbis (min\xE9rio corrompido) que guardam o rastro nos t\xFAneis (5).", mobMatch: "minecraft:zombie", need: 5, nearStart: true, radius: 100 },
    { type: "talk", text: "Volte com o que descobriu sobre os Ventanos.", npcTag: "*" }
  ],
  rewardXp: 170,
  rewardItems: [["minecraft:netherite_scrap", 1]],
  rewardRep: [
    { race: "forjado", amount: 20 },
    { race: "ventano", amount: 5 }
  ]
});
var RACE_CHAIN_ORDER = {
  herdeiro: ["vila_herdeiro:chain", "herdeiro:carroca", "herdeiro:fome", "herdeiro:elfo", "herdeiro:folego"],
  feerico: ["vila_feerico:chain", "feerico:favor", "feerico:nome", "feerico:ferro", "feerico:divida"],
  shadar: ["vila_shadar:chain", "shadar:veu", "shadar:tatuagem", "shadar:nome_cruzado"],
  mudapele: ["vila_mudapele:chain", "mudapele:faro", "mudapele:curtume", "mudapele:pele"],
  ventano: ["vila_ventano:chain", "ventano:pena", "ventano:corrente", "ventano:culpa"],
  forjado: ["vila_forjado:chain", "forjado:pergunta", "forjado:musgo", "forjado:construtor"]
};

// src/world/villages.ts
var BUILDINGS = /* @__PURE__ */ new Map();
function registerBuilding(def2) {
  BUILDINGS.set(def2.id, def2);
}
function fillBox(dim2, from, to, id) {
  try {
    dim2.fillBlocks(new BlockVolume5(from, to), id);
  } catch (e) {
    log("villages: fillBlocks falhou", id, String(e));
  }
}
function rotXZ(lx, lz, w, d, facing) {
  switch (facing) {
    case 0:
      return { x: lx, z: lz };
    case 1:
      return { x: lz, z: w - 1 - lx };
    case 2:
      return { x: w - 1 - lx, z: d - 1 - lz };
    default:
      return { x: d - 1 - lz, z: lx };
  }
}
function rotDims(w, d, facing) {
  return facing % 2 === 0 ? { w, d } : { w: d, d: w };
}
function fillLocal(dim2, origin, w, d, facing, lx0, lz0, lx1, lz1, y0, y1, id) {
  const a = rotXZ(lx0, lz0, w, d, facing);
  const b = rotXZ(lx1, lz1, w, d, facing);
  fillBox(
    dim2,
    { x: origin.x + Math.min(a.x, b.x), y: y0, z: origin.z + Math.min(a.z, b.z) },
    { x: origin.x + Math.max(a.x, b.x), y: y1, z: origin.z + Math.max(a.z, b.z) },
    id
  );
}
function setLocal(dim2, origin, w, d, facing, lx, lz, y, id) {
  const p = rotXZ(lx, lz, w, d, facing);
  try {
    dim2.setBlockType({ x: origin.x + p.x, y, z: origin.z + p.z }, id);
  } catch {
  }
}
function facingTowardCenter(dx, dz) {
  if (Math.abs(dz) >= Math.abs(dx)) return dz < 0 ? 2 : 0;
  return dx > 0 ? 1 : 3;
}
function placeChest3(dim2, pos, items, r) {
  try {
    dim2.setBlockType(pos, "minecraft:chest");
    const inv = dim2.getBlock(pos)?.getComponent("minecraft:inventory")?.container;
    if (!inv) return;
    const slots2 = [...items];
    for (let i = slots2.length - 1; i > 0; i--) {
      const j = r.int(0, i);
      [slots2[i], slots2[j]] = [slots2[j], slots2[i]];
    }
    let slot = 0;
    for (const [id, amt] of slots2) {
      try {
        inv.setItem(slot++, new ItemStack16(id, amt));
      } catch {
      }
    }
  } catch {
  }
}
function trySet(dim2, pos, id) {
  try {
    dim2.setBlockType(pos, id);
  } catch {
  }
}
function trySpawn(dim2, id, pos) {
  try {
    dim2.spawnEntity(id, pos);
  } catch {
  }
}
function* path(dim2, a, b, y, surface = "minecraft:dirt_path") {
  const steps = Math.max(1, Math.round(Math.hypot(b.x - a.x, b.z - a.z)));
  for (let i = 0; i <= steps; i++) {
    const x = Math.round(a.x + (b.x - a.x) * i / steps);
    const z = Math.round(a.z + (b.z - a.z) * i / steps);
    trySet(dim2, { x, y, z }, surface);
    if (i % 6 === 0) yield;
  }
}
var HERD_WALL = "minecraft:oak_planks";
var HERD_ROOF = "minecraft:spruce_slab";
var HERD_WINDOW = "minecraft:iron_bars";
function* herdeiroInteriorBase(dim2, origin, w, d, facing, h, r) {
  fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y, origin.y, "minecraft:cobblestone");
  yield;
  fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y + 1, origin.y + h, HERD_WALL);
  fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, origin.y + 1, origin.y + h - 1, "minecraft:air");
  yield;
  fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y + h + 1, origin.y + h + 1, HERD_ROOF);
  yield;
  const midX = Math.floor(w / 2);
  setLocal(dim2, origin, w, d, facing, midX, 0, origin.y + 1, "minecraft:air");
  setLocal(dim2, origin, w, d, facing, midX, 0, origin.y + 2, "minecraft:air");
  setLocal(dim2, origin, w, d, facing, midX, 0, origin.y + 3, "minecraft:lantern");
  setLocal(dim2, origin, w, d, facing, 1, Math.floor(d / 2), origin.y + 2, HERD_WINDOW);
  setLocal(dim2, origin, w, d, facing, w - 2, Math.floor(d / 2), origin.y + 2, HERD_WINDOW);
  setLocal(dim2, origin, w, d, facing, midX, d - 2, origin.y + 2, "minecraft:lantern");
  yield;
}
function registerHerdeiroCasa(id, variant) {
  registerBuilding({
    id,
    w: 7,
    d: 7,
    h: 4,
    build: function* (dim2, origin, facing) {
      const w = 7, d = 7, h = 4;
      const r = rng(hashStr(`${origin.x},${origin.z}:${id}`));
      yield* herdeiroInteriorBase(dim2, origin, w, d, facing, h, r);
      const bedId = variant === "guarda" ? "minecraft:red_bed" : variant === "mestre" ? "minecraft:blue_bed" : "minecraft:white_bed";
      setLocal(dim2, origin, w, d, facing, 2, 4, origin.y + 1, bedId);
      setLocal(dim2, origin, w, d, facing, 2, 5, origin.y + 1, bedId);
      if (variant === "mestre") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:cartography_table");
        setLocal(dim2, origin, w, d, facing, 4, 5, origin.y + 1, "minecraft:bookshelf");
        setLocal(dim2, origin, w, d, facing, 5, 5, origin.y + 1, "minecraft:bookshelf");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:paper", 6],
          ["minecraft:compass", 1],
          ["fendas:pergaminho", 1]
        ], r);
      } else if (variant === "guarda") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:crafting_table");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:arrow", 12],
          ["minecraft:bread", 4],
          ["minecraft:iron_ingot", 2]
        ], r);
      } else {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:furnace");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:barrel");
        setLocal(dim2, origin, w, d, facing, 4, 5, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(4, 5, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(4, 5, w, d, facing).z }, [
          ["minecraft:bread", 6],
          ["minecraft:wheat", 4],
          ["minecraft:wheat_seeds", 6]
        ], r);
      }
      yield;
    }
  });
}
registerHerdeiroCasa("herdeiro_casa_mestre", "mestre");
registerHerdeiroCasa("herdeiro_casa_guarda", "guarda");
registerHerdeiroCasa("herdeiro_casa_morador", "morador");
registerBuilding({
  id: "herdeiro_forja_moinho",
  w: 7,
  d: 7,
  h: 9,
  build: function* (dim2, origin, facing) {
    const w = 7, d = 7;
    const y0 = origin.y;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, "minecraft:stone_bricks");
    yield;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 1, y0 + 4, "minecraft:cobblestone");
    fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 1, y0 + 3, "minecraft:air");
    yield;
    fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 4, y0 + 4, "minecraft:oak_planks");
    setLocal(dim2, origin, w, d, facing, 1, 1, y0 + 4, "minecraft:air");
    for (let i = 1; i <= 3; i++) setLocal(dim2, origin, w, d, facing, 1, 1, y0 + i, "minecraft:ladder");
    yield;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 5, y0 + 8, "minecraft:oak_planks");
    fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 5, y0 + 7, "minecraft:air");
    yield;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 9, y0 + 9, "minecraft:cobblestone_wall");
    yield;
    const midX = Math.floor(w / 2);
    setLocal(dim2, origin, w, d, facing, midX, 0, y0 + 1, "minecraft:air");
    setLocal(dim2, origin, w, d, facing, midX, 0, y0 + 2, "minecraft:air");
    setLocal(dim2, origin, w, d, facing, midX, 0, y0 + 3, "minecraft:lantern");
    setLocal(dim2, origin, w, d, facing, 1, 3, y0 + 2, HERD_WINDOW);
    setLocal(dim2, origin, w, d, facing, w - 2, 3, y0 + 2, HERD_WINDOW);
    setLocal(dim2, origin, w, d, facing, 2, 4, y0 + 1, "minecraft:furnace");
    setLocal(dim2, origin, w, d, facing, 3, 4, y0 + 1, "minecraft:anvil");
    setLocal(dim2, origin, w, d, facing, 1, 4, y0 + 1, "minecraft:smoker");
    setLocal(dim2, origin, w, d, facing, 4, 4, y0 + 1, "minecraft:lantern");
    setLocal(dim2, origin, w, d, facing, 5, 1, y0 + 1, "minecraft:chest");
    const r = rng(hashStr(`${origin.x},${origin.z}:forja`));
    placeChest3(dim2, { x: origin.x + rotXZ(5, 1, w, d, facing).x, y: y0 + 1, z: origin.z + rotXZ(5, 1, w, d, facing).z }, [
      ["minecraft:iron_ingot", 4],
      ["minecraft:coal", 6],
      ["minecraft:iron_sword", 1]
    ], r);
    for (let dy = 5; dy <= 10; dy++) setLocal(dim2, origin, w, d, facing, w - 2, d - 2, y0 + dy, "minecraft:cobblestone");
    yield;
    setLocal(dim2, origin, w, d, facing, 3, 3, y0 + 5, "minecraft:crafting_table");
    setLocal(dim2, origin, w, d, facing, 2, 3, y0 + 6, "minecraft:lantern");
    for (const [lx, lz] of [
      [midX, -1],
      [midX, d],
      [-1, midX],
      [w, midX]
    ]) {
      setLocal(dim2, origin, w, d, facing, lx, lz, y0 + 9, "minecraft:oak_fence");
      setLocal(dim2, origin, w, d, facing, lx, lz, y0 + 10, "minecraft:oak_trapdoor");
    }
    yield;
  }
});
registerBuilding({
  id: "herdeiro_celeiro",
  w: 6,
  d: 5,
  h: 5,
  build: function* (dim2, origin, facing) {
    const w = 6, d = 5, h = 5;
    const y0 = origin.y;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, "minecraft:oak_planks");
    yield;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 1, y0 + h, "minecraft:hay_block");
    fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 1, y0 + h - 1, "minecraft:air");
    for (const [lx, lz] of [
      [0, 0],
      [w - 1, 0],
      [0, d - 1],
      [w - 1, d - 1]
    ])
      fillLocal(dim2, origin, w, d, facing, lx, lz, lx, lz, y0 + 1, y0 + h, "minecraft:oak_log");
    yield;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + h + 1, y0 + h + 1, "minecraft:spruce_slab");
    yield;
    const midX = Math.floor(w / 2);
    setLocal(dim2, origin, w, d, facing, midX, 0, y0 + 1, "minecraft:air");
    setLocal(dim2, origin, w, d, facing, midX, 0, y0 + 2, "minecraft:air");
    setLocal(dim2, origin, w, d, facing, midX, 0, y0 + 3, "minecraft:lantern");
    setLocal(dim2, origin, w, d, facing, 1, d - 2, y0 + 1, "minecraft:hay_block");
    setLocal(dim2, origin, w, d, facing, w - 2, d - 2, y0 + 1, "minecraft:lantern");
    setLocal(dim2, origin, w, d, facing, 1, d - 2, y0 + 2, "minecraft:chest");
    const r = rng(hashStr(`${origin.x},${origin.z}:celeiro`));
    placeChest3(dim2, { x: origin.x + rotXZ(1, d - 2, w, d, facing).x, y: y0 + 2, z: origin.z + rotXZ(1, d - 2, w, d, facing).z }, [
      ["minecraft:wheat", 10],
      ["minecraft:hay_block", 2]
    ], r);
    yield;
  }
});
registerBuilding({
  id: "herdeiro_estabulo",
  w: 7,
  d: 5,
  h: 3,
  build: function* (dim2, origin, facing) {
    const w = 7, d = 5, h = 3;
    const y0 = origin.y;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, "minecraft:coarse_dirt");
    yield;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, 0, y0 + 1, y0 + 1, "minecraft:oak_fence");
    fillLocal(dim2, origin, w, d, facing, 0, d - 1, w - 1, d - 1, y0 + 1, y0 + 1, "minecraft:oak_fence");
    fillLocal(dim2, origin, w, d, facing, 0, 0, 0, d - 1, y0 + 1, y0 + 1, "minecraft:oak_fence");
    fillLocal(dim2, origin, w, d, facing, w - 1, 0, w - 1, d - 1, y0 + 1, y0 + 1, "minecraft:oak_fence");
    const midX = Math.floor(w / 2);
    setLocal(dim2, origin, w, d, facing, midX, 0, y0 + 1, "minecraft:oak_fence_gate");
    yield;
    fillLocal(dim2, origin, w, d, facing, 1, d - 2, w - 2, d - 2, y0 + h, y0 + h, HERD_ROOF);
    setLocal(dim2, origin, w, d, facing, 1, d - 2, y0 + 1, "minecraft:hay_block");
    setLocal(dim2, origin, w, d, facing, w - 2, d - 2, y0 + 1, "minecraft:hay_block");
    setLocal(dim2, origin, w, d, facing, midX, d - 2, y0 + 1, "minecraft:lantern");
    yield;
    const r = rng(hashStr(`${origin.x},${origin.z}:estabulo`));
    const horses = r.int(1, 2);
    for (let i = 0; i < horses; i++) {
      const p = rotXZ(2 + i * 2, 2, w, d, facing);
      trySpawn(dim2, "minecraft:horse", { x: origin.x + p.x + 0.5, y: y0 + 1, z: origin.z + p.z + 0.5 });
    }
    yield;
  }
});
registerBuilding({
  id: "herdeiro_poco",
  w: 5,
  d: 5,
  h: 1,
  build: function* (dim2, origin, facing) {
    const w = 5, d = 5;
    const { x: x0, y: y0, z: z0 } = origin;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, "minecraft:cobblestone");
    yield;
    fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, y0, y0 - 2, "minecraft:water");
    yield;
    fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 1, y0 + 1, "minecraft:cobblestone_wall");
    setLocal(dim2, origin, w, d, facing, 2, 2, y0 + 1, "minecraft:cobblestone_wall");
    setLocal(dim2, origin, w, d, facing, 2, 2, y0 + 2, "minecraft:lantern");
    void x0;
    void z0;
    yield;
  }
});
registerBuilding({
  id: "herdeiro_portao",
  w: 7,
  d: 3,
  h: 7,
  build: function* (dim2, origin, facing) {
    const w = 7, d = 3, h = 7;
    const y0 = origin.y;
    fillLocal(dim2, origin, w, d, facing, 0, 0, 1, d - 1, y0 + 1, y0 + 3, "minecraft:cobblestone_wall");
    fillLocal(dim2, origin, w, d, facing, w - 2, 0, w - 1, d - 1, y0 + 1, y0 + 3, "minecraft:cobblestone_wall");
    setLocal(dim2, origin, w, d, facing, 0, Math.floor(d / 2), y0 + 4, "minecraft:lantern");
    setLocal(dim2, origin, w, d, facing, w - 1, Math.floor(d / 2), y0 + 4, "minecraft:lantern");
    yield;
    fillLocal(dim2, origin, w, d, facing, 0, 0, 2, 2, y0 + 1, y0 + h, "minecraft:cobblestone");
    fillLocal(dim2, origin, w, d, facing, 1, 1, 1, 1, y0 + 1, y0 + h - 1, "minecraft:air");
    for (let i = 1; i < h - 1; i++) setLocal(dim2, origin, w, d, facing, 1, 1, y0 + i, "minecraft:ladder");
    fillLocal(dim2, origin, w, d, facing, 0, 0, 2, 2, y0 + h + 1, y0 + h + 1, "minecraft:cobblestone_wall");
    setLocal(dim2, origin, w, d, facing, 1, 1, y0 + h + 2, "minecraft:lantern");
    yield;
    setLocal(dim2, origin, w, d, facing, 3, 0, y0 + 1, "minecraft:oak_planks");
    setLocal(dim2, origin, w, d, facing, 3, 0, y0 + 2, "minecraft:oak_sign");
    yield;
  }
});
registerBuilding({
  id: "herdeiro_mercado",
  w: 5,
  d: 3,
  h: 3,
  build: function* (dim2, origin, facing) {
    const w = 5, d = 3;
    const y0 = origin.y;
    for (const [lx, lz] of [
      [0, 0],
      [w - 1, 0],
      [0, d - 1],
      [w - 1, d - 1]
    ])
      fillLocal(dim2, origin, w, d, facing, lx, lz, lx, lz, y0 + 1, y0 + 3, "minecraft:oak_fence");
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 4, y0 + 4, "minecraft:spruce_stairs");
    setLocal(dim2, origin, w, d, facing, 1, 1, y0 + 1, "minecraft:barrel");
    setLocal(dim2, origin, w, d, facing, 3, 1, y0 + 1, "minecraft:barrel");
    setLocal(dim2, origin, w, d, facing, 2, 1, y0 + 1, "minecraft:crafting_table");
    setLocal(dim2, origin, w, d, facing, 2, 1, y0 + 3, "minecraft:lantern");
    yield;
  }
});
function* feericoCogumeloShell(dim2, origin, w, d, facing, capH, r) {
  const y0 = origin.y;
  fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, "minecraft:mycelium");
  yield;
  const cap = r.chance(0.5) ? "minecraft:red_mushroom_block" : "minecraft:brown_mushroom_block";
  fillLocal(dim2, origin, w, d, facing, 2, 2, w - 3, d - 3, y0 + 1, y0 + capH - 2, "minecraft:mushroom_stem");
  fillLocal(dim2, origin, w, d, facing, 3, 3, w - 4, d - 4, y0 + 1, y0 + capH - 2, "minecraft:air");
  yield;
  fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + capH - 1, y0 + capH + 1, cap);
  fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + capH - 1, y0 + capH, "minecraft:air");
  yield;
  const midX = Math.floor(w / 2);
  setLocal(dim2, origin, w, d, facing, midX, 0, y0 + 1, "minecraft:air");
  setLocal(dim2, origin, w, d, facing, midX, 0, y0 + 2, "minecraft:shroomlight");
  fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, y0, y0, "minecraft:moss_carpet");
  yield;
}
function registerFeericoCabana(id, role) {
  registerBuilding({
    id,
    w: 7,
    d: 7,
    h: 6,
    build: function* (dim2, origin, facing) {
      const w = 7, d = 7;
      const r = rng(hashStr(`${origin.x},${origin.z}:${id}`));
      yield* feericoCogumeloShell(dim2, origin, w, d, facing, 5, r);
      setLocal(dim2, origin, w, d, facing, 2, 4, origin.y + 1, "minecraft:shroomlight");
      if (role === "mestre") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:lectern");
        setLocal(dim2, origin, w, d, facing, 4, 5, origin.y + 1, "minecraft:bookshelf");
        setLocal(dim2, origin, w, d, facing, 2, 5, origin.y + 1, "minecraft:white_bed");
        setLocal(dim2, origin, w, d, facing, 2, 4, origin.y + 1, "minecraft:white_bed");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:glow_berries", 6],
          ["fendas:pergaminho", 1]
        ], r);
      } else if (role === "missoes") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:loom");
        setLocal(dim2, origin, w, d, facing, 2, 5, origin.y + 1, "minecraft:pink_bed");
        setLocal(dim2, origin, w, d, facing, 2, 4, origin.y + 1, "minecraft:pink_bed");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:string", 6],
          ["fendas:pena_celeste", 3]
        ], r);
      } else if (role === "guarda") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:lime_bed");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:arrow", 8],
          ["minecraft:sweet_berries", 4]
        ], r);
      } else {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:green_bed");
        setLocal(dim2, origin, w, d, facing, 4, 5, origin.y + 1, "minecraft:green_bed");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:glow_berries", 4],
          ["minecraft:moss_block", 4]
        ], r);
      }
      yield;
    }
  });
}
registerFeericoCabana("feerico_cabana_mestre", "mestre");
registerFeericoCabana("feerico_cabana_missoes", "missoes");
registerFeericoCabana("feerico_cabana_morador", "morador");
registerFeericoCabana("feerico_cabana_guarda", "guarda");
registerBuilding({
  id: "feerico_trono",
  w: 11,
  d: 11,
  h: 8,
  build: function* (dim2, origin, facing) {
    const w = 11, d = 11;
    const r = rng(hashStr(`${origin.x},${origin.z}:trono`));
    yield* feericoCogumeloShell(dim2, origin, w, d, facing, 7, r);
    const cx = Math.floor(w / 2), cz = Math.floor(d / 2);
    setLocal(dim2, origin, w, d, facing, cx, cz, origin.y + 1, "minecraft:barrel");
    setLocal(dim2, origin, w, d, facing, cx - 1, cz, origin.y + 1, "minecraft:moss_carpet");
    setLocal(dim2, origin, w, d, facing, cx + 1, cz, origin.y + 1, "minecraft:moss_carpet");
    setLocal(dim2, origin, w, d, facing, cx, cz, origin.y + 2, "minecraft:lectern");
    setLocal(dim2, origin, w, d, facing, cx + 2, cz, origin.y + 1, "minecraft:chest");
    placeChest3(dim2, { x: origin.x + rotXZ(cx + 2, cz, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(cx + 2, cz, w, d, facing).z }, [
      ["fendas:pena_celeste", 6],
      ["minecraft:glow_berries", 8],
      ["minecraft:emerald", 2]
    ], r);
    yield;
    const topY = origin.y + 8;
    for (let i = 0; i < 16; i++) {
      const a = i / 16 * Math.PI * 2;
      const lx = Math.round(cx + Math.cos(a) * (w / 2 - 1));
      const lz = Math.round(cz + Math.sin(a) * (d / 2 - 1));
      setLocal(dim2, origin, w, d, facing, lx, lz, topY, i % 2 === 0 ? "minecraft:shroomlight" : "minecraft:sea_pickle");
      if (i % 6 === 0) yield;
    }
    yield;
  }
});
registerBuilding({
  id: "feerico_jardim",
  w: 7,
  d: 7,
  h: 1,
  build: function* (dim2, origin, facing) {
    const w = 7, d = 7;
    const y0 = origin.y;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, "minecraft:moss_block");
    yield;
    fillLocal(dim2, origin, w, d, facing, 2, 2, w - 3, d - 3, y0, y0, "minecraft:water");
    setLocal(dim2, origin, w, d, facing, 3, 3, y0 + 1, "minecraft:lily_pad");
    setLocal(dim2, origin, w, d, facing, 2, 3, y0 + 1, "minecraft:pointed_dripstone");
    setLocal(dim2, origin, w, d, facing, 4, 2, y0 + 1, "minecraft:pointed_dripstone");
    const r = rng(hashStr(`${origin.x},${origin.z}:jardim`));
    const flowers = ["minecraft:allium", "minecraft:cornflower", "minecraft:pink_petals", "minecraft:azure_bluet"];
    for (let i = 0; i < 10; i++) {
      setLocal(dim2, origin, w, d, facing, r.int(0, w - 1), r.int(0, d - 1), y0 + 1, r.pick(flowers));
      if (i % 4 === 0) yield;
    }
    setLocal(dim2, origin, w, d, facing, 0, 0, y0 + 1, "minecraft:flowering_azalea_leaves");
    setLocal(dim2, origin, w, d, facing, w - 1, d - 1, y0 + 1, "minecraft:flowering_azalea_leaves");
    yield;
  }
});
registerBuilding({
  id: "feerico_guardposto",
  w: 5,
  d: 5,
  h: 4,
  build: function* (dim2, origin, facing) {
    const w = 5, d = 5;
    const r = rng(hashStr(`${origin.x},${origin.z}:guardposto`));
    yield* feericoCogumeloShell(dim2, origin, w, d, facing, 4, r);
    setLocal(dim2, origin, w, d, facing, 2, 3, origin.y + 1, "minecraft:shroomlight");
    yield;
  }
});
var SHA_WALL = "minecraft:polished_blackstone";
var SHA_WALL2 = "minecraft:blackstone";
var SHA_FLOOR = "minecraft:cracked_deepslate_bricks";
var SHA_ROOF = "minecraft:polished_blackstone_brick_slab";
var SHA_WINDOW = "minecraft:tinted_glass";
var SHA_LIGHT = "minecraft:soul_lantern";
function* shadarShell(dim2, origin, w, d, facing, h) {
  fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y, origin.y, SHA_FLOOR);
  yield;
  fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y + 1, origin.y + h, SHA_WALL);
  fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, origin.y + 1, origin.y + h - 1, "minecraft:air");
  yield;
  fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y + h + 1, origin.y + h + 1, SHA_ROOF);
  yield;
  const midX = Math.floor(w / 2);
  setLocal(dim2, origin, w, d, facing, midX, 0, origin.y + 1, "minecraft:air");
  setLocal(dim2, origin, w, d, facing, midX, 0, origin.y + 2, "minecraft:air");
  setLocal(dim2, origin, w, d, facing, midX, d - 2, origin.y + 2, SHA_LIGHT);
  setLocal(dim2, origin, w, d, facing, 1, Math.floor(d / 2), origin.y + 2, SHA_WINDOW);
  setLocal(dim2, origin, w, d, facing, w - 2, Math.floor(d / 2), origin.y + 2, SHA_WINDOW);
  yield;
}
function registerShadarCasa(id, variant) {
  registerBuilding({
    id,
    w: 7,
    d: 7,
    h: 4,
    build: function* (dim2, origin, facing) {
      const w = 7, d = 7, h = 4;
      const r = rng(hashStr(`${origin.x},${origin.z}:${id}`));
      yield* shadarShell(dim2, origin, w, d, facing, h);
      setLocal(dim2, origin, w, d, facing, 2, 4, origin.y + 1, "minecraft:black_bed");
      setLocal(dim2, origin, w, d, facing, 2, 5, origin.y + 1, "minecraft:black_bed");
      if (variant === "mestre") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:cartography_table");
        setLocal(dim2, origin, w, d, facing, 4, 5, origin.y + 1, "minecraft:chain");
        setLocal(dim2, origin, w, d, facing, 5, 5, origin.y + 1, "minecraft:bookshelf");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:amethyst_shard", 4],
          ["fendas:pergaminho", 1]
        ], r);
      } else if (variant === "guarda") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:cobbled_deepslate_wall");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:arrow", 10],
          ["minecraft:iron_ingot", 3]
        ], r);
      } else {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, variant === "morador1" ? "minecraft:cauldron" : "minecraft:loom");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:string", 4],
          ["minecraft:chain", 3]
        ], r);
      }
      yield;
    }
  });
}
registerShadarCasa("shadar_casa_mestre", "mestre");
registerShadarCasa("shadar_casa_guarda", "guarda");
registerShadarCasa("shadar_casa_morador1", "morador1");
registerShadarCasa("shadar_casa_morador2", "morador2");
registerBuilding({
  id: "shadar_torre_veu",
  w: 7,
  d: 7,
  h: 13,
  build: function* (dim2, origin, facing) {
    const w = 7, d = 7, h = 13;
    const y0 = origin.y;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, SHA_FLOOR);
    yield;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 1, y0 + h, SHA_WALL2);
    fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 1, y0 + h - 1, "minecraft:air");
    yield;
    const midX = Math.floor(w / 2);
    setLocal(dim2, origin, w, d, facing, midX, 0, y0 + 1, "minecraft:air");
    setLocal(dim2, origin, w, d, facing, midX, 0, y0 + 2, "minecraft:air");
    for (let i = 1; i <= h - 2; i++) setLocal(dim2, origin, w, d, facing, 1, 1, y0 + i, "minecraft:ladder");
    setLocal(dim2, origin, w, d, facing, midX, d - 2, y0 + 2, SHA_LIGHT);
    setLocal(dim2, origin, w, d, facing, 1, 3, y0 + 3, SHA_WINDOW);
    setLocal(dim2, origin, w, d, facing, w - 2, 3, y0 + 3, SHA_WINDOW);
    yield;
    for (const [lx, lz] of [[0, 3], [w - 1, 3], [3, 0], [3, d - 1]]) {
      for (let dy = 2; dy <= h - 2; dy += 3) setLocal(dim2, origin, w, d, facing, lx, lz, y0 + dy, "minecraft:chain");
    }
    yield;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + h + 1, y0 + h + 1, "minecraft:polished_blackstone_bricks");
    setLocal(dim2, origin, w, d, facing, midX, Math.floor(d / 2), y0 + h + 2, "minecraft:crying_obsidian");
    setLocal(dim2, origin, w, d, facing, midX, Math.floor(d / 2), y0 + h + 3, SHA_LIGHT);
    setLocal(dim2, origin, w, d, facing, midX, Math.floor(d / 2), y0 + h + 4, SHA_LIGHT);
    const r = rng(hashStr(`${origin.x},${origin.z}:torre_veu`));
    setLocal(dim2, origin, w, d, facing, midX, 4, y0 + 1, "minecraft:lectern");
    setLocal(dim2, origin, w, d, facing, midX - 1, 4, y0 + 1, "minecraft:chest");
    placeChest3(dim2, { x: origin.x + rotXZ(midX - 1, 4, w, d, facing).x, y: y0 + 1, z: origin.z + rotXZ(midX - 1, 4, w, d, facing).z }, [
      ["minecraft:ender_pearl", 2],
      ["minecraft:echo_shard", 1],
      ["fendas:pergaminho", 1]
    ], r);
    yield;
  }
});
registerBuilding({
  id: "shadar_mercado",
  w: 7,
  d: 5,
  h: 4,
  build: function* (dim2, origin, facing) {
    const w = 7, d = 5;
    const y0 = origin.y;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, SHA_FLOOR);
    yield;
    for (const [lx, lz] of [[0, 0], [w - 1, 0], [0, d - 1], [w - 1, d - 1]])
      fillLocal(dim2, origin, w, d, facing, lx, lz, lx, lz, y0 + 1, y0 + 3, "minecraft:polished_blackstone_bricks");
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 4, y0 + 4, SHA_ROOF);
    setLocal(dim2, origin, w, d, facing, 1, 1, y0 + 1, "minecraft:barrel");
    setLocal(dim2, origin, w, d, facing, 5, 1, y0 + 1, "minecraft:barrel");
    setLocal(dim2, origin, w, d, facing, 3, 1, y0 + 1, "minecraft:budding_amethyst");
    setLocal(dim2, origin, w, d, facing, 3, 2, y0 + 1, "minecraft:amethyst_cluster");
    setLocal(dim2, origin, w, d, facing, 2, 2, y0 + 2, SHA_LIGHT);
    setLocal(dim2, origin, w, d, facing, 4, 2, y0 + 2, SHA_LIGHT);
    setLocal(dim2, origin, w, d, facing, 3, 3, y0 + 2, "minecraft:amethyst_block");
    yield;
  }
});
registerBuilding({
  id: "shadar_posto_missoes",
  w: 5,
  d: 3,
  h: 4,
  build: function* (dim2, origin, facing) {
    const w = 5, d = 3;
    const y0 = origin.y;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, SHA_FLOOR);
    for (const [lx, lz] of [[0, 0], [w - 1, 0]]) fillLocal(dim2, origin, w, d, facing, lx, lz, lx, lz, y0 + 1, y0 + 3, SHA_WALL2);
    setLocal(dim2, origin, w, d, facing, 2, 0, y0 + 1, "minecraft:oak_sign");
    setLocal(dim2, origin, w, d, facing, 2, 1, y0 + 3, "minecraft:chain");
    setLocal(dim2, origin, w, d, facing, 2, 1, y0 + 2, "minecraft:chain");
    setLocal(dim2, origin, w, d, facing, 2, 1, y0 + 1, SHA_LIGHT);
    yield;
  }
});
registerBuilding({
  id: "shadar_gruta",
  w: 7,
  d: 5,
  h: 4,
  build: function* (dim2, origin, facing) {
    const w = 7, d = 5;
    const y0 = origin.y;
    const r = rng(hashStr(`${origin.x},${origin.z}:gruta`));
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, "minecraft:deepslate");
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 1, y0 + 3, "minecraft:deepslate_bricks");
    fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 1, y0 + 3, "minecraft:air");
    for (let i = 0; i < 8; i++) {
      setLocal(dim2, origin, w, d, facing, r.int(1, w - 2), r.int(1, d - 2), y0 + r.int(1, 2), r.chance(0.5) ? "minecraft:amethyst_cluster" : "minecraft:budding_amethyst");
    }
    setLocal(dim2, origin, w, d, facing, Math.floor(w / 2), 0, y0 + 1, "minecraft:air");
    yield;
  }
});
function* shadarDecorate(dim2, center, siteId) {
  const groundY = Math.round(center.y) - 1;
  const r = rng(hashStr(siteId + ":decor"));
  yield* ring2(dim2, center, groundY + 1, 32, 2, SHA_WALL2, 0, 0);
  yield;
  for (let a = 0; a < 360; a += 60) {
    const rad = a * Math.PI / 180;
    const x = Math.round(center.x + Math.cos(rad) * 32);
    const z = Math.round(center.z + Math.sin(rad) * 32);
    trySet(dim2, { x, y: groundY + 2, z }, "minecraft:chain");
  }
  yield;
  trySet(dim2, { x: Math.round(center.x) + 4, y: groundY + 1, z: Math.round(center.z) + 2 }, "minecraft:crying_obsidian");
  for (let i = 0; i < 5; i++) {
    const x = Math.round(center.x) + r.int(-25, 25);
    const z = Math.round(center.z) + r.int(-25, 25);
    trySet(dim2, { x, y: groundY + 1, z }, "minecraft:polished_blackstone_wall");
  }
  yield;
}
var MUD_WALL = "minecraft:bamboo_planks";
var MUD_POST = "minecraft:mangrove_roots";
var MUD_ROOF = "minecraft:brown_wool";
var MUD_FLOOR = "minecraft:mud";
function* mudapeleTenda(dim2, origin, w, d, facing, h, r) {
  fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y, origin.y, r.chance(0.5) ? MUD_FLOOR : "minecraft:coarse_dirt");
  yield;
  for (const [lx, lz] of [[0, 0], [w - 1, 0], [0, d - 1], [w - 1, d - 1]]) fillLocal(dim2, origin, w, d, facing, lx, lz, lx, lz, origin.y + 1, origin.y + h, MUD_POST);
  fillLocal(dim2, origin, w, d, facing, 1, 0, w - 2, d - 1, origin.y + 1, origin.y + h - 1, MUD_WALL);
  fillLocal(dim2, origin, w, d, facing, 0, 1, w - 1, d - 2, origin.y + 1, origin.y + h - 1, MUD_WALL);
  fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, origin.y + 1, origin.y + h - 1, "minecraft:air");
  yield;
  for (let lx = 0; lx < w; lx++)
    for (let lz = 0; lz < d; lz++) {
      const edge = lx === 0 || lx === w - 1 || lz === 0 || lz === d - 1;
      setLocal(dim2, origin, w, d, facing, lx, lz, origin.y + h + (edge ? 0 : r.chance(0.5) ? 1 : 0), MUD_ROOF);
    }
  yield;
  const midX = Math.floor(w / 2);
  setLocal(dim2, origin, w, d, facing, midX, 0, origin.y + 1, "minecraft:air");
  setLocal(dim2, origin, w, d, facing, midX, 0, origin.y + 2, "minecraft:air");
  trySet(dim2, { x: origin.x + rotXZ(midX, -1, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(midX, -1, w, d, facing).z }, "minecraft:campfire");
  setLocal(dim2, origin, w, d, facing, 1, d - 2, origin.y + 1, "minecraft:lantern");
  yield;
}
function registerMudapeleTenda(id, variant) {
  registerBuilding({
    id,
    w: 7,
    d: 7,
    h: 4,
    build: function* (dim2, origin, facing) {
      const w = 7, d = 7, h = 4;
      const r = rng(hashStr(`${origin.x},${origin.z}:${id}`));
      yield* mudapeleTenda(dim2, origin, w, d, facing, h, r);
      if (variant === "mercador") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:barrel");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:leather", 6],
          ["minecraft:bone", 8]
        ], r);
      } else if (variant === "mestre") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:bone_block");
        setLocal(dim2, origin, w, d, facing, 4, 5, origin.y + 1, "minecraft:lectern");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:bone_meal", 6],
          ["fendas:pergaminho", 1]
        ], r);
      } else if (variant === "missoes") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:composter");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:feather", 6],
          ["minecraft:nautilus_shell", 1]
        ], r);
      } else if (variant === "guarda") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:bone_block");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:bone", 10],
          ["minecraft:arrow", 8]
        ], r);
      } else {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, variant === "morador1" ? "minecraft:cauldron" : "minecraft:composter");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:leather", 4],
          ["minecraft:sweet_berries", 6]
        ], r);
      }
      yield;
    }
  });
}
registerMudapeleTenda("mudapele_tenda_mercador", "mercador");
registerMudapeleTenda("mudapele_tenda_mestre", "mestre");
registerMudapeleTenda("mudapele_tenda_missoes", "missoes");
registerMudapeleTenda("mudapele_tenda_guarda", "guarda");
registerMudapeleTenda("mudapele_tenda_morador1", "morador1");
registerMudapeleTenda("mudapele_tenda_morador2", "morador2");
registerBuilding({
  id: "mudapele_totem",
  w: 5,
  d: 5,
  h: 10,
  build: function* (dim2, origin, facing) {
    const w = 5, d = 5, h = 10;
    const r = rng(hashStr(`${origin.x},${origin.z}:totem`));
    const cx = 2, cz = 2;
    fillLocal(dim2, origin, w, d, facing, cx, cz, cx, cz, origin.y, origin.y + h, r.chance(0.5) ? "minecraft:bone_block" : "minecraft:jungle_log");
    yield;
    const theme = r.pick(["raposa", "lobo", "urso", "corvo"]);
    if (theme === "corvo") {
      for (const [dx, dz] of [[-1, 0], [1, 0], [0, -1], [0, 1]]) setLocal(dim2, origin, w, d, facing, cx + dx, cz + dz, origin.y + h, "minecraft:feather");
      setLocal(dim2, origin, w, d, facing, cx, cz, origin.y + h + 1, "minecraft:bone_block");
    } else if (theme === "urso") {
      for (const [dx, dz] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) setLocal(dim2, origin, w, d, facing, cx + dx, cz + dz, origin.y + h, "minecraft:bone_block");
    } else {
      setLocal(dim2, origin, w, d, facing, cx - 1, cz, origin.y + h, "minecraft:bone_block");
      setLocal(dim2, origin, w, d, facing, cx + 1, cz, origin.y + h, "minecraft:bone_block");
    }
    yield;
    for (let i = 0; i < 6; i++) {
      const a = i / 6 * Math.PI * 2;
      const x = cx + Math.round(Math.cos(a) * 2);
      const z = cz + Math.round(Math.sin(a) * 2);
      if (x >= 0 && x < w && z >= 0 && z < d) setLocal(dim2, origin, w, d, facing, x, z, origin.y + 3, r.chance(0.5) ? "minecraft:white_wool" : "minecraft:brown_wool");
    }
    trySet(dim2, { x: origin.x + rotXZ(cx, -1, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(cx, -1, w, d, facing).z }, "minecraft:campfire");
    yield;
  }
});
registerBuilding({
  id: "mudapele_curtume",
  w: 5,
  d: 5,
  h: 3,
  build: function* (dim2, origin, facing) {
    const w = 5, d = 5;
    const y0 = origin.y;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, MUD_FLOOR);
    setLocal(dim2, origin, w, d, facing, 1, 1, y0 + 1, "minecraft:composter");
    setLocal(dim2, origin, w, d, facing, 3, 1, y0 + 1, "minecraft:cauldron");
    setLocal(dim2, origin, w, d, facing, 2, 2, y0 + 1, "minecraft:cauldron");
    trySet(dim2, { x: origin.x + rotXZ(2, -1, w, d, facing).x, y: y0 + 1, z: origin.z + rotXZ(2, -1, w, d, facing).z }, "minecraft:campfire");
    yield;
  }
});
function* mudapeleDecorate(dim2, center, siteId) {
  const groundY = Math.round(center.y) - 1;
  const r = rng(hashStr(siteId + ":decor"));
  for (let i = 0; i < 10; i++) {
    const a = r.next() * Math.PI * 2;
    const rad = 10 + r.next() * 20;
    const x = Math.round(center.x + Math.cos(a) * rad);
    const z = Math.round(center.z + Math.sin(a) * rad);
    trySet(dim2, { x, y: groundY + 1, z }, r.chance(0.3) ? "minecraft:campfire" : r.chance(0.5) ? "minecraft:bone" : "minecraft:hanging_roots");
    if (i % 4 === 0) yield;
  }
  for (let i = 0; i < 8; i++) {
    const a = r.next() * Math.PI * 2;
    const rad = 14 + r.next() * 16;
    const x = Math.round(center.x + Math.cos(a) * rad);
    const z = Math.round(center.z + Math.sin(a) * rad);
    trySet(dim2, { x, y: groundY + 2, z }, "minecraft:hanging_roots");
    trySet(dim2, { x, y: groundY, z }, "minecraft:moss_block");
  }
  yield;
}
var VEN_WALL = "minecraft:calcite";
var VEN_WALL2 = "minecraft:tuff_bricks";
var VEN_FLOOR = "minecraft:quartz_bricks";
var VEN_WINDOW = "minecraft:glass";
var VEN_LIGHT = "minecraft:sea_lantern";
function* ventanoShell(dim2, origin, w, d, facing, h) {
  fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y, origin.y, VEN_FLOOR);
  yield;
  fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y + 1, origin.y + h, VEN_WALL);
  fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, origin.y + 1, origin.y + h - 1, "minecraft:air");
  yield;
  fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y + h + 1, origin.y + h + 1, "minecraft:tuff_slab");
  yield;
  const midX = Math.floor(w / 2);
  setLocal(dim2, origin, w, d, facing, midX, 0, origin.y + 1, "minecraft:air");
  setLocal(dim2, origin, w, d, facing, midX, 0, origin.y + 2, "minecraft:air");
  setLocal(dim2, origin, w, d, facing, midX, d - 2, origin.y + 2, VEN_LIGHT);
  setLocal(dim2, origin, w, d, facing, 1, Math.floor(d / 2), origin.y + 2, VEN_WINDOW);
  setLocal(dim2, origin, w, d, facing, w - 2, Math.floor(d / 2), origin.y + 2, VEN_WINDOW);
  yield;
}
function registerVentanoPosto(id, variant) {
  registerBuilding({
    id,
    w: 7,
    d: 7,
    h: 4,
    build: function* (dim2, origin, facing) {
      const w = 7, d = 7, h = 4;
      const r = rng(hashStr(`${origin.x},${origin.z}:${id}`));
      yield* ventanoShell(dim2, origin, w, d, facing, h);
      setLocal(dim2, origin, w, d, facing, 2, 4, origin.y + 1, "minecraft:white_bed");
      setLocal(dim2, origin, w, d, facing, 2, 5, origin.y + 1, "minecraft:white_bed");
      if (variant === "mercador") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:copper_block");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:feather", 8],
          ["minecraft:wind_charge", 2]
        ], r);
      } else if (variant === "mestre") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:lectern");
        setLocal(dim2, origin, w, d, facing, 4, 5, origin.y + 1, "minecraft:bookshelf");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:wind_charge", 4],
          ["fendas:pergaminho", 1]
        ], r);
      } else if (variant === "missoes") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:bell");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:copper_ingot", 4],
          ["minecraft:feather", 4]
        ], r);
      } else if (variant === "guarda") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:lightning_rod");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:arrow", 10],
          ["minecraft:wind_charge", 2]
        ], r);
      } else {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:loom");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:feather", 10]
        ], r);
      }
      yield;
    }
  });
}
registerVentanoPosto("ventano_posto_mercador", "mercador");
registerVentanoPosto("ventano_posto_mestre", "mestre");
registerVentanoPosto("ventano_posto_missoes", "missoes");
registerVentanoPosto("ventano_posto_guarda", "guarda");
registerVentanoPosto("ventano_posto_morador1", "morador1");
registerVentanoPosto("ventano_posto_morador2", "morador2");
registerBuilding({
  id: "ventano_observatorio",
  w: 7,
  d: 7,
  h: 14,
  build: function* (dim2, origin, facing) {
    const w = 7, d = 7, h = 14;
    const y0 = origin.y;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, VEN_FLOOR);
    yield;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 1, y0 + h, VEN_WALL2);
    fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 1, y0 + h - 1, "minecraft:air");
    yield;
    const midX = Math.floor(w / 2);
    setLocal(dim2, origin, w, d, facing, midX, 0, y0 + 1, "minecraft:air");
    setLocal(dim2, origin, w, d, facing, midX, 0, y0 + 2, "minecraft:air");
    for (let i = 1; i <= h - 2; i++) setLocal(dim2, origin, w, d, facing, 1, 1, y0 + i, "minecraft:ladder");
    setLocal(dim2, origin, w, d, facing, midX, d - 2, y0 + 2, VEN_LIGHT);
    setLocal(dim2, origin, w, d, facing, 1, 3, y0 + 4, VEN_WINDOW);
    setLocal(dim2, origin, w, d, facing, w - 2, 3, y0 + 4, VEN_WINDOW);
    yield;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + h + 1, y0 + h + 1, "minecraft:white_concrete");
    for (let i = 0; i < 8; i++) {
      const a = i / 8 * Math.PI * 2;
      const lx = Math.round(midX + Math.cos(a) * 2.5);
      const lz = Math.round(midX + Math.sin(a) * 2.5);
      if (lx >= 0 && lx < w && lz >= 0 && lz < d) setLocal(dim2, origin, w, d, facing, lx, lz, y0 + h + 2, i % 2 === 0 ? "minecraft:lightning_rod" : "minecraft:copper_block");
    }
    setLocal(dim2, origin, w, d, facing, midX, midX, y0 + h + 2, "minecraft:lightning_rod");
    setLocal(dim2, origin, w, d, facing, midX, midX, y0 + h + 3, "minecraft:end_rod");
    const r = rng(hashStr(`${origin.x},${origin.z}:observatorio`));
    setLocal(dim2, origin, w, d, facing, midX, 4, y0 + 1, "minecraft:lectern");
    setLocal(dim2, origin, w, d, facing, midX - 1, 4, y0 + 1, "minecraft:chest");
    placeChest3(dim2, { x: origin.x + rotXZ(midX - 1, 4, w, d, facing).x, y: y0 + 1, z: origin.z + rotXZ(midX - 1, 4, w, d, facing).z }, [
      ["minecraft:wind_charge", 4],
      ["fendas:cristal_brisa", 2],
      ["fendas:pergaminho", 1]
    ], r);
    yield;
  }
});
function* ventanoDecorate(dim2, center, siteId) {
  const groundY = Math.round(center.y) - 1;
  const r = rng(hashStr(siteId + ":decor"));
  for (let a = 0; a < 360; a += 40) {
    const rad = a * Math.PI / 180;
    const x = Math.round(center.x + Math.cos(rad) * 34);
    const z = Math.round(center.z + Math.sin(rad) * 34);
    trySet(dim2, { x, y: groundY + 1, z }, "minecraft:white_concrete");
    trySet(dim2, { x, y: groundY + 2, z }, "minecraft:bell");
  }
  yield;
  for (let i = 0; i < 4; i++) {
    const a = r.next() * Math.PI * 2;
    const rad1 = 12, rad2 = 26;
    const steps = 10;
    for (let s = 0; s <= steps; s++) {
      const rr = rad1 + (rad2 - rad1) * s / steps;
      const x = Math.round(center.x + Math.cos(a) * rr);
      const z = Math.round(center.z + Math.sin(a) * rr);
      const y = groundY + 5 + Math.round(2 * Math.sin(s / steps * Math.PI));
      trySet(dim2, { x, y, z }, "minecraft:scaffolding");
      if (s % 2 === 0) trySet(dim2, { x, y: y + 1, z }, "minecraft:chain");
    }
  }
  yield;
}
var FORJ_COPPER_STAGES = ["minecraft:copper_block", "minecraft:exposed_copper", "minecraft:weathered_copper", "minecraft:oxidized_copper"];
var FORJ_FLOOR = "minecraft:cobbled_deepslate";
var FORJ_WINDOW = "minecraft:iron_bars";
var FORJ_LIGHT = "minecraft:lantern";
function* forjadoShell(dim2, origin, w, d, facing, h, stage) {
  const wallId = FORJ_COPPER_STAGES[stage % FORJ_COPPER_STAGES.length];
  fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y, origin.y, FORJ_FLOOR);
  yield;
  fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y + 1, origin.y + h, wallId);
  fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, origin.y + 1, origin.y + h - 1, "minecraft:air");
  yield;
  fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, origin.y + h + 1, origin.y + h + 1, "minecraft:cobbled_deepslate_slab");
  yield;
  const midX = Math.floor(w / 2);
  setLocal(dim2, origin, w, d, facing, midX, 0, origin.y + 1, "minecraft:air");
  setLocal(dim2, origin, w, d, facing, midX, 0, origin.y + 2, "minecraft:air");
  setLocal(dim2, origin, w, d, facing, midX, d - 2, origin.y + 2, FORJ_LIGHT);
  setLocal(dim2, origin, w, d, facing, 1, Math.floor(d / 2), origin.y + 2, FORJ_WINDOW);
  setLocal(dim2, origin, w, d, facing, w - 2, Math.floor(d / 2), origin.y + 2, FORJ_WINDOW);
  setLocal(dim2, origin, w, d, facing, midX - 1, 0, origin.y + 1, FORJ_COPPER_STAGES[(stage + 1) % 4]);
  setLocal(dim2, origin, w, d, facing, midX + 1, 0, origin.y + 1, FORJ_COPPER_STAGES[(stage + 1) % 4]);
  yield;
}
function registerForjadoOficina(id, variant, stage) {
  registerBuilding({
    id,
    w: 7,
    d: 7,
    h: 4,
    build: function* (dim2, origin, facing) {
      const w = 7, d = 7, h = 4;
      const r = rng(hashStr(`${origin.x},${origin.z}:${id}`));
      yield* forjadoShell(dim2, origin, w, d, facing, h, stage);
      if (variant === "mercador") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:smithing_table");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:copper_ingot", 8],
          ["minecraft:iron_ingot", 4]
        ], r);
      } else if (variant === "mestre") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:lectern");
        setLocal(dim2, origin, w, d, facing, 4, 5, origin.y + 1, "minecraft:bookshelf");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:coal_block", 2],
          ["fendas:pergaminho", 1]
        ], r);
      } else if (variant === "missoes") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:cartography_table");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:copper_ingot", 6],
          ["minecraft:raw_copper", 6]
        ], r);
      } else if (variant === "guarda") {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:anvil");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:arrow", 10],
          ["minecraft:iron_ingot", 4]
        ], r);
      } else {
        setLocal(dim2, origin, w, d, facing, 4, 4, origin.y + 1, "minecraft:furnace");
        setLocal(dim2, origin, w, d, facing, 5, 4, origin.y + 1, "minecraft:chest");
        placeChest3(dim2, { x: origin.x + rotXZ(5, 4, w, d, facing).x, y: origin.y + 1, z: origin.z + rotXZ(5, 4, w, d, facing).z }, [
          ["minecraft:raw_copper", 8],
          ["minecraft:coal", 4]
        ], r);
      }
      yield;
    }
  });
}
registerForjadoOficina("forjado_oficina_mercador", "mercador", 0);
registerForjadoOficina("forjado_oficina_mestre", "mestre", 1);
registerForjadoOficina("forjado_oficina_missoes", "missoes", 2);
registerForjadoOficina("forjado_oficina_guarda", "guarda", 3);
registerForjadoOficina("forjado_oficina_morador1", "morador1", 1);
registerForjadoOficina("forjado_oficina_morador2", "morador2", 2);
registerBuilding({
  id: "forjado_coracao",
  w: 9,
  d: 9,
  h: 6,
  build: function* (dim2, origin, facing) {
    const w = 9, d = 9, h = 6;
    const y0 = origin.y;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0, y0, FORJ_FLOOR);
    yield;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + 1, y0 + h, "minecraft:copper_block");
    fillLocal(dim2, origin, w, d, facing, 1, 1, w - 2, d - 2, y0 + 1, y0 + h - 1, "minecraft:air");
    yield;
    fillLocal(dim2, origin, w, d, facing, 0, 0, w - 1, d - 1, y0 + h + 1, y0 + h + 1, "minecraft:oxidized_cut_copper_slab");
    yield;
    const midX = Math.floor(w / 2);
    setLocal(dim2, origin, w, d, facing, midX, 0, y0 + 1, "minecraft:air");
    setLocal(dim2, origin, w, d, facing, midX, 0, y0 + 2, "minecraft:air");
    setLocal(dim2, origin, w, d, facing, midX, midX, y0 + 1, "minecraft:blast_furnace");
    setLocal(dim2, origin, w, d, facing, midX, midX, y0 + 2, FORJ_LIGHT);
    setLocal(dim2, origin, w, d, facing, 1, midX, y0 + 2, FORJ_WINDOW);
    setLocal(dim2, origin, w, d, facing, w - 2, midX, y0 + 2, FORJ_WINDOW);
    yield;
    for (let i = 0; i < 12; i++) {
      const a = i / 12 * Math.PI * 2;
      const lx = Math.round(midX + Math.cos(a) * 3);
      const lz = Math.round(midX + Math.sin(a) * 3);
      if (lx >= 1 && lx < w - 1 && lz >= 1 && lz < d - 1) setLocal(dim2, origin, w, d, facing, lx, lz, y0 + 1, "minecraft:copper_bulb");
    }
    const r = rng(hashStr(`${origin.x},${origin.z}:coracao`));
    setLocal(dim2, origin, w, d, facing, midX + 2, midX, y0 + 1, "minecraft:chest");
    placeChest3(dim2, { x: origin.x + rotXZ(midX + 2, midX, w, d, facing).x, y: y0 + 1, z: origin.z + rotXZ(midX + 2, midX, w, d, facing).z }, [
      ["minecraft:copper_ingot", 10],
      ["minecraft:netherite_scrap", 1],
      ["fendas:pergaminho", 1]
    ], r);
    yield;
  }
});
function* forjadoDecorate(dim2, center, siteId) {
  const groundY = Math.round(center.y) - 1;
  const r = rng(hashStr(siteId + ":decor"));
  for (let ring4 = 0; ring4 < 4; ring4++) {
    yield* ring2(dim2, center, groundY + 1, 14 + ring4 * 6, 2, FORJ_COPPER_STAGES[ring4], -1, 0);
  }
  yield;
  for (let i = 0; i < 8; i++) {
    const a = r.next() * Math.PI * 2;
    const rad = 10 + r.next() * 20;
    const x = Math.round(center.x + Math.cos(a) * rad);
    const z = Math.round(center.z + Math.sin(a) * rad);
    trySet(dim2, { x, y: groundY + 1, z }, r.pick(["minecraft:raw_copper_block", "minecraft:copper_ore", "minecraft:deepslate_copper_ore"]));
    if (i % 4 === 0) yield;
  }
  yield;
}
var RACE_SCHOOL = {
  herdeiro: "tecnica",
  shadar: "encantamento",
  mudapele: "tecnica",
  feerico: "milagre",
  ventano: "feitico",
  forjado: "encantamento"
};
function villages() {
  return worldGet("villages", []);
}
function saveVillages(v) {
  worldSet("villages", v);
}
function registerVillageRecord(plan, center, siteId) {
  const dim2 = world24.getDimension("overworld");
  const race = RACE_BY_ID.get(plan.raceId);
  const r = rng(hashStr(siteId + ":posts"));
  const posts = plan.posts.map((p, i) => {
    const x = Math.round(center.x + p.dx);
    const z = Math.round(center.z + p.dz);
    let y = Math.round(center.y);
    try {
      const top = dim2.getTopmostBlock({ x, z });
      if (top && top.y < 310) y = top.y + 1;
    } catch {
    }
    return { tag: `vila_post:${siteId}:${i}`, role: p.role, pos: { x: x + 0.5, y, z: z + 0.5 }, name: r.pick(race.names), chainId: p.chainId };
  });
  const list2 = villages();
  list2.push({ id: siteId, raceId: plan.raceId, center, posts });
  saveVillages(list2);
  log(`vila gerada: ${siteId} (${race.name}) @ ${Math.round(center.x)},${Math.round(center.y)},${Math.round(center.z)} \u2014 ${posts.length} postos`);
}
function registerVillage(plan) {
  const def2 = {
    id: "vila_" + plan.raceId,
    footprint: plan.footprint ?? 28,
    biomePrefer: plan.biomePrefer,
    build: function* (dim2, center, siteId) {
      const groundY = Math.round(center.y) - 1;
      const cx = Math.round(center.x);
      const cz = Math.round(center.z);
      const rPick = rng(hashStr(siteId + ":layout"));
      const lm = BUILDINGS.get(plan.landmarkBuilding);
      if (lm) {
        const { w: lw, d: ld } = rotDims(lm.w, lm.d, 0);
        const origin = { x: cx - Math.floor(lw / 2), y: groundY, z: cz - Math.floor(ld / 2) };
        yield* lm.build(dim2, origin, 0);
      }
      for (const bp of plan.buildings) {
        const bid = Array.isArray(bp.buildingId) ? rPick.pick(bp.buildingId) : bp.buildingId;
        const b = BUILDINGS.get(bid);
        if (!b) continue;
        const facing = bp.facing === "random" ? rPick.int(0, 3) : bp.facing !== void 0 ? bp.facing : facingTowardCenter(bp.dx, bp.dz);
        const { w: bw, d: bd } = rotDims(b.w, b.d, facing);
        const by = groundY + (bp.dy ?? 0);
        const origin = { x: Math.round(cx + bp.dx - bw / 2), y: by, z: Math.round(cz + bp.dz - bd / 2) };
        if (bp.dy && bp.dy > 0) {
          for (const [cxo, czo] of [[0, 0], [bw - 1, 0], [0, bd - 1], [bw - 1, bd - 1]]) {
            fillBox(dim2, { x: origin.x + cxo, y: groundY, z: origin.z + czo }, { x: origin.x + cxo, y: by - 1, z: origin.z + czo }, "minecraft:scaffolding");
          }
          yield;
        }
        yield* b.build(dim2, origin, facing);
        const doorLocal = rotXZ(Math.floor(b.w / 2), -1, b.w, b.d, facing);
        const door = { x: origin.x + doorLocal.x, y: by, z: origin.z + doorLocal.z };
        if (bp.dy && bp.dy > 0) {
          yield* path(dim2, { x: cx, y: by, z: cz }, door, by, "minecraft:scaffolding");
        } else {
          yield* path(dim2, { x: cx, y: groundY, z: cz }, door, groundY);
        }
      }
      if (plan.decorate) yield* plan.decorate(dim2, center, siteId);
    },
    onDone: (center, siteId) => registerVillageRecord(plan, center, siteId)
  };
  registerStructureType({ ...def2, group: "vila" });
  if (plan.ambient) VILLAGE_AMBIENT.set(plan.raceId, plan.ambient);
}
function* ring2(dim2, center, y, radius, step, id, gapCenterDeg, gapWidthDeg) {
  const n = Math.max(8, Math.round(2 * Math.PI * radius / step));
  let i = 0;
  for (let k = 0; k < n; k++) {
    const a = k / n * 360;
    let diff = Math.abs((a - gapCenterDeg + 540) % 360 - 180);
    if (diff < gapWidthDeg / 2) continue;
    const rad = a * Math.PI / 180;
    const x = Math.round(center.x + Math.cos(rad) * radius);
    const z = Math.round(center.z + Math.sin(rad) * radius);
    trySet(dim2, { x, y, z }, id);
    if (++i % 10 === 0) yield;
  }
}
function* herdeiroDecorate(dim2, center, siteId) {
  const groundY = Math.round(center.y) - 1;
  const r = rng(hashStr(siteId + ":decor"));
  yield* ring2(dim2, center, groundY + 1, 36, 2, "minecraft:oak_fence", 90, 40);
  for (let a = 0; a < 360; a += 45) {
    const rad = a * Math.PI / 180;
    const x = Math.round(center.x + Math.cos(rad) * 36);
    const z = Math.round(center.z + Math.sin(rad) * 36);
    trySet(dim2, { x, y: groundY + 2, z }, "minecraft:lantern");
  }
  yield;
  const fx0 = Math.round(center.x) - 28;
  const fz0 = Math.round(center.z) + 10;
  fillBox(dim2, { x: fx0, y: groundY, z: fz0 }, { x: fx0 + 6, y: groundY, z: fz0 + 4 }, "minecraft:farmland");
  yield;
  for (let x = fx0; x <= fx0 + 6; x++)
    for (let z = fz0; z <= fz0 + 4; z++) trySet(dim2, { x, y: groundY + 1, z }, "minecraft:wheat");
  yield;
  fillBox(dim2, { x: fx0 - 1, y: groundY - 1, z: fz0 - 1 }, { x: fx0 - 1, y: groundY, z: fz0 + 5 }, "minecraft:water");
  yield;
  trySet(dim2, { x: Math.round(center.x) + 3, y: groundY + 1, z: Math.round(center.z) + 3 }, "minecraft:campfire");
  for (let i = 0; i < 4; i++) {
    const a = r.next() * Math.PI * 2;
    const rad2 = 10 + r.next() * 4;
    const x = Math.round(center.x + Math.cos(a) * rad2);
    const z = Math.round(center.z + 14 + Math.sin(a) * rad2);
    trySet(dim2, { x, y: groundY + 1, z }, r.chance(0.5) ? "minecraft:barrel" : "minecraft:hay_block");
  }
  yield;
}
function* feericoDecorate(dim2, center, siteId) {
  const groundY = Math.round(center.y) - 1;
  const r = rng(hashStr(siteId + ":decor"));
  yield* ring2(dim2, center, groundY + 1, 15, 2, "minecraft:mossy_cobblestone", 0, 0);
  yield;
  const tx = Math.round(center.x) + 22;
  const tz = Math.round(center.z) - 6;
  fillBox(dim2, { x: tx, y: groundY + 1, z: tz }, { x: tx, y: groundY + 10, z: tz }, "minecraft:dark_oak_log");
  fillBox(dim2, { x: tx - 3, y: groundY + 8, z: tz - 3 }, { x: tx + 3, y: groundY + 11, z: tz + 3 }, "minecraft:azalea_leaves");
  yield;
  for (const [dx, dz] of [
    [-2, 0],
    [2, 0],
    [0, -2],
    [0, 2]
  ]) {
    trySet(dim2, { x: tx + dx, y: groundY + 7, z: tz + dz }, "minecraft:pale_hanging_moss");
    trySet(dim2, { x: tx + dx, y: groundY + 7, z: tz + dz }, "minecraft:chain");
    trySet(dim2, { x: tx + dx, y: groundY + 6, z: tz + dz }, "minecraft:lantern");
  }
  yield;
  for (let i = 0; i < 10; i++) {
    const x = Math.round(center.x) + r.int(-2, 2);
    const z = Math.round(center.z) + 18 + i * 2;
    trySet(dim2, { x, y: groundY, z }, r.chance(0.5) ? "minecraft:red_mushroom" : "minecraft:brown_mushroom");
    if (i % 3 === 0) trySet(dim2, { x: x + 2, y: groundY + 1, z }, "minecraft:shroomlight");
    if (i % 4 === 0) yield;
  }
  for (let i = 0; i < 6; i++) {
    const a = r.next() * Math.PI * 2;
    const x = Math.round(center.x + Math.cos(a) * 20);
    const z = Math.round(center.z + Math.sin(a) * 20);
    trySet(dim2, { x, y: groundY + 2, z }, "minecraft:glow_lichen");
  }
  yield;
}
var VILLAGE_AMBIENT = /* @__PURE__ */ new Map();
function ambientTick() {
  const dim2 = world24.getDimension("overworld");
  for (const v of villages()) {
    const fn = VILLAGE_AMBIENT.get(v.raceId);
    if (!fn) continue;
    try {
      if (!dim2.isChunkLoaded(v.center)) continue;
      if (playersNearSimple(dim2, v.center, 64).length === 0) continue;
      fn(dim2, v.center);
    } catch {
    }
  }
}
function playersNearSimple(dim2, loc, r) {
  return dim2.getPlayers({ location: loc, maxDistance: r });
}
var ROLE_LABEL = {
  mercador: "Mercador",
  mestre: "Mestre",
  missoes: "Posto de Miss\xF5es",
  morador: "Morador",
  guarda: "Guarda"
};
function npcLabel(raceId, post) {
  const race = RACE_BY_ID.get(raceId);
  return `${race.color}${post.name}\xA7r \xA77\u2014 ${ROLE_LABEL[post.role]}
\xA78${race.plural}`;
}
function ensureNpcs() {
  const dim2 = world24.getDimension("overworld");
  for (const v of villages()) {
    const race = RACE_BY_ID.get(v.raceId);
    if (!race) continue;
    for (const post of v.posts) {
      try {
        if (!dim2.isChunkLoaded(post.pos)) continue;
        const found = dim2.getEntities({ tags: [post.tag] });
        if (found.length > 1) found.slice(1).forEach((e2) => e2.remove());
        let e = found[0];
        if (!e) {
          e = dim2.spawnEntity("fendas:npc", post.pos);
          e.addTag(post.tag);
          e.addTag("fendas_vila");
          e.addTag(`vila:${v.id}`);
          e.addTag(`vila_role:${post.role}`);
          e.triggerEvent(`fendas:set_raca_${race.idx}`);
        }
        if (!e.hasTag("fendas_papel")) {
          const papel = post.role === "mercador" ? 0 : post.role === "mestre" ? 1 : post.role === "missoes" ? 2 : post.role === "guarda" ? 5 : 3 + (hashStr(post.tag) & 1);
          e.triggerEvent(`fendas:set_papel_${papel}`);
          e.addTag("fendas_papel");
        }
        if (!e.hasTag("fendas_fixo")) {
          e.triggerEvent("fendas:fixar");
          e.addTag("fendas_fixo");
          e.teleport(post.pos);
        }
        e.nameTag = npcLabel(v.raceId, post);
        const d = Math.hypot(e.location.x - post.pos.x, e.location.z - post.pos.z);
        if (d > 2.5) e.teleport(post.pos);
      } catch {
      }
    }
  }
}
function give3(p, it) {
  const left = p.getComponent("minecraft:inventory")?.container?.addItem(it);
  if (left) p.dimension.spawnItem(left, p.location);
}
function tryBuyRaceShopItem(p, raceId, itemIndex) {
  const race = RACE_BY_ID.get(raceId);
  const s = race?.shop[itemIndex];
  if (!race || !s) return "\xA7citem inexistente";
  const rep = getData(p).rep[raceId] ?? 0;
  if (s.rep && rep < s.rep) return "\xA7creputa\xE7\xE3o insuficiente";
  if (countItem(p, "fendas:pena_celeste") < s.price) return "\xA7cpenas insuficientes";
  if (!takeItem(p, "fendas:pena_celeste", s.price)) return "\xA7cpenas insuficientes";
  give3(p, new ItemStack16(s.item, s.amount));
  return "ok";
}
async function raceShopMenu(p, raceId) {
  const race = RACE_BY_ID.get(raceId);
  const d = getData(p);
  const rep = d.rep[raceId] ?? 0;
  const penas = countItem(p, "fendas:pena_celeste");
  const avail = race.shop.filter((s2) => !s2.rep || rep >= s2.rep);
  const locked = race.shop.filter((s2) => s2.rep && rep > s2.rep);
  const f = new ActionFormData4().title(`Mercador \u2014 ${race.name}`).body(`\xA77Voc\xEA tem \xA7e${penas} Penas Celestes\xA77 \xB7 reputa\xE7\xE3o \xA7b${rep}/100\xA77.`);
  for (const s2 of avail) f.button(`${s2.name}
${penas >= s2.price ? "\xA72" : "\xA74"}${s2.price} penas`);
  for (const s2 of locked) f.button(`\xA78${s2.name}
\xA74requer reputa\xE7\xE3o ${s2.rep}`);
  f.button("\xA77Voltar");
  const res = await f.show(p);
  if (res.canceled || res.selection === void 0) return;
  if (res.selection >= avail.length) {
    if (res.selection < avail.length + locked.length) msg(p, "\xA77Reputa\xE7\xE3o insuficiente para esse item.");
    return;
  }
  const s = avail[res.selection];
  if (penas < s.price) {
    msg(p, "\xA7cPenas insuficientes.");
    return raceShopMenu(p, raceId);
  }
  const conf = await new MessageFormData3().title("Confirmar compra").body(`Comprar \xA7e${s.name}\xA7r por ${s.price} Penas Celestes?`).button1("\xA7aComprar").button2("\xA77Cancelar").show(p);
  if (conf.canceled || conf.selection !== 0) return raceShopMenu(p, raceId);
  const bought = tryBuyRaceShopItem(p, raceId, race.shop.indexOf(s));
  if (bought !== "ok") {
    msg(p, "\xA7cPenas insuficientes.");
    return raceShopMenu(p, raceId);
  }
  msg(p, `\xA7aComprou: ${s.name}`);
  return raceShopMenu(p, raceId);
}
function sellableSkills(raceId) {
  const school = RACE_SCHOOL[raceId];
  return Object.entries(SKILLS).filter(([, m]) => m.school === school && !m.art).map(([id, m]) => {
    const name = ABILITIES.get(id)?.name ?? id;
    const top = Math.max(0, ...Object.values(m.req).map((v) => v ?? 0));
    const price = 15 + Math.max(0, top - 8) * 2;
    return { id, name, price };
  });
}
async function mestreMenu(p, raceId) {
  const penas = countItem(p, "fendas:pena_celeste");
  const items = sellableSkills(raceId);
  const f = new ActionFormData4().title("Mestre da vila").body(`\xA77Pergaminhos de ${SCHOOL_NAME[RACE_SCHOOL[raceId]]}. Voc\xEA tem \xA7e${penas} Penas Celestes\xA77.`);
  for (const it2 of items) f.button(`Pergaminho: ${it2.name}
${penas >= it2.price ? "\xA72" : "\xA74"}${it2.price} penas`);
  f.button("\xA77Voltar");
  const res = await f.show(p);
  if (res.canceled || res.selection === void 0 || res.selection >= items.length) return;
  const it = items[res.selection];
  const bought = tryBuyMestreSkill(p, raceId, it.id);
  if (bought !== "ok") {
    msg(p, "\xA7cPenas insuficientes.");
    return mestreMenu(p, raceId);
  }
  msg(p, `\xA7aComprou: Pergaminho de ${it.name}`);
  return mestreMenu(p, raceId);
}
function tryBuyMestreSkill(p, raceId, skillId) {
  const it = sellableSkills(raceId).find((x) => x.id === skillId);
  if (!it) return "\xA7chabilidade n\xE3o vendida por este mestre";
  if (countItem(p, "fendas:pena_celeste") < it.price) return "\xA7cpenas insuficientes";
  if (!takeItem(p, "fendas:pena_celeste", it.price)) return "\xA7cpenas insuficientes";
  give3(p, makeScroll(it.id, it.name));
  return "ok";
}
function greetLine(p, raceId) {
  const race = RACE_BY_ID.get(raceId);
  const rep = getData(p).rep[raceId] ?? 0;
  const tier = rep >= 67 ? 2 : rep >= 34 ? 1 : 0;
  return `${race.color}${rand.pick(race.greet[tier])}\xA7r \xA78(${repTierName(rep)}: ${rep}/100)`;
}
function rumorLine(p, race) {
  if (!race || !rand.chance(0.35)) return void 0;
  const sites = structureSites().filter((s) => s.status === "done" && s.center && !s.type.startsWith("vila_"));
  if (!sites.length) return void 0;
  let best = sites[0];
  let bestD = Infinity;
  for (const s of sites) {
    const d = Math.hypot(s.center.x - p.location.x, s.center.z - p.location.z);
    if (d < bestD) {
      bestD = d;
      best = s;
    }
  }
  if (bestD > 400) return void 0;
  const dir = bestD < 1 ? "bem aqui perto" : `a uns ${Math.round(bestD / 10) * 10} blocos daqui`;
  return `${race.color}\xA7o"Ouvi dizer que tem algo estranho ${dir}..."\xA7r \xA78(rumor: ${best.type.replace(/_/g, " ")})`;
}
function handleInteract(p, rec, post) {
  const race = RACE_BY_ID.get(rec.raceId);
  if (!race) return;
  msg(p, greetLine(p, rec.raceId));
  switch (post.role) {
    case "mercador":
      raceShopMenu(p, rec.raceId).catch((e) => log("villages: form mercador falhou", String(e)));
      return;
    case "mestre":
      mestreMenu(p, rec.raceId).catch((e) => log("villages: form mestre falhou", String(e)));
      return;
    case "missoes": {
      tryTalkAdvance(p, post.tag);
      const order = RACE_CHAIN_ORDER[rec.raceId] ?? (post.chainId ? [post.chainId] : []);
      let target;
      for (const cid of order) {
        const s2 = chainState(p, cid);
        if (!s2 || !s2.done) {
          target = cid;
          break;
        }
      }
      if (!target) {
        msg(p, "\xA77Obrigado por tudo que fez pela vila. Por enquanto, n\xE3o tenho mais nada pra pedir.");
        return;
      }
      if (!chainState(p, target)) {
        if (CHAINS.has(target)) startChain(p, target, rec.center);
        else msg(p, "\xA77Nada de novo por aqui, por enquanto.");
        return;
      }
      const res = tryCollectTurnIn(p, target);
      if (res) {
        msg(p, res);
        return;
      }
      const s = chainState(p, target);
      const def2 = CHAINS.get(target);
      msg(p, s.done ? "\xA77Obrigado por tudo que fez pela vila." : `\xA77${def2.steps[s.step].text}`);
      return;
    }
    default:
      tryTalkAdvance(p, post.tag);
      msg(p, post.role === "morador" ? rumorLine(p, race) ?? `${race.color}${rand.pick(race.talk)}` : `${race.color}${rand.pick(race.talk)}`);
  }
}
function startVillages() {
  system27.runInterval(ensureNpcs, 20);
  system27.runInterval(ambientTick, 30);
  world24.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    const tags = ev.target.getTags();
    const roleTag = tags.find((t) => t.startsWith("vila_role:"));
    const villageTag = tags.find((t) => t.startsWith("vila:"));
    const postTag = tags.find((t) => t.startsWith("vila_post:"));
    if (!roleTag || !villageTag || !postTag) return;
    ev.cancel = true;
    const p = ev.player;
    const villageId = villageTag.slice(5);
    const rec = villages().find((v) => v.id === villageId);
    if (!rec) return;
    const post = rec.posts.find((x) => x.tag === postTag);
    if (!post) return;
    system27.run(() => handleInteract(p, rec, post));
  });
}
function allVillages() {
  return villages();
}
registerChain_herdeiro();
registerChain_feerico();
function registerChain_herdeiro() {
  CHAINS.set("vila_herdeiro:chain", {
    id: "vila_herdeiro:chain",
    title: "Problemas na vila",
    steps: [
      { type: "talk", text: "Converse com um morador para saber o que aflige a vila.", npcTag: "*" },
      { type: "kill", text: "Zumbis andam rondando a vila \xE0 noite. Elimine 5.", mobMatch: "minecraft:zombie", need: 5 },
      { type: "collect", text: "Leve 3 Trigos ao posto de Miss\xF5es, para ajudar no estoque de inverno.", item: "minecraft:wheat", need: 3 }
    ],
    rewardXp: 150,
    rewardItems: [["minecraft:bread", 6]],
    rewardRep: { race: "herdeiro", amount: 10 }
  });
}
function registerChain_feerico() {
  CHAINS.set("vila_feerico:chain", {
    id: "vila_feerico:chain",
    title: "O favor da Corte",
    steps: [
      { type: "talk", text: "Converse com um fe\xE9rico da clareira sobre o favor pedido.", npcTag: "*" },
      { type: "kill", text: "Aranhas assustam os visitantes da clareira. Elimine 5.", mobMatch: "minecraft:spider", need: 5 },
      { type: "collect", text: "Leve 3 Bagas Brilhantes ao posto de Miss\xF5es, como prova de boa vontade.", item: "minecraft:glow_berries", need: 3 }
    ],
    rewardXp: 150,
    rewardItems: [["minecraft:glow_berries", 8]],
    rewardRep: { race: "feerico", amount: 10 }
  });
}
registerVillage({
  raceId: "herdeiro",
  landmarkBuilding: "herdeiro_forja_moinho",
  footprint: 42,
  biomePrefer: ["plains", "meadow", "savanna"],
  buildings: [
    { buildingId: "herdeiro_casa_mestre", dx: 16, dz: 0 },
    { buildingId: "herdeiro_casa_guarda", dx: -16, dz: 0 },
    { buildingId: "herdeiro_casa_morador", dx: 0, dz: 16 },
    { buildingId: "herdeiro_celeiro", dx: -22, dz: 14 },
    { buildingId: "herdeiro_estabulo", dx: -22, dz: 20, facing: "random" },
    { buildingId: "herdeiro_poco", dx: 5, dz: 5, facing: 0 },
    { buildingId: "herdeiro_mercado", dx: -6, dz: -8 },
    { buildingId: "herdeiro_portao", dx: 0, dz: -30 }
  ],
  posts: [
    { role: "mercador", dx: -6, dz: -11 },
    // barraca de mercado junto à praça
    { role: "mestre", dx: 16, dz: -3 },
    // porta da casa-mestre (mapas à mostra)
    { role: "missoes", dx: 0, dz: -27, chainId: "vila_herdeiro:chain" },
    // portão norte, quadro ao lado
    { role: "morador", dx: 0, dz: 13 },
    { role: "morador", dx: -16, dz: -3 },
    { role: "guarda", dx: 0, dz: -4 }
    // patrulha entre portão e praça
  ],
  decorate: herdeiroDecorate,
  ambient: (dim2, center) => {
    const top = { x: center.x + 1, y: center.y + 11, z: center.z - 1 };
    fx(dim2, "fendas:smoke", top, { color: COL.branco, radius: 0.3, count: 2, speed: 0.4, life: 40 });
    if (rand.chance(0.3)) fx(dim2, "fendas:embers", { x: center.x, y: center.y + 2, z: center.z }, { color: COL.fogo, count: 2 });
  }
});
registerVillage({
  raceId: "feerico",
  landmarkBuilding: "feerico_trono",
  footprint: 33,
  biomePrefer: ["forest", "flower", "dark_forest", "cherry"],
  buildings: [
    { buildingId: "feerico_cabana_mestre", dx: 14, dz: -8 },
    { buildingId: "feerico_cabana_missoes", dx: -14, dz: -8 },
    { buildingId: "feerico_jardim", dx: 14, dz: 8 },
    { buildingId: "feerico_guardposto", dx: 0, dz: 18 },
    { buildingId: "feerico_cabana_morador", dx: -14, dz: 8 }
  ],
  posts: [
    { role: "mercador", dx: 0, dz: 7 },
    // porta do Cogumelo-Trono
    { role: "mestre", dx: 14, dz: -11 },
    { role: "missoes", dx: -14, dz: -11 },
    // registra os favores perto do Trono
    { role: "morador", dx: -14, dz: 5 },
    { role: "guarda", dx: 0, dz: 15 }
    // entrada da trilha
  ],
  decorate: feericoDecorate,
  ambient: (dim2, center) => {
    for (let i = 0; i < 3; i++) {
      const a = rand.next() * Math.PI * 2;
      const rad = rand.next() * 14;
      fx(dim2, "fendas:mote", { x: center.x + Math.cos(a) * rad, y: center.y + 1 + rand.next() * 3, z: center.z + Math.sin(a) * rad }, { color: COL.sagrado, count: 1, speed: 0.1, life: 60 });
    }
  }
});
CHAINS.set("vila_shadar:chain", {
  id: "vila_shadar:chain",
  title: "Ecos do V\xE9u",
  steps: [
    { type: "talk", text: "Converse com um Shadar-kai do enclave sobre os ecos que rondam a torre.", npcTag: "*" },
    { type: "kill", text: "Famintos da Sombra se aproximam demais da luz do mercado noturno. Elimine 5.", mobMatch: "minecraft:zombie", need: 5 },
    { type: "collect", text: "Leve 3 Fragmentos de Ametista ao posto de Miss\xF5es, para selar a Torre do V\xE9u.", item: "minecraft:amethyst_shard", need: 3 }
  ],
  rewardXp: 150,
  rewardItems: [["minecraft:amethyst_shard", 4]],
  rewardRep: { race: "shadar", amount: 10 }
});
CHAINS.set("vila_mudapele:chain", {
  id: "vila_mudapele:chain",
  title: "O chamado da Pele-M\xE3e",
  steps: [
    { type: "talk", text: "Converse com um Mudapele do acampamento sobre o chamado do totem.", npcTag: "*" },
    { type: "kill", text: "Aranhas invadem o acampamento \xE0 noite. Elimine 5.", mobMatch: "minecraft:spider", need: 5 },
    { type: "collect", text: "Leve 3 Couros ao posto de Miss\xF5es, para o curtume do bando.", item: "minecraft:leather", need: 3 }
  ],
  rewardXp: 150,
  rewardItems: [["minecraft:cooked_beef", 6]],
  rewardRep: { race: "mudapele", amount: 10 }
});
CHAINS.set("vila_ventano:chain", {
  id: "vila_ventano:chain",
  title: "O sino do Alto Vento",
  steps: [
    { type: "talk", text: "Converse com um Ventano dos postos sobre o sino que n\xE3o para de tocar.", npcTag: "*" },
    { type: "kill", text: "Fantasmas do vento (esqueletos) rondam as pontes. Elimine 5.", mobMatch: "minecraft:skeleton", need: 5 },
    { type: "collect", text: "Leve 3 Cargas de Vento ao posto de Miss\xF5es, para acalmar as correntes.", item: "minecraft:wind_charge", need: 3 }
  ],
  rewardXp: 150,
  rewardItems: [["minecraft:feather", 8]],
  rewardRep: { race: "ventano", amount: 10 }
});
CHAINS.set("vila_forjado:chain", {
  id: "vila_forjado:chain",
  title: "O n\xFAcleo que esfria",
  steps: [
    { type: "talk", text: "Converse com um Forjado da oficina sobre o n\xFAcleo que esfria.", npcTag: "*" },
    { type: "kill", text: "Enxames de min\xE9rio corrompido (zumbis) atacam os t\xFAneis. Elimine 5.", mobMatch: "minecraft:zombie", need: 5 },
    { type: "collect", text: "Leve 3 Lingotes de Cobre ao posto de Miss\xF5es, para reacender o Cora\xE7\xE3o da Oficina.", item: "minecraft:copper_ingot", need: 3 }
  ],
  rewardXp: 150,
  rewardItems: [["minecraft:copper_ingot", 6]],
  rewardRep: { race: "forjado", amount: 10 }
});
registerVillage({
  raceId: "shadar",
  landmarkBuilding: "shadar_torre_veu",
  footprint: 40,
  biomePrefer: ["dark_forest", "swamp", "taiga", "old_growth"],
  buildings: [
    { buildingId: "shadar_casa_mestre", dx: 16, dz: 6 },
    { buildingId: "shadar_casa_guarda", dx: -16, dz: 6 },
    { buildingId: "shadar_casa_morador1", dx: 14, dz: -14 },
    { buildingId: "shadar_casa_morador2", dx: -14, dz: -14 },
    { buildingId: "shadar_mercado", dx: 0, dz: 14 },
    { buildingId: "shadar_posto_missoes", dx: 0, dz: 24, facing: 2 },
    { buildingId: "shadar_gruta", dx: -8, dz: -2, facing: "random" }
  ],
  posts: [
    { role: "mercador", dx: 0, dz: 11 },
    // mercado noturno — único cluster de luz
    { role: "mestre", dx: 16, dz: 3 },
    { role: "missoes", dx: 0, dz: 21, chainId: "vila_shadar:chain" },
    { role: "morador", dx: 14, dz: -11 },
    { role: "morador", dx: -14, dz: -11 },
    { role: "guarda", dx: -16, dz: 3 }
  ],
  decorate: shadarDecorate,
  ambient: (dim2, center) => {
    for (let i = 0; i < 2; i++) {
      const a = rand.next() * Math.PI * 2;
      const rad = rand.next() * 20;
      fx(dim2, "fendas:mist", { x: center.x + Math.cos(a) * rad, y: center.y, z: center.z + Math.sin(a) * rad }, { color: COL.sombra, count: 1, speed: 0.05, life: 80 });
    }
    if (rand.chance(0.4)) fx(dim2, "fendas:twinkle", { x: center.x - 8, y: center.y + 3, z: center.z + 14 }, { color: COL.arcano, count: 1 });
  }
});
registerVillage({
  raceId: "mudapele",
  landmarkBuilding: "mudapele_totem",
  footprint: 33,
  biomePrefer: ["jungle", "forest", "taiga", "bamboo"],
  buildings: [
    { buildingId: "mudapele_tenda_mercador", dx: -14, dz: 6 },
    { buildingId: "mudapele_tenda_mestre", dx: 14, dz: -10 },
    { buildingId: "mudapele_tenda_missoes", dx: -14, dz: -10 },
    { buildingId: "mudapele_tenda_morador1", dx: 14, dz: 8 },
    { buildingId: "mudapele_tenda_morador2", dx: 0, dz: 16 },
    { buildingId: "mudapele_tenda_guarda", dx: 0, dz: -16 },
    { buildingId: "mudapele_curtume", dx: -8, dz: 14, facing: "random" }
  ],
  posts: [
    { role: "mercador", dx: -14, dz: 3 },
    { role: "mestre", dx: 14, dz: -7 },
    { role: "missoes", dx: -14, dz: -7, chainId: "vila_mudapele:chain" },
    { role: "morador", dx: 14, dz: 5 },
    { role: "morador", dx: 0, dz: 13 },
    { role: "guarda", dx: 0, dz: -13 }
  ],
  decorate: mudapeleDecorate,
  ambient: (dim2, center) => {
    fx(dim2, "fendas:smoke", { x: center.x - 8, y: center.y + 2, z: center.z + 14 }, { color: COL.natureza, radius: 0.3, count: 1, speed: 0.2, life: 40 });
    for (let i = 0; i < 2; i++) {
      const a = rand.next() * Math.PI * 2;
      const rad = rand.next() * 18;
      fx(dim2, rand.chance(0.5) ? "fendas:leaves" : "fendas:feathers", { x: center.x + Math.cos(a) * rad, y: center.y + 2, z: center.z + Math.sin(a) * rad }, { color: COL.natureza, count: 1 });
    }
  }
});
registerVillage({
  raceId: "ventano",
  landmarkBuilding: "ventano_observatorio",
  footprint: 42,
  biomePrefer: ["mountain", "peak", "windswept", "stony_peaks", "cliff", "extreme"],
  buildings: [
    { buildingId: "ventano_posto_mercador", dx: 14, dz: 6, dy: 4 },
    { buildingId: "ventano_posto_mestre", dx: -14, dz: 6, dy: 6 },
    { buildingId: "ventano_posto_missoes", dx: 14, dz: -12, dy: 2 },
    { buildingId: "ventano_posto_guarda", dx: -14, dz: -12, dy: 8 },
    { buildingId: "ventano_posto_morador1", dx: 0, dz: 18, dy: 3 },
    { buildingId: "ventano_posto_morador2", dx: 0, dz: -20, dy: 5 }
  ],
  posts: [
    { role: "mercador", dx: 14, dz: 9 },
    { role: "mestre", dx: -14, dz: 9 },
    { role: "missoes", dx: 14, dz: -9, chainId: "vila_ventano:chain" },
    { role: "guarda", dx: -14, dz: -9 },
    { role: "morador", dx: 0, dz: 21 },
    { role: "morador", dx: 0, dz: -17 }
  ],
  decorate: ventanoDecorate,
  ambient: (dim2, center) => {
    for (let i = 0; i < 2; i++) {
      const a = rand.next() * Math.PI * 2;
      const rad = rand.next() * 22;
      fx(dim2, "fendas:feathers", { x: center.x + Math.cos(a) * rad, y: center.y + 6 + rand.next() * 4, z: center.z + Math.sin(a) * rad }, { color: COL.vento, count: 1 });
    }
    if (rand.chance(0.35)) fx(dim2, "fendas:streak", { x: center.x, y: center.y + 4, z: center.z }, { color: COL.vento, dir: { x: 1, y: 0, z: 0.3 }, speed: 1.2 });
  }
});
registerVillage({
  raceId: "forjado",
  landmarkBuilding: "forjado_coracao",
  footprint: 36,
  biomePrefer: ["badlands", "stony", "mountain", "cave", "mesa"],
  buildings: [
    { buildingId: "forjado_oficina_mercador", dx: 15, dz: 7 },
    { buildingId: "forjado_oficina_mestre", dx: -15, dz: 7 },
    { buildingId: "forjado_oficina_missoes", dx: 15, dz: -11 },
    { buildingId: "forjado_oficina_guarda", dx: -15, dz: -11 },
    { buildingId: "forjado_oficina_morador1", dx: 0, dz: 17 },
    { buildingId: "forjado_oficina_morador2", dx: 0, dz: -19 }
  ],
  posts: [
    { role: "mercador", dx: 15, dz: 10 },
    { role: "mestre", dx: -15, dz: 10 },
    { role: "missoes", dx: 15, dz: -8, chainId: "vila_forjado:chain" },
    { role: "guarda", dx: -15, dz: -8 },
    { role: "morador", dx: 0, dz: 20 },
    { role: "morador", dx: 0, dz: -16 }
  ],
  decorate: forjadoDecorate,
  ambient: (dim2, center) => {
    fx(dim2, "fendas:smoke", { x: center.x, y: center.y + 7, z: center.z }, { color: COL.cobre, radius: 0.3, count: 2, speed: 0.3, life: 40 });
    if (rand.chance(0.4)) fx(dim2, "fendas:embers", { x: center.x, y: center.y + 2, z: center.z }, { color: COL.cobre, count: 2 });
  }
});

// src/world/enemies.ts
init_util();
init_projectiles();
init_mobs();
init_placement();
import { ItemStack as ItemStack17, system as system28, world as world25 } from "@minecraft/server";
var T3 = (s) => Math.round(s * 20);
var ENEMY_AI = {
  bandido_raso: {
    aggro: 18,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T3(0.7), attack: T3(0.25), recovery: T3(0.6), kind: "melee", range: 3, dmg: 4, cd: T3(0.4), color: COL.sangue }]
  },
  bandido_arqueiro: {
    aggro: 20,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T3(0.8), attack: T3(0.2), recovery: T3(0.6), kind: "ranged", range: 16, dmg: 4, cd: T3(0.5), color: COL.sangue }]
  },
  capitao_bandido: {
    aggro: 22,
    hitAcao: 5,
    deathAcao: 6,
    maxPhase: 1,
    // 0 = normal, 1 = enrage a <=50% HP (script seta fendas:fase, ver phaseHpCut)
    phaseHpCut: [0.5],
    miniboss: true,
    moves: [
      { acaoWindup: 1, acaoAttack: 2, windup: T3(1), attack: T3(0.3), recovery: T3(0.3), kind: "melee", range: 3.4, dmg: 9, cd: T3(0.6), color: COL.sangue },
      { acaoWindup: 3, acaoAttack: 4, windup: T3(0.8), attack: T3(0.36), recovery: T3(0.4), kind: "melee", range: 4.5, dmg: 13, cd: T3(0.9), minPhase: 1, color: COL.alerta }
    ]
  },
  cultista_iniciado: {
    aggro: 16,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T3(1), attack: T3(0.3), recovery: T3(0.5), kind: "ranged", range: 14, dmg: 5, cd: T3(0.5), color: COL.sombra }]
  },
  fanatico_adaga: {
    aggro: 18,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T3(0.5), attack: T3(0.2), recovery: T3(0.8), kind: "melee", range: 3, dmg: 6, cd: T3(0.3), color: COL.sangue }]
  },
  cleriga_corrompida: {
    aggro: 24,
    hitAcao: 7,
    deathAcao: 8,
    miniboss: true,
    moves: [
      { acaoWindup: 1, acaoAttack: 2, windup: T3(1.2), attack: T3(0.4), recovery: T3(0.5), kind: "aoe", range: 10, radius: 4, dmg: 8, cd: T3(0.8), color: COL.sombra },
      { acaoWindup: 5, acaoAttack: 6, windup: T3(0.5), attack: T3(0.2), recovery: T3(0.5), kind: "ranged", range: 18, dmg: 10, cd: T3(0.8), color: COL.sombra },
      { acaoWindup: 3, acaoAttack: 4, windup: T3(1.5), attack: T3(0.6), recovery: T3(0.6), kind: "melee", range: 20, dmg: 0, cd: T3(2), color: COL.sombra }
    ]
  },
  alcateia_sombra: {
    aggro: 20,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T3(0.5), attack: T3(0.25), recovery: T3(0.6), kind: "melee", range: 2.6, dmg: 5, cd: T3(0.3), color: COL.alma }]
  },
  verme_dunas: {
    aggro: 14,
    hitAcao: 4,
    deathAcao: 5,
    burrow: true,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T3(0.8), attack: T3(0.3), recovery: T3(1), kind: "melee", range: 3.5, dmg: 7, cd: T3(0.6), color: COL.fogo }]
  },
  urso_musgo: {
    aggro: 18,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T3(1), attack: T3(0.4), recovery: T3(0.8), kind: "aoe", range: 3.2, radius: 2.6, dmg: 10, cd: T3(0.7), color: COL.natureza }]
  },
  guardiao_gelo: {
    aggro: 20,
    hitAcao: 3,
    deathAcao: 4,
    miniboss: true,
    moves: [{ acaoWindup: 1, acaoAttack: 2, windup: T3(1), attack: T3(0.2), recovery: T3(0.9), kind: "aoe", range: 4.5, radius: 3.5, dmg: 10, cd: T3(0.8), color: COL.gelo }]
  },
  devorador_selva: {
    aggro: 16,
    hitAcao: 4,
    deathAcao: 5,
    pull: true,
    miniboss: true,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T3(0.9), attack: T3(0.37), recovery: T3(1.4), kind: "pull", range: 7, dmg: 11, cd: T3(0.9), color: COL.natureza }]
  },
  rei_sitiado: {
    aggro: 26,
    hitAcao: 9,
    boss: true,
    maxPhase: 2,
    phaseHpCut: [0.66, 0.33],
    moves: [
      { acaoWindup: 1, acaoAttack: 2, windup: T3(0.6), attack: T3(0.3), recovery: T3(0.4), kind: "melee", range: 3.8, dmg: 16, cd: T3(0.5), color: COL.sangue },
      { acaoWindup: 7, acaoAttack: 8, windup: T3(1), attack: T3(0.5), recovery: T3(0.4), kind: "melee", range: 6, dmg: 18, cd: T3(1), color: COL.alerta },
      { acaoWindup: 5, acaoAttack: 6, windup: T3(1), attack: T3(1.4), recovery: T3(0.4), kind: "aoe", range: 10, radius: 7, dmg: 14, cd: T3(1.2), minPhase: 1, color: COL.sombra },
      { acaoWindup: 3, acaoAttack: 4, windup: T3(1), attack: T3(0.6), recovery: T3(0.5), kind: "melee", range: 20, dmg: 0, cd: T3(2.5), minPhase: 2, color: COL.sombra }
    ]
  },
  // ================= v0.11: Bestiário do Arquipélago Celeste (art_bestiario.py) =================
  // Acao maps copiados de scripts/art_bestiario.py (ver bestiario_impl.md) — se o Python mudar os
  // estados, atualizar aqui também (mesmo aviso do cabeçalho deste arquivo p/ art_enemies.py).
  gralha_tempestade: {
    aggro: 16,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T3(0.7), attack: T3(0.25), recovery: T3(0.6), kind: "melee", range: 3, dmg: 5, cd: T3(0.5), color: COL.vento }]
  },
  harpia_penhasco: {
    aggro: 20,
    hitAcao: 6,
    deathAcao: 7,
    moves: [
      { acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T3(0.6), attack: T3(0.3), recovery: T3(0.5), kind: "melee", range: 3.5, dmg: 7, cd: T3(0.5), color: COL.sagrado },
      { acaoWindup: 4, acaoAttack: 5, windup: T3(0.9), attack: T3(0.3), recovery: T3(1), kind: "melee", range: 6, dmg: 9, cd: T3(0.9), color: COL.sagrado }
    ]
  },
  matriarca_ninho: {
    aggro: 30,
    hitAcao: 7,
    deathAcao: 8,
    miniboss: true,
    maxPhase: 1,
    phaseHpCut: [0.4],
    enrageAcao: 6,
    enrageSpawn: { kind: "gralha_tempestade", n: 2 },
    moves: [
      { acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T3(0.8), attack: T3(0.35), recovery: T3(0.9), kind: "melee", range: 4, dmg: 12, cd: T3(0.6), color: COL.vento },
      { acaoWindup: 4, acaoAttack: 5, windup: T3(1), attack: T3(0.4), recovery: T3(1.2), kind: "aoe", range: 5, radius: 5, dmg: 14, cd: T3(1.2), color: COL.alerta }
    ]
  },
  sentinela_marmore: {
    aggro: 16,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T3(0.9), attack: T3(0.3), recovery: T3(0.8), kind: "aoe", range: 3, radius: 3, dmg: 9, cd: T3(0.6), color: COL.sagrado }]
  },
  atirador_quartzo: {
    aggro: 18,
    hitAcao: 4,
    deathAcao: 5,
    moves: [{ acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T3(0.8), attack: T3(0.2), recovery: T3(0.6), kind: "ranged", range: 16, dmg: 4, cd: T3(0.6), color: COL.gelo }]
  },
  escavador_automato: {
    aggro: 18,
    hitAcao: 5,
    deathAcao: 6,
    moves: [
      { acaoWindup: 1, acaoAttack: 2, windup: T3(0.6), attack: T3(0.3), recovery: T3(0.5), kind: "melee", range: 3.5, dmg: 10, cd: T3(0.5), color: COL.sagrado },
      { acaoWindup: 3, acaoAttack: 4, windup: T3(0.8), attack: T3(0.3), recovery: T3(1), kind: "melee", range: 5, dmg: 12, cd: T3(0.9), color: COL.alerta }
    ]
  },
  vagoneta_devoradora: {
    aggro: 4,
    // "disfarçada": só reage perto (3 blocos no concept; margem p/ latência de tick)
    hitAcao: 5,
    deathAcao: 6,
    miniboss: true,
    moves: [
      { acaoWindup: 1, acaoAttack: 2, windup: T3(0.5), attack: T3(0.3), recovery: T3(0.8), kind: "pull", range: 3, dmg: 14, cd: T3(0.8), color: COL.gelo },
      { acaoWindup: 3, acaoAttack: 4, windup: T3(0.7), attack: T3(0.5), recovery: T3(1), kind: "melee", range: 6, dmg: 16, cd: T3(1), color: COL.gelo }
    ]
  },
  zangao_celestial: {
    aggro: 12,
    hitAcao: 3,
    deathAcao: 4,
    moves: [{ acaoWindup: 1, acaoAttack: 2, windup: T3(0.5), attack: T3(0.2), recovery: T3(0.4), kind: "melee", range: 2, dmg: 3, cd: T3(0.3), color: COL.feerico }]
  },
  guardia_favo: {
    aggro: 16,
    hitAcao: 6,
    deathAcao: 7,
    maxPhase: 1,
    phaseHpCut: [0.5],
    moves: [
      { acaoWindup: 1, acaoAttack: 2, acaoRecovery: 3, windup: T3(0.7), attack: T3(0.3), recovery: T3(0.7), kind: "aoe", range: 3, radius: 3, dmg: 8, cd: T3(0.6), color: COL.feerico },
      { acaoWindup: 4, acaoAttack: 5, windup: T3(0.5), attack: T3(0.25), recovery: T3(0.6), kind: "melee", range: 4, dmg: 10, cd: T3(0.9), minPhase: 1, color: COL.alerta }
    ]
  },
  rainha_mel_cristal: {
    aggro: 28,
    hitAcao: 8,
    deathAcao: 9,
    miniboss: true,
    maxPhase: 1,
    phaseHpCut: [0.4],
    enrageAcao: 7,
    moves: [
      { acaoWindup: 1, acaoAttack: 2, windup: T3(0.8), attack: T3(0.3), recovery: T3(0.5), kind: "aoe", range: 6, radius: 3, dmg: 8, cd: T3(1), color: COL.feerico },
      { acaoWindup: 3, acaoAttack: 4, windup: T3(1.2), attack: T3(0.3), recovery: T3(0.5), kind: "melee", range: 20, dmg: 0, cd: T3(2), color: COL.feerico },
      { acaoWindup: 5, acaoAttack: 6, windup: T3(0.6), attack: T3(0.4), recovery: T3(1), kind: "melee", range: 4, dmg: 14, cd: T3(0.8), minPhase: 1, color: COL.alerta }
    ]
  },
  espectro_vento: {
    aggro: 18,
    hitAcao: 5,
    deathAcao: 6,
    moves: [{ acaoWindup: 1, acaoAttack: 2, windup: T3(0.9), attack: T3(0.3), recovery: T3(0.8), kind: "melee", range: 4, dmg: 8, cd: T3(0.7), color: COL.vento }]
  }
};
var states = /* @__PURE__ */ new Map();
function stateOf(e) {
  let s = states.get(e.id);
  if (!s) {
    s = { stage: "idle", until: 0, cooldownUntil: 0, moveIdx: 0, lastPhase: 0, burrowed: false };
    states.set(e.id, s);
  }
  return s;
}
function setAcao(e, v) {
  try {
    e.setProperty("fendas:acao", v);
  } catch {
  }
}
function getPhase(e) {
  try {
    const v = e.getProperty("fendas:fase");
    return typeof v === "number" ? v : 0;
  } catch {
    return 0;
  }
}
function syncPhase(e, ai) {
  if (!ai.maxPhase || !ai.phaseHpCut?.length) return 0;
  let frac = 1;
  try {
    const h = e.getComponent("minecraft:health");
    if (h && h.effectiveMax > 0) frac = h.currentValue / h.effectiveMax;
  } catch {
    return getPhase(e);
  }
  let target = 0;
  for (const cut of ai.phaseHpCut) if (frac <= cut) target++;
  target = Math.min(target, ai.maxPhase);
  if (target !== getPhase(e)) {
    try {
      e.setProperty("fendas:fase", target);
    } catch {
    }
  }
  return target;
}
function nearestTarget(dim2, loc, r) {
  const ps = playersNear(dim2, loc, r).filter((p) => living(p));
  let best;
  let bd = 1e9;
  for (const p of ps) {
    const d = distXZ(p.location, loc);
    if (d < bd) {
      bd = d;
      best = p;
    }
  }
  return best;
}
function telegraph3(e, color, big = false) {
  try {
    const c = { ...e.location, y: e.location.y + 1.2 };
    fx(e.dimension, "fendas:alert", c, { color, radius: big ? 2.4 : 1.4, life: 0.3 });
    particle(e.dimension, "minecraft:crit_particle", c);
    sound(e.dimension, big ? "mob.ravager.roar" : "mob.vindicator.ambient", e.location, 0.6, big ? 0.8 : 1.3);
  } catch {
  }
}
function applyHit(e, move) {
  const dim2 = e.dimension;
  try {
    if (move.kind === "melee") {
      const t = nearestTarget(dim2, e.location, move.range);
      if (t && dealDamage(t, move.dmg, e, "entityAttack")) {
        fx(dim2, "fendas:burst", { ...t.location, y: t.location.y + 1 }, { color: move.color, count: 14, speed: 4 });
      }
    } else if (move.kind === "aoe") {
      for (const p of playersNear(dim2, e.location, move.radius ?? move.range)) {
        if (dealDamage(p, move.dmg, e, "entityAttack")) fx(dim2, "fendas:burst", { ...p.location, y: p.location.y + 1 }, { color: move.color, count: 16, speed: 4.5 });
      }
      ring(dim2, "fendas:circle", { ...e.location, y: e.location.y + 0.1 }, move.radius ?? move.range, 20);
    } else if (move.kind === "pull") {
      const t = nearestTarget(dim2, e.location, move.range);
      if (t) {
        const dir = sub(e.location, t.location);
        const L = Math.hypot(dir.x, dir.z) || 1;
        try {
          t.applyKnockback({ x: dir.x / L * 1.3, z: dir.z / L * 1.3 }, 0.1);
        } catch {
        }
        system28.runTimeout(() => {
          if (!alive(t) || !alive(e)) return;
          if (distXZ(t.location, e.location) <= move.range + 1.5) dealDamage(t, move.dmg, e, "entityAttack");
        }, 6);
      }
    } else if (move.kind === "ranged") {
      const t = nearestTarget(dim2, e.location, move.range);
      if (!t) return;
      const origin = { ...e.location, y: e.location.y + 1.3 };
      const to = { x: t.location.x - origin.x, y: t.location.y + 0.8 - origin.y, z: t.location.z - origin.z };
      const L = Math.hypot(to.x, to.y, to.z) || 1;
      const speed = 0.8;
      launch({
        dim: dim2,
        pos: origin,
        vel: { x: to.x / L * speed, y: to.y / L * speed, z: to.z / L * speed },
        owner: e,
        ttl: 50,
        radius: 0.5,
        particle: "",
        trail: (pos) => fx(dim2, "fendas:mote", pos, { color: move.color, count: 1, speed: 0, size: 0.1 }),
        hits: "jogadores",
        onHit: (_pos, target) => {
          if (target) dealDamage(target, move.dmg, e, "projectile");
        }
      });
    }
  } catch (err) {
    log("enemies: applyHit falhou", String(err));
  }
}
function specialOnAttack(kind, e, moveIdx) {
  if (kind === "cleriga_corrompida" && moveIdx === 2) {
    try {
      for (let i = 0; i < 2; i++) spawnMob(e.dimension, "alcateia_sombra", { x: e.location.x + rand.int(-2, 2), y: e.location.y, z: e.location.z + rand.int(-2, 2) }, { tag: "fendas_boss_add" });
      fx(e.dimension, "fendas:runes", { ...e.location, y: e.location.y + 0.5 }, { color: COL.sombra, radius: 2, count: 20 });
    } catch {
    }
  }
  if (kind === "rei_sitiado" && moveIdx === 3) {
    try {
      for (let i = 0; i < 3; i++) spawnMob(e.dimension, "bandido_raso", { x: e.location.x + rand.int(-3, 3), y: e.location.y, z: e.location.z + rand.int(-3, 3) }, { tag: "fendas_boss_add" });
      fx(e.dimension, "fendas:runes", { ...e.location, y: e.location.y + 0.5 }, { color: COL.sombra, radius: 3, count: 30 });
    } catch {
    }
  }
  if (kind === "rainha_mel_cristal" && moveIdx === 1) {
    try {
      for (let i = 0; i < 3; i++) spawnMob(e.dimension, "zangao_celestial", { x: e.location.x + rand.int(-3, 3), y: e.location.y, z: e.location.z + rand.int(-3, 3) }, { tag: "fendas_boss_add" });
      fx(e.dimension, "fendas:runes", { ...e.location, y: e.location.y + 0.5 }, { color: COL.feerico, radius: 2.5, count: 24 });
    } catch {
    }
  }
}
var bossAnnounced = /* @__PURE__ */ new Set();
function bossFx(kind, e, phase) {
  const nice = kind === "rei_sitiado" ? "\xA74O Rei Sitiado" : kind === "guardiao_gelo" ? "\xA7bGuardi\xE3o de Gelo" : kind === "cleriga_corrompida" ? "\xA75Cl\xE9riga Corrompida" : kind === "devorador_selva" ? "\xA72Devorador da Selva" : "\xA76Capit\xE3o Bandido";
  for (const p of playersNear(e.dimension, e.location, 24)) {
    if (!bossAnnounced.has(e.id)) showTitle(p, nice, { subtitle: "\xA77Um mini-chefe apareceu!", fadeInDuration: 8, stayDuration: 40, fadeOutDuration: 10 });
    else showTitle(p, `${nice} \u2014 Fase ${phase + 1}`, { subtitle: "\xA7c\xA7lRUGIDO!", fadeInDuration: 5, stayDuration: 30, fadeOutDuration: 10 });
  }
  bossAnnounced.add(e.id);
  try {
    e.addEffect("resistance", T3(1), { amplifier: 3, showParticles: false });
    fx(e.dimension, "fendas:ring", { ...e.location, y: e.location.y + 0.2 }, { color: COL.alerta, radius: 4, count: 40 });
    sound(e.dimension, "mob.ravager.roar", e.location, 1, 0.7);
  } catch {
  }
}
function miniBossHud(e) {
  const h = e.getComponent("minecraft:health");
  if (!h) return;
  const frac = Math.max(0, h.currentValue / h.effectiveMax);
  const bar2 = "\u2588".repeat(Math.round(frac * 20)).padEnd(20, "\u2591");
  for (const p of playersNear(e.dimension, e.location, 28)) p.onScreenDisplay.setActionBar(`\xA7f${e.nameTag ?? "???"} \xA77[${bar2}]`);
}
function aiTick(e, kind, ai) {
  const st = stateOf(e);
  const t = now();
  const phase = ai.maxPhase ? syncPhase(e, ai) : 0;
  if (phase > st.lastPhase) {
    st.lastPhase = phase;
    bossFx(kind, e, phase);
    if (ai.enrageAcao !== void 0) setAcao(e, ai.enrageAcao);
    if (ai.enrageSpawn) {
      try {
        for (let i = 0; i < ai.enrageSpawn.n; i++) spawnMob(e.dimension, ai.enrageSpawn.kind, { x: e.location.x + rand.int(-3, 3), y: e.location.y, z: e.location.z + rand.int(-3, 3) }, { tag: "fendas_boss_add" });
      } catch {
      }
    }
  }
  if (ai.burrow) {
    const near2 = nearestTarget(e.dimension, e.location, ai.aggro);
    if (!near2 && !st.burrowed) {
      st.burrowed = true;
      try {
        e.addEffect("invisibility", 1e6, { amplifier: 0, showParticles: false });
      } catch {
      }
    } else if (near2 && st.burrowed) {
      st.burrowed = false;
      try {
        e.removeEffect("invisibility");
      } catch {
      }
      fx(e.dimension, "fendas:burst", e.location, { color: COL.fogo, count: 20, speed: 3 });
      sound(e.dimension, "block.sand.break", e.location, 1, 0.8);
    }
    if (st.burrowed) return;
  }
  if ((ai.miniboss || ai.boss) && (st.stage === "windup" || st.stage === "attack" || st.stage === "recovery" || nearestTarget(e.dimension, e.location, ai.aggro))) {
    if (t % 40 === 0) miniBossHud(e);
  }
  const moves = ai.moves.filter((m) => (m.minPhase ?? 0) <= phase);
  if (st.stage === "idle") {
    if (t < st.cooldownUntil) return;
    const target = nearestTarget(e.dimension, e.location, ai.aggro);
    if (!target) return;
    const candidates = moves.filter((m) => distXZ(target.location, e.location) <= m.range + 2);
    const pool = candidates.length ? candidates : moves;
    const move2 = pool[rand.int(0, pool.length - 1)];
    st.moveIdx = moves.indexOf(move2);
    st.targetId = target.id;
    st.stage = "windup";
    st.until = t + move2.windup;
    setAcao(e, move2.acaoWindup);
    telegraph3(e, move2.color, ai.miniboss || ai.boss);
    return;
  }
  const move = moves[st.moveIdx] ?? moves[0];
  if (!move) {
    st.stage = "idle";
    return;
  }
  if (st.stage === "windup" && t >= st.until) {
    st.stage = "attack";
    st.until = t + move.attack;
    setAcao(e, move.acaoAttack);
    applyHit(e, move);
    specialOnAttack(kind, e, st.moveIdx);
    return;
  }
  if (st.stage === "attack" && t >= st.until) {
    if (move.recovery > 0) {
      st.stage = "recovery";
      st.until = t + move.recovery;
      if (move.acaoRecovery !== void 0) setAcao(e, move.acaoRecovery);
      try {
        e.setDynamicProperty("fendas:vulneravel", true);
      } catch {
      }
    } else {
      st.stage = "idle";
      st.cooldownUntil = t + move.cd;
    }
    return;
  }
  if (st.stage === "recovery" && t >= st.until) {
    try {
      e.setDynamicProperty("fendas:vulneravel", false);
    } catch {
    }
    st.stage = "idle";
    st.cooldownUntil = t + move.cd;
  }
}
function kindOf(e) {
  try {
    const k = e.getDynamicProperty("fendas:kind");
    return typeof k === "string" && ENEMY_AI[k] ? k : void 0;
  } catch {
    return void 0;
  }
}
function startEnemyAi() {
  system28.runInterval(() => {
    for (const dimId2 of ["overworld", "fendas:arquipelago"]) {
      let dim2;
      try {
        dim2 = world25.getDimension(dimId2);
      } catch {
        continue;
      }
      let ents;
      try {
        ents = dim2.getEntities({ tags: ["fendas_mob"] });
      } catch (err) {
        log("enemies: dim.getEntities falhou", String(err));
        continue;
      }
      for (const e of ents) {
        if (!living(e)) continue;
        const kind = kindOf(e);
        if (!kind) continue;
        try {
          aiTick(e, kind, ENEMY_AI[kind]);
        } catch (err) {
          log("enemies: aiTick falhou", kind, String(err));
        }
      }
    }
  }, 4);
  world25.afterEvents.entityHurt.subscribe((ev) => {
    try {
      const e = ev.hurtEntity;
      const kind = kindOf(e);
      if (!kind || !living(e)) return;
      const st = stateOf(e);
      if (st.stage === "idle") setAcao(e, ENEMY_AI[kind].hitAcao);
    } catch (err) {
      log("enemies: hurt hook falhou", String(err));
    }
  });
  world25.afterEvents.entityDie.subscribe((ev) => {
    try {
      const e = ev.deadEntity;
      const kind = kindOf(e);
      states.delete(e.id);
      bossAnnounced.delete(e.id);
      if (!kind) return;
      const deathAcao = ENEMY_AI[kind].deathAcao;
      if (deathAcao !== void 0) {
        try {
          e.setProperty("fendas:acao", deathAcao);
        } catch {
        }
      } else {
        try {
          e.playAnimation("animation.fendas." + kind + ".death");
        } catch {
        }
      }
    } catch (err) {
      log("enemies: death hook falhou", String(err));
    }
  });
}
var WITHIN_VILLAGE_DIST = 48;
var WORLD_SPAWN_PROTECT = 64;
var SPAWN_MIN_DIST = 24;
var SPAWN_MAX_DIST = 40;
function nearAnyVillage(loc) {
  try {
    return allVillages().some((v) => distXZ(loc, v.center) < WITHIN_VILLAGE_DIST);
  } catch {
    return false;
  }
}
function nearWorldSpawn(loc) {
  const sp = world25.getDefaultSpawnLocation();
  return distXZ(loc, sp) < WORLD_SPAWN_PROTECT;
}
function pickSpawnSpot(dim2, loc) {
  for (let tries = 0; tries < 6; tries++) {
    const ang = Math.random() * Math.PI * 2;
    const d = SPAWN_MIN_DIST + Math.random() * (SPAWN_MAX_DIST - SPAWN_MIN_DIST);
    const x = Math.floor(loc.x + Math.cos(ang) * d);
    const z = Math.floor(loc.z + Math.sin(ang) * d);
    if (!dim2.isChunkLoaded({ x, y: 64, z })) continue;
    let top;
    try {
      top = dim2.getTopmostBlock({ x, z });
    } catch {
      continue;
    }
    if (!top) continue;
    const id = top.typeId;
    if (id.includes("water") || id.includes("leaves") || id === "minecraft:air") continue;
    const spot = { x: x + 0.5, y: top.y + 1, z: z + 0.5 };
    if (nearAnyVillage(spot) || nearWorldSpawn(spot)) continue;
    return spot;
  }
  return void 0;
}
function* buildBanditCamp(dim2, center) {
  const air = "minecraft:air";
  const log_ = "minecraft:oak_log";
  const planks = "minecraft:dark_oak_planks";
  const wool = "minecraft:red_wool";
  const c = center;
  try {
    dim2.setBlockType({ x: c.x, y: c.y - 1, z: c.z }, "minecraft:campfire");
  } catch {
  }
  yield;
  try {
    dim2.setBlockType({ x: c.x + 2, y: c.y, z: c.z }, "minecraft:chest");
    const inv = dim2.getBlock({ x: c.x + 2, y: c.y, z: c.z })?.getComponent("minecraft:inventory")?.container;
    if (inv) {
      inv.addItem(new ItemStack17("minecraft:bread", 3 + Math.floor(Math.random() * 4)));
      inv.addItem(new ItemStack17("minecraft:arrow", 8));
      inv.addItem(new ItemStack17("minecraft:iron_ingot", 1 + Math.floor(Math.random() * 2)));
    }
  } catch {
  }
  yield;
  const spots = [
    [-7, -6],
    [7, -5],
    [0, 8]
  ];
  for (const [dx, dz] of spots) {
    const bx = Math.round(c.x + dx);
    const bz = Math.round(c.z + dz);
    for (let i = 0; i < 4; i++) {
      const ang = Math.PI / 2 * i;
      const px = bx + Math.round(Math.cos(ang) * 1.5);
      const pz = bz + Math.round(Math.sin(ang) * 1.5);
      try {
        dim2.setBlockType({ x: px, y: c.y, z: pz }, log_);
        dim2.setBlockType({ x: px, y: c.y + 1, z: pz }, log_);
      } catch {
      }
    }
    for (let dxx = -1; dxx <= 1; dxx++)
      for (let dzz = -1; dzz <= 1; dzz++)
        try {
          dim2.setBlockType({ x: bx + dxx, y: c.y + 2, z: bz + dzz }, wool);
        } catch {
        }
    yield;
  }
  for (let i = 0; i < 16; i++) {
    const ang = Math.PI * 2 * i / 16;
    const px = Math.round(c.x + Math.cos(ang) * 12);
    const pz = Math.round(c.z + Math.sin(ang) * 12);
    try {
      if (dim2.getBlock({ x: px, y: c.y, z: pz })?.isAir) dim2.setBlockType({ x: px, y: c.y, z: pz }, planks);
    } catch {
    }
    if (i % 4 === 0) yield;
  }
  void air;
}
function onBanditCampDone(center) {
  try {
    const dim2 = world25.getDimension("overworld");
    const n = 3 + Math.floor(Math.random() * 3);
    for (let i = 0; i < n; i++) {
      const ang = Math.random() * Math.PI * 2;
      const kind = Math.random() < 0.3 ? "bandido_arqueiro" : "bandido_raso";
      spawnMob(dim2, kind, { x: center.x + Math.cos(ang) * 6, y: center.y, z: center.z + Math.sin(ang) * 6 }, { tag: "fendas_camp" });
    }
    if (Math.random() < 0.5) spawnMob(dim2, "capitao_bandido", { x: center.x, y: center.y, z: center.z + 3 }, { tag: "fendas_camp" });
    log("acampamento de bandidos: spawnados", n, "bandidos @", Math.round(center.x), Math.round(center.z));
  } catch (e) {
    log("acampamento de bandidos: falha ao spawnar", String(e));
  }
}
registerStructureType({
  id: "acampamento_bandidos",
  regionSize: 700,
  // ~1 a cada 700 blocos, conforme pedido
  triggerRadius: 140,
  footprint: 18,
  biomeAvoid: ["ocean", "river", "beach", "swamp", "frozen", "jungle", "taiga", "snow", "ice"],
  build: buildBanditCamp,
  onDone: onBanditCampDone
});
var BANDIT_PATROL_BIOMES = ["plains", "savanna", "forest", "meadow", "taiga"];
var BANDIT_PATROL_CHANCE = 0.035;
var BANDIT_PATROL_CAP_PER_PLAYER = 4;
function spawnBanditPatrol(dim2, loc) {
  const spot = pickSpawnSpot(dim2, loc);
  if (!spot) return;
  const n = 2 + Math.floor(Math.random() * 3);
  let spawned = 0;
  for (let i = 0; i < n; i++) {
    const ang = Math.PI * 2 * i / n;
    const kind = Math.random() < 0.35 ? "bandido_arqueiro" : "bandido_raso";
    const px = spot.x + Math.cos(ang) * 2.5;
    const pz = spot.z + Math.sin(ang) * 2.5;
    if (spawnMob(dim2, kind, { x: px, y: spot.y, z: pz }, { tag: "fendas_patrol" })) spawned++;
  }
  if (spawned) log("patrulha de bandidos: spawnada", spawned, "@", Math.round(spot.x), Math.round(spot.z));
}
var CULTIST_CAP_PER_PLAYER = 3;
var BEAST_CAP_PER_PLAYER = 4;
var CULTIST_CHANCE_BASE = 0.03;
var CULTIST_CHANCE_DARK_FOREST = 0.06;
var BEAST_CHANCE = {
  alcateia_sombra: 0.045,
  // taiga / floresta à noite
  urso_musgo: 0.022,
  // selva / lush
  verme_dunas: 0.05
  // deserto
};
var MINIBOSS_CHANCE_SNOWY = 1 / 240;
var MINIBOSS_CAP_PER_PLAYER = 1;
function countNearbyOfKinds(dim2, loc, r, kinds) {
  try {
    return dim2.getEntities({ tags: ["fendas_mob"], location: loc, maxDistance: r }).filter((e) => {
      const k = e.getDynamicProperty("fendas:kind");
      return typeof k === "string" && kinds.includes(k);
    }).length;
  } catch {
    return 0;
  }
}
function isNight(_dim) {
  try {
    const t = world25.getTimeOfDay();
    return t > 13e3 && t < 23e3;
  } catch {
    return false;
  }
}
function spawnTick2() {
  const dim2 = world25.getDimension("overworld");
  for (const p of world25.getAllPlayers()) {
    if (p.dimension.id !== "overworld") continue;
    const loc = p.location;
    if (nearWorldSpawn(loc) || nearAnyVillage(loc)) continue;
    let biome = "";
    try {
      biome = dim2.getBiome(loc).id;
    } catch {
    }
    if (!biome || biome.includes("ocean") || biome.includes("river")) continue;
    const night = isNight(dim2);
    if (!night && BANDIT_PATROL_BIOMES.some((b) => biome.includes(b)) && Math.random() < BANDIT_PATROL_CHANCE) {
      if (countNearbyOfKinds(dim2, loc, 56, ["bandido_raso", "bandido_arqueiro", "capitao_bandido"]) < BANDIT_PATROL_CAP_PER_PLAYER) {
        spawnBanditPatrol(dim2, loc);
      }
    }
    if (night && !biome.includes("beach") && !biome.includes("desert") && !biome.includes("snowy") && !biome.includes("ice") && !biome.includes("frozen")) {
      const chance = biome.includes("dark_forest") ? CULTIST_CHANCE_DARK_FOREST : CULTIST_CHANCE_BASE;
      if (Math.random() < chance && countNearbyOfKinds(dim2, loc, 48, ["cultista_iniciado", "fanatico_adaga"]) < CULTIST_CAP_PER_PLAYER) {
        const spot = pickSpawnSpot(dim2, loc);
        if (spot) {
          const kind = Math.random() < 0.7 ? "cultista_iniciado" : "fanatico_adaga";
          spawnMob(dim2, kind, spot, { tag: "fendas_night" });
        }
      }
    }
    let beast;
    if (biome.includes("taiga") || biome.includes("forest") && night) beast = "alcateia_sombra";
    else if (biome.includes("jungle") || biome.includes("lush")) beast = "urso_musgo";
    else if (biome.includes("desert")) beast = "verme_dunas";
    if (beast && Math.random() < BEAST_CHANCE[beast] && countNearbyOfKinds(dim2, loc, 40, [beast]) < BEAST_CAP_PER_PLAYER) {
      const spot = pickSpawnSpot(dim2, loc);
      if (spot) spawnMob(dim2, beast, spot, { tag: "fendas_beast" });
    }
    if ((biome.includes("snowy") || biome.includes("frozen") || biome.includes("ice")) && Math.random() < MINIBOSS_CHANCE_SNOWY) {
      if (countNearbyOfKinds(dim2, loc, 64, ["guardiao_gelo"]) < MINIBOSS_CAP_PER_PLAYER) {
        const spot = pickSpawnSpot(dim2, loc);
        if (spot) spawnMob(dim2, "guardiao_gelo", spot, { tag: "fendas_miniboss" });
      }
    }
  }
}
var DESPAWN_TAGS = ["fendas_patrol", "fendas_night", "fendas_beast", "fendas_miniboss"];
var DESPAWN_DIST = 96;
var DESPAWN_CHECKS_NEEDED = 2;
function despawnSweep() {
  const dim2 = world25.getDimension("overworld");
  let ents;
  try {
    ents = dim2.getEntities({ tags: ["fendas_mob"] });
  } catch {
    return;
  }
  const players = world25.getAllPlayers().filter((p) => p.dimension.id === "overworld");
  for (const e of ents) {
    if (!DESPAWN_TAGS.some((t) => e.hasTag(t))) continue;
    let minD = Infinity;
    for (const p of players) {
      const d = distXZ(p.location, e.location);
      if (d < minD) minD = d;
    }
    const far = players.length === 0 || minD > DESPAWN_DIST;
    try {
      const cur = e.getDynamicProperty("fendas:fardur") ?? 0;
      if (far) {
        if (cur + 1 >= DESPAWN_CHECKS_NEEDED) {
          e.remove();
          continue;
        }
        e.setDynamicProperty("fendas:fardur", cur + 1);
      } else if (cur) {
        e.setDynamicProperty("fendas:fardur", 0);
      }
    } catch {
    }
  }
}
function startEnemySpawning() {
  system28.runInterval(() => {
    try {
      spawnTick2();
    } catch (e) {
      log("enemies: spawnTick falhou", String(e));
    }
  }, 100);
  system28.runInterval(() => {
    try {
      despawnSweep();
    } catch (e) {
      log("enemies: despawnSweep falhou", String(e));
    }
  }, 300);
}
function spawnTestEnemy(kind, dim2, loc) {
  spawnMob(dim2, kind, loc, { tag: "fendas_teste" });
}
var ENEMY_KINDS = Object.keys(ENEMY_AI);

// src/world/ambient.ts
init_data();
init_util();
import { system as system29, world as world26 } from "@minecraft/server";
function categoryOf(biomeId) {
  if (/swamp|mangrove|lush/.test(biomeId)) return "swamp";
  if (/desert|badlands|mesa/.test(biomeId)) return "desert";
  if (/snow|ice|frozen|cold/.test(biomeId)) return "snow";
  if (/forest|jungle|taiga|grove/.test(biomeId)) return "forest";
  if (/plains|meadow|savanna|sunflower/.test(biomeId)) return "plains";
  return void 0;
}
function isNight2() {
  try {
    const t = world26.getTimeOfDay();
    return t > 13e3 && t < 23e3;
  } catch {
    return false;
  }
}
var DUST_COLOR = [0.85, 0.7, 0.45, 0.8];
var FIREFLY_COLOR = [1, 0.92, 0.5, 1];
function near(p, id, color, opts = {}) {
  const r = opts.radius ?? 5;
  const a = rand.next() * Math.PI * 2;
  const rad = rand.next() * r;
  const [yLo, yHi] = opts.yOff ?? [0.5, 2.5];
  const loc = {
    x: p.location.x + Math.cos(a) * rad,
    y: p.location.y + yLo + rand.next() * (yHi - yLo),
    z: p.location.z + Math.sin(a) * rad
  };
  fxFor([p], id, loc, { color, count: opts.count ?? 1, speed: opts.speed ?? 0.08, life: opts.life ?? 50 });
}
function tickPlayer(p) {
  const d = getData(p);
  if (d.ambient === false) return;
  let biomeId = "";
  try {
    biomeId = p.dimension.getBiome(p.location).id;
  } catch {
    return;
  }
  const cat = categoryOf(biomeId);
  if (!cat) return;
  const night = isNight2();
  switch (cat) {
    case "plains":
      if (night && rand.chance(0.5)) near(p, "fendas:mote", FIREFLY_COLOR, { count: 1, speed: 0.04, life: 60, radius: 6 });
      break;
    case "forest":
      if (rand.chance(0.6)) near(p, "fendas:leaves", COL.natureza, { count: 1, speed: 0.15, life: 55, radius: 5, yOff: [2, 4] });
      if (night && rand.chance(0.35)) near(p, "fendas:mote", FIREFLY_COLOR, { count: 1, speed: 0.04, life: 60, radius: 6 });
      break;
    case "desert":
      if (rand.chance(0.6)) near(p, "fendas:drift", DUST_COLOR, { count: 1, speed: 0.05, life: 45, radius: 4, yOff: [0.2, 1.2] });
      break;
    case "snow":
      if (rand.chance(0.6)) near(p, "fendas:flakes", COL.gelo, { count: 1, speed: 0.06, life: 60, radius: 5, yOff: [2, 4] });
      break;
    case "swamp":
      if (rand.chance(0.5)) near(p, "fendas:mist", COL.natureza, { count: 1, speed: 0.03, life: 70, radius: 4, yOff: [0.5, 2] });
      break;
  }
}
function startAmbient() {
  system29.runInterval(() => {
    for (const p of world26.getAllPlayers()) {
      try {
        tickPlayer(p);
      } catch {
      }
    }
  }, 40);
}

// src/main.ts
init_dungeons();
var import_castles = __toESM(require_castles());
init_placement();

// src/test/selftest.ts
init_util();
init_data();
init_arquipelago();
import { system as system31, world as world28 } from "@minecraft/server";
init_mobs();
init_abilities();
init_defs();
var wait2 = (t) => new Promise((r) => system31.runTimeout(() => r(), t));
var fails = 0;
function check(name, ok, extra = "") {
  if (!ok) fails++;
  log(`${ok ? "OK  " : "FALHA"} ${name}${extra ? " \u2014 " + extra : ""}`);
}
async function testDefs() {
  check("9 classes definidas", CLASSES.length === 9);
  for (const c of CLASSES) check(`habilidade inicial de ${c.name}`, ABILITIES.has(c.abilities[0]), c.abilities[0]);
  const k = makeKey(4, ["ventos", "tempo"], 12345);
  const r = readKey(k);
  check("chave: grava e l\xEA n\xEDvel/modificadores/semente", !!r && r.lvl === 4 && r.mods.join() === "ventos,tempo" && r.seed === 12345, JSON.stringify(r));
  const a = planLayout(5, 777);
  const b = planLayout(5, 777);
  check("layout determin\xEDstico pela semente", a.rooms.map((x) => x.type + x.i + x.j).join() === b.rooms.map((x) => x.type + x.i + x.j).join());
  for (let lv = 1; lv <= 10; lv++) {
    const L = planLayout(lv, 1e3 + lv);
    const main = L.rooms.filter((x) => !["tesouro", "puzzle"].includes(x.type));
    const ok = L.rooms[0].type === "entrada" && main[main.length - 1].type === "guardiao" && L.rooms.some((x) => x.type === "descanso") && L.rooms.every((x) => x.doors.size > 0);
    check(`layout Nv${lv}: ${L.rooms.length} salas`, ok, L.rooms.map((x) => x.type).join(","));
  }
}
async function testGen() {
  const t0 = Date.now();
  await ensureGenerated();
  check("Arquip\xE9lago gerado", worldGet("arq_gen", 0) >= 1, `${((Date.now() - t0) / 1e3).toFixed(1)} s`);
  const dim2 = arqDim();
  await withArea(dim2, "teste_sant", { x: -12, y: 95, z: -12 }, { x: 12, y: 106, z: 12 }, async () => {
    check("piso do Santu\xE1rio", dim2.getBlock({ x: SANT.c.x, y: SANT.c.y, z: SANT.c.z })?.typeId.startsWith("fendas:") ?? false, dim2.getBlock(SANT.c)?.typeId);
    check("Quadro (p\xFAlpito)", dim2.getBlock(BOARD_POS)?.typeId === "minecraft:lectern");
    check("Altar (magnetita)", dim2.getBlock(ALTAR_POS)?.typeId === "minecraft:lodestone");
    check("Mercador (barril)", dim2.getBlock(SHOP_POS)?.typeId === "minecraft:barrel");
  });
  await withArea(dim2, "teste_trono", { x: TRONO.c.x - 20, y: TRONO.c.y - 2, z: TRONO.c.z - 20 }, { x: TRONO.c.x + 20, y: TRONO.c.y + 4, z: TRONO.c.z + 20 }, async () => {
    check("sino do Trono", dim2.getBlock(BELL_POS)?.typeId === "minecraft:bell", dim2.getBlock(BELL_POS)?.typeId);
    const rods = PILLARS.map((p) => dim2.getBlock({ x: p.x, y: p.y, z: p.z })?.typeId ?? "?");
    check("pilares do Trono", rods.every((t) => t.includes("lightning_rod")), rods.join(","));
  });
  const pads = worldGet("arq_pads", []);
  check("8 ladrilhos de viagem", pads.length === 8, String(pads.length));
  for (const is of ISLANDS.filter((i) => i.kind !== "decor")) {
    await withArea(dim2, "teste_" + is.id, { x: is.c.x - 2, y: is.c.y - is.depth, z: is.c.z - 2 }, { x: is.c.x + 2, y: is.c.y + 2, z: is.c.z + 2 }, async () => {
      const b = dim2.getTopmostBlock({ x: is.c.x, z: is.c.z });
      check(`ilha ${is.name} existe`, !!b && Math.abs(b.y - is.c.y) <= 6, `${b?.typeId} y=${b?.y}`);
    });
  }
}
async function testMobs() {
  const dim2 = arqDim();
  await withArea(dim2, "teste_mobs", { x: -12, y: 95, z: -12 }, { x: 12, y: 110, z: 12 }, async () => {
    const spawned = [];
    for (const k of Object.keys(MOBS)) {
      const e = spawnMob(dim2, k, { x: 8.5, y: 101, z: 8.5 });
      check(`spawn ${k} (${MOBS[k].type})`, !!e && e.getDynamicProperty("fendas:kind") === k);
      if (e) spawned.push(e);
    }
    const s = spawnMob(dim2, "sentinela", { x: -8.5, y: 101, z: 8.5 });
    if (s) {
      const h = s.getComponent("minecraft:health");
      const before = h.currentValue;
      s.applyDamage(5, { cause: "entityAttack" });
      await wait2(2);
      const lost = before - h.currentValue;
      check("Sentinela recebe dano / 2,5 (hpmul)", Math.abs(lost - 2) < 0.6, `perdeu ${lost.toFixed(2)} de 5`);
      spawned.push(s);
    }
    const n = createNemesis("andarilho");
    const ne = spawnNemesis(dim2, n, { x: -8.5, y: 101, z: -8.5 });
    check("Nomeado spawna com nome e registro", !!ne && ne.nameTag.includes(n.name) && !!nemesisAll()[n.id], ne?.nameTag);
    if (ne) spawned.push(ne);
    await wait2(5);
    for (const e of spawned)
      try {
        e.remove();
      } catch {
      }
    const all = nemesisAll();
    delete all[n.id];
    worldSet("nemesis", all);
  });
}
async function testExp(lvl) {
  const before = expeditions().length;
  const ok = await startExpedition([], { lvl, mods: ["ventos", "blindados"], seed: 4242 + lvl });
  check(`expedi\xE7\xE3o Nv${lvl} montada`, ok && expeditions().length === before + 1);
  const e = expeditions()[expeditions().length - 1];
  if (!e) return;
  const dim2 = world28.getDimension(DIM_EXP);
  await withArea(dim2, "teste_exp", { x: e.origin.x, y: e.origin.y, z: e.origin.z }, { x: e.origin.x + 80, y: e.origin.y + 10, z: e.origin.z + 80 }, async () => {
    let roomsOk = 0;
    for (const r of e.rooms) {
      const o = { x: e.origin.x + r.i * 16, y: e.origin.y, z: e.origin.z + r.j * 16 };
      const wall = dim2.getBlock({ x: o.x, y: o.y + 6, z: o.z + 3 });
      const inner = dim2.getBlock({ x: o.x + 3, y: o.y + 5, z: o.z + 3 });
      if (wall && !wall.isAir && inner?.isAir) roomsOk++;
      if (r.type === "descanso") check("fogueira na sala de descanso", dim2.getBlock({ x: o.x + 8, y: o.y + 1, z: o.z + 8 })?.typeId === "minecraft:campfire");
      if (r.type === "puzzle") check("3 alavancas no puzzle", (r.levers ?? []).every((l) => dim2.getBlock(l)?.typeId === "minecraft:lever"));
      if (r.type === "tesouro") {
        check("ba\xFA na sala de tesouro", dim2.getBlock({ x: o.x + 8, y: o.y + 1, z: o.z + 8 })?.typeId === "minecraft:chest");
        check("ba\xFA de tesouro \xE9 compartilhado", isSharedChest({ x: o.x + 8, y: o.y + 1, z: o.z + 8 }));
      }
    }
    check(`paredes e interior das ${e.rooms.length} salas`, roomsOk === e.rooms.length, `${roomsOk}/${e.rooms.length}`);
    const sym = { entrada: "E", combate: "C", elite: "X", plataformas: "P", armadilha: "A", puzzle: "?", tesouro: "$", descanso: "F", guardiao: "G" };
    for (let j = 0; j < 5; j++) {
      let line2 = "";
      for (let i = 0; i < 5; i++) line2 += e.grid.get(`${i},${j}`) ? sym[e.grid.get(`${i},${j}`).type] : ".";
      log("   mapa " + line2);
    }
  });
}
async function testBoss() {
  const flagBefore = worldGet("zefira_derrotada", false);
  const cdBefore = worldGet("zefira_cd", 0);
  worldSet("zefira_cd", 0);
  const dim2 = arqDim();
  await withArea(dim2, "teste_boss", { x: TRONO.c.x - 24, y: TRONO.c.y - 2, z: TRONO.c.z - 24 }, { x: TRONO.c.x + 24, y: TRONO.c.y + 10, z: TRONO.c.z + 24 }, async () => {
    despawnBoss();
    worldSet("zefira_derrotada", false);
    await wait2(2);
    check("Z\xE9fira invocada", summonZefira());
    await wait2(4);
    const st = bossState();
    if (!st) return check("estado do boss", false);
    const e = st.e;
    const h = e.getComponent("minecraft:health");
    check("vida base 300", Math.round(h.effectiveMax) === 300, String(h.effectiveMax));
    const hit = async (frac) => {
      e.applyDamage(h.effectiveMax * frac, { cause: "override" });
      await wait2(6);
    };
    await hit(0.36);
    check("fase 2 em <66%", st.phase === 2, `fase ${st.phase}, vida ${h.currentValue.toFixed(0)}`);
    const adds = dim2.getEntities({ tags: ["zefira_add"] });
    check("2 Brisantes invocados na fase 2", adds.length === 2, String(adds.length));
    const hpShield = h.currentValue;
    await hit(0.2);
    check("escudo: imune com Brisantes vivos", Math.abs(h.currentValue - hpShield) < 0.01, `${hpShield.toFixed(0)} \u2192 ${h.currentValue.toFixed(0)}`);
    adds[0].teleport({ x: TRONO.c.x + 40, y: TRONO.c.y + 2, z: TRONO.c.z });
    await wait2(6);
    check("Brisante que foge volta para a arena", distXZ(adds[0].location, TRONO.c) < 22, distXZ(adds[0].location, TRONO.c).toFixed(1));
    for (const a of adds) a.kill();
    await wait2(6);
    check("escudo cai sem Brisantes", !st.addsAlive);
    await hit(0.35);
    check("fase 3 em <33%", st.phase === 3, `fase ${st.phase}`);
    let died = false;
    const sub2 = world28.afterEvents.entityDie.subscribe((ev) => {
      if (ev.deadEntity.typeId === "fendas:zefira") died = true;
    });
    e.applyDamage(9999, { cause: "override" });
    await wait2(10);
    world28.afterEvents.entityDie.unsubscribe(sub2);
    check("Z\xE9fira morre e dispara recompensas", died && !bossState());
    check("bandeira de Era registrada na vit\xF3ria", worldGet("zefira_derrotada", false));
    worldSet("zefira_cd", 0);
    check("reinvoca\xE7\xE3o", summonZefira());
    await wait2(4);
    const st2 = bossState();
    if (st2) {
      st2.e.applyDamage(st2.e.getComponent("minecraft:health").effectiveMax * 0.4, { cause: "override" });
      await wait2(6);
    }
    await wait2(230);
    check("sem ningu\xE9m vivo na arena: Z\xE9fira some", !bossState() && dim2.getEntities({ type: "fendas:zefira" }).length === 0);
    check("\u2026e leva os Brisantes junto", dim2.getEntities({ tags: ["zefira_add"] }).length === 0, String(dim2.getEntities({ tags: ["zefira_add"] }).length));
  });
  worldSet("zefira_derrotada", flagBefore);
  worldSet("zefira_cd", cdBefore);
}
async function runSelfTest(what) {
  fails = 0;
  const all = what === "" || what === "tudo";
  log(`===== AUTOTESTE (${what || "tudo"}) =====`);
  if (what === "debug") {
    const tam = world28.tickingAreaManager;
    log("ticking:", tam.chunkCount, "/", tam.maxChunkCount, JSON.stringify(tam.getAllTickingAreas().map((t) => t.identifier)));
    log("arq_gen:", worldGet("arq_gen", 0), "pads:", worldGet("arq_pads", []).length);
    return;
  }
  if (what.startsWith("ta ")) {
    const [x, z, r, y0, y1] = what.split(" ").slice(1).map(Number);
    const tam = world28.tickingAreaManager;
    const dim2 = arqDim();
    const id = "dbg_" + system31.currentTick;
    const opts = { dimension: dim2, from: { x: x - r, y: y0, z: z - r }, to: { x: x + r, y: y1, z: z + r } };
    log("dbg cap", tam.hasCapacity(opts));
    let done = false;
    tam.createTickingArea(id, opts).then(() => {
      done = true;
      log("dbg resolvido");
    }, (e) => log("dbg rejeitado", String(e)));
    for (let i = 0; i < 12; i++) {
      await wait2(20);
      const ta = tam.getTickingArea(id);
      const corners = [[x - r, z - r], [x + r, z - r], [x - r, z + r], [x + r, z + r], [x, z]].map(([a, b]) => dim2.isChunkLoaded({ x: a, y: 100, z: b }) ? 1 : 0).join("");
      log("dbg t", i, "full", ta?.isFullyLoaded, "chunks", ta?.chunkCount, "cantos", corners, "done", done);
      if (done) break;
    }
    tam.removeTickingArea(id);
    return;
  }
  try {
    if (all || what === "defs") await testDefs();
    if (all || what === "gerar") await testGen();
    if (all || what === "mobs") await testMobs();
    if (all || what.startsWith("exp")) await testExp(parseInt(what.split(" ")[1] ?? "4") || 4);
    if (all || what === "boss") await testBoss();
  } catch (e) {
    fails++;
    log("ERRO NO TESTE:", String(e), e?.stack ?? "");
  }
  log(`===== AUTOTESTE ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

// src/main.ts
system32.beforeEvents.startup.subscribe((ev) => {
  const cr = ev.customCommandRegistry;
  cr.registerCommand(
    { name: "fendas:menu", description: "Abre o Di\xE1rio do Andarilho", permissionLevel: CommandPermissionLevel.Any },
    (origin) => {
      const p = origin.sourceEntity;
      if (p?.typeId === "minecraft:player") system32.run(() => void openDiario(p));
      return { status: CustomCommandStatus.Success };
    }
  );
  cr.registerCommand(
    { name: "fendas:arquipelago", description: "Viaja ao Arquip\xE9lago Celeste (admin)", permissionLevel: CommandPermissionLevel.GameDirectors, cheatsRequired: false },
    (origin) => {
      const p = origin.sourceEntity;
      if (p?.typeId === "minecraft:player") system32.run(() => void goArq(p));
      return { status: CustomCommandStatus.Success };
    }
  );
  cr.registerCommand(
    {
      name: "fendas:vitrine",
      description: "Mostra os efeitos visuais do Fendas",
      permissionLevel: CommandPermissionLevel.Any,
      cheatsRequired: false,
      optionalParameters: [{ name: "efeito", type: CustomCommandParamType.String }]
    },
    (origin, efeito) => {
      const p = origin.sourceEntity;
      if (p?.typeId === "minecraft:player") system32.run(() => runVitrine(p, efeito ?? ""));
      return { status: CustomCommandStatus.Success };
    }
  );
  const asPlayer = (origin, fn) => {
    const p = origin.sourceEntity;
    if (p?.typeId !== "minecraft:player") return { status: CustomCommandStatus.Failure, message: "Use dentro do jogo." };
    system32.run(() => fn(p));
    return { status: CustomCommandStatus.Success };
  };
  cr.registerCommand(
    {
      name: "fendas:nivel",
      description: "Define seu n\xEDvel do Fendas (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [{ name: "nivel", type: CustomCommandParamType.Integer }]
    },
    (origin, lvl) => asPlayer(origin, (p) => {
      const d = getData(p);
      const target = Math.max(1, Math.min(levelCap(), Math.floor(lvl)));
      if (target <= d.lvl) {
        d.lvl = target;
        d.xp = 0;
        d.pts = Math.max(0, 2 * (target - 1) - Object.values(d.bonus).reduce((s, v) => s + v, 0));
        markDirty(p);
        applyVigor(p);
        msg(p, `\xA7eN\xEDvel definido: ${target}`);
        return;
      }
      let need = -d.xp;
      for (let l = d.lvl; l < target; l++) need += xpToNext(l);
      const rest = d.rest;
      d.rest = 0;
      addXp(p, need, "admin");
      d.rest = rest;
      markDirty(p);
    })
  );
  cr.registerCommand(
    {
      name: "fendas:recarregar",
      description: "Zera recargas e enche stamina/mana (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false
    },
    (origin) => asPlayer(origin, (p) => {
      const r = getRT(p);
      const d = getData(p);
      r.cd.clear();
      r.st = maxSt(d);
      r.mp = maxMp(d);
      r.exhaustedUntil = 0;
      p.onScreenDisplay.setActionBar("\xA7aRecargas zeradas, stamina e mana cheias");
    })
  );
  cr.registerCommand(
    { name: "fendas:classe", description: "Troca de classe de gra\xE7a (admin, teste)", permissionLevel: CommandPermissionLevel.GameDirectors, cheatsRequired: false },
    (origin) => asPlayer(origin, (p) => void classMenu(p, true))
  );
  cr.registerCommand(
    { name: "fendas:raca", description: "Troca de povo de gra\xE7a (admin, teste)", permissionLevel: CommandPermissionLevel.GameDirectors, cheatsRequired: false },
    (origin) => asPlayer(origin, (p) => void adminRaceMenu(p))
  );
  cr.registerCommand(
    { name: "fendas:animteste", description: "Testa as anima\xE7\xF5es pr\xF3prias (diagn\xF3stico)", permissionLevel: CommandPermissionLevel.Any, cheatsRequired: false },
    (origin) => asPlayer(origin, (p) => {
      const run = (c) => () => void p.runCommand(c);
      const pose = (k) => () => {
        actNow.set(p.id, { name: `calib_${k}`, start: system32.currentTick, until: system32.currentTick + 125 });
        p.runCommand(`playanimation @s animation.fendas.calib_${k} none 0.1 "query.anim_time > 5.8" fendas_act`);
        showTitle(p, `\xA7e${k.toUpperCase()}`, { fadeInDuration: 0, stayDuration: 100, fadeOutDuration: 10, subtitle: "\xA77para onde a l\xE2mina aponta?" });
      };
      const seq = [
        ["\xA7eA\xA7f arma no ombro?", pose("a")],
        ["\xA7eB\xA7f arma no ombro?", pose("b")],
        ["\xA7eC\xA7f arma no ombro?", pose("c")],
        ["\xA7eD\xA7f arma no ombro?", pose("d")],
        ["\xA7eE\xA7f arma no ombro?", pose("e")],
        ["\xA7eF\xA7f arma no ombro?", pose("f")]
      ];
      seq.forEach(
        ([label, fn], i) => system32.runTimeout(() => {
          try {
            p.sendMessage(`\xA77[${i + 1}/${seq.length}] ${label}`);
            fn();
          } catch (e) {
            p.sendMessage(`\xA7c  erro: ${String(e)}`);
          }
        }, 20 + i * 130)
      );
      p.sendMessage("\xA77Segure uma espada, fique parado em 3\xAA pessoa e me diga, em cada letra (A\u2013F), para onde a l\xE2mina aponta.");
    })
  );
  cr.registerCommand(
    {
      name: "fendas:xp",
      description: "D\xE1 XP do Fendas (admin)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [{ name: "quantidade", type: CustomCommandParamType.Integer }]
    },
    (origin, amount) => {
      const p = origin.sourceEntity;
      if (p?.typeId === "minecraft:player") system32.run(() => addXp(p, amount, "admin"));
      return { status: CustomCommandStatus.Success };
    }
  );
  cr.registerCommand(
    {
      name: "fendas:reskin",
      description: "Reconverte os blocos antigos do Arquip\xE9lago para o palete celeste (admin)",
      permissionLevel: CommandPermissionLevel.Admin,
      cheatsRequired: false
    },
    (origin) => {
      const p = origin.sourceEntity;
      const say = (s) => {
        log(s);
        if (p?.typeId === "minecraft:player") msg(p, s);
      };
      system32.run(() => void reskinArchipelago(say));
      return { status: CustomCommandStatus.Success };
    }
  );
  cr.registerCommand(
    {
      name: "fendas:locais",
      description: "Lista s\xEDtios de estruturas gerados e candidatos (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      optionalParameters: [{ name: "tipo", type: CustomCommandParamType.String }]
    },
    (origin, tipo) => {
      const p = origin.sourceEntity;
      if (p?.typeId !== "minecraft:player") return { status: CustomCommandStatus.Failure, message: "Use dentro do jogo." };
      system32.run(() => void listarLocais(p, tipo ?? ""));
      return { status: CustomCommandStatus.Success };
    }
  );
  cr.registerCommand(
    {
      name: "fendas:irpara",
      description: "Teleporta pro s\xEDtio mais pr\xF3ximo do tipo (gera se s\xF3 for candidato) (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [{ name: "tipo", type: CustomCommandParamType.String }]
    },
    (origin, tipo) => {
      const p = origin.sourceEntity;
      if (p?.typeId !== "minecraft:player") return { status: CustomCommandStatus.Failure, message: "Use dentro do jogo." };
      system32.run(() => void irParaLocal(p, tipo));
      return { status: CustomCommandStatus.Success };
    }
  );
  cr.registerCommand(
    {
      name: "fendas:invocar",
      description: "Invoca um dos 12 inimigos do Mundo Vivo na sua frente (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      mandatoryParameters: [{ name: "inimigo", type: CustomCommandParamType.String }]
    },
    (origin, inimigo) => {
      const p = origin.sourceEntity;
      if (p?.typeId !== "minecraft:player") return { status: CustomCommandStatus.Failure, message: "Use dentro do jogo." };
      system32.run(() => invocarInimigo(p, inimigo));
      return { status: CustomCommandStatus.Success };
    }
  );
});
function onJoin(p) {
  const d = getData(p);
  const hours = (Date.now() - d.lastSeen) / 36e5;
  if (hours > 0.25) {
    d.rest = Math.min(1500, d.rest + Math.floor(hours * 50));
    markDirty(p);
  }
  const r = getRT(p);
  r.st = maxSt(d);
  r.mp = maxMp(d);
  r.vigorApplied = -1;
  applyVigor(p);
  ensureDaily(p);
  starterKit(p);
  migrate2(p);
  if (d.rest > 0) msg(p, `\xA7dXP de descanso: +${Math.floor(d.rest)} \xA77(dobra o XP ganho at\xE9 acabar)`);
}
var techAt = /* @__PURE__ */ new Map();
function tryTech(p) {
  const hs = handSet(p);
  if (!hs || !getData(p).cls) return false;
  const empty = !p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot11.Mainhand);
  if (!(hs.set === "arma" && !nativeUse(hs.kind)) && !(empty && (hs.set === "cajado" || hs.set === "selo"))) return false;
  if ((techAt.get(p.id) ?? 0) > system32.currentTick) return true;
  techAt.set(p.id, system32.currentTick + 6);
  system32.run(() => p.isSneaking ? cycleAbility(p) : castSelected(p));
  return true;
}
function onItemUse(p, typeId) {
  const d = getData(p);
  switch (typeId) {
    case "fendas:emblema":
      if (!d.race) void firstRaceMenu(p);
      else if (!d.cls) void classMenu(p);
      else if (p.isSneaking) cycleAbility(p);
      else castSelected(p);
      break;
    case "fendas:diario":
      void openDiario(p);
      break;
    case "fendas:pergaminho": {
      const inv = p.getComponent("minecraft:inventory")?.container;
      const it = inv?.getItem(p.selectedSlotIndex);
      const id = scrollSkill(it);
      if (!id || !ABILITIES.get(id)) break;
      if (learn(p, id)) {
        if (it.amount > 1) {
          it.amount--;
          inv.setItem(p.selectedSlotIndex, it);
        } else inv.setItem(p.selectedSlotIndex, void 0);
        showTitle(p, "\xA7eHabilidade aprendida", { subtitle: `\xA7f${ABILITIES.get(id).name}`, fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
        sound(p.dimension, "random.levelup", p.location, 0.6, 1.4);
        const miss = missingReq(p, id);
        if (miss.length) msg(p, `\xA77Para usar: \xA7c${miss.join(", ")}`);
        else msg(p, "\xA77Gerencie suas habilidades ativas no \xA7fDi\xE1rio \u2192 Habilidades e Mem\xF3ria\xA77.");
      } else msg(p, "\xA77Voc\xEA j\xE1 conhece essa habilidade.");
      break;
    }
    case "fendas:cajado_aprendiz":
    case "fendas:cajado_erudito":
    case "fendas:cajado_tormenta":
    case "fendas:cajado_ventania":
    case "fendas:selo_sagrado":
    case "fendas:selo_aurora":
    case "fendas:selo_eclipse":
      if (!d.cls) void classMenu(p);
      else if (p.isSneaking) cycleAbility(p);
      else castSelected(p);
      break;
    default: {
      const hs = handSet(p);
      if (hs?.set !== "arma" || !d.cls) break;
      if (nativeUse(hs.kind)) {
        if (p.isSneaking) castSelected(p);
      } else tryTech(p);
      break;
    }
    case "fendas:cinza_guerra": {
      const it = p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex);
      const id = ashSkill(it);
      if (id && ABILITIES.get(id)) void ashMenu(p, id);
      break;
    }
    case "fendas:pedra_memoria": {
      const dd = getData(p);
      if ((dd.memStones ?? 0) >= MAX_STONES) {
        msg(p, "\xA77Sua mem\xF3ria j\xE1 est\xE1 no limite das Pedras.");
        break;
      }
      const inv = p.getComponent("minecraft:inventory")?.container;
      const it = inv?.getItem(p.selectedSlotIndex);
      if (!it || it.typeId !== "fendas:pedra_memoria") break;
      if (it.amount > 1) {
        it.amount--;
        inv.setItem(p.selectedSlotIndex, it);
      } else inv.setItem(p.selectedSlotIndex, void 0);
      dd.memStones = (dd.memStones ?? 0) + 1;
      markDirty(p);
      showTitle(p, "\xA7bMem\xF3ria ampliada", { subtitle: `\xA77+1 vaga de habilidade (${dd.memStones}/${MAX_STONES})`, fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
      break;
    }
    case "fendas:fragmento_fenda": {
      const dim2 = p.dimension.id;
      if (dim2 === DIM_ARQ) goHome(p);
      else if (dim2 === DIM_EXP) msg(p, "\xA77Dentro das ru\xEDnas o Fragmento n\xE3o funciona. Use o portal azul da entrada.");
      else void goArq(p);
      break;
    }
  }
}
function distXZflat(x1, z1, x2, z2) {
  return Math.hypot(x1 - x2, z1 - z2);
}
async function listarLocais(p, filtroTipo) {
  const incluirForce = filtroTipo === "forcados" || filtroTipo === "todos";
  const tipoReal = incluirForce ? "" : filtroTipo;
  let sites = structureSites({ includeForce: incluirForce }).filter((s) => !tipoReal || s.type === tipoReal);
  const dedup = /* @__PURE__ */ new Map();
  for (const s of sites) {
    const x = s.center?.x ?? s.cx;
    const z = s.center?.z ?? s.cz;
    const k = `${s.type}:${Math.round(x / 40)}:${Math.round(z / 40)}`;
    const prev = dedup.get(k);
    if (!prev || s.status === "done" && prev.status !== "done") dedup.set(k, s);
  }
  sites = [...dedup.values()];
  if (!sites.length) {
    msg(p, filtroTipo ? `\xA77Nenhum s\xEDtio de "${filtroTipo}" explorado ainda.` : "\xA77Nenhum s\xEDtio explorado ainda (ande pelo mundo pra gerar candidatos).");
    return;
  }
  const rows = sites.map((s) => {
    const x = s.center?.x ?? s.cx;
    const z = s.center?.z ?? s.cz;
    const dist2 = Math.round(distXZflat(p.location.x, p.location.z, x, z));
    const coords = s.center ? `${Math.round(s.center.x)},${Math.round(s.center.y)},${Math.round(s.center.z)}` : `~${Math.round(x)},?,${Math.round(z)} (candidato)`;
    return { line: `\xA7e${s.type}\xA7f [${s.status}] @ ${coords} \xA77(${dist2}m)`, dist: dist2 };
  }).sort((a, b) => a.dist - b.dist);
  msg(p, `\xA76-- ${rows.length} s\xEDtio(s)${filtroTipo ? ` de "${filtroTipo}"` : ""} --`);
  for (const r of rows.slice(0, 40)) msg(p, r.line);
  if (rows.length > 40) msg(p, `\xA77(+${rows.length - 40} n\xE3o exibidos \u2014 filtre por tipo)`);
}
async function irParaLocal(p, tipo) {
  const known = registeredTypeIds();
  if (!known.includes(tipo)) {
    msg(p, `\xA7ctipo desconhecido "${tipo}". V\xE1lidos: \xA77${known.join(", ")}`);
    return;
  }
  const sites = structureSites().filter((s) => s.type === tipo);
  if (!sites.length) {
    msg(p, `\xA7cnenhum s\xEDtio de "${tipo}" conhecido ainda (ningu\xE9m chegou perto o bastante pra gerar um candidato nessa regi\xE3o).`);
    return;
  }
  let best = sites[0];
  let bd = Infinity;
  for (const s of sites) {
    const x = s.center?.x ?? s.cx;
    const z = s.center?.z ?? s.cz;
    const d = distXZflat(p.location.x, p.location.z, x, z);
    if (d < bd) {
      bd = d;
      best = s;
    }
  }
  let center = best.center;
  if (!center) {
    msg(p, `\xA77Gerando "${tipo}" (era s\xF3 candidato)...`);
    center = await forceGenerateStructure(tipo, { x: best.cx, y: p.location.y, z: best.cz });
    if (!center) {
      msg(p, `\xA7cfalha ao gerar "${tipo}" (\xE1rea n\xE3o carregou a tempo \u2014 tente de novo perto do local).`);
      return;
    }
  }
  const safeY = findSafeStandY(p.dimension, Math.round(center.x), Math.round(center.z), Math.round(center.y));
  const dest = { x: center.x, y: (safeY ?? Math.round(center.y)) + 0.1, z: center.z };
  try {
    p.teleport(dest, { dimension: p.dimension });
    msg(p, `\xA7aTeleportado para ${tipo} @ ${Math.round(dest.x)},${Math.round(dest.y)},${Math.round(dest.z)}`);
  } catch (e) {
    msg(p, `\xA7cfalha ao teleportar: ${String(e)}`);
  }
}
function invocarInimigo(p, inimigo) {
  if (!ENEMY_KINDS.includes(inimigo)) {
    msg(p, `\xA7cinimigo desconhecido "${inimigo}". V\xE1lidos: \xA77${ENEMY_KINDS.join(", ")}`);
    return;
  }
  try {
    const dir = p.getViewDirection();
    const loc = { x: p.location.x + dir.x * 3, y: p.location.y, z: p.location.z + dir.z * 3 };
    spawnTestEnemy(inimigo, p.dimension, loc);
    msg(p, `\xA7aInvocado: ${inimigo}`);
  } catch (e) {
    msg(p, `\xA7cfalha ao invocar: ${String(e)}`);
  }
}
var started = false;
function start() {
  if (started) return;
  started = true;
  startCombat();
  startProjectiles();
  startVfx();
  startVitrine();
  startSoulbound();
  startOficios();
  startCameraSystem();
  startLockOn();
  startLights();
  startSantuarioNpcs();
  startAto1();
  startWeaponFx();
  startReactions();
  startAbilities();
  startMobs();
  startRealm();
  startLairs();
  startBoss();
  startExpeditions();
  startQuests();
  startChains();
  startPlacement();
  startVillages();
  startEnemyAi();
  startEnemySpawning();
  startAmbient();
  startStructureSystems();
  world29.afterEvents.playerSpawn.subscribe((ev) => {
    if (ev.initialSpawn) onJoin(ev.player);
    else {
      getRT(ev.player).vigorApplied = -1;
      applyVigor(ev.player);
    }
  });
  world29.beforeEvents.playerLeave.subscribe((ev) => {
    const p = ev.player;
    const d = getData(p);
    d.lastSeen = Date.now();
    const id = p.id;
    try {
      p.setDynamicProperty("fendas:p", JSON.stringify(d));
    } catch {
    }
    system32.run(() => {
      forget(id);
      dropRT(id);
    });
  });
  const NO_TECH_BLOCK = /log|wood|stem|hyphae|copper|chest|door|gate|button|lever|barrel|crafting|furnace|smoker|bed|anvil|table|bell|shulker|hopper|dispenser|dropper|loom|grindstone|stonecutter|lectern|brewing|composter|cauldron|beacon|noteblock|repeater|comparator|jukebox|sign|campfire|anchor|lodestone|crafter|vault|spawner|frame|pot|shelf|bookshelf/;
  world29.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    if (!ev.isFirstEvent) return;
    if (NO_TECH_BLOCK.test(ev.block.typeId)) return;
    tryTech(ev.player);
  });
  world29.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    if (ev.target.typeId.startsWith("fendas:npc") || ev.target.typeId === "minecraft:villager_v2" || ev.target.typeId === "minecraft:wandering_trader") return;
    if (tryTech(ev.player)) ev.cancel = true;
  });
  world29.afterEvents.itemUse.subscribe((ev) => {
    const id = ev.itemStack?.typeId;
    if (id) onItemUse(ev.source, id);
  });
  world29.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    if (!ev.isFirstEvent) return;
    const b = ev.block;
    const dim2 = b.dimension.id;
    const p = ev.player;
    if (dim2 === DIM_ARQ) {
      const at = (q) => b.x === q.x && b.y === q.y && b.z === q.z;
      let action;
      if (at(BOARD_POS)) action = () => void questList(p, true);
      else if (at(ALTAR_POS)) action = () => void altarMenu(p);
      else if (at(SHOP_POS)) action = () => void shopMenu(p);
      else if (isBellAt(dim2, b.x, b.y, b.z)) action = () => void summonZefira(p);
      if (action) {
        ev.cancel = true;
        system32.run(action);
        return;
      }
    }
  });
  world29.afterEvents.projectileHitEntity.subscribe((ev) => {
    const src = ev.source;
    if (src?.typeId !== "minecraft:player") return;
    const target = ev.getEntityHit()?.entity;
    if (!alive(target)) return;
    try {
      const bow = src.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot11.Mainhand);
      if (!bow?.getLore().some((l) => l.includes("fendas:arco"))) return;
      const dir = norm(sub(target.location, src.location));
      target.applyKnockback({ x: dir.x * 1.4, z: dir.z * 1.4 }, 0.3);
    } catch {
    }
  });
  system32.afterEvents.scriptEventReceive.subscribe((ev) => {
    if (ev.id === "fendas:teste") void runSelfTest(ev.message.trim());
    if (ev.id === "fendas:salvar") flushDirty();
  });
  system32.runInterval(() => flushDirty(), 200);
  for (const p of world29.getAllPlayers()) onJoin(p);
  log("Fendas v0.5 carregado.");
}
world29.afterEvents.worldLoad.subscribe(() => start());
export {
  invocarInimigo,
  irParaLocal,
  listarLocais,
  saveData
};
