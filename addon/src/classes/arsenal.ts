/**
 * Arsenal (0.13.34): técnicas próprias das armas marcantes. Mesmas regras de proprias.ts.
 * Clipes em art/blockbench/build_player_arsenal.py; efeitos em scripts/gen_vfx.py.
 */
import { Entity, EquipmentSlot, Player, Vector3, system } from "@minecraft/server";
import { ABILITIES, enemiesAlong, potencia, rayReach } from "./abilities";
import { TAU, chao, depois, em, empurra, ocupa, roda, rumo } from "./golpe_util";
import { leque, salta } from "./cinzas2";
import { jorro, sequencia } from "./cinzas4";
import { PROPRIAS } from "../build/memory";
import { hurtHooks } from "../combat/combat";
import { playAct } from "../combat/anim";
import { mirando } from "../combat/tiro_dados";
import { relToWorld } from "../combat/weaponfx";
import { actNow } from "../combat/anim";
import { GOELA_BOCA } from "../combat/goela_boca";
import { pontaDaLanca } from "../combat/assinatura";
import { JORRO, camada } from "../core/camadas";
import { speedTrail } from "../combat/trails";
import { flash } from "../core/light";
import { RGBA, distXZ, enemiesNear, fx, health, living, mul, norm, now, sound, sub, up } from "../core/util";
import { vfx } from "../core/vfx";
import { efeitoHostil } from "../combat/pvp";
import { raioBloco } from "../core/raio";

const SANGUE: RGBA = [1, 0.26, 0.24, 1];
const BRASA: RGBA = [1, 0.62, 0.22, 1];
const ESPELHO: RGBA = [0.86, 0.76, 1, 1];
const GELO: RGBA = [0.72, 0.94, 1, 1];
const PEDRA: RGBA = [0.5, 0.52, 0.46, 1];
const AMBAR: RGBA = [1, 0.66, 0.25, 1];
const MAR: RGBA = [0.4, 0.92, 0.88, 1];
const CREPUSCULO: RGBA = [1, 0.6, 0.3, 1];
const OURO: RGBA = [1, 0.86, 0.5, 1];
const Z: Vector3 = { x: 0, y: 0, z: 1 };
const peito = (e: Entity) => up(e.location, 1);
const tira = (v: Entity | undefined) => {
  try {
    if (v?.isValid) v.remove();
  } catch {}
};
const leva = (v: Entity | undefined, q: Vector3, yaw?: number) => {
  try {
    if (v?.isValid) v.teleport(q, yaw === undefined ? undefined : { rotation: { x: 0, y: yaw } });
  } catch {}
};
const prende = (e: Entity, ticks: number) => {
  try {
    efeitoHostil(e, "slowness", ticks, { amplifier: 6, showParticles: false });
    e.clearVelocity();
  } catch {}
};
const def = (id: string, name: string, desc: string, st: number, cd: number, cast: (p: Player, dano: number) => void) =>
  ABILITIES.set(id, {
    id, name, desc, st, cd,
    cast: (p) => {
      cast(p, PROPRIAS[id].base * potencia());
      return true;
    },
  });
/** onde a técnica cai: no alvo, se estiver a até `max` blocos; senão, à frente */
function lugar(p: Player, max: number, frente: number) {
  const { dir, alvo } = rumo(p);
  const perto = alvo && living(alvo) && distXZ(alvo.location, p.location) <= max;
  return { dir, c: chao(p.dimension, perto ? { ...alvo.location } : em(p.location, dir.x * frente, 0, dir.z * frente)) };
}

// ======================= Rosa Negra =======================
def("jardim_suplicante", "Jardim Suplicante", "Crava a espada, e um roseiral prende quem estiver a até 4 blocos do alvo. Ao arrancar a lâmina, a rosa se abre e devolve vida a você.", 42, 420, (p, d) => {
  const dim = p.dimension;
  const bate = sequencia(p, "trevas", 34);
  playAct(p, "s_rosa");
  ocupa(p, 40);
  sound(dim, "block.sweet_berry_bush.place", p.location, 1, 0.6);
  depois(p, 9, () => {
    const { c, dir } = lugar(p, 10, 4);
    vfx(dim, "onda_sangue", up(chao(dim, em(p.location, dir.x, 0, dir.z)), 0.06), dir, { tam: 0.7 });
    fx(dim, "fendas:circle", up(c, 0.05), { color: SANGUE, radius: 3.8, life: 1.3 });
    sound(dim, "dig.roots", c, 1, 0.6);
    // o jardim cresce de dentro para fora
    for (let i = 0; i < 9; i++)
      depois(p, Math.floor(i / 2), () => vfx(dim, "espinhos", chao(dim, i ? roda(c, i * 2.4, 0.9 + i * 0.32) : c), roda({ x: 0, y: 0, z: 0 }, i * 1.7, 1), { tam: 0.95 - i * 0.03 }));
    for (let k = 3; k <= 21; k += 4)
      depois(p, k, () => {
        sound(dim, "block.sweet_berry_bush.hurt", c, 0.7, 0.8 + k * 0.01);
        for (const e of enemiesNear(dim, c, 4, p)) {
          if (!bate(e, d * 0.11, 5)) continue;
          system.run(() => living(e) && prende(e, 10));
          fx(dim, "fendas:burst", peito(e), { color: SANGUE, count: 5, speed: 3, size: 0.07 });
        }
      });
    depois(p, 25, () => {
      vfx(dim, "rosa", up(c, 0.15), dir, { tam: 1.55 });
      vfx(dim, "petalas", up(c, 1.2), dir, { tam: 1.3 });
      vfx(dim, "pilar_sangue", c, dir, { tam: 0.8 });
      flash(dim, up(c, 1), 13, 5);
      sound(dim, "mob.warden.heartbeat", c, 1, 0.8);
      let n = 0;
      for (const e of enemiesNear(dim, c, 4.2, p)) {
        if (!bate(e, d * 0.6, 26)) continue;
        n++;
        jorro(e, SANGUE, 20);
      }
      const h = health(p);
      if (!n || !h) return;
      h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + Math.min(9, 3 * n)));
      vfx(dim, "rosa", up(p.location, 0.1), dir, { tam: 0.5 });
      sound(dim, "random.orb", p.location, 0.6, 0.6);
    });
  });
});

// ======================= Goela da Fornalha =======================
const GOELA = "fendas:goela_fornalha";
/** `fendas:jorro`: 9 = o sopro segue o olhar, 10 = vai na direção de `fendas:jorro_y` */
export const BAFO_OLHAR = 9, BAFO_DITO = 10;
/** o último tick do sopro: a baforada do tick 38 ainda dura 9 */
export const BAFO_FIM = 47;
const rumoEmGraus = (d: Vector3) => (Math.atan2(-d.x, d.z) * 180) / Math.PI;
/** a boca do machado no tick do clipe; o corpo vira com o olhar durante o sopro, então o rumo é o do olhar ou o ditado */
export const bocaDaGoela = (p: Player, tick: number, dir?: Vector3) =>
  relToWorld(p, GOELA_BOCA[Math.min(tick, GOELA_BOCA.length - 1)], 0, dir ? rumoEmGraus(dir) : p.getRotation().y);
/** liga a camada da chama e a apaga no fim, na morte, ao largar o machado, noutra dimensão ou se outro gesto tomar o corpo */
function acendeBafo(p: Player) {
  const t0 = system.currentTick;
  const dim = p.dimension.id;
  let k = 0;
  const apaga = () => {
    system.clearRun(passo);
    if (p.isValid && Number(p.getProperty(JORRO)) >= BAFO_OLHAR) p.setProperty(JORRO, 0);
  };
  const liga = () => {
    const { dir, alvo } = rumo(p);
    if (alvo) camada(p, "fendas:jorro_y", Math.round(rumoEmGraus(dir)));
    camada(p, JORRO, alvo ? BAFO_DITO : BAFO_OLHAR);
  };
  const passo = system.runInterval(() => {
    try {
      const a = actNow.get(p.id);
      const vivo = p.isValid && p.dimension.id === dim && (p.getComponent("minecraft:health")?.currentValue ?? 0) > 0;
      const naMao = vivo && p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId === GOELA;
      if (++k >= BAFO_FIM || !naMao || (a && a.name !== "a_bafo" && a.start >= t0)) apaga();
      else liga();
    } catch {
      apaga();
    }
  }, 1);
  liga();
}
def("bafo_fornalha", "Bafo da Fornalha", "O machado abre a boca e sopra fogo por um segundo e meio, até 7 blocos. Você pode virar o sopro. No fim, ele cospe uma explosão.", 45, 420, (p, d) => {
  const dim = p.dimension;
  const bate = sequencia(p, "fogo", 41);
  playAct(p, "a_bafo");
  ocupa(p, 46);
  acendeBafo(p);
  sound(dim, "mob.enderdragon.growl", p.location, 0.6, 1.5);
  for (let k = 0; k < 9; k += 3) depois(p, k, () => fx(dim, "fendas:converge", up(p.location, 2), { color: BRASA, radius: 1.8, life: 0.2, count: 22 }));
  for (let k = 10; k <= 38; k += 4)
    depois(p, k, () => {
      const { dir, alvo } = rumo(p);
      // a chama é desenhada no cliente, presa ao machado (acendeBafo); aqui só o que sai da mesma boca
      const boca = bocaDaGoela(p, k, alvo ? dir : undefined);
      fx(dim, "fendas:embers", em(boca, dir.x * 3, 0, dir.z * 3), { color: BRASA, count: 9, radius: 1.5, size: 0.1 });
      fx(dim, "fendas:smoke", em(boca, dir.x * 5.4, 0.8, dir.z * 5.4), { color: [0.2, 0.17, 0.16, 0.6], count: 2, radius: 0.7, size: 0.5, speed: 0.7 });
      flash(dim, em(boca, dir.x * 2, 0.4, dir.z * 2), 13, 4);
      sound(dim, "mob.blaze.shoot", boca, 0.6, 0.6 + (k % 8) * 0.03);
      for (const e of leque(p, dir, 7.3, 0.82)) {
        if (!bate(e, d * 0.1, 4)) continue;
        try {
          e.setOnFire(4, true);
        } catch {}
      }
    });
  depois(p, 41, () => {
    const { dir } = rumo(p);
    const c = em(p.location, dir.x * 5, 0, dir.z * 5);
    vfx(dim, "corte_brasa", em(p.location, dir.x, 1.1, dir.z), dir, { rola: 90, tam: 1.1 });
    vfx(dim, "explosao", up(c, 1.3), dir, { tam: 1.35 });
    vfx(dim, "onda_brasa", up(chao(dim, c), 0.06), dir, { tam: 1.3 });
    fx(dim, "fendas:burst", up(c, 1), { color: BRASA, count: 40, speed: 9, size: 0.12 });
    flash(dim, up(c, 1), 15, 6);
    sound(dim, "random.explode", c, 0.9, 0.9);
    for (const e of enemiesNear(dim, c, 3.2, p)) if (bate(e, d * 0.6, 30)) system.run(() => living(e) && empurra(e, norm(sub(e.location, p.location)), 0.8, 0.4));
  });
});

// ======================= Estilhaço do Espelho =======================
const intocavel = new Map<string, number>();
hurtHooks.push((ev) => {
  if (ev.damageSource.damagingEntity && now() < (intocavel.get(ev.hurtEntity.id) ?? 0)) ev.cancel = true;
});
def("mil_reflexos", "Mil Reflexos", "Seis cacos cercam o alvo e atacam um a um, enquanto você não pode ser ferido. Depois, você atravessa o último reflexo com uma estocada.", 40, 420, (p, d) => {
  const dim = p.dimension;
  const bate = sequencia(p, "arcano", 26);
  playAct(p, "d_reflexo");
  ocupa(p, 32);
  sound(dim, "block.amethyst_block.resonate", p.location, 1, 1.4);
  depois(p, 5, () => {
    const { c, dir } = lugar(p, 9, 3.5);
    const a0 = Math.atan2(dir.z, dir.x) + 0.5;
    intocavel.set(p.id, now() + 22);
    fx(dim, "fendas:circle", up(c, 0.05), { color: ESPELHO, radius: 2.8, life: 1.1 });
    vfx(dim, "caco", em(p.location, dir.x * 0.8, 0, dir.z * 0.8), dir, { tam: 1 });
    for (let i = 0; i < 6; i++) {
      const o = chao(dim, roda(c, a0 + (i / 6) * TAU, 2.7));
      const para = norm({ x: c.x - o.x, y: 0, z: c.z - o.z });
      vfx(dim, "caco", up(o, 0.15), para, { tam: 0.95 });
      depois(p, 4 + i * 3, () => {
        const m = em(c, (o.x - c.x) * 0.35, 1.1, (o.z - c.z) * 0.35);
        vfx(dim, "risco_espelho", m, { x: -para.z, y: 0, z: para.x }, { rola: (i % 2 ? -1 : 1) * 14, tam: 0.95 });
        vfx(dim, "punhal", em(o, para.x, 1.1, para.z), para, { tam: 0.8 });
        fx(dim, "fendas:twinkle", up(o, 1.2), { color: ESPELHO, count: 5, size: 0.14, life: 0.5, radius: 0.5 });
        sound(dim, "random.glass", o, 0.5, 1.4 + i * 0.1);
        for (const e of enemiesNear(dim, c, 2.3, p)) if (bate(e, d * 0.11, 4)) system.run(() => living(e) && prende(e, 6));
      });
    }
  });
  depois(p, 25, () => {
    const { dir } = rumo(p);
    const de = { ...p.location };
    salta(p, dir, 1.9, 0.05);
    speedTrail(p, ESPELHO, 7);
    sound(dim, "item.trident.riptide_1", de, 0.8, 1.6);
    const ja = new Set<string>();
    let ant = de;
    for (let k = 1; k <= 6; k++)
      depois(p, k, () => {
        const w = sub(p.location, ant);
        const perto = [0, 0.5, 1].flatMap((f) => enemiesNear(dim, em(ant, w.x * f, 0, w.z * f), 2.3, p));
        ant = { ...p.location };
        if (k < 4 && distXZ(ant, de) < 5) salta(p, dir, 1.3, 0.02);
        for (const e of perto) {
          if (ja.has(e.id)) continue;
          ja.add(e.id);
          if (!bate(e, d * 0.6, 24)) continue;
          vfx(dim, "corte_espelho", peito(e), dir, { rola: 35, tam: 1 });
          vfx(dim, "corte_espelho", peito(e), dir, { rola: -145, tam: 0.8 });
          fx(dim, "fendas:shards", peito(e), { color: ESPELHO, count: 26, speed: 7, size: 0.14 });
          flash(dim, peito(e), 12, 3);
          sound(dim, "random.glass", e.location, 1, 0.8);
        }
      });
  });
});

// ======================= Ceifadora do Inverno =======================
def("ultima_nevasca", "Última Nevasca", "Dois giros espalham o inverno até 7 blocos e congelam quem for tocado. Quando a foice crava no chão, todo o gelo se parte de uma vez.", 46, 460, (p, d) => {
  const dim = p.dimension;
  const bate = sequencia(p, "gelo", 28);
  playAct(p, "h_nevasca");
  ocupa(p, 34);
  sound(dim, "mob.breeze.inhale", p.location, 1, 0.7);
  const gelados = new Map<string, Entity>();
  for (let k = 7; k <= 19; k += 2)
    depois(p, k, () => {
      const c = p.location;
      const r = 2.8 + (k - 7) * 0.36;
      const a = -(k - 7) * 1.05;
      const dir = { x: Math.cos(a), y: 0, z: Math.sin(a) };
      vfx(dim, "corte_gelo", up(c, 0.95), dir, { rola: k % 4 === 3 ? 7 : -7, tam: 1 + (k - 7) * 0.075 });
      if (k % 6 === 1) vfx(dim, "onda_gelo", up(c, 0.06), dir, { tam: r / 4 });
      fx(dim, "fendas:mist", up(c, 0.5), { color: [0.85, 0.96, 1, 0.4], count: 5, radius: r });
      fx(dim, "fendas:twinkle", up(c, 1.2), { color: GELO, count: 8, size: 0.13, life: 0.8, radius: r * 0.8 });
      sound(dim, "item.trident.throw", c, 0.7, 0.7 + k * 0.015);
      for (const e of enemiesNear(dim, c, r, p)) {
        if (gelados.has(e.id) || !bate(e, d * 0.25, 10)) continue;
        gelados.set(e.id, e);
        system.run(() => living(e) && prende(e, 60));
        vfx(dim, "cristal", chao(dim, e.location), dir, { tam: 0.72 });
        sound(dim, "random.glass", e.location, 0.6, 0.6);
      }
    });
  depois(p, 26, () => {
    const { dir } = rumo(p);
    const c = chao(dim, em(p.location, dir.x * 1.8, 0, dir.z * 1.8));
    vfx(dim, "cristal", c, dir, { tam: 1.1 });
    vfx(dim, "onda_gelo", up(c, 0.06), dir, { tam: 1.8 });
    fx(dim, "fendas:crack", up(c, 0.03), { color: GELO, radius: 4, life: 1.4 });
    flash(dim, up(c, 1), 14, 5);
    sound(dim, "mace.heavy_smash_ground", c, 0.8, 1.2);
    depois(p, 2, () => {
      for (const e of gelados.values()) {
        if (!living(e) || distXZ(e.location, p.location) > 11 || !bate(e, d * 0.85, 34)) continue;
        vfx(dim, "risco_noite", peito(e), dir, { rola: 60, tam: 0.9 });
        fx(dim, "fendas:shards", peito(e), { color: GELO, count: 32, speed: 8, size: 0.17 });
        sound(dim, "random.glass", e.location, 1, 0.7);
      }
    });
  });
});

// ======================= Punho do Colosso =======================
def("mao_gigante", "Mão do Gigante", "Bate no chão e chama o dono do punho: a mão despenca sobre o alvo, até 10 blocos longe, e depois sobe da terra e joga todos para o alto.", 48, 480, (p, d) => {
  const dim = p.dimension;
  const bate = sequencia(p, "fisico");
  playAct(p, "m_gigante");
  ocupa(p, 34);
  depois(p, 8, () => {
    const { c, dir } = lugar(p, 10, 4.5);
    const o = chao(dim, em(p.location, dir.x * 1.6, 0, dir.z * 1.6));
    vfx(dim, "onda_terra", up(o, 0.06), dir, { tam: 0.8 });
    fx(dim, "fendas:shards", up(o, 0.2), { color: PEDRA, count: 18, speed: 5, size: 0.15 });
    sound(dim, "mace.smash_ground", o, 1, 0.6);
    fx(dim, "fendas:circle", up(c, 0.05), { color: AMBAR, radius: 2.8, life: 0.5 });
    depois(p, 2, () => vfx(dim, "punho_cai", c, dir, { tam: 1.15 }));
    depois(p, 6, () => {
      vfx(dim, "onda_terra", up(c, 0.06), dir, { tam: 1.5 });
      for (let i = 0; i < 5; i++) vfx(dim, "fenda_terra", up(chao(dim, roda(c, i * 1.26, 1.9)), 0.03), roda({ x: 0, y: 0, z: 0 }, i * 1.26, 1), { tam: 1 });
      fx(dim, "fendas:shards", up(c, 0.4), { color: PEDRA, count: 44, speed: 9, size: 0.22, radius: 1 });
      flash(dim, up(c, 1), 13, 4);
      sound(dim, "mace.heavy_smash_ground", c, 1, 0.5);
      sound(dim, "random.explode", c, 0.6, 0.6);
      for (const e of enemiesNear(dim, c, 3.1, p)) if (bate(e, d * 0.65, 50)) prende(e, 14);
    });
    depois(p, 20, () => {
      // a segunda mão procura quem ficou
      const n = enemiesNear(dim, c, 5, p).sort((a, b) => distXZ(a.location, c) - distXZ(b.location, c))[0];
      const q = chao(dim, n ? n.location : c);
      vfx(dim, "punho_sobe", q, dir, { tam: 1.1 });
      vfx(dim, "picos_terra", q, dir, { tam: 0.9 });
      vfx(dim, "onda_terra", up(q, 0.06), dir, { tam: 1.1 });
      fx(dim, "fendas:shards", up(q, 0.4), { color: PEDRA, count: 34, speed: 8, size: 0.2 });
      sound(dim, "random.explode", q, 0.7, 0.8);
      sound(dim, "dig.deepslate", q, 1, 0.5);
      for (const e of enemiesNear(dim, q, 2.8, p)) if (bate(e, d * 0.6, 40)) system.run(() => living(e) && empurra(e, Z, 0, 1.05));
    });
  });
});

// ======================= Espinha do Dragão =======================
def("folego_dragao", "Fôlego do Último Dragão", "O crânio se solta da lança e voa 15 blocos. Quem ele morde é arrastado até o fim, onde tudo explode.", 42, 400, (p, d) => {
  const dim = p.dimension;
  const bate = sequencia(p, "fogo", 25);
  playAct(p, "sp_dragao");
  ocupa(p, 27);
  fx(dim, "fendas:converge", up(p.location, 1.3), { color: SANGUE, radius: 2.4, life: 0.4, count: 40 });
  sound(dim, "mob.enderdragon.growl", p.location, 0.9, 1.2);
  depois(p, 10, () => {
    const { dir } = rumo(p);
    let pos = em(p.location, dir.x * 1.8, 1.3, dir.z * 1.8);
    // o crânio e os jatos saem da ponta da lança; a mordida continua medida em `pos`, e o desenho a alcança em 5 ticks
    const saida = pontaDaLanca(p, "sp_dragao")!;
    const fora = sub(saida, pos);
    const v = vfx(dim, "cranio", saida, dir, { tam: 0.95 });
    const boca = new Map<string, Entity>();
    vfx(dim, "broca_sangue", saida, dir, { tam: 0.8 });
    vfx(dim, "onda_sangue", saida, dir, { tam: 0.6 });
    sound(dim, "mob.ghast.fireball", pos, 1, 0.6);
    const voa = (k: number) => {
      let bateu = true;
      try {
        bateu = !!raioBloco(dim, pos, dir, 1.6, { includePassableBlocks: false, includeLiquidBlocks: false });
      } catch {}
      if (!bateu) pos = em(pos, dir.x * 1.05, 0, dir.z * 1.05);
      const q = Math.max(0, 1 - k / 5);
      leva(v, em(pos, fora.x * q, fora.y * q, fora.z * q));
      fx(dim, "fendas:embers", pos, { color: SANGUE, count: 5, radius: 1, size: 0.1 });
      if (k % 2) fx(dim, "fendas:flame", pos, { color: BRASA, size: 0.5, life: 0.4, speed: 0.4, radius: 0.7 });
      if (k % 3 === 0) flash(dim, pos, 12, 3);
      for (const e of enemiesNear(dim, em(pos, 0, -1, 0), 2.2, p))
        if (!boca.has(e.id) && bate(e, d * 0.4, 16)) {
          boca.set(e.id, e);
          jorro(e, SANGUE, 14);
          sound(dim, "mob.evocation_fangs.attack", e.location, 1, 0.8);
        }
      for (const e of boca.values()) {
        if (!living(e)) continue;
        // presa na mordida: vai junto, sem atravessar o crânio
        const w = sub(em(pos, dir.x * 0.6, 0, dir.z * 0.6), e.location);
        empurra(e, norm({ x: w.x, y: 0, z: w.z }), Math.min(1.5, 0.35 + Math.hypot(w.x, w.z) * 0.45), 0.06);
      }
      if (k < 14 && !bateu) return depois(p, 1, () => voa(k + 1));
      tira(v);
      const c = em(pos, 0, -0.3, 0);
      vfx(dim, "explosao", c, dir, { tam: 1.5 });
      vfx(dim, "pilar_sangue", chao(dim, c), dir, { tam: 1 });
      vfx(dim, "onda_sangue", up(chao(dim, c), 0.06), dir, { tam: 1.4 });
      fx(dim, "fendas:shards", c, { color: [0.93, 0.87, 0.74, 1], count: 30, speed: 8, size: 0.18 });
      flash(dim, c, 15, 6);
      sound(dim, "random.explode", c, 1, 0.8);
      for (const e of enemiesNear(dim, em(pos, 0, -1, 0), 3.6, p)) if (bate(e, d * 0.75, 32, true)) system.run(() => living(e) && empurra(e, dir, 0.2, 0.6));
    };
    voa(1);
  });
});

// ======================= Coral Abissal =======================
def("abismo_sobe", "O Abismo Sobe", "Bate a haste no chão, e tentáculos agarram quem estiver a até 4 blocos do alvo. Um gêiser ergue todos no fim.", 44, 440, (p, d) => {
  const dim = p.dimension;
  const bate = sequencia(p, "tempestade", 34);
  playAct(p, "t_abismo");
  ocupa(p, 38);
  sound(dim, "ambient.underwater.enter", p.location, 1, 0.7);
  depois(p, 11, () => {
    const { c, dir } = lugar(p, 10, 4.5);
    vfx(dim, "onda_mar", up(chao(dim, p.location), 0.06), dir, { tam: 0.8 });
    vfx(dim, "onda_mar", up(c, 0.06), dir, { tam: 1.4 });
    fx(dim, "fendas:circle", up(c, 0.05), { color: MAR, radius: 3.6, life: 1.4 });
    sound(dim, "mob.elderguardian.curse", c, 0.35, 1.5);
    for (let i = 0; i < 6; i++)
      depois(p, i, () => {
        const o = chao(dim, roda(c, i * 1.047, 2.5));
        const x = norm({ x: c.x - o.x, y: 0, z: c.z - o.z });
        // o desenho enrola para um lado: vira o plano para a ponta cair sobre o centro
        vfx(dim, "tentaculo", o, { x: -x.z, y: 0, z: x.x }, { tam: 1 + (i % 2) * 0.2 });
        fx(dim, "fendas:burst", up(o, 0.2), { color: MAR, count: 10, speed: 5, size: 0.09 });
      });
    for (let k = 4; k <= 19; k += 5)
      depois(p, k, () => {
        sound(dim, "mob.squid.hurt", c, 0.7, 0.6);
        for (const e of enemiesNear(dim, c, 4.1, p)) {
          if (!bate(e, d * 0.11, 6)) continue;
          const w = sub(c, e.location), l = Math.hypot(w.x, w.z);
          system.run(() => {
            if (!living(e)) return;
            prende(e, 8);
            if (l > 0.8) empurra(e, norm({ x: w.x, y: 0, z: w.z }), Math.min(1, l * 0.3), 0.05);
          });
          fx(dim, "fendas:mote", peito(e), { color: MAR, count: 5, radius: 0.5, speed: 1 });
        }
      });
    depois(p, 23, () => {
      vfx(dim, "pilar_mar", c, dir, { tam: 1.3 });
      vfx(dim, "funil_mar", c, dir, { tam: 0.95 });
      vfx(dim, "onda_mar", up(c, 0.08), dir, { tam: 1.7 });
      fx(dim, "fendas:column", c, { color: MAR, radius: 1.2, count: 50, speed: 10 });
      flash(dim, up(c, 1), 13, 5);
      sound(dim, "random.splash", c, 1, 0.6);
      sound(dim, "item.trident.riptide_3", c, 0.9, 0.8);
      for (const e of enemiesNear(dim, c, 3.6, p)) if (bate(e, d * 0.65, 26)) system.run(() => living(e) && empurra(e, Z, 0, 1));
    });
  });
});

// ======================= Asa e Osso =======================
def("revoada", "Revoada do Crepúsculo", "Atira para o céu, e a asa se desfaz em nove pássaros de luz que caçam os inimigos próximos. Não gasta flechas.", 38, 400, (p, d) => {
  const dim = p.dimension;
  const bate = sequencia(p, "fogo", 0, true);
  playAct(p, "arte_estelar");
  mirando.set(p.id, now() + 34);
  ocupa(p, 32);
  sound(dim, "crossbow.loading.start", p.location, 0.8, 0.7);
  for (let k = 4; k < 20; k += 4) depois(p, k, () => fx(dim, "fendas:converge", up(p.location, 2.1), { color: CREPUSCULO, radius: 2, life: 0.25, count: 24 }));
  depois(p, 21, () => {
    const o = up(p.location, 2.6);
    vfx(dim, "sol", o, rumo(p).dir, { tam: 0.8 });
    fx(dim, "fendas:feathers", o, { color: CREPUSCULO, count: 16, size: 0.2, speed: 2 });
    flash(dim, o, 14, 4);
    sound(dim, "mob.phantom.flap", o, 1, 1.3);
    sound(dim, "random.bow", o, 1, 0.7);
  });
  for (let i = 0; i < 9; i++)
    depois(p, 21 + i, () => {
      const { dir } = rumo(p);
      const a = Math.atan2(dir.z, dir.x) + (i - 4) * 0.55;
      const pos = em(p.location, Math.cos(a) * 0.8, 2.7, Math.sin(a) * 0.8);
      const v = vfx(dim, "passaro", pos, dir, { tam: 0.95 });
      // sobem abertos e só depois caçam; cada um mira o seu
      const alvos = enemiesNear(dim, p.location, 16, p).filter(living).sort((x, y) => distXZ(x.location, p.location) - distXZ(y.location, p.location));
      const alvo = alvos.length ? alvos[i % Math.min(alvos.length, 9)] : undefined;
      let vel: Vector3 = { x: Math.cos(a) * 0.55, y: 0.42, z: Math.sin(a) * 0.55 }, q = pos;
      const voa = (k: number) => {
        const quer = alvo && living(alvo) ? norm(sub(peito(alvo), q)) : { x: dir.x, y: k > 14 ? -0.4 : 0, z: dir.z };
        const f = k < 6 ? 0.05 : 0.3;
        vel = { x: vel.x * (1 - f) + quer.x * 0.95 * f, y: vel.y * (1 - f) + quer.y * 0.95 * f, z: vel.z * (1 - f) + quer.z * 0.95 * f };
        q = em(q, vel.x, vel.y, vel.z);
        leva(v, q, (Math.atan2(-vel.x, vel.z) * 180) / Math.PI);
        if (k % 2) fx(dim, "fendas:mote", q, { color: CREPUSCULO, count: 1, size: 0.09, life: 0.5, speed: 0.1 });
        const pego = enemiesNear(dim, em(q, 0, -0.9, 0), 1.3, p).find(living);
        if (!pego && k < 44) return depois(p, 1, () => voa(k + 1));
        tira(v);
        fx(dim, "fendas:burst", q, { color: CREPUSCULO, count: 16, speed: 5, size: 0.09 });
        if (!pego) return;
        fx(dim, "fendas:feathers", q, { color: CREPUSCULO, count: 4, size: 0.16, speed: 1 });
        sound(dim, "mob.phantom.bite", q, 0.5, 1.6);
        bate(pego, d * 0.14, 5);
      };
      voa(1);
    });
});

// ======================= Órgão da Catedral =======================
const NOTAS = [1, 1.26, 1.5, 1.68, 1];
def("tocata", "Tocata", "Cinco acordes de luz, cada um atravessando tudo à frente por 16 blocos. O último é o mais largo e o mais forte. Não gasta munição.", 44, 440, (p, d) => {
  const dim = p.dimension;
  const bate = sequencia(p, "sagrado", 34, true);
  playAct(p, "g_tocata");
  mirando.set(p.id, now() + 46);
  ocupa(p, 42);
  sound(dim, "note.didgeridoo", p.location, 1, 0.5);
  fx(dim, "fendas:sigil", em(p.location, rumo(p).dir.x * 1.4, 1.3, rumo(p).dir.z * 1.4), { color: OURO, dir: rumo(p).dir, radius: 1.3, life: 1 });
  [8, 14, 20, 26, 34].forEach((t, i) =>
    depois(p, t, () => {
      const fim = i === 4;
      const { dir } = rumo(p);
      const olho = up(p.location, 1.35);
      const boca = em(olho, dir.x * 1.6, 0, dir.z * 1.6);
      const L = rayReach(p, olho, dir, 17);
      vfx(dim, "feixe", boca, dir, { tam: fim ? 1.25 : 0.85 + i * 0.04 });
      vfx(dim, "onda_ouro", boca, dir, { tam: fim ? 0.9 : 0.4 });
      if (fim) vfx(dim, "raios", up(chao(dim, p.location), 0.05), dir, { tam: 1.2 });
      flash(dim, em(boca, dir.x * 2, 0, dir.z * 2), 14, 3);
      for (const s of ["note.flute", "note.harp"]) sound(dim, s, p.location, 1, NOTAS[i]);
      sound(dim, "note.didgeridoo", p.location, 1, NOTAS[i] * 0.75);
      if (fim) for (const n of [1.5, 2]) sound(dim, "note.flute", p.location, 1, n);
      sound(dim, "beacon.power", boca, 0.35, 1.2 + i * 0.1);
      for (const e of enemiesAlong(dim, olho, dir, L, fim ? 1.7 : 1, p)) {
        if (!bate(e, d * (fim ? 0.6 : 0.15), fim ? 30 : 7)) continue;
        jorro(e, OURO, fim ? 22 : 8);
        if (fim) system.run(() => living(e) && empurra(e, dir, 1.3, 0.35));
      }
      if (fim) empurra(p, mul(dir, -1), 0.5, 0.1);
    })
  );
});
