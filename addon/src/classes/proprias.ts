/**
 * Técnicas próprias das armas especiais (0.13.20). Cada uma vem na arma, sem exigir atributo nem vaga,
 * e convive com a Cinza de Guerra gravada (agachar + usar alterna). Animações: art/blockbench/build_player_artes.py.
 * Os tempos abaixo seguem os clipes: a_arte bate no tick 10, sp_arte sai no 7, m_arte bate no 16.
 */
import { Dimension, Entity, Player, Vector3, system } from "@minecraft/server";
import { ABILITIES, potencia } from "./abilities";
import { PROPRIAS } from "../build/memory";
import { addPostureExt, hurtHooks } from "../combat/combat";
import { playAct } from "../combat/anim";
import { aimDir, lockTarget } from "../combat/lockon";
import { getRT } from "../combat/state";
import { speedTrail, swingTrail } from "../combat/trails";
import { flash } from "../core/light";
import { vfx } from "../core/vfx";
import { RGBA, dealDamage, distXZ, enemiesNear, fx, line, living, log, norm, now, playersNear, sound, sub, up } from "../core/util";

const CEU: RGBA = [0.62, 0.86, 1, 1];
const OURO: RGBA = [1, 0.84, 0.42, 1];
const BRANCO: RGBA = [1, 1, 1, 0.9];
const RUNA: RGBA = [0.2, 0.85, 1, 1];
const PEDRA: RGBA = [0.42, 0.45, 0.48, 1];
const VENTO: RGBA = [0.7, 1, 0.92, 1];
const TAU = Math.PI * 2;

const em = (o: Vector3, x: number, y: number, z: number): Vector3 => ({ x: o.x + x, y: o.y + y, z: o.z + z });
const roda = (o: Vector3, a: number, r: number, y = 0) => em(o, Math.cos(a) * r, y, Math.sin(a) * r);
const clara = (c: RGBA, a: number): RGBA => [c[0], c[1], c[2], a];

/** agenda um passo; um erro num efeito não derruba o resto da técnica */
const em_ = (p: Player, t: number, f: () => void) =>
  void system.runTimeout(() => {
    if (!p.isValid) return;
    try {
      f();
    } catch (e) {
      log("técnica própria falhou", String(e));
    }
  }, t);

/** altura do chão perto de `q`: sobe degraus e desce encostas */
function chao(dim: Dimension, q: Vector3): Vector3 {
  for (let y = 2; y >= -4; y--) {
    try {
      const b = dim.getBlock({ x: Math.floor(q.x), y: Math.floor(q.y) + y, z: Math.floor(q.z) });
      if (b && !b.isAir && !b.isLiquid && b.above()?.isAir) return { x: q.x, y: b.location.y + 1.05, z: q.z };
    } catch {
      break;
    }
  }
  return { ...q };
}
/** direção no plano: alvo travado primeiro; sem ele, o inimigo mais perto à frente da mira; por fim, a própria mira */
function rumo(p: Player): { dir: Vector3; alvo?: Entity } {
  const t = lockTarget(p);
  if (t && living(t)) {
    const d = sub(t.location, p.location);
    if (Math.hypot(d.x, d.z) > 0.1) return { dir: norm({ x: d.x, y: 0, z: d.z }), alvo: t };
  }
  const a = aimDir(p);
  const mira = norm({ x: a.x, y: 0, z: a.z });
  let melhor: Entity | undefined;
  let perto = 10;
  for (const e of enemiesNear(p.dimension, p.location, 10)) {
    const d = sub(e.location, p.location);
    const L = Math.hypot(d.x, d.z);
    if (!living(e) || L < 0.1 || L >= perto || Math.abs(d.y) > 4 || (d.x * mira.x + d.z * mira.z) / L < 0.8) continue;
    melhor = e;
    perto = L;
  }
  if (!melhor) return { dir: mira };
  const d = sub(melhor.location, p.location);
  return { dir: norm({ x: d.x, y: 0, z: d.z }), alvo: melhor };
}
function empurra(e: Entity, dir: Vector3, forca: number, alto: number) {
  try {
    e.applyKnockback({ x: dir.x * forca, z: dir.z * forca }, alto);
  } catch {}
}
function fere(p: Player, e: Entity, dano: number, postura: number) {
  if (!dealDamage(e, dano, p)) return false;
  addPostureExt(e, postura);
  return true;
}
/** segura outros golpes até a técnica acabar */
const ocupa = (p: Player, ticks: number) => void (getRT(p).livreEm = now() + ticks);

const semQueda = new Map<string, number>();
hurtHooks.push((ev) => {
  if (ev.damageSource.cause === "fall" && now() < (semQueda.get(ev.hurtEntity.id) ?? 0)) ev.cancel = true;
});

const def = (id: string, name: string, desc: string, st: number, cd: number, cast: (p: Player, dano: number) => void) =>
  ABILITIES.set(id, {
    id,
    name,
    desc,
    st,
    cd,
    cast: (p) => {
      cast(p, PROPRIAS[id].base * potencia());
      return true;
    },
  });

// ======================= Espada Celeste: Queda da Estrela =======================
function estrelaCai(p: Player, dim: Dimension, alvo: Vector3, dano: number) {
  const de = em(alvo, (Math.random() - 0.5) * 3, 9, (Math.random() - 0.5) * 3);
  const v = sub(alvo, de);
  const dir = norm(v);
  const N = 6;
  fx(dim, "fendas:circle", up(alvo, 0.05), { color: clara(CEU, 0.7), radius: 1.6, life: 0.4 });
  for (let k = 0; k <= N; k++)
    em_(p, k, () => {
      const q = em(de, (v.x * k) / N, (v.y * k) / N, (v.z * k) / N);
      fx(dim, "fendas:streak", q, { color: CEU, dir, radius: 1.7, size: 0.34, life: 0.35 });
      fx(dim, "fendas:streak", q, { color: BRANCO, dir, radius: 1.1, size: 0.13, life: 0.3 });
      fx(dim, "fendas:glow", q, { color: BRANCO, size: 0.5, life: 0.1 });
      fx(dim, "fendas:twinkle", q, { color: OURO, count: 2, size: 0.16, life: 0.6, radius: 0.25 });
      if (k < N) return;
      fx(dim, "fendas:glow", up(alvo, 0.4), { color: clara(CEU, 0.8), size: 1.4, life: 0.18 });
      fx(dim, "fendas:ring", up(alvo, 0.12), { color: CEU, radius: 1.5, count: 20 });
      fx(dim, "fendas:burst", up(alvo, 0.3), { color: OURO, count: 12, speed: 4, size: 0.08 });
      flash(dim, up(alvo, 1), 12, 3);
      sound(dim, "block.amethyst_block.chime", alvo, 1, 1.2 + Math.random() * 0.5);
      for (const e of enemiesNear(dim, alvo, 1.7)) fere(p, e, dano, 8);
    });
}
def("queda_estrela", "Queda da Estrela", "Salta em espiral e mergulha com a espada. Seis estrelas caem em volta do impacto. Não sofre dano de queda.", 42, 400, (p, dano) => {
  const dim = p.dimension;
  playAct(p, "s_arte");
  swingTrail(p, "s_arte", CEU, true);
  ocupa(p, 46);
  semQueda.set(p.id, now() + 70);
  const { dir, alvo } = rumo(p);
  const base = { ...p.location };
  // o céu se abre: círculo no chão e luz recolhida para os pés
  fx(dim, "fendas:circle", up(base, 0.06), { color: CEU, radius: 3.4, life: 0.8 });
  fx(dim, "fendas:converge", up(base, 0.8), { color: CEU, radius: 2.4, life: 0.25, count: 60 });
  sound(dim, "block.amethyst_block.resonate", base, 1, 1.5);
  em_(p, 5, () => {
    const longe = alvo ? Math.min(7, Math.max(0, distXZ(alvo.location, p.location) - 1.2)) : 3.5;
    empurra(p, dir, longe * 0.13, 0.85);
    fx(dim, "fendas:ring", up(base, 0.12), { color: BRANCO, radius: 2, count: 30 });
    fx(dim, "fendas:spiral", base, { color: CEU, radius: 1, count: 40, speed: 5 });
    fx(dim, "fendas:column", base, { color: CEU, radius: 0.6, count: 34, speed: 7 });
    speedTrail(p, CEU, 12);
    sound(dim, "mob.breeze.wind_burst", base, 0.8, 1.3);
  });
  for (let k = 6; k < 16; k++)
    em_(p, k, () => {
      const a = k * 0.95;
      for (const s of [0, Math.PI]) fx(dim, "fendas:twinkle", roda(p.location, a + s, 1.1, 0.9), { color: s ? OURO : CEU, count: 2, size: 0.2, life: 0.7, radius: 0.1 });
      if (k % 3 === 0) fx(dim, "fendas:feathers", up(p.location, 1.2), { color: [0.95, 0.98, 1, 1], count: 3, size: 0.16, speed: 0.8 });
    });
  // no alto: a estrela acende na ponta da espada, e ele mergulha
  em_(p, 14, () => {
    const c = up(p.location, 2.6);
    fx(dim, "fendas:converge", c, { color: OURO, radius: 2.2, life: 0.18, count: 50 });
    fx(dim, "fendas:glow", c, { color: BRANCO, size: 1.4, life: 0.2 });
    fx(dim, "fendas:sigil", c, { color: CEU, dir: { x: 0, y: 1, z: 0 }, radius: 2.2, life: 0.5 });
    flash(dim, c, 15, 4);
    sound(dim, "block.bell.hit", c, 0.8, 1.7);
  });
  em_(p, 17, () => empurra(p, dir, 0.15, -1.5));
  let fim = false;
  const cai = system.runInterval(() => {
    if (!p.isValid) return system.clearRun(cai);
    fx(dim, "fendas:streak", up(p.location, 1.6), { color: CEU, dir: { x: 0, y: -1, z: 0 }, radius: 1.8, size: 0.4, life: 0.3 });
    if (fim) return;
    if (now() - t0 < 18 || (!p.isOnGround && now() - t0 < 34)) return;
    fim = true;
    system.clearRun(cai);
    playAct(p, "s_arte2");
    ocupa(p, 18);
    em_(p, 1, () => impacto());
  }, 1);
  const t0 = now();
  const impacto = () => {
    const c = chao(dim, em(p.location, dir.x * 1.3, 0, dir.z * 1.3));
    fx(dim, "fendas:glow", up(c, 0.7), { color: BRANCO, size: 1.4, life: 0.12 });
    fx(dim, "fendas:glow", up(c, 0.7), { color: clara(CEU, 0.7), size: 1.4, life: 0.28 });
    fx(dim, "fendas:column", c, { color: CEU, radius: 0.9, count: 70, speed: 8 });
    fx(dim, "fendas:column", c, { color: OURO, radius: 0.35, count: 30, speed: 10 });
    fx(dim, "fendas:burst", up(c, 0.4), { color: CEU, count: 40, speed: 8, size: 0.1 });
    fx(dim, "fendas:crack", up(c, 0.02), { color: CEU, radius: 2.2, life: 1.3 });
    fx(dim, "fendas:feathers", up(c, 1.4), { color: [0.95, 0.98, 1, 1], count: 14, size: 0.2, speed: 1.6 });
    [1.6, 2.8, 4].forEach((r, i) => em_(p, i * 2, () => fx(dim, "fendas:ring", up(c, 0.14), { color: i === 1 ? OURO : CEU, radius: r, count: 26 + i * 10 })));
    flash(dim, up(c, 1), 15, 6);
    sound(dim, "mace.heavy_smash_ground", c, 1, 1.1);
    sound(dim, "ambient.weather.thunder", c, 0.5, 1.8);
    for (const e of enemiesNear(dim, c, 3.6)) if (fere(p, e, dano, 34)) empurra(e, norm(sub(e.location, c)), 0.8, 0.45);
    // as estrelas procuram inimigos; sobrando, caem em roda
    const vivos = enemiesNear(dim, c, 7).filter(living);
    for (let i = 0; i < 6; i++)
      em_(p, 5 + i * 3, () => {
        const e = vivos.length && i % 2 === 0 ? vivos[(i / 2) % vivos.length] : undefined;
        estrelaCai(p, dim, chao(dim, e && living(e) ? e.location : roda(c, (i / 6) * TAU + 0.4, 3.2)), dano * 0.3);
      });
  };
});

// ======================= Machado Rúnico: Despertar da Pedra =======================
def("despertar_pedra", "Despertar da Pedra", "Crava o machado no chão. Uma rachadura rúnica corre até 11 blocos, fere quem estiver no caminho e explode no alvo.", 45, 440, (p, dano) => {
  const dim = p.dimension;
  playAct(p, "a_arte");
  swingTrail(p, "a_arte", RUNA, true);
  ocupa(p, 30);
  const { dir, alvo } = rumo(p);
  const lado = { x: -dir.z, y: 0, z: dir.x };
  const pe = up(p.location, 0.06);
  // as runas acordam em volta dele e sobem para o machado
  fx(dim, "fendas:circle", pe, { color: RUNA, radius: 3, life: 0.7 });
  fx(dim, "fendas:runes", up(pe, 0.3), { color: RUNA, count: 12, radius: 1.5, size: 0.24 });
  for (let k = 0; k < 9; k++) em_(p, k, () => fx(dim, "fendas:mote", roda(p.location, k * 1.4, 1.2 - k * 0.1, 0.3 + k * 0.25), { color: RUNA, count: 3, size: 0.09, speed: 1, life: 0.6 }));
  sound(dim, "block.amethyst_block.resonate", pe, 1, 0.5);
  em_(p, 10, () => {
    const o = chao(dim, em(p.location, dir.x * 1.6, 0, dir.z * 1.6));
    fx(dim, "fendas:glow", up(o, 0.4), { color: BRANCO, size: 1.4, life: 0.1 });
    fx(dim, "fendas:crack", o, { color: RUNA, radius: 2, life: 1.6 });
    fx(dim, "fendas:shards", up(o, 0.2), { color: PEDRA, count: 26, speed: 6, size: 0.16, radius: 0.5 });
    fx(dim, "fendas:ring", up(o, 0.12), { color: RUNA, radius: 2, count: 34 });
    flash(dim, up(o, 1), 14, 4);
    sound(dim, "mace.heavy_smash_ground", o, 1, 0.7);
    const max = alvo && living(alvo) ? Math.min(11, Math.max(2, distXZ(alvo.location, o))) : 9;
    const passos = Math.ceil(max / 0.95);
    const feridos = new Set<string>();
    let q = o;
    for (let i = 1; i <= passos; i++)
      em_(p, i, () => {
        const torto = Math.sin(i * 1.9) * 0.45 * (i < passos ? 1 : 0);
        const reto = (max * i) / passos;
        q = chao(dim, { x: o.x + dir.x * reto + lado.x * torto, y: q.y, z: o.z + dir.z * reto + lado.z * torto });
        fx(dim, "fendas:crack", q, { color: RUNA, radius: 1.15, life: 1.8 - i * 0.05 });
        fx(dim, "fendas:shards", up(q, 0.15), { color: PEDRA, count: 7, speed: 4.5, size: 0.13, radius: 0.35 });
        fx(dim, "fendas:column", q, { color: RUNA, radius: 0.25, count: 9, speed: 3.5 });
        fx(dim, "fendas:glow", up(q, 0.3), { color: clara(RUNA, 0.75), size: 0.9, life: 0.2 });
        if (i % 2 === 0) fx(dim, "fendas:runes", up(q, 0.5), { color: RUNA, count: 2, radius: 0.5, size: 0.2 });
        flash(dim, up(q, 1), 10, 3);
        sound(dim, "dig.deepslate", q, 1, 0.6 + i * 0.04);
        for (const e of enemiesNear(dim, up(q, 0.6), 1.5)) {
          if (feridos.has(e.id)) continue;
          feridos.add(e.id);
          fere(p, e, dano * 0.45, 16);
        }
        if (i === passos) em_(p, 4, () => explode(q));
      });
    // o que ficou cravado continua respirando
    for (let k = 4; k < 14; k += 3) em_(p, k, () => fx(dim, "fendas:converge", up(o, 0.4), { color: RUNA, radius: 1.3, life: 0.15, count: 14 }));
  });
  const explode = (c: Vector3) => {
    fx(dim, "fendas:sigil", up(c, 0.2), { color: RUNA, dir: { x: 0, y: 1, z: 0 }, radius: 3, life: 0.8 });
    fx(dim, "fendas:glow", up(c, 1), { color: BRANCO, size: 1.4, life: 0.12 });
    fx(dim, "fendas:glow", up(c, 1), { color: clara(RUNA, 0.7), size: 1.4, life: 0.3 });
    fx(dim, "fendas:column", c, { color: RUNA, radius: 1.1, count: 80, speed: 9 });
    fx(dim, "fendas:shards", up(c, 0.3), { color: PEDRA, count: 40, speed: 8, size: 0.22, radius: 0.9 });
    fx(dim, "fendas:runes", up(c, 0.8), { color: RUNA, count: 18, radius: 2, size: 0.32 });
    // lanças de pedra e luz em volta
    for (let i = 0; i < 7; i++) {
      const b = roda(c, (i / 7) * TAU, 1.7);
      line(dim, "fendas:streak", b, up(roda(c, (i / 7) * TAU, 2.3), 2.4), 0.6, { color: i % 2 ? RUNA : BRANCO, dir: { x: 0, y: 1, z: 0 }, radius: 0.8, size: 0.24, life: 0.45 });
      fx(dim, "fendas:crack", b, { color: RUNA, radius: 0.9, life: 1.4 });
    }
    [1.8, 3.2].forEach((r, i) => em_(p, i * 2, () => fx(dim, "fendas:ring", up(c, 0.14), { color: RUNA, radius: r, count: 36 })));
    flash(dim, up(c, 1), 15, 6);
    sound(dim, "random.explode", c, 0.7, 0.8);
    sound(dim, "block.amethyst_block.chime", c, 1, 0.5);
    for (const e of enemiesNear(dim, up(c, 0.6), 3.3)) if (fere(p, e, dano, 40)) empurra(e, norm(sub(e.location, c)), 0.5, 0.65);
  };
});

// ======================= Lança dos Ventos: Passo do Vendaval =======================
def("passo_vendaval", "Passo do Vendaval", "Vira vento e atravessa os inimigos numa rajada de cortes. Atrás dele nasce um tornado que puxa, ergue e estoura quem foi atingido.", 36, 320, (p, dano) => {
  const dim = p.dimension;
  playAct(p, "sp_arte");
  ocupa(p, 25);
  const { dir } = rumo(p);
  const tras = { x: -dir.x, y: 0, z: -dir.z };
  // 1. o vento se enrola nele
  const pe = { ...p.location };
  vfx(dim, "onda", up(pe, 0.05), dir, { tam: 0.55 });
  vfx(dim, "funil", pe, dir, { tam: 0.55 });
  for (let k = 0; k < 6; k += 2) em_(p, k, () => fx(dim, "fendas:converge", up(p.location, 1.1), { color: VENTO, radius: 2.4, life: 0.15, count: 34 }));
  em_(p, 3, () => vfx(dim, "corte", up(p.location, 0.7), tras, { rola: 12, tam: 0.7 }));
  sound(dim, "mob.breeze.charge", p.location, 1, 1.3);
  const feridos = new Map<string, Entity>();
  let antes = pe;
  // 2. dispara: broca de vento na frente e o estouro que ele deixa
  em_(p, 7, () => {
    antes = { ...p.location };
    empurra(p, dir, 3.1, 0.12);
    semQueda.set(p.id, now() + 30);
    speedTrail(p, VENTO, 9);
    vfx(dim, "broca", em(antes, dir.x, 1.1, dir.z), dir, { tam: 1.15 });
    vfx(dim, "onda", up(antes, 0.08), dir, { tam: 0.8 });
    fx(dim, "fendas:burst", up(antes, 1.1), { color: VENTO, count: 30, speed: 7, size: 0.08 });
    flash(dim, up(antes, 1), 11, 4);
    sound(dim, "mob.breeze.wind_burst", antes, 1, 1.1);
    sound(dim, "item.trident.riptide_2", antes, 0.8, 1.4);
  });
  // cortes cruzados ao longo do caminho, cada um numa inclinação
  [-38, 34, -72, 8].forEach((rola, i) =>
    em_(p, 9 + i * 2, () => {
      const c = up(p.location, 1.05);
      vfx(dim, "corte", c, dir, { rola, tam: 1 + i * 0.12 });
      fx(dim, "fendas:burst", c, { color: BRANCO, count: 10, speed: 6, size: 0.07 });
      sound(dim, "item.trident.throw", c, 0.7, 1.2 + i * 0.12);
    })
  );
  for (let k = 8; k <= 15; k++)
    em_(p, k, () => {
      const c = up(p.location, 1);
      const meio = up({ x: (antes.x + p.location.x) / 2, y: antes.y, z: (antes.z + p.location.z) / 2 }, 1);
      for (const e of [...enemiesNear(dim, c, 2.5), ...enemiesNear(dim, meio, 1.8)]) {
        if (feridos.has(e.id)) continue;
        feridos.set(e.id, e);
        fere(p, e, dano, 18);
        const q = up(e.location, 1);
        vfx(dim, "corte", q, dir, { rola: 55, tam: 0.6 });
        vfx(dim, "corte", q, tras, { rola: 55, tam: 0.6 });
        fx(dim, "fendas:burst", q, { color: BRANCO, count: 16, speed: 6, size: 0.08 });
        sound(dim, "item.trident.hit", e.location, 1, 1.3);
      }
      antes = { ...p.location };
    });
  // 3. o tornado puxa e ergue quem foi cortado, e estoura
  em_(p, 16, () => {
    const c = chao(dim, em(p.location, -dir.x * 2, 0, -dir.z * 2));
    vfx(dim, "funil", c, dir, { tam: 1.35 });
    vfx(dim, "onda", up(c, 0.06), dir, { tam: 1 });
    sound(dim, "mob.breeze.inhale", c, 1, 0.8);
    for (let k = 0; k <= 14; k++)
      em_(p, k, () => {
        if (k % 2 === 0) {
          const a = k * 0.9;
          for (const s of [0, TAU / 3, (2 * TAU) / 3]) fx(dim, "fendas:shards", roda(c, a + s, 1.6, 0.2 + k * 0.2), { color: PEDRA, count: 2, speed: 2.5, size: 0.09, radius: 0.2 });
          fx(dim, "fendas:mist", up(c, 0.3), { color: clara(VENTO, 0.35), count: 3, radius: 1.8 });
        }
        if (k === 7) vfx(dim, "funil", c, dir, { tam: 1.55 });
        if (k < 12 && k % 2 === 0)
          for (const e of feridos.values()) {
            if (!living(e) || distXZ(e.location, c) > 9) continue;
            const L = distXZ(e.location, c);
            empurra(e, L > 0.3 ? norm(sub(c, e.location)) : dir, Math.min(1, 0.22 * L), k < 6 ? 0.12 : 0.2);
          }
        if (k < 14) return;
        vfx(dim, "onda", up(c, 0.1), dir, { tam: 1.5 });
        [0, 60, -60].forEach((r, i) => vfx(dim, "corte", up(c, 1.5), i % 2 ? tras : dir, { rola: r, tam: 1.5 }));
        fx(dim, "fendas:burst", up(c, 1.2), { color: BRANCO, count: 44, speed: 10, size: 0.1 });
        fx(dim, "fendas:column", c, { color: VENTO, radius: 1, count: 50, speed: 9 });
        flash(dim, up(c, 1), 14, 5);
        sound(dim, "mob.breeze.wind_burst", c, 1, 0.7);
        sound(dim, "random.explode", c, 0.4, 1.5);
        for (const e of feridos.values()) if (living(e) && distXZ(e.location, c) < 5 && fere(p, e, dano * 0.7, 22)) empurra(e, dir, 0.1, 0.6);
      });
  });
});

// ======================= Maça da Aurora: Primeira Luz =======================
const CURA = 5;
def("primeira_luz", "Primeira Luz", "Ergue a maça até ela amanhecer e bate no chão. A onda dourada fere inimigos a até 7 blocos e cura um pouco os aliados.", 45, 500, (p, dano) => {
  const dim = p.dimension;
  playAct(p, "m_arte");
  swingTrail(p, "m_arte", OURO, true);
  ocupa(p, 34);
  const { dir } = rumo(p);
  fx(dim, "fendas:circle", up(p.location, 0.06), { color: OURO, radius: 4, life: 1 });
  sound(dim, "beacon.activate", p.location, 0.9, 1.4);
  // o sol nasce na cabeça da maça
  for (let k = 5; k < 15; k++)
    em_(p, k, () => {
      const sol = up(p.location, 3);
      const f = (k - 4) / 10;
      fx(dim, "fendas:glow", sol, { color: BRANCO, size: 0.5 + f * 0.6, life: 0.12 });
      fx(dim, "fendas:glow", sol, { color: clara(OURO, 0.6), size: 0.5 + f * 0.6, life: 0.15 });
      if (k % 2) fx(dim, "fendas:converge", sol, { color: OURO, radius: 2.6, life: 0.2, count: 26 });
      for (let i = 0; i < 4; i++) {
        const a = (i / 4) * TAU + k * 0.25;
        fx(dim, "fendas:streak", em(sol, Math.cos(a) * (0.7 + f), Math.sin(a) * (0.7 + f), 0), { color: OURO, dir: { x: Math.cos(a), y: Math.sin(a), z: 0 }, radius: 0.9, size: 0.12, life: 0.2 });
      }
      flash(dim, sol, 8 + Math.floor(f * 7), 3);
    });
  em_(p, 16, () => {
    const c = chao(dim, em(p.location, dir.x * 1.5, 0, dir.z * 1.5));
    fx(dim, "fendas:glow", up(c, 0.8), { color: BRANCO, size: 1.4, life: 0.12 });
    fx(dim, "fendas:glow", up(c, 0.8), { color: clara(OURO, 0.7), size: 1.4, life: 0.35 });
    fx(dim, "fendas:sigil", up(c, 0.1), { color: OURO, dir: { x: 0, y: 1, z: 0 }, radius: 4, life: 1 });
    fx(dim, "fendas:column", c, { color: OURO, radius: 0.8, count: 80, speed: 10 });
    fx(dim, "fendas:crack", up(c, 0.02), { color: OURO, radius: 2.4, life: 1.5 });
    fx(dim, "fendas:shards", up(c, 0.2), { color: PEDRA, count: 22, speed: 6, size: 0.15, radius: 0.6 });
    // doze raios de sol saem do chão
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * TAU;
      const d = { x: Math.cos(a), y: 0.35, z: Math.sin(a) };
      for (const r of [1, 2.4, 3.8]) fx(dim, "fendas:streak", roda(c, a, r, 0.3 + r * 0.3), { color: i % 2 ? OURO : BRANCO, dir: d, radius: 1.4, size: 0.2, life: 0.4 });
    }
    flash(dim, up(c, 1), 15, 10);
    sound(dim, "mace.heavy_smash_ground", c, 1, 0.9);
    sound(dim, "block.bell.hit", c, 1, 0.8);
    const tocados = new Set<string>();
    for (let k = 0; k < 10; k++)
      em_(p, k, () => {
        const r = 0.9 + k * 0.68;
        const n = 10 + k * 3;
        fx(dim, "fendas:ring", up(c, 0.14), { color: OURO, radius: r, count: 20 + k * 4 });
        for (let i = 0; i < n; i += 2) {
          const q = chao(dim, roda(c, (i / n) * TAU + k * 0.2, r));
          fx(dim, "fendas:column", q, { color: i % 4 ? OURO : BRANCO, radius: 0.15, count: 3, speed: 2.4 });
        }
        for (const e of enemiesNear(dim, up(c, 0.6), r + 0.5)) {
          if (tocados.has(e.id)) continue;
          tocados.add(e.id);
          if (!fere(p, e, dano, 30)) continue;
          empurra(e, norm(sub(e.location, c)), 0.9, 0.3);
          fx(dim, "fendas:burst", up(e.location, 1), { color: OURO, count: 16, speed: 5, size: 0.09 });
        }
        for (const a of playersNear(dim, c, r + 0.5)) {
          if (tocados.has(a.id)) continue;
          tocados.add(a.id);
          const h = a.getComponent("minecraft:health");
          if (!h || h.currentValue <= 0) continue;
          h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + CURA));
          fx(dim, "fendas:spiral", a.location, { color: OURO, radius: 0.8, count: 26, speed: 2.6 });
          fx(dim, "fendas:twinkle", up(a.location, 1.2), { color: OURO, count: 8, size: 0.2, life: 0.9, radius: 0.6 });
          sound(dim, "random.orb", a.location, 0.5, 1.2);
        }
      });
  });
});
