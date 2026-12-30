// ======================= ARMAS VIVAS (v0.6) =======================
// 1) postura por arma: espada/machado/maça no ombro fora de combate, guarda em combate; lança/tridente em pé.
// 2) aura de encantamento na lâmina: o script só liga a camada do jogador (scripts/gen_aura.py).
// A posição da lâmina vem de blade_paths.ts (gerado a partir das próprias animações).
import { Dimension, EquipmentSlot, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { COL, FxOpts, RGBA, basisFromYaw, fx, fxFor, now } from "../core/util";
import { getRT } from "./state";
import { getData } from "../core/data";
import { RACE_BY_ID } from "../races/defs";
import { weaponKind } from "../build/scaling";
import { BLADE, MEDIDA } from "./blade_paths";
import { actNow, noAr, playHold } from "./anim";
import { guardaErguida, posturaPerdida } from "./guarda_dados";
import { TIROS, mirando } from "./tiro_dados";
import { lockTarget } from "./lockon";
import { ASSINATURA } from "./assinatura";
import { semFoice } from "./foice_base";
import { getCameraMode } from "../core/camera";
import { Estilo, encantosDe, startEncantos, visual } from "./encantos";
import { tipoDaMao } from "./combat";
import { AURA, camada, valorDaAura } from "../core/camadas";
import { setWeaponLight } from "../core/light";

/** óleo passado na arma (magia/preparos_efeitos.ts): o brilho na cor dele, pela mesma camada dos encantamentos */
export const auraDoOleo: { f?: (p: Player, item: ItemStack | undefined) => Estilo | undefined } = {};

export const PFX: Record<string, string> = { sword: "s", dagger: "d", halberd: "h", axe: "a", mace: "m", katana: "k", greatsword: "gs", shortsword: "ss", hatchet: "hx", gauntlet: "gl", spear: "sp", trident: "tr", scythe: "fc", fists: "f", bow: "ar", gun: "g" };

// ---------------- estilos de encantamento ----------------
// os desenhos (aura, corte e impacto) ficam em encantos.ts; aqui só a cor e a luz
export type Draw = (id: string, pos: Vector3, o: FxOpts) => void;
export interface Style {
  id: Estilo;
  color: RGBA;
}
export const drawIn = (dim: Dimension): Draw => (id, pos, o) => fx(dim, id, pos, o);
const CORES: Record<Estilo, RGBA> = { fogo: COL.fogo, sagrado: COL.sagrado, arcano: COL.arcano, veneno: COL.maldicao, gelo: COL.gelo, raio: COL.raio, agua: COL.alma, sombra: COL.sombra, vento: COL.vento, sorte: COL.esmeralda };
export function weaponStyle(item: ItemStack | undefined): { st?: Style; lvl: number } {
  const e = encantosDe(item)[0];
  return e ? { st: { id: e.estilo, color: CORES[e.estilo] }, lvl: e.nivel } : { lvl: 0 };
}

// ---------------- geometria ----------------
/** para onde o CORPO aponta: parado, ele só acompanha o olhar depois de uns 50 graus. A API só dá o olhar */
const corpo = new Map<string, number>();
function giraCorpo(p: Player) {
  const y = p.getRotation().y;
  const v = p.getVelocity();
  const c = corpo.get(p.id) ?? y;
  const d = ((y - c + 540) % 360) - 180;
  const a = actNow.get(p.id);
  if (Math.hypot(v.x, v.z) > 0.03 || (a && system.currentTick < a.until)) corpo.set(p.id, c + d * 0.5);
  else corpo.set(p.id, Math.abs(d) > 50 ? y - Math.sign(d) * 50 : c);
}
/** ponto (direita, cima, frente) relativo aos pés → mundo */
export function relToWorld(p: Player, r: number[], o: number, yaw = p.getRotation().y) {
  const { fwd, right } = basisFromYaw(yaw);
  const l = p.location;
  const sneak = p.isSneaking ? -0.28 : 0;
  return {
    x: l.x + right.x * r[o] + fwd.x * r[o + 2],
    y: l.y + r[o + 1] + sneak,
    z: l.z + right.z * r[o] + fwd.z * r[o + 2],
  };
}
/** ajusta cabo e ponta ao modelo da arma na mão (gen_armas.py); as outras usam a medida padrão */
export function naMedida(s: number[], item: string | undefined): number[] {
  const m = MEDIDA[item ?? ""];
  if (!m) return s;
  const o = [0, 1, 2].map((i) => s[i] + s[6 + i] * m.sobe);
  // a ponta da foice curva para o lado do fio: os clipes dela trazem essa direção em s[9..11]
  const fio = (m.frente && s.length > 11 && m.frente) || 0;
  return [...o, ...[0, 1, 2].map((i) => o[i] + (s[3 + i] - s[i]) * m.k + (fio ? s[9 + i] * fio : 0))];
}
/** cabo/ponta atuais da lâmina, conforme o golpe em curso ou a postura */
function bladeNow(p: Player, hold: string): number[] | undefined {
  const a = actNow.get(p.id);
  const t = system.currentTick;
  if (a && t < a.until && BLADE[a.name]) {
    const s = BLADE[a.name];
    return s[Math.min(s.length - 1, t - a.start)];
  }
  if (hold && BLADE[hold]) return BLADE[hold][0];
  return undefined;
}

/** ponto da arma no mundo, no golpe em curso: 0 = punho, 1 = ponta */
export function pontoDaArma(p: Player, f: number, item: string | undefined): Vector3 | undefined {
  const c = bladeNow(p, holdNow.get(p.id) ?? "");
  if (!c) return undefined;
  const b = naMedida(c, item), y = corpo.get(p.id);
  const o = relToWorld(p, b, 0, y), t = relToWorld(p, b, 3, y);
  return { x: o.x + (t.x - o.x) * f, y: o.y + (t.y - o.y) * f, z: o.z + (t.z - o.z) * f };
}

// ---------------- postura ----------------
const holdNow = new Map<string, string>();
const usando = new Set<string>(); // arco comum com a corda puxada
function wantedHold(p: Player, fam: string | undefined): string {
  if (!fam) return "none";
  if (p.isSleeping || p.isSwimming || p.isGliding || p.isFlying) return "none";
  try {
    if (p.getComponent("minecraft:riding")) return "none";
  } catch {}
  const r = getRT(p);
  const t = now();
  const fight = !!lockTarget(p) || t - r.lastCombat < 140 || t - r.lastSwingTick < 140;
  if (fam === "bow" || fam === "gun") {
    const id = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId ?? "";
    const q = TIROS[id]?.pf ?? "ar";
    if (id === "minecraft:crossbow" || usando.has(p.id)) return "none"; // a pose do próprio jogo
    return t < (mirando.get(p.id) ?? 0) ? `hold_${q}_mira` : fight ? `hold_${q}_guard` : `hold_${q}_descanso`;
  }
  const pf = PFX[fam];
  if (r.carga >= 4) return `${pf}_charge`; // só cresce em armas com golpe carregado
  if (fam === "fists") return fight ? "hold_f_guard" : "none";
  return fight ? `hold_${pf}_guard` : ["sword", "axe", "dagger", "halberd", "spear", "mace", "katana", "greatsword", "trident", "shortsword", "hatchet", "gauntlet", "scythe"].includes(fam) ? `hold_${pf}_descanso` : "none"; // os outros tipos ganham a sua junto com o moveset
}
function familyOf(item: ItemStack | undefined): string | undefined {
  const k = weaponKind(item);
  return k || undefined; // blocos e ferramentas: postura vanilla
}

const DA_MUDADA: Partial<Record<string, Estilo>> = { fogo: "fogo", gelo: "gelo", tempestade: "raio" };
const LIGHT_BY_STYLE: Record<string, number> = { fogo: 12, sagrado: 11, raio: 9, arcano: 8, gelo: 7, agua: 6, veneno: 6, sorte: 5 };
export function startWeaponFx() {
  startEncantos();
  world.afterEvents.itemStartUse.subscribe((ev) => void (ev.itemStack?.typeId === "minecraft:bow" && usando.add(ev.source.id)));
  world.afterEvents.itemStopUse.subscribe((ev) => void usando.delete(ev.source.id));
  world.afterEvents.playerLeave.subscribe((ev) => void usando.delete(ev.playerId));
  setWeaponLight((p) => {
    try {
      const it = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
      if (!it || !familyOf(it) || familyOf(it) === "fists") return 0;
      const { st, lvl } = weaponStyle(it);
      if (!st) return ASSINATURA[it.typeId]?.luz ?? 0;
      const base = LIGHT_BY_STYLE[st.id] ?? 0;
      const flick = st.id === "fogo" ? Math.round(Math.random() * 2) : st.id === "raio" && Math.random() < 0.15 ? 5 : 0;
      return base ? Math.min(15, base + Math.min(2, lvl >> 1) - flick + (st.id === "raio" ? flick : 0)) : 0;
    } catch {
      return 0;
    }
  });
  system.runInterval(() => {
    const t = system.currentTick;
    for (const p of world.getAllPlayers()) {
      let main: ItemStack | undefined;
      try {
        main = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
      } catch {
        continue;
      }
      const fam = familyOf(main);
      giraCorpo(p);
      // postura (a cada 4 ticks, nunca por cima de um golpe; depois do golpe, retoma)
      if (t % 4 === 0) {
        if (posturaPerdida.delete(p.id)) holdNow.delete(p.id);
        const want = wantedHold(p, fam);
        const a = actNow.get(p.id);
        const cur = holdNow.get(p.id) ?? "none";
        if (noAr.has(p.id)) {
          holdNow.delete(p.id); // voando: o canal é da postura de voo; ao pousar a da arma volta
        } else if (guardaErguida(p)) {
          holdNow.delete(p.id); // escudo erguido (combat/guarda.ts): ao baixar a da arma volta
        } else if (a && t < a.until) {
          // golpe tocando: nada
        } else if (a) {
          actNow.delete(p.id);
          if (want !== "none" || cur !== "none") playHold(p, want);
          holdNow.set(p.id, want);
        } else if (want !== cur || (want.endsWith("_descanso") && t % 60 === 0)) {
          // o descanso dura muito: repetir faz ele voltar depois de renascer e aparecer para quem chegou agora
          playHold(p, want);
          holdNow.set(p.id, want);
        }
      }
      // v0.9.1 (opção B, só no pacote de TESTE): propriedade da raça para as peças no modelo
      if (t % 40 === 0) syncRaceProp(p);
      // v0.8: aura da raça (sutil, nos pés/corpo; todos veem)
      if (t % 6 === 0) raceAura(p);
      // aura do encantamento ou da Arma Mudada: camada no jogador, presa ao osso da mão (todo tick, para sumir na hora)
      const ass = ASSINATURA[main?.typeId ?? ""];
      const mudada = tipoDaMao.f?.(p);
      const estilo = mudada ? DA_MUDADA[mudada] : !fam || fam === "fists" ? undefined : auraDoOleo.f?.(p, main) ?? (ass ? undefined : encantosDe(main)[0]?.estilo);
      camada(p, AURA, visual.ligado && !semFoice(p) ? valorDaAura(estilo, main?.typeId) : 0);
      // a arma especial mantém o efeito próprio, em partículas
      if (!ass || mudada || t % 6 !== 0) continue;
      const a = actNow.get(p.id);
      if (a && t < a.until) continue; // durante o golpe quem desenha é o corte (cortaOAr)
      const cru = bladeNow(p, holdNow.get(p.id) ?? "");
      if (!cru && fam !== "bow" && fam !== "gun") continue;
      const yaw = corpo.get(p.id);
      // sem trajetória (arco comum): um tufo na altura da mão
      const bl = cru ? naMedida(cru, main?.typeId) : [0.35, 0.8, 0.35, 0.35, 1.3, 0.35];
      const base = relToWorld(p, bl, 0, yaw);
      const tip = relToWorld(p, bl, 3, yaw);
      const f = 0.3 + Math.random() * 0.7;
      // o dono em 1ª pessoa não vê: taparia a visão
      const draw: Draw = getCameraMode(p) !== "vanilla" ? drawIn(p.dimension) : drawFor(p.dimension.getPlayers({ location: p.location, maxDistance: 48 }).filter((v) => v.id !== p.id));
      ass.aura(draw, { x: base.x + (tip.x - base.x) * f, y: base.y + (tip.y - base.y) * f, z: base.z + (tip.z - base.z) * f });
    }
  }, 1);
  world.afterEvents.playerLeave.subscribe((ev) => {
    holdNow.delete(ev.playerId);
    corpo.delete(ev.playerId);
    actNow.delete(ev.playerId);
  });
}
/** desenha só para alguns jogadores */
export const drawFor = (viewers: Player[]): Draw => (id, pos, o) => {
  if (viewers.length) fxFor(viewers, id, pos, o);
};

// ---------------- aura de raça (v0.8, opção A: partículas) ----------------
const RACE_FX: Record<string, (p: Player) => void> = {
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
  },
};
function raceAura(p: Player) {
  try {
    if (String(p.getGameMode()).toLowerCase() === "spectator" || p.isSneaking || p.getEffect("invisibility")) return;
    RACE_FX[getData(p).race]?.(p);
  } catch {}
}

let raceProp = true; // desliga sozinho se o pacote não tiver a propriedade (mundo real)
function syncRaceProp(p: Player) {
  if (!raceProp) return;
  try {
    const r = RACE_BY_ID.get(getData(p).race);
    const v = r ? r.idx + 1 : 0;
    if (p.getProperty("fendas:race") !== v) p.setProperty("fendas:race", v);
  } catch {
    raceProp = false;
  }
}
