/**
 * Katana (0.13.33): seis Cinzas e a técnica da Noctâmbula. O tema é o intervalo entre o corte e o efeito dele.
 * Clipes em art/blockbench/build_player_cinzas4.py.
 */
import { Entity, EntityDamageCause, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, Ability, potencia } from "./abilities";
import { chao, depois, em, fere, ocupa, rumo } from "./golpe_util";
import { salta } from "./cinzas2";
import { jorro, tipado } from "./cinzas4";
import { PROPRIAS, SKILLS } from "../build/memory";
import { bonusArma, weaponKind } from "../build/scaling";
import { hurtHooks } from "../combat/combat";
import { lastAct, playAct } from "../combat/anim";
import { impactoDe, mao } from "../combat/golpes";
import { launch, rebate } from "../combat/projectiles";
import { getRT, maxSt } from "../combat/state";
import { speedTrail } from "../combat/trails";
import { getData } from "../core/data";
import { flash } from "../core/light";
import { RGBA, distXZ, enemiesNear, fx, health, living, mul, msg, norm, now, sound, sub, up } from "../core/util";
import { Vfx, vfx } from "../core/vfx";

const ACO: RGBA = [0.85, 0.92, 0.95, 1];
const SANGUE: RGBA = [1, 0.28, 0.24, 1];
const FLOR: RGBA = [1, 0.62, 0.8, 1];
const AGUA: RGBA = [0.5, 0.86, 1, 1];
const NOITE: RGBA = [0.5, 0.68, 1, 1];
const BRANCO: RGBA = [1, 1, 1, 1];
const Z: Vector3 = { x: 0, y: 0, z: 1 };
const def = (a: Ability) => ABILITIES.set(a.id, a);
const dano = (id: string) => SKILLS[id].base * potencia();
const peito = (e: Entity) => up(e.location, 1);
const acaso = () => Math.random() * 180 - 90;
const lado = (): Vector3 => {
  const a = Math.random() * 6.283;
  return { x: Math.cos(a), y: 0, z: Math.sin(a) };
};
const larga = (v: Entity | undefined) => {
  try {
    if (v?.isValid) v.remove();
  } catch {}
};

// ======================= estados que duram =======================
const agua = new Map<string, { ate: number; n: number }>(); // Água Corrente
const pacto = new Map<string, { ate: number; dano: number; golpe: number }>(); // Pacto Rubro
const desvio = new Map<string, number>(); // Corta-Flechas
/** cortes de katana que ainda não abriram: inimigo -> quem fez, quantos, até quando */
const fios = new Map<string, { e: Entity; dono: string; n: number; ate: number }>();
export const cinzas5Teste = { agua, pacto, desvio, fios };
world.afterEvents.playerLeave.subscribe((ev) => [agua, pacto, desvio].forEach((m) => m.delete(ev.playerId)));

const AGUA_MAX = 8;
hurtHooks.push((ev) => {
  const t = now();
  const alvo = ev.hurtEntity;
  const causa = ev.damageSource.cause;
  if (alvo.typeId === "minecraft:player") {
    if (causa === EntityDamageCause.projectile && t < (desvio.get(alvo.id) ?? 0)) {
      ev.cancel = true; // a flecha que chegou entre um tick e outro
      return;
    }
    const a = agua.get(alvo.id);
    if (a && a.n && ev.damage > 0 && ev.damageSource.damagingEntity) {
      a.n = 0;
      system.run(() => alvo.isValid && fx(alvo.dimension, "fendas:burst", up(alvo.location, 1), { color: AGUA, count: 16, speed: 4, size: 0.08 }));
    }
    return;
  }
  const quem = ev.damageSource.damagingEntity;
  if (quem?.typeId !== "minecraft:player" || causa !== EntityDamageCause.entityAttack) return;
  const p = quem as Player;
  const a = agua.get(p.id);
  if (a && t < a.ate) {
    ev.damage *= 1 + 0.05 * a.n;
    a.n = Math.min(AGUA_MAX, a.n + 1);
    const n = a.n;
    system.run(() => {
      if (!p.isValid) return;
      const r = getRT(p);
      r.st = Math.min(maxSt(getData(p)), r.st + 7);
      if (alvo.isValid) fx(alvo.dimension, "fendas:mote", peito(alvo), { color: AGUA, count: 2 + n, radius: 0.5, speed: 0.9 });
      if (n === AGUA_MAX) sound(p.dimension, "block.amethyst_block.chime", p.location, 0.5, 1.6);
    });
  }
  if (weaponKind(mao(p)) !== "katana") return;
  if (fios.size > 120) for (const [k, f] of fios) if (t >= f.ate || !f.e.isValid) fios.delete(k);
  const f = fios.get(alvo.id);
  if (f && f.dono === p.id && t < f.ate) {
    f.n = Math.min(8, f.n + 1);
    f.ate = t + 200;
  } else fios.set(alvo.id, { e: alvo, dono: p.id, n: 1, ate: t + 200 });
});

// ======================= Saque do Relâmpago =======================
def({
  id: "saque_relampago",
  name: "Saque do Relâmpago",
  desc: "Embainha, respira e atravessa até 8 blocos num passo só. Meio segundo depois, o corte abre em todos por quem você passou.",
  st: 34,
  cd: 280,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("saque_relampago");
    playAct(p, "arte_saque");
    ocupa(p, 26);
    fx(dim, "fendas:converge", up(p.location, 0.9), { color: ACO, radius: 2.2, life: 0.4, count: 36 });
    sound(dim, "item.trident.return", p.location, 0.6, 0.6);
    depois(p, 10, () => {
      const { dir } = rumo(p);
      const de = { ...p.location };
      const pegos = new Set<Entity>();
      salta(p, dir, 2.3, 0.06);
      speedTrail(p, ACO, 8);
      vfx(dim, "onda_aco", up(de, 0.06), dir, { tam: 0.8 });
      sound(dim, "item.trident.riptide_2", de, 0.8, 1.7);
      flash(dim, up(de, 1), 13, 3);
      let ant = de;
      for (let k = 1; k <= 7; k++)
        depois(p, k, () => {
          // o passo é mais rápido que um corpo: confere o trecho inteiro entre um tick e outro
          const v = sub(p.location, ant);
          for (const f of [0.33, 0.66, 1]) for (const e of enemiesNear(dim, em(ant, v.x * f, 0, v.z * f), 1.9)) pegos.add(e);
          ant = { ...p.location };
          // o chão freia: o impulso se renova até completar os 8 blocos
          const falta = 8 - distXZ(ant, de);
          if (falta > 0.8 && k < 7) salta(p, dir, Math.min(1.7, falta * 0.5), 0.02);
          else
            try {
              p.clearVelocity();
            } catch {}
        });
      depois(p, 2, () => vfx(dim, "corte_aco", em(p.location, 0, 1, 0), dir, { rola: 4, tam: 1.35 }));
      depois(p, 11, () => {
        sound(dim, "random.click", p.location, 1, 1.8);
        for (const e of pegos) {
          if (!living(e)) continue;
          vfx(dim, "risco_aco", peito(e), dir, { rola: 12, tam: 1.3 });
          vfx(dim, "risco_aco", peito(e), { x: -dir.z, y: 0, z: dir.x }, { rola: -18, tam: 1 });
          if (!fere(p, e, d, 22)) continue;
          jorro(e, ACO, 26);
          sound(dim, "item.trident.hit", e.location, 1, 1.3);
        }
      });
    });
    return true;
  },
});

// ======================= Flores de Aço =======================
def({
  id: "flores_aco",
  name: "Flores de Aço",
  desc: "Um só gesto, e dez cortes florescem sozinhos em volta do alvo, até 9 blocos longe. Dano arcano: a Inteligência também aumenta.",
  st: 38,
  cd: 380,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("flores_aco") * (1 + bonusArma(p, { int: "B" }));
    playAct(p, "arte_flores");
    ocupa(p, 32);
    const { dir, alvo } = rumo(p);
    fx(dim, "fendas:converge", up(p.location, 1), { color: FLOR, radius: 2, life: 0.3, count: 28 });
    depois(p, 8, () => {
      const perto = alvo && living(alvo) && distXZ(alvo.location, p.location) <= 9;
      const c = chao(dim, perto ? { ...alvo.location } : em(p.location, dir.x * 5, 0, dir.z * 5));
      const soma = new Map<string, number>();
      const bate = (e: Entity, v: number, post: number) => {
        // meio segundo de proteção do jogo: cada corte manda a soma até ali
        const n = (soma.get(e.id) ?? 0) + v;
        soma.set(e.id, n);
        return tipado(p, e, n, "arcano", post);
      };
      vfx(dim, "corte_flor", em(p.location, dir.x * 0.5, 1.2, dir.z * 0.5), dir, { rola: 60, tam: 1.1 });
      fx(dim, "fendas:circle", up(c, 0.06), { color: FLOR, radius: 3, life: 1.1 });
      sound(dim, "item.trident.throw", p.location, 1, 1.4);
      for (let i = 0; i < 10; i++)
        depois(p, 2 + i * 2, () => {
          if (i === 5) soma.clear();
          const a = i * 2.4, r = 0.4 + (i % 3) * 0.7;
          vfx(dim, i % 3 ? "risco_flor" : "risco_aco", em(c, Math.cos(a) * r, 0.7 + (i % 4) * 0.35, Math.sin(a) * r), lado(), { rola: acaso(), tam: 1.2 + (i % 2) * 0.35 });
          sound(dim, "item.trident.hit", c, 0.45, 1.4 + (i % 5) * 0.12);
          for (const e of enemiesNear(dim, c, 3.1)) {
            if (!bate(e, d, 3)) continue;
            fx(dim, "fendas:burst", peito(e), { color: FLOR, count: 5, speed: 4, size: 0.07 });
            system.run(() => {
              try {
                if (living(e)) e.clearVelocity();
              } catch {}
            });
          }
        });
      depois(p, 22, () => {
        // a espada entra na bainha
        sound(dim, "random.click", p.location, 1, 1.6);
        vfx(dim, "petalas", up(c, 1.4), dir, { tam: 1.35 });
        vfx(dim, "petalas", up(c, 1), { x: dir.z, y: 0, z: -dir.x }, { tam: 0.9 });
        flash(dim, up(c, 1), 13, 4);
        soma.clear();
        depois(p, 5, () => {
          for (const e of enemiesNear(dim, c, 3.3)) if (bate(e, d * 4, 20)) jorro(e, FLOR, 24);
          sound(dim, "block.amethyst_block.chime", c, 1, 1.2);
        });
      });
    });
    return true;
  },
});

// ======================= Água Corrente =======================
def({
  id: "agua_corrente",
  name: "Água Corrente",
  desc: "Por 12 s, cada acerto devolve stamina e fortalece o próximo em 5%, até 40%. Se um inimigo acertar você, a conta recomeça.",
  st: 18,
  cd: 520,
  cast: (p) => {
    const dim = p.dimension;
    playAct(p, "arte_fluxo");
    ocupa(p, 18);
    sound(dim, "random.splash", p.location, 0.5, 1.5);
    depois(p, 10, () => {
      agua.set(p.id, { ate: now() + 240, n: 0 });
      vfx(dim, "onda_mar", up(p.location, 0.06), Z, { tam: 1 });
      vfx(dim, "funil_mar", p.location, Z, { tam: 0.5 });
      sound(dim, "block.amethyst_block.resonate", p.location, 0.9, 1.4);
      for (let k = 6; k < 240; k += 6)
        depois(p, k, () => {
          const a = agua.get(p.id);
          if (!a || now() >= a.ate) return;
          const g = k * 0.45;
          for (const s of [0, Math.PI]) fx(dim, "fendas:mote", em(p.location, Math.cos(g + s) * 0.8, 0.4 + (a.n / AGUA_MAX) * 0.9, Math.sin(g + s) * 0.8), { color: AGUA, count: 1 + Math.floor(a.n / 3), size: 0.07, life: 0.6, speed: 0.2 });
        });
      depois(p, 241, () => now() >= (agua.get(p.id)?.ate ?? 0) && agua.delete(p.id));
    });
    return true;
  },
});

// ======================= Pacto Rubro =======================
/** lâmina de sangue que segue o corte */
function sangra(p: Player, d: number) {
  const dim = p.dimension;
  const { dir } = rumo(p);
  const o = em(p.location, dir.x * 1.6, 1, dir.z * 1.6);
  const rola = Math.random() < 0.5 ? 16 : -16;
  const v = vfx(dim, "lamina_sangue", o, dir, { rola, tam: 0.8 });
  launch({
    dim, pos: o, vel: mul(dir, 1.1), owner: p, ttl: 7, radius: 1.3, particle: "", hits: "inimigos", pierce: true,
    trail: (q) => {
      try {
        if (v?.isValid) v.teleport(q);
      } catch {}
      fx(dim, "fendas:embers", q, { color: SANGUE, count: 2, radius: 0.8, size: 0.08 });
    },
    onHit: (q, e) => {
      if (!e || !living(e)) return;
      // o golpe da espada acabou de ferir quem está perto: espera a proteção do jogo passar
      system.runTimeout(() => {
        if (!p.isValid || !living(e) || !tipado(p, e, d, "trevas", 4)) return;
        vfx(dim, "risco_sangue", peito(e), dir, { rola: acaso(), tam: 0.8 });
        jorro(e, SANGUE, 9);
      }, distXZ(e.location, p.location) < 4.4 ? 10 : 1);
    },
  });
  system.runTimeout(() => larga(v), 8);
}
def({
  id: "pacto_rubro",
  name: "Pacto Rubro",
  desc: "Paga 15% da vida que você tem agora. Por 12 s, cada golpe solta uma lâmina de sangue que voa 8 blocos e atravessa os inimigos.",
  st: 22,
  cd: 560,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("pacto_rubro");
    playAct(p, "arte_rubra");
    ocupa(p, 20);
    for (let k = 4; k < 11; k += 2) depois(p, k, () => fx(dim, "fendas:embers", up(p.location, 1.2), { color: SANGUE, count: 5, radius: 0.6, size: 0.08 }));
    depois(p, 12, () => {
      const h = health(p);
      if (h) h.setCurrentValue(Math.max(1, h.currentValue * 0.85));
      vfx(dim, "onda_sangue", up(p.location, 0.06), Z, { tam: 1.1 });
      vfx(dim, "pilar_sangue", p.location, Z, { tam: 0.55 });
      jorro(p, SANGUE, 22);
      sound(dim, "mob.warden.heartbeat", p.location, 1, 1);
      const meu = { ate: now() + 240, dano: d, golpe: getRT(p).golpe };
      pacto.set(p.id, meu);
      const olha = system.runInterval(() => {
        if (!p.isValid || now() >= meu.ate || pacto.get(p.id) !== meu || weaponKind(mao(p)) !== "katana") {
          system.clearRun(olha);
          if (pacto.get(p.id) === meu) pacto.delete(p.id);
          return;
        }
        if (now() % 5 === 0) fx(p.dimension, "fendas:embers", up(p.location, 1), { color: SANGUE, count: 1, radius: 0.6, size: 0.07 });
        const g = getRT(p).golpe;
        if (g === meu.golpe) return;
        meu.golpe = g;
        depois(p, Math.max(1, impactoDe(lastAct.get(p.id) ?? "") - 1), () => sangra(p, d));
      }, 1);
    });
    return true;
  },
});

// ======================= Último Clique =======================
def({
  id: "ultimo_clique",
  name: "Último Clique",
  desc: "Seus cortes de katana ficam guardados no inimigo, até 8. Ao embainhar, todos abrem de uma vez, em quem estiver a até 20 blocos.",
  st: 24,
  cd: 240,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("ultimo_clique");
    playAct(p, "arte_embainha");
    ocupa(p, 24);
    depois(p, 5, () => {
      const { dir } = rumo(p);
      vfx(dim, "fio_aco", em(p.location, 0, 0.9, 0), dir, { rola: -30, tam: 0.8 });
      sound(dim, "item.trident.throw", p.location, 0.7, 1.5);
    });
    depois(p, 16, () => {
      sound(dim, "random.click", p.location, 1, 2);
      sound(dim, "item.trident.return", p.location, 0.7, 1.8);
      const t = now();
      let achou = false;
      for (const [k, f] of [...fios]) {
        if (f.dono !== p.id) continue;
        fios.delete(k);
        if (t >= f.ate || !living(f.e) || f.e.dimension.id !== dim.id || distXZ(f.e.location, p.location) > 20) continue;
        achou = true;
        const n = f.n, e = f.e;
        for (let i = 0; i < n; i++)
          depois(p, 1 + Math.floor(i / 2), () => {
            if (e.isValid) vfx(dim, i % 3 === 2 ? "risco_sangue" : "risco_aco", up(e.location, 0.5 + (i % 4) * 0.4), lado(), { rola: acaso(), tam: 0.9 + n * 0.05 });
          });
        depois(p, 4, () => {
          if (!living(e) || !fere(p, e, d * n, 5 * n)) return;
          jorro(e, SANGUE, 8 + n * 5);
          sound(dim, "item.trident.hit", e.location, 1, 1.5 - n * 0.06);
          if (n >= 6) vfx(dim, "onda_sangue", peito(e), Z, { tam: 0.5 });
          if (n >= 6) flash(dim, peito(e), 12, 3);
        });
        fios.delete(k);
      }
      if (!achou) msg(p, "§7Nenhum corte guardado. Acerte com a katana antes de embainhar.");
    });
    return true;
  },
});

// ======================= Corta-Flechas =======================
function devolve(p: Player, d: number, pos: Vector3, dono?: Entity) {
  const dim = p.dimension;
  const alvo = dono && living(dono) && dono.typeId !== "minecraft:player" ? dono : rumo(p).alvo;
  const v = alvo ? norm(sub(peito(alvo), pos)) : rumo(p).dir;
  vfx(dim, "risco_aco", pos, v, { rola: acaso(), tam: 0.55 });
  fx(dim, "fendas:burst", pos, { color: BRANCO, count: 12, speed: 6, size: 0.07 });
  sound(dim, "random.anvil_land", pos, 0.35, 2);
  launch({
    dim, pos, vel: mul(v, 1.7), owner: p, ttl: 24, radius: 0.7, particle: "", hits: "inimigos",
    trail: (q) => fx(dim, "fendas:streak", q, { color: ACO, dir: v, radius: 0.5, size: 0.14, life: 0.2 }),
    onHit: (q, e) => {
      fx(dim, "fendas:burst", q, { color: ACO, count: 14, speed: 5, size: 0.08 });
      if (e && living(e)) tipado(p, e, d, "distancia", 12);
    },
  });
}
def({
  id: "corta_flechas",
  name: "Corta-Flechas",
  desc: "Por quase 2 s, a lâmina desenha oitos à frente e devolve flechas e tiros a quem os disparou. Golpes de perto ainda ferem.",
  st: 26,
  cd: 240,
  cast: (p) => {
    const dim = p.dimension;
    const d = dano("corta_flechas");
    playAct(p, "arte_desvia");
    ocupa(p, 40);
    desvio.set(p.id, now() + 40);
    for (let k = 1; k <= 38; k++)
      depois(p, k, () => {
        rebate(p, 2.6, (q, dono) => devolve(p, d, q, dono));
        for (const e of dim.getEntities({ location: up(p.location, 1), maxDistance: 4.5 })) {
          const tiro = e.getComponent("minecraft:projectile");
          if (!tiro || e.typeId === "minecraft:fishing_hook") continue;
          const dono = tiro.owner;
          if (dono?.typeId === "minecraft:player") continue; // flecha de amigo passa
          const q = { ...e.location };
          const vel = e.getVelocity();
          if (Math.hypot(vel.x, vel.y, vel.z) < 0.15) continue; // cravada no chão
          e.remove();
          devolve(p, d, q, dono);
        }
        if (k % 4) return;
        const { dir } = rumo(p);
        vfx(dim, "fio_aco", em(p.location, dir.x * 0.5, 1.1, dir.z * 0.5), dir, { rola: k % 8 ? 48 : -132, tam: 0.72 });
        sound(dim, "item.trident.throw", p.location, 0.4, 1.6 + (k % 8) * 0.03);
      });
    return true;
  },
});

// ======================= Noctâmbula: Véu da Noite =======================
/** lâmina de luar que atravessa inimigos; `rola` 90 = de pé */
function onda(p: Player, dir: Vector3, d: number, rola: number, tam: number, longe: number, largo: number) {
  const dim = p.dimension;
  const o = em(p.location, dir.x * 1.5, rola ? 1.5 : 1.05, dir.z * 1.5);
  const v = vfx(dim, "lamina_noite", o, dir, { rola, tam });
  const vel = 1.25;
  launch({
    dim, pos: o, vel: mul(dir, vel), owner: p, ttl: Math.round(longe / vel), radius: largo, particle: "", hits: "inimigos", pierce: true,
    trail: (q, idade) => {
      try {
        if (v?.isValid) v.teleport(q);
      } catch {}
      fx(dim, "fendas:twinkle", q, { color: idade % 3 ? NOITE : BRANCO, count: 3, radius: rola ? 0.6 : largo * 0.8, size: 0.13, life: 0.6 });
      if (rola && idade % 2 === 0) fx(dim, "fendas:crack", up(chao(dim, q), 0.03), { color: NOITE, radius: 0.8, life: 0.7 });
    },
    onHit: (q, e) => {
      if (!e) return larga(v); // parede
      if (!living(e) || !tipado(p, e, d, "arcano", rola ? 26 : 14)) return;
      vfx(dim, "risco_noite", peito(e), dir, { rola: rola ? 78 : 10, tam: 1.1 });
      jorro(e, NOITE, 18);
      sound(dim, "block.amethyst_block.chime", e.location, 0.9, 1.5);
    },
  });
  system.runTimeout(() => larga(v), Math.round(longe / vel) + 1);
}
ABILITIES.set("veu_noite", {
  id: "veu_noite",
  name: "Véu da Noite",
  desc: "Dois saques de luar: uma lâmina larga que varre 11 blocos e, logo depois, uma de pé que rasga 18. Dano arcano, e as duas atravessam.",
  st: 38,
  cd: 320,
  cast: (p) => {
    const dim = p.dimension;
    const d = PROPRIAS.veu_noite.base * potencia();
    playAct(p, "k_arte");
    ocupa(p, 31);
    fx(dim, "fendas:converge", up(p.location, 1), { color: NOITE, radius: 2.4, life: 0.35, count: 40 });
    fx(dim, "fendas:circle", up(p.location, 0.05), { color: NOITE, radius: 1.8, life: 0.7 });
    sound(dim, "block.amethyst_block.resonate", p.location, 1, 0.8);
    const corte = (t: number, qual: Vfx, rola: number, tam: number, f: (dir: Vector3) => void) =>
      depois(p, t, () => {
        const { dir } = rumo(p);
        vfx(dim, qual, em(p.location, dir.x * 0.6, 1.1, dir.z * 0.6), dir, { rola, tam });
        sound(dim, "item.trident.riptide_1", p.location, 0.8, rola > 45 ? 1.1 : 1.6);
        flash(dim, em(p.location, dir.x, 1.2, dir.z), 11, 3);
        f(dir);
      });
    corte(9, "corte_noite", -170, 1.3, (dir) => onda(p, dir, d * 0.5, 0, 1.25, 11, 2.3));
    depois(p, 17, () => fx(dim, "fendas:converge", up(p.location, 2.4), { color: BRANCO, radius: 1.6, life: 0.2, count: 26 }));
    corte(22, "corte_noite", 90, 1.5, (dir) => {
      onda(p, dir, d * 0.95, 90, 1.5, 18, 1.1);
      vfx(dim, "onda_noite", up(chao(dim, em(p.location, dir.x * 1.6, 0, dir.z * 1.6)), 0.06), dir, { tam: 0.8 });
    });
    return true;
  },
});
