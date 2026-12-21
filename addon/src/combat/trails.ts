// ======================= RASTROS (v0.6) =======================
// Fita de luz seguindo o arco da arma (sincronizada com os golpes de scripts/weapon_moves.py)
// e rastro de velocidade no dash/esquiva. Tudo por partículas próprias:
//   fendas:trail  — ponto de brilho parado que some (forma a fita)
//   fendas:streak — risco alinhado à direção (tangente do arco / sentido do dash)
import { EquipmentSlot, Player, Vector3, system } from "@minecraft/server";
import { COL, RGBA, add, basisFromYaw, fx, mul, norm, sub } from "../core/util";
import { BLADE, CUT } from "./blade_paths";
import { drawIn, relToWorld, weaponStyle } from "./weaponfx";
import { flash } from "../core/light";

type Arc = {
  kind: "arc";
  tilt: number; // inclinação do plano do golpe: 0 = horizontal, 90 = vertical
  from: number; // ângulo inicial no plano (+ = lado direito/alto), graus
  to: number;
  delay: number; // ticks até a lâmina começar a cortar
  dur: number; // ticks do corte
  r?: number; // alcance da lâmina
};
type Thrust = { kind: "thrust"; delay: number; dur: number; len?: number; side?: number };
type Swing = (Arc | Thrust)[];

const A = (tilt: number, from: number, to: number, delay: number, dur = 3, r?: number): Arc => ({ kind: "arc", tilt, from, to, delay, dur, r });
const T = (delay: number, dur = 2, len?: number, side?: number): Thrust => ({ kind: "thrust", delay, dur, len, side });

// ⚖ tempos casam com os keyframes de weapon_moves.py (20 ticks = 1 s)
export const SWINGS: Record<string, Swing> = {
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
  f_heavy: [A(80, -60, 80, 3, 3, 1.2)],
};

const light = (c: RGBA): RGBA => [c[0] + (1 - c[0]) * 0.55, c[1] + (1 - c[1]) * 0.55, c[2] + (1 - c[2]) * 0.55, 1];

/** v0.6: fita que segue a lâmina de verdade (blade_paths.ts) + partículas do encantamento */
export function swingTrail(p: Player, act: string, color: RGBA, big: boolean) {
  const path = BLADE[act];
  if (!path || act.startsWith("f_")) return legacyTrail(p, act, color, big);
  let main;
  try {
    main = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
  } catch {}
  const { st, lvl } = weaponStyle(main);
  const col: RGBA = st ? st.color : color;
  const core = light(col);
  const strength = 1 + 0.12 * Math.min(5, lvl) + (big ? 0.25 : 0);
  const lerp6 = (a: number[], b: number[], f: number) => a.map((v, i) => v + (b[i] - v) * f);
  // v0.11.4: clipes do Blockbench usam só o corte principal (60 Hz); os demais, a trajetória por tick
  const segs: [number, number[], number[]][] = [];
  const c = CUT[act];
  if (c) {
    for (let j = 1; j < c.pts.length; j++) segs.push([Math.floor((c.t0 + j) / 3), c.pts[j - 1], c.pts[j]]);
  } else {
    for (let k = 1; k < path.length; k++) {
      const A0 = path[k - 1];
      const B0 = path[k];
      if (Math.hypot(B0[3] - A0[3], B0[4] - A0[4], B0[5] - A0[5]) >= 0.16) segs.push([k, A0, B0]); // só enquanto corta
    }
  }
  for (const [k, A0, B0] of segs) {
    system.runTimeout(() => {
      if (!p.isValid) return;
      const dim = p.dimension;
      const draw = drawIn(dim);
      for (const sub of c ? [1] : [1 / 3, 2 / 3, 1]) {
        const s0 = lerp6(A0, B0, sub - 1 / 3);
        const s1 = lerp6(A0, B0, sub);
        const base = relToWorld(p, s1, 0);
        const tip = relToWorld(p, s1, 3);
        const tipPrev = relToWorld(p, s0, 3);
        const tan = norm(sub3(tip, tipPrev));
        const segLen = Math.hypot(tip.x - tipPrev.x, tip.y - tipPrev.y, tip.z - tipPrev.z);
        // v0.6.2: faixa larga (crescente) — riscos do meio da lâmina até a ponta, mais grossos e duradouros nos golpes fortes
        const life = big ? 0.42 : 0.3;
        for (const f of [0.2, 0.35, 0.5, 0.64, 0.77, 0.89, 1]) {
          const pt = add(base, mul(sub3(tip, base), f));
          fx(dim, "fendas:streak", pt, { color: col, dir: tan, radius: Math.max(0.35, segLen * 1.7 * f), size: (big ? 0.24 : 0.16) * (0.45 + f * 0.7), life: life * (0.6 + 0.4 * f) });
        }
        // véu translúcido na cor (o "lençol" do arco) e núcleo branco na borda
        fx(dim, "fendas:glow", add(base, mul(sub3(tip, base), 0.7)), { color: [col[0], col[1], col[2], big ? 0.35 : 0.22], size: big ? 1.3 : 0.9, life: 0.18 });
        fx(dim, "fendas:streak", tip, { color: [1, 1, 1, 1], dir: tan, radius: Math.max(0.3, segLen * 1.8), size: big ? 0.09 : 0.06, life: 0.22 });
        fx(dim, "fendas:trail", tip, { color: core, size: big ? 0.22 : 0.14, life: 0.22 });
        if (st) {
          for (const f of [0.5, 0.8]) st.along(draw, add(base, mul(sub3(tip, base), f)), strength, true);
          if (st.edge) st.edge(draw, add(tip, mul(sub3(tip, base), 0.12)), tan, big);
          if (sub === 1) flash(dim, tip, big ? 14 : 11, 3);
        }
        if (Math.random() < (big ? 0.8 : 0.35)) fx(dim, "fendas:burst", tip, { color: col, count: big ? 4 : 2, speed: 3.5, size: 0.07 });
      }
    }, k);
  }
}

function sub3(a: Vector3, b: Vector3): Vector3 {
  return { x: a.x - b.x, y: a.y - b.y, z: a.z - b.z };
}

/** (punhos e fallback) arco aproximado das versões 0.6.0 */
function legacyTrail(p: Player, act: string, color: RGBA, big: boolean) {
  const sw = SWINGS[act];
  if (!sw) return;
  const yaw = p.getRotation().y;
  const { fwd, right } = basisFromYaw(yaw);
  const upv = { x: 0, y: 1, z: 0 };
  const core = light(color);
  for (const s of sw) {
    const steps = s.dur * 3; // 3 amostras por tick
    for (let i = 0; i <= steps; i++) {
      const tick = s.delay + Math.floor(i / 3);
      system.runTimeout(() => {
        if (!p.isValid) return;
        const eye = p.getHeadLocation();
        // ombro direito, um pouco abaixo dos olhos
        const c = add(add({ x: eye.x, y: eye.y - 0.45, z: eye.z }, mul(right, 0.3)), mul(fwd, 0.2));
        let pt: Vector3;
        let tan: Vector3;
        const f = i / steps;
        if (s.kind === "arc") {
          const tl = (s.tilt * Math.PI) / 180;
          const u = add(mul(right, Math.cos(tl)), mul(upv, Math.sin(tl)));
          const th = ((s.from + (s.to - s.from) * f) * Math.PI) / 180;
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
        const dim = p.dimension;
        fx(dim, "fendas:streak", pt, { color, dir: tan, radius: big ? 0.75 : 0.55, size: big ? 0.2 : 0.14, life: 0.24 });
        fx(dim, "fendas:trail", pt, { color: core, size: big ? 0.16 : 0.11, life: 0.18 });
        if (big && i % 2 === 0) fx(dim, "fendas:mote", pt, { color, count: 1, speed: 0.6, size: 0.06, life: 0.4 });
      }, Math.max(1, tick));
    }
  }
}

/** rastro de velocidade: segue o jogador por `ticks`, riscando no sentido contrário ao movimento */
export function speedTrail(p: Player, color: RGBA, ticks = 7, strong = true) {
  let last = { ...p.location };
  for (let k = 1; k <= ticks; k++) {
    system.runTimeout(() => {
      if (!p.isValid) return;
      const now = p.location;
      const mv = sub(now, last);
      const l = Math.hypot(mv.x, mv.y, mv.z);
      const dir = l > 0.01 ? mul(mv, 1 / l) : basisFromYaw(p.getRotation().y).fwd;
      const dim = p.dimension;
      const fade = 1 - k / (ticks + 1);
      const col: RGBA = [color[0], color[1], color[2], 0.9 * fade + 0.1];
      // fita contínua entre a posição anterior e a atual (tronco e joelhos)
      for (const h of [1.25, 0.55]) {
        for (let s = 0; s <= 2; s++) {
          const at = add(add(last, mul(sub(now, last), s / 2)), { x: 0, y: h, z: 0 });
          fx(dim, "fendas:trail", at, { color: col, size: 0.22 * fade + 0.06, life: 0.3 });
        }
      }
      if (strong) {
        // linhas de velocidade espalhadas em volta do corpo
        for (let j = 0; j < 3; j++) {
          const off = { x: (Math.random() - 0.5) * 0.9, y: 0.2 + Math.random() * 1.5, z: (Math.random() - 0.5) * 0.9 };
          fx(dim, "fendas:streak", add(now, off), { color: light(color), dir: mul(dir, -1), radius: 0.9, size: 0.05, life: 0.18 });
        }
      }
      last = { ...now };
    }, k);
  }
  // explosão de vento no ponto de partida
  const dim = p.dimension;
  fx(dim, "fendas:ring", { ...p.location, y: p.location.y + 0.1 }, { color, radius: 1.1, count: 18 });
  fx(dim, "fendas:smoke", { ...p.location, y: p.location.y + 0.3 }, { color: [0.85, 0.9, 1, 0.5], count: 6, radius: 0.35, size: 0.35, speed: 0.3 });
}

export const TRAIL_COLORS = { dash: COL.vento, airdash: COL.gelo, dodge: COL.branco };
