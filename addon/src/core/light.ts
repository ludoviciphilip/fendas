// ======================= LUZ DINÂMICA (v0.7) =======================
// Blocos de luz invisíveis colocados por script no AR (nunca substitui outro bloco) e retirados logo depois.
// Ilumina o cenário de verdade: arma encantada, tocha na mão, magias, impactos.
// Segurança: só ocupa blocos de ar; só remove se ainda for bloco de luz; lista persistida no mundo
// para limpar luzes órfãs se o servidor cair.
import { VARINHAS } from "../magia/varinhas_dados";
import { maoEsquerda } from "../build/scaling";
import { AUREOLAS } from "../realm/aureolas_dados";
import { BlockPermutation, BlockTypes, Dimension, EquipmentSlot, Player, Vector3, system, world } from "@minecraft/server";

const MAX_LIGHTS = 220;
const PROP = "fendas:lights";

interface Lit {
  dim: Dimension;
  x: number;
  y: number;
  z: number;
  level: number;
  until: number; // tick em que apaga (Infinity = controlado por quem acendeu)
}
const lights = new Map<string, Lit>();
let perm: ((lvl: number) => BlockPermutation | undefined) | undefined;
let dirty = false;

function resolvePerm() {
  if (perm) return perm;
  const cache = new Map<number, BlockPermutation | undefined>();
  const flat = !!BlockTypes.get("minecraft:light_block_15");
  perm = (lvl: number) => {
    const L = Math.max(1, Math.min(15, Math.round(lvl)));
    if (cache.has(L)) return cache.get(L);
    let p: BlockPermutation | undefined;
    try {
      p = flat ? BlockPermutation.resolve(`minecraft:light_block_${L}`) : BlockPermutation.resolve("minecraft:light_block", { block_light_level: L } as any);
    } catch {
      p = undefined;
    }
    cache.set(L, p);
    return p;
  };
  return perm;
}
const isLight = (id: string) => id === "minecraft:light_block" || id.startsWith("minecraft:light_block_");
const keyOf = (dim: Dimension, x: number, y: number, z: number) => `${dim.id}|${x}|${y}|${z}`;

/** acende (ou reforça) uma luz por `ticks`; devolve a chave usada ou undefined se não coube */
export function lightAt(dim: Dimension, pos: Vector3, level: number, ticks: number): string | undefined {
  const x = Math.floor(pos.x),
    y = Math.floor(pos.y),
    z = Math.floor(pos.z);
  const k = keyOf(dim, x, y, z);
  const t = system.currentTick;
  const cur = lights.get(k);
  if (cur) {
    cur.until = Math.max(cur.until, t + ticks);
    if (level > cur.level) {
      const p = resolvePerm()(level);
      try {
        const b = dim.getBlock({ x, y, z });
        if (p && b && isLight(b.typeId)) {
          b.setPermutation(p);
          cur.level = level;
        }
      } catch {}
    }
    return k;
  }
  if (lights.size >= MAX_LIGHTS) return undefined;
  try {
    const b = dim.getBlock({ x, y, z });
    if (!b || !b.isAir) return undefined;
    const p = resolvePerm()(level);
    if (!p) return undefined;
    b.setPermutation(p);
    lights.set(k, { dim, x, y, z, level, until: t + ticks });
    dirty = true;
    return k;
  } catch {
    return undefined;
  }
}
/** acende no primeiro bloco de ar perto de `pos` (pos, acima, abaixo) */
export function lightNear(dim: Dimension, pos: Vector3, level: number, ticks: number) {
  for (const dy of [0, 1, -1]) {
    const k = lightAt(dim, { x: pos.x, y: pos.y + dy, z: pos.z }, level, ticks);
    if (k) return k;
  }
  return undefined;
}
/** clarão: luz forte por poucos ticks */
export const flash = (dim: Dimension, pos: Vector3, level = 15, ticks = 3) => lightNear(dim, pos, level, ticks);

function remove(k: string, L: Lit) {
  lights.delete(k);
  dirty = true;
  try {
    const b = L.dim.getBlock({ x: L.x, y: L.y, z: L.z });
    if (b && isLight(b.typeId)) b.setType("minecraft:air");
  } catch {}
}

// ---------------- luz que acompanha o jogador ----------------
const HELD: Record<string, number> = {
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
  "minecraft:nether_star": 12,
  // catalisadores: a luz acompanha a força
  ...Object.fromEntries(VARINHAS.map((v) => [v.id, v.luz])),
  "fendas:cajado_aprendiz": 7,
  "fendas:selo_sagrado": 8,
  "fendas:cajado_erudito": 10,
  "fendas:cajado_tormenta": 11,
  "fendas:cajado_ventania": 9,
  "fendas:cajado_ossos": 10,
  "fendas:cajado_familiares": 9,
  "fendas:selo_aurora": 11,
  "fendas:selo_eclipse": 9,
};
/** nível de luz por estilo de encantamento (weaponfx) — preenchido por quem chama setWeaponLight */
let weaponLight: (p: Player) => number = () => 0;
export function setWeaponLight(fn: (p: Player) => number) {
  weaponLight = fn;
}
function heldLevel(p: Player): number {
  let lvl = 0;
  try {
    const eq = p.getComponent("minecraft:equippable");
    for (const it of [eq?.getEquipment(EquipmentSlot.Mainhand), maoEsquerda(p)]) {
      if (it) lvl = Math.max(lvl, HELD[it.typeId] ?? 0);
    }
  } catch {}
  try {
    if (AUREOLAS.has(p.getProperty("fendas:arm_elmo") as number)) lvl = Math.max(lvl, 10);
  } catch {}
  return Math.max(lvl, weaponLight(p));
}
const follow = new Map<string, string>(); // jogador → chave da luz atual

export function startLights() {
  // limpa luzes órfãs (servidor caiu com luzes acesas)
  system.runTimeout(() => {
    try {
      const raw = world.getDynamicProperty(PROP);
      if (typeof raw === "string" && raw.length) {
        let n = 0;
        for (const k of raw.split(";")) {
          const [dimId, xs, ys, zs] = k.split("|");
          try {
            const dim = world.getDimension(dimId);
            const b = dim.getBlock({ x: +xs, y: +ys, z: +zs });
            if (b && isLight(b.typeId)) {
              b.setType("minecraft:air");
              n++;
            }
          } catch {}
        }
        if (n) console.warn(`[Fendas] luz dinâmica: ${n} luz(es) órfã(s) removida(s)`);
      }
      world.setDynamicProperty(PROP, "");
    } catch {}
  }, 40);

  system.runInterval(() => {
    const t = system.currentTick;
    // jogadores: a cada 2 ticks
    if (t % 2 === 0) {
      for (const p of world.getAllPlayers()) {
        const lvl = p.isValid ? heldLevel(p) : 0;
        const old = follow.get(p.id);
        if (!lvl) {
          if (old) {
            const L = lights.get(old);
            if (L) L.until = t; // apaga no próximo passo
            follow.delete(p.id);
          }
          continue;
        }
        const h = p.getHeadLocation();
        const k = lightNear(p.dimension, { x: h.x, y: h.y - 0.6, z: h.z }, lvl, 6);
        if (k && k !== old) {
          const L = old ? lights.get(old) : undefined;
          if (L) L.until = t + 2; // sobrepõe 2 ticks: sem piscar ao andar
          follow.set(p.id, k);
        } else if (k) {
          const L = lights.get(k);
          if (L) L.until = t + 6;
        }
      }
    }
    // apaga as vencidas
    for (const [k, L] of lights) if (t >= L.until) remove(k, L);
    if (dirty && t % 20 === 0) {
      dirty = false;
      try {
        const s = [...lights.keys()].join(";");
        world.setDynamicProperty(PROP, s.length < 30000 ? s : "");
      } catch {}
    }
  }, 1);
  world.afterEvents.playerLeave.subscribe((ev) => follow.delete(ev.playerId));
}

/** apaga tudo (usado ao recarregar scripts) */
export function clearAllLights() {
  for (const [k, L] of lights) remove(k, L);
}
export const activeLights = () => lights.size;
