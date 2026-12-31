/**
 * Espadona (0.13.35): seis Cinzas, as técnicas do Epitáfio e do Sol Morto, e a firmeza de quem segura tanto aço.
 * O tema é peso: proteger, arremessar, enterrar, aguentar. Clipes em art/blockbench/build_player_espadona.py.
 */
import { Entity, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, Ability, potencia } from "./abilities";
import { TAU, chao, depois, em, empurra, fere, ocupa, roda, rumo } from "./golpe_util";
import { leque, salta } from "./cinzas2";
import { jorro, sequencia } from "./cinzas4";
import { PROPRIAS, SKILLS } from "../build/memory";
import { weaponKind } from "../build/scaling";
import { hurtHooks } from "../combat/combat";
import { actNow, playAct } from "../combat/anim";
import { faixaDaTecnica } from "../combat/rastro_largo";
import { mao } from "../combat/golpes";
import { speedTrail } from "../combat/trails";
import { flash } from "../core/light";
import { RGBA, distXZ, enemiesNear, fx, living, norm, now, sound, sub, up } from "../core/util";
import { vfx } from "../core/vfx";
import { raioBloco } from "../core/raio";

const ACO: RGBA = [0.85, 0.92, 0.95, 1];
const TERRA: RGBA = [0.62, 0.48, 0.34, 1];
const PEDRA: RGBA = [0.55, 0.6, 0.6, 1];
const FAISCA: RGBA = [1, 0.8, 0.4, 1];
const TEIMA: RGBA = [1, 0.45, 0.2, 1];
const ESPECTRO: RGBA = [0.45, 0.95, 0.9, 1];
const COROA: RGBA = [1, 0.78, 0.36, 1];
const Z: Vector3 = { x: 0, y: 0, z: 1 };
const def = (a: Ability) => ABILITIES.set(a.id, a);
const dano = (id: string) => SKILLS[id].base * potencia();
const peito = (e: Entity) => up(e.location, 1);
const lado = (d: Vector3, s: number): Vector3 => ({ x: d.z * s, y: 0, z: -d.x * s });
/** chefes não voam nem afundam */
const pesado = (e: Entity) => {
  try {
    return e.typeId === "minecraft:player" || ["fendas_boss", "fendas_miniboss", "boss"].some((f) => e.matches({ families: [f] }));
  } catch {
    return true;
  }
};
const parede = (e: Entity, dir: Vector3, d: number) => {
  try {
    return !!raioBloco(e.dimension, up(e.location, 0.6), dir, d, { includePassableBlocks: false, includeLiquidBlocks: false });
  } catch {
    return false;
  }
};
const para = (e: Entity) => {
  try {
    if (living(e)) e.clearVelocity();
  } catch {}
};

// ======================= estados que duram =======================
const muros = new Map<string, { p: Player; dir: Vector3; ate: number }>(); // Muralha
const teimosos = new Map<string, { ate: number; n: number; ultimo: number }>(); // Teimosia
const covas = new Map<string, number>(); // Enterro: inimigo -> até quando
export const espadonaTeste = { muros, teimosos, covas };
world.afterEvents.playerLeave.subscribe((ev) => [muros, teimosos].forEach((m) => m.delete(ev.playerId)));

/** golpes em que o corpo não cede: sofrem 25% menos e não são empurrados */
const FIRME = /^gs_(fin|heavy|charged|charge)|^arte_(horizonte|enterro)|^gs_(tumulo|eclipse)/;
const TEIMA_MAX = 4;
hurtHooks.push((ev) => {
  const t = now();
  const alvo = ev.hurtEntity;
  const quem = ev.damageSource.damagingEntity;
  if (alvo.typeId === "minecraft:player") {
    if (!quem || quem.id === alvo.id) return;
    const p = alvo as Player;
    // muralha: o dono e quem estiver atrás dela
    for (const [k, m] of muros) {
      if (t >= m.ate || !m.p.isValid) {
        muros.delete(k);
        continue;
      }
      if (m.p.dimension.id !== p.dimension.id) continue;
      const v = sub(quem.location, m.p.location), a = sub(p.location, m.p.location);
      const deFrente = v.x * m.dir.x + v.z * m.dir.z > 0;
      const atras = p.id === k || (distXZ(p.location, m.p.location) < 4 && a.x * m.dir.x + a.z * m.dir.z < 0.6);
      if (!deFrente || !atras) continue;
      ev.damage *= p.id === k ? 0.1 : 0.4;
      const q = em(m.p.location, m.dir.x * 1.3, 1.2, m.dir.z * 1.3);
      system.run(() => {
        fx(p.dimension, "fendas:burst", q, { color: FAISCA, count: 12, speed: 5, size: 0.07 });
        sound(p.dimension, "random.anvil_land", q, 0.5, 1.3);
        if (p.id === k) para(p);
      });
      break;
    }
    const s = teimosos.get(p.id);
    if (s && t < s.ate) {
      ev.damage *= 0.8;
      if (s.n < TEIMA_MAX && t - s.ultimo >= 8) {
        s.n++;
        s.ultimo = t;
        const n = s.n;
        system.run(() => {
          if (!p.isValid) return;
          fx(p.dimension, "fendas:embers", up(p.location, 1), { color: TEIMA, count: 6 + n * 4, radius: 0.6, size: 0.09 });
          sound(p.dimension, "mob.irongolem.hit", p.location, 0.7, 0.6 + n * 0.12);
        });
      }
      system.run(() => para(p));
    }
    const a = actNow.get(p.id);
    if (a && t < a.until && FIRME.test(a.name)) {
      ev.damage *= 0.75;
      system.run(() => para(p));
    }
    return;
  }
  if (t < (covas.get(alvo.id) ?? 0)) ev.damage *= 1.25;
  if (quem?.typeId !== "minecraft:player" || ev.damageSource.cause !== "entityAttack") return;
  const s = teimosos.get(quem.id);
  if (!s || t >= s.ate || !s.n || weaponKind(mao(quem as Player)) !== "greatsword") return;
  const n = s.n;
  ev.damage *= 1 + 0.25 * n;
  // o arco pega vários no mesmo tick: todos recebem, e só depois a conta zera
  system.run(() => {
    s.n = 0;
    if (!living(alvo)) return;
    vfx(alvo.dimension, "onda_sangue", peito(alvo), Z, { tam: 0.3 + n * 0.1 });
    jorro(alvo, TEIMA, 8 + n * 6);
    sound(alvo.dimension, "random.explode", alvo.location, 0.15 + n * 0.08, 1.5);
  });
});

// ======================= Muralha =======================
def({
  id: "muralha",
  name: "Muralha",
  desc: "Crava a espadona e se abriga por 2 s: quase nada do que vem de frente passa, e quem estiver atrás de você sofre 60% menos. No fim, um arranque empurra todos.",
  st: 34,
  cd: 300,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("muralha");
    playAct(p, "arte_muralha");
    ocupa(p, 56);
    let dir = rumo(p).dir;
    depois(p, 8, () => {
      dir = rumo(p).dir;
      const q = chao(dim, em(p.location, dir.x * 1.3, 0, dir.z * 1.3));
      muros.set(p.id, { p, dir, ate: now() + 42 });
      vfx(dim, "muralha", q, dir, { tam: 1 });
      vfx(dim, "onda_terra", up(q, 0.06), dir, { tam: 0.8 });
      fx(dim, "fendas:shards", up(q, 0.2), { color: PEDRA, count: 18, speed: 5, size: 0.14 });
      sound(dim, "mace.smash_ground", q, 1, 0.8);
      sound(dim, "random.anvil_land", q, 0.7, 0.7);
      p.addEffect("slowness", 42, { amplifier: 5, showParticles: false });
    });
    depois(p, 50, () => {
      muros.delete(p.id);
      faixaDaTecnica(p, "arte_muralha") || vfx(dim, "corte_aco", em(p.location, dir.x, 1, dir.z), dir, { rola: 90, tam: 1.3 });
      vfx(dim, "onda_terra", up(chao(dim, em(p.location, dir.x * 2.4, 0, dir.z * 2.4)), 0.06), dir, { tam: 1.3 });
      fx(dim, "fendas:shards", em(p.location, dir.x * 2, 0.4, dir.z * 2), { color: PEDRA, count: 26, speed: 8, size: 0.17 });
      sound(dim, "mace.heavy_smash_ground", p.location, 0.9, 0.9);
      for (const e of leque(p, dir, 6, 0.55)) {
        if (!fere(p, e, d, 30)) continue;
        jorro(e, ACO, 14);
        system.run(() => living(e) && empurra(e, norm(sub(e.location, p.location)), pesado(e) ? 0.2 : 1.7, 0.4));
      }
    });
    return true;
  },
});

// ======================= Rebatida =======================
/** o inimigo vira projétil: fere quem encontra e se machuca se bater numa parede */
function voa(p: Player, e: Entity, dir: Vector3, d: number) {
  const dim = p.dimension;
  const bateu = new Set<string>([e.id]);
  let ant = { ...e.location };
  const passo = (k: number) => {
    if (!living(e)) return;
    // ele anda mais de um bloco por tick e voa alto: confere o trecho, só pela distância no chão
    const w = sub(e.location, ant), de = ant;
    const perto = [0, 0.5, 1].flatMap((f) => enemiesNear(dim, em(de, w.x * f, 0, w.z * f), 3.4, p).filter((o) => distXZ(o.location, em(de, w.x * f, 0, w.z * f)) < 1.9 && o.location.y - e.location.y < 1.6));
    ant = { ...e.location };
    const vel = 1.5 - k * 0.07;
    try {
      e.clearVelocity();
    } catch {}
    empurra(e, dir, vel, k < 3 ? 0.32 : k < 7 ? 0.12 : 0);
    if (k % 2 === 0) vfx(dim, "fio_aco", peito(e), dir, { rola: k * 50, tam: 0.6 });
    fx(dim, "fendas:smoke", peito(e), { color: [0.8, 0.82, 0.84, 0.5], count: 3, radius: 0.3, size: 0.35, speed: 0.2 });
    for (const o of perto) {
      if (bateu.has(o.id)) continue;
      bateu.add(o.id);
      if (!fere(p, o, d * 0.8, 26)) continue;
      jorro(o, ACO, 18);
      vfx(dim, "onda_aco", peito(o), dir, { tam: 0.45 });
      sound(dim, "random.anvil_land", o.location, 0.5, 1);
      system.run(() => living(o) && empurra(o, dir, 0.9, 0.35));
    }
    if (k > 1 && parede(e, dir, 1.4)) {
      vfx(dim, "onda_terra", peito(e), dir, { tam: 0.8 });
      fx(dim, "fendas:shards", peito(e), { color: PEDRA, count: 26, speed: 6, size: 0.16 });
      sound(dim, "random.explode", e.location, 0.6, 1.1);
      para(e);
      // o tranco do taco acabou de ferir: espera a proteção do jogo passar
      return depois(p, Math.max(1, 11 - k), () => living(e) && void fere(p, e, d * 0.7, 45));
    }
    if (k < 11) depois(p, 1, () => passo(k + 1));
  };
  passo(0);
}
def({
  id: "rebatida",
  name: "Rebatida",
  desc: "Acerta com a lâmina de prancha, e o inimigo sai voando uns 10 blocos: fere quem estiver no caminho e apanha de novo se bater numa parede. Chefes não voam, mas sentem mais.",
  st: 34,
  cd: 260,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("rebatida");
    playAct(p, "arte_rebatida");
    ocupa(p, 24);
    sound(dim, "item.trident.throw", p.location, 0.8, 0.6);
    depois(p, 11, () => {
      const { dir, alvo } = rumo(p);
      faixaDaTecnica(p, "arte_rebatida") || vfx(dim, "corte_aco", em(p.location, dir.x * 0.5, 1.1, dir.z * 0.5), dir, { rola: -8, tam: 1.45 });
      const L = leque(p, dir, 4.6, 0.5).sort((a, b) => (a.id === alvo?.id ? -9 : distXZ(a.location, p.location)) - (b.id === alvo?.id ? -9 : distXZ(b.location, p.location))).slice(0, 3);
      if (!L.length) return;
      flash(dim, em(p.location, dir.x * 2, 1.2, dir.z * 2), 12, 3);
      sound(dim, "random.anvil_land", p.location, 1, 0.8);
      sound(dim, "mob.irongolem.hit", p.location, 1, 0.7);
      L.forEach((e, i) => {
        const g = pesado(e);
        if (!fere(p, e, d * (g ? 1.6 : 1), g ? 50 : 30)) return;
        vfx(dim, "onda_aco", peito(e), dir, { tam: 0.7 });
        jorro(e, FAISCA, 24);
        // cada um sai num ângulo um pouco diferente
        const s = lado(dir, i ? (i % 2 ? 0.35 : -0.35) : 0);
        if (!g) depois(p, 2, () => voa(p, e, norm({ x: dir.x + s.x, y: 0, z: dir.z + s.z }), d));
      });
    });
    return true;
  },
});

// ======================= Enterro =======================
def({
  id: "enterro",
  name: "Enterro",
  desc: "Martela o inimigo com a lâmina de prancha e o prende no chão até a cintura por 4 s. Preso, ele não anda e sofre 25% a mais de todo mundo. Chefes ficam presos por 1 s.",
  st: 36,
  cd: 360,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("enterro");
    playAct(p, "arte_enterro");
    ocupa(p, 28);
    depois(p, 15, () => {
      const { dir, alvo } = rumo(p);
      const perto = alvo && living(alvo) && distXZ(alvo.location, p.location) < 4.6;
      const c = chao(dim, perto ? { ...alvo.location } : em(p.location, dir.x * 2.6, 0, dir.z * 2.6));
      faixaDaTecnica(p, "arte_enterro") || vfx(dim, "corte_aco", em(p.location, dir.x * 0.6, 1.3, dir.z * 0.6), dir, { rola: 90, tam: 1.3 });
      vfx(dim, "onda_terra", up(c, 0.06), dir, { tam: 1.2 });
      for (let i = 0; i < 4; i++) vfx(dim, "fenda_terra", up(chao(dim, roda(c, i * 1.57 + 0.4, 1.5)), 0.03), roda({ x: 0, y: 0, z: 0 }, i * 1.57 + 0.4, 1), { tam: 0.9 });
      fx(dim, "fendas:shards", up(c, 0.4), { color: TERRA, count: 36, speed: 8, size: 0.2 });
      flash(dim, up(c, 1), 12, 3);
      sound(dim, "mace.heavy_smash_ground", c, 1, 0.6);
      sound(dim, "dig.gravel", c, 1, 0.6);
      for (const e of enemiesNear(dim, c, 2.3, p)) {
        if (!fere(p, e, d, 40)) continue;
        const dura = pesado(e) ? 20 : 80;
        covas.set(e.id, now() + dura);
        vfx(dim, "picos_terra", chao(dim, e.location), dir, { tam: 0.65 });
        try {
          e.addEffect("slowness", dura, { amplifier: 9, showParticles: false });
        } catch {}
        const onde = { ...e.location };
        for (let k = 1; k < dura; k += 2)
          depois(p, k, () => {
            if (!living(e)) return;
            para(e);
            if (!pesado(e) && distXZ(e.location, onde) > 0.5) e.tryTeleport({ x: onde.x, y: e.location.y, z: onde.z });
            if (k % 12 === 1) fx(dim, "fendas:shards", up(e.location, 0.2), { color: TERRA, count: 4, speed: 2, size: 0.13, radius: 0.6 });
          });
        system.runTimeout(() => now() >= (covas.get(e.id) ?? 0) && covas.delete(e.id), dura + 1);
      }
    });
    return true;
  },
});

// ======================= Teimosia =======================
def({
  id: "teimosia",
  name: "Teimosia",
  desc: "Por 12 s, nada empurra você e todo dano cai 20%. Cada golpe que você leva deixa o seu próximo 25% mais forte, até o dobro.",
  st: 22,
  cd: 560,
  cast: (p) => {
    const dim = p.dimension;
    playAct(p, "arte_teimosia");
    ocupa(p, 20);
    depois(p, 12, () => {
      const meu = { ate: now() + 240, n: 0, ultimo: 0 };
      teimosos.set(p.id, meu);
      vfx(dim, "onda_sangue", up(p.location, 0.06), Z, { tam: 1 });
      vfx(dim, "onda_brasa", up(p.location, 1), rumo(p).dir, { tam: 0.6 });
      fx(dim, "fendas:embers", up(p.location, 1), { color: TEIMA, count: 20, radius: 0.8, size: 0.1 });
      flash(dim, up(p.location, 1), 11, 4);
      sound(dim, "mob.ravager.roar", p.location, 0.5, 1.2);
      for (let k = 5; k < 240; k += 5)
        depois(p, k, () => {
          if (teimosos.get(p.id) !== meu) return;
          // uma brasa por golpe guardado, girando no peito: dá para contar
          for (let i = 0; i < meu.n; i++) fx(p.dimension, "fendas:mote", roda(p.location, k * 0.2 + (i / meu.n) * TAU, 0.75, 1.15), { color: TEIMA, count: 1, size: 0.13, life: 0.35, speed: 0.05 });
          if (k % 15 === 0) fx(p.dimension, "fendas:embers", up(p.location, 0.6), { color: TEIMA, count: 1, radius: 0.5, size: 0.06 });
        });
      depois(p, 241, () => teimosos.get(p.id) === meu && teimosos.delete(p.id));
    });
    return true;
  },
});

// ======================= Horizonte =======================
def({
  id: "horizonte",
  name: "Horizonte",
  desc: "Mais de 1 s preparando, um corte só: acerta tudo à frente e aos lados até 8 blocos. Durante o preparo você não é empurrado e sofre 25% menos.",
  st: 50,
  cd: 480,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("horizonte");
    playAct(p, "arte_horizonte");
    ocupa(p, 40);
    sound(dim, "item.trident.return", p.location, 0.7, 0.4);
    for (let k = 2; k < 22; k += 4)
      depois(p, k, () => {
        fx(dim, "fendas:converge", up(p.location, 0.9), { color: ACO, radius: 3.4 - k * 0.08, life: 0.3, count: 22 });
        fx(dim, "fendas:shards", up(p.location, 0.1), { color: PEDRA, count: 3, speed: 1.5, size: 0.1, radius: 1.6 });
      });
    depois(p, 23, () => {
      const { dir } = rumo(p);
      const o = em(p.location, 0, 1.05, 0);
      // três luas do mesmo corte, cada uma mais longe
      vfx(dim, "corte_aco", o, dir, { rola: 3, tam: 1.5 });
      depois(p, 1, () => vfx(dim, "corte_aco", o, dir, { rola: 3, tam: 2.5 }));
      depois(p, 2, () => vfx(dim, "corte_aco", o, dir, { rola: 3, tam: 3.6 }));
      sound(dim, "item.trident.riptide_3", p.location, 1, 0.7);
    });
    depois(p, 25, () => {
      const { dir } = rumo(p);
      flash(dim, em(p.location, dir.x * 3, 1.2, dir.z * 3), 15, 4);
      sound(dim, "random.explode", p.location, 0.7, 1.4);
      const L = leque(p, dir, 8.4, -0.2);
      for (const e of L) {
        if (!fere(p, e, d, 45)) continue;
        jorro(e, ACO, 26);
        system.run(() => living(e) && empurra(e, norm(sub(e.location, p.location)), pesado(e) ? 0.2 : 0.8, 0.25));
      }
      // a linha fica no ar depois que o corte passou
      depois(p, 5, () => {
        vfx(dim, "risco_aco", em(p.location, dir.x * 5.5, 1.1, dir.z * 5.5), dir, { rola: 2, tam: 2.6 });
        for (const e of L.slice(0, 8)) if (e.isValid) vfx(dim, "risco_aco", peito(e), dir, { rola: 2, tam: 0.9 });
        sound(dim, "item.trident.hit", p.location, 0.8, 0.6);
      });
      for (let i = -3; i <= 3; i++) {
        const s = lado(dir, i * 1.7);
        const c = chao(dim, em(p.location, dir.x * (6 - Math.abs(i) * 0.7) + s.x, 0, dir.z * (6 - Math.abs(i) * 0.7) + s.z));
        fx(dim, "fendas:smoke", up(c, 0.2), { color: [0.75, 0.74, 0.7, 0.5], count: 3, radius: 0.6, size: 0.5, speed: 0.6 });
      }
    });
    return true;
  },
});

// ======================= Aríete =======================
def({
  id: "ariete",
  name: "Aríete",
  desc: "Encosta a ponta no inimigo e corre até 8 blocos empurrando. Se houver uma parede no caminho, o choque causa o dobro do dano e arrasa a postura.",
  st: 38,
  cd: 300,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("ariete");
    playAct(p, "arte_ariete");
    ocupa(p, 28);
    sound(dim, "mob.ravager.step", p.location, 1, 0.8);
    depois(p, 11, () => {
      const { dir } = rumo(p);
      const presos = new Map<string, Entity>();
      const bate = sequencia(p, "fisico", 9); // o primeiro contato fica guardado: o jogo engoliria o choque final
      let acabou = false;
      speedTrail(p, ACO, 12);
      vfx(dim, "broca_aco", em(p.location, dir.x * 1.4, 1.1, dir.z * 1.4), dir, { tam: 1.5 });
      vfx(dim, "onda_aco", em(p.location, dir.x, 1.1, dir.z), dir, { tam: 0.6 });
      const de = { ...p.location };
      const fim = (muro: boolean) => {
        if (acabou) return;
        acabou = true;
        const c = em(p.location, dir.x * 2.4, 0, dir.z * 2.4);
        para(p);
        for (const e of presos.values()) {
          if (!living(e) || !bate(e, d * (muro ? 1.6 : 0.6), muro ? 75 : 24, true)) continue;
          jorro(e, muro ? FAISCA : ACO, muro ? 34 : 16);
          if (!muro) system.run(() => living(e) && empurra(e, dir, pesado(e) ? 0.2 : 1.1, 0.35));
        }
        if (!muro || !presos.size) return;
        vfx(dim, "onda_terra", up(c, 1.1), dir, { tam: 1.2 });
        vfx(dim, "explosao", up(c, 1.1), dir, { tam: 0.8 });
        fx(dim, "fendas:shards", up(c, 1), { color: PEDRA, count: 44, speed: 8, size: 0.2 });
        flash(dim, up(c, 1), 14, 4);
        sound(dim, "random.explode", c, 1, 0.8);
        sound(dim, "random.anvil_land", c, 0.8, 0.6);
      };
      for (let k = 0; k <= 11; k++)
        depois(p, k + 1, () => {
          if (acabou) return;
          for (const e of leque(p, dir, 3.4, 0.6)) {
            if (presos.has(e.id)) continue;
            bate(e, d * 0.6, 20);
            presos.set(e.id, e);
            jorro(e, ACO, 12);
            sound(dim, "mob.irongolem.hit", e.location, 0.9, 0.9);
          }
          const foi = distXZ(p.location, de);
          // mede pela ponta: o inimigo preso bate antes do jogador
          const muro = [...presos.values()].some((e) => living(e) && parede(e, dir, 1.3)) || parede(p, dir, 1.5);
          if (muro || foi > 7.6 || k === 11 || [...presos.values()].some((e) => living(e) && pesado(e))) return fim(muro);
          salta(p, dir, Math.min(1.1, (8 - foi) * 0.5), 0.02);
          for (const e of presos.values()) {
            if (!living(e)) continue;
            const q = em(p.location, dir.x * 2.7, 0, dir.z * 2.7), w = sub(q, e.location);
            para(e);
            empurra(e, norm({ x: dir.x + w.x * 0.5, y: 0, z: dir.z + w.z * 0.5 }), Math.min(1.8, 1 + Math.max(0, w.x * dir.x + w.z * dir.z) * 0.5), 0.04);
          }
          if (k % 2) vfx(dim, "fio_aco", em(p.location, dir.x * 2.6, 1.1, dir.z * 2.6), dir, { rola: 90 + k * 20, tam: 0.6 });
          fx(dim, "fendas:shards", chao(dim, p.location), { color: PEDRA, count: 5, speed: 3, size: 0.12 });
        });
    });
    return true;
  },
});

// ======================= Epitáfio: Sete Palmos =======================
const propria = (id: string, name: string, desc: string, st: number, cd: number, cast: (p: Player, d: number) => void) =>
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
propria("sete_palmos", "Sete Palmos", "Crava a lápide no chão, e sete túmulos se erguem em volta do alvo, a até 11 blocos. Ninguém sai do círculo. No fim, uma lápide enorme sobe por baixo de todos.", 48, 480, (p, d) => {
  const dim = p.dimension;
  playAct(p, "gs_tumulo");
  ocupa(p, 44);
  sound(dim, "block.bell.hit", p.location, 1, 0.5);
  depois(p, 10, () => {
    const { c, dir } = lugar(p, 11, 4.5);
    const bate = sequencia(p, "gelo", 26);
    const a0 = Math.atan2(dir.z, dir.x);
    const o = chao(dim, em(p.location, dir.x * 1.3, 0, dir.z * 1.3));
    vfx(dim, "onda_espectro", up(o, 0.06), dir, { tam: 0.8 });
    fx(dim, "fendas:shards", up(o, 0.2), { color: PEDRA, count: 18, speed: 5, size: 0.15 });
    fx(dim, "fendas:circle", up(c, 0.05), { color: ESPECTRO, radius: 3.6, life: 1.4 });
    sound(dim, "mace.smash_ground", o, 1, 0.6);
    for (let i = 0; i < 7; i++)
      depois(p, i * 2, () => {
        const q = chao(dim, roda(c, a0 + (i / 7) * TAU, 3.5));
        vfx(dim, "lapide", q, norm({ x: c.x - q.x, y: 0, z: c.z - q.z }), { tam: 0.85 + (i % 3) * 0.1 });
        fx(dim, "fendas:shards", up(q, 0.2), { color: PEDRA, count: 10, speed: 4, size: 0.14 });
        fx(dim, "fendas:mist", up(q, 0.4), { color: [0.6, 0.95, 0.9, 0.35], count: 3, radius: 0.7 });
        sound(dim, "dig.deepslate", q, 0.9, 0.5 + i * 0.05);
      });
    for (let k = 3; k < 26; k++)
      depois(p, k, () => {
        for (const e of enemiesNear(dim, c, 4.4, p)) {
          if (k % 5 === 3 && bate(e, d * 0.08, 5)) fx(dim, "fendas:mote", peito(e), { color: ESPECTRO, count: 6, radius: 0.5, speed: 1 });
          const w = sub(c, e.location), l = Math.hypot(w.x, w.z);
          if (!pesado(e) && l > 1.6) system.run(() => living(e) && empurra(e, norm({ x: w.x, y: 0, z: w.z }), Math.min(0.6, l * 0.16), 0));
        }
      });
    for (const k of [8, 16]) depois(p, k, () => (vfx(dim, "onda_espectro", up(c, 0.08), dir, { tam: 1.5 }), sound(dim, "block.bell.hit", c, 0.8, 0.5)));
    depois(p, 26, () => {
      vfx(dim, "lapide", c, { x: -dir.x, y: 0, z: -dir.z }, { tam: 2.6 });
      vfx(dim, "pilar_espectro", c, dir, { tam: 1.3 });
      vfx(dim, "onda_espectro", up(c, 0.08), dir, { tam: 1.9 });
      fx(dim, "fendas:shards", up(c, 0.5), { color: PEDRA, count: 50, speed: 9, size: 0.22, radius: 1 });
      flash(dim, up(c, 1), 13, 5);
      sound(dim, "mace.heavy_smash_ground", c, 1, 0.5);
      sound(dim, "block.bell.hit", c, 1, 0.35);
      for (const e of enemiesNear(dim, c, 4, p)) {
        if (!bate(e, d * 0.85, 45)) continue;
        jorro(e, ESPECTRO, 24);
        system.run(() => living(e) && !pesado(e) && empurra(e, Z, 0, 0.95));
      }
    });
  });
});

// ======================= Sol Morto: Eclipse Total =======================
propria("eclipse_total", "Eclipse Total", "Ergue a espada e abre um sol negro a até 12 blocos. Ele puxa tudo a 7 blocos por quase 2 s. Quando a lâmina desce, ele cai junto.", 52, 520, (p, d) => {
  const dim = p.dimension;
  playAct(p, "gs_eclipse");
  ocupa(p, 54);
  fx(dim, "fendas:converge", up(p.location, 2.6), { color: COROA, radius: 2.4, life: 0.5, count: 44 });
  sound(dim, "beacon.power", p.location, 1, 0.4);
  depois(p, 12, () => {
    const { c, dir } = lugar(p, 12, 5.5);
    const bate = sequencia(p, "trevas", 34);
    const alto = up(c, 4.6);
    const sol = vfx(dim, "sol_negro", alto, dir, { tam: 1 });
    vfx(dim, "pilar_coroa", p.location, dir, { tam: 0.6 });
    fx(dim, "fendas:circle", up(c, 0.05), { color: COROA, radius: 5, life: 1.8 });
    sound(dim, "mob.warden.sonic_charge", alto, 0.9, 0.6);
    for (let k = 1; k < 34; k++)
      depois(p, k, () => {
        if (k % 3 === 0) fx(dim, "fendas:converge", up(c, 1.2), { color: k % 2 ? COROA : [0.25, 0.1, 0.12, 1], radius: 6 - k * 0.08, life: 0.35, count: 20 });
        if (k % 8 === 0) (vfx(dim, "onda_coroa", up(c, 0.06), dir, { tam: 2 - k * 0.035 }), flash(dim, up(c, 2), 13, 5), sound(dim, "mob.warden.heartbeat", c, 1, 0.7 + k * 0.01));
        for (const e of enemiesNear(dim, c, 7, p)) {
          if (k % 6 === 0) bate(e, d * 0.07, 4);
          const w = sub(c, e.location), l = Math.hypot(w.x, w.z);
          if (k % 2 && !pesado(e) && l > 0.9) system.run(() => living(e) && empurra(e, norm({ x: w.x, y: 0, z: w.z }), Math.min(0.7, 0.2 + l * 0.09), 0.02));
        }
      });
    for (let k = 29; k <= 34; k++)
      depois(p, k, () => {
        try {
          if (sol?.isValid) sol.teleport(up(c, 4.6 - ((k - 28) / 6) ** 2 * 3.6));
        } catch {}
      });
    depois(p, 34, () => {
      vfx(dim, "explosao", up(c, 1.4), dir, { tam: 2 });
      vfx(dim, "pilar_coroa", c, dir, { tam: 1.7 });
      vfx(dim, "onda_coroa", up(c, 0.08), dir, { tam: 2.2 });
      depois(p, 3, () => vfx(dim, "raios", up(c, 0.1), dir, { tam: 1.6 }));
      vfx(dim, "corte_coroa", em(p.location, dir.x * 0.6, 1.3, dir.z * 0.6), dir, { rola: 90, tam: 1.4 });
      fx(dim, "fendas:embers", up(c, 1), { color: COROA, count: 50, radius: 3, size: 0.14 });
      fx(dim, "fendas:burst", up(c, 1), { color: [1, 0.95, 0.8, 1], count: 44, speed: 10, size: 0.12 });
      flash(dim, up(c, 1), 15, 8);
      sound(dim, "random.explode", c, 1, 0.55);
      sound(dim, "mob.warden.sonic_boom", c, 0.7, 0.7);
      for (const e of enemiesNear(dim, c, 5.2, p)) {
        if (!bate(e, d * 0.95, 48)) continue;
        jorro(e, COROA, 28);
        system.run(() => living(e) && !pesado(e) && empurra(e, norm(sub(e.location, c)), 0.7, 0.5));
      }
    });
  });
});
