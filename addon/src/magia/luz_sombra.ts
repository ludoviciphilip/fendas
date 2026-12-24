/** Milagres de Luz (FÉ) e encantamentos de Sombra (INT+FÉ): ataque, defesa e uso fora de luta. */
import { Entity, Player, Vector3, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { ABILITIES, Ability, afterSpell, overchargeMult, potencia, targetPoint } from "../classes/abilities";
import { hurtHooks } from "../combat/combat";
import { aimDir } from "../combat/lockon";
import { launch, rebate } from "../combat/projectiles";
import { flash, lightAt, lightNear } from "../core/light";
import { COL, RGBA, add, alive, enemiesNear, fx, living, log, msg, mul, norm, now, sound, sub, up } from "../core/util";
import { defineConjuracao } from "./conjuracao";
import { forte } from "./estados";
import { area, aura, projetil, toca } from "./formas";
import { MANTO } from "./freios";

const def = (a: Ability) => ABILITIES.set(a.id, a);
const dano = (p: Player, id: string) => SKILLS[id].base * potencia() * overchargeMult(p).mult;
const OURO = COL.sagrado;
const CLARO: RGBA = [1, 0.97, 0.85, 0.9];
const ROXO = COL.sombra;
const BREU: RGBA = [0.1, 0.04, 0.16, 0.85];

// ======================= LUZ =======================
defineConjuracao("lanca_solar", { tempo: 13, gesto: "cast_raise", cor: OURO, som: "beacon.activate", tom: 1.6 });
def({
  id: "lanca_solar",
  name: "Lança Solar",
  desc: "Uma lança de luz pesada e reta, que atravessa o alvo e abala a postura dele. Causa 14 de dano sagrado, mais com um selo melhor.",
  mp: 35,
  cd: 100,
  cast: (p) => {
    const dim = p.dimension;
    const ok = projetil(p, { dominio: "luz", dano: dano(p, "lanca_solar"), postura: 45 }, {
      vel: 1.8,
      vida: 18,
      raio: 0.7,
      atravessa: true,
      rastro: (q, dir) => {
        fx(dim, "fendas:streak", q, { color: OURO, dir, radius: 2.4, size: 0.24, life: 0.22 });
        fx(dim, "fendas:streak", q, { color: CLARO, dir, radius: 1.8, size: 0.08, life: 0.18 });
        fx(dim, "fendas:mote", q, { color: OURO, count: 2, speed: 0.5, size: 0.08 });
        lightAt(dim, q, 14, 4);
      },
      fim: (q) => {
        fx(dim, "fendas:burst", q, { color: CLARO, count: 24, speed: 5, size: 0.1 });
        fx(dim, "fendas:column", up(q, -0.8), { color: OURO, radius: 0.5, count: 18, speed: 3 });
        flash(dim, q, 15, 6);
        sound(dim, "block.bell.hit", q, 0.9, 1.4);
        system.runTimeout(() => fx(dim, "fendas:mote", q, { color: OURO, count: 8, speed: 0.3, size: 0.07 }), 8);
      },
    });
    if (!ok) return false;
    sound(dim, "beacon.power", p.location, 0.8, 1.9);
    afterSpell(p);
    return true;
  },
});

export const ESPELHO_DURA = 50;
function devolve(p: Player, forca: number, pos: Vector3, dono?: Entity) {
  if (!p.isValid) return;
  const dim = p.dimension;
  const rumo = dono && alive(dono) ? norm(sub(up(dono.location, 1), pos)) : aimDir(p);
  fx(dim, "fendas:burst", pos, { color: CLARO, count: 14, speed: 3, size: 0.09 });
  flash(dim, pos, 14, 4);
  sound(dim, "random.glass", pos, 0.6, 1.8);
  launch({
    dim,
    pos: { ...pos },
    vel: mul(rumo, 1.2),
    owner: p,
    ttl: 30,
    radius: 0.7,
    particle: "",
    trail: (q) => fx(dim, "fendas:streak", q, { color: OURO, dir: rumo, radius: 1.2, size: 0.14, life: 0.2 }),
    hits: "inimigos",
    onHit: (_, alvo) => {
      if (alvo && p.isValid) toca(p, alvo, { dominio: "luz", dano: forca });
    },
  });
}
defineConjuracao("espelho_luz", { tempo: 6, gesto: "cast_raise", cor: CLARO, som: "block.bell.hit", tom: 2 });
def({
  id: "espelho_luz",
  name: "Espelho de Luz",
  desc: "Por um instante, um espelho gira à sua volta e devolve os tiros dos inimigos a quem os lançou. Cada tiro devolvido causa 8 de dano.",
  mp: 25,
  cd: 240,
  cast: (p) => {
    const dim = p.dimension;
    const forca = dano(p, "espelho_luz");
    const ok = aura(p, { dominio: "luz", dano: 0 }, {
      raio: 0,
      dura: ESPELHO_DURA,
      cada: 1,
      visual: (c, t) => {
        const a = t * 0.45;
        for (const k of [0, Math.PI]) {
          const q = { x: c.x + Math.cos(a + k) * 1.1, y: c.y + 1.1, z: c.z + Math.sin(a + k) * 1.1 };
          fx(dim, "fendas:streak", q, { color: [1, 0.95, 0.75, 0.7], dir: { x: 0, y: 1, z: 0 }, radius: 1.1, size: 0.07, life: 0.12 });
        }
        if (t % 10 === 0) lightNear(dim, up(c, 1.6), 11, 10);
      },
      aoPasso: () => void rebate(p, 2.4, (pos, dono) => devolve(p, forca, pos, dono)),
      fim: () => {
        if (p.isValid) sound(dim, "beacon.deactivate", p.location, 0.4, 1.8);
      },
    });
    if (!ok) return false;
    afterSpell(p);
    return true;
  },
});

export const FAROL_DURA = 1200;
export const FAROL_ALCANCE = 16;
/** tira o sumiço de quem está perto e marca onde está */
function revela(p: Player, t: number) {
  for (const e of enemiesNear(p.dimension, p.location, FAROL_ALCANCE)) {
    if (!e.getEffect("invisibility")) continue;
    e.removeEffect("invisibility");
    fx(p.dimension, "fendas:twinkle", up(e.location, 2.2), { color: CLARO, count: 2, size: 0.35, life: 0.5 });
    if (t % 20 === 0) sound(p.dimension, "block.bell.hit", e.location, 0.4, 1.9);
  }
}
defineConjuracao("farol", { tempo: 12, gesto: "cast_raise", cor: OURO, som: "beacon.activate", tom: 1.2 });
def({
  id: "farol",
  name: "Farol",
  desc: "Uma pequena luz passa a flutuar ao seu lado por um minuto: ilumina o caminho e revela os inimigos que se escondem por perto.",
  mp: 18,
  cd: FAROL_DURA,
  cast: (p) => {
    const dim = p.dimension;
    const ok = aura(p, { dominio: "luz", dano: 0 }, {
      raio: 0,
      dura: FAROL_DURA,
      cada: 4,
      visual: (c, t) => {
        const a = t * 0.03;
        const q = { x: c.x + Math.cos(a) * 0.9, y: c.y + 2.3 + Math.sin(t * 0.11) * 0.12, z: c.z + Math.sin(a) * 0.9 };
        fx(dim, "fendas:glow", q, { color: [1, 0.85, 0.4, 0.55], size: 0.55, life: 0.25 });
        fx(dim, "fendas:glow", q, { color: CLARO, size: 0.2, life: 0.22 });
        if (t % 20 === 0) fx(dim, "fendas:mote", q, { color: OURO, count: 2, speed: 0.2, size: 0.06 });
        lightNear(dim, q, 15, 8);
      },
      aoPasso: () => {
        try {
          revela(p, system.currentTick);
        } catch (e) {
          log("farol não revelou", String(e));
        }
      },
      fim: () => {
        if (p.isValid) sound(dim, "beacon.deactivate", p.location, 0.4, 1.4);
      },
    });
    if (!ok) return false;
    afterSpell(p);
    return true;
  },
});

// ======================= SOMBRA =======================
export const GARRA_AVISO = 14;
defineConjuracao("garra_sombra", { tempo: 8, gesto: "slam", cor: ROXO, som: "mob.evocation_illager.prepare_attack", tom: 0.6 });
def({
  id: "garra_sombra",
  name: "Garra de Sombra",
  desc: "A sombra ferve sob o alvo e, um instante depois, uma garra irrompe do chão. Quem sair a tempo escapa. Causa 10 de dano.",
  mp: 24,
  cd: 90,
  cast: (p) => {
    const dim = p.dimension;
    const c = targetPoint(p, 16);
    let saiu = false;
    const ok = area(p, { dominio: "sombra", dano: dano(p, "garra_sombra"), postura: 20 }, {
      centro: c,
      raio: 1.6,
      aviso: GARRA_AVISO,
      dura: 6,
      cada: 2,
      visual: (q) => {
        if (saiu) return;
        saiu = true;
        // três dedos curvados para dentro
        for (let k = 0; k < 3; k++) {
          const a = (k / 3) * Math.PI * 2;
          const base = { x: q.x + Math.cos(a) * 0.9, y: q.y + 0.6, z: q.z + Math.sin(a) * 0.9 };
          const dir = norm({ x: -Math.cos(a) * 0.5, y: 1, z: -Math.sin(a) * 0.5 });
          fx(dim, "fendas:streak", base, { color: BREU, dir, radius: 1.6, size: 0.3, life: 0.4 });
          fx(dim, "fendas:streak", add(base, mul(dir, 0.5)), { color: ROXO, dir, radius: 1.2, size: 0.09, life: 0.35 });
        }
        fx(dim, "fendas:burst", up(q, 0.3), { color: BREU, count: 18, speed: 3, size: 0.12 });
        sound(dim, "mob.vex.charge", q, 0.9, 0.5);
        system.runTimeout(() => fx(dim, "fendas:smoke", up(q, 0.3), { color: BREU, count: 6, radius: 0.8, size: 0.5 }), 6);
      },
    });
    if (!ok) return false;
    fx(dim, "fendas:converge", up(c, 0.2), { color: ROXO, radius: 1.4, life: GARRA_AVISO / 20, count: 30 });
    sound(dim, "mob.warden.nearby_close", c, 0.5, 1.4);
    afterSpell(p);
    return true;
  },
});

export const MANTO_DURA = 100;
const mantos = new Map<string, { p: Player; desde: number; ate: number }>();
export function desfazManto(p: Player, atacou = false) {
  if (!mantos.delete(p.id) || !p.isValid) return;
  p.removeTag(MANTO);
  p.removeEffect("invisibility");
  fx(p.dimension, "fendas:smoke", up(p.location, 1), { color: BREU, count: 8, radius: 0.5, size: 0.4 });
  sound(p.dimension, "mob.phantom.swoop", p.location, 0.4, 1.6);
  msg(p, atacou ? "§7Você atacou, e o manto se desfez." : "§7O manto de sombra se desfez.");
}
defineConjuracao("manto_sombra", { tempo: 7, gesto: "cast_raise", cor: ROXO, som: "mob.phantom.swoop", tom: 0.6 });
def({
  id: "manto_sombra",
  name: "Manto de Sombra",
  desc: "Por 5 segundos os inimigos comuns perdem você de vista. Atacar rasga o manto, e os chefes não se deixam enganar.",
  mp: 30,
  cd: 500,
  cast: (p) => {
    const dim = p.dimension;
    mantos.set(p.id, { p, desde: now(), ate: now() + MANTO_DURA });
    p.addTag(MANTO);
    p.addEffect("invisibility", MANTO_DURA, { showParticles: false });
    fx(dim, "fendas:spiral", p.location, { color: BREU, radius: 1, count: 26, speed: 2 });
    fx(dim, "fendas:smoke", up(p.location, 1), { color: BREU, count: 10, radius: 0.6, size: 0.5 });
    sound(dim, "mob.endermen.portal", p.location, 0.5, 0.5);
    afterSpell(p);
    return true;
  },
});

export const POCO_DURA = 100;
export const POCO_RAIO = 4;
/** puxa e atrasa; os fortes só ficam um pouco lentos, nunca arrastados */
function arrasta(p: Player, c: Vector3) {
  for (const e of enemiesNear(p.dimension, c, POCO_RAIO)) {
    if (!living(e)) continue;
    const grande = forte(e);
    e.addEffect("slowness", 15, { amplifier: grande ? 0 : 1, showParticles: false });
    if (grande) continue;
    const q = sub(c, e.location);
    const d = Math.hypot(q.x, q.z);
    if (d < 0.8) continue;
    try {
      e.applyImpulse({ x: (q.x / d) * 0.16, y: 0.02, z: (q.z / d) * 0.16 });
    } catch (x) {
      log("poço não puxou", e.typeId, String(x));
    }
  }
}
defineConjuracao("poco_sombra", { tempo: 18, gesto: "slam", cor: ROXO, som: "mob.elderguardian.curse", tom: 0.7, interrompe: true });
def({
  id: "poco_sombra",
  name: "Poço de Sombra",
  desc: "Abre por 5 segundos um poço que puxa e atrasa os inimigos, ferindo 3 a cada segundo. Os chefes resistem ao puxão.",
  mp: 42,
  cd: 400,
  cast: (p) => {
    const dim = p.dimension;
    const c = targetPoint(p, 18);
    const ok = area(p, { dominio: "sombra", dano: dano(p, "poco_sombra") }, {
      centro: c,
      raio: POCO_RAIO,
      aviso: 10,
      dura: POCO_DURA,
      cada: 5,
      visual: (q, t) => {
        // fios que descem para o fundo: o meio fica limpo para ver quem está lá dentro
        for (let k = 0; k < 5; k++) {
          const a = (k / 5) * Math.PI * 2 + t * 0.13;
          const fora = { x: q.x + Math.cos(a) * POCO_RAIO * 0.8, y: q.y + 0.35, z: q.z + Math.sin(a) * POCO_RAIO * 0.8 };
          fx(dim, "fendas:streak", fora, { color: ROXO, dir: norm({ x: q.x - fora.x, y: -0.2, z: q.z - fora.z }), radius: 1.1, size: 0.07, life: 0.3 });
        }
        fx(dim, "fendas:smoke", up(q, 0.15), { color: BREU, count: 3, radius: 1.2, size: 0.6, speed: 0.1 });
        if (t % 20 === 0) sound(dim, "mob.warden.heartbeat", q, 0.8, 0.8);
      },
      aoPasso: (q) => arrasta(p, q),
    });
    if (!ok) return false;
    sound(dim, "mob.warden.sonic_charge", c, 0.4, 1.3);
    afterSpell(p);
    return true;
  },
});

function liga() {
  hurtHooks.push((ev) => {
    const a = ev.damageSource.damagingEntity;
    const m = a && mantos.get(a.id);
    // o que já estava no ar quando o manto caiu não conta como atacar
    if (m && now() > m.desde + 5) system.run(() => desfazManto(m.p, true));
  });
  system.runInterval(() => {
    for (const [id, m] of mantos) {
      if (!m.p.isValid) mantos.delete(id);
      else if (now() >= m.ate || !living(m.p)) desfazManto(m.p);
    }
  }, 5);
  // a marca fica gravada no jogador: quem voltar depois de queda ou saída não pode continuar escondido
  for (const p of world.getAllPlayers()) p.removeTag(MANTO);
  world.afterEvents.playerSpawn.subscribe((ev) => {
    if (!ev.initialSpawn) return;
    mantos.delete(ev.player.id);
    ev.player.removeTag(MANTO);
  });
}
world.afterEvents.worldLoad.subscribe(() => system.run(liga));

export const luzSombraTeste = { mantos };
