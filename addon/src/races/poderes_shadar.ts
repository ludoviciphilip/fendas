/** Poderes dos Shadar-kai (docs/PODERES.md): prata, cinza e violeta desbotado. Teste: scriptevent fendas:simshadar */
import { Dimension, Entity, EntityDamageCause, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, eyeRay } from "../classes/abilities";
import { chao, empurra, ocupa } from "../classes/golpe_util";
import { addPostureExt, getMarks, hurtHooks } from "../combat/combat";
import { playAct } from "../combat/anim";
import { getRT, total } from "../combat/state";
import { getData } from "../core/data";
import { RGBA, dealDamage, distXZ, enemiesNear, fx, living, log, msg, norm, now, sound, sub, up } from "../core/util";
import { Vfx, vfx } from "../core/vfx";
import { ehForte } from "../realm/faixas";
import { nevoaTeste, contem } from "../boss/nevoa";
import { poder, poderesDe } from "./poderes";
import { PVP, efeitoHostil } from "../combat/pvp";

export const PRATA: RGBA = [0.86, 0.88, 0.94, 1];
export const CINZA: RGBA = [0.45, 0.43, 0.52, 0.85];
export const VIOLETA: RGBA = [0.62, 0.5, 0.82, 1];

// ======================= comum às três raças =======================
/** chefes resistem a prender, erguer, arrastar e trocar de lugar */
export const chefe = (e: Entity) => {
  try {
    return ["fendas_boss", "fendas_miniboss", "boss", "miniboss"].some((f) => e.matches({ families: [f] }));
  } catch (x) {
    log("poderes: não li a família; tratando como chefe", String(x));
    return true;
  }
};
/** os dois pontos ficam de lados diferentes de uma porta de névoa trancada */
export function cruzaNevoa(dim: Dimension, a: Vector3, b: Vector3): boolean {
  if (dim.id !== "minecraft:overworld") return false;
  for (const A of nevoaTeste.arenas.values()) if (A.fechada && contem(A.forma, a) !== contem(A.forma, b)) return true;
  return false;
}
export function tentar(oque: string, f: () => void) {
  try {
    f();
  } catch (x) {
    log("poderes: " + oque + " falhou", String(x));
  }
}
/** morte, saída do jogo e troca de dimensão de um jogador */
const perdas: ((id: string, p?: Player) => void)[] = [];
export const aoPerder = (f: (id: string, p?: Player) => void) => void perdas.push(f);
const perdeu = (id: string, p?: Player) => perdas.forEach((f) => tentar("limpeza", () => f(id, p)));
world.afterEvents.entityDie.subscribe((ev) => {
  if (ev.deadEntity?.typeId === "minecraft:player") perdeu(ev.deadEntity.id, ev.deadEntity as Player);
});
world.afterEvents.playerLeave.subscribe((ev) => perdeu(ev.playerId));
world.afterEvents.playerDimensionChange.subscribe((ev) => perdeu(ev.player.id, ev.player));

/** efeito que dura mais que a malha: renasce até `ate`; devolve como desligar */
export function mantem(dim: Dimension, qual: Vfx, onde: () => Vector3, ticks: number, cada: number, tam = 1, segue = false): () => void {
  let e: Entity | undefined;
  let k = 0;
  const poe = () => {
    tentar("trocar efeito", () => {
      if (e?.isValid) e.remove();
      e = vfx(dim, qual, onde(), { x: 0, y: 0, z: 1 }, { tam });
    });
  };
  const id = system.runInterval(() => {
    k += cada;
    if (k >= ticks) return fim();
    poe();
  }, cada);
  // quem acompanha alguém é movido, não recriado: recriar reinicia a animação
  const anda = segue ? system.runInterval(() => tentar("mover efeito", () => e?.isValid && e.tryTeleport(onde())), 1) : undefined;
  const fim = () => {
    system.clearRun(id);
    if (anda !== undefined) system.clearRun(anda);
    tentar("apagar efeito", () => e?.isValid && e.remove());
  };
  poe();
  return fim;
}

// ======================= estado =======================
interface Duplo {
  dim: Dimension;
  pos: Vector3;
  ate: number;
  dano: number;
  apaga: () => void;
}
interface Costura {
  e: Entity;
  dono: string;
  ponto: Vector3;
  ate: number;
  apaga: () => void;
}
const duplos = new Map<string, Duplo>();
/** inimigos que batem no duplo: os golpes deles não chegam em ninguém */
const enganados = new Map<string, number>();
const costuras = new Map<string, Costura>();
const sombras = new Map<string, number>();
const feridas = new Map<string, { t: number; d: number }[]>();
export const shadarTeste = { duplos, enganados, costuras, sombras, feridas };

export const MEMORIA = 160; // Mil Anos cobra o que você sofreu nos últimos 8 s

world.afterEvents.entityHurt.subscribe((ev) => {
  const alvo = ev.hurtEntity;
  if (alvo.typeId !== "minecraft:player" || ev.damage <= 0) return;
  const quem = ev.damageSource.damagingEntity;
  if (!quem || quem.id === alvo.id) return; // queda e fogo não contam
  const t = now();
  const l = (feridas.get(alvo.id) ?? []).filter((f) => t - f.t <= MEMORIA);
  l.push({ t, d: ev.damage });
  feridas.set(alvo.id, l);
});

hurtHooks.push((ev) => {
  const t = now();
  const alvo = ev.hurtEntity;
  const quem = ev.damageSource.damagingEntity;
  if (quem && t < (sombras.get(quem.id) ?? 0)) return void (ev.cancel = true); // virado em sombra não fere
  if (alvo.typeId !== "minecraft:player") return;
  if (t < (sombras.get(alvo.id) ?? 0) && ev.damageSource.cause !== EntityDamageCause.void) return void (ev.cancel = true);
  if (quem && t < (enganados.get(quem.id) ?? 0)) ev.cancel = true;
});

// ======================= Duplo Desbotado =======================
function estoura(id: string, d: Duplo) {
  duplos.delete(id);
  d.apaga();
  const dono = world.getAllPlayers().find((p) => p.id === id);
  const meio = up(d.pos, 1);
  tentar("estouro do duplo", () => {
    vfx(d.dim, "sha_onda", up(d.pos, 0.2), { x: 0, y: 0, z: 1 }, { tam: 0.8 });
    fx(d.dim, "fendas:burst", meio, { color: PRATA, count: 30, speed: 5, size: 0.1 });
    fx(d.dim, "fendas:smoke", meio, { color: CINZA, count: 14, radius: 0.8, size: 0.6 });
    sound(d.dim, "random.glass", d.pos, 0.8, 0.6);
    for (const e of enemiesNear(d.dim, d.pos, 3.5, dono)) {
      if (cruzaNevoa(d.dim, d.pos, e.location)) continue;
      dealDamage(e, d.dano, dono, "magic", "trevas");
      if (chefe(e)) e.addEffect("slowness", 30, { amplifier: 0, showParticles: false });
      else empurra(e, norm(sub(e.location, d.pos)), 0.9, 0.3);
    }
  });
}
function atrai(d: Duplo) {
  const t = now();
  let n = 0;
  for (const e of enemiesNear(d.dim, d.pos, 9)) {
    if (n >= 6 || chefe(e) || !living(e) || cruzaNevoa(d.dim, d.pos, e.location)) continue;
    n++;
    enganados.set(e.id, t + 6);
    tentar("atrair para o duplo", () => {
      e.setRotation({ x: 0, y: (Math.atan2(-(d.pos.x - e.location.x), d.pos.z - e.location.z) * 180) / Math.PI });
      e.addEffect("slowness", 10, { amplifier: 2, showParticles: false });
      if (distXZ(e.location, d.pos) > 1.6 && e.isOnGround) {
        const v = norm({ x: d.pos.x - e.location.x, y: 0, z: d.pos.z - e.location.z });
        e.applyImpulse({ x: v.x * 0.22, y: 0.02, z: v.z * 0.22 });
      }
    });
  }
}

poder({
  id: "duplo_desbotado",
  raca: "shadar",
  ordem: 2,
  name: "Duplo Desbotado",
  desc: "Você deixa um duplo por 6 segundos e some por um instante. Inimigos comuns vão atrás dele e os golpes deles não acertam ninguém. No fim ele estoura: 5 de dano, mais 0,3 por ponto de Destreza. Chefes não se enganam, mas levam o estouro.",
  st: 30,
  cd: 600,
  cast: (p) => {
    const velho = duplos.get(p.id);
    if (velho) estoura(p.id, velho);
    const dim = p.dimension;
    const pos = { ...p.location };
    const d: Duplo = { dim, pos, ate: now() + 120, dano: 5 + 0.3 * total(getData(p), "des"), apaga: mantem(dim, "sha_vulto", () => pos, 122, 40) };
    duplos.set(p.id, d);
    p.addEffect("invisibility", 40, { amplifier: 0, showParticles: false });
    playAct(p, "cast_raise");
    fx(dim, "fendas:smoke", up(pos, 1), { color: CINZA, count: 16, radius: 0.6, size: 0.6 });
    fx(dim, "fendas:wisp", up(pos, 1), { color: VIOLETA, count: 5 });
    sound(dim, "mob.endermen.portal", pos, 0.6, 1.6);
    return true;
  },
});

// ======================= Costurar a Sombra =======================
function descostura(id: string) {
  const c = costuras.get(id);
  if (!c) return;
  costuras.delete(id);
  c.apaga();
  tentar("soltar a costura", () => {
    if (!c.e.isValid) return;
    c.e.removeEffect("slowness");
    getMarks(c.e).markedUntil = 0;
  });
}

poder({
  id: "costurar_sombra",
  raca: "shadar",
  ordem: 3,
  name: "Costurar a Sombra",
  desc: "Prende um inimigo pela própria sombra por 4 segundos: ele não sai do lugar e recebe 15% mais dano do grupo. Inimigos fortes ficam presos metade do tempo. Chefes só ficam um pouco mais lentos e expostos.",
  mp: 25,
  cd: 400,
  cast: (p) => {
    const t = eyeRay(p, 14);
    if (!t || !living(t)) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    const dim = p.dimension;
    playAct(p, "cast_forward");
    for (let k = 0.15; k < 1; k += 0.12) {
      const a = p.location;
      fx(dim, "fendas:mote", { x: a.x + (t.location.x - a.x) * k, y: a.y + 0.1, z: a.z + (t.location.z - a.z) * k }, { color: VIOLETA, size: 0.16, life: 0.7, speed: 0 });
    }
    sound(dim, "item.trident.throw", t.location, 0.7, 0.6);
    if (chefe(t)) {
      t.addEffect("slowness", 40, { amplifier: 0, showParticles: false });
      getMarks(t).markedUntil = now() + 60;
      addPostureExt(t, 20);
      vfx(dim, "sha_costura", up(t.location, 0.1), { x: 0, y: 0, z: 1 }, { tam: 1.4 });
      msg(p, "§7Ele é grande demais: a costura só o atrasa.");
      return true;
    }
    if (t.typeId === "minecraft:player") {
      efeitoHostil(t, "slowness", PVP.controle, { amplifier: 250, showParticles: false });
      return true;
    }
    descostura(t.id);
    const ticks = ehForte(t) ? 40 : 80;
    const ponto = chao(dim, t.location);
    costuras.set(t.id, { e: t, dono: p.id, ponto, ate: now() + ticks, apaga: mantem(dim, "sha_costura", () => up(ponto, 0.05), ticks, 40) });
    getMarks(t).markedUntil = now() + ticks;
    t.addEffect("slowness", ticks, { amplifier: 250, showParticles: false });
    return true;
  },
});

// ======================= Virar Sombra =======================
function deixaSombra(id: string, p?: Player) {
  if (!sombras.delete(id)) return;
  if (!p?.isValid) return;
  tentar("voltar da sombra", () => {
    const r = getRT(p);
    r.livreEm = 0;
    r.dodgeUntil = 0;
    p.removeEffect("invisibility");
    p.removeEffect("speed");
    fx(p.dimension, "fendas:smoke", up(p.location, 1), { color: CINZA, count: 12, radius: 0.6, size: 0.5 });
    sound(p.dimension, "mob.endermen.portal", p.location, 0.5, 0.8);
  });
}
aoPerder(deixaSombra);

poder({
  id: "virar_sombra",
  raca: "shadar",
  ordem: 4,
  name: "Virar Sombra",
  desc: "Por 4 segundos você é só sombra: nada te fere, você corre mais e passa pelo meio deles, mas não consegue ferir ninguém.",
  st: 40,
  cd: 900,
  cast: (p) => {
    sombras.set(p.id, now() + 80);
    ocupa(p, 80);
    getRT(p).dodgeUntil = now() + 80; // golpes de chefe que prendem também leem a esquiva
    p.addEffect("invisibility", 80, { amplifier: 0, showParticles: false });
    p.addEffect("speed", 80, { amplifier: 1, showParticles: false });
    fx(p.dimension, "fendas:smoke", up(p.location, 1), { color: CINZA, count: 22, radius: 0.7, size: 0.7 });
    vfx(p.dimension, "sha_onda", up(p.location, 0.2), { x: 0, y: 0, z: 1 }, { tam: 0.5 });
    sound(p.dimension, "mob.endermen.portal", p.location, 0.7, 0.5);
    return true;
  },
});

// ======================= Mil Anos =======================
poder({
  id: "mil_anos",
  raca: "shadar",
  ordem: 5,
  name: "Mil Anos",
  desc: "Cobra de todos à sua volta o que você sofreu nos últimos 8 segundos: cada inimigo leva o dobro (até 60). Chefes levam o mesmo tanto (até 30). Sem ferida recente, não há o que cobrar.",
  st: 40,
  cd: 4800,
  cast: (p) => {
    const t = now();
    const divida = (feridas.get(p.id) ?? []).filter((f) => t - f.t <= MEMORIA).reduce((s, f) => s + f.d, 0);
    if (divida < 1) {
      msg(p, "§7Ninguém te deve nada ainda.");
      return false;
    }
    feridas.delete(p.id);
    const dim = p.dimension;
    const c = { ...p.location };
    playAct(p, "roar");
    vfx(dim, "sha_onda", up(c, 0.2), { x: 0, y: 0, z: 1 }, { tam: 2.2 });
    fx(dim, "fendas:converge", up(c, 1), { color: PRATA, radius: 5, life: 0.5, count: 70 });
    fx(dim, "fendas:ring", up(c, 0.3), { color: VIOLETA, radius: 8, count: 56, size: 0.25 });
    sound(dim, "mob.wither.spawn", c, 0.35, 1.5);
    sound(dim, "block.bell.hit", c, 1, 0.5);
    for (const e of enemiesNear(dim, c, 8, p)) {
      if (cruzaNevoa(dim, c, e.location)) continue;
      const meio = up(e.location, 1);
      dealDamage(e, chefe(e) ? Math.min(30, divida) : Math.min(60, divida * 2), p, "magic", "trevas");
      for (let k = 0.2; k < 1; k += 0.2)
        fx(dim, "fendas:mote", { x: c.x + (meio.x - c.x) * k, y: c.y + 1 + (meio.y - c.y - 1) * k, z: c.z + (meio.z - c.z) * k }, { color: PRATA, size: 0.14, life: 0.5, speed: 0 });
      fx(dim, "fendas:burst", meio, { color: VIOLETA, count: 14, speed: 3 });
    }
    return true;
  },
});

// a 1ª já existe em classes/abilities.ts
if (!poderesDe("shadar").some((d) => d.id === "passo_veu")) poder({ ...ABILITIES.get("passo_veu")!, raca: "shadar", ordem: 1 });

// ======================= passo e limpeza =======================
system.runInterval(() => {
  const t = now();
  for (const [id, c] of costuras) {
    tentar("segurar a costura", () => {
      if (!c.e.isValid || !living(c.e) || t >= c.ate || distXZ(c.e.location, c.ponto) > 6) return descostura(id);
      if (distXZ(c.e.location, c.ponto) > 0.25 || c.e.location.y - c.ponto.y > 0.6) {
        c.e.clearVelocity();
        c.e.tryTeleport(c.ponto);
      }
    });
  }
}, 1);
system.runInterval(() => {
  const t = now();
  for (const [id, d] of duplos) {
    if (t >= d.ate) estoura(id, d);
    else tentar("duplo", () => atrai(d));
  }
  for (const [id, ate] of enganados) if (t >= ate) enganados.delete(id);
  for (const [id, ate] of sombras) {
    const p = world.getAllPlayers().find((x) => x.id === id);
    if (t >= ate || !p) deixaSombra(id, p);
    else tentar("rastro da sombra", () => fx(p.dimension, "fendas:smoke", up(p.location, 0.7), { color: CINZA, count: 3, radius: 0.3, size: 0.45, life: 0.5 }));
  }
}, 2);
aoPerder((id) => {
  const d = duplos.get(id);
  if (d) {
    duplos.delete(id);
    d.apaga();
  }
  for (const [eid, c] of costuras) if (c.dono === id) descostura(eid);
  feridas.delete(id);
});
