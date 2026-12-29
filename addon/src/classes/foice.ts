/**
 * Foice Lançada (0.16.2). A foice sai da mão, voa até 10 blocos (ou até o primeiro inimigo ou parede), gira ali ferindo em
 * volta e volta para a mão, onde o jogador estiver. O item NUNCA sai do inventário: só some do desenho da mão, por um clipe
 * curto que o script repõe (se o script parar, a arma reaparece sozinha). Enquanto isso o jogador não ataca nem usa técnica.
 * Tudo vive só na memória: reiniciar o servidor não deixa ninguém preso nem cria cópia.
 */
import { Entity, EquipmentSlot, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, potencia } from "./abilities";
import { rumo } from "./golpe_util";
import { SKILLS } from "../build/memory";
import { playAct } from "../combat/anim";
import { addPostureExt, cliqueHooks } from "../combat/combat";
import { FOICES, foiceFora } from "../combat/foice_base";
import { aimDir } from "../combat/lockon";
import { getRT } from "../combat/state";
import { flash } from "../core/light";
import { RGBA, dealDamage, distXZ, enemiesNear, fx, living, log, norm, now, semEmpurrao, sound, up } from "../core/util";
import { Vfx, apaga, vfx } from "../core/vfx";

export const VOO = {
  preparo: 6,
  alcance: 10,
  passo: 1.25,
  raio: 2.5,
  /** ticks do giro em que a lâmina fere, e quanto do dano base vai em cada um (ver `giro`) */
  batidas: [0, 5, 17, 24],
  degrau: [1.1, 1.2, 1.3, 1.4],
  giro: 26,
  volta: 1.4,
  /** dano na volta, em relação ao de uma batida */
  leve: 0.6,
  /** solta tudo, aconteça o que acontecer */
  maximo: 80,
};
const AGUDO: RGBA = [0.85, 0.92, 1, 1];
const ESCONDE = `playanimation @s animation.fendas.fc_vazia none 0 "query.anim_time > 0.75" fendas_foice`;
const MOSTRA = `playanimation @s animation.fendas.clear none 0 "query.any_animation_finished" fendas_foice`;
const REPOE = 8;

/** a aparência que voa é o modelo da própria arma; uma foice ainda sem modelo voa como a de ferro */
export function aparencia(item: string): Vfx {
  const n = item.slice(item.indexOf(":") + 1);
  return `foice_voa_${FOICES.includes(n) ? n : "foice_ferro"}` as Vfx;
}

interface Voo {
  p: Player;
  item: string;
  vaga: number;
  dim: string;
  t0: number;
  idade: number;
  run: number;
  fase: "preparo" | "ida" | "giro" | "volta";
  pos: Vector3;
  dir: Vector3;
  andou: number;
  desde: number;
  ent?: Entity;
  /** potência das técnicas da arma, lida no arremesso */
  forca: number;
  /** quem a volta já cortou */
  cortados: Set<string>;
}
const voos = new Map<string, Voo>();
export const foiceTeste = { voos, soltos: [] as string[] };

const naMao = (p: Player) => p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId;
const roda = (p: Player, comando: string) => {
  try {
    p.runCommand(comando);
  } catch {}
};

/** devolve a arma à mão (no desenho) e apaga a que voa. Pode ser chamada de qualquer lugar, quantas vezes for */
export function solta(id: string, motivo: string) {
  const v = voos.get(id);
  foiceFora.delete(id);
  if (!v) return;
  voos.delete(id);
  system.clearRun(v.run);
  apaga(v.ent);
  if (v.p.isValid) roda(v.p, MOSTRA);
  foiceTeste.soltos.push(motivo);
  if (foiceTeste.soltos.length > 20) foiceTeste.soltos.shift();
}

/** motivo para largar o voo, ou "" para seguir */
function larga(v: Voo): string {
  const p = v.p;
  if (!p.isValid) return "saiu";
  if ((p.getComponent("minecraft:health")?.currentValue ?? 0) <= 0) return "morreu";
  if (p.dimension.id !== v.dim) return "dimensao";
  if (p.selectedSlotIndex !== v.vaga || naMao(p) !== v.item) return "trocou";
  if (now() - v.t0 > VOO.maximo) return "tempo";
  return "";
}

const parede = (p: Player, de: Vector3, dir: Vector3, ate: number) => {
  try {
    const h = p.dimension.getBlockFromRay(de, dir, { maxDistance: ate, includePassableBlocks: false, includeLiquidBlocks: false });
    if (!h) return undefined;
    const q = { x: h.block.location.x + h.faceLocation.x, y: h.block.location.y + h.faceLocation.y, z: h.block.location.z + h.faceLocation.z };
    return Math.hypot(q.x - de.x, q.y - de.y, q.z - de.z);
  } catch {
    return 0; // pedaço do mundo não carregado: para aqui
  }
};

/** quem está perto do trecho a-b, medido no peito */
function noTrecho(p: Player, a: Vector3, b: Vector3, larg: number): Entity[] {
  const w = { x: b.x - a.x, y: b.y - a.y, z: b.z - a.z };
  const L2 = w.x * w.x + w.y * w.y + w.z * w.z || 1;
  const meio = { x: a.x + w.x / 2, y: a.y + w.y / 2 - 1, z: a.z + w.z / 2 };
  return enemiesNear(p.dimension, meio, Math.sqrt(L2) / 2 + larg + 2, p).filter((e) => {
    const c = up(e.location, 0.9);
    const t = Math.max(0, Math.min(1, ((c.x - a.x) * w.x + (c.y - a.y) * w.y + (c.z - a.z) * w.z) / L2));
    return Math.hypot(c.x - a.x - w.x * t, c.z - a.z - w.z * t) <= larg && Math.abs(c.y - a.y - w.y * t) <= 1.6;
  });
}

function move(v: Voo, q: Vector3) {
  v.pos = q;
  try {
    if (v.ent?.isValid) v.ent.teleport(q);
  } catch {}
}

function fere(v: Voo, e: Entity, dano: number, postura: number) {
  if (!living(e) || !dealDamage(e, dano, v.p)) return false;
  semEmpurrao(e);
  addPostureExt(e, postura);
  sound(e.dimension, "item.trident.hit", e.location, 0.7, 1.2);
  fx(e.dimension, "fendas:shards", up(e.location, 1), { color: AGUDO, count: 7, speed: 4, size: 0.09 });
  return true;
}

function parte(v: Voo) {
  const p = v.p;
  const { dir, alvo } = rumo(p);
  const olho = p.getHeadLocation();
  let d = dir;
  if (alvo && living(alvo)) d = norm({ x: alvo.location.x - olho.x, y: alvo.location.y + 0.9 - (olho.y - 0.3), z: alvo.location.z - olho.z });
  else {
    const m = aimDir(p);
    d = norm({ x: m.x, y: Math.max(-0.5, Math.min(0.5, m.y)), z: m.z });
  }
  v.dir = d;
  v.pos = { x: olho.x, y: olho.y - 0.3, z: olho.z };
  v.fase = "ida";
  v.ent = vfx(p.dimension, aparencia(v.item), v.pos, d, { tam: 1 });
  sound(p.dimension, "item.trident.throw", v.pos, 1, 0.65);
}

function gira(v: Voo) {
  v.fase = "giro";
  v.desde = v.idade;
  sound(v.p.dimension, "item.trident.riptide_1", v.pos, 0.5, 1.6);
  flash(v.p.dimension, v.pos, 9, 6);
  giro(v); // a primeira batida é já na chegada: no passo seguinte a conta estaria em 1, e as outras cairiam fora de compasso
}

function ida(v: Voo) {
  const resta = Math.min(VOO.passo, VOO.alcance - v.andou);
  const bate = parede(v.p, v.pos, v.dir, resta + 0.35);
  const anda = bate === undefined ? resta : Math.max(0, Math.min(resta, bate - 0.35));
  const q = { x: v.pos.x + v.dir.x * anda, y: v.pos.y + v.dir.y * anda, z: v.pos.z + v.dir.z * anda };
  const achou = noTrecho(v.p, v.pos, q, 1.1)
    .filter(living)
    .sort((a, b) => distXZ(a.location, v.pos) - distXZ(b.location, v.pos))[0];
  if (achou) {
    move(v, up(achou.location, 0.9));
    return gira(v);
  }
  move(v, q);
  v.andou += anda;
  fx(v.p.dimension, "fendas:streak", q, { color: AGUDO, dir: v.dir, radius: 0.5, size: 0.11, life: 0.2 });
  if (bate !== undefined || v.andou >= VOO.alcance - 0.01) gira(v);
}

/**
 * O jogo ignora um segundo acerto no mesmo meio segundo, a não ser que seja maior que o anterior, e só aceita UM a mais
 * assim: o terceiro some mesmo sendo maior (medido no servidor em 29/12). Por isso as batidas vêm em dois pares, com mais
 * de 10 ticks entre um par e outro, e cada uma é um pouco mais forte que a de antes. Ao mudar, rode o simfoice.
 */
function giro(v: Voo) {
  const k = v.idade - v.desde;
  const i = VOO.batidas.indexOf(k);
  if (i >= 0) {
    const d = SKILLS.foice_lancada.base * v.forca * VOO.degrau[i];
    const c = v.pos;
    for (const e of enemiesNear(v.p.dimension, { x: c.x, y: c.y - 1, z: c.z }, VOO.raio + 1.5, v.p))
      if (Math.hypot(e.location.x - c.x, e.location.z - c.z) <= VOO.raio && Math.abs(e.location.y + 0.9 - c.y) <= 2) fere(v, e, d, 8);
    vfx(v.p.dimension, "fio_aco", c, { x: Math.cos(i * 2.2), y: 0, z: Math.sin(i * 2.2) }, { rola: 5, tam: 1.5 });
    sound(v.p.dimension, "item.trident.throw", c, 0.5, 1.5 + i * 0.08);
  }
  if (k % 2 === 0) fx(v.p.dimension, "fendas:ring", c0(v), { color: [0.85, 0.92, 1, 0.45], radius: VOO.raio, count: 18, life: 0.15 });
  if (k >= VOO.giro) {
    v.fase = "volta";
    sound(v.p.dimension, "item.trident.return", v.pos, 0.8, 1);
  }
}
const c0 = (v: Voo) => ({ x: v.pos.x, y: v.pos.y - 0.3, z: v.pos.z });

function volta(v: Voo) {
  const alvo = up(v.p.location, 1.1);
  const d = { x: alvo.x - v.pos.x, y: alvo.y - v.pos.y, z: alvo.z - v.pos.z };
  const L = Math.hypot(d.x, d.y, d.z);
  // longe demais (o jogador correu): anda mais rápido, para nunca passar do tempo
  const anda = Math.max(VOO.volta, L / 8);
  const chegou = L <= anda + 0.4;
  const q = chegou ? alvo : { x: v.pos.x + (d.x / L) * anda, y: v.pos.y + (d.y / L) * anda, z: v.pos.z + (d.z / L) * anda };
  for (const e of noTrecho(v.p, v.pos, q, 1.1)) {
    if (v.cortados.has(e.id)) continue;
    v.cortados.add(e.id);
    fere(v, e, SKILLS.foice_lancada.base * v.forca * VOO.leve, 4);
  }
  move(v, q);
  fx(v.p.dimension, "fendas:streak", q, { color: AGUDO, dir: norm(d), radius: 0.5, size: 0.11, life: 0.2 });
  if (!chegou) return;
  const p = v.p;
  solta(p.id, "voltou");
  playAct(p, "fc_pega");
  sound(p.dimension, "random.anvil_land", p.location, 0.25, 2);
}

function passoDoVoo(id: string) {
  const v = voos.get(id);
  if (!v) return;
  try {
    const motivo = larga(v);
    if (motivo) return solta(id, motivo);
    v.idade++;
    if (v.idade % REPOE === 0) roda(v.p, ESCONDE);
    if (v.fase === "preparo") {
      if (v.idade >= VOO.preparo) parte(v);
    } else if (v.fase === "ida") ida(v);
    else if (v.fase === "giro") giro(v);
    else volta(v);
  } catch (e) {
    log("foice lançada falhou", String(e));
    solta(id, "erro");
  }
}

function lanca(p: Player): boolean {
  const item = naMao(p);
  if (!item || voos.has(p.id)) return false;
  const v: Voo = { p, item, vaga: p.selectedSlotIndex, dim: p.dimension.id, t0: now(), idade: 0, run: 0, fase: "preparo", pos: p.location, dir: { x: 0, y: 0, z: 1 }, andou: 0, desde: 0, cortados: new Set(), forca: potencia() };
  voos.set(p.id, v);
  foiceFora.add(p.id);
  const r = getRT(p);
  r.fila = undefined;
  r.carga = 0;
  playAct(p, "fc_lanca");
  // a mão esvazia quando o braço solta
  system.runTimeout(() => voos.get(p.id) === v && p.isValid && roda(p, ESCONDE), VOO.preparo);
  v.run = system.runInterval(() => passoDoVoo(p.id), 1);
  return true;
}

ABILITIES.set("foice_lancada", {
  id: "foice_lancada",
  name: "Foice Lançada",
  desc: "Arremessa a foice até 10 blocos. Ela gira no primeiro inimigo ou parede, ferindo em volta, e volta para a sua mão. Até voltar, você não ataca.",
  st: 32,
  cd: 240,
  cast: lanca,
});

// desarmado: o clique não vira golpe. Se já trocou de item, solta na hora e o clique vale
cliqueHooks.push((p) => {
  const v = voos.get(p.id);
  if (!v) return false;
  if (p.selectedSlotIndex === v.vaga && naMao(p) === v.item) return true;
  solta(p.id, "trocou");
  return false;
});

world.afterEvents.entityDie.subscribe((ev) => void (ev.deadEntity.typeId === "minecraft:player" && solta(ev.deadEntity.id, "morreu")));
world.afterEvents.playerLeave.subscribe((ev) => solta(ev.playerId, "saiu"));
world.afterEvents.playerDimensionChange.subscribe((ev) => solta(ev.player.id, "dimensao"));
