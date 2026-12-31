/**
 * Cinzas de Guerra novas da 0.13.29 (lista aprovada pelo Luis em 23/12). Clipes em art/blockbench/build_player_cinzas2.py.
 * Três servem em qualquer arma; as outras são de um tipo só. Uma Cinza gravada por arma.
 */
import { aoDefender } from "../combat/origens";
import { Entity, EntityDamageCause, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, Ability, eyeRay, potencia } from "./abilities";
import { TAU, chao, depois, em, empurra, fere, ocupa, roda, rumo } from "./golpe_util";
import { SKILLS } from "../build/memory";
import { addPostureExt, hurtHooks, isBehind, vidaExtra } from "../combat/combat";
import { playAct } from "../combat/anim";
import { getRT, maxSt } from "../combat/state";
import { speedTrail } from "../combat/trails";
import { getData } from "../core/data";
import { flash } from "../core/light";
import { RGBA, distXZ, enemiesNear, fx, line, living, msg, norm, now, playersNear, sound, sub, up } from "../core/util";
import { vfx } from "../core/vfx";
import { efeitoHostil } from "../combat/pvp";
import { raioBloco } from "../core/raio";

const ACO: RGBA = [0.85, 0.92, 0.95, 1];
const SANGUE: RGBA = [1, 0.3, 0.22, 1];
const OURO: RGBA = [1, 0.82, 0.38, 1];
const TREVAS: RGBA = [0.6, 0.3, 0.95, 1];
const LUAR: RGBA = [0.82, 0.9, 1, 1];
const MAR: RGBA = [0.45, 0.85, 1, 1];
const TERRA: RGBA = [0.62, 0.48, 0.34, 1];
const def = (a: Ability) => ABILITIES.set(a.id, a);
const dano = (id: string) => SKILLS[id].base * potencia();
const inverso = (d: Vector3): Vector3 => ({ x: -d.x, y: 0, z: -d.z });
const vira = (d: Vector3, g: number): Vector3 => {
  const a = (g * Math.PI) / 180;
  return { x: d.x * Math.cos(a) - d.z * Math.sin(a), y: 0, z: d.x * Math.sin(a) + d.z * Math.cos(a) };
};
export function salta(p: Player, dir: Vector3, forca: number, alto: number) {
  try {
    p.clearVelocity();
    p.applyImpulse({ x: dir.x * forca, y: alto, z: dir.z * forca });
  } catch {}
}
/** bloco sólido logo à frente (grama e flores não contam) */
function parede(p: Player, de: Vector3, dir: Vector3, d: number): boolean {
  try {
    return !!raioBloco(p.dimension, de, dir, d, { includePassableBlocks: false, includeLiquidBlocks: false });
  } catch {
    return true;
  }
}
/** golpes seguidos: por meio segundo o jogo só deixa passar o que exceder o último dano, então cada um manda a soma até ali */
export function rajada(p: Player) {
  const m = new Map<string, { t0: number; soma: number }>();
  return (e: Entity, d: number, postura: number) => {
    const t = now();
    let q = m.get(e.id);
    if (!q || t - q.t0 >= 10) m.set(e.id, (q = { t0: t, soma: 0 }));
    q.soma += d;
    return fere(p, e, q.soma, postura);
  };
}
/** cada acerto empurra: numa rajada, isso tiraria o alvo do próprio alcance do golpe */
const segura = (e: Entity) =>
  void system.run(() => {
    try {
      if (living(e)) e.clearVelocity();
    } catch {}
  });
/** inimigos num leque à frente */
export const leque = (p: Player, dir: Vector3, raio: number, cos: number) =>
  enemiesNear(p.dimension, p.location, raio, p).filter((e) => {
    const v = sub(e.location, p.location), l = Math.hypot(v.x, v.z);
    return l < 1 || (v.x * dir.x + v.z * dir.z) / l > cos;
  });

// ---------------- estados que duram ----------------
const espera = new Map<string, { ate: number; dano: number }>(); // Contra-Golpe
const grito = new Map<string, number>(); // Grito de Guerra
const furia = new Map<string, { ate: number; n: number; ultimo: number }>(); // Fúria do Lenhador
const marcas = new Map<string, { dono: string; ate: number; dano: number }>(); // Marca do Carrasco
export const cinzasTeste = { espera, grito, furia, marcas };
world.afterEvents.playerLeave.subscribe((ev) => [espera, grito, furia].forEach((m) => m.delete(ev.playerId)));

hurtHooks.push((ev) => {
  const t = now();
  const alvo = ev.hurtEntity;
  const quem = ev.damageSource.damagingEntity;
  // quem está em guarda devolve o golpe
  if (alvo.typeId === "minecraft:player") {
    const c = espera.get(alvo.id);
    if (c && t < c.ate && quem && quem.id !== alvo.id) {
      ev.cancel = true;
      espera.delete(alvo.id);
      aoDefender(alvo as Player, false);
      system.run(() => revida(alvo as Player, quem, c.dano));
    }
    return;
  }
  if (quem?.typeId !== "minecraft:player") return;
  if (t < (grito.get(quem.id) ?? 0)) ev.damage *= 1.2;
  if (ev.damageSource.cause !== EntityDamageCause.entityAttack) return;
  const f = furia.get(quem.id);
  if (f && t < f.ate) {
    if (t - f.ultimo > 60) f.n = 0;
    ev.damage *= 1 + 0.08 * f.n;
    if (t !== f.ultimo) f.n = Math.min(6, f.n + 1);
    f.ultimo = t;
    const n = f.n;
    system.run(() => {
      if (!living(alvo)) return;
      fx(alvo.dimension, "fendas:embers", up(alvo.location, 1), { color: SANGUE, count: 3 + n * 2, radius: 0.4 });
      if (n === 6) vfx(alvo.dimension, "onda_sangue", up(alvo.location, 1), { x: 0, y: 0, z: 1 }, { tam: 0.45 });
    });
  }
  const m = marcas.get(alvo.id);
  if (m && t < m.ate && m.dono === quem.id && isBehind(quem, alvo)) {
    marcas.delete(alvo.id);
    ev.damage += m.dano / vidaExtra(alvo);
    system.run(() => {
      if (!alvo.isValid) return;
      const q = up(alvo.location, 1);
      vfx(alvo.dimension, "pilar_trevas", alvo.location, { x: 0, y: 0, z: 1 }, { tam: 0.8 });
      vfx(alvo.dimension, "onda_trevas", up(alvo.location, 0.06), { x: 0, y: 0, z: 1 }, { tam: 1 });
      for (const r of [42, -42]) vfx(alvo.dimension, "corte_trevas", q, { x: 0, y: 0, z: 1 }, { rola: r, tam: 1.1 });
      fx(alvo.dimension, "fendas:burst", q, { color: TREVAS, count: 34, speed: 8, size: 0.1 });
      flash(alvo.dimension, q, 13, 4);
      sound(alvo.dimension, "random.explode", q, 0.5, 1.5);
      if (living(alvo)) addPostureExt(alvo, 40);
    });
  }
});

// ======================= qualquer arma =======================
def({
  id: "passo_fantasma",
  name: "Passo Fantasma",
  desc: "Você some, atravessa o inimigo à frente e corta pelas costas. Durante o passo, nada acerta você.",
  st: 28,
  cd: 180,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("passo_fantasma");
    playAct(p, "arte_passo");
    ocupa(p, 17);
    const { dir, alvo } = rumo(p);
    const o = { ...p.location };
    const r = getRT(p);
    r.dodgeUntil = Math.max(r.dodgeUntil, now() + 8);
    const longe = alvo ? Math.min(7, distXZ(alvo.location, o) + 2) : 5;
    fx(dim, "fendas:smoke", up(o, 0.8), { color: [0.16, 0.08, 0.28, 0.8], count: 14, radius: 0.5, size: 0.5, speed: 0.6 });
    sound(dim, "mob.endermen.portal", o, 0.5, 1.6);
    depois(p, 2, () => {
      vfx(dim, "onda_trevas", up(o, 0.06), dir, { tam: 0.6 });
      vfx(dim, "broca_trevas", em(o, dir.x, 1, dir.z), dir, { tam: 1 });
      speedTrail(p, TREVAS, 7, true);
    });
    // três passos curtos: para no primeiro lugar em que não cabe
    for (let i = 1; i <= 3; i++)
      depois(p, 2 + i, () => {
        const k = (longe * i) / 3;
        const q = chao(dim, { x: o.x + dir.x * k, y: p.location.y, z: o.z + dir.z * k });
        p.tryTeleport(q, { checkForBlocks: true, keepVelocity: false });
        fx(dim, "fendas:smoke", up(p.location, 0.9), { color: [0.2, 0.1, 0.34, 0.6], count: 5, radius: 0.3, size: 0.4, speed: 0.3 });
      });
    depois(p, 7, () => {
      const fim = p.location;
      const meio = em(fim, -dir.x * 1.6, 1.1, -dir.z * 1.6);
      vfx(dim, "corte_trevas", meio, inverso(dir), { rola: 12, tam: 1.25 });
      vfx(dim, "corte_trevas", meio, dir, { rola: -28, tam: 1 });
      sound(dim, "item.trident.throw", fim, 1, 0.8);
      const L = distXZ(fim, o);
      for (const e of enemiesNear(dim, em(o, dir.x * L * 0.5, 0, dir.z * L * 0.5), L / 2 + 2, p)) {
        const v = sub(e.location, o);
        if (Math.abs(v.x * dir.z - v.z * dir.x) > 1.7) continue;
        if (!fere(p, e, d, 16)) continue;
        fx(dim, "fendas:burst", up(e.location, 1), { color: TREVAS, count: 18, speed: 6, size: 0.09 });
        flash(dim, up(e.location, 1), 11, 3);
      }
    });
    return true;
  },
});

def({
  id: "grito_guerra",
  name: "Grito de Guerra",
  desc: "Um brado que fortalece você e os aliados a até 10 blocos: +20% de dano por 12 s, recupera stamina e abala a postura dos inimigos próximos.",
  st: 22,
  cd: 500,
  cast: (p) => {
    const dim = p.dimension;
    playAct(p, "arte_grito");
    ocupa(p, 20);
    fx(dim, "fendas:converge", up(p.location, 1.2), { color: OURO, radius: 3, life: 0.3, count: 40 });
    depois(p, 7, () => {
      const c = p.location;
      const { dir } = rumo(p);
      sound(dim, "mob.ravager.roar", c, 1, 1.1);
      sound(dim, "raid.horn", c, 0.5, 1.4);
      vfx(dim, "pilar_ouro", c, dir, { tam: 0.9 });
      for (let i = 0; i < 3; i++) depois(p, i * 3, () => vfx(dim, "onda_ouro", up(c, 0.08 + i * 0.5), dir, { tam: 1.1 + i * 0.45 }));
      vfx(dim, "raios", up(c, 0.05), dir, { tam: 1.2 });
      flash(dim, up(c, 1.4), 14, 6);
      for (const a of playersNear(dim, c, 10)) {
        grito.set(a.id, now() + 240);
        const r = getRT(a);
        r.st = Math.min(maxSt(getData(a)), r.st + 25);
        fx(dim, "fendas:spiral", a.location, { color: OURO, radius: 0.8, count: 26, speed: 3 });
        for (let k = 20; k < 240; k += 20)
          system.runTimeout(() => {
            if (a.isValid && now() < (grito.get(a.id) ?? 0)) fx(a.dimension, "fendas:mote", up(a.location, 0.4), { color: OURO, count: 4, speed: 0.8, radius: 0.5 });
          }, k);
        if (a.id !== p.id) msg(a, `§6O grito de ${p.name} fortalece você.`);
      }
      for (const e of enemiesNear(dim, c, 6)) {
        addPostureExt(e, 30);
        empurra(e, norm(sub(e.location, c)), 0.7, 0.2);
      }
    });
    return true;
  },
});

def({
  id: "contra_golpe",
  name: "Contra-Golpe",
  desc: "Assume uma guarda por pouco mais de 1 s. O próximo ataque que acertaria você não fere, e volta em dobro, abalando muito a postura.",
  st: 20,
  cd: 180,
  cast: (p) => {
    const dim = p.dimension;
    playAct(p, "arte_contra");
    ocupa(p, 26);
    espera.set(p.id, { ate: now() + 26, dano: dano("contra_golpe") });
    const { dir } = rumo(p);
    vfx(dim, "fio_aco", em(p.location, dir.x * 0.6, 1.2, dir.z * 0.6), dir, { rola: 24, tam: 0.7 });
    fx(dim, "fendas:sigil", em(p.location, dir.x * 0.9, 1.2, dir.z * 0.9), { color: ACO, dir, radius: 1.1, life: 1.2 });
    sound(dim, "item.shield.block", p.location, 0.6, 1.6);
    return true;
  },
});
function revida(p: Player, e: Entity, d: number) {
  if (!p.isValid) return;
  const dim = p.dimension;
  const r = getRT(p);
  r.dodgeUntil = Math.max(r.dodgeUntil, now() + 10);
  playAct(p, "arte_revide");
  ocupa(p, 13);
  const q0 = up(p.location, 1.2);
  sound(dim, "random.anvil_land", q0, 0.6, 1.7);
  fx(dim, "fendas:burst", q0, { color: ACO, count: 26, speed: 7, size: 0.09 });
  vfx(dim, "onda_aco", q0, { x: 0, y: 0, z: 1 }, { tam: 0.6 });
  flash(dim, q0, 14, 4);
  if (living(e)) efeitoHostil(e, "slowness", 14, { amplifier: 5, showParticles: false });
  depois(p, 5, () => {
    if (!living(e) || distXZ(e.location, p.location) > 6) return;
    const v = sub(e.location, p.location);
    const dir = norm({ x: v.x, y: 0, z: v.z });
    const q = up(e.location, 1);
    vfx(dim, "corte_aco", q, dir, { rola: 38, tam: 1.3 });
    vfx(dim, "corte_aco", q, dir, { rola: -38, tam: 1.1 });
    vfx(dim, "onda_aco", up(e.location, 0.06), dir, { tam: 0.9 });
    fere(p, e, d, 60);
    empurra(e, dir, 0.9, 0.3);
    sound(dim, "item.trident.hit", q, 1, 0.9);
    sound(dim, "random.explode", q, 0.3, 1.8);
  });
}

// ======================= machado =======================
def({
  id: "machado_giratorio",
  name: "Machado Giratório",
  desc: "Arremessa o machado girando por 11 blocos. Ele fere na ida e na volta, até retornar à sua mão.",
  st: 30,
  cd: 220,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("machado_giratorio");
    playAct(p, "arte_disco");
    ocupa(p, 27);
    const { dir } = rumo(p);
    depois(p, 6, () => {
      const o = em(p.location, dir.x * 0.8, 1.1, dir.z * 0.8);
      const disco = vfx(dim, "disco", o, dir, { tam: 1 });
      const ida = new Set<string>(), volta = new Set<string>();
      const corta = rajada(p); // a volta chega antes de o alvo poder levar outro golpe inteiro
      let pos = o;
      let chegou = 0;
      sound(dim, "item.trident.throw", o, 1, 0.7);
      const passo = (k: number) => {
        // vai rápido, para no ar e volta para a mão, onde quer que ela esteja
        const q = k <= 8 && !chegou ? em(pos, dir.x * 1.4, 0, dir.z * 1.4) : (() => {
          const v = sub(up(p.location, 1.1), pos), l = Math.hypot(v.x, v.y, v.z) || 1, s = Math.min(l, 1.5);
          return em(pos, (v.x / l) * s, (v.y / l) * s, (v.z / l) * s);
        })();
        if (k <= 8 && !chegou && parede(p, pos, dir, 1.6)) {
          chegou = k;
          fx(dim, "fendas:shards", pos, { color: TERRA, count: 12, speed: 5, size: 0.1 });
          sound(dim, "random.anvil_land", pos, 0.4, 1.6);
        } else pos = q;
        try {
          disco?.teleport(pos);
        } catch {}
        if (k % 2 === 0) fx(dim, "fendas:streak", pos, { color: ACO, dir, radius: 1, size: 0.12, life: 0.25 });
        if (k % 4 === 0) sound(dim, "mob.enderdragon.flap", pos, 0.35, 2);
        const ja = k <= 8 && !chegou ? ida : volta;
        for (const e of enemiesNear(dim, em(pos, 0, -0.9, 0), 1.8, p)) {
          if (ja.has(e.id)) continue;
          ja.add(e.id);
          if (!corta(e, d, 14)) continue;
          segura(e);
          vfx(dim, "fio_aco", up(e.location, 1), dir, { rola: ja === ida ? 15 : -165, tam: 0.8 });
          fx(dim, "fendas:burst", up(e.location, 1), { color: ACO, count: 12, speed: 5, size: 0.08 });
          sound(dim, "item.trident.hit", e.location, 0.8, 0.8);
        }
        if ((k > 8 || chegou) && distXZ(pos, p.location) < 1.3) {
          try {
            disco?.remove();
          } catch {}
          sound(dim, "random.anvil_land", p.location, 0.25, 1.9);
          vfx(dim, "onda_aco", up(p.location, 0.9), dir, { tam: 0.35 });
          return;
        }
        if (k < 32) depois(p, 1, () => passo(k + 1));
      };
      passo(1);
    });
    return true;
  },
});

def({
  id: "furia_lenhador",
  name: "Fúria do Lenhador",
  desc: "Por 12 s, cada acerto seguido do machado bate 8% mais forte, até 48%. Passar 3 s sem acertar zera a fúria.",
  st: 26,
  cd: 480,
  cast: (p) => {
    const dim = p.dimension;
    playAct(p, "arte_furia");
    ocupa(p, 18);
    depois(p, 5, () => {
      vfx(dim, "onda_sangue", up(p.location, 1), { x: 0, y: 0, z: 1 }, { tam: 0.4 });
      sound(dim, "random.anvil_land", p.location, 0.4, 0.9);
    });
    depois(p, 8, () => {
      const c = p.location;
      furia.set(p.id, { ate: now() + 240, n: 0, ultimo: now() });
      vfx(dim, "pilar_sangue", c, { x: 0, y: 0, z: 1 }, { tam: 0.9 });
      vfx(dim, "onda_sangue", up(c, 0.06), { x: 0, y: 0, z: 1 }, { tam: 1.3 });
      fx(dim, "fendas:crack", up(c, 0.03), { color: SANGUE, radius: 2.4, life: 1.4 });
      flash(dim, up(c, 1), 13, 5);
      sound(dim, "mob.ravager.roar", c, 1, 0.8);
      for (let k = 6; k < 240; k += 6)
        depois(p, k, () => {
          const f = furia.get(p.id);
          if (f && now() < f.ate) fx(dim === p.dimension ? dim : p.dimension, "fendas:embers", up(p.location, 0.7), { color: SANGUE, count: 2 + f.n, radius: 0.45, size: 0.08 });
        });
    });
    return true;
  },
});

// ======================= adaga =======================
def({
  id: "danca_sombras",
  name: "Dança das Sombras",
  desc: "Cinco cortes vindos de lados diferentes: você salta em volta do alvo e termina às costas dele.",
  st: 34,
  cd: 280,
  cast: (p) => {
    const dim = p.dimension;
    const { dir, alvo } = rumo(p);
    if (!alvo || distXZ(alvo.location, p.location) > 7) {
      msg(p, "§7Chegue mais perto do alvo.");
      return false;
    }
    const d = dano("danca_sombras");
    playAct(p, "arte_sombras");
    ocupa(p, 21);
    const corta = rajada(p);
    const r = getRT(p);
    r.dodgeUntil = Math.max(r.dodgeUntil, now() + 17);
    const a0 = Math.atan2(-dir.z, -dir.x);
    [3, 6, 9, 12, 15].forEach((t, i) => {
      depois(p, t - 1, () => {
        if (!living(alvo)) return;
        fx(dim, "fendas:smoke", up(p.location, 0.9), { color: [0.2, 0.1, 0.34, 0.75], count: 8, radius: 0.35, size: 0.45, speed: 0.4 });
        const q = chao(dim, roda(alvo.location, a0 + [2.2, -2.0, 1.1, -1.2, Math.PI][i], 1.7));
        p.tryTeleport(q, { checkForBlocks: true, keepVelocity: false });
      });
      depois(p, t, () => {
        if (!living(alvo)) return;
        const v = norm({ x: alvo.location.x - p.location.x, y: 0, z: alvo.location.z - p.location.z });
        const q = up(alvo.location, 1);
        const fim = i === 4;
        vfx(dim, "corte_trevas", q, v, { rola: [30, -150, 65, -20, 90][i], tam: fim ? 1.35 : 0.85 });
        corta(alvo, fim ? d * 2 : d, fim ? 20 : 5);
        fx(dim, "fendas:burst", q, { color: TREVAS, count: fim ? 26 : 9, speed: 6, size: 0.08 });
        sound(dim, "item.trident.throw", q, 0.7, 1.4 + i * 0.08);
        if (!fim) return;
        vfx(dim, "onda_trevas", up(alvo.location, 0.06), v, { tam: 0.9 });
        flash(dim, q, 12, 4);
        sound(dim, "mob.endermen.portal", q, 0.6, 1.4);
      });
    });
    return true;
  },
});

def({
  id: "marca_carrasco",
  name: "Marca do Carrasco",
  desc: "Crava uma marca no inimigo por 10 s. O próximo golpe seu pelas costas dele estoura a marca e ignora a couraça.",
  st: 24,
  cd: 320,
  cast: (p) => {
    const t = eyeRay(p, 4);
    if (!t) {
      msg(p, "§7Chegue mais perto do alvo.");
      return false;
    }
    const dim = p.dimension;
    const d = dano("marca_carrasco");
    playAct(p, "arte_marca");
    ocupa(p, 14);
    depois(p, 5, () => {
      if (!living(t)) return;
      const { dir } = rumo(p);
      const q = up(t.location, 1);
      vfx(dim, "broca_trevas", q, dir, { tam: 0.45 });
      vfx(dim, "onda_trevas", q, dir, { tam: 0.4 });
      fere(p, t, d, 6);
      if (!living(t)) return;
      if (marcas.size > 100) marcas.clear();
      marcas.set(t.id, { dono: p.id, ate: now() + 200, dano: d * 3 });
      sound(dim, "block.bell.hit", q, 0.7, 0.5);
      for (let k = 0; k < 200; k += 8)
        depois(p, k, () => {
          if (living(t) && marcas.get(t.id)?.dono === p.id) fx(t.dimension, "fendas:sigil", { ...t.location, y: t.getHeadLocation().y + 0.9 }, { color: TREVAS, dir: { x: 0, y: 1, z: 0 }, radius: 0.75, life: 0.5 });
        });
    });
    return true;
  },
});

// ======================= alabarda =======================
def({
  id: "lua_cheia",
  name: "Lua Cheia",
  desc: "A lua nasce às suas costas e a alabarda varre tudo a 5,5 blocos em volta, jogando os inimigos para longe.",
  st: 40,
  cd: 320,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("lua_cheia");
    playAct(p, "arte_lua");
    ocupa(p, 25);
    const { dir } = rumo(p);
    vfx(dim, "lua_cheia", em(p.location, -dir.x * 1.6, 0.6, -dir.z * 1.6), dir, { tam: 1 });
    fx(dim, "fendas:converge", up(p.location, 1.2), { color: LUAR, radius: 4, life: 0.4, count: 50 });
    sound(dim, "beacon.activate", p.location, 0.8, 1.7);
    [8, 10, 12, 14].forEach((t, i) =>
      depois(p, t, () => {
        vfx(dim, "corte_lua", up(p.location, 0.95 + (i % 2) * 0.15), vira(dir, -i * 90), { rola: i % 2 ? 7 : -7, tam: 1.75 });
        sound(dim, "item.trident.throw", p.location, 0.8, 0.6 + i * 0.07);
      })
    );
    depois(p, 11, () => {
      const c = p.location;
      vfx(dim, "onda_lua", up(c, 0.06), dir, { tam: 1.6 });
      flash(dim, up(c, 1.2), 14, 5);
      for (const e of enemiesNear(dim, c, 5.5, p)) {
        if (!fere(p, e, d, 26)) continue;
        empurra(e, norm(sub(e.location, c)), 1.2, 0.35);
        fx(dim, "fendas:burst", up(e.location, 1), { color: LUAR, count: 14, speed: 6, size: 0.09 });
      }
      fx(dim, "fendas:twinkle", up(c, 1.4), { color: LUAR, count: 24, radius: 4, size: 0.18, life: 1 });
    });
    return true;
  },
});

def({
  id: "salto_dragao",
  name: "Salto do Dragão",
  desc: "Salta alto na direção do alvo e desce cravando a alabarda. A pancada racha o chão em 3,5 blocos. Sem dano de queda.",
  st: 42,
  cd: 340,
  cast: (p) => {
    if (!p.isOnGround) {
      msg(p, "§7Você precisa estar no chão.");
      return false;
    }
    const dim = p.dimension;
    const d = dano("salto_dragao");
    playAct(p, "arte_dragao");
    ocupa(p, 34);
    const { dir, alvo } = rumo(p);
    const longe = Math.min(8, alvo ? distXZ(alvo.location, p.location) : 5);
    depois(p, 5, () => {
      vfx(dim, "onda_sangue", up(p.location, 0.06), dir, { tam: 0.8 });
      vfx(dim, "pilar_sangue", p.location, dir, { tam: 0.5 });
      salta(p, dir, 0.05 + longe * 0.055, 0.95);
      speedTrail(p, SANGUE, 14, true);
      sound(dim, "mob.enderdragon.flap", p.location, 1, 0.8);
    });
    p.addEffect("slow_falling", 6, { amplifier: 0, showParticles: false });
    // cai mais rápido do que subiu e bate ao tocar o chão
    let caiu = false;
    for (let k = 14; k <= 46; k++)
      depois(p, k, () => {
        if (caiu) return;
        if (k === 14) {
          p.applyImpulse({ x: 0, y: -1.1, z: 0 });
          sound(dim, "mob.enderdragon.growl", p.location, 0.35, 1.6);
          for (const s of [-0.7, 0.7]) vfx(dim, "estrela_sangue", chao(dim, em(p.location, dir.z * s, 0, -dir.x * s)), dir, { tam: 0.8 });
        }
        p.addEffect("resistance", 6, { amplifier: 4, showParticles: false }); // sem dano de queda
        if (!p.isOnGround && !p.isInWater && k < 46) return;
        caiu = true;
        const c = chao(dim, em(p.location, dir.x * 1.1, 0, dir.z * 1.1));
        vfx(dim, "onda_terra", up(c, 0.06), dir, { tam: 1.2 });
        vfx(dim, "onda_sangue", up(c, 0.1), dir, { tam: 0.9 });
        vfx(dim, "pilar_sangue", c, dir, { tam: 0.75 });
        for (let i = 0; i < 5; i++) {
          const a = Math.atan2(dir.z, dir.x) + (i / 5) * TAU;
          vfx(dim, "fenda_terra", up(chao(dim, roda(c, a, 1.3)), 0.03), { x: Math.cos(a), y: 0, z: Math.sin(a) }, { tam: 1 });
          vfx(dim, "picos_terra", chao(dim, roda(c, a + 0.4, 2.3)), { x: Math.cos(a), y: 0, z: Math.sin(a) }, { tam: 0.55 });
        }
        fx(dim, "fendas:shards", up(c, 0.3), { color: TERRA, count: 34, speed: 8, size: 0.16, radius: 0.6 });
        flash(dim, up(c, 1), 15, 5);
        sound(dim, "mace.heavy_smash_ground", c, 1, 0.7);
        sound(dim, "random.explode", c, 0.5, 0.9);
        for (const e of enemiesNear(dim, c, 3.5, p)) if (fere(p, e, d, 36)) empurra(e, norm(sub(e.location, c)), 0.7, 0.5);
      });
    return true;
  },
});

// ======================= espada =======================
def({
  id: "corte_lunar",
  name: "Corte Lunar",
  desc: "O corte se solta da espada e voa 14 blocos, atravessando os inimigos no caminho.",
  st: 30,
  cd: 200,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("corte_lunar");
    playAct(p, "arte_lunar");
    ocupa(p, 18);
    const { dir } = rumo(p);
    fx(dim, "fendas:converge", up(p.location, 1), { color: LUAR, radius: 2, life: 0.25, count: 34 });
    sound(dim, "block.amethyst_block.chime", p.location, 1, 0.8);
    depois(p, 6, () => vfx(dim, "corte_lua", em(p.location, dir.x * 0.6, 1.1, dir.z * 0.6), dir, { rola: 6, tam: 1.25 }));
    depois(p, 7, () => {
      let pos = em(p.location, dir.x * 1.6, 1.05, dir.z * 1.6);
      const lam = vfx(dim, "lamina_lua", pos, dir, { rola: 6, tam: 1 });
      const ja = new Set<string>();
      sound(dim, "item.trident.riptide_1", pos, 0.8, 1.5);
      const voa = (k: number) => {
        const q = em(pos, dir.x * 1.15, 0, dir.z * 1.15);
        const bateu = parede(p, pos, dir, 1.4);
        pos = bateu ? pos : q;
        try {
          lam?.teleport(pos);
        } catch {}
        fx(dim, "fendas:twinkle", pos, { color: LUAR, count: 3, radius: 1.3, size: 0.12, life: 0.5 });
        for (const e of enemiesNear(dim, em(pos, 0, -0.8, 0), 2.1, p)) {
          if (ja.has(e.id)) continue;
          ja.add(e.id);
          if (!fere(p, e, d, 14)) continue;
          fx(dim, "fendas:burst", up(e.location, 1), { color: LUAR, count: 18, speed: 6, size: 0.09 });
          vfx(dim, "onda_lua", up(e.location, 1), dir, { tam: 0.4 });
          sound(dim, "item.trident.hit", e.location, 0.8, 1.4);
        }
        if (k < 12 && !bateu) return depois(p, 1, () => voa(k + 1));
        vfx(dim, "onda_lua", pos, dir, { tam: 0.7 });
        fx(dim, "fendas:burst", pos, { color: LUAR, count: 20, speed: 5, size: 0.08 });
        flash(dim, pos, 11, 3);
        try {
          lam?.remove();
        } catch {}
      };
      voa(1);
    });
    return true;
  },
});

// ======================= maça =======================
def({
  id: "sino_quebrado",
  name: "Sino Quebrado",
  desc: "Golpeia um sino que só você vê. Três ondas de som ferem, desaceleram e arrasam a postura num raio de 6 blocos.",
  st: 40,
  cd: 380,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("sino_quebrado");
    playAct(p, "arte_sino");
    ocupa(p, 24);
    const { dir } = rumo(p);
    const s0 = em(p.location, dir.x * 1.9, 0.5, dir.z * 1.9);
    depois(p, 3, () => {
      vfx(dim, "sino", s0, dir, { tam: 0.75 });
      sound(dim, "block.amethyst_block.resonate", s0, 0.8, 0.6);
    });
    depois(p, 10, () => {
      const c = p.location;
      sound(dim, "block.bell.hit", s0, 1, 0.5);
      sound(dim, "block.bell.hit", s0, 1, 0.75);
      fx(dim, "fendas:shards", up(s0, 0.8), { color: OURO, count: 34, speed: 7, size: 0.12 });
      flash(dim, up(s0, 0.6), 14, 6);
      const bate = rajada(p);
      [0, 4, 8].forEach((k, i) =>
        depois(p, k, () => {
          vfx(dim, "onda_ouro", up(c, 0.08 + i * 0.45), dir, { tam: 1 + i * 0.45 });
          if (!i) vfx(dim, "raios", up(c, 0.05), dir, { tam: 1.25 });
          sound(dim, "block.bell.hit", c, 0.7 - i * 0.15, 0.6 + i * 0.12);
          for (const e of enemiesNear(dim, c, 6, p)) {
            if (!bate(e, d / 3, 30)) continue;
            e.addEffect("slowness", 40, { amplifier: 2, showParticles: false });
            fx(dim, "fendas:burst", up(e.location, 1.2), { color: OURO, count: 8, speed: 4, size: 0.08 });
          }
        })
      );
    });
    return true;
  },
});

// ======================= lança =======================
def({
  id: "mil_estocadas",
  name: "Mil Estocadas",
  desc: "Uma rajada de oito estocadas à frente, fechada por uma última que atravessa e arremessa.",
  st: 38,
  cd: 300,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("mil_estocadas");
    playAct(p, "arte_mil");
    ocupa(p, 27);
    const { dir } = rumo(p);
    const fura = rajada(p);
    const lado = { x: dir.z, z: -dir.x };
    for (let i = 0; i < 8; i++)
      depois(p, 4 + Math.round(i * 1.8), () => {
        const a = (Math.random() - 0.5) * 1.1, h = 0.8 + Math.random() * 0.8;
        const o = em(p.location, dir.x * 1.2 + lado.x * a, h, dir.z * 1.2 + lado.z * a);
        if (i % 2 === 0) vfx(dim, "broca_aco", o, vira(dir, a * 10), { tam: 0.42 });
        line(dim, "fendas:streak", o, em(o, dir.x * 3, 0, dir.z * 3), 0.9, { color: ACO, dir, radius: 1.2, size: 0.12, life: 0.18 });
        sound(dim, "item.trident.throw", o, 0.5, 1.5 + i * 0.05);
        for (const e of leque(p, dir, 4.4, 0.8)) if (fura(e, d, 4)) segura(e), fx(dim, "fendas:burst", up(e.location, h), { color: ACO, count: 6, speed: 5, size: 0.07 });
      });
    depois(p, 20, () => {
      const o = em(p.location, dir.x * 1.4, 1.1, dir.z * 1.4);
      vfx(dim, "broca_aco", o, dir, { tam: 1.2 });
      vfx(dim, "onda_aco", up(p.location, 0.06), dir, { tam: 0.8 });
      salta(p, dir, 0.7, 0.03);
      flash(dim, o, 12, 3);
      sound(dim, "item.trident.riptide_2", o, 0.8, 1.2);
      for (const e of leque(p, dir, 5.4, 0.8)) {
        if (!fura(e, d * 3, 22)) continue;
        empurra(e, dir, 1.3, 0.35);
        vfx(dim, "corte_aco", up(e.location, 1), dir, { rola: 20, tam: 0.8 });
      }
    });
    return true;
  },
});

// ======================= tridente =======================
def({
  id: "mare_alta",
  name: "Maré Alta",
  desc: "Ergue uma onda que corre 9 blocos à frente, fere e arrasta os inimigos com ela. Apaga o fogo do grupo no caminho.",
  st: 38,
  cd: 320,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("mare_alta");
    playAct(p, "arte_mare");
    ocupa(p, 22);
    const { dir } = rumo(p);
    fx(dim, "fendas:converge", up(p.location, 0.4), { color: MAR, radius: 3, life: 0.35, count: 44 });
    sound(dim, "ambient.underwater.enter", p.location, 1, 0.9);
    depois(p, 8, () => {
      const o = p.location;
      vfx(dim, "corte_mar", em(o, dir.x * 0.8, 1.2, dir.z * 0.8), dir, { rola: -80, tam: 1.2 });
      vfx(dim, "onda_mar", up(o, 0.06), dir, { tam: 0.9 });
      sound(dim, "item.trident.riptide_3", o, 1, 0.8);
      const ja = new Set<string>();
      let q = chao(dim, em(o, dir.x * 1.5, 0, dir.z * 1.5));
      for (let i = 0; i < 6; i++)
        depois(p, i * 3, () => {
          q = chao(dim, { x: o.x + dir.x * (1.5 + i * 1.5), y: q.y, z: o.z + dir.z * (1.5 + i * 1.5) });
          vfx(dim, "vaga", q, dir, { tam: 0.75 + i * 0.07 });
          fx(dim, "fendas:burst", up(q, 1), { color: [0.85, 0.97, 1, 1], count: 14, speed: 5, size: 0.09 });
          sound(dim, "liquid_trident.riptide", q, 0.4, 1);
          for (const e of enemiesNear(dim, up(q, 0.4), 2.7, p)) {
            if (!ja.has(e.id)) {
              ja.add(e.id);
              fere(p, e, d, 18);
            }
            empurra(e, dir, 1.05, 0.22);
            if (living(e)) e.addEffect("slowness", 50, { amplifier: 1, showParticles: false });
          }
          for (const a of playersNear(dim, q, 3)) a.extinguishFire(true);
        });
      depois(p, 18, () => {
        vfx(dim, "onda_mar", up(q, 0.06), dir, { tam: 1.2 });
        vfx(dim, "funil_mar", q, dir, { tam: 0.7 });
      });
    });
    return true;
  },
});
