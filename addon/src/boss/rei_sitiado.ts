/**
 * Luta do Rei Sitiado (0.13.31), modelo para os outros chefes (docs/CHEFES.md).
 * Cada fase muda o que o jogador precisa fazer: ler e esquivar; não parar no lugar; escolher o alvo.
 * Usa os clipes que o modelo já tem (acao, ver enemies.ts). Cada golpe é uma linha do tempo que morre se ele cair, mudar de fase ou quebrar a postura.
 */
import { alvoDaVez, esqueceChefe } from "./coop";
import { antiaereo } from "./antiaereo";
import { Entity, Player, Vector3, system } from "@minecraft/server";
import { chao, empurra } from "../classes/golpe_util";
import { getMarks, hurtHooks } from "../combat/combat";
import { cinzasTeste } from "../classes/cinzas2";
import { getRT } from "../combat/state";
import { flash } from "../core/light";
import { RGBA, add, dealDamage, distXZ, fx, health, line, living, log, mul, norm, now, playersNear, rand, showTitle, sound, sub, up } from "../core/util";
import { defendeu, golpe } from "../combat/guarda_dados";
import { vfx } from "../core/vfx";
import { spawnMob } from "../realm/mobs";
import { raioBloco } from "../core/raio";

const SANGUE: RGBA = [1, 0.28, 0.2, 1];
const BRASA: RGBA = [1, 0.62, 0.25, 1];
const FERRO: RGBA = [0.72, 0.74, 0.78, 1];
const PO: RGBA = [0.55, 0.5, 0.42, 0.85];
const JURA: RGBA = [0.62, 0.32, 0.95, 1];
const GUARDA = "§5Guarda Juramentado";
const CEU: Vector3 = { x: 0, y: 0, z: 1 };

export type Golpe = "cortes" | "investida" | "gancho" | "onda" | "salto" | "guarda" | "coroa";
interface Luta {
  fase: number;
  dir: Vector3; // para onde o golpe vai: a IA do jogo gira o corpo no meio, então não dá para ler da entidade
  vez: number; // muda a cada golpe: passos antigos deixam de valer
  livreEm: number;
  ultimo?: Golpe;
  alvo?: string; // de quem foi a última vez, em grupo
  recarga: Partial<Record<Golpe, number>>;
  pedraEm: number;
  guardas: string[];
  juraAte: number;
  coroa: boolean;
  vistoEm: number;
  apresentado?: boolean;
  aberto?: boolean; // brecha depois do golpe: sofre 25% a mais
}
const lutas = new Map<string, Luta>();
/** o que aconteceu, para o teste */
export const reiTeste = { lutas, feitos: [] as string[], pausa: false, semPedras: false };
const conta = (s: string) => void (reiTeste.feitos.length < 400 && reiTeste.feitos.push(s));

const setAcao = (e: Entity, n: number) => {
  try {
    e.setProperty("fendas:acao", n);
  } catch {}
};
const alvos = (e: Entity, r: number): Player[] => playersNear(e.dimension, e.location, r).filter((p) => living(p));
const perto = (e: Entity, r: number): Player | undefined => alvos(e, r).sort((a, b) => distXZ(a.location, e.location) - distXZ(b.location, e.location))[0];
const rumoA = (e: Entity, q: Vector3): Vector3 => norm({ x: q.x - e.location.x, y: 0, z: q.z - e.location.z });
const guinada = (d: Vector3) => ({ x: 0, y: (Math.atan2(-d.x, d.z) * 180) / Math.PI });
const vira = (e: Entity, L: Luta, d: Vector3) => e.setRotation(guinada((L.dir = d)));
/** direção travada no preparo, com o corpo virado para ela */
const trava = (e: Entity, L: Luta) => (e.setRotation(guinada(L.dir)), L.dir);
function frente(e: Entity): Vector3 {
  const y = (e.getRotation().y * Math.PI) / 180;
  return { x: -Math.sin(y), y: 0, z: Math.cos(y) };
}
/** há piso para pisar e espaço para o corpo */
function cabe(e: Entity, q: Vector3): boolean {
  try {
    const dim = e.dimension;
    for (const h of [1.2, 2.2]) if (raioBloco(dim, up(e.location, h), sub(q, e.location), distXZ(q, e.location) + 0.8, { includePassableBlocks: false })) return false;
    return !!dim.getBlockFromRay(up(q, 1), { x: 0, y: -1, z: 0 }, { maxDistance: 4, includePassableBlocks: false });
  } catch {
    return false;
  }
}
/** passo da linha do tempo do golpe atual */
function em(e: Entity, L: Luta, t: number, f: () => void) {
  const v = L.vez;
  system.runTimeout(() => {
    if (L.vez !== v || !living(e)) return;
    if (now() < getMarks(e).stunUntil) return cancela(e, L);
    try {
      f();
    } catch (x) {
      log("rei sitiado: passo falhou", String(x));
    }
  }, Math.max(1, t));
}
function cancela(e: Entity, L: Luta) {
  L.vez++;
  L.aberto = false;
  L.livreEm = Math.max(now() + 10, getMarks(e).stunUntil);
  setAcao(e, 0);
}
/** preparo: planta os pés e acompanha o alvo até `antes` ticks antes do golpe */
function mira(e: Entity, L: Luta, alvo: Player, dura: number, antes: number) {
  e.addEffect("slowness", dura + 2, { amplifier: 9, showParticles: false });
  for (let k = 1; k < dura - antes; k += 2) em(e, L, k, () => living(alvo) && vira(e, L, rumoA(e, alvo.location)));
}
/** fim do golpe: a brecha do jogador */
function fecha(e: Entity, L: Luta, t: number, acao: number, brecha: number) {
  em(e, L, t, () => {
    setAcao(e, acao);
    L.aberto = true;
    e.addEffect("slowness", brecha, { amplifier: 9, showParticles: false });
  });
  em(e, L, t + brecha, () => {
    L.aberto = false;
    setAcao(e, 0);
  });
  L.livreEm = now() + t + brecha + (L.fase >= 2 ? 6 : 12);
}
function acerta(e: Entity, p: Player, d: number, dir: Vector3, forca: number, alto: number, oque: string): boolean {
  // o jogo responde "acertou" mesmo quando a esquiva ou o Contra-Golpe cancelam o dano: quem se safou não é empurrado
  const safou = now() < getRT(p).dodgeUntil || now() < (cinzasTeste.espera.get(p.id)?.ate ?? 0);
  if (!golpe("rei:" + oque, () => dealDamage(p, d, e, "entityAttack")) || safou || defendeu(p)) return false;
  conta("acerto:" + oque);
  empurra(p, dir, forca, alto);
  fx(e.dimension, "fendas:burst", up(p.location, 1), { color: SANGUE, count: 16, speed: 5, size: 0.09 });
  return true;
}

// ======================= golpes =======================
const G: Record<Golpe, (e: Entity, L: Luta, alvo: Player) => void> = {
  /** dois cortes; três na última fase. O último sai mais tarde, para pegar quem esquiva cedo */
  cortes: (e, L, alvo) => {
    const dim = e.dimension;
    const n = L.fase >= 2 ? 3 : 2;
    let t = 0;
    for (let i = 0; i < n; i++) {
      const fim = i === n - 1;
      const prep = i === 0 ? 12 : fim ? 13 : 7;
      em(e, L, t, () => {
        setAcao(e, 0);
        e.addEffect("slowness", prep, { amplifier: 3, showParticles: false });
      });
      em(e, L, t + 1, () => setAcao(e, 1));
      for (let k = 1; k < prep - 3; k += 2) em(e, L, t + k, () => living(alvo) && vira(e, L, rumoA(e, alvo.location)));
      t += prep;
      em(e, L, t, () => {
        setAcao(e, 2);
        const d = trava(e, L);
        e.applyImpulse({ x: d.x * 0.55, y: 0.02, z: d.z * 0.55 });
      });
      em(e, L, t + 2, () => {
        const d = trava(e, L);
        const c = add(e.location, mul(d, 1.8));
        vfx(dim, "corte_sangue", up(c, 1.5), d, { rola: [24, -150, 62][fim ? 2 : i], tam: fim ? 2 : 1.6 });
        sound(dim, "item.trident.throw", c, 1, fim ? 0.5 : 0.7);
        for (const p of alvos(e, 4.4)) {
          const r = rumoA(e, p.location);
          if (distXZ(p.location, e.location) > 1.2 && r.x * d.x + r.z * d.z < 0.35) continue;
          acerta(e, p, fim ? 17 : 12, d, fim ? 1.1 : 0.35, fim ? 0.3 : 0.1, "cortes");
        }
        if (fim) {
          vfx(dim, "fenda_terra", up(chao(dim, c), 0.03), d, { tam: 1.4 });
          vfx(dim, "onda_terra", up(chao(dim, c), 0.06), d, { tam: 0.9 });
          sound(dim, "random.explode", c, 0.4, 0.8);
        }
      });
      t += 6;
    }
    fecha(e, L, t, 10, 18);
  },
  /** corre em linha reta e atravessa: esquive para o lado. Na última fase vem em série */
  investida: (e, L, alvo) => {
    const dim = e.dimension;
    const n = L.fase >= 2 ? 3 : L.fase === 1 ? 2 : 1;
    let t = 0;
    for (let i = 0; i < n; i++) {
      const prep = i === 0 ? 20 : 11;
      em(e, L, t, () => {
        setAcao(e, 7);
        mira(e, L, alvo, prep, 4);
        sound(dim, "mob.ravager.roar", e.location, 0.7, 1.1 + i * 0.12);
        fx(dim, "fendas:converge", up(e.location, 1.6), { color: SANGUE, radius: 2.6, life: prep / 24, count: 30 });
      });
      t += prep;
      const ja = new Set<string>();
      let d = CEU;
      let parou = false;
      em(e, L, t, () => {
        d = trava(e, L);
        setAcao(e, 8);
        e.removeEffect("slowness");
        vfx(dim, "onda_sangue", up(e.location, 0.08), d, { tam: 1.1 });
        vfx(dim, "broca_sangue", up(add(e.location, mul(d, 1.5)), 1.4), d, { tam: 1.5 });
        sound(dim, "item.trident.riptide_2", e.location, 1, 0.6);
        conta("investida");
      });
      for (let k = 1; k <= 10; k++)
        em(e, L, t + k, () => {
          if (parou) return;
          const q = add(e.location, mul(d, 1.15));
          if (!cabe(e, q)) {
            parou = true;
            vfx(dim, "onda_terra", up(e.location, 0.08), d, { tam: 0.8 });
            return e.clearVelocity();
          }
          e.teleport(chao(dim, q), { rotation: guinada(L.dir) });
          fx(dim, "fendas:burst", up(e.location, 0.2), { color: PO, count: 6, speed: 3, size: 0.12 });
          fx(dim, "fendas:streak", up(e.location, 1.6), { color: SANGUE, dir: d, radius: 2.6, size: 0.3, life: 0.25 });
          for (const p of alvos(e, 2.5)) {
            if (ja.has(p.id)) continue;
            ja.add(p.id);
            acerta(e, p, 16, d, 1.4, 0.35, "investida");
          }
        });
      t += 12;
    }
    fecha(e, L, t, 11, 26);
  },
  /** a corrente do braço esquerdo busca quem fica longe */
  gancho: (e, L, alvo) => {
    const dim = e.dimension;
    setAcao(e, 3);
    mira(e, L, alvo, 20, 5);
    for (const k of [3, 9, 15]) em(e, L, k, () => sound(dim, "random.anvil_land", e.location, 0.25, 1.7 + k * 0.02));
    em(e, L, 20, () => {
      setAcao(e, 4);
      const d = trava(e, L);
      const o = up(add(e.location, mul(d, 1)), 1.5);
      sound(dim, "item.trident.throw", o, 1, 0.6);
      let presa: Player | undefined;
      for (let k = 1; k <= 7; k++)
        em(e, L, k, () => {
          if (presa) return;
          const q = add(o, mul(d, k * 2));
          line(dim, "fendas:mote", o, q, 0.55, { color: FERRO, size: 0.13, life: 0.2, speed: 0 });
          fx(dim, "fendas:burst", q, { color: FERRO, count: 5, speed: 2, size: 0.09 });
          presa = playersNear(dim, { x: q.x, y: e.location.y, z: q.z }, 1.9).find(living);
          if (!presa) return;
          const p = presa;
          if (!acerta(e, p, 8, d, 0, 0, "gancho")) return;
          sound(dim, "random.anvil_land", p.location, 0.7, 1.2);
          system.runTimeout(() => {
            if (living(p) && living(e)) p.applyKnockback({ x: -d.x * Math.min(3.4, distXZ(p.location, e.location) * 0.42), z: -d.z * Math.min(3.4, distXZ(p.location, e.location) * 0.42) }, 0.32);
          }, 1);
          line(dim, "fendas:streak", o, up(p.location, 1), 1, { color: FERRO, dir: d, radius: 1.4, size: 0.1, life: 0.3 });
          // puxou: o corte vem logo atrás
          em(e, L, 9, () => {
            L.vez++;
            L.aberto = false;
            G.cortes(e, L, p);
          });
        });
    });
    fecha(e, L, 34, 13, 18);
  },
  /** onda rente ao chão: pule */
  onda: (e, L, alvo) => {
    const dim = e.dimension;
    setAcao(e, 5);
    mira(e, L, alvo, 20, 6);
    fx(dim, "fendas:converge", up(e.location, 0.5), { color: BRASA, radius: 4, life: 0.8, count: 50 });
    em(e, L, 20, () => {
      setAcao(e, 6);
      const c = { ...e.location };
      vfx(dim, "pilar_sangue", c, CEU, { tam: 1.2 });
      vfx(dim, "onda_terra", up(c, 0.06), CEU, { tam: 2 });
      flash(dim, up(c, 1), 14, 6);
      sound(dim, "mace.heavy_smash_ground", c, 1, 0.6);
      sound(dim, "mob.ravager.roar", c, 1, 0.7);
      const ja = new Set<string>();
      for (let k = 1; k <= 22; k++)
        em(e, L, k, () => {
          const r = k * 0.5;
          for (let i = 0; i < 6 + r * 2; i++) {
            const a = (i / (6 + r * 2)) * Math.PI * 2 + k;
            fx(dim, "fendas:burst", { x: c.x + Math.cos(a) * r, y: c.y + 0.15, z: c.z + Math.sin(a) * r }, { color: i % 2 ? BRASA : PO, count: 2, speed: 1.6, size: 0.12 });
          }
          for (const p of playersNear(dim, c, r + 1)) {
            if (!living(p) || ja.has(p.id) || Math.abs(distXZ(p.location, c) - r) > 0.7) continue;
            ja.add(p.id);
            if (!p.isOnGround || p.location.y > c.y + 0.6) conta("pulou");
            else acerta(e, p, 13, rumoA(e, p.location), 0.7, 0.4, "onda");
          }
        });
    });
    fecha(e, L, 44, 12, 20);
  },
  /** sobe e cai onde o alvo estava */
  salto: (e, L, alvo) => {
    const dim = e.dimension;
    setAcao(e, 7);
    mira(e, L, alvo, 16, 2);
    em(e, L, 16, () => {
      const o = { ...e.location };
      const d = rumoA(e, alvo.location);
      const longe = Math.min(12, Math.max(2, distXZ(alvo.location, o) - 1));
      let fim = add(o, mul(d, longe));
      while (distXZ(fim, o) > 2 && !cabe(e, fim)) fim = add(fim, mul(d, -1));
      fim = chao(dim, fim);
      vfx(dim, "onda_terra", up(o, 0.06), d, { tam: 1.2 });
      sound(dim, "mob.enderdragon.flap", o, 1, 0.6);
      for (let k = 1; k <= 14; k++)
        em(e, L, k, () => {
          const f = k / 14;
          e.teleport({ x: o.x + (fim.x - o.x) * f, y: o.y + (fim.y - o.y) * f + Math.sin(f * Math.PI) * 5.5, z: o.z + (fim.z - o.z) * f }, { rotation: guinada(L.dir) });
          fx(dim, "fendas:embers", up(e.location, 1), { color: SANGUE, count: 5, radius: 0.8 });
          if (k === 10) setAcao(e, 8);
        });
      em(e, L, 15, () => {
        e.clearVelocity();
        const c = e.location;
        conta("salto");
        vfx(dim, "onda_terra", up(c, 0.06), d, { tam: 2 });
        vfx(dim, "onda_sangue", up(c, 0.12), d, { tam: 1.5 });
        for (let i = 0; i < 6; i++) {
          const a = (i / 6) * Math.PI * 2;
          const r = { x: Math.cos(a), y: 0, z: Math.sin(a) };
          vfx(dim, "picos_terra", chao(dim, add(c, mul(r, 2.8))), r, { tam: 0.9 });
        }
        fx(dim, "fendas:shards", up(c, 0.3), { color: PO, count: 40, speed: 9, size: 0.17, radius: 1 });
        flash(dim, up(c, 1), 15, 5);
        sound(dim, "random.explode", c, 1, 0.7);
        sound(dim, "mace.heavy_smash_ground", c, 1, 0.6);
        for (const p of alvos(e, 4)) acerta(e, p, 18, rumoA(e, p.location), 1.1, 0.5, "salto");
      });
    });
    fecha(e, L, 34, 11, 26);
  },
  /** chama os guardas: enquanto um viver, o Rei sofre metade do dano (por no máximo 20 s) */
  guarda: (e, L, alvo) => {
    const dim = e.dimension;
    setAcao(e, 3);
    mira(e, L, alvo, 20, 4);
    vfx(dim, "pilar_trevas", e.location, CEU, { tam: 1 });
    em(e, L, 20, () => {
      setAcao(e, 4);
      sound(dim, "raid.horn", e.location, 1, 0.7);
      const n = Math.min(4, 2 + alvos(e, 30).length - 1);
      const a0 = Math.random() * Math.PI * 2;
      for (let i = 0; i < n; i++) {
        const a = a0 + (i / n) * Math.PI * 2;
        let q = add(e.location, { x: Math.cos(a) * 4, y: 0, z: Math.sin(a) * 4 });
        if (!cabe(e, q)) q = { ...e.location };
        const g = spawnMob(dim, i % 3 === 2 ? "bandido_arqueiro" : "bandido_raso", chao(dim, q), { tag: "fendas_boss_add" });
        if (!g) continue;
        g.nameTag = GUARDA;
        L.guardas.push(g.id);
        guardaDe.set(g.id, g);
        vfx(dim, "pilar_trevas", g.location, CEU, { tam: 0.7 });
      }
      L.juraAte = now() + 400;
      conta("guarda");
      for (const p of alvos(e, 30)) showTitle(p, " ", { subtitle: "§5Os guardas o protegem", fadeInDuration: 4, stayDuration: 30, fadeOutDuration: 10 });
    });
    fecha(e, L, 34, 13, 12);
  },
  /** uma vez, perto do fim: afaste-se ou esquive; depois ele fica aberto por muito tempo */
  coroa: (e, L, alvo) => {
    const dim = e.dimension;
    L.coroa = true;
    setAcao(e, 5);
    mira(e, L, alvo, 50, 50);
    sound(dim, "beacon.activate", e.location, 1, 0.5);
    for (let k = 1; k < 48; k += 6)
      em(e, L, k, () => {
        fx(dim, "fendas:converge", up(e.location, 2.6), { color: k % 12 === 1 ? BRASA : SANGUE, radius: 9 - k * 0.08, life: 0.4, count: 60 });
        fx(dim, "fendas:spiral", e.location, { color: BRASA, radius: 1.8, count: 26, speed: 4 });
        sound(dim, "random.fizz", e.location, 0.5, 0.5 + k * 0.02);
      });
    em(e, L, 50, () => {
      setAcao(e, 6);
      const c = e.location;
      conta("coroa");
      vfx(dim, "sol", up(c, 1.5), CEU, { tam: 2 });
      vfx(dim, "pilar_sangue", c, CEU, { tam: 2.4 });
      for (let i = 0; i < 3; i++) em(e, L, 1 + i * 3, () => vfx(dim, i % 2 ? "onda_ouro" : "onda_sangue", up(c, 0.1 + i * 0.7), CEU, { tam: 2.2 + i * 0.5 }));
      fx(dim, "fendas:burst", up(c, 1.5), { color: BRASA, count: 90, speed: 14, size: 0.18 });
      flash(dim, up(c, 1), 15, 10);
      sound(dim, "random.explode", c, 1, 0.5);
      for (const p of alvos(e, 9)) acerta(e, p, 26, rumoA(e, p.location), 1.6, 0.6, "coroa");
    });
    fecha(e, L, 66, 12, 60);
  },
};
const guardaDe = new Map<string, Entity>();
const guardasVivos = (L: Luta) => L.guardas.map((id) => guardaDe.get(id)).filter((g): g is Entity => !!g && living(g));
function dispensa(L: Luta) {
  for (const id of L.guardas) {
    const g = guardaDe.get(id);
    guardaDe.delete(id);
    try {
      if (g && living(g)) {
        vfx(g.dimension, "pilar_trevas", g.location, CEU, { tam: 0.6 });
        g.remove();
      }
    } catch {}
  }
  L.guardas = [];
}
hurtHooks.push((ev) => {
  const L = lutas.get(ev.hurtEntity.id);
  if (L?.aberto) ev.damage *= 1.25;
  if (!L || !L.guardas.length || now() > L.juraAte || !guardasVivos(L).length) return;
  ev.damage *= 0.5;
  const e = ev.hurtEntity;
  system.run(() => {
    if (e.isValid) fx(e.dimension, "fendas:sigil", up(e.location, 1.6), { color: JURA, dir: frente(e), radius: 1.6, life: 0.3 });
  });
});

/** pedra do cerco: cai onde a pessoa está; quem anda não é acertado */
function pedra(e: Entity, p: Player) {
  const dim = e.dimension;
  const c = chao(dim, p.location);
  sound(dim, "mob.enderdragon.flap", c, 0.8, 0.5);
  const CAI = 26;
  for (let k = 0; k <= CAI; k += 2)
    system.runTimeout(() => {
      const f = k / CAI;
      const q = { x: c.x + (1 - f) * 7, y: c.y + (1 - f * f) * 22, z: c.z + (1 - f) * 4 };
      fx(dim, "fendas:burst", q, { color: BRASA, count: 7, speed: 1.5, size: 0.26 });
      fx(dim, "fendas:smoke", q, { color: [0.2, 0.18, 0.17, 0.8], count: 3, radius: 0.4, size: 0.7, speed: 0.4 });
      if (k % 6 === 0) fx(dim, "fendas:burst", up(c, 0.1), { color: PO, count: 4, speed: 1, size: 0.08 }); // poeira tremendo no chão
    }, k);
  system.runTimeout(() => {
    vfx(dim, "onda_terra", up(c, 0.06), CEU, { tam: 1.1 });
    vfx(dim, "estrela_sangue", up(c, 0.8), CEU, { tam: 1.2 });
    fx(dim, "fendas:shards", up(c, 0.4), { color: PO, count: 22, speed: 8, size: 0.16 });
    flash(dim, up(c, 1), 13, 4);
    sound(dim, "random.explode", c, 0.8, 1);
    conta("pedra");
    if (!e.isValid) return;
    for (const q of playersNear(dim, c, 2.3)) if (living(q)) acerta(e, q, 12, norm(sub(q.location, c)), 0.6, 0.35, "pedra");
  }, CAI + 1);
}

// ======================= condução =======================
const FASES = ["§7O cerco nunca terminou.", "§cNem o céu teve piedade.", "§5A coroa pesa sozinha."];
function trocaFase(e: Entity, L: Luta, fase: number) {
  const dim = e.dimension;
  L.fase = fase;
  cancela(e, L);
  L.livreEm = now() + 34;
  L.pedraEm = now() + 60;
  e.addEffect("resistance", 24, { amplifier: 3, showParticles: false });
  e.addEffect("slowness", 26, { amplifier: 9, showParticles: false });
  conta("fase" + (fase + 1));
  for (const p of alvos(e, 40)) showTitle(p, "§4O Rei Sitiado", { subtitle: FASES[fase], fadeInDuration: 6, stayDuration: 40, fadeOutDuration: 12 });
  if (!fase) return void sound(dim, "mob.ravager.roar", e.location, 1, 0.6);
  em(e, L, 1, () => setAcao(e, 14 + fase));
  em(e, L, 12, () => {
    const c = e.location;
    for (let i = 0; i < 3; i++) em(e, L, 1 + i * 3, () => vfx(dim, fase === 2 ? "onda_trevas" : "onda_sangue", up(c, 0.08 + i * 0.6), CEU, { tam: 1.6 + i * 0.6 }));
    vfx(dim, fase === 2 ? "pilar_trevas" : "pilar_sangue", c, CEU, { tam: 1.8 });
    flash(dim, up(c, 1), 15, 8);
    sound(dim, "mob.ravager.roar", c, 1, 0.5);
    sound(dim, "random.explode", c, 0.6, 0.6);
    for (const p of alvos(e, 6)) empurra(p, rumoA(e, p.location), 1.6, 0.4); // abre espaço, sem ferir
  });
  em(e, L, 26, () => setAcao(e, 0));
}

export function comeca(e: Entity, L: Luta, g: Golpe, alvo: Player) {
  L.vez++;
  L.aberto = false;
  L.ultimo = g;
  conta("usa:" + g);
  const ate = ({ investida: 120, gancho: 160, onda: 200, salto: 180, guarda: 900 } as Partial<Record<Golpe, number>>)[g];
  if (ate) L.recarga[g] = now() + ate;
  G[g](e, L, alvo);
}
function escolhe(e: Entity, L: Luta, alvo: Player): Golpe | undefined {
  const h = health(e);
  const frac = h ? h.currentValue / h.effectiveMax : 1;
  const d = distXZ(alvo.location, e.location);
  const pode = (g: Golpe) => now() >= (L.recarga[g] ?? 0);
  if (L.fase >= 2 && !L.coroa && frac < 0.14) return "coroa";
  if (L.fase >= 2 && pode("guarda") && !guardasVivos(L).length) return "guarda";
  const op: [Golpe, number][] = [];
  if (d <= 4.6) op.push(["cortes", 5]);
  if (d >= 4 && d <= 13 && pode("investida")) op.push(["investida", 5]);
  if (d >= 6 && d <= 14 && pode("gancho")) op.push(["gancho", 4]);
  if (L.fase >= 1 && d <= 9 && pode("onda")) op.push(["onda", 3]);
  if (L.fase >= 1 && d >= 3 && d <= 13 && pode("salto")) op.push(["salto", 4]);
  const pesos = op.map(([g, w]) => [g, g === L.ultimo ? w * 0.4 : w] as [Golpe, number]);
  let r = rand.next() * pesos.reduce((s, x) => s + x[1], 0);
  for (const [g, w] of pesos) if ((r -= w) <= 0) return g;
  return undefined; // longe demais: anda até o alvo
}
/** chamado por enemies.ts no lugar da IA comum */
export function lutaRei(e: Entity, fase: number) {
  let L = lutas.get(e.id);
  const alvo = perto(e, 28);
  if (!L) {
    if (!alvo) return;
    for (const [id, x] of lutas) if (now() - x.vistoEm > 2400) lutas.delete(id);
    lutas.set(e.id, (L = { fase: 0, vez: 0, livreEm: 0, recarga: {}, pedraEm: 0, guardas: [], juraAte: 0, dir: frente(e), coroa: false, vistoEm: now() }));
    setAcao(e, 0); // o mundo pode ter recarregado no meio de um golpe
    try {
      // guardas que sobraram de antes de o mundo recarregar
      for (const g of e.dimension.getEntities({ tags: ["fendas_boss_add"], location: e.location, maxDistance: 40 })) if (g.nameTag === GUARDA) g.remove();
    } catch {}
  }
  const t = now();
  const sozinho = t - L.vistoEm > 200; // antes de atualizar: quem volta depois de o castelo descarregar também pega o Rei inteiro
  if (alvo) L.vistoEm = t;
  if (sozinho) {
    // ninguém de pé por 10 s: o Rei volta inteiro e a luta recomeça do início
    dispensa(L);
    health(e)?.resetToMaxValue();
    lutas.delete(e.id);
    return;
  }
  if (!alvo) return;
  if (!L.apresentado) {
    L.apresentado = true;
    if (!fase) trocaFase(e, L, 0);
  }
  if (fase > L.fase) return trocaFase(e, L, fase);
  if (L.guardas.length) {
    const vivos = guardasVivos(L);
    if (!vivos.length || t > L.juraAte) {
      conta("jura acabou");
      dispensa(L);
      sound(e.dimension, "random.glass", e.location, 1, 0.6);
      vfx(e.dimension, "onda_trevas", up(e.location, 1.4), CEU, { tam: 0.8 });
    } else for (const g of vivos) line(e.dimension, "fendas:mote", up(g.location, 1), up(e.location, 1.6), 0.9, { color: JURA, size: 0.1, life: 0.3, speed: 0 });
  }
  if (L.fase >= 1 && t >= L.pedraEm && !reiTeste.semPedras) {
    L.pedraEm = t + (L.fase >= 2 ? 70 : 50);
    for (const p of alvos(e, 26)) pedra(e, p);
  }
  if (t < L.livreEm || t < getMarks(e).stunUntil || reiTeste.pausa) return;
  const ar = antiaereo(e, "rei", L); // quem voa é puxado do ar
  if (ar) return void ((L.aberto = false), (L.livreEm = t + ar));
  // em grupo, a vez muda de pessoa; se nenhum golpe alcança a sorteada, vai em quem está mais perto
  const vez = alvoDaVez(e, alvos(e, 28).sort((a, b) => distXZ(a.location, e.location) - distXZ(b.location, e.location)), L.alvo) ?? alvo;
  let quem = vez;
  let g = escolhe(e, L, vez);
  if (!g && vez.id !== alvo.id) g = escolhe(e, L, (quem = alvo));
  if (!g) return;
  L.alvo = quem.id;
  comeca(e, L, g, quem);
}
export function morreRei(e: Entity) {
  esqueceChefe(e.id);
  const L = lutas.get(e.id);
  if (!L) return;
  L.vez++;
  dispensa(L);
  lutas.delete(e.id);
}
