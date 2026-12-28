/**
 * Domínio Ilusão (feitiços, INT): miragens, véu e pavor. Diferente do Duplo Desbotado dos Shadar-kai (um vulto parado
 * que estoura): aqui são três cópias que andam, não ferem e se desfazem quando alguém tenta acertá-las.
 */
import { Block, Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, Ability, afterSpell } from "../classes/abilities";
import { hurtHooks } from "../combat/combat";
import { getRT } from "../combat/state";
import { vfx } from "../core/vfx";
import { RGBA, alive, distXZ, enemiesNear, fx, isEnemy, living, log, msg, norm, now, sound, sub, up } from "../core/util";
import { defineConjuracao } from "./conjuracao";
import { forte } from "./estados";
import { cone, reserva } from "./formas";
import { freios } from "./freios";
import { junto, leva } from "./vfx_segue";
import { efeitoHostil } from "../combat/pvp";

const def = (a: Ability) => ABILITIES.set(a.id, a);
const LILAS: RGBA = [0.72, 0.6, 0.95, 0.9];
const MEDO: RGBA = [0.35, 0.15, 0.45, 0.85];
export const COPIA = "fendas:miragem";

const chefe = (e: Entity) => {
  try {
    return ["boss", "fendas_boss", "fendas_miniboss"].some((f) => e.matches({ families: [f] }));
  } catch {
    return true; // na dúvida, não se deixa enganar
  }
};
const encara = (e: Entity, q: Vector3) => e.setRotation({ x: 0, y: (Math.atan2(-(q.x - e.location.x), q.z - e.location.z) * 180) / Math.PI });
function empurra(e: Entity, dir: Vector3, forca: number) {
  if (!e.isOnGround) return;
  try {
    e.applyImpulse({ x: dir.x * forca, y: 0.02, z: dir.z * forca });
  } catch (x) {
    log("ilusão: empurrão", e.typeId, String(x));
  }
}

// ======================= MIRAGENS =======================
export const MIRAGEM_DURA = 160;
const PASSO = 0.28;
interface Miragem {
  e: Entity;
  dono: string;
  dim: Dimension;
  rumo: number; // radianos
  ate: number;
  /** tick em que o primeiro inimigo chegou nela */
  cercada?: number;
  /** Filtro da Mentira (magia/preparos_efeitos.ts): fica parada, chama mais gente e não se desfaz ao ser cercada */
  parada?: boolean;
}
const miragens = new Map<string, Miragem>();
/** inimigo → miragem que ele persegue */
const iludidos = new Map<string, { e: Entity; copia: string }>();
/** quem tomou um golpe de verdade percebe o truque e não cai de novo tão cedo */
const acordados = new Map<string, number>();
const assustados = new Map<string, { e: Entity; de: Vector3; ate: number; foge: boolean }>();
freios.distraido = (e) => iludidos.has(e.id) || assustados.has(e.id);

function desfaz(id: string) {
  const m = miragens.get(id);
  if (!m) return;
  miragens.delete(id);
  for (const [eid, x] of iludidos) if (x.copia === id) iludidos.delete(eid);
  try {
    if (!m.e.isValid) return;
    const meio = up(m.e.location, 1);
    vfx(m.dim, "mg_vidro", m.e.location, m.e.getViewDirection());
    sound(m.dim, "random.glass", meio, 0.5, 1.7);
    m.e.remove();
  } catch (e) {
    log("miragem não sumiu", String(e));
  }
}

/** os blocos da luz dinâmica contam como ar */
const vazio = (b: Block) => b.isAir || b.typeId.startsWith("minecraft:light_block") || b.typeId.startsWith("fendas:luz_");
/** um passo no rumo dela, subindo ou descendo um degrau; parede ou buraco fazem virar */
function anda(m: Miragem) {
  const q = m.e.location;
  const nx = q.x + Math.cos(m.rumo) * PASSO, nz = q.z + Math.sin(m.rumo) * PASSO;
  for (const dy of [0, 1, -1]) {
    const y = Math.floor(q.y + 0.1) + dy;
    const chao = m.dim.getBlock({ x: nx, y: y - 1, z: nz });
    const pe = m.dim.getBlock({ x: nx, y, z: nz }), cabeca = m.dim.getBlock({ x: nx, y: y + 1, z: nz });
    if (!chao || vazio(chao) || chao.isLiquid || !pe || !vazio(pe) || !cabeca || !vazio(cabeca)) continue;
    m.e.tryTeleport({ x: nx, y, z: nz }, { facingLocation: { x: nx + Math.cos(m.rumo), y, z: nz + Math.sin(m.rumo) } });
    return;
  }
  m.rumo += Math.PI * 0.6;
}

function atrai(id: string, m: Miragem) {
  let n = [...iludidos.values()].filter((x) => x.copia === id).length;
  for (const e of enemiesNear(m.dim, m.e.location, m.parada ? 12 : 9)) {
    if (n >= (m.parada ? 8 : 3)) break;
    if (!isEnemy(e) || !living(e) || forte(e) || iludidos.has(e.id) || now() < (acordados.get(e.id) ?? 0)) continue;
    iludidos.set(e.id, { e, copia: id });
    n++;
    fx(m.dim, "fendas:twinkle", e.getHeadLocation(), { color: LILAS, count: 1, size: 0.35, life: 0.5 });
  }
}

function passoIludidos() {
  for (const [eid, x] of iludidos) {
    const m = miragens.get(x.copia);
    if (!m || !alive(x.e) || !living(x.e) || !m.e.isValid) {
      iludidos.delete(eid);
      continue;
    }
    try {
      encara(x.e, m.e.location);
      x.e.addEffect("slowness", 10, { amplifier: 2, showParticles: false });
      if (distXZ(x.e.location, m.e.location) > 1.8) empurra(x.e, norm({ ...sub(m.e.location, x.e.location), y: 0 }), 0.2);
      else m.cercada ??= now();
    } catch (e) {
      log("ilusão: perseguir", String(e));
      iludidos.delete(eid);
    }
  }
}

defineConjuracao("miragens", { tempo: 10, gesto: "cast_raise", cor: LILAS, som: "mob.evocation_illager.prepare_wololo", tom: 1.6 });
def({
  id: "miragens",
  name: "Miragens",
  desc: "Três cópias suas saem andando por 8 segundos e os inimigos comuns vão atrás delas. Cada uma se desfaz quando alguém tenta acertá-la. Golpear um enganado abre os olhos dele.",
  mp: 30,
  cd: 500,
  cast: (p) => {
    const dim = p.dimension;
    const lugar = reserva(p, MIRAGEM_DURA);
    if (!lugar) return false;
    limpaDe(p.id);
    const frente = ((p.getRotation().y + 90) * Math.PI) / 180;
    for (const desvio of [-1.4, 0, 1.4]) {
      const e = dim.spawnEntity(COPIA as never, p.location);
      e.nameTag = p.name;
      miragens.set(e.id, { e, dono: p.id, dim, rumo: frente + desvio, ate: now() + MIRAGEM_DURA });
      junto(e, "mg_miragem");
    }
    sound(dim, "mob.endermen.portal", p.location, 0.5, 1.9);
    afterSpell(p);
    return true;
  },
});
function limpaDe(dono: string) {
  for (const [id, m] of miragens) if (m.dono === dono) desfaz(id);
}
export const tiraMiragens = limpaDe;
/** uma cópia parada onde a pessoa está (Filtro da Mentira) */
export function miragemDoFiltro(p: Player, dura: number): Entity | undefined {
  try {
    limpaDe(p.id);
    const e = p.dimension.spawnEntity(COPIA as never, p.location);
    e.nameTag = p.name;
    miragens.set(e.id, { e, dono: p.id, dim: p.dimension, rumo: 0, ate: now() + dura, parada: true });
    junto(e, "mg_miragem");
    return e;
  } catch (x) {
    log("cópia do filtro não saiu", String(x));
    return undefined;
  }
}

// ======================= VÉU =======================
export const VEU_DURA = 900;
export const VEU_PERTO = 3;
const VEU = "fendas_veu";
const veus = new Map<string, { p: Player; desde: number; ate: number }>();
freios.naoVe = (p, e) => veus.has(p.id) && !forte(e);

export function desfazVeu(p: Player, porque?: string) {
  if (!veus.delete(p.id) || !p.isValid) return;
  p.removeTag(VEU);
  if (!p.hasTag("fendas_manto")) p.removeEffect("invisibility");
  junto(p, "mg_veu_fim");
  sound(p.dimension, "mob.phantom.swoop", p.location, 0.4, 1.8);
  msg(p, porque ?? "§7O véu se desfez.");
}

defineConjuracao("veu_esquecido", { tempo: 20, gesto: "cast_raise", cor: [0.8, 0.8, 0.9, 0.45], som: "mob.phantom.swoop", tom: 1.4, interrompe: true });
def({
  id: "veu_esquecido",
  name: "Véu do Esquecido",
  desc: "Só fora de luta: por 45 segundos os inimigos comuns deixam de reparar em você. O véu se desfaz se um deles chegar muito perto, se você atacar ou for ferido.",
  mp: 25,
  cd: 900,
  cast: (p) => {
    if (now() - getRT(p).lastCombat < 100 || enemiesNear(p.dimension, p.location, 6).some(isEnemy)) {
      msg(p, "§7Há olhos demais em você agora.");
      return false;
    }
    const dim = p.dimension;
    veus.set(p.id, { p, desde: now(), ate: now() + VEU_DURA });
    p.addTag(VEU);
    p.addEffect("invisibility", VEU_DURA, { showParticles: false });
    junto(p, "mg_veu");
    sound(dim, "beacon.deactivate", p.location, 0.4, 1.9);
    afterSpell(p);
    return true;
  },
});

// ======================= PAVOR =======================
export const PAVOR_DURA = 80;
export const PAVOR_HESITA = 30;
function apavora(p: Player, e: Entity) {
  if (!living(e) || chefe(e)) return;
  if (e.typeId === "minecraft:player") return efeitoHostil(e, "slowness", PAVOR_HESITA, { amplifier: 2, showParticles: false });
  const foge = !forte(e);
  const dura = foge ? PAVOR_DURA : PAVOR_HESITA;
  iludidos.delete(e.id);
  assustados.set(e.id, { e, de: { ...p.location }, ate: now() + dura, foge });
  // lentidão máxima para o jogo não andar com ele: quem o move é o impulso da fuga
  e.addEffect("slowness", dura, { amplifier: foge ? 250 : 1, showParticles: false });
  e.addEffect("weakness", dura, { amplifier: 250, showParticles: false });
  junto(e, "mg_susto", e.getHeadLocation().y - e.location.y + 0.7, { olhando: true });
}
function passoAssustados() {
  for (const [id, x] of assustados) {
    if (!alive(x.e) || !living(x.e) || now() >= x.ate) {
      assustados.delete(id);
      continue;
    }
    if (!x.foge) continue;
    try {
      const fora = norm({ ...sub(x.e.location, x.de), y: 0 });
      encara(x.e, { x: x.e.location.x + fora.x, y: x.e.location.y, z: x.e.location.z + fora.z });
      empurra(x.e, fora, 0.26);
      if (now() % 16 < 2) fx(x.e.dimension, "fendas:mote", up(x.e.location, 2.1), { color: MEDO, count: 2, speed: 0.3, size: 0.09 });
    } catch (e) {
      log("pavor falhou", String(e));
      assustados.delete(id);
    }
  }
}

defineConjuracao("pavor", { tempo: 9, gesto: "cast_forward", cor: MEDO, som: "mob.warden.nearby_close", tom: 1.5 });
def({
  id: "pavor",
  name: "Pavor",
  desc: "Uma visão terrível se abre à sua frente: os inimigos comuns fogem por 4 segundos e os mais fortes hesitam um instante. Os chefes não se impressionam.",
  mp: 32,
  cd: 500,
  cast: (p) => {
    const dim = p.dimension;
    let rosto: Entity | undefined;
    const ok = cone(p, { dominio: "sombra", dano: 0, aoTocar: (e) => apavora(p, e) }, {
      alcance: 9,
      abertura: 100,
      vel: 1,
      frente: (de, dir, dist) => {
        // o rosto vai com a frente do cone, um pouco acima dos olhos: os inimigos ficam à vista por baixo e por dentro
        const d = Math.max(3.5, dist);
        const q = { x: de.x + dir.x * d, y: de.y + dir.y * d + 1.1, z: de.z + dir.z * d };
        if (rosto) leva(rosto, q);
        else rosto = vfx(dim, "mg_pavor", q, dir);
        const base = Math.atan2(dir.z, dir.x);
        for (const k of [-2, 2]) {
          const a = base + k * 0.4;
          fx(dim, "fendas:wisp", { x: de.x + Math.cos(a) * dist, y: de.y + dir.y * dist, z: de.z + Math.sin(a) * dist }, { color: MEDO, count: 1, radius: 0.2 });
        }
      },
    });
    if (!ok) return false;
    desfazVeu(p);
    sound(dim, "mob.ghast.scream", p.location, 0.35, 0.6);
    system.runTimeout(() => sound(dim, "mob.warden.heartbeat", p.location, 0.8, 0.7), 10);
    afterSpell(p);
    return true;
  },
});

// ======================= passo e limpeza =======================
function passoMiragens() {
  for (const [id, m] of miragens) {
    if (now() >= m.ate || !m.e.isValid || (!m.parada && m.cercada !== undefined && now() - m.cercada >= 10)) {
      desfaz(id);
      continue;
    }
    try {
      if (!m.parada) anda(m);
      if (now() % 6 < 2) atrai(id, m);
    } catch (e) {
      log("miragem falhou", String(e));
      desfaz(id);
    }
  }
}
function passoVeus() {
  for (const [id, v] of veus) {
    if (!v.p.isValid) veus.delete(id);
    else if (now() >= v.ate || !living(v.p)) desfazVeu(v.p);
    else if (enemiesNear(v.p.dimension, v.p.location, VEU_PERTO).some((e) => isEnemy(e) && living(e))) desfazVeu(v.p, "§7Perto demais: ele viu você.");
  }
}
const seguro = (nome: string, f: () => void) => () => {
  try {
    f();
  } catch (e) {
    log(nome, String(e));
  }
};
/** cópia que sobrou de uma queda do servidor não é de ninguém */
function varre(e: Entity) {
  if (e.isValid && e.typeId === COPIA && !miragens.has(e.id)) e.remove();
}
function inicia() {
  hurtHooks.push((ev) => {
    const a = ev.damageSource.damagingEntity;
    const alvo = ev.hurtEntity;
    // o golpe de quem está iludido ou em pânico não chega em ninguém
    if (a && alvo.typeId === "minecraft:player" && (iludidos.has(a.id) || assustados.has(a.id))) return void (ev.cancel = true);
    const v = a && veus.get(a.id);
    if (v && now() > v.desde + 5) system.run(() => desfazVeu(v.p, "§7Você atacou, e o véu se desfez."));
    const ferido = veus.get(alvo.id);
    if (ferido && ev.damage > 0) system.run(() => desfazVeu(ferido.p));
    if (a?.typeId === "minecraft:player" && iludidos.has(alvo.id)) {
      iludidos.delete(alvo.id);
      acordados.set(alvo.id, now() + MIRAGEM_DURA);
    }
  });
  system.runInterval(seguro("miragens falharam", passoMiragens), 2);
  system.runInterval(seguro("iludidos falharam", passoIludidos), 2);
  system.runInterval(seguro("pavor falhou", passoAssustados), 2);
  system.runInterval(seguro("véu falhou", passoVeus), 5);
  system.runInterval(() => {
    for (const [id, t] of acordados) if (now() >= t) acordados.delete(id);
  }, 200);
  world.afterEvents.entityLoad.subscribe((ev) => system.run(seguro("miragem perdida", () => varre(ev.entity))));
  for (const d of ["overworld", "nether", "the_end"]) seguro("miragem perdida", () => world.getDimension(d).getEntities({ type: COPIA }).forEach(varre))();
  // a marca fica gravada no jogador: quem voltar depois de queda ou saída não pode continuar escondido
  const revela = (p: Player) => {
    if (!p.hasTag(VEU)) return;
    veus.delete(p.id);
    p.removeTag(VEU);
    p.removeEffect("invisibility");
  };
  for (const p of world.getAllPlayers()) revela(p);
  world.afterEvents.playerSpawn.subscribe((ev) => {
    if (ev.initialSpawn) revela(ev.player);
  });
  world.afterEvents.entityDie.subscribe((ev) => {
    if (ev.deadEntity.typeId === "minecraft:player") limpaDe(ev.deadEntity.id);
  });
  world.afterEvents.playerDimensionChange.subscribe((ev) => limpaDe(ev.player.id));
  world.afterEvents.playerLeave.subscribe((ev) => {
    veus.delete(ev.playerId);
    limpaDe(ev.playerId);
  });
}
world.afterEvents.worldLoad.subscribe(() => system.run(inicia));

export const ilusaoTeste = { miragens, iludidos, assustados, veus, desfaz, varre };
