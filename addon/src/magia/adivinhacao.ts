/**
 * Encantamentos de Adivinhação (INT+FÉ): o fio até o que se procura, o olho distante e a leitura do inimigo.
 * Regra: o fio nunca mostra o que o jogo marca para ser descoberto jogando. Só leva a lugares que a própria pessoa
 * já conhece ou que a missão já disse onde ficam.
 */
import { Entity, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, Ability, afterSpell, eyeRay } from "../classes/abilities";
import { vidaExtra } from "../combat/combat";
import { aimDir, lockTarget } from "../combat/lockon";
import { camAtual, camOcupada, reapplyCameraMode } from "../core/camera";
import { getData, markDirty } from "../core/data";
import { vfx } from "../core/vfx";
import { DIM_ARQ, RGBA, add, distXZ, enemiesNear, fx, fxFor, isEnemy, isOverworld, living, log, msg, mul, norm, now, sound, sub, up } from "../core/util";
import { CHAINS, ChainState, chainSpawnTag, rumo } from "../quests/chains";
import { nomades } from "../quests/nomades";
import { TIPO_NOME, Tipo, afinidadeDe, chaveDe } from "../realm/afinidades";
import { ISLANDS, ISLAND_BY_ID, SANT } from "../realm/arquipelago";
import { nearbySites, structureSites } from "../world/placement";
import { defineConjuracao, sustentando } from "./conjuracao";
import { pulso } from "./formas";
import { Preparo, ganchos } from "./ganchos_adivinha";
import { junto, porte, rumoDe, tira } from "./vfx_segue";

const def = (a: Ability) => ABILITIES.set(a.id, a);
const PRATA: RGBA = [0.78, 0.85, 1, 0.95];
const VIOLETA: RGBA = [0.68, 0.5, 1, 0.95];

// ======================= FIO DO DESTINO =======================
const RECUSA_SEGREDO = "§7O fio se encolhe na sua mão. Há coisas que só se acham andando.";
const RECUSA_FEITO = "§7O fio dá voltas e não vai a lugar nenhum. Isto não se encontra: se faz.";
const RECUSA_NADA = "§7O fio pende, solto. Não há lugar que você já conheça ao alcance dele.";
export type Destino = { pos: Vector3; oque: string } | { recusa: string };

/** ponto sem altura conhecida fica na altura de quem procura */
const plano = (p: Player, q: { x: number; y?: number; z: number }): Vector3 => ({ x: q.x, y: q.y ?? p.location.y, z: q.z });
const maisPerto = (p: Player, L: { pos: Vector3; oque: string }[]) => L.sort((a, b) => distXZ(a.pos, p.location) - distXZ(b.pos, p.location))[0];

/** missões secundárias das vilas. A trilha principal não entra em lista nenhuma daqui */
function dasCadeias(p: Player): { achados: { pos: Vector3; oque: string }[]; mudo?: string } {
  const achados: { pos: Vector3; oque: string }[] = [];
  let mudo: string | undefined;
  for (const [id, s] of Object.entries((getData(p).chains ?? {}) as Record<string, ChainState>)) {
    const d = CHAINS.get(id);
    if (!d || (s.done && !s.recado)) continue;
    const posto = s.loc && { pos: plano(p, s.loc), oque: d.title };
    if (s.done) {
      if (posto) achados.push(posto);
      continue;
    }
    const e = d.steps[s.step];
    if (!e) continue;
    // achar outro povo é descoberta de quem anda
    if (e.type === "talk" && e.npcRace && e.npcRace !== d.raceId) mudo = RECUSA_SEGREDO;
    else if (e.type === "reach" && e.loc) achados.push({ pos: plano(p, e.loc), oque: d.title });
    else if (e.type === "reach_site" && e.siteType) {
      // o mesmo rumo que a missão já mostra na tela
      const q = nearbySites(p.location, { type: e.siteType, regions: 3 })[0];
      if (q) achados.push({ pos: plano(p, { x: q.cx, z: q.cz }), oque: d.title });
    } else if (e.type === "kill" && e.spawn) {
      const vivo = maisPerto(p, p.dimension.getEntities({ tags: [chainSpawnTag(id)] }).map((q) => ({ pos: { ...q.location }, oque: d.title })));
      if (vivo) achados.push(vivo);
      else if (posto) achados.push(posto);
    } else if (posto) achados.push(posto);
    else mudo = RECUSA_FEITO;
  }
  return { achados, mudo };
}

/** o que a pessoa já viu com os próprios olhos */
function conhecido(p: Player): { pos: Vector3; oque: string } | undefined {
  const d = getData(p);
  const L: { pos: Vector3; oque: string }[] = [];
  if (p.dimension.id === DIM_ARQ) {
    for (const i of ISLANDS) if (i.kind !== "decor" && i.kind !== "trono" && d.visited.includes(i.id)) L.push({ pos: i.c, oque: i.name });
  } else if (isOverworld(p.dimension)) {
    const vistos = new Set(d.discoveries ?? []);
    for (const s of structureSites({ includeForce: true })) if (s.center && vistos.has(`${s.type}:${s.rx},${s.rz}`)) L.push({ pos: s.center, oque: "um lugar onde você já esteve" });
    if (d.home && d.home.d === p.dimension.id) L.push({ pos: d.home, oque: "o seu lar" });
  }
  return maisPerto(p, L.filter((q) => distXZ(q.pos, p.location) > 24));
}

export function destino(p: Player): Destino {
  let mudo: string | undefined;
  const fora = !isOverworld(p.dimension);
  const prova = ganchos.prova?.(p);
  if (prova === "sem_lugar") mudo = RECUSA_FEITO;
  else if (prova && !fora) return { pos: plano(p, prova), oque: "a sua provação" };
  if (!fora) {
    const { achados, mudo: m } = dasCadeias(p);
    const a = maisPerto(p, achados);
    if (a) return a;
    mudo ??= m;
    for (const n of nomades()) {
      if (!n.donos.includes(p.id)) continue;
      // o que se perdeu na estrada é procurado, não apontado; a volta é a quem já se conhece
      if (n.estado === "busca") mudo ??= RECUSA_SEGREDO;
      else if (n.estado === "volta") return { pos: n.pos, oque: n.nome };
    }
  }
  if (p.dimension.id === DIM_ARQ)
    for (const q of getData(p).quests) {
      if (q.done) return { pos: SANT.c, oque: "o Quadro de Missões" };
      const ilha = q.type === "exploracao" ? q.target : q.type === "nomeado" ? q.target.split("@")[1] : undefined;
      const i = ilha ? ISLAND_BY_ID.get(ilha) : undefined;
      if (i && i.kind !== "trono") return { pos: i.c, oque: q.title };
    }
  if (mudo) return { recusa: mudo };
  const c = conhecido(p);
  return c ?? { recusa: RECUSA_NADA };
}

export const FIO_DURA = 160;
const fios = new Map<string, () => void>();
function puxa(p: Player, alvo: Vector3): boolean {
  fios.get(p.id)?.();
  const solta = pulso(
    p,
    FIO_DURA,
    5,
    (t) => {
      if (!living(p) || distXZ(p.location, alvo) < 5) return false;
      const de = up(p.location, 0.9);
      const d = sub({ x: alvo.x, y: alvo.y + 1, z: alvo.z }, de);
      const dir = norm(d);
      const fim = Math.min(14, Math.hypot(d.x, d.y, d.z));
      const lado = norm({ x: -dir.z, y: 0, z: dir.x });
      // duas linhas trançadas, prata e violeta, que se cruzam ao correr
      for (let s = 1.5; s <= fim; s += 0.7) {
        const a = s * 1.3 - t * 0.25;
        const volta = Math.sin(a) * 0.22;
        for (const [sinal, cor] of [[1, PRATA], [-1, VIOLETA]] as const) {
          const q = add(add(de, mul(dir, s)), mul(lado, volta * sinal));
          q.y += Math.cos(a) * 0.12 * sinal;
          fxFor([p], "fendas:mote", q, { color: cor, count: 1, speed: 0, size: 0.055, life: 0.3 });
        }
      }
      // as contas que correm mostram para que lado ler o fio, e a estrela marca a ponta
      for (const k of [0, 0.5]) fxFor([p], "fendas:twinkle", add(de, mul(dir, 1.5 + ((t * 0.35 + k * fim) % Math.max(1, fim - 1.5)))), { color: PRATA, count: 1, size: 0.22, life: 0.3 });
      fxFor([p], "fendas:glow", add(de, mul(dir, fim)), { color: VIOLETA, size: 0.35, life: 0.3 });
      return true;
    },
    () => void fios.delete(p.id)
  );
  if (!solta) return false;
  fios.set(p.id, solta);
  return true;
}

defineConjuracao("fio_destino", { tempo: 14, gesto: "channel", cor: PRATA, som: "block.bell.hit", tom: 1.9 });
def({
  id: "fio_destino",
  name: "Fio do Destino",
  desc: "Um fio de luz que só você vê aponta por alguns segundos para a missão ou provação em curso. Sem missão, leva a um lugar que você já conhece. O que é segredo ele não entrega.",
  mp: 15,
  cd: 200,
  cast: (p) => {
    const q = destino(p);
    if ("recusa" in q) {
      msg(p, q.recusa);
      return false;
    }
    const d = distXZ(p.location, q.pos);
    if (d < 5) {
      msg(p, "§7O fio termina aos seus pés: é aqui.");
      return false;
    }
    if (!puxa(p, q.pos)) return false;
    msg(p, `§dO fio puxa para o ${rumo(q.pos.x - p.location.x, q.pos.z - p.location.z)}§7, uns ${Math.max(10, Math.round(d / 10) * 10)} blocos: ${q.oque}.`);
    fx(p.dimension, "fendas:spiral", p.location, { color: PRATA, radius: 0.6, count: 14, speed: 2 });
    p.playSound("random.orb", { volume: 0.5, pitch: 1.8 });
    afterSpell(p);
    return true;
  },
});

// ======================= OLHO DISTANTE =======================
export const OLHO_DURA = 80;
export const OLHO_ALCANCE = 24;
interface Olho {
  p: Player;
  dim: string;
  de: Vector3;
  ate: number;
  desenho?: Entity;
}
const olhos = new Map<string, Olho>();
/** quando cada um feriu ou foi ferido pela última vez */
const briga = new Map<string, number>();
const perigo = (p: Player) => enemiesNear(p.dimension, p.location, 10).some(isEnemy);

/** a única saída; pode ser chamada quantas vezes for */
export function fechaOlho(p: Player, porque?: string) {
  const s = olhos.get(p.id);
  if (!s) return;
  olhos.delete(p.id);
  // fechado antes da hora: o olho se cerra em vez de piscar fora
  if (s.desenho?.isValid && now() < s.ate - 4) {
    const { location, dimension } = s.desenho;
    const v = s.desenho.getViewDirection();
    tira(s.desenho);
    vfx(dimension, "mg_olho_fecha", location, v);
  }
  // outra cena (espelho, chefe) pode ter tomado a câmera: aí ela não é nossa para devolver
  const minha = camOcupada.get(p.id) === s.ate;
  if (minha) camOcupada.delete(p.id);
  if (!p.isValid || !minha) return;
  camAtual.delete(p.id);
  try {
    p.camera.clear();
    reapplyCameraMode(p);
    if (porque) p.onScreenDisplay.setActionBar(porque);
  } catch (e) {
    log("olho distante: não devolvi a câmera", String(e));
  }
}

/** até onde o olho vai: nunca atravessa parede */
function pontoDoOlho(p: Player): { em: Vector3; dir: Vector3 } | undefined {
  const de = p.getHeadLocation();
  const v = aimDir(p);
  const dir = norm({ x: v.x, y: Math.max(-0.15, Math.min(0.35, v.y)), z: v.z });
  let dist = OLHO_ALCANCE;
  const b = p.dimension.getBlockFromRay(de, dir, { maxDistance: OLHO_ALCANCE, includePassableBlocks: false });
  if (b) dist = Math.hypot(b.block.x + b.faceLocation.x - de.x, b.block.y + b.faceLocation.y - de.y, b.block.z + b.faceLocation.z - de.z) - 1;
  if (dist < 4) return undefined;
  const em = add(de, mul(dir, dist));
  // sobe um pouco para ver por cima, enquanto houver ar
  for (let i = 0; i < 3 && p.dimension.getBlock(up(em, 1))?.isAir; i++) em.y += 1;
  return { em, dir };
}

export function abreOlho(p: Player): boolean {
  const nao = (t: string) => (msg(p, t), false);
  if (lockTarget(p) || perigo(p) || now() - (briga.get(p.id) ?? -999) < 100) return nao("§7Há perigo perto demais para tirar os olhos de si.");
  if (!p.isOnGround || p.isGliding || p.getComponent("minecraft:riding") || sustentando(p)) return nao("§7Ponha os pés no chão antes.");
  if (!olhos.has(p.id) && now() < (camOcupada.get(p.id) ?? 0)) return nao("§7Os seus olhos estão ocupados.");
  fechaOlho(p);
  try {
    const q = pontoDoOlho(p);
    if (!q) return nao("§7Há uma parede perto demais: o olhar não passa.");
    const ate = now() + OLHO_DURA + 2;
    p.camera.setCamera("minecraft:free", { location: q.em, facingLocation: add(q.em, { x: q.dir.x * 8, y: -2, z: q.dir.z * 8 }) });
    camOcupada.set(p.id, ate);
    // o olho se abre sobre o corpo (para quem está perto), longe do ponto de onde se olha
    olhos.set(p.id, { p, dim: p.dimension.id, de: { ...p.location }, ate, desenho: vfx(p.dimension, "mg_olho", up(p.location, 2.9), q.dir) });
    sound(p.dimension, "mob.endermen.portal", p.location, 0.3, 1.8);
    p.onScreenDisplay.setActionBar("§7Mova-se ou agache para voltar.");
    return true;
  } catch (e) {
    log("olho distante não abriu", p.name, String(e));
    try {
      p.camera.clear();
      reapplyCameraMode(p);
    } catch (x) {
      log("olho distante: não devolvi a câmera", String(x));
    }
    return false;
  }
}

function vigiaOlhos() {
  for (const s of [...olhos.values()]) {
    const p = s.p;
    try {
      if (!p.isValid || !living(p) || p.dimension.id !== s.dim || now() >= s.ate - 2) fechaOlho(p);
      else if (p.isSneaking || distXZ(p.location, s.de) > 1.5 || Math.abs(p.location.y - s.de.y) > 1) fechaOlho(p, "§7O olhar volta.");
      else if (perigo(p)) fechaOlho(p, "§cAlgo se aproxima: o olhar volta.");
    } catch (e) {
      log("olho distante falhou", String(e));
      fechaOlho(p);
    }
  }
}

defineConjuracao("olho_distante", { tempo: 12, gesto: "cast_raise", cor: VIOLETA, som: "mob.evocation_illager.prepare_attack", tom: 1.9 });
def({
  id: "olho_distante",
  name: "Olho Distante",
  desc: "Por 4 segundos você enxerga de um ponto bem à frente, sem atravessar paredes. O corpo fica onde está; mover, agachar ou levar um golpe traz o olhar de volta.",
  mp: 20,
  cd: 300,
  cast: (p) => {
    if (!abreOlho(p)) return false;
    afterSpell(p);
    return true;
  },
});

// ======================= LER O INIMIGO =======================
const AVISO: Record<Preparo, string> = {
  melee: "um golpe de perto",
  ranged: "um disparo",
  aoe: "um golpe que varre em volta",
  pull: "um puxão",
  investida: "uma investida",
  mergulho: "um ataque vindo de baixo",
  golpe: "alguma coisa. Cuidado",
};
const lista = (l: Tipo[]) => l.map((t) => TIPO_NOME[t]).join("§7, ");

export function leitura(e: Entity): string[] {
  const h = e.getComponent("minecraft:health");
  const x = vidaExtra(e);
  const a = afinidadeDe(e);
  const prep = ganchos.preparo?.(e);
  return [
    `§d── §f${e.nameTag || e.typeId.replace(/^\w+:/, "")}§r §d──`,
    h ? `§7Vida: §f${Math.ceil(h.currentValue * x)} §7de §f${Math.round(h.effectiveMax * x)}` : "§7Não há vida para medir.",
    a.fraco.length ? `§7Fraqueza: ${lista(a.fraco)}` : "§7Nenhuma fraqueza clara.",
    a.forte.length ? `§7Resiste a: ${lista(a.forte)}` : "§7Não resiste a nada em especial.",
    prep ? `§ePrepara ${AVISO[prep]}.` : "§7Por ora não prepara nada.",
  ];
}

export const LEITURA_DURA = 200;
export const avisados = new Map<string, string>();
const lendo = new Map<string, () => void>();
const marcas = new Map<string, Entity>();
function desmarca(id: string) {
  tira(marcas.get(id));
  marcas.delete(id);
}
defineConjuracao("ler_inimigo", { tempo: 7, gesto: "cast_forward", cor: VIOLETA, som: "block.enchanting_table.use", tom: 1.7 });
def({
  id: "ler_inimigo",
  name: "Ler o Inimigo",
  desc: "Mostra a vida, as fraquezas e as resistências do alvo e, por 10 segundos, avisa quando ele prepara um ataque.",
  mp: 16,
  cd: 100,
  cast: (p) => {
    const e = eyeRay(p, 24);
    if (!e) {
      msg(p, "§7Olhe para um inimigo.");
      return false;
    }
    lendo.get(p.id)?.();
    desmarca(p.id);
    let antes: Preparo | undefined = ganchos.preparo?.(e);
    const solta = pulso(
      p,
      LEITURA_DURA,
      3,
      () => {
        if (!living(e) || e.dimension.id !== p.dimension.id) return false;
        const alto = up(e.location, 2.4);
        const prep = ganchos.preparo?.(e);
        if (prep) fxFor([p], "fendas:mote", alto, { color: [1, 0.75, 0.2, 1], count: 2, speed: 0.8, size: 0.1 });
        if (prep && prep !== antes) {
          vfx(e.dimension, "mg_alerta", up(e.location, e.getHeadLocation().y - e.location.y + 1.35), rumoDe(e.location, p.location));
          avisados.set(p.id, `§eEle prepara ${AVISO[prep]}!`);
          p.onScreenDisplay.setActionBar(avisados.get(p.id)!);
          p.playSound("note.pling", { volume: 0.6, pitch: 0.8 });
        }
        antes = prep;
        return true;
      },
      () => desmarca(p.id)
    );
    if (!solta) return false;
    lendo.set(p.id, solta);
    for (const linha of leitura(e)) msg(p, linha);
    // o que foi lido fica sabido, como se tivesse sido descoberto no golpe
    const a = afinidadeDe(e);
    const sabe = ((getData(p).afin ??= {})[chaveDe(e)] ??= []);
    for (const q of [...a.fraco.map((t) => "+" + t), ...a.forte.map((t) => "-" + t)]) if (!sabe.includes(q)) sabe.push(q);
    markDirty(p);
    junto(e, "mg_lente", 0, { tam: porte(e) });
    system.runTimeout(() => {
      // outra leitura no meio do caminho já pôs a sua marca
      if (lendo.get(p.id) !== solta || !e.isValid) return;
      const marca = junto(e, "mg_leitura", e.getHeadLocation().y - e.location.y + 0.65, { enquanto: () => lendo.get(p.id) === solta && living(e) });
      if (marca) marcas.set(p.id, marca);
    }, 18);
    afterSpell(p);
    return true;
  },
});

function liga() {
  system.runInterval(vigiaOlhos, 2);
  world.afterEvents.entityHurt.subscribe((ev) => {
    const a = ev.damageSource.damagingEntity;
    if (a?.typeId === "minecraft:player") briga.set(a.id, now());
    if (ev.hurtEntity.typeId !== "minecraft:player") return;
    briga.set(ev.hurtEntity.id, now());
    fechaOlho(ev.hurtEntity as Player, "§cO golpe traz o olhar de volta.");
  });
  world.afterEvents.entityDie.subscribe((ev) => {
    if (ev.deadEntity.typeId === "minecraft:player") fechaOlho(ev.deadEntity as Player);
  });
  world.afterEvents.playerDimensionChange.subscribe((ev) => fechaOlho(ev.player));
  world.beforeEvents.playerLeave.subscribe((ev) => {
    const p = ev.player;
    const id = p.id;
    system.run(() => {
      olhos.delete(id);
      camOcupada.delete(id);
      briga.delete(id);
      avisados.delete(id);
      lendo.delete(id);
      desmarca(id);
    });
  });
  // quem volta depois de uma queda do servidor não traz a câmera presa: o jogo a devolve ao entrar
}
world.afterEvents.worldLoad.subscribe(() => system.run(liga));

export const adivinhaTeste = { olhos, briga, fios };
