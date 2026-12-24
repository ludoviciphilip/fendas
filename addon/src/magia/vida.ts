/** Domínio Vida (milagres, FÉ): raízes, dar a própria vida e fazer crescer. */
import { Block, BlockPermutation, Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { ABILITIES, Ability, afterSpell, overchargeMult, potencia, targetPoint } from "../classes/abilities";
import { cura } from "../core/cura";
import { flash } from "../core/light";
import { RGBA, alive, dealDamage, distXZ, fx, living, log, msg, norm, now, playersNear, sound, sub, up } from "../core/util";
import { defineConjuracao } from "./conjuracao";
import { forte } from "./estados";
import { alcanca, area } from "./formas";
import { freios } from "./freios";

const def = (a: Ability) => ABILITIES.set(a.id, a);
const VERDE: RGBA = [0.45, 0.85, 0.35, 0.95];
const CASCA: RGBA = [0.38, 0.26, 0.13, 1];
const SEIVA: RGBA = [0.8, 1, 0.55, 0.9];

const chefe = (e: Entity) => {
  try {
    return ["boss", "fendas_boss", "fendas_miniboss"].some((f) => e.matches({ families: [f] }));
  } catch {
    return true; // na dúvida, nunca prende
  }
};

// ======================= RAÍZES =======================
export const RAIZ_DURA = 80;
export const RAIZ_RAIO = 3;
const RAIZ_FOLGA = 100;
const presos = new Map<string, { e: Entity; ponto: Vector3; ate: number }>();
const imunes = new Map<string, number>();
freios.preso = (e) => presos.has(e.id);

function brota(e: Entity) {
  const q = e.location;
  for (let k = 0; k < 3; k++) {
    const a = (k / 3) * Math.PI * 2 + now() * 0.02;
    const base = { x: q.x + Math.cos(a) * 0.55, y: q.y + 0.35, z: q.z + Math.sin(a) * 0.55 };
    fx(e.dimension, "fendas:streak", base, { color: CASCA, dir: norm({ x: -Math.cos(a) * 0.5, y: 0.8, z: -Math.sin(a) * 0.5 }), radius: 0.9, size: 0.14, life: 0.55 });
  }
  fx(e.dimension, "fendas:leaves", up(q, 0.4), { color: VERDE, count: 3, radius: 0.5, speed: 0.6 });
}

function enraiza(e: Entity) {
  if (!living(e)) return;
  if (chefe(e)) {
    e.addEffect("slowness", 60, { amplifier: 1, showParticles: false });
    brota(e);
    return;
  }
  if (presos.has(e.id) || now() < (imunes.get(e.id) ?? 0)) return;
  const dura = forte(e) ? RAIZ_DURA / 2 : RAIZ_DURA;
  presos.set(e.id, { e, ponto: { ...e.location }, ate: now() + dura });
  imunes.set(e.id, now() + dura + RAIZ_FOLGA);
  e.addEffect("slowness", dura, { amplifier: 250, showParticles: false });
  brota(e);
  sound(e.dimension, "dig.grass", e.location, 1, 0.6);
}

defineConjuracao("raizes_vivas", { tempo: 11, gesto: "slam", cor: VERDE, som: "dig.grass", tom: 0.5 });
def({
  id: "raizes_vivas",
  name: "Raízes Vivas",
  desc: "Raízes irrompem no alvo e prendem os inimigos no lugar por 4 segundos, causando 5 de dano. Os mais fortes se soltam na metade do tempo, e os chefes só ficam mais lentos.",
  mp: 28,
  cd: 240,
  cast: (p) => {
    const dim = p.dimension;
    const c = targetPoint(p, 16);
    const dano = SKILLS.raizes_vivas.base * potencia() * overchargeMult(p).mult;
    let saiu = false;
    const ok = area(
      p,
      {
        dominio: "luz",
        dano: 0,
        aoTocar: (e) => {
          dealDamage(e, dano, p, "magic", "fisico");
          enraiza(e);
        },
      },
      {
        centro: c,
        raio: RAIZ_RAIO,
        aviso: 10,
        dura: 6,
        cada: 2,
        visual: (q) => {
          if (saiu) return;
          saiu = true;
          fx(dim, "fendas:burst", up(q, 0.2), { color: CASCA, count: 24, speed: 3, size: 0.11 });
          fx(dim, "fendas:leaves", up(q, 0.6), { color: VERDE, count: 14, radius: RAIZ_RAIO * 0.6, speed: 1.5 });
          sound(dim, "use.roots", q, 1, 0.6);
          system.runTimeout(() => fx(dim, "fendas:mote", up(q, 0.5), { color: SEIVA, count: 10, speed: 0.4, size: 0.07 }), 12);
        },
      }
    );
    if (!ok) return false;
    fx(dim, "fendas:converge", up(c, 0.2), { color: VERDE, radius: 1.6, life: 0.5, count: 28 });
    afterSpell(p);
    return true;
  },
});

// ======================= DOM DA VIDA =======================
export const DOM_PARTE = 0.3;
/** o que sempre fica com quem dá */
export const DOM_RESERVA = 0.15;
export const DOM_ALCANCE = 10;

const vida = (p: Player) => p.getComponent("minecraft:health")!;
const sobra = (p: Player) => Math.min(DOM_PARTE, vida(p).currentValue / vida(p).effectiveMax - DOM_RESERVA);
const falta = (q: Player) => 1 - vida(q).currentValue / vida(q).effectiveMax;

/** o amigo ferido na direção do olhar */
function amigoNaMira(p: Player): Player | undefined {
  const olho = p.getHeadLocation();
  const dir = p.getViewDirection();
  let melhor: Player | undefined;
  let nota = 0.85; // abertura de uns 30 graus
  for (const q of playersNear(p.dimension, p.location, DOM_ALCANCE)) {
    if (q.id === p.id || !living(q) || falta(q) < 0.02 || !alcanca(p.dimension, olho, q)) continue;
    const d = norm(sub(up(q.location, 0.9), olho));
    const n = d.x * dir.x + d.y * dir.y + d.z * dir.z;
    if (n > nota) [melhor, nota] = [q, n];
  }
  return melhor;
}

/** passa a vida de um para o outro; devolve a fração entregue. Sem dano: não pode matar nem contar como golpe */
function passa(p: Player, q: Player): number {
  if (!p.isValid || !q.isValid || !living(p) || !living(q) || p.dimension.id !== q.dimension.id) return 0;
  const parte = Math.min(sobra(p), falta(q));
  if (parte <= 0) return 0;
  const h = vida(p);
  h.setCurrentValue(Math.max(1, h.currentValue - h.effectiveMax * parte));
  cura(q, vida(q).effectiveMax * parte);
  return parte;
}

defineConjuracao("dom_vida", { tempo: 10, gesto: "cast_forward", cor: SEIVA, som: "beacon.activate", tom: 1.1 });
def({
  id: "dom_vida",
  name: "Dom da Vida",
  desc: "Você entrega até 30% da própria vida ao amigo ferido à sua frente. Nunca tira o bastante para derrubar você.",
  mp: 15,
  cd: 200,
  cast: (p) => {
    const q = amigoNaMira(p);
    if (!q || sobra(p) <= 0) {
      msg(p, q ? "§7Você está fraco demais para dar mais de si." : "§7Nenhum amigo ferido à sua frente.");
      return false;
    }
    const dim = p.dimension;
    fx(dim, "fendas:converge", up(p.location, 1), { color: SEIVA, radius: 1.2, life: 0.3, count: 24 });
    // o fio viaja até o amigo; a vida só muda de dono quando chega
    for (let k = 1; k <= 8; k++)
      system.runTimeout(() => {
        if (!p.isValid || !q.isValid) return;
        const a = up(p.location, 1.1), b = up(q.location, 1.1);
        fx(dim, "fendas:glow", { x: a.x + ((b.x - a.x) * k) / 8, y: a.y + ((b.y - a.y) * k) / 8 + Math.sin((k / 8) * Math.PI) * 0.6, z: a.z + ((b.z - a.z) * k) / 8 }, { color: SEIVA, size: 0.3, life: 0.3 });
      }, k);
    system.runTimeout(() => {
      try {
        if (!passa(p, q)) return;
        fx(q.dimension, "fendas:column", q.location, { color: VERDE, radius: 0.5, count: 18, speed: 2 });
        fx(q.dimension, "fendas:mote", up(q.location, 2), { color: SEIVA, count: 8, speed: 0.5, size: 0.1 });
        flash(q.dimension, up(q.location, 1.2), 12, 5);
        sound(q.dimension, "random.orb", q.location, 0.7, 0.7);
        msg(q, `§a${p.name} lhe deu parte da própria vida.`);
      } catch (e) {
        log("dom da vida falhou", String(e));
      }
    }, 9);
    sound(dim, "mob.warden.heartbeat", p.location, 0.9, 1.2);
    afterSpell(p);
    return true;
  },
});

// ======================= FLORESCER =======================
export const MAX_PLANTAS = 8;
export const ESTAGIOS = 2;
const PLANTAS = new Set(["wheat", "carrots", "potatoes", "beetroot", "torchflower_crop", "pumpkin_stem", "melon_stem"].map((n) => "minecraft:" + n));
export const MUDAS: Record<string, string> = {
  "minecraft:oak_sapling": "minecraft:oak_tree_feature",
  "minecraft:birch_sapling": "minecraft:birch_tree_feature",
  "minecraft:spruce_sapling": "minecraft:spruce_tree_feature",
  "minecraft:jungle_sapling": "minecraft:jungle_tree_feature",
  "minecraft:acacia_sapling": "minecraft:savanna_tree_feature",
  "minecraft:cherry_sapling": "minecraft:cherry_tree_feature",
};

const madura = (b: Block) => Number(b.permutation.getState("growth") ?? 0) >= 7;
const cresceria = (b: Block) => (PLANTAS.has(b.typeId) && !madura(b)) || !!MUDAS[b.typeId];

/** o que há para crescer em volta, do meio para fora: no máximo oito plantas e uma muda */
function canteiro(dim: Dimension, c: Vector3): Block[] {
  const achadas: Block[] = [];
  for (let x = -2; x <= 2; x++)
    for (let z = -2; z <= 2; z++)
      for (let y = -1; y <= 1; y++) {
        const b = dim.getBlock({ x: Math.floor(c.x) + x, y: Math.floor(c.y + 0.1) + y, z: Math.floor(c.z) + z });
        if (b && cresceria(b)) achadas.push(b);
      }
  achadas.sort((a, b) => distXZ(a.center(), c) - distXZ(b.center(), c));
  let mudas = 0;
  return achadas.filter((b) => !MUDAS[b.typeId] || !mudas++).slice(0, MAX_PLANTAS);
}

function cresce(dim: Dimension, q: Vector3): boolean {
  const b = dim.getBlock(q);
  if (!b || !cresceria(b)) return false; // colhida ou quebrada no meio do caminho
  const arvore = MUDAS[b.typeId];
  if (!arvore) {
    b.setPermutation(b.permutation.withState("growth", Math.min(7, Number(b.permutation.getState("growth") ?? 0) + ESTAGIOS)));
    return true;
  }
  const antes = b.permutation;
  b.setType("minecraft:air");
  try {
    if (dim.placeFeature(arvore, b.location)) return true;
  } catch (e) {
    log("florescer: árvore não saiu", arvore, String(e));
  }
  dim.getBlock(q)?.setPermutation(BlockPermutation.resolve(antes.type.id, antes.getAllStates())); // sem espaço: a muda fica
  return false;
}

defineConjuracao("florescer", { tempo: 30, gesto: "cast_raise", cor: VERDE, som: "item.bone_meal.use", tom: 0.6, interrompe: true });
def({
  id: "florescer",
  name: "Florescer",
  desc: "Faz a vida apressar o passo num canteiro pequeno: até oito plantações avançam um pouco, ou uma muda vira árvore. Cansa muito e demora a voltar.",
  mp: 70,
  cd: 3600,
  cast: (p) => {
    const dim = p.dimension;
    const plantas = canteiro(dim, targetPoint(p, 8)).map((b) => ({ ...b.location }));
    if (!plantas.length) {
      msg(p, "§7Não há nada aqui que possa crescer.");
      return false;
    }
    plantas.forEach((q, i) => {
      const meio = { x: q.x + 0.5, y: q.y + 0.3, z: q.z + 0.5 };
      fx(dim, "fendas:converge", meio, { color: VERDE, radius: 0.8, life: 0.4, count: 8 });
      system.runTimeout(() => {
        try {
          if (!cresce(dim, q)) return;
          fx(dim, "fendas:mote", up(meio, 0.3), { color: SEIVA, count: 8, speed: 0.6, size: 0.09 });
          fx(dim, "fendas:leaves", up(meio, 0.5), { color: VERDE, count: 4, radius: 0.3 });
          sound(dim, "item.bone_meal.use", meio, 0.7, 0.9 + i * 0.07);
        } catch (e) {
          log("florescer falhou", String(e));
        }
      }, 8 + i * 3);
    });
    sound(dim, "random.levelup", p.location, 0.3, 0.6);
    afterSpell(p);
    return true;
  },
});

// ======================= passo =======================
function segura() {
  for (const [id, x] of presos) {
    if (!alive(x.e) || !living(x.e) || now() >= x.ate) {
      presos.delete(id);
      continue;
    }
    try {
      if (distXZ(x.e.location, x.ponto) > 0.35 || x.e.location.y - x.ponto.y > 0.6) {
        x.e.clearVelocity();
        x.e.tryTeleport(x.ponto);
      }
      if (now() % 10 < 2) brota(x.e);
    } catch (e) {
      log("raízes falharam", String(e));
      presos.delete(id);
    }
  }
}
function inicia() {
  system.runInterval(segura, 2);
  system.runInterval(() => {
    for (const [id, t] of imunes) if (now() >= t) imunes.delete(id);
  }, 200);
  world.afterEvents.entityRemove.subscribe((ev) => void presos.delete(ev.removedEntityId));
}
world.afterEvents.worldLoad.subscribe(() => system.run(inicia));

export const vidaTeste = { presos, imunes, canteiro, cresce };
