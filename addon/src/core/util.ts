import { Dimension, Entity, EntityDamageCause, EntityHurtBeforeEvent, MolangVariableMap, Player, TitleDisplayOptions, Vector3, system, world } from "@minecraft/server";

// mapas guardados por id de entidade: a entrada sai quando a entidade some do mundo
const porEntidade: { delete(id: string): boolean }[] = [];
export function somemJunto<M extends { delete(id: string): boolean }>(m: M): M {
  porEntidade.push(m);
  return m;
}
world.afterEvents.entityRemove.subscribe((ev) => {
  for (const m of porEntidade) m.delete(ev.removedEntityId);
});

export const DIM_ARQ = "fendas:arquipelago";
export const DIM_EXP = "fendas:expedicoes";
export const NS = "fendas";

export const now = () => system.currentTick;

export function log(...a: unknown[]) {
  console.warn("[Fendas] " + a.map((x) => (typeof x === "string" ? x : JSON.stringify(x))).join(" "));
}

// ---------- títulos reais vs. HUD de barras (ui/hud.ts) ----------
// A HUD (barras no canto superior esquerdo) usa o canal de título
// (onScreenDisplay.setTitle) com um marcador privado, renderizado por
// RP/ui/hud_screen.json num painel customizado. Para não piscar por cima de
// títulos "de verdade" (troca de raça/classe, Zéfira, expedições...), todo
// código que mostra um título real deve chamar showTitle() em vez de
// p.onScreenDisplay.setTitle() diretamente: isso marca uma janela de
// supressão (duração do fade/stay/fadeOut) durante a qual ui/hud.ts pula a
// atualização da HUD, deixando o título real terminar sua animação sem ser
// sobrescrito a cada poucos ticks.
const titleSuppressUntil = new Map<string, number>();
/** letras por linha que cabem na tela: o título tem o dobro do tamanho do subtítulo, e o Switch mostra menos que o PC */
export const LINHA_TITULO = 18;
export const LINHA_SUBTITULO = 34;
/** quebra em linhas de até `max` letras visíveis, sem partir palavra e repetindo a cor no começo de cada linha */
export function quebraLinhas(texto: string, max: number): string {
  const visivel = (s: string) => s.replace(/§./g, "").length;
  if (visivel(texto) <= max) return texto;
  // linhas de tamanho parecido: uma palavra sozinha embaixo fica feia
  const alvo = Math.min(max, Math.ceil(visivel(texto) / Math.ceil(visivel(texto) / max)) + 4);
  const linhas: string[] = [];
  let linha = "";
  let cor = "";
  for (const palavra of texto.split(" ")) {
    if (linha && visivel(linha) + 1 + visivel(palavra) > alvo) {
      linhas.push(linha);
      linha = cor + palavra;
    } else linha = linha ? `${linha} ${palavra}` : palavra;
    for (const c of palavra.match(/§./g) ?? []) cor = /§[lok]/.test(c) ? cor + c : c === "§r" ? "" : c;
  }
  return [...linhas, linha].join("\n");
}
/** quem está no modo cinema (só no pacote de teste): não conta como vivo, para chefe não mirar nem falar, e não recebe
 *  título nenhum além da marca do cinema */
export const foraDeCena = new Set<string>();
/** só códigos de cor, não desenha nada: o RP esconde chat e barras de chefe enquanto ele estiver no título */
export const TITULO_CINE = "§c§i§n§e";

export function showTitle(p: Player, title: string, opts?: TitleDisplayOptions) {
  if (foraDeCena.has(p.id) && title !== TITULO_CINE) return;
  const total = (opts?.fadeInDuration ?? 10) + (opts?.stayDuration ?? 50) + (opts?.fadeOutDuration ?? 10) + 4;
  titleSuppressUntil.set(p.id, now() + total);
  const sub = opts?.subtitle;
  try {
    p.onScreenDisplay.setTitle(quebraLinhas(title, LINHA_TITULO), typeof sub === "string" ? { ...opts!, subtitle: quebraLinhas(sub, LINHA_SUBTITULO) } : opts);
  } catch {}
}
export function hudTitleSuppressed(p: Player): boolean {
  return now() < (titleSuppressUntil.get(p.id) ?? 0);
}

// ---------- vetores ----------
export const v3 = (x: number, y: number, z: number): Vector3 => ({ x, y, z });
export const add = (a: Vector3, b: Vector3): Vector3 => ({ x: a.x + b.x, y: a.y + b.y, z: a.z + b.z });
export const sub = (a: Vector3, b: Vector3): Vector3 => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
export const mul = (a: Vector3, s: number): Vector3 => ({ x: a.x * s, y: a.y * s, z: a.z * s });
export const len = (a: Vector3) => Math.hypot(a.x, a.y, a.z);
export const dist = (a: Vector3, b: Vector3) => len(sub(a, b));
export const distXZ = (a: Vector3, b: Vector3) => Math.hypot(a.x - b.x, a.z - b.z);
export const norm = (a: Vector3): Vector3 => {
  const l = len(a) || 1;
  return mul(a, 1 / l);
};
export const dot = (a: Vector3, b: Vector3) => a.x * b.x + a.y * b.y + a.z * b.z;
export const floorV = (a: Vector3): Vector3 => ({ x: Math.floor(a.x), y: Math.floor(a.y), z: Math.floor(a.z) });

/** frente/direita no plano XZ a partir do yaw (graus). Minecraft: yaw 0 = +Z. */
export function basisFromYaw(yawDeg: number) {
  const r = (yawDeg * Math.PI) / 180;
  const fwd = { x: -Math.sin(r), y: 0, z: Math.cos(r) };
  const right = { x: -Math.cos(r), y: 0, z: -Math.sin(r) };
  return { fwd, right };
}

// ---------- RNG determinístico ----------
/** estruturas que proíbem nascimento de inimigos em volta (registradas por quem as constrói) */
export const zonasSemSpawn: ((loc: Vector3) => boolean)[] = [];

export function hashStr(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}
export function rng(seed: number) {
  let a = seed >>> 0;
  const next = () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  return {
    next,
    int: (lo: number, hi: number) => lo + Math.floor(next() * (hi - lo + 1)),
    pick: <T>(arr: readonly T[]): T => arr[Math.floor(next() * arr.length)],
    chance: (p: number) => next() < p,
    weighted: <T>(items: readonly [T, number][]): T => {
      const tot = items.reduce((s, i) => s + i[1], 0);
      let r = next() * tot;
      for (const [it, w] of items) {
        r -= w;
        if (r <= 0) return it;
      }
      return items[items.length - 1][0];
    },
  };
}
export const rand = rng((Date.now() ^ 0x9e3779b9) >>> 0);

// ---------- texto ----------
export function bar(value: number, max: number, segs: number, full: string, empty = "§8") {
  const n = Math.max(0, Math.min(segs, Math.round((value / Math.max(1, max)) * segs)));
  return full + "|".repeat(n) + empty + "|".repeat(segs - n);
}

// ---------- seguro ----------
const badParticles = new Set<string>();
export function particle(dim: Dimension, id: string, loc: Vector3) {
  if (badParticles.has(id)) return;
  try {
    dim.spawnParticle(id, loc);
  } catch (e) {
    const m = String(e);
    if (m.includes("Unloaded") || m.includes("unloaded")) return; // chunk descarregado: não é culpa da partícula
    badParticles.add(id);
    log("partícula inválida:", id, m);
  }
}
// ---------- efeitos próprios (RP/particles) ----------
export type RGBA = [number, number, number, number?];
export const COL = {
  arcano: [0.55, 0.45, 1, 1] as RGBA,
  arcanoClaro: [0.8, 0.75, 1, 1] as RGBA,
  sagrado: [1, 0.85, 0.35, 1] as RGBA,
  sangue: [1, 0.25, 0.15, 1] as RGBA,
  natureza: [0.45, 1, 0.4, 1] as RGBA,
  sombra: [0.45, 0.2, 0.7, 1] as RGBA,
  maldicao: [0.4, 0.95, 0.35, 1] as RGBA,
  raio: [0.45, 0.9, 1, 1] as RGBA,
  sobrecarga: [1, 0.35, 0.9, 1] as RGBA,
  vento: [0.9, 0.97, 1, 1] as RGBA,
  fogo: [1, 0.55, 0.15, 1] as RGBA,
  alma: [0.35, 0.8, 1, 1] as RGBA,
  esmeralda: [0.3, 1, 0.5, 1] as RGBA,
  gelo: [0.7, 0.95, 1, 1] as RGBA,
  feerico: [1, 0.6, 0.95, 1] as RGBA,
  cobre: [0.35, 0.95, 0.85, 1] as RGBA,
  branco: [1, 1, 1, 1] as RGBA,
  alerta: [1, 0.2, 0.15, 0.9] as RGBA,
};
const FX_DEFAULT_COLOR: Record<string, RGBA> = {
  "fendas:smoke": [0.2, 0.1, 0.25, 0.85],
  "fendas:alert": COL.alerta,
};
export interface FxOpts {
  color?: RGBA;
  radius?: number;
  count?: number;
  speed?: number;
  size?: number;
  life?: number;
  dir?: Vector3; // fendas:streak — direção do risco
}
/** como fx(), mas só para os jogadores dados (Player.spawnParticle) */
export function fxFor(viewers: Player[], id: string, loc: Vector3, o: FxOpts = {}) {
  if (badParticles.has(id)) return;
  const m = new MolangVariableMap();
  const c = o.color ?? FX_DEFAULT_COLOR[id] ?? COL.branco;
  m.setColorRGBA("variable.color", { red: c[0], green: c[1], blue: c[2], alpha: c[3] ?? 1 });
  if (o.radius !== undefined) m.setFloat("variable.radius", o.radius);
  if (o.count !== undefined) m.setFloat("variable.count", o.count);
  if (o.speed !== undefined) m.setFloat("variable.speed", o.speed);
  if (o.size !== undefined) m.setFloat("variable.size", o.size);
  if (o.life !== undefined) m.setFloat("variable.life", o.life);
  if (o.dir) {
    m.setFloat("variable.dx", o.dir.x);
    m.setFloat("variable.dy", o.dir.y);
    m.setFloat("variable.dz", o.dir.z);
  }
  for (const v of viewers)
    try {
      v.spawnParticle(id, loc, m);
    } catch {}
}
/** dispara um efeito próprio (fendas:*) com parâmetros molang */
export function fx(dim: Dimension, id: string, loc: Vector3, o: FxOpts = {}) {
  if (badParticles.has(id)) return;
  try {
    const m = new MolangVariableMap();
    const c = o.color ?? FX_DEFAULT_COLOR[id] ?? COL.branco;
    m.setColorRGBA("variable.color", { red: c[0], green: c[1], blue: c[2], alpha: c[3] ?? 1 });
    if (o.radius !== undefined) m.setFloat("variable.radius", o.radius);
    if (o.count !== undefined) m.setFloat("variable.count", o.count);
    if (o.speed !== undefined) m.setFloat("variable.speed", o.speed);
    if (o.size !== undefined) m.setFloat("variable.size", o.size);
    if (o.life !== undefined) m.setFloat("variable.life", o.life);
    if (o.dir) {
      m.setFloat("variable.dx", o.dir.x);
      m.setFloat("variable.dy", o.dir.y);
      m.setFloat("variable.dz", o.dir.z);
    }
    dim.spawnParticle(id, loc, m);
  } catch (e) {
    const s = String(e);
    if (s.includes("nload")) return;
    badParticles.add(id);
    log("efeito inválido:", id, s);
  }
}
export const up = (l: Vector3, dy: number): Vector3 => ({ x: l.x, y: l.y + dy, z: l.z });
/** limita um valor a [lo, hi] (v0.5: câmera/game feel usam para não estourar intensidade) */
export const clamp = (v: number, lo: number, hi: number) => Math.max(lo, Math.min(hi, v));
/** anima o jogador (RP/animations/fendas_player.animation.json) */
export function anim(e: Entity, name: string, blend = 0.15) {
  try {
    e.playAnimation("animation.fendas." + name, { blendOutTime: blend });
  } catch {}
}
/** linha de partículas entre dois pontos */
export function line(dim: Dimension, id: string, a: Vector3, b: Vector3, step: number, o: FxOpts = {}) {
  const d = sub(b, a);
  const L = len(d);
  for (let t = 0; t <= L; t += step) fx(dim, id, add(a, mul(d, t / (L || 1))), o);
}

export function sound(dim: Dimension, id: string, loc: Vector3, volume = 1, pitch = 1) {
  try {
    dim.playSound(id, loc, { volume, pitch });
  } catch {
    /* som inexistente: ignora */
  }
}
export function ring(dim: Dimension, id: string, c: Vector3, r: number, n = 16) {
  for (let i = 0; i < n; i++) {
    const a = (i / n) * Math.PI * 2;
    particle(dim, id, { x: c.x + Math.cos(a) * r, y: c.y, z: c.z + Math.sin(a) * r });
  }
}

export function alive(e: Entity | undefined): e is Entity {
  try {
    return !!e && e.isValid;
  } catch {
    return false;
  }
}

/** vivo de verdade (entidades morrendo continuam válidas por ~1 s) */
export function living(e: Entity) {
  try {
    if (foraDeCena.has(e.id)) return false;
    const h = e.getComponent("minecraft:health");
    return e.isValid && (!h || h.currentValue > 0);
  } catch {
    return false;
  }
}

export function health(e: Entity) {
  return e.getComponent("minecraft:health");
}

export function isEnemy(e: Entity): boolean {
  if (!alive(e) || e.typeId === "minecraft:player") return false;
  if (e.hasTag("fendas_inimigo")) return true;
  try {
    return e.matches({ families: ["monster"] });
  } catch {
    return false;
  }
}

/** aldeões e golems do próprio jogo: a magia de um jogador os fere (pedido do Luis), mas nada os escolhe sozinho como alvo */
const MORADORES = new Set(["minecraft:villager", "minecraft:villager_v2", "minecraft:wandering_trader", "minecraft:iron_golem", "minecraft:snow_golem"]);
export const morador = (e: Entity) => MORADORES.has(e.typeId);
/** v0.9.1: alvo válido de habilidade = inimigo OU animal/criatura neutra (nunca NPCs do Fendas, bichos domesticados
 *  ou com nome — protege os pets do grupo) */
const NEVER_HIT = new Set([
  "minecraft:allay",
  "minecraft:armor_stand",
  "minecraft:npc",
]);
/** jogador como alvo: combat/pvp.ts preenche com podeFerir. Sem dono, jogador nunca é alvo */
export const alvoJogador = { f: (_dono: Entity, _alvo: Entity): boolean => false };
export function isTarget(e: Entity, dono?: Entity): boolean {
  if (alive(e) && e.typeId === "minecraft:player") return !!dono && alvoJogador.f(dono, e);
  if (isEnemy(e)) return true;
  if (alive(e) && morador(e) && dono?.typeId !== "minecraft:player") return false;
  if (alive(e) && e.typeId.startsWith("fendas:vassoura_")) return false;
  if (!alive(e) || e.typeId === "minecraft:player" || NEVER_HIT.has(e.typeId) || e.typeId.startsWith("fendas:npc")) return false;
  try {
    if (!e.matches({ families: ["mob"] })) return false;
    if (e.nameTag) return false;
    const tm = e.getComponent("minecraft:tameable") as any;
    if (tm?.isTamed) return false;
    if (e.getComponent("minecraft:is_tamed")) return false;
  } catch {
    return false;
  }
  return true;
}

/** quem está na linha da visão, do mais perto ao mais longe: o jogo devolve a lista sem ordem garantida */
export const naMira = (p: Entity, maxDistance: number) => p.getEntitiesFromViewDirection({ maxDistance }).sort((a, b) => a.distance - b.distance);
/** passe `dono` quando quem lança é um jogador: só assim outros jogadores (e nunca ele) entram na lista */
export function enemiesNear(dim: Dimension, loc: Vector3, r: number, dono?: Entity): Entity[] {
  return dim.getEntities({ location: loc, maxDistance: r }).filter((e) => isTarget(e, dono));
}
export function playersNear(dim: Dimension, loc: Vector3, r: number): Player[] {
  return dim.getPlayers({ location: loc, maxDistance: r });
}

export function msg(p: Player, text: string) {
  try {
    p.sendMessage(text);
  } catch {
    /* ignora */
  }
}
export function broadcast(text: string) {
  world.sendMessage(text);
}

export function dimId(e: Entity) {
  try {
    return e.dimension.id;
  } catch {
    return "";
  }
}
export const inFendas = (e: Entity) => {
  const d = dimId(e);
  return d === DIM_ARQ || d === DIM_EXP;
};

/** v0.11.10: o jogo devolve "minecraft:overworld" em Dimension.id; comparar com "overworld" puro nunca batia
 *  e nada do Mundo Vivo nascia sozinho. Use sempre este helper. */
export const isOverworld = (d: { id: string }) => d.id === "minecraft:overworld" || d.id === "overworld";

export function todayKey() {
  const d = new Date();
  return `${d.getUTCFullYear()}-${d.getUTCMonth() + 1}-${d.getUTCDate()}`;
}

/** dano "de script" (habilidades): marca o atacante para o handler de dano não reaplicar multiplicadores */
export const scriptDamage = { active: 0 };
/** o golpe que combat.ts está resolvendo agora: em quem e com que dano ele chegou */
export const golpeAgora: { em?: string; bruto: number } = { bruto: 0 };
/**
 * Vida de antes do golpe, para os ganchos de dano. Dentro de beforeEvents.entityHurt a vida lida já vem com o dano bruto descontado
 * (medido: 60 de vida, golpe de 45, lê 15), mesmo que as reduções deixem passar só 31. Comparar com ela salvava quem não ia morrer.
 */
export function vidaNoGolpe(e: Entity): number {
  // pela porta o applyDamage leva um valor inflado: a vida certa é a de antes dele
  if (chamada?.porta && chamada.alvo === e.id) return chamada.vida;
  const v = e.getComponent("minecraft:health")?.currentValue ?? Infinity;
  return golpeAgora.em === e.id ? v + golpeAgora.bruto : v;
}
/** true enquanto o próprio mod aplica dano: não é um clique do jogador */
/** `miudo`: um de muitos golpes pequenos (magia contínua, muro, aura). A couraça desconta por golpe e comeria quase tudo */
export const danoDoMod: { agora: boolean; tipo?: string; miudo?: boolean; tiro?: boolean; comum?: boolean } = { agora: false };
/** dano do script que não é magia nem técnica de ninguém: tiro comum da arma, efeito de armadura, passiva, familiar */
export function semHabilidade<T>(f: () => T): T {
  const antes = danoDoMod.comum;
  danoDoMod.comum = true;
  try {
    return f();
  } finally {
    danoDoMod.comum = antes;
  }
}
/** dano contínuo não empurra: o tranco de cada pulso somava uns 2 blocos e levava o alvo até cair (Maldição, 28/12).
 *  Só para pulsos: golpe que empurra de propósito não chama isto */
export function semEmpurrao(e: Entity) {
  if (e.typeId === "minecraft:player") return;
  const para = () => void (alive(e) && e.clearVelocity());
  para(); // no próprio tick: esperando só o seguinte, ainda andava 0,4 bloco por pulso
  system.run(para);
}
/** o jogo guarda meio segundo de cada golpe (dano igual ou menor se perde, o maior só cobra a diferença) */
export const JANELA_GOLPE = 11;
/** tick do último golpe de cada dono em cada alvo ("" = golpe sem dono), e até quando um golpe que não pode engolir o próximo o está guardando */
export const golpeEm = new Map<string, number>();
export const janelaGuardada = new Map<string, number>();
const chaveJanela = (e: Entity, dono: string | undefined) => `${e.id}|${dono ?? ""}`;
export function marcaGolpe(e: Entity, autor?: Entity) {
  if (golpeEm.size > 300) golpeEm.clear();
  golpeEm.set(chaveJanela(e, donoDoGolpe(autor)), system.currentTick);
}
/** ticks até a janela deste dono neste alvo abrir: o golpe dele, um sem dono, ou um guardado */
export function faltaJanela(e: Entity, autor: Entity | undefined): number {
  const meu = chaveJanela(e, donoDoGolpe(autor)), solto = chaveJanela(e, undefined);
  const ultimo = Math.max(golpeEm.get(meu) ?? -99, golpeEm.get(solto) ?? -99);
  return Math.max(0, ultimo + JANELA_GOLPE - now(), (janelaGuardada.get(meu) ?? 0) - now());
}
export function guardaJanela(e: Entity, autor: Entity | undefined) {
  if (janelaGuardada.size > 300) janelaGuardada.clear();
  janelaGuardada.set(chaveJanela(e, donoDoGolpe(autor)), now() + JANELA_GOLPE);
}
/** golpe de um acerto só: espera a janela do próprio dono (o tiro da Centelha) até `espera` ticks e guarda a sua.
 *  true = entrou ou está a caminho */
export function naVez(alvo: Entity, autor: Player, espera: number, bate: () => boolean, desde = now()): boolean {
  if (!autor.isValid || !alive(alvo) || !living(alvo)) return false;
  const falta = faltaJanela(alvo, autor);
  if (falta > 0 && now() - desde < espera) {
    system.runTimeout(() => void naVez(alvo, autor, espera, bate, desde), falta);
    return true;
  }
  if (!bate()) return false;
  guardaJanela(alvo, autor);
  return true;
}

// ---------- a janela do jogo contando por jogador ----------
// O jogo guarda a janela por ALVO: o golpe de um jogador apagava o do outro. Quando outro jogador está na janela, o golpe
// deste entra pela causa "override" (a porta), e o mod inteiro continua vendo a causa verdadeira.
// "override" NÃO ignora a janela. O que o servidor mostrou (rastro de 31/12): o jogo guarda a SOMA do que já tirou desde que a
// janela abriu; um golpe comum dentro dela chega ao beforeEvent já sem essa soma, e o "override" só entra se o dano final
// superar a soma (então entra inteiro). Todo golpe que entra soma e reabre a janela. Por isso a porta manda o golpe um fio
// acima da soma e devolve a sobra à vida logo depois. A soma dobra a cada golpe pela porta: quando o fio a mais mataria
// quem o golpe de verdade não mata, ele sai direto da vida (sem eventos) e não soma, até a janela fechar.
/** interruptor de teste: false = como antes. `usos` conta os golpes pela porta */
export const porta = { ligada: true, margem: true, usos: 0, diretos: 0 };
/** quem precisa saber de um golpe que saiu direto da vida, sem afterEvent (XP e números) */
export const aoDireto: ((alvo: Entity, fonte: Entity, causa: EntityDamageCause, dano: number) => void)[] = [];
/** o menor valor que o jogo ainda toma por maior que `v`, com folga para a precisão de 32 bits */
const acima = (v: number) => v + 0.001 + v * 2e-6;
/** linhas de rastro do caminho do golpe: só o simtime liga */
export const rastro: { f?: (linha: string) => void } = {};
/** quem está por trás do golpe: o jogador ou o dono da criatura */
export function donoDoGolpe(e: Entity | undefined): string | undefined {
  try {
    if (!e) return undefined;
    if (e.typeId === "minecraft:player") return e.id;
    const d = e.getComponent("minecraft:tameable")?.tamedToPlayerId ?? e.getDynamicProperty("fendas:dono");
    return typeof d === "string" ? d : undefined;
  } catch {
    return undefined;
  }
}
/** causas que ficam como estão: já passam pela janela, ou são o "mata" */
const SEM_PORTA = new Set<string>(["override", "void", "selfDestruct"]);
/** o applyDamage do dealDamage em curso: vale só enquanto ele roda, então é o que os beforeEvents leem */
export interface Chamada {
  alvo: string;
  fonte?: string;
  causa: string;
  pedido: number;
  porta: boolean;
  /** pela porta: o valor pedido ao applyDamage, o meu golpe anterior, e a vida do alvo antes do applyDamage */
  enviado: number;
  meu?: Toque;
  vida: number;
  /** preenchidos no beforeEvent: o bruto verdadeiro e o que o golpe tem de tirar, o mandado a mais, e se vai direto na vida */
  brutoReal?: number;
  nada?: boolean;
  real?: number;
  sobra?: number;
  direto?: number;
}
let chamada: Chamada | undefined;
interface Toque {
  t: number;
  /** o que este dono já tirou desde que a janela dele abriu: é o que o jogo desconta do golpe seguinte */
  final: number;
}
/** golpes que ENTRARAM (confirmados pelo afterEvent): alvo -> dono */
const entrou = somemJunto(new Map<string, Map<string, Toque>>());
/** vistos no beforeEvent e ainda sem confirmação: o engolido nunca confirma e sai em 2 ticks */
let aCaminho: (Toque & { alvo: string; dono: string; fonte?: string; mandado: number; causa: string })[] = [];
/** a janela que o JOGO tem aberta em cada alvo: desde o último golpe que entrou, a soma, e quanto dela é de cada dono */
const doJogo = somemJunto(new Map<string, { t: number; soma: number; donos: Map<string, number> }>());
/** para os afterEvents: que causa tinha cada "override" que saiu do dealDamage, por (alvo, autor) */
let traducoes: { chave: string; t: number; causa: string; dano: number; real: number }[] = [];
/** pontos de armadura do jogo de cada alvo, por causa, resolvidos dos golpes fora da porta */
const armadura = somemJunto(new Map<string, Map<string, number>>());

function meuNaJanela(alvo: string, dono: string): Toque | undefined {
  const t = now();
  const novo = aCaminho.find((x) => x.alvo === alvo && x.dono === dono && t - x.t <= 1);
  const velho = entrou.get(alvo)?.get(dono);
  return velho && t - velho.t < 10 ? velho : novo;
}
/** o que o jogo já somou na janela aberta deste alvo (0 = fechada), e quanto disso é de OUTRO dono */
function janelaDoJogo(alvo: string, dono: string): { soma: number; deOutros: number } {
  const t = now();
  const j = doJogo.get(alvo);
  let soma = 0, deOutros = 0;
  if (j && t - j.t < 10) {
    soma = j.soma;
    for (const [d, v] of j.donos) if (d && d !== dono) deOutros += v;
  }
  for (const x of aCaminho)
    if (x.alvo === alvo && t - x.t <= 1) {
      soma += x.mandado;
      if (x.dono && x.dono !== dono) deOutros += x.mandado;
    }
  return { soma, deOutros };
}
/** o ataque do jogo chega já descontado do que a janela somou, e o golpe do mod usa o valor dele: devolve a parte que não
 *  é do próprio dono, para sair o mesmo que sozinho (sozinho não há nada a devolver) */
export function semJanelaAlheia(alvo: Entity, autor: Entity, dano: number): number {
  const dono = donoDoGolpe(autor);
  if (!porta.ligada || !dono || dano <= 0) return dano;
  const { soma, deOutros } = janelaDoJogo(alvo.id, dono);
  return deOutros > 0 ? dano + Math.max(0, soma - (meuNaJanela(alvo.id, dono)?.final ?? 0)) : dano;
}
/** o jogo reduz o golpe físico por R = max(A/5, A - d/2) / 25, até 0,8, com d = dano pedido (antes dos ganchos) */
const reducao = (A: number, d: number) => Math.min(0.8, Math.max(A / 5, A - d / 2) / 25);
function pontosDe(passou: number, d: number) {
  const x = 25 * Math.max(0, 1 - passou);
  return x < 0.02 ? 0 : x <= d / 8 ? 5 * x : x + d / 2;
}
/** armadura de um alvo para uma causa ainda não vista nele: outra física já vista, o que ele veste, ou a base do tipo */
const PECA: Record<string, number[]> = { leather: [1, 3, 2, 1], golden: [2, 5, 3, 1], chainmail: [2, 5, 4, 1], iron: [2, 6, 5, 2], diamond: [3, 8, 6, 3], netherite: [3, 8, 6, 3] };
const ARMADURA_BASE: Record<string, number> = { "minecraft:zombie": 2, "minecraft:husk": 2, "fendas:sentinela": 2 };
const FISICA = new Set(["entityAttack", "projectile"]);
function armaduraDe(alvo: Entity, causa: string): number {
  const vistas = armadura.get(alvo.id);
  const v = vistas?.get(causa);
  if (v !== undefined) return v;
  if (!FISICA.has(causa)) return 0;
  for (const [c, a] of vistas ?? []) if (FISICA.has(c)) return a;
  let a = ARMADURA_BASE[alvo.typeId] ?? 0;
  try {
    const eq = alvo.getComponent("minecraft:equippable") as { getEquipment(s: string): { typeId: string } | undefined } | undefined;
    ["Head", "Chest", "Legs", "Feet"].forEach((s, i) => (a += PECA[eq?.getEquipment(s)?.typeId.replace("minecraft:", "").split("_")[0] ?? ""]?.[i] ?? 0));
  } catch {} // o jogo nem sempre deixa ler o equipamento de um bicho
  return a;
}
function chamadaDe(ev: { hurtEntity: Entity; damageSource: { damagingEntity?: Entity } }): Chamada | undefined {
  return chamada && chamada.alvo === ev.hurtEntity.id && chamada.fonte === ev.damageSource.damagingEntity?.id ? chamada : undefined;
}
type Depois = { hurtEntity: Entity; damage: number; damageSource: { cause: EntityDamageCause; damagingEntity?: Entity } };
function traducaoDe(ev: Depois) {
  const chave = `${ev.hurtEntity.id}|${ev.damageSource.damagingEntity?.id}`;
  let melhor: (typeof traducoes)[number] | undefined;
  for (const x of traducoes) if (x.chave === chave && now() - x.t <= 2 && (!melhor || Math.abs(x.dano - ev.damage) < Math.abs(melhor.dano - ev.damage))) melhor = x;
  return melhor;
}
/** quanto um golpe tirou de verdade, nos afterEvents: pela porta, o evento pode trazer um pouco a mais (a sobra volta) */
export function danoDe(ev: Depois): number {
  return (ev.damageSource.cause as string) === "override" ? (traducaoDe(ev)?.real ?? ev.damage) : ev.damage;
}
/** a causa verdadeira de um golpe: só muda o que saiu da porta */
export function causaDe(ev: { hurtEntity: Entity; damage: number; damageSource: { cause: EntityDamageCause; damagingEntity?: Entity } }): EntityDamageCause {
  const c = ev.damageSource.cause;
  if ((c as string) !== "override") return c;
  if ("cancel" in ev) {
    const k = chamadaDe(ev);
    return k?.porta ? (k.causa as EntityDamageCause) : c;
  }
  return (traducaoDe(ev as Depois)?.causa as EntityDamageCause | undefined) ?? c;
}
const resistencia = (e: Entity) => {
  const x = e.getEffect("resistance");
  return x ? Math.max(0, 1 - 0.2 * (x.amplifier + 1)) : 1;
};
/** começo do beforeEvent (combat.ts): devolve o evento com a causa verdadeira. "override" pode pular a armadura e a
 *  resistência que o jogo daria: se o dano chegou bruto, desconta aqui; se chegou menor, o jogo já descontou */
export function abreGolpe(cru: EntityHurtBeforeEvent): { ev: EntityHurtBeforeEvent; k?: Chamada; bruto: number } {
  const k = chamadaDe(cru), bruto = cru.damage, alvo = cru.hurtEntity;
  if (!k || alvo.typeId === "minecraft:player" || !(k.pedido > 0)) return { ev: cru, k, bruto };
  if (!k.porta) {
    const r = resistencia(alvo);
    if (r > 0 && !SEM_PORTA.has(k.causa) && janelaDoJogo(alvo.id, "").soma === 0) {
      const f = bruto / k.pedido / r;
      if (f > 0 && f <= 1.001) {
        if (!armadura.has(alvo.id)) armadura.set(alvo.id, new Map());
        armadura.get(alvo.id)!.set(k.causa, pontosDe(f, k.pedido));
      }
    }
    return { ev: cru, k, bruto };
  }
  // o bruto verdadeiro sai do pedido original, não do valor inflado. Se o jogo já reduziu o override, vale a redução dele
  const jogo = k.enviado > 0 ? bruto / k.enviado : 1;
  k.brutoReal = k.pedido * (jogo < 0.999 ? jogo : resistencia(alvo) * (1 - reducao(armaduraDe(alvo, k.causa), k.pedido)));
  cru.damage = k.brutoReal;
  // contra o meu próprio golpe, a regra do jogo: só passa o maior que os dois valores guardados, já sem o que tirou
  if (k.meu) {
    k.nada = k.brutoReal <= k.meu.final + 1e-6;
    if (!k.nada) cru.damage = k.brutoReal - k.meu.final;
  }
  const fonte = cru.damageSource;
  const ev = {
    hurtEntity: alvo,
    damageSource: { cause: k.causa as EntityDamageCause, damagingEntity: fonte.damagingEntity, damagingProjectile: fonte.damagingProjectile },
    get damage() {
      return cru.damage;
    },
    set damage(v: number) {
      cru.damage = v;
    },
    get cancel() {
      return cru.cancel;
    },
    set cancel(v: boolean) {
      cru.cancel = v;
    },
  };
  return { ev: ev as EntityHurtBeforeEvent, k, bruto };
}
/** fim do beforeEvent, golpe não cancelado: acerta o valor do golpe da porta e anota quem está tentando entrar
 *  (só o afterEvent confirma). `bruto` é o que chegou ao beforeEvent */
export function fechaGolpe(cru: EntityHurtBeforeEvent, k: Chamada | undefined, bruto: number) {
  const alvo = cru.hurtEntity, autor = cru.damageSource.damagingEntity;
  if (alvo.typeId === "minecraft:player") return;
  const dono = donoDoGolpe(autor) ?? "";
  const causa = k?.causa ?? (cru.damageSource.cause as string);
  const inteiro = cru.damage;
  let mandado = inteiro;
  if (k?.porta) {
    k.real = inteiro;
    if (k.nada || inteiro <= 1e-6) return void (cru.cancel = true);
    const soma = porta.margem ? janelaDoJogo(alvo.id, dono).soma : 0;
    mandado = soma > 0 ? Math.max(inteiro, acima(soma)) : inteiro;
    // o fio a mais não pode matar quem o golpe de verdade não mataria: aí tira direto da vida
    if (k.vida <= mandado && k.vida > k.real) return void ((k.direto = k.real), (cru.cancel = true));
    k.sobra = mandado - k.real;
    cru.damage = mandado;
  }
  if (k && (cru.damageSource.cause as string) === "override") {
    traducoes = traducoes.filter((x) => now() - x.t <= 2);
    traducoes.push({ chave: `${alvo.id}|${autor?.id}`, t: now(), causa: k.porta ? k.causa : "override", dano: mandado, real: k.porta ? k.real! : mandado });
  }
  if (inteiro <= 0) return;
  aCaminho = aCaminho.filter((x) => now() - x.t <= 2);
  aCaminho.push({ alvo: alvo.id, dono, fonte: autor?.id, t: now(), final: inteiro, mandado, causa: cru.damageSource.cause as string });
  rastro.f?.(`antes: ${causa}${k?.porta ? " pela porta" : ""} de ${autor?.id} bruto ${bruto.toFixed(3)} final ${inteiro.toFixed(3)} mandado ${mandado.toFixed(3)}`);
}
world.afterEvents.entityHurt.subscribe((ev) => {
  // o engolido nunca confirma e pode sobrar na lista: vale o de valor mais próximo
  let i = -1;
  for (let n = 0; n < aCaminho.length; n++) {
    const y = aCaminho[n];
    if (y.alvo === ev.hurtEntity.id && y.fonte === ev.damageSource.damagingEntity?.id && (i < 0 || Math.abs(y.mandado - ev.damage) <= Math.abs(aCaminho[i].mandado - ev.damage))) i = n;
  }
  if (i < 0) return;
  const [x] = aCaminho.splice(i, 1);
  let j = doJogo.get(x.alvo);
  if (!j || x.t - j.t >= 10) doJogo.set(x.alvo, (j = { t: x.t, soma: 0, donos: new Map() }));
  j.t = x.t;
  j.soma += x.mandado;
  j.donos.set(x.dono, (j.donos.get(x.dono) ?? 0) + x.mandado);
  if (!x.dono || SEM_PORTA.has(x.causa === "override" ? causaDe(ev) : x.causa)) return;
  if (!entrou.has(x.alvo)) entrou.set(x.alvo, new Map());
  const m = entrou.get(x.alvo)!, velho = m.get(x.dono);
  m.set(x.dono, { t: x.t, final: (velho && x.t - velho.t < 10 ? velho.final : 0) + x.final });
});

export function dealDamage(target: Entity, amount: number, source?: Entity, cause: string = "magic", tipo?: string, miudo = false) {
  if (!alive(target)) return false;
  // "projectile" exige uma entidade-projétil; os nossos são só partículas e o motor recusava o dano
  // (até a 0.11.19 nenhum tiro de inimigo machucava). Conta como golpe do atirador: esquiva e bloqueio valem.
  const tiro = cause === "projectile";
  if (tiro) cause = source ? "entityAttack" : "magic";
  // a janela do jogo guarda golpe de outro dono: entra pela porta. Contra os próprios golpes, a regra do jogo de sempre
  // (sozinho nada disto acontece)
  let pelaPorta = false, enviado = amount;
  let meu: Toque | undefined;
  const dono = donoDoGolpe(source);
  if (porta.ligada && dono && !SEM_PORTA.has(cause) && target.typeId !== "minecraft:player") {
    const j = janelaDoJogo(target.id, dono);
    if (j.deOutros > 0) {
      pelaPorta = true;
      meu = meuNaJanela(target.id, dono);
      enviado = Math.max(amount, acima(j.soma));
      porta.usos++;
    }
  }
  const h = target.getComponent("minecraft:health");
  const antes = { ...danoDoMod }, fora = chamada;
  danoDoMod.tiro = tiro;
  danoDoMod.agora = true;
  danoDoMod.miudo = miudo;
  danoDoMod.tipo = tipo; // tipo de dano (realm/afinidades.ts); vazio = o da arma na mão
  const k: Chamada = { alvo: target.id, fonte: source?.id, causa: cause, pedido: amount, porta: pelaPorta, enviado, meu, vida: h?.currentValue ?? 0 };
  chamada = k;
  try {
    let feriu = target.applyDamage(enviado, { cause: (pelaPorta ? "override" : cause) as any, damagingEntity: source });
    if (h && target.isValid) {
      if (k.direto !== undefined) {
        h.setCurrentValue(Math.max(0.01, k.vida - k.direto));
        feriu = true;
        porta.diretos++;
        if (source) for (const f of aoDireto) f(target, source, cause as EntityDamageCause, k.direto);
      } else if (k.sobra && h.currentValue > 0) {
        const demais = Math.min(k.sobra, Math.max(0, k.vida - h.currentValue - k.real!));
        if (demais > 0) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + demais));
      }
    }
    if (source?.typeId === "minecraft:player") rastro.f?.(`dealDamage ${cause} pedido ${amount.toFixed(2)} de ${source.id} porta ${pelaPorta ? `SIM (meu ${(meu?.final ?? 0).toFixed(3)}, enviado ${enviado.toFixed(3)})` : "não"} resposta ${feriu} tirou ${(k.vida - (h && target.isValid ? h.currentValue : 0)).toFixed(3)}${k.direto !== undefined ? " (direto na vida)" : ""}`);
    if (feriu) marcaGolpe(target, source);
    return feriu;
  } catch (e) {
    log("dealDamage falhou", cause, String(e));
    return false;
  } finally {
    chamada = fora;
    danoDoMod.agora = antes.agora;
    danoDoMod.tipo = antes.tipo;
    danoDoMod.miudo = antes.miudo;
    danoDoMod.tiro = antes.tiro;
  }
}

/** os ganchos de dano rodam depois da vida extra: dano somado ali precisa ser dividido por ela, ou sai multiplicado nos fortes */
export function vidaExtra(e: Entity): number {
  const v = e.getDynamicProperty("fendas:hpmul");
  return typeof v === "number" && v > 0 ? v : 1;
}
/** vida como o jogador a sente: a nativa vezes a vida extra (faixa, grupo, fase) */
export function vidaEfetiva(e: Entity): { atual: number; max: number } | undefined {
  const h = e.getComponent("minecraft:health");
  if (!h) return undefined;
  const x = vidaExtra(e);
  return { atual: Math.ceil(Math.max(0, h.currentValue) * x), max: Math.round(h.effectiveMax * x) };
}
