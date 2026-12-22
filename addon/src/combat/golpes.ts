// Golpes especiais por tipo de arma (0.13): correndo, depois da esquiva e carregado; e o alcance de cada tipo.
// O Minecraft só acerta no clique e até uns 3 blocos. Aqui, no momento do impacto da animação, o mod procura quem está
// na frente dentro do alcance da arma, se o clique não acertou ninguém. Um tipo novo só precisa de uma linha em TIPOS.
import { Entity, EquipmentSlot, ItemStack, Player, system, world } from "@minecraft/server";
import { COL, dealDamage, enemiesNear, fx, log, now, sound } from "../core/util";
import { weaponKind } from "../build/scaling";
import { actNow } from "./anim";
import { aimDir, lockTarget } from "./lockon";
import { RT, exhausted, getRT } from "./state";

export type Tipo = "correndo" | "esquiva" | "carregado";
export interface Especial {
  act: string;
  mult: number;
  postura: number;
  custo: number;
  alcance: number;
  /** ticks do clique até o impacto na animação */
  impacto: number;
  /** passo à frente, só no chão */
  avanco: number;
  /** meio ângulo do golpe, em graus */
  abertura: number;
  /** quanto do dano os outros inimigos na frente recebem */
  area?: number;
}
interface TipoArma {
  alcance: number;
  /** ticks até o impacto do golpe leve e do pesado */
  impacto: [leve: number, pesado: number];
  especiais: Partial<Record<Tipo, Especial>>;
}
export const TIPOS: Record<string, TipoArma> = {
  sword: {
    alcance: 3.6,
    impacto: [3, 6],
    especiais: {
      correndo: { act: "s_run", mult: 1.35, postura: 20, custo: 18, alcance: 4.4, impacto: 6, avanco: 0.5, abertura: 35 },
      esquiva: { act: "s_dodge", mult: 1.25, postura: 14, custo: 10, alcance: 3.6, impacto: 4, avanco: 0.3, abertura: 50 },
      carregado: { act: "s_charged", mult: 2.3, postura: 60, custo: 38, alcance: 4.4, impacto: 7, avanco: 0.35, abertura: 45, area: 0.5 },
    },
  },
};
/** ticks agachado até a carga ficar pronta */
export const CARGA = 14;
const ESQUIVA: [number, number] = [5, 22]; // janela do contra-ataque, em ticks desde o começo da esquiva
const DANO: [RegExp, number][] = [[/netherite/, 9], [/diamond/, 8], [/iron/, 7], [/stone|copper/, 6], [/celeste/, 8], [/wooden|golden/, 5]];

export const mao = (p: Player): ItemStack | undefined => p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
/** dano do item, para o golpe que o próprio jogo não registrou */
export function danoBase(item: ItemStack | undefined): number {
  const id = item?.typeId ?? "";
  let d = DANO.find(([r]) => r.test(id))?.[1] ?? 4;
  try {
    d += 1.25 * (item?.getComponent("minecraft:enchantable")?.getEnchantment("sharpness")?.level ?? 0);
  } catch {}
  return d;
}
/** qual golpe especial sai agora */
export function qualEspecial(r: RT, fam: string, agachado: boolean, t: number): Especial | undefined {
  const E = TIPOS[fam]?.especiais;
  if (!E) return undefined;
  const desde = t - r.dodgeStartTick;
  if (E.esquiva && desde >= ESQUIVA[0] && desde <= ESQUIVA[1] && r.contraAtaque !== r.dodgeStartTick) {
    r.contraAtaque = r.dodgeStartTick; // um por esquiva
    return E.esquiva;
  }
  if (agachado) return r.carga >= CARGA ? E.carregado : undefined;
  return t - r.correuEm <= 3 ? E.correndo : undefined;
}

/** inimigos na frente, do mais perto ao mais longe, sem parede no meio */
export function naFrente(p: Player, alcance: number, abertura: number): Entity[] {
  const o = p.getHeadLocation();
  const m = aimDir(p);
  const l = Math.hypot(m.x, m.z) || 1;
  const cos = Math.cos((abertura * Math.PI) / 180);
  return enemiesNear(p.dimension, p.location, alcance + 2)
    .map((e) => {
      const dx = e.location.x - o.x, dz = e.location.z - o.z;
      return { e, dx, dz, d: Math.hypot(dx, dz) };
    })
    .filter(({ e, dx, dz, d }) => {
      if (d - 0.4 > alcance || Math.abs(e.location.y - p.location.y) > 2.5) return false; // 0,4: meia largura de um corpo comum
      if (d > 0.8 && (dx * m.x + dz * m.z) / (d * l) < cos) return false;
      const v = { x: dx, y: e.location.y + 0.9 - o.y, z: dz };
      const n = Math.hypot(v.x, v.y, v.z);
      return n < 0.8 || !p.dimension.getBlockFromRay(o, v, { maxDistance: n - 0.4, includePassableBlocks: false, includeLiquidBlocks: false });
    })
    .sort((a, b) => a.d - b.d)
    .map((q) => q.e);
}
/** agenda o impacto; `prepara` reativa os multiplicadores do golpe, porque a janela do clique já passou */
export function agendaImpacto(p: Player, fam: string, esp: Especial | undefined, pesado: boolean, prepara: () => void) {
  const T = TIPOS[fam];
  if (!T) return;
  const r = getRT(p);
  const golpe = ++r.golpe;
  const t0 = now();
  const item = mao(p);
  if (esp && p.isOnGround) {
    const m = aimDir(p);
    const l = Math.hypot(m.x, m.z) || 1;
    system.run(() => {
      try {
        p.applyImpulse({ x: (m.x / l) * esp.avanco, y: 0.02, z: (m.z / l) * esp.avanco });
      } catch {}
    });
  }
  system.runTimeout(() => {
    try {
      if (!p.isValid || r.golpe !== golpe || mao(p)?.typeId !== item?.typeId) return;
      const L = naFrente(p, esp?.alcance ?? T.alcance, esp?.abertura ?? 30);
      const base = danoBase(item);
      const jaAcertou = r.acertouEm >= t0 - 1;
      r.doMod = true;
      const alvo = jaAcertou ? undefined : L[0];
      if (alvo) {
        prepara();
        dealDamage(alvo, base, p, "entityAttack");
      }
      if (esp?.area)
        for (const e of L.filter((q) => q !== alvo && !(jaAcertou && q.id === r.acertouQuem)).slice(0, 4)) {
          prepara();
          dealDamage(e, base * esp.area, p, "entityAttack");
        }
    } catch (e) {
      log("impacto do golpe falhou", String(e));
    } finally {
      r.doMod = false;
    }
  }, esp?.impacto ?? T.impacto[pesado ? 1 : 0]);
}

/** corrida recente e carga do golpe, a cada tick */
export function startGolpes() {
  system.runInterval(() => {
    const t = now();
    for (const p of world.getAllPlayers()) {
      try {
        const r = getRT(p);
        if (p.isSprinting) r.correuEm = t;
        const luta = !!lockTarget(p) || t - r.lastCombat < 140 || t - r.lastSwingTick < 140;
        const a = actNow.get(p.id);
        const pode = p.isSneaking && luta && !exhausted(p) && (!a || t >= a.until) && !!TIPOS[weaponKind(mao(p))]?.especiais.carregado;
        r.carga = pode ? r.carga + 1 : 0;
        if (r.carga === CARGA) {
          fx(p.dimension, "fendas:twinkle", { ...p.location, y: p.location.y + 1.9 }, { color: COL.sagrado, count: 5, radius: 0.35 });
          sound(p.dimension, "random.orb", p.location, 0.35, 0.6);
        }
      } catch {}
    }
  }, 1);
}
