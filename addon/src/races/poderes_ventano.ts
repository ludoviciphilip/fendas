/** Poderes dos Ventanos (docs/PODERES.md): azul-claro, penas e linhas de vento. Teste: scriptevent fendas:simventano */
import { Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, eyeRay } from "../classes/abilities";
import { playAct } from "../combat/anim";
import { addPostureExt, getMarks, hurtHooks } from "../combat/combat";
import { launch, rebate } from "../combat/projectiles";
import { total } from "../combat/state";
import { getData } from "../core/data";
import { RGBA, add, dealDamage, distXZ, enemiesNear, fx, living, msg, mul, norm, now, playersNear, sound, sub, up } from "../core/util";
import { vfx } from "../core/vfx";
import { contem, nevoaTeste } from "../boss/nevoa";
import { ehForte } from "../realm/faixas";
import { poder, poderesDe } from "./poderes";
import { aoPerder, chefe, cruzaNevoa, mantem, tentar } from "./poderes_shadar";
import { efeitoHostil, podeMover } from "../combat/pvp";

export const CEU: RGBA = [0.66, 0.88, 1, 1];
export const PENA: RGBA = [0.97, 0.99, 1, 1];
const Z: Vector3 = { x: 0, y: 0, z: 1 };

/** quantos blocos dá para subir a partir de q: teto e, em arena trancada, o alto da névoa */
export function folga(dim: Dimension, q: Vector3, max: number): number {
  let h = max;
  if (dim.id === "minecraft:overworld")
    for (const A of nevoaTeste.arenas.values()) if (A.fechada && contem(A.forma, q)) h = Math.min(h, A.forma.y1 - q.y - 2.5);
  tentar("medir o teto", () => {
    for (let k = 2; k <= h + 1; k++) {
      const b = dim.getBlock({ x: Math.floor(q.x), y: Math.floor(q.y) + k, z: Math.floor(q.z) });
      if (b && !b.isAir && !/light_block|^fendas:luz_/.test(b.typeId)) {
        h = Math.min(h, k - 2);
        break;
      }
    }
  });
  return Math.max(0, h);
}
/** impulso em vez de empurrão: a resistência a empurrão (quase total em vários bichos) anularia o vento */
function sopra(e: Entity, v: Vector3) {
  tentar("soprar", () => {
    if (!podeMover(e)) return; // o turbilhão não carrega jogador além de um segundo
    e.clearVelocity();
    e.applyImpulse(v);
  });
}
const penas = (dim: Dimension, q: Vector3, n = 10) => fx(dim, "fendas:feathers", up(q, 1), { color: PENA, count: n, speed: 2 });

// ======================= estado =======================
interface Area {
  dim: Dimension;
  c: Vector3;
  ate: number;
  apaga: () => void;
}
const colunas = new Map<string, Area & { ergueu: Set<string> }>();
const muralhas = new Map<string, Area & { voltaram: Set<string> }>();
interface Suspenso {
  e: Entity;
  dono: string;
  base: Vector3;
  alto: number;
  desde: number;
  ate: number;
  caindo?: boolean;
}
const suspensos = new Map<string, Suspenso>();
const olhos = new Map<string, { ate: number; desde: number; apaga: () => void }>();
export const ventanoTeste = { colunas, muralhas, suspensos, olhos };
export const RAIO_MURALHA = 4;
const VOLTA = 6; // dano do que a muralha devolve

// ======================= Corrente Ascendente =======================
function ergue(p: Player) {
  const h = folga(p.dimension, p.location, 6);
  const ticks = Math.floor((h / 3.6) * 20);
  if (ticks >= 4) p.addEffect("levitation", ticks, { amplifier: 3, showParticles: false });
  p.addEffect("slow_falling", 180, { amplifier: 0, showParticles: false });
  penas(p.dimension, p.location);
  sound(p.dimension, "mob.breeze.wind_burst", p.location, 0.8, 1.5);
}
function fechaColuna(id: string) {
  colunas.get(id)?.apaga();
  colunas.delete(id);
}
aoPerder(fechaColuna);

poder({
  id: "corrente_ascendente",
  raca: "ventano",
  ordem: 2,
  name: "Corrente Ascendente",
  desc: "Abre uma coluna de ar por 5 segundos. Você e os aliados que entrarem nela sobem uns 6 blocos e descem planando. Inimigos comuns são jogados para o alto; chefes só se desequilibram.",
  st: 30,
  cd: 800,
  cast: (p) => {
    fechaColuna(p.id);
    const dim = p.dimension;
    const c = { ...p.location };
    colunas.set(p.id, { dim, c, ate: now() + 100, ergueu: new Set(), apaga: mantem(dim, "ven_coluna", () => c, 100, 20) });
    for (const e of enemiesNear(dim, c, 3)) {
      if (chefe(e)) e.addEffect("slowness", 30, { amplifier: 1, showParticles: false });
      else if (!cruzaNevoa(dim, c, e.location)) sopra(e, { x: 0, y: ehForte(e) ? 0.4 : 0.8, z: 0 });
    }
    fx(dim, "fendas:ring", up(c, 0.2), { color: CEU, radius: 3, count: 36 });
    return true;
  },
});

// ======================= Muralha de Vento =======================
function fechaMuralha(id: string) {
  muralhas.get(id)?.apaga();
  muralhas.delete(id);
}
aoPerder(fechaMuralha);

function devolve(dono: Player, dim: Dimension, pos: Vector3, quem?: Entity) {
  const alvo = quem?.isValid ? up(quem.location, 1) : add(pos, norm(sub(pos, dono.location)));
  const dir = norm(sub(alvo, pos));
  launch({
    dim,
    pos,
    vel: mul(dir, 1.4),
    owner: dono,
    ttl: 30,
    radius: 0.6,
    particle: "",
    trail: (q) => fx(dim, "fendas:streak", q, { color: CEU, dir, radius: 1.2, size: 0.14, life: 0.18 }),
    hits: "inimigos",
    onHit: (q, e) => {
      fx(dim, "fendas:burst", q, { color: CEU, count: 10, speed: 3, size: 0.08 });
      if (e) dealDamage(e, VOLTA, dono, "magic", "tempestade");
    },
  });
  fx(dim, "fendas:ring", pos, { color: PENA, radius: 0.8, count: 14 });
  sound(dim, "mob.breeze.deflect", pos, 1, 1.2);
}
/** flechas e afins do próprio jogo: viram e passam a ser do Ventano */
function viraFlechas(dono: Player, m: Area & { voltaram: Set<string> }) {
  for (const e of m.dim.getEntities({ location: up(m.c, 1), maxDistance: RAIO_MURALHA + 3 })) {
    const pr = e.getComponent("minecraft:projectile");
    if (!pr || m.voltaram.has(e.id) || pr.owner?.typeId === "minecraft:player") continue;
    const v = e.getVelocity();
    const rumo = sub(up(m.c, 1), e.location);
    const longe = Math.hypot(rumo.x, rumo.y, rumo.z);
    if (longe > RAIO_MURALHA + Math.hypot(v.x, v.y, v.z) || v.x * rumo.x + v.y * rumo.y + v.z * rumo.z <= 0) continue;
    m.voltaram.add(e.id);
    pr.owner = dono;
    e.clearVelocity();
    pr.shoot({ x: -v.x, y: -v.y * 0.5, z: -v.z });
    sound(m.dim, "mob.breeze.deflect", e.location, 1, 1.2);
  }
}

poder({
  id: "muralha_vento",
  raca: "ventano",
  ordem: 3,
  name: "Muralha de Vento",
  desc: "Ergue um anel de vento de 4 blocos por 6 segundos. Quem está dentro fica protegido de tiros vindos de fora, e o que vem volta contra quem atirou (6 de dano). Golpes de longe de chefes só perdem um pouco de força.",
  mp: 30,
  cd: 600,
  cast: (p) => {
    fechaMuralha(p.id);
    const dim = p.dimension;
    const c = { ...p.location };
    muralhas.set(p.id, { dim, c, ate: now() + 120, voltaram: new Set(), apaga: mantem(dim, "ven_muralha", () => c, 120, 20) });
    playAct(p, "cast_raise");
    penas(dim, c, 16);
    sound(dim, "mob.breeze.wind_burst", c, 1, 0.8);
    return true;
  },
});

hurtHooks.push((ev) => {
  const alvo = ev.hurtEntity, quem = ev.damageSource.damagingEntity;
  if (!quem) return;
  const t = now();
  const s = suspensos.get(quem.id);
  if (s && !s.caindo && alvo.typeId === "minecraft:player") return void (ev.cancel = true); // no ar não alcança ninguém
  if (alvo.typeId !== "minecraft:player" || quem.id === alvo.id) return;
  const cause = ev.damageSource.cause;
  if (cause !== "entityAttack" && cause !== "projectile") return;
  for (const [id, m] of muralhas) {
    if (t >= m.ate || alvo.dimension.id !== m.dim.id || distXZ(alvo.location, m.c) > RAIO_MURALHA || distXZ(quem.location, m.c) <= RAIO_MURALHA + 1.5) continue;
    if (chefe(quem)) return void (ev.damage *= 0.7);
    ev.cancel = true;
    const proj = !!ev.damageSource.damagingProjectile; // as flechas do jogo voltam sozinhas
    if (!proj)
      system.run(() =>
        tentar("devolver o tiro", () => {
          const dono = world.getAllPlayers().find((x) => x.id === id);
          if (dono && alvo.isValid && quem.isValid) devolve(dono, m.dim, up(alvo.location, 1.2), quem);
        }),
      );
    return;
  }
});

// ======================= Prender no Ar =======================
function cai(id: string) {
  const s = suspensos.get(id);
  if (!s || s.caindo) return;
  s.caindo = true;
  s.desde = now();
  tentar("derrubar o suspenso", () => {
    if (s.e.isValid) s.e.applyImpulse({ x: 0, y: -1, z: 0 });
  });
}
aoPerder((dono) => {
  for (const [id, s] of suspensos) if (s.dono === dono) suspensos.delete(id); // solta sem a pancada
});
function pancada(id: string, s: Suspenso) {
  suspensos.delete(id);
  const dono = world.getAllPlayers().find((x) => x.id === s.dono);
  tentar("pancada", () => {
    if (!s.e.isValid || !living(s.e)) return;
    const onde = s.e.location, dim = s.e.dimension;
    dealDamage(s.e, 8, dono, "magic", "tempestade");
    addPostureExt(s.e, 40);
    vfx(dim, "ven_onda", up(onde, 0.2), Z, { tam: 0.5 });
    fx(dim, "fendas:burst", up(onde, 0.3), { color: CEU, count: 20, speed: 4 });
    sound(dim, "random.explode", onde, 0.3, 1.9);
  });
}

poder({
  id: "prender_no_ar",
  raca: "ventano",
  ordem: 4,
  name: "Prender no Ar",
  desc: "Suspende um inimigo por 2,5 segundos, sem alcançar ninguém e exposto ao grupo, e depois o derruba (8 de dano). Inimigos fortes sobem pouco. Chefes não saem do chão: ficam lentos e levam metade.",
  mp: 35,
  cd: 500,
  cast: (p) => {
    const t = eyeRay(p, 14);
    if (!t || !living(t)) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    const dim = p.dimension;
    playAct(p, "cast_forward");
    sound(dim, "mob.breeze.inhale", t.location, 1, 1.3);
    if (chefe(t)) {
      t.addEffect("slowness", 30, { amplifier: 1, showParticles: false });
      dealDamage(t, 4, p, "magic", "tempestade");
      addPostureExt(t, 15);
      vfx(dim, "ven_onda", up(t.location, 0.2), Z, { tam: 0.8 });
      return true;
    }
    if (t.typeId === "minecraft:player") {
      efeitoHostil(t, "slowness", 40, { amplifier: 2, showParticles: false });
      dealDamage(t, 8, p, "magic", "tempestade");
      return true;
    }
    const forte = ehForte(t);
    const ticks = forte ? 30 : 50;
    suspensos.set(t.id, { e: t, dono: p.id, base: { ...t.location }, alto: folga(dim, t.location, forte ? 1.2 : 4), desde: now(), ate: now() + ticks });
    getMarks(t).markedUntil = now() + ticks;
    return true;
  },
});

// ======================= Olho da Tempestade =======================
function fechaOlho(id: string) {
  olhos.get(id)?.apaga();
  olhos.delete(id);
}
aoPerder(fechaOlho);
function gira(p: Player, o: { ate: number; desde: number }) {
  const dim = p.dimension, c = p.location;
  const bate = (now() - o.desde) % 20 === 0;
  const dano = 3 + 0.1 * total(getData(p), "des");
  for (const e of enemiesNear(dim, c, 8, p)) {
    if (!living(e) || cruzaNevoa(dim, c, e.location)) continue;
    if (chefe(e)) {
      if (!bate) continue;
      e.addEffect("slowness", 25, { amplifier: 0, showParticles: false });
      dealDamage(e, dano / 2, p, "magic", "tempestade");
      continue;
    }
    const rx = e.location.x - c.x, rz = e.location.z - c.z;
    const d = Math.hypot(rx, rz) || 0.1;
    const puxa = Math.max(-0.45, Math.min(0.25, (3 - d) * 0.15));
    const giro = 0.45;
    sopra(e, { x: (-rz / d) * giro + (rx / d) * puxa, y: e.isOnGround ? 0.12 : e.getVelocity().y - 0.1, z: (rx / d) * giro + (rz / d) * puxa });
    if (bate) dealDamage(e, dano, p, "magic", "tempestade");
  }
  const k = (now() - o.desde) * 0.35;
  for (let i = 0; i < 3; i++) {
    const a = k + (i * Math.PI * 2) / 3;
    fx(dim, "fendas:streak", { x: c.x + Math.cos(a) * 3, y: c.y + 0.6 + i * 0.6, z: c.z + Math.sin(a) * 3 }, { color: CEU, dir: { x: -Math.sin(a), y: 0, z: Math.cos(a) }, radius: 1.8, size: 0.1, life: 0.3 });
  }
  if (bate) penas(dim, c, 5);
}
function estouraOlho(p: Player) {
  const dim = p.dimension, c = { ...p.location };
  vfx(dim, "ven_onda", up(c, 0.3), Z, { tam: 1.8 });
  penas(dim, c, 24);
  sound(dim, "mob.breeze.wind_burst", c, 1.2, 0.6);
  for (const e of enemiesNear(dim, c, 6, p)) {
    if (cruzaNevoa(dim, c, e.location)) continue;
    dealDamage(e, chefe(e) ? 4 : 8, p, "magic", "tempestade");
    const fora = norm({ x: e.location.x - c.x, y: 0, z: e.location.z - c.z });
    if (!chefe(e)) sopra(e, { x: fora.x * 1.2, y: 0.5, z: fora.z * 1.2 });
  }
}

poder({
  id: "olho_tempestade",
  raca: "ventano",
  ordem: 5,
  name: "Olho da Tempestade",
  desc: "Por 8 segundos o vento gira em volta de você e vai com você: inimigos a até 8 blocos são arrastados na roda e se ferem, e no fim tudo é jogado para longe. Aliados não sentem nada. Chefes não são arrastados e sofrem metade.",
  st: 50,
  cd: 4200,
  cast: (p) => {
    fechaOlho(p.id);
    const dim = p.dimension;
    olhos.set(p.id, { ate: now() + 160, desde: now(), apaga: mantem(dim, "ven_coluna", () => p.location, 160, 20, 1.4, true) });
    playAct(p, "roar");
    vfx(dim, "ven_onda", up(p.location, 0.3), Z, { tam: 1.4 });
    sound(dim, "mob.breeze.wind_burst", p.location, 1.2, 0.7);
    return true;
  },
});

// a 1ª já existe em classes/abilities.ts
if (!poderesDe("ventano").some((d) => d.id === "lufada")) poder({ ...ABILITIES.get("lufada")!, raca: "ventano", ordem: 1 });

system.runInterval(() => {
  const t = now();
  for (const [id, a] of colunas) {
    if (t >= a.ate) fechaColuna(id);
    else
      tentar("coluna", () => {
        for (const q of playersNear(a.dim, a.c, 8)) {
          if (a.ergueu.has(q.id) || distXZ(q.location, a.c) > 3 || Math.abs(q.location.y - a.c.y) > 3 || !living(q) || cruzaNevoa(a.dim, a.c, q.location)) continue;
          a.ergueu.add(q.id);
          ergue(q);
        }
      });
  }
  for (const [id, m] of muralhas) {
    const dono = world.getAllPlayers().find((x) => x.id === id);
    if (t >= m.ate || !dono) fechaMuralha(id);
    else
      tentar("muralha", () => {
        // os tiros de script dos inimigos (projectiles.ts) só precisam de um centro e da dimensão
        rebate({ location: m.c, dimension: m.dim } as unknown as Player, RAIO_MURALHA, (pos, quem) => devolve(dono, m.dim, pos, quem));
        viraFlechas(dono, m);
      });
  }
  for (const [id, s] of suspensos) {
    if (!s.e.isValid || !living(s.e)) {
      suspensos.delete(id);
      continue;
    }
    if (s.caindo) {
      if (s.e.isOnGround || t - s.desde > 30) pancada(id, s);
    } else if (t >= s.ate) cai(id);
    else
      tentar("suspender", () => {
        s.e.clearVelocity();
        s.e.tryTeleport({ x: s.base.x, y: s.base.y + Math.min(s.alto, (t - s.desde) * 0.3), z: s.base.z });
        if ((t - s.desde) % 6 === 0) fx(s.e.dimension, "fendas:spiral", s.base, { color: CEU, radius: 0.7, count: 10, speed: 3 });
      });
  }
  for (const [id, o] of olhos) {
    const p = world.getAllPlayers().find((x) => x.id === id);
    if (!p || !living(p)) fechaOlho(id);
    else if (t >= o.ate) {
      fechaOlho(id);
      tentar("fim do olho", () => estouraOlho(p));
    } else if ((t - o.desde) % 2 === 0) tentar("olho", () => gira(p, o));
  }
}, 1);
