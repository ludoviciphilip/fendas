/** Domínio Tempo (feitiços, INT): tempo lento, retroceder e apressar. */
import { Dimension, Entity, InputPermissionCategory, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, Ability, afterSpell, targetPoint } from "../classes/abilities";
import { zonasLentas } from "../combat/projectiles";
import { getRT } from "../combat/state";
import { cura } from "../core/cura";
import { flash } from "../core/light";
import { COL, RGBA, enemiesNear, fx, living, log, msg, norm, now, playersNear, sound, sub, up } from "../core/util";
import { defineConjuracao } from "./conjuracao";
import { forte } from "./estados";
import { area } from "./formas";
import { freios } from "./freios";

const def = (a: Ability) => ABILITIES.set(a.id, a);
const AMBAR: RGBA = [1, 0.82, 0.45, 0.9];
const AREIA: RGBA = [0.85, 0.75, 0.6, 0.55];
const AZUL: RGBA = [0.6, 0.75, 1, 0.9];

/** ligado pelo main à névoa das arenas: importar boss/nevoa daqui mudaria a ordem em que os módulos sobem */
export const arenaTempo: { cruza: (dim: Dimension, a: Vector3, b: Vector3) => boolean } = { cruza: () => false };

const chefe = (e: Entity) => {
  try {
    return ["boss", "fendas_boss", "fendas_miniboss"].some((f) => e.matches({ families: [f] }));
  } catch {
    return true; // na dúvida, o mais fraco
  }
};

// ======================= TEMPO LENTO =======================
export const LENTO_DURA = 120;
export const LENTO_RAIO = 4.5;
/** id → tick até quando o inimigo espera mais entre golpes */
const atrasados = new Map<string, number>();
freios.devagar = (e) => now() < (atrasados.get(e.id) ?? 0);

function atrasa(dim: Dimension, c: Vector3) {
  for (const e of enemiesNear(dim, c, LENTO_RAIO)) {
    if (!living(e)) continue;
    // efeito curto e renovado: quem sai da área volta ao normal logo
    e.addEffect("slowness", 15, { amplifier: chefe(e) ? 0 : forte(e) ? 1 : 3, showParticles: false });
    if (!chefe(e)) atrasados.set(e.id, now() + 15);
  }
}

defineConjuracao("tempo_lento", { tempo: 14, gesto: "cast_raise", cor: AMBAR, som: "block.bell.hit", tom: 0.5 });
def({
  id: "tempo_lento",
  name: "Tempo Lento",
  desc: "Por 6 segundos o tempo engrossa num ponto: inimigos e os tiros deles andam devagar ali dentro. Os mais fortes resistem, e os chefes quase não sentem.",
  mp: 35,
  cd: 400,
  cast: (p) => {
    const dim = p.dimension;
    const c = targetPoint(p, 16);
    const zona = { dim: dim.id, c: up(c, 1), r: LENTO_RAIO, fator: (q: { owner?: Entity }) => (q.owner?.isValid && chefe(q.owner) ? 0.75 : 0.35) };
    let aberta = false;
    const ok = area(p, { dominio: "luz", dano: 0 }, {
      centro: c,
      raio: LENTO_RAIO,
      aviso: 8,
      dura: LENTO_DURA,
      cada: 5,
      visual: (q, t) => {
        if (!aberta) {
          aberta = true;
          zonasLentas.add(zona);
          // prazo próprio: a zona some mesmo se quem lançou sair no meio
          system.runTimeout(() => {
            zonasLentas.delete(zona);
            sound(dim, "beacon.deactivate", q, 0.6, 0.6);
            fx(dim, "fendas:mote", up(q, 1), { color: AMBAR, count: 14, speed: 1.5, size: 0.08 });
          }, LENTO_DURA);
          fx(dim, "fendas:converge", up(q, 1.2), { color: AMBAR, radius: LENTO_RAIO, life: 0.6, count: 40 });
          flash(dim, up(q, 1.2), 12, 6);
        }
        // grãos quase parados no ar, como areia presa: o meio fica limpo
        for (let k = 0; k < 6; k++) {
          const a = (k / 6) * Math.PI * 2 + t * 0.01;
          fx(dim, "fendas:mote", { x: q.x + Math.cos(a) * LENTO_RAIO * 0.85, y: q.y + 0.4 + ((k * 0.55 + t * 0.008) % 2.4), z: q.z + Math.sin(a) * LENTO_RAIO * 0.85 }, { color: AREIA, count: 1, speed: 0.04, size: 0.1, life: 1 });
        }
        if (t % 30 === 0) sound(dim, "note.hat", q, 0.7, 0.6);
      },
      aoPasso: (q) => atrasa(dim, q),
    });
    if (!ok) return false;
    sound(dim, "mob.warden.sonic_charge", c, 0.3, 0.5);
    afterSpell(p);
    return true;
  },
});

// ======================= RETROCEDER =======================
export const PASSADO = 100; // 5 s
const CADA = 5;
export const VOLTA_VIDA = 0.6; // quanto da vida perdida volta
interface Instante {
  t: number;
  pos: Vector3;
  dim: string;
  vida: number;
}
const historia = new Map<string, Instante[]>();

/** pés e cabeça livres, chão por perto e nada que queime */
function cabe(dim: Dimension, q: Vector3): boolean {
  try {
    const livre = (dy: number) => {
      const b = dim.getBlock({ x: q.x, y: q.y + dy, z: q.z });
      return !!b && (b.isAir || b.isLiquid || b.typeId.startsWith("minecraft:light_block") || b.typeId.startsWith("fendas:luz_")) && !b.typeId.includes("lava");
    };
    if (!livre(0.1) || !livre(1.6)) return false;
    for (let dy = 0; dy >= -4; dy--) {
      const b = dim.getBlock({ x: q.x, y: q.y + dy - 0.5, z: q.z });
      if (b && !b.isAir && !b.typeId.startsWith("minecraft:light_block")) return !/lava|fire|magma|campfire|cactus/.test(b.typeId);
    }
    return false;
  } catch {
    return false;
  }
}

/** o instante mais antigo cujo lugar ainda dá para ocupar, e a vida de cinco segundos atrás */
function destino(p: Player): { pos: Vector3; vida: number } | undefined {
  const l = (historia.get(p.id) ?? []).filter((i) => i.dim === p.dimension.id && now() - i.t <= PASSADO + CADA);
  if (!l.length || now() - l[0].t < 20) return undefined;
  const onde = l.find((i) => !arenaTempo.cruza(p.dimension, p.location, i.pos) && cabe(p.dimension, i.pos));
  return onde && { pos: onde.pos, vida: l[0].vida };
}

defineConjuracao("retroceder", { tempo: 6, gesto: "cast_raise", cor: AZUL, som: "beacon.deactivate", tom: 1.8 });
def({
  id: "retroceder",
  name: "Retroceder",
  desc: "Você volta para onde estava há 5 segundos e recupera parte da vida que perdeu desde então. Não devolve mana nem itens, não atravessa a névoa de um chefe e não traz ninguém de volta da morte.",
  mp: 45,
  cd: 900,
  cast: (p) => {
    const d = living(p) && !p.getComponent("minecraft:riding") && p.inputPermissions.isPermissionCategoryEnabled(InputPermissionCategory.Movement) ? destino(p) : undefined;
    if (!d) {
      msg(p, "§7Não há um instante seguro para onde voltar.");
      return false;
    }
    const dim = p.dimension;
    const de = { ...p.location };
    const h = p.getComponent("minecraft:health")!;
    fx(dim, "fendas:spiral", de, { color: AZUL, radius: 0.9, count: 24, speed: 3 });
    p.teleport(d.pos, { keepVelocity: false });
    p.addEffect("slow_falling", 20, { showParticles: false });
    if (d.vida > h.currentValue) cura(p, (d.vida - h.currentValue) * VOLTA_VIDA);
    historia.delete(p.id);
    // o rastro refaz o caminho ao contrário
    const q = sub(d.pos, de);
    for (let k = 0; k <= 8; k++)
      system.runTimeout(() => fx(dim, "fendas:glow", { x: de.x + (q.x * k) / 8, y: de.y + 1 + (q.y * k) / 8, z: de.z + (q.z * k) / 8 }, { color: AZUL, size: 0.35, life: 0.25 }), k);
    if (Math.hypot(q.x, q.y, q.z) > 0.5) fx(dim, "fendas:streak", { x: de.x + q.x / 2, y: de.y + 1 + q.y / 2, z: de.z + q.z / 2 }, { color: AZUL, dir: norm(q), radius: Math.hypot(q.x, q.y, q.z), size: 0.08, life: 0.3 });
    system.runTimeout(() => {
      fx(dim, "fendas:converge", up(d.pos, 1), { color: AMBAR, radius: 1.4, life: 0.35, count: 30 });
      sound(dim, "mob.endermen.portal", d.pos, 0.5, 1.8);
    }, 8);
    afterSpell(p);
    return true;
  },
});

// ======================= APRESSAR =======================
export const PRESSA_DURA = 200;
export const PRESSA_ALCANCE = 8;
/** nem ele mesmo nem o retrocesso se apressam: senão viravam permanentes */
const SEM_PRESSA = new Set(["apressar", "retroceder"]);
const apressados = new Map<string, number>();

function apressa(q: Player) {
  apressados.set(q.id, now() + PRESSA_DURA);
  const atual = q.getEffect("speed");
  if (!atual || atual.amplifier === 0) q.addEffect("speed", PRESSA_DURA, { amplifier: 0, showParticles: false });
}

defineConjuracao("apressar", { tempo: 12, gesto: "cast_raise", cor: AMBAR, som: "beacon.activate", tom: 1.9 });
def({
  id: "apressar",
  name: "Apressar",
  desc: "Por 10 segundos você e os amigos por perto andam um pouco mais rápido e recuperam as habilidades mais cedo. Lançar de novo renova, sem acumular.",
  mp: 35,
  cd: 800,
  cast: (p) => {
    const dim = p.dimension;
    for (const q of playersNear(dim, p.location, PRESSA_ALCANCE).filter((q) => living(q))) {
      apressa(q);
      fx(dim, "fendas:converge", up(q.location, 1), { color: AMBAR, radius: 1.2, life: 0.3, count: 20 });
      system.runTimeout(() => {
        if (!q.isValid) return;
        fx(q.dimension, "fendas:spiral", q.location, { color: AMBAR, radius: 0.7, count: 22, speed: 4 });
        flash(q.dimension, up(q.location, 1), 11, 4);
      }, 6);
      if (q.id !== p.id) msg(q, `§6${p.name} apressou o seu tempo.`);
    }
    sound(dim, "note.hat", p.location, 0.9, 1.8);
    sound(dim, "beacon.power", p.location, 0.5, 2);
    afterSpell(p);
    return true;
  },
});

// ======================= passo =======================
function anota() {
  for (const p of world.getAllPlayers()) {
    if (!living(p)) {
      historia.delete(p.id);
      continue;
    }
    let l = historia.get(p.id);
    const ult = l?.[l.length - 1];
    // salto grande entre duas anotações é viagem (Fragmento, comando): não dá para "voltar" por cima dela
    if (!l || (ult && (ult.dim !== p.dimension.id || Math.hypot(p.location.x - ult.pos.x, p.location.z - ult.pos.z) > 16))) historia.set(p.id, (l = []));
    l.push({ t: now(), pos: { ...p.location }, dim: p.dimension.id, vida: p.getComponent("minecraft:health")?.currentValue ?? 0 });
    while (l.length && now() - l[0].t > PASSADO) l.shift();
  }
}

function acelera() {
  for (const [id, ate] of apressados) {
    const p = world.getAllPlayers().find((x) => x.id === id);
    if (!p || now() >= ate || !living(p)) {
      apressados.delete(id);
      continue;
    }
    const r = getRT(p);
    for (const [hab, pronta] of r.cd) if (!SEM_PRESSA.has(hab) && pronta > now()) r.cd.set(hab, pronta - 2);
    fx(p.dimension, "fendas:mote", up(p.location, 0.2), { color: AMBAR, count: 1, speed: 0.3, size: 0.07 });
  }
}

const seguro = (nome: string, f: () => void) => () => {
  try {
    f();
  } catch (e) {
    log(nome, String(e));
  }
};
function inicia() {
  system.runInterval(seguro("história do tempo falhou", anota), CADA);
  // 2 ticks a menos a cada 10: recarga 20% mais rápida
  system.runInterval(seguro("pressa falhou", acelera), 10);
  system.runInterval(() => {
    for (const [id, ate] of atrasados) if (now() >= ate) atrasados.delete(id);
  }, 100);
  const esquece = (id: string) => {
    historia.delete(id);
    apressados.delete(id);
  };
  world.afterEvents.entityDie.subscribe((ev) => esquece(ev.deadEntity.id));
  world.afterEvents.playerDimensionChange.subscribe((ev) => void historia.delete(ev.player.id));
  world.afterEvents.playerLeave.subscribe((ev) => esquece(ev.playerId));
}
world.afterEvents.worldLoad.subscribe(() => system.run(inicia));

export const tempoTeste = { historia, apressados, atrasados };
