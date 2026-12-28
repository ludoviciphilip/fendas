/** Milagres de Luz (FÉ) e encantamentos de Sombra (INT+FÉ): ataque, defesa e uso fora de luta. */
import { Entity, Player, Vector3, system, world } from "@minecraft/server";
import { forcaDeEfeito } from "../combat/pressagio";
import { SKILLS } from "../build/memory";
import { ABILITIES, Ability, afterSpell, overchargeMult, potencia, targetPoint } from "../classes/abilities";
import { hurtHooks } from "../combat/combat";
import { aimDir } from "../combat/lockon";
import { launch, rebate } from "../combat/projectiles";
import { flash, lightAt, lightNear } from "../core/light";
import { vfx } from "../core/vfx";
import { COL, RGBA, add, alive, enemiesNear, fx, living, log, msg, mul, norm, now, sound, sub, up } from "../core/util";
import { defineConjuracao } from "./conjuracao";
import { forte } from "./estados";
import { area, aura, projetil, toca } from "./formas";
import { MANTO } from "./freios";
import { junto, leva, rumoDe, segue, tira, viajante } from "./vfx_segue";
import { dura, larga } from "./favores";

const def = (a: Ability) => ABILITIES.set(a.id, a);
const dano = (p: Player, id: string) => SKILLS[id].base * potencia() * overchargeMult(p).mult;
const OURO = COL.sagrado;
const CLARO: RGBA = [1, 0.97, 0.85, 0.9];
const ROXO = COL.sombra;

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
    let lanca: ((q: Vector3) => void) | undefined;
    const ok = projetil(p, { dominio: "luz", dano: dano(p, "lanca_solar"), postura: 45 }, {
      vel: 1.8,
      vida: Math.round(larga(p, "lanca_solar", 18)),
      raio: 0.7,
      atravessa: true,
      rastro: (q, dir) => {
        (lanca ??= viajante(dim, "mg_lanca", q, dir))(q);
        fx(dim, "fendas:mote", q, { color: OURO, count: 1, speed: 0.4, size: 0.07 });
        lightAt(dim, q, 14, 4);
      },
      fim: (q) => {
        vfx(dim, "mg_lanca_estoura", q, p.isValid ? p.getViewDirection() : { x: 0, y: 0, z: 1 });
        flash(dim, q, 15, 6);
        sound(dim, "block.bell.hit", q, 0.9, 1.4);
      },
    });
    if (ok) {
      const dir = aimDir(p);
      const mao = add(p.getHeadLocation(), mul(dir, 1.3));
      vfx(dim, "mg_clarao", { x: mao.x, y: mao.y - 0.35, z: mao.z }, dir, { tam: 0.7 });
      lanca ??= viajante(dim, "mg_lanca", add(p.getHeadLocation(), mul(dir, 0.9)), dir);
    }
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
  vfx(dim, "mg_reflexo", pos, rumo);
  const volta = viajante(dim, "mg_lanca", pos, rumo, 0.55);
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
    trail: (q) => volta(q),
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
    const placas: (Entity | undefined)[] = [];
    const ok = aura(p, { dominio: "luz", dano: 0 }, {
      raio: 0,
      dura: dura(p, "espelho_luz", ESPELHO_DURA),
      cada: 1,
      visual: (c, t) => {
        const a = t * 0.3;
        [0, Math.PI].forEach((k, i) => {
          const fora = { x: Math.cos(a + k), y: 0, z: Math.sin(a + k) };
          // baixo do olho: em primeira pessoa a placa passa sem tapar a mira
          const q = { x: c.x + fora.x * 1.15, y: c.y + 0.15, z: c.z + fora.z * 1.15 };
          if (t === 0) placas[i] = vfx(dim, "mg_espelho", q, fora);
          else leva(placas[i], q, fora);
        });
        if (t % 10 === 0) lightNear(dim, up(c, 1.6), 11, 10);
      },
      aoPasso: () => void rebate(p, 2.4, (pos, dono) => devolve(p, forca, pos, dono)),
      fim: () => {
        placas.forEach(tira);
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
    vfx(p.dimension, "mg_revela", up(e.location, 2.2), rumoDe(e.location, p.location));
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
    const onde = () => {
      const c = p.location;
      const a = system.currentTick * 0.03;
      return { x: c.x + Math.cos(a) * 0.9, y: c.y + 2.2, z: c.z + Math.sin(a) * 0.9 };
    };
    let luz: Entity | undefined;
    const ok = aura(p, { dominio: "luz", dano: 0 }, {
      raio: 0,
      dura: dura(p, "farol", FAROL_DURA),
      cada: 4,
      visual: (_, t) => {
        const q = onde();
        if (t === 0) vfx(dim, "mg_farol_nasce", q, p.getViewDirection());
        // a estrela só entra quando o nascimento termina de juntá-la
        if (t === 12) {
          luz = vfx(dim, "mg_farol", q, p.getViewDirection());
          segue(luz, () => (p.isValid && p.dimension.id === dim.id ? { pos: onde() } : undefined));
        }
        if (t % 40 === 0) fx(dim, "fendas:mote", q, { color: OURO, count: 2, speed: 0.2, size: 0.06 });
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
        tira(luz);
        if (p.isValid && p.dimension.id === dim.id) vfx(dim, "mg_farol_fim", onde(), p.getViewDirection());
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
      raio: larga(p, "garra_sombra", 1.6),
      aviso: GARRA_AVISO,
      dura: 6,
      cada: 2,
      visual: (q) => {
        if (saiu) return;
        saiu = true;
        // a mão nasce além do alvo, de frente para quem lançou: ele continua à vista
        vfx(dim, "mg_garra", q, rumoDe(p.location, q));
        sound(dim, "mob.vex.charge", q, 0.9, 0.5);
      },
    });
    if (!ok) return false;
    vfx(dim, "mg_garra_racha", c, rumoDe(p.location, c));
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
  vfx(p.dimension, "mg_manto_fim", p.location, p.getViewDirection());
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
    const tempo = dura(p, "manto_sombra", MANTO_DURA);
    mantos.set(p.id, { p, desde: now(), ate: now() + tempo });
    p.addTag(MANTO);
    p.addEffect("invisibility", tempo, { showParticles: false });
    junto(p, "mg_manto");
    sound(dim, "mob.endermen.portal", p.location, 0.5, 0.5);
    afterSpell(p);
    return true;
  },
});

export const POCO_DURA = 100;
export const POCO_RAIO = 4;
/** puxa e atrasa; os fortes só ficam um pouco lentos, nunca arrastados */
function arrasta(p: Player, c: Vector3) {
  for (const e of enemiesNear(p.dimension, c, POCO_RAIO, p)) {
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
    const ok = area(p, { dominio: "sombra", dano: dano(p, "poco_sombra") * forcaDeEfeito(p) }, {
      centro: c,
      raio: larga(p, "poco_sombra", POCO_RAIO),
      aviso: 10,
      dura: POCO_DURA,
      cada: 5,
      visual: (q, t) => {
        if (t % 20 === 0) sound(dim, "mob.warden.heartbeat", q, 0.8, 0.8);
        if (t % 10 === 0) fx(dim, "fendas:mote", up(q, 0.3), { color: ROXO, count: 3, speed: 0.4, size: 0.08 });
      },
      aoPasso: (q) => arrasta(p, q),
    });
    if (!ok) return false;
    segue(vfx(dim, "mg_poco", c, rumoDe(p.location, c)), () => (p.isValid && p.dimension.id === dim.id ? { pos: c } : undefined), 4);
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
