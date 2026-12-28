/** Domínio Vida (milagres, FÉ): raízes, dar a própria vida e fazer crescer. */
import { feridoNaAula } from "./aula";
import { Block, BlockPermutation, Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { ABILITIES, Ability, afterSpell, overchargeMult, potencia, targetPoint } from "../classes/abilities";
import { cura } from "../core/cura";
import { flash } from "../core/light";
import { vfx } from "../core/vfx";
import { RGBA, alive, dealDamage, distXZ, fx, living, log, msg, norm, now, playersNear, sound, sub, up } from "../core/util";
import { defineConjuracao } from "./conjuracao";
import { forte } from "./estados";
import { alcanca, area } from "./formas";
import { freios } from "./freios";
import { estica, junto, porte, rumoDe, tira } from "./vfx_segue";
import { efeitoHostil } from "../combat/pvp";
import { larga } from "./favores";

const def = (a: Ability) => ABILITIES.set(a.id, a);
const VERDE: RGBA = [0.45, 0.85, 0.35, 0.95];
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

/** raízes sobem em volta do alvo, seguram enquanto `preso` valer e secam */
function brota(e: Entity, preso: () => boolean) {
  const dim = e.dimension;
  const tam = porte(e);
  const frente = e.getViewDirection();
  junto(e, "mg_raiz_brota", 0, { tam });
  system.runTimeout(() => {
    if (!alive(e)) return;
    const onde = { ...e.location };
    const seca = () => {
      tira(r);
      vfx(dim, "mg_raiz_seca", onde, frente, { tam });
    };
    const r = preso() ? junto(e, "mg_raiz", 0, { tam }) : undefined;
    if (!r) return void vfx(dim, "mg_raiz_seca", onde, frente, { tam });
    const id = system.runInterval(() => {
      if (r.isValid && alive(e) && preso()) return void Object.assign(onde, e.location);
      system.clearRun(id);
      seca();
    }, 2);
  }, 11);
}

export function enraiza(e: Entity, max = RAIZ_DURA) {
  if (!living(e)) return;
  if (e.typeId === "minecraft:player") return efeitoHostil(e, "slowness", max, { amplifier: 250, showParticles: false });
  if (chefe(e)) {
    e.addEffect("slowness", 60, { amplifier: 1, showParticles: false });
    const ate = now() + 60;
    brota(e, () => now() < ate);
    return;
  }
  if (presos.has(e.id) || now() < (imunes.get(e.id) ?? 0)) return;
  const dura = forte(e) ? max / 2 : max;
  presos.set(e.id, { e, ponto: { ...e.location }, ate: now() + dura });
  imunes.set(e.id, now() + dura + (max < RAIZ_DURA ? 40 : RAIZ_FOLGA));
  e.addEffect("slowness", dura, { amplifier: 250, showParticles: false });
  brota(e, () => presos.has(e.id));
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
        raio: larga(p, "raizes_vivas", RAIZ_RAIO),
        aviso: 10,
        dura: 6,
        cada: 2,
        visual: (q) => {
          if (saiu) return;
          saiu = true;
          vfx(dim, "mg_rompe", q, rumoDe(p.location, q));
          sound(dim, "use.roots", q, 1, 0.6);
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
  for (const q of playersNear(p.dimension, p.location, larga(p, "dom_vida", DOM_ALCANCE))) {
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
    const q = amigoNaMira(p) ?? (feridoNaAula.f?.(p) as Player | undefined);
    if (!q || sobra(p) <= 0) {
      msg(p, q ? "§7Você está fraco demais para dar mais de si." : "§7Nenhum amigo ferido à sua frente.");
      return false;
    }
    const dim = p.dimension;
    // o fio cresce até o amigo; a vida só muda de dono quando chega
    const fio = vfx(dim, "mg_fio_vida", up(p.location, 1.1), rumoDe(p.location, q.location));
    let k = 0;
    const estende = () => {
      const a = up(p.location, 1.1),
        b = up(q.location, 1.1),
        t = Math.min(1, k / 8);
      estica(fio, a, { x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t, z: a.z + (b.z - a.z) * t });
    };
    estende();
    const id = system.runInterval(() => {
      k++;
      if (k < 18 && p.isValid && q.isValid && p.dimension.id === q.dimension.id) return estende();
      system.clearRun(id);
      tira(fio);
    }, 1);
    system.runTimeout(() => {
      try {
        if (!passa(p, q)) return;
        junto(q, "mg_floracao", 2.5, { olhando: true });
        fx(q.dimension, "fendas:mote", up(q.location, 2), { color: SEIVA, count: 4, speed: 0.5, size: 0.08 });
        flash(q.dimension, up(q.location, 1.2), 12, 5);
        sound(q.dimension, "random.orb", q.location, 0.7, 0.7);
        if (q.typeId === "minecraft:player") msg(q, `§a${p.name} lhe deu parte da própria vida.`);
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
/** o canteiro de 5 por 5 inteiro */
export const MAX_PLANTAS = 25;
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

/** o que há para crescer em volta, do meio para fora: no máximo o canteiro cheio e uma muda */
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
    // a flor-tocha madura é outro bloco, não um estágio da muda
    if (b.typeId === "minecraft:torchflower_crop") b.setType("minecraft:torchflower");
    else b.setPermutation(b.permutation.withState("growth", 7));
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
  desc: "Faz a vida apressar o passo num canteiro de cinco por cinco: as plantações crescem até o fim, e uma muda vira árvore. Volta depois de um minuto.",
  mp: 50,
  cd: 1200,
  cast: (p) => {
    const dim = p.dimension;
    const plantas = canteiro(dim, targetPoint(p, 8)).map((b) => ({ ...b.location }));
    if (!plantas.length) {
      msg(p, "§7Não há nada aqui que possa crescer.");
      return false;
    }
    const soma = plantas.reduce((a, q) => ({ x: a.x + q.x + 0.5, y: Math.min(a.y, q.y), z: a.z + q.z + 0.5 }), { x: 0, y: Infinity, z: 0 });
    vfx(dim, "mg_ramada", { x: soma.x / plantas.length, y: soma.y, z: soma.z / plantas.length }, p.getViewDirection());
    // em onda, do meio para fora (o canteiro já vem nessa ordem); poucos desenhos e sons para o canteiro cheio
    const centro = { ...plantas[0] };
    plantas.forEach((q, i) => {
      const meio = { x: q.x + 0.5, y: q.y + 0.3, z: q.z + 0.5 };
      system.runTimeout(() => {
        try {
          if (!cresce(dim, q)) return;
          if (i % 5 === 0) vfx(dim, "mg_broto", { x: meio.x, y: q.y, z: meio.z }, rumoDe(meio, p.location));
          if (i % 3 === 0) sound(dim, "item.bone_meal.use", meio, 0.7, 0.9 + i * 0.03);
          fx(dim, "fendas:mote", up(meio, 0.3), { color: SEIVA, count: 2, speed: 0.6, size: 0.08 });
        } catch (e) {
          log("florescer falhou", String(e));
        }
      }, 8 + Math.round(Math.hypot(q.x - centro.x, q.z - centro.z) * 6));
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
