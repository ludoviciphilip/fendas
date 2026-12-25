/** Cinzas do arco (0.13.30), para montar um Arqueiro. Clipes em art/blockbench/build_player_distancia.py. */
import { Entity, Player, Vector3, system } from "@minecraft/server";
import { ABILITIES, Ability, enemiesAlong, potencia, rayReach, rotateY } from "./abilities";
import { chao, depois, empurra, ocupa } from "./golpe_util";
import { SKILLS } from "../build/memory";
import { addPostureExt } from "../combat/combat";
import { playAct } from "../combat/anim";
import { olhoFalcao } from "../combat/distancia";
import { aimDir, lockTarget } from "../combat/lockon";
import { launch } from "../combat/projectiles";
import { getRT } from "../combat/state";
import { flash } from "../core/light";
import { RGBA, add, dealDamage, enemiesNear, fx, line, living, mul, norm, now, sound, sub, up } from "../core/util";
import { vfx, voa } from "../core/vfx";
import { ehForte } from "../realm/faixas";
import { efeitoHostil } from "../combat/pvp";

const VENTO: RGBA = [0.62, 0.95, 0.86, 1];
const ASTRO: RGBA = [0.75, 0.86, 1, 1];
const SANGUE: RGBA = [1, 0.28, 0.2, 1];
const OURO: RGBA = [1, 0.82, 0.38, 1];
const ACO: RGBA = [0.85, 0.92, 0.95, 1];
const CEU: Vector3 = { x: 0, y: 0, z: 1 };
const def = (a: Ability) => ABILITIES.set(a.id, a);
const dano = (id: string) => SKILLS[id].base * potencia();
const olho = (p: Player, dir: Vector3) => add(p.getHeadLocation(), add(mul(dir, 1), { x: 0, y: -0.15, z: 0 }));
const peito = (e: Entity) => up(e.location, 1);

/** acertos seguidos no mesmo alvo: cada um manda a soma dos últimos dez ticks */
function crava() {
  const m = new Map<string, { t: number; soma: number }>();
  return (p: Player, e: Entity, d: number, postura: number) => {
    let q = m.get(e.id);
    if (!q || now() - q.t >= 10) m.set(e.id, (q = { t: now(), soma: 0 }));
    q.soma += d;
    if (!dealDamage(e, q.soma, p, "magic", "distancia")) return false;
    if (living(e)) addPostureExt(e, postura);
    return true;
  };
}
function flecha(p: Player, dir: Vector3, cor: RGBA, vel: number, acerta: (pos: Vector3, e?: Entity) => void, homing = 0) {
  const dim = p.dimension;
  launch({
    dim, pos: olho(p, dir), vel: mul(dir, vel), owner: p, ttl: 26, radius: 0.5, particle: "", hits: "inimigos", homing, onHit: acerta,
    trail: (q) => fx(dim, "fendas:streak", q, { color: cor, dir, radius: 1.5, size: 0.08, life: 0.18 }),
  });
}

def({
  id: "flecha_estelar",
  name: "Flecha Estelar",
  desc: "Puxa a corda até o céu responder. O disparo atravessa tudo em 32 blocos.",
  st: 44,
  cd: 360,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("flecha_estelar");
    playAct(p, "arte_estelar");
    ocupa(p, 32);
    sound(dim, "beacon.activate", p.location, 0.7, 1.7);
    for (const k of [3, 9, 15]) depois(p, k, () => fx(dim, "fendas:converge", olho(p, aimDir(p)), { color: ASTRO, radius: 2.6 - k * 0.1, life: 0.3, count: 30 }));
    depois(p, 9, () => vfx(dim, "onda_ceu", up(p.location, 0.06), CEU, { tam: 0.9 }));
    depois(p, 21, () => {
      const dir = aimDir(p);
      const o = olho(p, dir);
      const L = rayReach(p, o, dir, 32);
      // a estrela voa pela linha do tiro, e cada um leva o dano quando ela passa por ele
      const fim = voa(dim, "estrela", o, add(o, mul(dir, L)), 1.2);
      vfx(dim, "onda_ceu", o, dir, { tam: 0.8 });
      for (let k = 2; k < L; k += 7) vfx(dim, "broca_aco", add(o, mul(dir, k)), dir, { tam: 0.8 });
      line(dim, "fendas:streak", o, add(o, mul(dir, L)), 1, { color: ASTRO, dir, radius: 2, size: 0.24, life: 0.4 });
      line(dim, "fendas:twinkle", o, add(o, mul(dir, L)), 1.6, { color: ASTRO, size: 0.18, life: 0.9 });
      flash(dim, o, 15, 4);
      sound(dim, "random.bow", o, 1, 0.5);
      sound(dim, "item.trident.riptide_3", o, 0.7, 1.4);
      for (const e of enemiesAlong(dim, o, dir, L, 1.1, p)) {
        const v = sub(peito(e), o);
        depois(p, Math.max(1, Math.round(fim * Math.min(1, Math.hypot(v.x, v.y, v.z) / Math.max(1, L)))), () => {
          if (!living(e)) return;
          const q = peito(e), c = chao(dim, e.location);
          if (!dealDamage(e, d, p, "magic", "distancia")) return;
          vfx(dim, "estrela", c, dir, { tam: 0.9 });
          vfx(dim, "onda_ceu", up(c, 0.06), CEU, { tam: 0.9 });
          fx(dim, "fendas:burst", q, { color: ASTRO, count: 24, speed: 7, size: 0.1 });
          if (!living(e)) return;
          addPostureExt(e, 45);
          empurra(e, dir, 1, 0.25);
        });
      }
      try {
        p.applyKnockback({ x: -dir.x * 0.5, z: -dir.z * 0.5 }, 0.05);
      } catch {}
    });
    return true;
  },
});

def({
  id: "leque_flechas",
  name: "Leque de Flechas",
  desc: "Sete flechas de uma vez num leque aberto. De perto, várias acertam o mesmo alvo.",
  st: 28,
  cd: 180,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("leque_flechas");
    const bate = crava();
    playAct(p, "ar_solta");
    ocupa(p, 9);
    const m = aimDir(p);
    vfx(dim, "fio_vento", olho(p, m), m, { tam: 1.1 });
    sound(dim, "random.bow", p.location, 1, 0.9);
    sound(dim, "mob.enderdragon.flap", p.location, 0.4, 1.8);
    for (let i = -3; i <= 3; i++)
      flecha(p, rotateY(m, i * 9), VENTO, 2.3, (q, e) => {
        if (e) bate(p, e, d, 7);
        fx(dim, "fendas:burst", q, { color: VENTO, count: 7, speed: 4, size: 0.08 });
        if (i % 2 === 0) sound(dim, "random.bowhit", q, 0.6, 1.2);
      });
    return true;
  },
});

def({
  id: "flecha_ancora",
  name: "Flecha-Âncora",
  desc: "Prende o inimigo ao chão por 4 s. Os mais fortes se soltam em 1,5 s.",
  st: 26,
  cd: 300,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("flecha_ancora");
    playAct(p, "ar_solta");
    ocupa(p, 9);
    sound(dim, "random.bow", p.location, 1, 0.6);
    flecha(p, aimDir(p), ACO, 2.5, (q, e) => {
      sound(dim, "random.anvil_land", q, 0.5, 1.3);
      fx(dim, "fendas:shards", q, { color: ACO, count: 14, speed: 5, size: 0.1 });
      if (!e) return;
      dealDamage(e, d, p, "magic", "distancia");
      if (!living(e)) return;
      addPostureExt(e, 20);
      const T = ehForte(e) ? 30 : 80;
      const o = { ...e.location };
      efeitoHostil(e, "slowness", T, { amplifier: 9, showParticles: false });
      vfx(dim, "picos_terra", chao(dim, o), CEU, { tam: 0.7 });
      for (let k = 0; k < T; k += 5)
        system.runTimeout(() => {
          if (!living(e)) return;
          try {
            e.clearVelocity();
          } catch {}
          for (let i = 0; i < 3; i++) {
            const a = (i / 3) * Math.PI * 2;
            const pe = { x: o.x + Math.cos(a) * 1.7, y: o.y + 0.1, z: o.z + Math.sin(a) * 1.7 };
            line(dim, "fendas:mote", pe, peito(e), 0.45, { color: ACO, size: 0.08, life: 0.3, speed: 0 });
          }
        }, k);
    }, 0.12);
    return true;
  },
});

def({
  id: "salto_falcao",
  name: "Salto do Falcão",
  desc: "Salta para trás e dispara três flechas no ar. Durante o salto, nada acerta você.",
  st: 24,
  cd: 140,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("salto_falcao");
    const bate = crava();
    playAct(p, "arte_recuo");
    ocupa(p, 14);
    const m0 = aimDir(p);
    const h = norm({ x: m0.x, y: 0, z: m0.z });
    const r = getRT(p);
    r.dodgeUntil = Math.max(r.dodgeUntil, now() + 11);
    depois(p, 2, () => {
      p.clearVelocity();
      p.applyImpulse({ x: -h.x * 0.75, y: 0.5, z: -h.z * 0.75 });
      vfx(dim, "onda", up(p.location, 0.06), h, { tam: 0.6 });
      sound(dim, "mob.enderdragon.flap", p.location, 0.6, 1.6);
    });
    [5, 7, 9].forEach((k, i) =>
      depois(p, k, () => {
        sound(dim, "random.bow", p.location, 0.8, 1.2 + i * 0.12);
        flecha(p, aimDir(p), VENTO, 2.5, (q, e) => {
          if (e) bate(p, e, d, 8);
          fx(dim, "fendas:burst", q, { color: VENTO, count: 8, speed: 4, size: 0.08 });
        }, lockTarget(p) ? 0.25 : 0);
      })
    );
    return true;
  },
});

def({
  id: "olho_falcao",
  name: "Olho do Falcão",
  desc: "Por 15 s, as próximas quatro flechas que acertarem causam 50% a mais.",
  st: 18,
  cd: 440,
  cast: (p) => {
    const dim = p.dimension;
    playAct(p, "arte_olho");
    ocupa(p, 15);
    depois(p, 7, () => {
      olhoFalcao.set(p.id, { ate: now() + 300, n: 4 });
      const m = aimDir(p);
      const o = olho(p, m);
      fx(dim, "fendas:sigil", add(o, mul(m, 0.8)), { color: OURO, dir: m, radius: 0.8, life: 0.7 });
      vfx(dim, "onda_ouro", up(p.location, 0.06), m, { tam: 0.8 });
      sound(dim, "mob.phantom.idle", o, 0.6, 1.8);
      for (let k = 10; k < 300; k += 10)
        depois(p, k, () => {
          const x = olhoFalcao.get(p.id);
          if (x && x.n > 0 && now() < x.ate) fx(p.dimension, "fendas:mote", up(p.location, 1.9), { color: OURO, count: x.n, radius: 0.35, size: 0.07, speed: 0.3 });
        });
    });
    return true;
  },
});

def({
  id: "cao_caca",
  name: "Cão de Caça",
  desc: "Uma flecha faminta que atravessa o alvo, dá a volta e morde de novo, até cinco vezes.",
  st: 36,
  cd: 320,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("cao_caca");
    playAct(p, "ar_solta");
    ocupa(p, 9);
    let dir = aimDir(p);
    let q = olho(p, dir);
    let alvo = lockTarget(p);
    let mordidas = 0;
    let solta = 0; // depois de morder, segue reto um instante antes de virar
    vfx(dim, "broca_sangue", q, dir, { tam: 0.7 });
    sound(dim, "mob.wolf.growl", q, 1, 0.8);
    sound(dim, "random.bow", q, 1, 0.7);
    const passo = (n: number) => {
      if (!alvo || !living(alvo)) alvo = enemiesNear(dim, q, 12, p).filter(living).sort((a, b) => Math.hypot(a.location.x - q.x, a.location.z - q.z) - Math.hypot(b.location.x - q.x, b.location.z - q.z))[0];
      if (alvo && n > solta) dir = norm(add(mul(dir, 0.55), mul(norm(sub(peito(alvo), q)), 0.45)));
      q = add(q, mul(dir, 1.3));
      fx(dim, "fendas:streak", q, { color: SANGUE, dir, radius: 1.7, size: 0.14, life: 0.3 });
      fx(dim, "fendas:embers", q, { color: SANGUE, count: 2, radius: 0.15, size: 0.07 });
      if (alvo && n > solta) {
        const v = sub(peito(alvo), q);
        if (Math.hypot(v.x, v.y, v.z) < 1.4) {
          mordidas++;
          solta = n + 5;
          if (dealDamage(alvo, d, p, "magic", "distancia") && living(alvo)) {
            addPostureExt(alvo, 9);
            try {
              alvo.clearVelocity();
            } catch {}
          }
          vfx(dim, "corte_sangue", q, dir, { rola: mordidas * 67, tam: 0.7 });
          fx(dim, "fendas:burst", q, { color: SANGUE, count: 14, speed: 6, size: 0.09 });
          sound(dim, "mob.wolf.bark", q, 0.7, 0.7 + mordidas * 0.08);
        }
      }
      if (mordidas < 5 && n < 90) return depois(p, 1, () => passo(n + 1));
      vfx(dim, "estrela_sangue", chao(dim, q), dir, { tam: 0.8 });
    };
    depois(p, 1, () => passo(1));
    return true;
  },
});

def({
  id: "flecha_partida",
  name: "Flecha Partida",
  desc: "Uma flecha em espiral que se desfaz ao tocar algo e explode num raio de 4 blocos.",
  st: 46,
  cd: 440,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("flecha_partida");
    playAct(p, "arte_estelar");
    ocupa(p, 32);
    for (const k of [2, 8, 14]) depois(p, k, () => fx(dim, "fendas:spiral", p.location, { color: SANGUE, radius: 1.1, count: 22, speed: 3 }));
    sound(dim, "mob.enderdragon.growl", p.location, 0.3, 1.8);
    depois(p, 21, () => {
      const dir = aimDir(p);
      const o = olho(p, dir);
      vfx(dim, "broca_sangue", o, dir, { tam: 1 });
      vfx(dim, "onda_sangue", o, dir, { tam: 0.7 });
      flash(dim, o, 14, 3);
      sound(dim, "random.bow", o, 1, 0.5);
      let giro = 0;
      launch({
        dim, pos: o, vel: mul(dir, 1.9), owner: p, ttl: 24, radius: 0.6, particle: "", hits: "inimigos", homing: lockTarget(p) ? 0.2 : 0,
        trail: (q) => {
          giro += 0.9;
          for (const s of [0, Math.PI]) fx(dim, "fendas:mote", { x: q.x - dir.z * Math.cos(giro + s) * 0.55, y: q.y + Math.sin(giro + s) * 0.55, z: q.z + dir.x * Math.cos(giro + s) * 0.55 }, { color: SANGUE, size: 0.14, life: 0.45, speed: 0 });
          fx(dim, "fendas:streak", q, { color: OURO, dir, radius: 1.8, size: 0.16, life: 0.25 });
        },
        onHit: (q) => {
          const c = chao(dim, q);
          vfx(dim, "pilar_sangue", c, CEU, { tam: 1.1 });
          vfx(dim, "onda_sangue", up(c, 0.08), CEU, { tam: 1.6 });
          vfx(dim, "estrela_sangue", c, dir, { tam: 1.4 });
          fx(dim, "fendas:burst", q, { color: SANGUE, count: 46, speed: 10, size: 0.13 });
          fx(dim, "fendas:shards", q, { color: OURO, count: 24, speed: 9, size: 0.12 });
          flash(dim, q, 15, 6);
          sound(dim, "random.explode", q, 1, 0.8);
          for (const e of enemiesNear(dim, q, 4, p)) {
            if (!dealDamage(e, d, p, "magic", "distancia")) continue;
            if (living(e)) addPostureExt(e, 40);
            empurra(e, norm(sub(e.location, q)), 1, 0.4);
          }
        },
      });
    });
    return true;
  },
});
