/**
 * Luvas de combate (0.13.48): cinco técnicas de boxe e luta, e o Soco a Vapor do Pistão.
 * O tema é corpo a corpo: emendar, erguer, rachar o chão, agarrar, aguentar.
 * Clipes em art/blockbench/build_player_luvas.py; efeitos luv_* no fim de scripts/gen_vfx.py.
 */
import { noCorpoDe, punhoDaLuva } from "../combat/assinatura";
import { PISTAO_ENG } from "../combat/punho";
import { Entity, EntityDamageCause, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, Ability, potencia } from "./abilities";
import { TAU, chao, depois, em, empurra, fere, ocupa, roda, rumo } from "./golpe_util";
import { leque, salta } from "./cinzas2";
import { jorro, sequencia } from "./cinzas4";
import { PROPRIAS, SKILLS } from "../build/memory";
import { weaponKind } from "../build/scaling";
import { hurtHooks } from "../combat/combat";
import { playAct } from "../combat/anim";
import { mao } from "../combat/golpes";
import { flash } from "../core/light";
import { RGBA, distXZ, enemiesNear, fx, living, log, norm, now, sound, sub, up } from "../core/util";
import { vfx } from "../core/vfx";
import { raioBloco } from "../core/raio";

const ACO: RGBA = [0.85, 0.92, 0.95, 1];
const TERRA: RGBA = [0.62, 0.48, 0.34, 1];
const PEDRA: RGBA = [0.55, 0.53, 0.5, 1];
const FAISCA: RGBA = [1, 0.8, 0.4, 1];
const VAPOR: RGBA = [0.94, 0.97, 0.98, 0.55];
const CIANO: RGBA = [0.45, 0.95, 1, 1];
const Z: Vector3 = { x: 0, y: 0, z: 1 };
const def = (a: Ability) => ABILITIES.set(a.id, a);
const dano = (id: string) => SKILLS[id].base * potencia();
const peito = (e: Entity) => up(e.location, 1);
const direita = (d: Vector3): Vector3 => ({ x: -d.z, y: 0, z: d.x });
/** chefes não sobem, não são agarrados nem empurrados */
const pesado = (e: Entity) => {
  try {
    return e.typeId === "minecraft:player" || ["fendas_boss", "fendas_miniboss", "boss"].some((f) => e.matches({ families: [f] }));
  } catch {
    return true;
  }
};
const para = (e: Entity) => {
  try {
    if (living(e)) e.clearVelocity();
  } catch {}
};
/** há bloco sólido entre os dois pontos? (na dúvida, há) */
function tapado(e: Entity, de: Vector3, ate: Vector3): boolean {
  const v = sub(ate, de), l = Math.hypot(v.x, v.y, v.z);
  if (l < 0.05) return false;
  try {
    return !!raioBloco(e.dimension, de, v, l, { includePassableBlocks: false, includeLiquidBlocks: false });
  } catch {
    return true;
  }
}
/** inimigos no leque, à vista, do mais perto ao mais longe; o alvo da mira vem primeiro */
function frente(p: Player, dir: Vector3, raio: number, cos: number, alvo?: Entity) {
  return leque(p, dir, raio, cos)
    .filter((e) => Math.abs(e.location.y - p.location.y) < 3.2 && !tapado(p, up(p.location, 1.3), peito(e)))
    .sort((a, b) => (a.id === alvo?.id ? -1 : distXZ(a.location, p.location)) - (b.id === alvo?.id ? -1 : distXZ(b.location, p.location)));
}
/** o impacto desenhado de um soco, um pouco para o lado de quem bate */
function estouro(p: Player, onde: Vector3, dir: Vector3, tam: number, rola = 0) {
  vfx(p.dimension, "luv_impacto", em(onde, -dir.x * 0.45, 0, -dir.z * 0.45), dir, { tam, rola });
  fx(p.dimension, "fendas:burst", onde, { color: rola % 2 ? FAISCA : ACO, count: 7, speed: 6, size: 0.08 });
}
const poeira = (p: Player, onde: Vector3, n: number) => fx(p.dimension, "fendas:smoke", up(onde, 0.2), { color: [0.74, 0.66, 0.54, 0.5], count: n, radius: 0.6, size: 0.45, speed: 0.6 });

// ======================= estados que duram =======================
const erguidos = new Map<string, { por: string; desde: number; ate: number }>(); // Gancho do Céu: inimigo erguido
const semQueda = new Map<string, number>(); // quem subiu junto não se machuca ao cair
const ossos = new Map<string, { ate: number; n: number; ultimo: number }>(); // Ossos de Ferro
const agarrados = new Map<string, string>(); // inimigo -> jogador que o segura
export const luvasTeste = { erguidos, ossos, agarrados, fala: false };
world.afterEvents.playerLeave.subscribe((ev) => {
  ossos.delete(ev.playerId);
  semQueda.delete(ev.playerId);
  for (const [k, v] of agarrados) if (v === ev.playerId) agarrados.delete(k);
});

const OSSOS_MAX = 5;
hurtHooks.push((ev) => {
  const t = now();
  const alvo = ev.hurtEntity;
  const quem = ev.damageSource.damagingEntity;
  const causa = ev.damageSource.cause;
  if (causa === EntityDamageCause.override || causa === EntityDamageCause.void || causa === EntityDamageCause.selfDestruct) return;
  if (alvo.typeId === "minecraft:player") {
    const p = alvo as Player;
    if (causa === EntityDamageCause.fall && t < (semQueda.get(p.id) ?? 0)) {
      ev.cancel = true;
      return;
    }
    const s = ossos.get(p.id);
    if (!s || t >= s.ate) return;
    ev.damage *= 0.8;
    if (!quem || quem.id === alvo.id) return;
    // nada tira o lutador do lugar: o empurrão chega um tick depois do dano
    system.run(() => {
      para(p);
      system.runTimeout(() => para(p), 2);
    });
    if (s.n >= OSSOS_MAX || t - s.ultimo < 8) return;
    const n = ++s.n;
    s.ultimo = t;
    system.run(() => {
      if (!p.isValid) return;
      vfx(p.dimension, "luv_couraca", p.location, Z, { tam: 0.85 + n * 0.05 });
      fx(p.dimension, "fendas:mote", up(p.location, 1), { color: ACO, count: 3 + n * 3, radius: 0.6, size: 0.1, speed: 0.6 });
      sound(p.dimension, "random.anvil_land", p.location, 0.35, 0.8 + n * 0.15);
    });
    return;
  }
  if (quem?.typeId !== "minecraft:player") return;
  const u = erguidos.get(alvo.id);
  if (u && u.por === quem.id && t > u.desde + 1) {
    erguidos.delete(alvo.id);
    if (t < u.ate) {
      ev.damage *= 1.4;
      system.run(() => {
        if (!living(alvo) || !quem.isValid) return;
        vfx(alvo.dimension, "luv_argola", peito(alvo), (quem as Player).getViewDirection(), { tam: 0.8 });
        jorro(alvo, FAISCA, 16);
        sound(alvo.dimension, "random.anvil_land", alvo.location, 0.6, 1.4);
      });
    }
  }
  const s = ossos.get(quem.id);
  if (!s || t >= s.ate || !s.n || causa !== EntityDamageCause.entityAttack || weaponKind(mao(quem as Player)) !== "gauntlet") return;
  const n = s.n;
  ev.damage *= 1 + 0.1 * n;
  // o golpe pode pegar vários no mesmo tick: todos recebem, e só depois a conta zera
  system.run(() => {
    s.n = 0;
    if (!living(alvo) || !quem.isValid) return;
    vfx(alvo.dimension, "luv_argola", peito(alvo), (quem as Player).getViewDirection(), { tam: 0.5 + n * 0.12 });
    jorro(alvo, ACO, 6 + n * 4);
  });
});

// ======================= Rajada =======================
def({
  id: "rajada",
  name: "Rajada",
  desc: "Seis socos rápidos em quem está à frente e, por fim, as duas mãos juntas, que empurram para longe. Chefes não são empurrados.",
  st: 28,
  cd: 200,
  cast: (p) => {
    const d = dano("rajada");
    const dim = p.dimension;
    playAct(p, "arte_rajada");
    ocupa(p, 34);
    const bate = sequencia(p, "fisico", 26);
    [5, 8, 11, 14, 17, 20].forEach((tick, i) =>
      depois(p, tick, () => {
        const { dir, alvo } = rumo(p);
        const s = direita(dir), l = i % 2 ? -0.35 : 0.35;
        const punho = em(p.location, dir.x * 1.7 + s.x * l, 1.15 + (i % 3) * 0.22, dir.z * 1.7 + s.z * l);
        const L = frente(p, dir, 3.5, 0.55, alvo).slice(0, 3);
        vfx(dim, "broca_aco", em(punho, -dir.x * 0.6, 0, -dir.z * 0.6), dir, { tam: 0.3 });
        sound(dim, "mob.irongolem.hit", p.location, 0.6, 1.3 + i * 0.07);
        if (!L.length) return estouro(p, punho, dir, 0.55, i * 37);
        L.forEach((e, k) => {
          if (!bate(e, d, 6)) return;
          if (k < 2) estouro(p, em(e.location, s.x * l * 0.7, 0.8 + (i % 3) * 0.35, s.z * l * 0.7), dir, k ? 0.6 : 0.85, i * 37);
        });
      }),
    );
    depois(p, 26, () => {
      const { dir, alvo } = rumo(p);
      const punhos = em(p.location, dir.x * 1.7, 1.15, dir.z * 1.7);
      estouro(p, punhos, dir, 1.6);
      vfx(dim, "luv_argola", punhos, dir, { tam: 1 });
      depois(p, 2, () => vfx(dim, "luv_argola", em(punhos, dir.x * 1.2, 0, dir.z * 1.2), dir, { tam: 1.4 }));
      vfx(dim, "onda_aco", up(chao(dim, em(p.location, dir.x * 1.6, 0, dir.z * 1.6)), 0.06), dir, { tam: 0.8 });
      poeira(p, chao(dim, p.location), 8);
      flash(dim, punhos, 11, 3);
      sound(dim, "mace.smash_air", p.location, 1, 1.1);
      for (const e of frente(p, dir, 3.8, 0.5, alvo)) {
        // duas mãos: vale por dois socos
        if (!bate(e, d * 2, 30)) continue;
        jorro(e, ACO, 20);
        if (!pesado(e)) system.run(() => living(e) && empurra(e, norm(sub(e.location, p.location)), 1.6, 0.4));
      }
    });
    return true;
  },
});

// ======================= Gancho do Céu =======================
def({
  id: "gancho_ceu",
  name: "Gancho do Céu",
  desc: "Um gancho de baixo para cima que leva você e o inimigo uns 3 blocos para o alto. Seu próximo golpe nele, se vier em até um segundo e meio, causa 40% a mais. Chefes não sobem, mas perdem muito mais postura.",
  st: 24,
  cd: 220,
  cast: (p) => {
    const d = dano("gancho_ceu");
    const dim = p.dimension;
    playAct(p, "arte_uppercut");
    ocupa(p, 16);
    sound(dim, "item.trident.throw", p.location, 0.7, 0.8);
    depois(p, 7, () => {
      const { dir, alvo } = rumo(p);
      const e = frente(p, dir, 3.6, 0.4, alvo)[0];
      const c = chao(dim, em(p.location, dir.x * 1.2, 0, dir.z * 1.2));
      vfx(dim, "luv_ascende", c, dir, { tam: 0.75 });
      vfx(dim, "funil_aco", c, dir, { tam: 0.7 });
      vfx(dim, "onda_terra", up(c, 0.06), dir, { tam: 0.7 });
      vfx(dim, "corte_aco", em(p.location, dir.x * 0.7, 1.4, dir.z * 0.7), dir, { rola: -90, tam: 0.9 });
      poeira(p, c, 10);
      sound(dim, "mob.breeze.wind_burst", c, 0.9, 1);
      // sobe junto, e a queda dessa altura não fere
      semQueda.set(p.id, now() + 60);
      salta(p, dir, 0.08, 0.68);
      if (!e) return;
      const g = pesado(e);
      if (!fere(p, e, d, g ? 75 : 25)) return;
      estouro(p, up(e.location, 1.3), dir, 1.4, 45);
      jorro(e, ACO, 18);
      flash(dim, peito(e), 11, 3);
      sound(dim, "random.anvil_land", e.location, 0.8, 1.2);
      if (g) return;
      erguidos.set(e.id, { por: p.id, desde: now(), ate: now() + 30 });
      system.run(() => {
        if (!living(e)) return;
        para(e);
        empurra(e, Z, 0, 0.7);
      });
      for (let k = 2; k <= 10; k += 2) depois(p, k, () => living(e) && fx(dim, "fendas:mote", e.location, { color: ACO, count: 4, radius: 0.5, size: 0.1, speed: 0.2 }));
    });
    return true;
  },
});

// ======================= Tremor =======================
/** uma onda de pedra que corre pelo chão até 8 blocos, um bloco por tick */
function ondaDePedra(p: Player, de: Vector3, dir: Vector3, d: number, ultima: boolean) {
  const dim = p.dimension;
  const bateu = new Set<string>();
  const s = direita(dir);
  let y = de.y;
  const passo = (k: number) => {
    const dist = k + 1;
    const q = chao(dim, { x: de.x + dir.x * dist, y, z: de.z + dir.z * dist });
    // parede ou penhasco: a onda morre ali
    if (Math.abs(q.y - y) > 1.6 || tapado(p, { x: q.x - dir.x, y: q.y + 0.6, z: q.z - dir.z }, up(q, 0.6))) return;
    y = q.y;
    if (k % 2) {
      vfx(dim, "luv_crista", q, dir, { tam: 0.8 + k * 0.05 });
      fx(dim, "fendas:shards", up(q, 0.3), { color: k % 4 === 1 ? TERRA : PEDRA, count: 8, speed: 5, size: 0.15, radius: 0.8 });
      if (k % 4 === 3) sound(dim, "dig.gravel", q, 0.9, 0.6);
    }
    for (const e of enemiesNear(dim, q, 3, p)) {
      if (bateu.has(e.id)) continue;
      const v = sub(e.location, de), ao = v.x * dir.x + v.z * dir.z, lado = Math.abs(v.x * s.x + v.z * s.z);
      if (ao > dist + 0.5 || ao < dist - 1.5 || lado > 1.7 || Math.abs(e.location.y - q.y) > 2) continue;
      bateu.add(e.id);
      if (!fere(p, e, d, 18)) continue;
      jorro(e, TERRA, 10);
      // só a última arremessa: as primeiras não podem tirar o inimigo do caminho das outras
      system.run(() => {
        if (!living(e) || pesado(e)) return;
        para(e);
        empurra(e, dir, ultima ? 0.8 : 0, ultima ? 0.45 : 0.22);
      });
    }
    if (k < 7) depois(p, 1, () => passo(k + 1));
  };
  passo(0);
}
def({
  id: "tremor",
  name: "Tremor",
  desc: "Crava os dois punhos no chão e solta três ondas de pedra para a frente, uma atrás da outra, até 8 blocos. A última joga para o alto.",
  st: 32,
  cd: 280,
  cast: (p) => {
    const d = dano("tremor");
    const dim = p.dimension;
    playAct(p, "arte_tremor");
    ocupa(p, 28);
    depois(p, 10, () => {
      const { dir } = rumo(p);
      const de = chao(dim, p.location);
      const c = chao(dim, em(p.location, dir.x * 1.2, 0, dir.z * 1.2));
      estouro(p, up(c, 0.5), dir, 1.3);
      vfx(dim, "onda_terra", up(c, 0.06), dir, { tam: 1.1 });
      vfx(dim, "fenda_terra", up(c, 0.03), dir, { tam: 1.3 });
      fx(dim, "fendas:shards", up(c, 0.3), { color: TERRA, count: 30, speed: 7, size: 0.18 });
      poeira(p, c, 12);
      sound(dim, "mace.heavy_smash_ground", c, 1, 0.7);
      for (let i = 0; i < 3; i++) {
        const sai = () => {
          if (i) sound(dim, "mace.smash_ground", c, 0.8, 0.7 + i * 0.1);
          // cada onda causa pouco mais da metade: as três somam o golpe inteiro e mais um pouco
          ondaDePedra(p, de, dir, d * 0.55, i === 2);
        };
        if (i) depois(p, i * 10, sai);
        else sai();
      }
    });
    return true;
  },
});

// ======================= Agarrão =======================
/** atordoado: lentidão forte (o passo pesado do próprio agarrão usa menos que isto) */
const atordoado = (p: Player) => (p.getEffect("slowness")?.amplifier ?? 0) >= 3;
/** o inimigo arremessado voa uns 9 blocos, fere quem encontra e se machuca ao cair */
function arremessa(p: Player, e: Entity, dir: Vector3, d: number) {
  const dim = p.dimension;
  const bateu = new Set<string>([e.id]);
  const de = { ...e.location };
  let ant = { ...e.location };
  const atinge = (o: Entity) => {
    bateu.add(o.id);
    const v0 = o.getComponent("minecraft:health")?.currentValue;
    const foi = fere(p, o, d * 0.8, 30);
    if (luvasTeste.fala) log("queda: atingiu outro", foi, "vida", v0, ">", o.getComponent("minecraft:health")?.currentValue);
    if (!foi) return;
    estouro(p, peito(o), dir, 0.9);
    system.run(() => living(o) && !pesado(o) && empurra(o, dir, 0.8, 0.35));
  };
  const cai = () => {
    if (!living(e)) return;
    para(e);
    const c = chao(dim, e.location);
    vfx(dim, "onda_terra", up(c, 0.06), dir, { tam: 1.2 });
    vfx(dim, "fenda_terra", up(c, 0.03), dir, { tam: 1.1 });
    vfx(dim, "picos_terra", c, dir, { tam: 0.6 });
    estouro(p, up(e.location, 0.6), dir, 1.5);
    fx(dim, "fendas:shards", up(c, 0.3), { color: TERRA, count: 30, speed: 7, size: 0.18 });
    poeira(p, c, 14);
    sound(dim, "mace.heavy_smash_ground", c, 1, 0.8);
    if (luvasTeste.fala) {
      const f = (q: Vector3) => `${q.x.toFixed(1)},${q.y.toFixed(1)},${q.z.toFixed(1)}`;
      log("queda: corpo", f(e.location), "chão", f(c), "já batidos", bateu.size, "| perto:", enemiesNear(dim, c, 6).map((o) => `${o.id === e.id ? "ELE" : bateu.has(o.id) ? "batido" : "outro"} ${f(o.location)} vida ${o.getComponent("minecraft:health")?.currentValue.toFixed(1)}`).join(" ; "));
    }
    for (const o of enemiesNear(dim, c, 3, p)) if (!bateu.has(o.id)) atinge(o);
    if (fere(p, e, d, 40)) jorro(e, ACO, 20);
  };
  /** fim do voo: despenca, e o impacto só conta no chão */
  const desce = (j: number) => {
    if (!living(e)) return;
    if (e.isOnGround || j >= 8) return cai();
    para(e);
    empurra(e, dir, 0, -0.9);
    depois(p, 1, () => desce(j + 1));
  };
  const passo = (k: number) => {
    if (!living(e)) return;
    const w = sub(e.location, ant), antes = ant;
    for (const f of [0, 0.5, 1]) {
      const q = em(antes, w.x * f, w.y * f, w.z * f);
      for (const o of enemiesNear(dim, q, 3.5, p)) if (!bateu.has(o.id) && distXZ(o.location, q) < 1.7 && q.y - o.location.y < 2.6 && o.location.y - q.y < 1.6) atinge(o);
    }
    ant = { ...e.location };
    const parede = k > 1 && tapado(e, up(e.location, 0.6), em(e.location, dir.x * 1.4, 0.6, dir.z * 1.4));
    if (parede || distXZ(e.location, de) > 8.2 || k >= 14) return desce(0);
    para(e);
    empurra(e, dir, Math.max(0.35, 1.3 - k * 0.06), k < 3 ? 0.28 : k < 6 ? 0.08 : -0.12);
    if (k % 2 === 0) vfx(dim, "fio_aco", peito(e), dir, { rola: k * 50, tam: 0.6 });
    fx(dim, "fendas:smoke", peito(e), { color: [0.8, 0.8, 0.8, 0.45], count: 3, radius: 0.3, size: 0.35, speed: 0.2 });
    depois(p, 1, () => passo(k + 1));
  };
  passo(0);
}
/** prende o inimigo à frente, ergue-o por cima do ombro e, no tick 20 do golpe, atira para trás */
function segura(p: Player, e: Entity, d: number) {
  const dim = p.dimension;
  agarrados.set(e.id, p.id);
  let meu = { ...e.location };
  const solta = () => void agarrados.delete(e.id);
  // sem `depois`: se o jogador sair no meio, o inimigo precisa ser solto mesmo assim
  const passo = (k: number) => {
    try {
      if (!living(e) || agarrados.get(e.id) !== p.id) return solta();
      if (!p.isValid || !living(p) || p.dimension.id !== e.dimension.id || atordoado(p)) return solta();
      const v = p.getViewDirection();
      const dir = norm({ x: v.x, y: 0, z: v.z });
      if (k >= 13) {
        solta();
        // o clipe joga por cima do ombro direito: o voo sai para trás, um pouco à direita
        const s = direita(dir);
        const ate = norm({ x: -dir.x + s.x * 0.35, y: 0, z: -dir.z + s.z * 0.35 });
        sound(dim, "item.trident.throw", p.location, 1, 0.5);
        vfx(dim, "corte_aco", up(p.location, 1.9), ate, { rola: 80, tam: 1.1 });
        return arremessa(p, e, ate, d);
      }
      // primeiro abraçado à frente, depois sobe por cima da cabeça
      const sobe = Math.max(0, (k - 5) / 7);
      const longe = 1.5 - sobe * 1.3;
      const q = em(p.location, dir.x * longe, 0.3 + sobe * 1.9, dir.z * longe);
      // nunca dentro de parede nem do outro lado dela
      if (!tapado(p, up(p.location, 1.2), up(q, 0.3)) && e.tryTeleport(q, { checkForBlocks: true, keepVelocity: false })) meu = q;
      else e.tryTeleport(meu, { checkForBlocks: true });
      para(e);
      e.addEffect("slowness", 10, { amplifier: 9, showParticles: false });
      e.addEffect("weakness", 10, { amplifier: 9, showParticles: false });
      if (k % 4 === 0) fx(dim, "fendas:mote", up(q, 0.8), { color: ACO, count: 5, radius: 0.5, size: 0.09, speed: 0.4 });
      system.runTimeout(() => passo(k + 1), 1);
    } catch (err) {
      solta();
      log("agarrão falhou", String(err));
    }
  };
  passo(0);
}
def({
  id: "agarrao",
  name: "Agarrão",
  desc: "Agarra um inimigo à sua frente, ergue e arremessa por cima do ombro, uns 6 blocos para trás. Quem estiver onde ele cai também se fere. Chefes não podem ser agarrados: levam uma cabeçada que arrasa a postura.",
  st: 34,
  cd: 320,
  cast: (p) => {
    const d = dano("agarrao");
    const dim = p.dimension;
    playAct(p, "arte_agarra");
    ocupa(p, 30);
    depois(p, 7, () => {
      const { dir, alvo } = rumo(p);
      const e = frente(p, dir, 3.4, 0.45, alvo).find((x) => !agarrados.has(x.id));
      if (!e) return void sound(dim, "mob.irongolem.throw", p.location, 0.5, 1.4);
      estouro(p, up(e.location, 1.2), dir, 0.9, 90);
      sound(dim, "mob.irongolem.throw", e.location, 1, 0.8);
      if (pesado(e)) {
        if (!fere(p, e, d, 80)) return;
        estouro(p, up(e.location, 1.6), dir, 1.7);
        vfx(dim, "luv_argola", up(e.location, 1.6), dir, { tam: 1.2 });
        vfx(dim, "onda_terra", up(chao(dim, p.location), 0.06), dir, { tam: 0.8 });
        jorro(e, FAISCA, 24);
        flash(dim, peito(e), 12, 3);
        sound(dim, "random.anvil_land", e.location, 1, 0.7);
        return;
      }
      p.addEffect("slowness", 14, { amplifier: 2, showParticles: false });
      segura(p, e, d);
    });
    return true;
  },
});

// ======================= Ossos de Ferro =======================
def({
  id: "ossos_ferro",
  name: "Ossos de Ferro",
  desc: "Por 8 s, nada empurra você nem interrompe seus golpes, e todo dano cai 20%. Cada golpe que você leva deixa seu próximo soco 10% mais forte, até 50%.",
  st: 22,
  cd: 500,
  cast: (p) => {
    const dim = p.dimension;
    playAct(p, "arte_ossos");
    ocupa(p, 20);
    depois(p, 10, () => {
      const meu = { ate: now() + 160, n: 0, ultimo: 0 };
      ossos.set(p.id, meu);
      const v = p.getViewDirection();
      const dir = norm({ x: v.x, y: 0, z: v.z });
      const punhos = em(p.location, dir.x * 0.9, 1.3, dir.z * 0.9);
      estouro(p, punhos, dir, 1);
      vfx(dim, "luv_argola", punhos, dir, { tam: 0.8 });
      vfx(dim, "luv_couraca", p.location, dir, { tam: 1.1 });
      vfx(dim, "onda_aco", up(p.location, 0.06), dir, { tam: 0.9 });
      vfx(dim, "luv_ascende", p.location, dir, { tam: 0.55 });
      flash(dim, punhos, 10, 3);
      sound(dim, "random.anvil_use", p.location, 0.8, 0.7);
      for (let k = 5; k < 160; k += 5)
        depois(p, k, () => {
          if (ossos.get(p.id) !== meu) return;
          // uma conta de aço por golpe guardado, girando na cintura: dá para contar
          for (let i = 0; i < meu.n; i++) fx(p.dimension, "fendas:mote", roda(p.location, k * 0.2 + (i / meu.n) * TAU, 0.75, 0.9), { color: ACO, count: 1, size: 0.13, life: 0.35, speed: 0.05 });
          if (k % 40 === 0) vfx(p.dimension, "luv_couraca", p.location, Z, { tam: 0.8 });
        });
      depois(p, 161, () => ossos.get(p.id) === meu && ossos.delete(p.id));
    });
    return true;
  },
});

// ======================= Pistão: Soco a Vapor =======================
ABILITIES.set("soco_vapor", {
  id: "soco_vapor",
  name: "Soco a Vapor",
  desc: "A máquina do braço carrega, e o soco solta uma explosão de vapor em cone, até 7 blocos. O alvo principal leva tudo; os outros, 60%. O coice joga você um pouco para trás.",
  st: 45,
  cd: 420,
  cast: (p) => {
    const d = PROPRIAS.soco_vapor.base * potencia();
    const dim = p.dimension;
    playAct(p, "gl_pistao");
    ocupa(p, 36);
    /** onde está a engrenagem do antebraço no tick `k` da carga (punho.ts) */
    const braco = (k: number) => {
      const v = p.getViewDirection();
      return { dir: norm({ x: v.x, y: 0, z: v.z }), q: noCorpoDe(p, PISTAO_ENG[Math.min(k, PISTAO_ENG.length - 1)]) };
    };
    let engrenagem: Entity | undefined;
    depois(p, 1, () => {
      const { q, dir } = braco(1);
      engrenagem = vfx(dim, "luv_engrenagem", q, dir, { tam: 1 });
      sound(dim, "tile.piston.in", p.location, 1, 0.6);
    });
    // a engrenagem acompanha o braço a cada tick
    for (let k = 2; k <= 21; k++)
      depois(p, k, () => {
        try {
          if (engrenagem?.isValid) engrenagem.teleport(braco(k).q);
        } catch {}
      });
    for (let k = 2; k <= 20; k += 2)
      depois(p, k, () => {
        const { q, dir } = braco(k);
        if (k % 6 === 2 && k < 18) vfx(dim, "luv_vapor", em(q, -dir.x * 0.5, 0.1, -dir.z * 0.5), dir, { tam: 0.5 + k * 0.02 });
        fx(dim, "fendas:smoke", q, { color: VAPOR, count: 2 + (k >> 2), radius: 0.25, size: 0.3, speed: 0.8 });
        fx(dim, "fendas:mote", q, { color: CIANO, count: 1 + (k >> 2), radius: 0.3, size: 0.06 + k * 0.004, speed: 0.3 });
        if (k % 4 === 0) sound(dim, "random.fizz", q, 0.4, 0.8 + k * 0.04);
        if (k === 12 || k === 18) flash(dim, q, 5 + (k >> 2), 3);
      });
    depois(p, 22, () => {
      const { dir, alvo } = rumo(p);
      const boca = punhoDaLuva(p, "gl_pistao")!;
      const L = frente(p, dir, 7.2, 0.78, alvo);
      try {
        if (engrenagem?.isValid) engrenagem.remove();
      } catch {}
      vfx(dim, "luv_jato_vapor", boca, dir, { tam: 1 });
      vfx(dim, "luv_impacto_vapor", boca, dir, { tam: 1.7 });
      [1.2, 3.2, 5.4].forEach((r, i) => depois(p, 1 + i * 2, () => vfx(dim, "luv_argola_vapor", em(boca, dir.x * r, 0, dir.z * r), dir, { tam: 0.8 + i * 0.45 })));
      [2.5, 4.5, 6.3].forEach((r, i) => depois(p, i + 1, () => vfx(dim, "luv_vapor", em(boca, dir.x * r, -0.3, dir.z * r), dir, { tam: 1 + i * 0.3 })));
      vfx(dim, "onda_aco", up(chao(dim, p.location), 0.06), dir, { tam: 0.8 });
      fx(dim, "fendas:smoke", em(boca, dir.x * 2, 0, dir.z * 2), { color: VAPOR, count: 24, radius: 1.6, size: 0.6, speed: 2.5 });
      fx(dim, "fendas:burst", boca, { color: CIANO, count: 28, speed: 9, size: 0.1 });
      flash(dim, em(boca, dir.x * 2, 0, dir.z * 2), 14, 4);
      sound(dim, "random.explode", p.location, 0.8, 1.3);
      sound(dim, "tile.piston.out", p.location, 1, 0.6);
      sound(dim, "random.fizz", p.location, 1, 0.5);
      L.forEach((e, i) => {
        if (!fere(p, e, i ? d * 0.6 : d, i ? 25 : 55)) return;
        if (!i) vfx(dim, "luv_impacto_vapor", em(e.location, -dir.x * 0.45, 1.1, -dir.z * 0.45), dir, { tam: 1.3 });
        jorro(e, i ? ACO : CIANO, i ? 10 : 24);
        if (!pesado(e)) system.run(() => living(e) && empurra(e, norm(sub(e.location, p.location)), i ? 0.7 : 1.3, 0.35));
      });
      // o coice
      salta(p, { x: -dir.x, y: 0, z: -dir.z }, 0.65, 0.12);
    });
    return true;
  },
});
