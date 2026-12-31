/**
 * Cinzas da 0.13.32: cada arma corpo a corpo chega a cinco técnicas só dela, e as armas de fogo ganham as primeiras.
 * Regra: nenhuma repete o papel de outra. Clipes em art/blockbench/build_player_cinzas3.py.
 */
import { Entity, EntityDamageCause, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, Ability, enemiesAlong, potencia, rayReach, rotateY } from "./abilities";
import { TAU, chao, depois, em, empurra, fere, ocupa, roda, rumo } from "./golpe_util";
import { leque, rajada, salta } from "./cinzas2";
import { comoGolpe, comoTiro } from "../combat/origens";
import { SKILLS } from "../build/memory";
import { addPostureExt, getMarks, hurtHooks, vidaExtra } from "../combat/combat";
import { playAct } from "../combat/anim";
import { faixaDaTecnica } from "../combat/rastro_largo";
import { tiroTeste } from "../combat/distancia";
import { mao } from "../combat/golpes";
import { aimDir, lockTarget } from "../combat/lockon";
import { launch } from "../combat/projectiles";
import { getRT, maxSt } from "../combat/state";
import { forcaDeEfeito } from "../combat/pressagio";
import { TIROS, maoQuente } from "../combat/tiro_dados";
import { speedTrail } from "../combat/trails";
import { getData } from "../core/data";
import { flash } from "../core/light";
import { RGBA, add, dealDamage, distXZ, enemiesNear, fx, health, line, living, msg, mul, norm, now, playersNear, sound, sub, up } from "../core/util";
import { vfx } from "../core/vfx";

const ACO: RGBA = [0.85, 0.92, 0.95, 1];
const SANGUE: RGBA = [1, 0.3, 0.22, 1];
const OURO: RGBA = [1, 0.82, 0.38, 1];
const CEU: RGBA = [0.78, 0.9, 1, 1];
const TREVAS: RGBA = [0.6, 0.3, 0.95, 1];
const VENENO: RGBA = [0.6, 0.9, 0.28, 1];
const RAIO: RGBA = [1, 0.93, 0.5, 1];
const MAR: RGBA = [0.45, 0.85, 1, 1];
const TERRA: RGBA = [0.62, 0.48, 0.34, 1];
const BRASA: RGBA = [1, 0.66, 0.28, 1];
const FUMO: RGBA = [0.3, 0.28, 0.32, 0.75];
const Z: Vector3 = { x: 0, y: 0, z: 1 };
const def = (a: Ability) => ABILITIES.set(a.id, a);
const dano = (id: string) => SKILLS[id].base * potencia();
const peito = (e: Entity) => up(e.location, 1);
export const jorro = (e: Entity, color: RGBA, count = 14) => fx(e.dimension, "fendas:burst", peito(e), { color, count, speed: 6, size: 0.09 });
const seguraPulo = (e: Entity) => {
  try {
    if (living(e)) e.clearVelocity();
  } catch {}
};
/** golpe com tipo de dano próprio */
export function tipado(p: Player, e: Entity, d: number, tipo: string, postura: number): boolean {
  if (!comoGolpe(() => dealDamage(e, d, p, "magic", tipo))) return false;
  if (living(e)) addPostureExt(e, postura);
  return true;
}
/**
 * Golpes em sequência com dano garantido. O jogo descarta acertos com menos de meio segundo entre si, então o dano
 * dos golpes rápidos fica guardado e sai a cada 10 ticks. `fim` = ticks até o golpe final, que sai na hora com o que sobrou.
 */
export function sequencia(p: Player, tipo: string, fim = 0, tiro = false) {
  const m = new Map<string, { e: Entity; ult: number; d: number; post: number }>();
  const tf = fim ? now() + fim : 0;
  const entrega = (q: { e: Entity; ult: number; d: number; post: number }) => {
    if (!q.d || !p.isValid || !living(q.e)) return;
    if (!(tiro ? comoTiro(1, () => tipado(p, q.e, q.d, tipo, q.post)) : tipado(p, q.e, q.d, tipo, q.post))) return;
    q.ult = now();
    q.d = q.post = 0;
    // o empurrão de cada acerto tiraria o alvo do resto da técnica
    system.run(() => seguraPulo(q.e));
  };
  if (tf) system.runTimeout(() => m.forEach(entrega), fim + 8); // quem escapou do final ainda recebe o que já tinha levado
  return (e: Entity, d: number, postura: number, ja = false): boolean => {
    if (!living(e)) return false;
    const t = now();
    let q = m.get(e.id);
    if (!q) m.set(e.id, (q = { e, ult: -99, d: 0, post: 0 }));
    q.d += d;
    q.post += postura;
    const final = ja || (tf && t >= tf);
    if (final || (t - q.ult >= 10 && (!tf || t + 10 <= tf))) entrega(q);
    else if (!tf) {
      const g = q;
      system.runTimeout(() => now() - g.ult >= 10 && entrega(g), q.ult + 10 - t);
    }
    return true;
  };
}
/** efeito que anda junto com alguma coisa */
const leva = (v: Entity | undefined, q: Vector3) => {
  try {
    if (v?.isValid) v.teleport(q);
  } catch {}
};
const tiraEfeito = (v: Entity | undefined) => {
  try {
    if (v?.isValid) v.remove();
  } catch {}
};

// ======================= estados que duram =======================
interface Guarda { ate: number; mult: number; frente?: boolean; devolve?: number }
const guarda = new Map<string, Map<string, Guarda>>(); // jogador -> técnica -> proteção
const protege = (p: Player, quem: string, g: Guarda) => {
  let m = guarda.get(p.id);
  if (!m) guarda.set(p.id, (m = new Map()));
  m.set(quem, g);
};
const veu = new Map<string, number>(); // próximo golpe mais forte
const veneno = new Map<string, { ate: number; dano: number }>();
const doses = new Map<string, { n: number; ate: number }>(); // no inimigo
export const cinzas4Teste = { guarda, veu, veneno, doses };
world.afterEvents.playerLeave.subscribe((ev) => [guarda, veu, veneno].forEach((m) => m.delete(ev.playerId)));

hurtHooks.push((ev) => {
  const t = now();
  const alvo = ev.hurtEntity;
  const quem = ev.damageSource.damagingEntity;
  const causa = ev.damageSource.cause;
  if (alvo.typeId === "minecraft:player") {
    const m = guarda.get(alvo.id);
    if (!m || !quem) return; // queda, fogo e fome passam
    let mult = 1;
    for (const [k, g] of m) {
      if (t >= g.ate) {
        m.delete(k);
        continue;
      }
      if (g.frente) {
        const v = sub(quem.location, alvo.location), d = alvo.getViewDirection();
        if (v.x * d.x + v.z * d.z < 0) continue; // pelas costas passa inteiro
        system.run(() => {
          if (!alvo.isValid) return;
          fx(alvo.dimension, "fendas:burst", em(alvo.location, d.x, 1.2, d.z), { color: ACO, count: 12, speed: 5, size: 0.08 });
          sound(alvo.dimension, "item.shield.block", alvo.location, 0.8, 1.3);
        });
      }
      if (g.devolve) system.run(() => quem.isValid && living(quem) && addPostureExt(quem, g.devolve!));
      mult *= g.mult;
    }
    ev.damage *= Math.max(0.2, mult);
    return;
  }
  if (quem?.typeId !== "minecraft:player" || causa !== EntityDamageCause.entityAttack) return;
  if (t < (veu.get(quem.id) ?? 0)) {
    veu.delete(quem.id);
    ev.damage *= 1.8;
    system.run(() => {
      if (quem.isValid) quem.removeEffect("invisibility");
      if (!alvo.isValid) return;
      for (const r of [35, -35]) vfx(alvo.dimension, "corte_trevas", peito(alvo), Z, { rola: r, tam: 1.1 });
      jorro(alvo, TREVAS, 24);
      sound(alvo.dimension, "item.trident.hit", alvo.location, 1, 0.6);
    });
  }
  const v = veneno.get(quem.id);
  if (v && t < v.ate) {
    if (doses.size > 100) doses.clear();
    const d = doses.get(alvo.id);
    const n = d && t < d.ate ? d.n + 1 : 1;
    if (n < 5) doses.set(alvo.id, { n, ate: t + 120 });
    else {
      doses.delete(alvo.id);
      ev.damage += v.dano / vidaExtra(alvo);
    }
    system.run(() => {
      if (!alvo.isValid) return;
      fx(alvo.dimension, "fendas:mote", up(alvo.location, 0.8), { color: VENENO, count: 3 + n * 3, radius: 0.45, speed: 0.8 });
      if (n < 5) return;
      vfx(alvo.dimension, "corte_veneno", peito(alvo), Z, { rola: 40, tam: 1.1 });
      vfx(alvo.dimension, "onda_veneno", up(alvo.location, 0.08), Z, { tam: 0.9 });
      jorro(alvo, VENENO, 34);
      sound(alvo.dimension, "random.fizz", alvo.location, 1, 0.6);
      if (living(alvo)) addPostureExt(alvo, 25);
    });
  }
});

// ======================= espada =======================
def({
  id: "jardim_laminas",
  name: "Jardim de Lâminas",
  desc: "Crava a espada, e três anéis de lâminas de luz brotam do chão até 5 blocos em volta, erguendo quem estiver neles.",
  st: 38,
  cd: 320,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("jardim_laminas");
    playAct(p, "arte_jardim");
    ocupa(p, 26);
    fx(dim, "fendas:converge", up(p.location, 1.6), { color: CEU, radius: 2.4, life: 0.35, count: 34 });
    sound(dim, "block.amethyst_block.chime", p.location, 1, 0.7);
    depois(p, 9, () => {
      const c = { ...p.location };
      vfx(dim, "onda_ceu", up(c, 0.06), Z, { tam: 1.3 });
      fx(dim, "fendas:crack", up(c, 0.03), { color: CEU, radius: 4.5, life: 1.2 });
      sound(dim, "random.anvil_land", c, 0.5, 1.5);
      [1.7, 3.2, 4.7].forEach((r, i) =>
        depois(p, i * 4, () => {
          const n = 4 + i * 3;
          for (let k = 0; k < n; k++) {
            const a = (k / n) * TAU + i * 0.5;
            vfx(dim, "brota", chao(dim, roda(c, a, r)), { x: Math.cos(a), y: 0, z: Math.sin(a) }, { tam: 0.85 + i * 0.15 });
          }
          sound(dim, "item.trident.hit_ground", c, 0.9, 0.9 + i * 0.2);
          flash(dim, up(c, 1), 12, 3);
          for (const e of enemiesNear(dim, c, r + 0.8, p)) {
            const l = distXZ(e.location, c);
            if (l < r - 0.8 && i > 0) continue; // cada anel pega quem está nele
            if (!fere(p, e, d, 18)) continue;
            empurra(e, Z, 0, 0.5);
            jorro(e, CEU);
          }
        })
      );
    });
    return true;
  },
});

def({
  id: "valsa_aco",
  name: "Valsa de Aço",
  desc: "Quatro tempos avançando: dois cortes, um que ergue o inimigo no ar e um que o derruba no chão.",
  st: 36,
  cd: 260,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("valsa_aco");
    const bate = rajada(p);
    playAct(p, "arte_valsa");
    ocupa(p, 31);
    const passo = (t: number, rola: number, tam: number, f: (e: Entity, dir: Vector3) => void) =>
      depois(p, t, () => {
        const { dir } = rumo(p);
        salta(p, dir, 0.32, 0.02);
        vfx(dim, "corte_aco", em(p.location, dir.x * 1.3, 1.1, dir.z * 1.3), dir, { rola, tam });
        sound(dim, "item.trident.throw", p.location, 0.8, 1 + t * 0.02);
        for (const e of leque(p, dir, 3.8, 0.2)) f(e, dir);
      });
    passo(5, 12, 1, (e) => bate(e, d, 8) && (jorro(e, ACO, 8), system.run(() => seguraPulo(e))));
    passo(11, -165, 1.05, (e) => bate(e, d, 8) && (jorro(e, ACO, 8), system.run(() => seguraPulo(e))));
    passo(17, 90, 1.25, (e, dir) => {
      if (!bate(e, d, 12)) return;
      system.run(() => empurra(e, dir, 0.1, 0.75));
      vfx(dim, "funil_aco", e.location, dir, { tam: 0.45 });
    });
    passo(25, -90, 1.5, (e, dir) => {
      try {
        e.applyImpulse({ x: 0, y: -1.4, z: 0 });
      } catch {}
      if (!bate(e, d * 2, 26)) return;
      jorro(e, ACO, 22);
      vfx(dim, "onda_aco", up(chao(dim, e.location), 0.06), dir, { tam: 0.9 });
      sound(dim, "mace.smash_ground", e.location, 0.8, 1.1);
    });
    return true;
  },
});

// ======================= machado =======================
def({
  id: "racha_couraca",
  name: "Racha-Couraça",
  desc: "Um golpe de cima que abre a couraça do inimigo por 8 s: até o fim, ela não protege contra ninguém do grupo.",
  st: 32,
  cd: 360,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("racha_couraca");
    playAct(p, "arte_racha");
    ocupa(p, 22);
    depois(p, 11, () => {
      const { dir } = rumo(p);
      const c = em(p.location, dir.x * 1.9, 0, dir.z * 1.9);
      vfx(dim, "corte_sangue", up(c, 1.2), dir, { rola: 90, tam: 1.4 });
      vfx(dim, "fenda_terra", up(chao(dim, c), 0.03), dir, { tam: 1.1 });
      sound(dim, "random.anvil_land", c, 1, 0.7);
      sound(dim, "random.break", c, 0.8, 0.6);
      flash(dim, up(c, 1), 13, 3);
      for (const e of leque(p, dir, 3.8, 0.45)) {
        getMarks(e).rachadaAte = now() + 160; // antes do golpe: este já entra inteiro
        if (!fere(p, e, d, 30)) continue;
        fx(dim, "fendas:shards", peito(e), { color: ACO, count: 26, speed: 7, size: 0.14 });
        for (let k = 8; k < 160; k += 8)
          system.runTimeout(() => {
            if (living(e) && now() < (getMarks(e).rachadaAte ?? 0)) fx(e.dimension, "fendas:embers", up(e.location, 1.2), { color: SANGUE, count: 3, radius: 0.45, size: 0.08 });
          }, k);
      }
    });
    return true;
  },
});

def({
  id: "ciclone_rubro",
  name: "Ciclone Rubro",
  desc: "Gira sem parar por quase 2 s enquanto anda, puxando de leve e cortando tudo a 3 blocos.",
  st: 44,
  cd: 340,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("ciclone_rubro");
    const bate = rajada(p);
    playAct(p, "arte_ciclone");
    ocupa(p, 44);
    for (let k = 6; k <= 40; k += 2)
      depois(p, k, () => {
        const c = p.location;
        const a = -k * 1.05;
        const dir = { x: Math.cos(a), y: 0, z: Math.sin(a) };
        if (k % 4 === 2) vfx(dim, "corte_sangue", up(c, 0.8 + ((k / 2) % 3) * 0.25), dir, { rola: k % 8 === 2 ? 8 : -8, tam: 1.25 });
        fx(dim, "fendas:embers", up(c, 0.4), { color: SANGUE, count: 4, radius: 2.4, size: 0.09 });
        if (k % 6) return;
        sound(dim, "item.trident.throw", c, 0.7, 0.6 + k * 0.01);
        for (const e of enemiesNear(dim, c, 3.1, p)) {
          if (!bate(e, d, 6)) continue;
          jorro(e, SANGUE, 7);
          system.run(() => empurra(e, norm(sub(c, e.location)), 0.25, 0.05));
        }
      });
    depois(p, 41, () => {
      vfx(dim, "onda_sangue", up(p.location, 0.08), Z, { tam: 1.2 });
      vfx(dim, "funil", p.location, Z, { tam: 0.6 });
    });
    return true;
  },
});

def({
  id: "colheita_vermelha",
  name: "Colheita Vermelha",
  desc: "Uma ceifa rente ao chão. Cada inimigo atingido devolve um pouco da sua vida, até quatro.",
  st: 30,
  cd: 300,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("colheita_vermelha");
    playAct(p, "arte_colheita");
    ocupa(p, 21);
    depois(p, 9, () => {
      const { dir } = rumo(p);
      vfx(dim, "corte_sangue", em(p.location, dir.x * 0.6, 0.6, dir.z * 0.6), dir, { rola: -5, tam: 1.65 });
      sound(dim, "item.trident.throw", p.location, 1, 0.6);
      const pegos = leque(p, dir, 4, -0.1).filter((e) => fere(p, e, d, 14)).slice(0, 4);
      for (const e of pegos) {
        jorro(e, SANGUE, 18);
        const o = peito(e);
        // o que foi colhido volta pelo ar até o peito
        for (let k = 1; k <= 8; k++)
          depois(p, k, () => {
            const v = sub(up(p.location, 1.1), o), f = k / 8;
            fx(dim, "fendas:burst", em(o, v.x * f, v.y * f + Math.sin(f * Math.PI) * 0.9, v.z * f), { color: SANGUE, count: 3, speed: 0.6, size: 0.12 });
          });
      }
      if (!pegos.length) return;
      depois(p, 9, () => {
        const h = health(p);
        if (h) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + 2.5 * pegos.length));
        vfx(dim, "onda_sangue", up(p.location, 1), dir, { tam: 0.4 });
        sound(dim, "random.orb", p.location, 0.7, 0.6);
      });
    });
    return true;
  },
});

// ======================= adaga =======================
def({
  id: "leque_punhais",
  name: "Leque de Punhais",
  desc: "Arremessa cinco punhais de sombra num leque. De perto, vários acertam o mesmo alvo.",
  st: 22,
  cd: 140,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("leque_punhais");
    const bate = rajada(p);
    playAct(p, "arte_punhais");
    ocupa(p, 11);
    depois(p, 6, () => {
      const m = aimDir(p);
      sound(dim, "item.trident.throw", p.location, 0.9, 1.6);
      for (let i = -2; i <= 2; i++) {
        const dir = rotateY(m, i * 10);
        const o = add(p.getHeadLocation(), { x: dir.x * 0.8, y: dir.y * 0.8 - 0.3, z: dir.z * 0.8 });
        const v = vfx(dim, "punhal", o, dir, { tam: 0.8 });
        launch({
          dim, pos: o, vel: mul(dir, 1.5), owner: p, ttl: 11, radius: 0.5, particle: "", hits: "inimigos",
          trail: (q) => {
            leva(v, q);
            fx(dim, "fendas:mote", q, { color: TREVAS, size: 0.08, life: 0.3, speed: 0 });
          },
          onHit: (q, e) => {
            tiraEfeito(v);
            if (e && bate(e, d, 5)) system.run(() => seguraPulo(e));
            fx(dim, "fendas:burst", q, { color: TREVAS, count: 8, speed: 4, size: 0.07 });
            sound(dim, "item.trident.hit", q, 0.5, 1.6);
          },
        });
      }
    });
    return true;
  },
});

def({
  id: "veu_fumaca",
  name: "Véu de Fumaça",
  desc: "Some numa nuvem de fumaça por 4 s. Quem está nela fica lento e fraco, e seu próximo golpe causa 80% a mais.",
  st: 24,
  cd: 380,
  cast: (p) => {
    const dim = p.dimension;
    playAct(p, "arte_veu");
    ocupa(p, 13);
    depois(p, 6, () => {
      const c = { ...p.location };
      const r = getRT(p);
      r.dodgeUntil = Math.max(r.dodgeUntil, now() + 10);
      p.addEffect("invisibility", 80, { showParticles: false });
      p.addEffect("speed", 80, { amplifier: 1, showParticles: false });
      veu.set(p.id, now() + 100);
      sound(dim, "random.fizz", c, 1, 0.5);
      sound(dim, "firework.blast", c, 0.5, 0.6);
      vfx(dim, "onda_trevas", up(c, 0.08), Z, { tam: 1.1 });
      for (let k = 0; k < 80; k += 5)
        depois(p, k, () => {
          fx(dim, "fendas:smoke", up(c, 0.7), { color: FUMO, count: k ? 12 : 40, radius: 2.6, size: 1.1, speed: k ? 0.25 : 1.6 });
          for (const e of enemiesNear(dim, c, 3.6, p)) {
            e.addEffect("slowness", 12, { amplifier: 2, showParticles: false });
            e.addEffect("weakness", 12, { amplifier: 1, showParticles: false });
          }
        });
    });
    return true;
  },
});

def({
  id: "veneno_antigo",
  name: "Veneno Antigo",
  desc: "Passa um veneno no fio por 15 s. O quinto acerto seguido no mesmo inimigo faz tudo estourar de uma vez.",
  st: 18,
  cd: 440,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("veneno_antigo");
    playAct(p, "arte_veneno");
    ocupa(p, 15);
    for (const k of [3, 5, 7, 9]) depois(p, k, () => fx(dim, "fendas:mote", em(p.location, p.getViewDirection().x * 0.8, 1.2, p.getViewDirection().z * 0.8), { color: VENENO, count: 8, radius: 0.35, speed: 0.6 }));
    depois(p, 9, () => {
      veneno.set(p.id, { ate: now() + 300, dano: d * forcaDeEfeito(p) });
      vfx(dim, "onda_veneno", up(p.location, 1), Z, { tam: 0.45 });
      sound(dim, "random.potion.brewed", p.location, 0.8, 0.8);
      for (let k = 10; k < 300; k += 10)
        depois(p, k, () => {
          if (now() < (veneno.get(p.id)?.ate ?? 0)) fx(p.dimension, "fendas:mote", up(p.location, 0.9), { color: VENENO, count: 2, radius: 0.5, speed: 0.4, size: 0.07 });
        });
    });
    return true;
  },
});

// ======================= alabarda =======================
def({
  id: "moinho_aco",
  name: "Moinho de Aço",
  desc: "Gira a haste à frente do corpo por quase 2 s: segura 75% do dano que vem de frente e fere quem encostar.",
  st: 34,
  cd: 320,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("moinho_aco");
    const bate = rajada(p);
    playAct(p, "arte_moinho");
    ocupa(p, 40);
    depois(p, 4, () => {
      protege(p, "moinho", { ate: now() + 35, mult: 0.25, frente: true });
      const lugar = () => {
        const v = p.getViewDirection(), l = Math.hypot(v.x, v.z) || 1;
        return { dir: { x: v.x / l, y: 0, z: v.z / l }, q: em(p.location, (v.x / l) * 1.25, 1.15, (v.z / l) * 1.25) };
      };
      const { dir, q } = lugar();
      const roda = vfx(dim, "moinho", q, dir, { tam: 0.75 });
      for (let k = 1; k < 35; k++)
        depois(p, k, () => {
          const o = lugar();
          try {
            if (roda?.isValid) roda.teleport(o.q, { rotation: { x: 0, y: (Math.atan2(-o.dir.x, o.dir.z) * 180) / Math.PI } });
          } catch {}
          if (k % 4 === 0) sound(dim, "mob.enderdragon.flap", p.location, 0.35, 1.9);
          if (k % 8) return;
          for (const e of leque(p, o.dir, 3.3, 0.4))
            if (bate(e, d, 9)) {
              jorro(e, ACO, 8);
              system.run(() => empurra(e, o.dir, 0.35, 0.08));
            }
        });
    });
    return true;
  },
});

def({
  id: "estandarte",
  name: "Estandarte",
  desc: "Finca um estandarte por 10 s. A até 6 blocos dele, você e os aliados sofrem 25% menos dano e recuperam stamina.",
  st: 26,
  cd: 700,
  cast: (p) => {
    const dim = p.dimension;
    playAct(p, "arte_estande");
    ocupa(p, 20);
    depois(p, 10, () => {
      const { dir } = rumo(p);
      const c = chao(dim, em(p.location, dir.x * 1.4, 0, dir.z * 1.4));
      vfx(dim, "estandarte", c, dir, { tam: 1 });
      vfx(dim, "pilar_ouro", c, dir, { tam: 0.8 });
      vfx(dim, "onda_ouro", up(c, 0.06), dir, { tam: 1.6 });
      flash(dim, up(c, 1.5), 13, 6);
      sound(dim, "raid.horn", c, 0.5, 1.3);
      sound(dim, "random.anvil_land", c, 0.5, 0.8);
      for (let k = 0; k < 200; k += 10)
        system.runTimeout(() => {
          for (let i = 0; i < 10; i++) fx(dim, "fendas:mote", roda(c, (i / 10) * TAU + k * 0.03, 6, 0.15), { color: OURO, count: 1, size: 0.1, life: 0.7, speed: 0.3 });
          for (const a of playersNear(dim, c, 6)) {
            protege(a, "estandarte", { ate: now() + 12, mult: 0.75 });
            const r = getRT(a);
            r.st = Math.min(maxSt(getData(a)), r.st + 6);
            fx(dim, "fendas:mote", up(a.location, 0.3), { color: OURO, count: 2, radius: 0.4, speed: 0.9 });
          }
        }, k);
    });
    return true;
  },
});

def({
  id: "ceifa_reunida",
  name: "Ceifa Reunida",
  desc: "Um gancho largo arrasta até você quem está a 7 blocos à frente. O corte de volta pega todos juntos.",
  st: 38,
  cd: 320,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("ceifa_reunida");
    playAct(p, "arte_ceifa");
    ocupa(p, 24);
    depois(p, 9, () => {
      const { dir } = rumo(p);
      vfx(dim, "corte_lua", em(p.location, dir.x * 1.5, 0.8, dir.z * 1.5), dir, { rola: 175, tam: 2 });
      sound(dim, "item.trident.riptide_1", p.location, 0.8, 0.7);
      for (const e of leque(p, dir, 7, 0.3)) {
        const v = sub(p.location, e.location), l = Math.hypot(v.x, v.z);
        if (l > 2) empurra(e, norm({ x: v.x, y: 0, z: v.z }), Math.min(3.2, (l - 1.6) * 0.6), 0.22);
        line(dim, "fendas:streak", peito(e), up(p.location, 1), 1.1, { color: CEU, dir: norm(v), radius: 1.2, size: 0.09, life: 0.25 });
      }
    });
    depois(p, 18, () => {
      const { dir } = rumo(p);
      faixaDaTecnica(p, "arte_ceifa") || vfx(dim, "corte_aco", em(p.location, dir.x * 0.9, 1, dir.z * 0.9), dir, { rola: -6, tam: 1.8 });
      vfx(dim, "onda_aco", up(p.location, 0.06), dir, { tam: 1 });
      sound(dim, "item.trident.throw", p.location, 1, 0.6);
      for (const e of leque(p, dir, 4.8, -0.1)) if (fere(p, e, d, 28)) jorro(e, ACO, 18);
    });
    return true;
  },
});

// ======================= maça =======================
def({
  id: "martelo_juizo",
  name: "Martelo do Juízo",
  desc: "Ergue a maça e um martelo de luz cai do céu sobre o alvo, a até 12 blocos. Dano sagrado num raio de 3.",
  st: 46,
  cd: 420,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("martelo_juizo");
    const { dir, alvo } = rumo(p);
    playAct(p, "arte_juizo");
    ocupa(p, 28);
    let c = chao(dim, em(p.location, dir.x * 5, 0, dir.z * 5));
    const mira = () => {
      if (alvo && living(alvo) && distXZ(alvo.location, p.location) <= 12) c = chao(dim, alvo.location);
    };
    fx(dim, "fendas:spiral", p.location, { color: OURO, radius: 1, count: 26, speed: 3 });
    depois(p, 10, () => {
      mira();
      fx(dim, "fendas:sigil", up(c, 7), { color: OURO, dir: { x: 0, y: -1, z: 0 }, radius: 2.6, life: 0.7 });
      sound(dim, "block.bell.hit", c, 1, 0.6);
    });
    depois(p, 18, () => {
      mira();
      vfx(dim, "martelo", c, dir, { tam: 1.15 });
    });
    depois(p, 22, () => {
      vfx(dim, "onda_ouro", up(c, 0.06), dir, { tam: 1.5 });
      vfx(dim, "raios", up(c, 0.05), dir, { tam: 1 });
      vfx(dim, "pilar_ouro", c, dir, { tam: 0.9 });
      fx(dim, "fendas:shards", up(c, 0.3), { color: OURO, count: 34, speed: 9, size: 0.14 });
      flash(dim, up(c, 1), 15, 5);
      sound(dim, "mace.heavy_smash_ground", c, 1, 0.8);
      sound(dim, "block.bell.hit", c, 1, 0.4);
      for (const e of enemiesNear(dim, c, 3, p)) if (tipado(p, e, d, "sagrado", 45)) empurra(e, norm(sub(e.location, c)), 0.4, 0.35);
    });
    return true;
  },
});

def({
  id: "pele_ferro",
  name: "Pele de Ferro",
  desc: "Por 10 s você sofre 30% menos dano, e quem golpear você perde postura.",
  st: 24,
  cd: 560,
  cast: (p) => {
    const dim = p.dimension;
    playAct(p, "arte_pele");
    ocupa(p, 15);
    depois(p, 8, () => {
      protege(p, "pele", { ate: now() + 200, mult: 0.7, devolve: 18 });
      vfx(dim, "onda_terra", up(p.location, 0.06), Z, { tam: 0.8 });
      vfx(dim, "funil_aco", p.location, Z, { tam: 0.6 });
      fx(dim, "fendas:shards", peito(p), { color: ACO, count: 26, speed: 4, size: 0.1 });
      sound(dim, "random.anvil_land", p.location, 0.8, 0.6);
      for (let k = 12; k < 200; k += 12) depois(p, k, () => fx(p.dimension, "fendas:twinkle", up(p.location, 0.9), { color: ACO, count: 3, radius: 0.5, size: 0.12, life: 0.4 }));
    });
    return true;
  },
});

def({
  id: "abalo",
  name: "Abalo",
  desc: "Três pancadas no chão avançando, cada uma maior que a anterior. Fere pouco e arrasa a postura.",
  st: 46,
  cd: 340,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("abalo");
    playAct(p, "arte_abalo");
    ocupa(p, 38);
    [8, 19, 31].forEach((t, i) => {
      depois(p, t - 4, () => salta(p, rumo(p).dir, 0.45, 0.22));
      depois(p, t, () => {
        const { dir } = rumo(p);
        const c = chao(dim, em(p.location, dir.x * 1.6, 0, dir.z * 1.6));
        const r = 2.5 + i * 0.6;
        vfx(dim, "onda_terra", up(c, 0.06), dir, { tam: 0.8 + i * 0.4 });
        for (let k = 0; k < 4 + i * 2; k++) {
          const a = (k / (4 + i * 2)) * TAU + i;
          vfx(dim, "picos_terra", chao(dim, roda(c, a, r * 0.75)), { x: Math.cos(a), y: 0, z: Math.sin(a) }, { tam: 0.4 + i * 0.15 });
        }
        fx(dim, "fendas:shards", up(c, 0.3), { color: TERRA, count: 18 + i * 8, speed: 7, size: 0.15 });
        flash(dim, up(c, 1), 11 + i, 3);
        sound(dim, i === 2 ? "mace.heavy_smash_ground" : "mace.smash_ground", c, 1, 0.9 - i * 0.12);
        for (const e of enemiesNear(dim, c, r, p)) if (fere(p, e, d, 28 + i * 10)) empurra(e, dir, 0.3, i === 2 ? 0.5 : 0.15);
      });
    });
    return true;
  },
});

// ======================= lança =======================
def({
  id: "lanca_relampago",
  name: "Lança-Relâmpago",
  desc: "Arremessa um raio em forma de lança. Onde cair, ele salta para até três inimigos próximos.",
  st: 38,
  cd: 300,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("lanca_relampago");
    playAct(p, "arte_relampago");
    ocupa(p, 18);
    fx(dim, "fendas:converge", up(p.location, 1.8), { color: RAIO, radius: 1.8, life: 0.4, count: 34 });
    sound(dim, "beacon.power_select", p.location, 0.6, 1.8);
    depois(p, 9, () => {
      const dir = aimDir(p);
      const o = add(p.getHeadLocation(), mul(dir, 1));
      vfx(dim, "fio_ouro", o, dir, { rola: 90, tam: 0.7 });
      sound(dim, "item.trident.throw", o, 1, 1.3);
      launch({
        dim, pos: o, vel: mul(dir, 2.1), owner: p, ttl: 14, radius: 0.6, particle: "", hits: "inimigos", homing: lockTarget(p) ? 0.25 : 0,
        trail: (q) => {
          fx(dim, "fendas:streak", q, { color: RAIO, dir, radius: 2.4, size: 0.2, life: 0.2 });
          fx(dim, "fendas:mote", q, { color: CEU, count: 3, radius: 0.3, size: 0.09, life: 0.3, speed: 0.8 });
        },
        onHit: (q, e) => {
          const cai = (r: Vector3, tam: number) => {
            vfx(dim, "relampago", chao(dim, r), Z, { tam });
            vfx(dim, "onda_raio", up(chao(dim, r), 0.08), Z, { tam: tam * 0.8 });
            fx(dim, "fendas:burst", up(r, 0.8), { color: RAIO, count: 18, speed: 7, size: 0.09 });
            flash(dim, up(r, 1), 15, 3);
          };
          cai(e ? e.location : q, 1);
          sound(dim, "ambient.weather.lightning.impact", q, 0.7, 1.4);
          if (e) tipado(p, e, d, "tempestade", 18);
          const ja = new Set(e ? [e.id] : []);
          let de = e ? peito(e) : q;
          for (let i = 0; i < 3; i++)
            depois(p, 3 + i * 3, () => {
              const n = enemiesNear(dim, de, 6, p).filter((x) => living(x) && !ja.has(x.id)).sort((a, b) => distXZ(a.location, de) - distXZ(b.location, de))[0];
              if (!n) return;
              ja.add(n.id);
              // o salto é um traço quebrado, não uma reta
              let ant = de;
              for (let k = 1; k <= 4; k++) {
                const f = k / 4, x = sub(peito(n), de), j = k < 4 ? 0.5 : 0;
                const m = em(de, x.x * f + (Math.random() - 0.5) * j, x.y * f + (Math.random() - 0.5) * j, x.z * f + (Math.random() - 0.5) * j);
                line(dim, "fendas:mote", ant, m, 0.25, { color: RAIO, size: 0.1, life: 0.25, speed: 0 });
                ant = m;
              }
              cai(n.location, 0.7);
              tipado(p, n, d * 0.7, "tempestade", 12);
              sound(dim, "ambient.weather.lightning.impact", n.location, 0.4, 1.8);
              de = peito(n);
            });
        },
      });
    });
    return true;
  },
});

def({
  id: "voo_andorinha",
  name: "Voo da Andorinha",
  desc: "Usa a haste para saltar por cima do inimigo e o perfura pelas costas ao cair. No ar, nada acerta você.",
  st: 34,
  cd: 280,
  cast: (p) => {
    const dim = p.dimension;
    const { dir, alvo } = rumo(p);
    if (!alvo || distXZ(alvo.location, p.location) > 6.5) {
      msg(p, "§7Chegue mais perto do alvo.");
      return false;
    }
    const d = dano("voo_andorinha");
    playAct(p, "arte_andorinha");
    ocupa(p, 20);
    const r = getRT(p);
    const o = { ...p.location };
    const fim = chao(dim, em(alvo.location, dir.x * 2.1, 0, dir.z * 2.1));
    depois(p, 4, () => {
      r.dodgeUntil = Math.max(r.dodgeUntil, now() + 11);
      vfx(dim, "onda_aco", up(o, 0.06), dir, { tam: 0.7 });
      speedTrail(p, ACO, 10, true);
      sound(dim, "mob.enderdragon.flap", o, 0.7, 1.7);
    });
    p.addEffect("slow_falling", 16, { showParticles: false });
    for (let k = 1; k <= 8; k++)
      depois(p, 4 + k, () => {
        const f = k / 8;
        p.tryTeleport({ x: o.x + (fim.x - o.x) * f, y: o.y + (fim.y - o.y) * f + Math.sin(f * Math.PI) * 3.4, z: o.z + (fim.z - o.z) * f }, { checkForBlocks: true, keepVelocity: false });
      });
    depois(p, 13, () => {
      if (!living(alvo) || distXZ(alvo.location, p.location) > 4) return;
      const v = norm({ x: alvo.location.x - p.location.x, y: 0, z: alvo.location.z - p.location.z });
      vfx(dim, "broca_aco", em(p.location, v.x * 0.8, 1.1, v.z * 0.8), v, { tam: 1 });
      vfx(dim, "corte_aco", peito(alvo), v, { rola: 90, tam: 0.9 });
      flash(dim, peito(alvo), 12, 3);
      sound(dim, "item.trident.hit", p.location, 1, 0.9);
      if (fere(p, alvo, d, 30)) jorro(alvo, ACO, 22);
    });
    return true;
  },
});

// ======================= tridente =======================
def({
  id: "olho_mar",
  name: "Olho do Mar",
  desc: "Abre um redemoinho a até 12 blocos que puxa os inimigos para o centro por 2,5 s e termina numa coluna de água.",
  st: 42,
  cd: 380,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("olho_mar");
    const { dir, alvo } = rumo(p);
    playAct(p, "arte_olhomar");
    ocupa(p, 20);
    const bate = rajada(p);
    depois(p, 9, () => {
      const c = chao(dim, alvo && living(alvo) && distXZ(alvo.location, p.location) <= 12 ? alvo.location : em(p.location, dir.x * 6, 0, dir.z * 6));
      sound(dim, "item.trident.riptide_3", c, 1, 0.6);
      for (let k = 0; k < 50; k += 5)
        depois(p, k, () => {
          if (k % 15 === 0) {
            vfx(dim, "funil_mar", c, Z, { tam: 1 });
            vfx(dim, "onda_mar", up(c, 0.06), Z, { tam: 1.5 });
          }
          for (let i = 0; i < 6; i++) {
            const a = (i / 6) * TAU + k * 0.25, q = roda(c, a, 3.8 - (k % 15) * 0.18, 0.2);
            fx(dim, "fendas:streak", q, { color: MAR, dir: { x: -Math.sin(a), y: 0, z: Math.cos(a) }, radius: 1.3, size: 0.13, life: 0.3 });
          }
          if (k % 10 === 0) sound(dim, "liquid_trident.riptide", c, 0.5, 0.8);
          for (const e of enemiesNear(dim, c, 5, p)) {
            if (k % 10 === 0) bate(e, d, 5);
            const v = sub(c, e.location), l = Math.hypot(v.x, v.z);
            system.run(() => l > 0.8 && empurra(e, norm({ x: v.x, y: 0, z: v.z }), Math.min(0.75, l * 0.22), 0.06));
          }
        });
      depois(p, 51, () => {
        vfx(dim, "pilar_mar", c, Z, { tam: 1.2 });
        vfx(dim, "onda_mar", up(c, 0.08), Z, { tam: 1.8 });
        fx(dim, "fendas:burst", up(c, 1), { color: MAR, count: 40, speed: 9, size: 0.11 });
        sound(dim, "item.trident.riptide_3", c, 1, 1.1);
        for (const e of enemiesNear(dim, c, 3, p)) if (tipado(p, e, d * 3, "fisico", 26)) system.run(() => empurra(e, Z, 0, 0.8));
      });
    });
    return true;
  },
});

def({
  id: "arpao",
  name: "Arpão",
  desc: "Arremessa o tridente preso a uma corda de água. Se cravar num inimigo ou numa parede a até 16 blocos, puxa você até lá.",
  st: 26,
  cd: 180,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("arpao");
    playAct(p, "arte_arpao");
    ocupa(p, 16);
    depois(p, 8, () => {
      const dir = aimDir(p);
      const o = p.getHeadLocation();
      const L = rayReach(p, o, dir, 16);
      const alvo = enemiesAlong(dim, o, dir, L, 0.8, p).sort((a, b) => distXZ(a.location, o) - distXZ(b.location, o))[0];
      const fim = alvo ? peito(alvo) : add(o, mul(dir, L));
      sound(dim, "item.trident.throw", o, 1, 0.9);
      line(dim, "fendas:streak", o, fim, 0.9, { color: MAR, dir, radius: 1.4, size: 0.12, life: 0.45 });
      line(dim, "fendas:mote", o, fim, 0.5, { color: MAR, size: 0.1, life: 0.5, speed: 0.2 });
      if (!alvo && L >= 15.5) return; // não cravou em nada
      vfx(dim, "onda_mar", fim, dir, { tam: 0.45 });
      sound(dim, "item.trident.hit", fim, 1, 0.8);
      const r = getRT(p);
      r.dodgeUntil = Math.max(r.dodgeUntil, now() + 8);
      speedTrail(p, MAR, 10, true);
      const parte = { ...p.location };
      const chega = alvo ? sub(alvo.location, mul(norm({ x: dir.x, y: 0, z: dir.z }), 1.8)) : sub(fim, mul(dir, 1.2));
      const T = Math.max(3, Math.ceil(L / 2.4));
      for (let k = 1; k <= T; k++)
        depois(p, k, () => {
          const f = k / T;
          p.tryTeleport({ x: parte.x + (chega.x - parte.x) * f, y: parte.y + (chega.y - parte.y) * f + Math.sin(f * Math.PI) * 0.6, z: parte.z + (chega.z - parte.z) * f }, { checkForBlocks: true, keepVelocity: false });
        });
      p.addEffect("slow_falling", 20, { showParticles: false });
      depois(p, T + 1, () => {
        const m = rumo(p).dir;
        vfx(dim, "corte_mar", em(p.location, m.x, 1.1, m.z), m, { rola: 20, tam: 1 });
        if (alvo && living(alvo) && fere(p, alvo, d, 22)) jorro(alvo, MAR, 18);
      });
    });
    return true;
  },
});

def({
  id: "chamado_tormenta",
  name: "Chamado da Tormenta",
  desc: "Aponta para o céu, e seis raios caem nos inimigos a até 10 blocos.",
  st: 48,
  cd: 440,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("chamado_tormenta");
    playAct(p, "arte_tormenta");
    ocupa(p, 24);
    fx(dim, "fendas:spiral", p.location, { color: RAIO, radius: 1.1, count: 30, speed: 4 });
    sound(dim, "ambient.weather.thunder", p.location, 0.8, 1.2);
    depois(p, 10, () => {
      vfx(dim, "relampago", up(p.location, 1.6), Z, { tam: 0.6 });
      fx(dim, "fendas:sigil", up(p.location, 8), { color: RAIO, dir: { x: 0, y: -1, z: 0 }, radius: 4, life: 1.6 });
      for (let i = 0; i < 6; i++)
        depois(p, 4 + i * 6, () => {
          const L = enemiesNear(dim, p.location, 10, p).filter(living);
          const e = L.length ? L[i % L.length] : undefined;
          const c = chao(dim, e ? e.location : roda(p.location, Math.random() * TAU, 2 + Math.random() * 5));
          vfx(dim, "relampago", c, Z, { tam: 1.05 });
          vfx(dim, "onda_raio", up(c, 0.06), Z, { tam: 0.8 });
          fx(dim, "fendas:burst", up(c, 0.6), { color: RAIO, count: 20, speed: 7, size: 0.09 });
          flash(dim, up(c, 1), 15, 3);
          sound(dim, "ambient.weather.lightning.impact", c, 0.6, 1.2 + i * 0.08);
          for (const x of enemiesNear(dim, c, 1.6, p)) tipado(p, x, d, "tempestade", 12);
        });
    });
    return true;
  },
});

const LIMPA = ["poison", "wither", "slowness", "weakness", "blindness", "nausea", "mining_fatigue"];
def({
  id: "abraco_mare",
  name: "Abraço da Maré",
  desc: "Envolve você e os aliados a até 8 blocos: apaga fogo, limpa venenos e fraquezas e dá um escudo de 8 de vida por 12 s.",
  st: 34,
  cd: 760,
  cast: (p) => {
    const dim = p.dimension;
    playAct(p, "arte_abraco");
    ocupa(p, 22);
    fx(dim, "fendas:converge", up(p.location, 0.6), { color: MAR, radius: 4, life: 0.45, count: 50 });
    sound(dim, "ambient.underwater.enter", p.location, 1, 1.1);
    depois(p, 10, () => {
      vfx(dim, "onda_mar", up(p.location, 0.06), Z, { tam: 2 });
      vfx(dim, "pilar_mar", p.location, Z, { tam: 1 });
      sound(dim, "item.trident.riptide_1", p.location, 0.8, 1.3);
      for (const a of playersNear(dim, p.location, 8)) {
        a.extinguishFire(true);
        for (const x of LIMPA) a.removeEffect(x);
        a.addEffect("absorption", 240, { amplifier: 1, showParticles: false });
        a.addEffect("regeneration", 60, { amplifier: 1, showParticles: false });
        vfx(dim, "funil_mar", a.location, Z, { tam: 0.5 });
        if (a.id !== p.id) msg(a, `§bA maré de ${p.name} protege você.`);
      }
    });
    return true;
  },
});

// ======================= armas de fogo =======================
const pistola = (p: Player) => TIROS[mao(p)?.typeId ?? ""]?.pf === "p";
/** da boca do cano para a frente */
function boca(p: Player, dir: Vector3): Vector3 {
  const o = p.getHeadLocation();
  return add(o, { x: dir.x * 1.3 - dir.z * 0.25, y: dir.y * 1.3 - 0.22, z: dir.z * 1.3 + dir.x * 0.25 });
}
function clarao(p: Player, o: Vector3, dir: Vector3, forte: number) {
  const dim = p.dimension;
  fx(dim, "fendas:burst", o, { color: BRASA, count: Math.round(14 * forte), speed: 6, size: 0.09 });
  fx(dim, "fendas:smoke", add(o, mul(dir, 0.4)), { color: [0.72, 0.7, 0.66, 0.7], count: Math.round(8 * forte), radius: 0.25, size: 0.45, speed: 0.7 });
  flash(dim, o, 14, 2);
}

def({
  id: "tiro_certeiro",
  name: "Tiro Certeiro",
  desc: "Ajoelha, prende a respiração por 1 s e dispara um tiro que atravessa tudo em 45 blocos.",
  st: 36,
  cd: 320,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("tiro_certeiro");
    playAct(p, "arte_certeiro");
    ocupa(p, 27);
    p.addEffect("slowness", 20, { amplifier: 5, showParticles: false });
    for (const k of [6, 12, 18]) depois(p, k, () => {
      const m = aimDir(p);
      fx(dim, "fendas:twinkle", boca(p, m), { color: BRASA, count: 2, size: 0.16 + k * 0.01, life: 0.25 });
      sound(dim, "random.click", p.location, 0.6, 1 + k * 0.05);
    });
    depois(p, 20, () => {
      const dir = aimDir(p);
      const olho = p.getHeadLocation();
      const o = boca(p, dir);
      const L = rayReach(p, olho, dir, 45);
      const ponta = add(olho, mul(dir, L));
      const reto = norm(sub(ponta, o));
      line(dim, "fendas:streak", o, ponta, 1.5, { color: BRASA, dir: reto, radius: 2.2, size: 0.17, life: 0.35 });
      vfx(dim, "broca_aco", o, reto, { tam: 0.9 });
      vfx(dim, "onda_brasa", o, reto, { tam: 0.5 });
      clarao(p, o, dir, 2);
      sound(dim, "firework.large_blast", o, 1, 0.6);
      sound(dim, "random.explode", o, 0.7, 1.2);
      for (const e of enemiesAlong(dim, olho, dir, L, 0.7, p)) {
        if (!tipado(p, e, d, "distancia", 40)) continue;
        jorro(e, BRASA, 24);
        empurra(e, reto, 0.9, 0.2);
      }
      try {
        p.applyKnockback({ x: -dir.x * 0.5, z: -dir.z * 0.5 }, 0.05);
      } catch {}
    });
    return true;
  },
});

def({
  id: "bala_explosiva",
  name: "Bala Explosiva",
  desc: "Uma bala que explode em fogo num raio de 3,5 blocos onde bater.",
  st: 34,
  cd: 300,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("bala_explosiva");
    playAct(p, pistola(p) ? "p_tiro" : "g_tiro");
    ocupa(p, 12);
    const dir = aimDir(p);
    const o = boca(p, dir);
    clarao(p, o, dir, 1.4);
    sound(dim, "firework.launch", o, 1, 0.7);
    launch({
      dim, pos: o, vel: mul(dir, 2), owner: p, ttl: 18, radius: 0.5, particle: "", hits: "inimigos", homing: lockTarget(p) ? 0.15 : 0,
      trail: (q) => {
        fx(dim, "fendas:embers", q, { color: BRASA, count: 5, radius: 0.12, size: 0.1 });
        fx(dim, "fendas:smoke", q, { color: [0.4, 0.38, 0.36, 0.6], count: 2, radius: 0.1, size: 0.35, speed: 0.2 });
      },
      onHit: (q) => {
        vfx(dim, "explosao", q, dir, { tam: 1.5 });
        vfx(dim, "onda_brasa", up(chao(dim, q), 0.08), dir, { tam: 1.3 });
        fx(dim, "fendas:burst", q, { color: BRASA, count: 40, speed: 10, size: 0.12 });
        flash(dim, q, 15, 5);
        sound(dim, "random.explode", q, 1, 0.9);
        for (const e of enemiesNear(dim, q, 3.5, p)) {
          if (!comoTiro(1, () => tipado(p, e, d, "fogo", 26))) continue;
          if (living(e)) e.setOnFire(3, true);
          empurra(e, norm(sub(e.location, q)), 0.9, 0.35);
        }
      },
    });
    return true;
  },
});

def({
  id: "mao_ligeira",
  name: "Mão Ligeira",
  desc: "Recarrega a arma na hora, sem gastar munição. Por 6 s, seus tiros causam 30% a mais.",
  st: 16,
  cd: 360,
  cast: (p) => {
    const dim = p.dimension;
    const id = mao(p)?.typeId ?? "";
    playAct(p, "arte_ligeira");
    ocupa(p, 9);
    tiroTeste.recarga.delete(p.id);
    sound(dim, "crossbow.loading.start", p.location, 1, 1.6);
    depois(p, 8, () => {
      if (mao(p)?.typeId !== id) return;
      tiroTeste.carga.set(tiroTeste.k(p, id), TIROS[id]?.pente ?? 0);
      maoQuente.set(p.id, now() + 120);
      sound(dim, "crossbow.loading.end", p.location, 1, 1.4);
      vfx(dim, "onda_brasa", up(p.location, 1), Z, { tam: 0.4 });
      fx(dim, "fendas:embers", up(p.location, 1.1), { color: BRASA, count: 20, radius: 0.5, size: 0.1 });
      for (let k = 6; k < 120; k += 6) depois(p, k, () => fx(p.dimension, "fendas:embers", up(p.location, 1.1), { color: BRASA, count: 2, radius: 0.4, size: 0.07 }));
    });
    return true;
  },
});

def({
  id: "coronhada",
  name: "Coronhada",
  desc: "Acerta com a coronha quem chegou perto demais: arremessa longe e arrasa a postura.",
  st: 18,
  cd: 140,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("coronhada");
    playAct(p, "arte_coronha");
    ocupa(p, 12);
    depois(p, 6, () => {
      const { dir } = rumo(p);
      salta(p, dir, 0.4, 0.02);
      vfx(dim, "fio_aco", em(p.location, dir.x, 1.2, dir.z), dir, { rola: 25, tam: 1 });
      sound(dim, "item.trident.throw", p.location, 0.8, 0.8);
      for (const e of leque(p, dir, 3.2, 0.3)) {
        if (!fere(p, e, d, 60)) continue;
        empurra(e, dir, 1.9, 0.4);
        vfx(dim, "onda_aco", peito(e), dir, { tam: 0.5 });
        jorro(e, ACO, 16);
        sound(dim, "random.anvil_land", e.location, 0.6, 1.3);
      }
    });
    return true;
  },
});

def({
  id: "chuva_chumbo",
  name: "Chuva de Chumbo",
  desc: "Varre a frente com nove tiros em leque, a até 18 blocos. Boa contra grupos.",
  st: 42,
  cd: 340,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("chuva_chumbo");
    playAct(p, "arte_chumbo");
    ocupa(p, 24);
    const m = aimDir(p);
    const soma = new Map<string, { t: number; s: number }>();
    for (let i = 0; i < 9; i++)
      depois(p, 5 + i * 2, () => {
        const dir = rotateY(m, 56 - i * 14);
        const olho = p.getHeadLocation();
        const o = boca(p, dir);
        // cada tiro procura quem está na sua fatia do leque
        const e = enemiesNear(dim, p.location, 18, p)
          .filter((x) => {
            const v = sub(peito(x), olho), l = Math.hypot(v.x, v.z) || 1;
            return (v.x * dir.x + v.z * dir.z) / l > 0.972 - Math.min(0.08, 0.12 / l) && rayReach(p, olho, mul(v, 1 / Math.hypot(v.x, v.y, v.z)), l) > l - 1;
          })
          .sort((a, b) => distXZ(a.location, olho) - distXZ(b.location, olho))[0];
        const fim = e ? peito(e) : add(olho, mul(dir, rayReach(p, olho, dir, 18)));
        line(dim, "fendas:streak", o, fim, 2.6, { color: BRASA, dir: norm(sub(fim, o)), radius: 1.7, size: 0.07, life: 0.14 });
        clarao(p, o, dir, 0.7);
        if (i % 2 === 0) vfx(dim, "onda_brasa", o, dir, { tam: 0.3 });
        sound(dim, "firework.large_blast", o, 0.8, 1.2 + (i % 3) * 0.1);
        if (!e) return;
        let q = soma.get(e.id);
        if (!q || now() - q.t >= 10) soma.set(e.id, (q = { t: now(), s: 0 }));
        q.s += d;
        if (tipado(p, e, q.s, "distancia", 8)) jorro(e, BRASA, 10);
      });
    return true;
  },
});
