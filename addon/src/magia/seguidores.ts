/**
 * Criaturas que andam com o jogador (servos de ossos e familiares): nascimento registrado, passo por script e limpeza.
 * A IA do Minecraft não deixa escolher o alvo, e assim elas perseguiriam animais de amigos: tudo é movido daqui.
 */
import { Block, Dimension, Entity, Vector3, system, world } from "@minecraft/server";
import { RGBA, alive, dealDamage, fx, isEnemy, log, now, sound, up } from "../core/util";

export const TIPO_SERVO = "fendas:servo_ossos";
export const TIPOS_FAMILIAR = ["fendas:fam_lobo", "fendas:fam_lume", "fendas:fam_vigia", "fendas:fam_gralha"] as const;
const NOSSOS: readonly string[] = [TIPO_SERVO, ...TIPOS_FAMILIAR];
/** a névoa de chefe já poupa quem tem esta marca */
export const MARCA = "fendas_familiar";

const vivos = new Set<string>();

/** companheiros que os inimigos podem escolher como alvo: lobo, vigia e servo de ossos */
export const iscas = new Map<string, Entity>();
/** preenchido por world/enemies.ts, que não pode ser importado daqui */
export const ganchosInimigo: {
  /** o inimigo está golpeando um destes */
  atacando?: (e: Entity, ids: string[]) => boolean;
  /** escolhe o companheiro como alvo sozinho: não precisa do desgaste por proximidade */
  mira?: (e: Entity) => boolean;
} = {};
/** inimigo -> companheiro que o feriu há pouco */
export const provocados = new Map<string, { isca: string; ate: number }>();
export function provoca(inimigo: Entity, isca: Entity) {
  if (iscas.has(isca.id)) provocados.set(inimigo.id, { isca: isca.id, ate: now() + 100 });
}

export function nasce(dim: Dimension, tipo: string, onde: Vector3): Entity | undefined {
  try {
    const e = dim.spawnEntity(tipo, onde);
    vivos.add(e.id);
    e.addTag(MARCA);
    return e;
  } catch (x) {
    log("criatura companheira não nasceu", tipo, String(x));
    return undefined;
  }
}

export function some(e: Entity | undefined) {
  if (!e) return;
  vivos.delete(e.id);
  iscas.delete(e.id);
  levou.delete(e.id);
  recuos.delete(e.id);
  try {
    if (e.isValid) e.remove();
  } catch (x) {
    log("não removi companheiro", String(x));
  }
}

/** caiu em luta: toca o clipe `queda` e some um segundo depois. Quem chama já o tirou da própria lista */
export function tomba(e: Entity) {
  if (!alive(e)) return some(e);
  iscas.delete(e.id);
  estado(e, 3);
  system.runTimeout(() => some(e), 20);
}

/** o que sobrou de antes de reiniciar (ou perdeu o dono sem aviso) não está no registro */
function varre(e: Entity) {
  try {
    if (e.isValid && NOSSOS.includes(e.typeId) && !vivos.has(e.id)) e.remove();
  } catch (x) {
    log("limpeza de companheiro falhou", String(x));
  }
}
export function varreSobras() {
  for (const d of ["overworld", "fendas:arquipelago", "fendas:expedicoes"]) {
    try {
      const dim = world.getDimension(d);
      for (const type of NOSSOS) for (const e of dim.getEntities({ type })) varre(e);
    } catch (x) {
      log("limpeza de companheiros: dimensão", d, String(x));
    }
  }
}

/** quem não segura ninguém nem prende o corpo: plantas, luzes invisíveis, enfeites finos */
const VAZADO = /(^|:)air$|light_block|^fendas:luz_|structure_void|short_grass|tall_grass|fern|flower|dandelion|poppy|tulip|orchid|allium|bluet|daisy|lily_of|azure|bush|vine|mushroom$|sapling|torch|rail$|button|pressure_plate|redstone_wire|lever|sign|banner|carpet|hanging_roots|seagrass|kelp|sugar_cane|wheat|carrots|potatoes|beetroot|(pumpkin|melon)_stem|pink_petals|wildflowers|leaf_litter|firefly|cobweb/;
/** quanto do bloco o corpo pisa, de 0 (atravessa) a 1,5 (cerca e muro) */
function altura(b: Block): number {
  if (b.isAir || b.isLiquid) return 0;
  const id = b.typeId;
  if (id === "minecraft:snow_layer") {
    const h = Number(b.permutation.getState("height" as never) ?? 0);
    return h ? (h + 1) / 8 : 0;
  }
  if (VAZADO.test(id)) return 0;
  if (id.endsWith("_slab") && !id.includes("double")) return b.permutation.getState("minecraft:vertical_half" as never) === "top" ? 1 : 0.5;
  return /fence|_wall$/.test(id) ? 1.5 : 1;
}
/**
 * Altura do chão firme em (x, z) com espaço de dois blocos por cima, o mais perto de `y` entre 3 acima e 4 abaixo.
 * Por blocos e não por raio: numa encosta o raio começava dentro do terreno, e o servo nascia enterrado.
 */
export function chaoEm(dim: Dimension, x: number, y: number, z: number): number | undefined {
  try {
    const bx = Math.floor(x), bz = Math.floor(z), base = Math.floor(y + 0.01);
    const livre = (by: number) => {
      const b = dim.getBlock({ x: bx, y: by, z: bz });
      return !!b && !b.isLiquid && altura(b) === 0;
    };
    let melhor: number | undefined;
    for (let by = base + 2; by >= base - 5; by--) {
      const b = dim.getBlock({ x: bx, y: by, z: bz });
      const h = b ? altura(b) : 0;
      const topo = by + h;
      if (!h || topo > y + 3 || topo < y - 4 || !livre(by + 1) || !livre(by + 2)) continue;
      if (melhor === undefined || Math.abs(topo - y) < Math.abs(melhor - y)) melhor = topo;
    }
    return melhor;
  } catch {
    return undefined; // pedaço não carregado
  }
}

/** o corpo cabe ali sem ficar dentro de um bloco */
export function vazio(dim: Dimension, q: Vector3): boolean {
  try {
    const b = dim.getBlock(q);
    return !!b && altura(b) === 0;
  } catch {
    return false;
  }
}
/** os pés estão em cima de chão firme */
export function noChao(e: Entity): boolean {
  const l = e.location;
  const c = chaoEm(e.dimension, l.x, l.y, l.z);
  return c !== undefined && Math.abs(c - l.y) < 0.05;
}

// ---------------- golpes recebidos ----------------
export const GOLPE = { cada: 20, parte: 0.5, teto: 0.12 };
const levou = new Map<string, number>();
const recuos = new Map<string, number>();
export const feridoHaPouco = (e: Entity, ticks = 100) => now() - (levou.get(e.id) ?? -ticks) < ticks;
const VERMELHO: RGBA = [1, 0.3, 0.25, 1];
const DOR: Record<string, string> = { "fendas:fam_lobo": "mob.wolf.hurt", "fendas:fam_vigia": "mob.irongolem.hit", [TIPO_SERVO]: "mob.skeleton.hurt" };

/** pisca (o jogo já pinta de vermelho), geme e dá um passo para trás */
function recua(e: Entity, de: Entity) {
  if (!alive(e) || !de.isValid) return;
  const l = e.location;
  const dx = l.x - de.location.x,
    dz = l.z - de.location.z,
    d = Math.hypot(dx, dz) || 1;
  const q = { x: l.x + (dx / d) * 0.7, y: l.y, z: l.z + (dz / d) * 0.7 };
  const chao = chaoEm(e.dimension, q.x, l.y, q.z);
  const voa = !noChao(e);
  if (voa ? vazio(e.dimension, q) : chao !== undefined && chao - l.y <= 1.1) e.tryTeleport(voa ? q : { ...q, y: chao! });
  fx(e.dimension, "fendas:burst", up(e.location, 0.5), { color: VERMELHO, count: 6, speed: 2, size: 0.08 });
  sound(e.dimension, DOR[e.typeId] ?? "mob.parrot.hurt", e.location, 0.7, 1.2);
}

/**
 * Chamado dentro do evento de dano por quem cuida de cada companheiro: um golpe por segundo, no máximo, e cada um tira
 * pouco, para ninguém cair num piscar mesmo cercado. false = golpe ignorado.
 */
export function golpeNoCompanheiro(ev: { hurtEntity: Entity; damage: number; cancel: boolean; damageSource: { damagingEntity?: Entity } }): boolean {
  const e = ev.hurtEntity;
  const de = ev.damageSource.damagingEntity;
  if (feridoHaPouco(e, GOLPE.cada)) {
    ev.cancel = true;
    return false;
  }
  levou.set(e.id, now());
  recuos.set(e.id, now() + 6);
  const max = e.getComponent("minecraft:health")?.effectiveMax ?? 20;
  ev.damage = Math.min(ev.damage * GOLPE.parte, max * GOLPE.teto);
  if (de) system.run(() => recua(e, de));
  return true;
}

/** quem não sabe mirar companheiros (monstros do jogo, chefes) fere quem estiver encostado, à vista de todos */
export function golpesDePerto(e: Entity) {
  if (!alive(e) || feridoHaPouco(e, GOLPE.cada)) return;
  const max = e.getComponent("minecraft:health")?.effectiveMax;
  if (!max) return;
  for (const i of e.dimension.getEntities({ location: e.location, maxDistance: 2.2 })) {
    if (!inimigoDeCompanheiro(i) || ganchosInimigo.mira?.(i)) continue;
    dealDamage(e, max * (i.matches({ families: ["fendas_boss"] }) ? 0.3 : 0.2), i, "entityAttack");
    return;
  }
}

export function estado(e: Entity, n: 0 | 1 | 2 | 3) {
  try {
    if (e.getProperty("fendas:estado") !== n) e.setProperty("fendas:estado", n);
  } catch (x) {
    log("estado do companheiro falhou", String(x));
  }
}

/**
 * Um passo de até `vel` blocos na direção de `alvo`. Voador vai reto; no chão, sobe e desce um bloco.
 * false = caminho fechado (quem chama decide se traz para perto do dono).
 */
/** `parado` = estado ao chegar (quem voa e não quer pousar no ar usa 1) */
export function passo(e: Entity, alvo: Vector3, vel: number, voa: boolean, folga = 0.3, parado: 0 | 1 = 0): boolean {
  if (now() < (recuos.get(e.id) ?? 0)) return true; // ainda cambaleia do golpe
  const l = e.location;
  const dx = alvo.x - l.x,
    dz = alvo.z - l.z,
    dy = voa ? alvo.y - l.y : 0;
  const d = Math.hypot(dx, dy, dz);
  if (d <= folga) {
    // quem anda e ficou dentro de um bloco (o mundo mudou, a encosta) volta à superfície
    if (!voa && !noChao(e)) {
      const c = chaoEm(e.dimension, l.x, l.y, l.z);
      if (c !== undefined) e.tryTeleport({ x: l.x, y: c, z: l.z });
    }
    estado(e, parado);
    return true;
  }
  // a pose só chega no instante seguinte: quem estava pousado abre as asas antes de sair do chão
  if (voa && e.getProperty("fendas:estado") === 0) {
    estado(e, 1);
    return true;
  }
  const k = Math.min(vel, d) / d;
  const q = { x: l.x + dx * k, y: l.y + dy * k, z: l.z + dz * k };
  if (!voa) {
    const chao = chaoEm(e.dimension, q.x, l.y, q.z);
    if (chao !== undefined && chao - l.y > 1.1) return false;
    if (chao === undefined && !vazio(e.dimension, { x: q.x, y: alvo.y, z: q.z })) return false;
    // sem chão perto (vão, ponte): segue na altura do alvo para não ficar preso na borda
    q.y = chao ?? alvo.y;
  }
  const yaw = (Math.atan2(-dx, dz) * 180) / Math.PI;
  const ok = e.tryTeleport(q, { rotation: { x: 0, y: yaw } });
  estado(e, ok || voa ? 1 : 0); // no ar nunca se mostra a pose pousada
  return ok;
}

/** monstro que um companheiro pode atacar: nunca animal, morador, jogador ou quem só briga se provocado */
const NAO_PROVOCA = new Set(["minecraft:enderman", "minecraft:zombie_pigman", "minecraft:piglin", "minecraft:iron_golem", "fendas:npc"]);
export function inimigoDeCompanheiro(e: Entity): boolean {
  try {
    return isEnemy(e) && !NAO_PROVOCA.has(e.typeId) && !e.hasTag(MARCA) && !e.getComponent("minecraft:is_tamed");
  } catch {
    return false;
  }
}

/** quanto os inimigos encostados em `e` o ferem por segundo (a IA deles só mira jogadores) */
export function golpesEm(e: Entity, vidaMax: number): number {
  if (!alive(e)) return 0;
  let n = 0;
  for (const i of e.dimension.getEntities({ location: e.location, maxDistance: 2.2 }))
    if (inimigoDeCompanheiro(i)) n += vidaMax * (i.matches({ families: ["fendas_boss"] }) ? 0.3 : 0.1);
  return Math.min(n, vidaMax * 0.35);
}

let ligado = false;
export function startSeguidores() {
  if (ligado) return;
  ligado = true;
  world.afterEvents.entityLoad.subscribe((ev) => varre(ev.entity));
  system.runInterval(varreSobras, 100);
  system.run(varreSobras);
}

export const seguidoresTeste = { vivos };
