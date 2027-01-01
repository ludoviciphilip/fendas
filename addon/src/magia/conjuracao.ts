/**
 * Conjuração por magia (tempo, gesto, cor, som) e magia sustentada.
 *
 * Magia comum: o tempo vem de magia/forcas.ts; `defineConjuracao(id, {...})` só dá cor e som. Enquanto conjura, o mago
 * faz o clipe da força (conj_*), ganha a aura do domínio e, das médias para cima, anda mais devagar. Um golpe que tira
 * vida desfaz a magia sem cobrar mana; dano parado (fogo, veneno, fome) e golpe engolido por barreira ou escudo não.
 * Proteção que não passa por `registraBarreira` avisa com `absorveu(p)` (magia/barreiras.ts). Esquivar ou trocar o item
 * também desiste.
 *
 * Magia sustentada: dentro do `cast` da habilidade, `return sustenta(p, id, def)`. O `mp` da habilidade é o custo de
 * entrada; `def.mana` é cobrado por segundo, sem recuperação de mana enquanto durar. Usar a mesma magia de novo
 * encerra, e ela também acaba sem mana, na morte, ao trocar de dimensão, sair ou trocar o item da mão. A que tem o item
 * preso (`itemLivre` falso) para também com golpe e esquiva, salvo `golpeEncerra: false`. `gesto` é o clipe em laço.
 * Quem altera o mundo (ponte, por exemplo) precisa anotar antes e desfazer em `aoTerminar` e na volta do servidor
 * (magia/temporarios.ts faz isso para blocos).
 */
import { Entity, EquipmentSlot, Player, system, world } from "@minecraft/server";
import type { Vfx } from "../core/vfx";
import { CONJ, CONJ_T } from "../core/camadas";
import { actNow, clipeDe, isAnimEnabled, playAct as anim } from "../combat/anim";
import { tremorMagia } from "../combat/feel";
import { aimDir } from "../combat/lockon";
import { hurtHooks } from "../combat/combat";
import { getRT } from "../combat/state";
import { ajusteDe, seguraMagia } from "./ajustes";
import { golpeAbsorvido } from "./barreiras";
import { CATALYSTS, maoEsquerda } from "../build/scaling";
import { varinhaDe } from "./varinhas_dados";
import { Forca, TEMPOS, ritualDe } from "./forcas";
import { flash, lightNear } from "../core/light";
import { COL, RGBA, fx, living, log, now, norm, sound, vidaNoGolpe } from "../core/util";
import { apaga, brilha, startBrilho } from "./brilho";
import { maoDe, segue, solto } from "./efeitos";
import { SINAIS, juntaSinal, sinalDe, soltaSinal } from "./sinais";

/** o cajado segue "conjurando" um instante depois de soltar, senão as folhas e o clarão nem aparecem */
const RASTRO = 16;
export interface Conjuracao {
  tempo?: number;
  gesto?: string;
  cor?: RGBA;
  som?: string;
  tom?: number;
  /** sem efeito: todo golpe que tira vida interrompe */
  interrompe?: boolean;
}
const PADRAO: Required<Conjuracao> = { tempo: TEMPOS.media, gesto: "channel", cor: COL.arcano, som: "mob.evocation_illager.prepare_attack", tom: 1.5, interrompe: true };
const CORES: Record<string, RGBA> = {
  orbe: COL.arcano,
  luz: COL.sagrado,
  bosque: COL.natureza,
  maldicao: COL.maldicao,
  lanca_raios: COL.raio,
  encanto_feerico: COL.feerico,
  lanca_gelo: COL.gelo,
  teleporte: COL.arcano,
  meteoro: COL.fogo,
  julgamento: COL.sagrado,
  escudo_fe: COL.sagrado,
  dreno: COL.sangue,
  tempestade: COL.raio,
  rajada_fogo: COL.fogo,
  jato_glacial: COL.gelo,
  corrente_raios: COL.raio,
  mare: [0.3, 0.6, 1, 0.9],
  explosao_arcana: COL.arcano,
  prisao_gelo: COL.gelo,
  fogo_juizo: COL.sagrado,
  marca_destino: COL.arcano,
  punho_fe: COL.sagrado,
  laco_espinhos: COL.feerico,
};
const PROPRIAS = new Map<string, Conjuracao>();
export const defineConjuracao = (id: string, c: Conjuracao) => void PROPRIAS.set(id, c);
/** tempo de conjuração já com maestria e armadura; nunca instantâneo */
export const noRitmo = (tempo: number, ritmo = 1) => Math.max(Math.min(4, tempo), Math.round(tempo * ritmo));
export function conjuracaoDe(id: string, forca: Forca = ritualDe(id)): Required<Conjuracao> {
  return { ...PADRAO, cor: CORES[id] ?? PADRAO.cor, ...PROPRIAS.get(id), tempo: TEMPOS[forca] };
}

// ---------------- conjuração ----------------
/** ordem das forças em `fendas:conj` */
const FORCAS_AURA: Forca[] = ["barreira", "rapida", "media", "forte", "suprema"];
/**
 * Sem comparar com o valor atual: `getProperty` só muda no tick seguinte, e apagar e reacender no mesmo tick
 * (a contínua que nasce ao soltar) ficava apagado.
 */
function poe(p: Player, conj: number, t: number) {
  try {
    if (!p.isValid) return;
    p.setProperty(CONJ, conj);
    p.setProperty(CONJ_T, t);
  } catch {}
}
/** o que as duas propriedades devem valer agora, por jogador */
const acesa = new Map<string, { conj: number; t: number }>();
function marca(p: Player, conj: number, t: number) {
  const a = { conj, t };
  acesa.set(p.id, a);
  poe(p, conj, t);
  return a;
}
const codigo = (id: string, forca: Forca) => SINAIS.indexOf(sinalDe(id)) * 5 + Math.max(0, FORCAS_AURA.indexOf(forca));
/** acende a aura do domínio da magia `id` no corpo de `p` (camada no cliente, sem atraso); `ticks` 0 = sustentada */
export const aura = (p: Player, id: string, forca: Forca, ticks = 0) => void marca(p, 1 + codigo(id, forca), Math.min(200, ticks));
export const semAura = (p: Player) => void marca(p, 0, 0);
/** clarão e onda de quando a magia sai; some sozinho sem apagar a contínua que tenha nascido junto */
function clarao(p: Player, id: string, forca: Forca) {
  const conj = acesa.get(p.id)?.conj ?? 0;
  const a = marca(p, conj, 201 + codigo(id, forca));
  system.runTimeout(() => {
    if (acesa.get(p.id) === a) marca(p, conj, 0);
  }, 8);
}

/** quantas notas sobem de tom durante o canto */
const CARGA: Record<Forca, number> = { barreira: 1, rapida: 2, media: 3, forte: 5, suprema: 8, raca: 0 };
/** estalo ao soltar, em camadas: som, volume, tom */
const ESTALO: Record<Forca, [string, number, number][]> = {
  barreira: [["random.orb", 0.5, 1.6]],
  rapida: [["mob.evocation_illager.cast_spell", 0.6, 1.5], ["item.trident.throw", 0.4, 1.4]],
  media: [["mob.evocation_illager.cast_spell", 0.8, 1.15], ["item.trident.throw", 0.6, 0.9], ["firework.blast", 0.4, 1.3]],
  forte: [["mob.evocation_illager.cast_spell", 1, 0.9], ["firework.large_blast", 0.7, 0.9], ["random.explode", 0.35, 1.6]],
  suprema: [["mob.evocation_illager.cast_spell", 1, 0.7], ["random.explode", 0.6, 0.9], ["firework.large_blast", 1, 0.6], ["item.trident.thunder", 0.5, 1.1]],
  raca: [],
};
function cantando(eu: Andamento) {
  const n = CARGA[eu.forca];
  for (let i = 0; i < n; i++)
    system.runTimeout(() => {
      if (conjurando.get(eu.p.id) !== eu || !eu.p.isValid) return;
      const k = n > 1 ? i / (n - 1) : 1;
      sound(eu.p.dimension, "chime.amethyst_block", eu.p.location, 0.5 + 0.4 * k, 0.7 + 1.1 * k);
    }, Math.floor((i * eu.tempo) / n));
  // o clímax da suprema começa a meio segundo do fim
  if (eu.forca === "suprema")
    system.runTimeout(() => {
      if (conjurando.get(eu.p.id) === eu && eu.p.isValid) sound(eu.p.dimension, "beacon.activate", eu.p.location, 0.9, 1.6);
    }, Math.max(0, eu.tempo - 10));
}

/** tamanho da explosão da aura, amplificador da lentidão (-1 = sem) e corpo do mago por força */
const AURA_TAM: Record<Forca, number> = { barreira: 0.7, rapida: 0.7, media: 0.9, forte: 1.05, suprema: 1.25, raca: 0 };
const LENTO: Record<Forca, number> = { barreira: -1, rapida: -1, media: 1, forte: 2, suprema: 3, raca: -1 };

/** com varinha (`conjv_`/`soltav_`) ou cajado (`conjc_`/`soltac_`) na mão que lança, o corpo tem clipes próprios, espelhados
 * em `_e` na secundária */
function clipeDoFoco(p: Player, clipe: string): string {
  if (!/^(conj|solta)_/.test(clipe)) return clipe;
  const m = maos(p);
  const [item, lado] = CATALYSTS[m.mao] || varinhaDe(m.mao) ? [m.mao, ""] : [m.outra, "_e"];
  const tipo = varinhaDe(item) ? "v_" : item.startsWith("fendas:cajado_") ? "c_" : undefined;
  return tipo ? clipe.replace("_", tipo) + lado : clipe;
}

/** toca um clipe do corpo por até `ticks` e segura a postura da arma fora do canal enquanto isso; `noCliente` só limpa o canal */
export function gesto(p: Player, clipe: string, ticks: number, noCliente = false) {
  if (!p.isValid || !isAnimEnabled(p)) return;
  const fim = Number.isFinite(ticks) ? `query.anim_time > ${((ticks + 6) / 20).toFixed(2)}` : "query.anim_time > 90.0";
  actNow.set(p.id, { name: clipe, start: system.currentTick, until: system.currentTick + ticks });
  try {
    // o clipe do foco não tem versão de saia: procurar por ele primeiro (`conjv_arco_saia` não existe, e nada tocava)
    const foco = clipeDoFoco(p, clipe);
    const nome = noCliente ? "clear" : foco !== clipe ? foco : clipeDe(p, clipe);
    p.runCommand(`playanimation @s animation.fendas.${nome} none 0.12 "${fim}" fendas_act`);
  } catch {}
}

const frente = (p: Player) => {
  const v = p.getViewDirection();
  return norm({ x: v.x, y: 0, z: v.z });
};

interface Andamento {
  id: string;
  nome: string;
  p: Player;
  forca: Forca;
  t0: number;
  tempo: number;
  itens: string;
  sinal?: () => void;
  falhou: () => void;
  cancelada?: Desiste;
}
export type Desiste = "golpe" | "esquiva" | "item" | "morte" | "saida";
const conjurando = new Map<string, Andamento>();
export const estaConjurando = (p: Player) => conjurando.has(p.id);
export const conjurandoQual = (p: Player): string | undefined => conjurando.get(p.id)?.id;

function itensDe(p: Player) {
  const m = maos(p);
  return `${p.dimension.id}|${m.slot}|${m.mao}|${m.outra}`;
}

function comeco(p: Player, eu: Andamento, c: Required<Conjuracao>) {
  const { id, forca, tempo } = eu;
  const sinal = juntaSinal(p.dimension, maoDe(p), aimDir(p), sinalDe(id));
  eu.sinal = segue(sinal, () => (p.isValid && conjurando.get(p.id) === eu ? maoDe(p) : undefined), tempo + 2);
  fx(p.dimension, "fendas:converge", maoDe(p), { color: c.cor, radius: 0.8, life: tempo / 20, count: 14 });
  for (let k = 0; k < tempo; k += 4)
    system.runTimeout(() => {
      if (conjurando.get(p.id) === eu && p.isValid) lightNear(p.dimension, maoDe(p), Math.round(6 + (k / tempo) * 8), 5);
    }, k);
  sound(p.dimension, c.som, p.location, 0.5, c.tom);
  if (forca === "raca") return anim(p, c.gesto);
  gesto(p, `conj_${forca}`, tempo);
  aura(p, id, forca, tempo);
  cantando(eu);
  if (LENTO[forca] >= 0) p.addEffect("slowness", tempo + 2, { amplifier: LENTO[forca], showParticles: false });
}

/** tira o que a conjuração pôs no mundo; a lentidão de outra fonte, mais forte ou mais longa, fica */
function desmonta(eu: Andamento) {
  conjurando.delete(eu.p.id);
  eu.sinal?.();
  const p = eu.p;
  if (eu.forca !== "raca") semAura(p);
  if (!p.isValid || LENTO[eu.forca] < 0) return;
  const e = p.getEffect("slowness");
  if (e && e.amplifier === LENTO[eu.forca] && e.duration <= eu.tempo + 2) p.removeEffect("slowness");
}

/** desfaz a conjuração em curso: sem mana cobrada e um instante antes de tentar de novo */
export function cancela(p: Player, motivo: Desiste): boolean {
  const eu = conjurando.get(p.id);
  // poderes de raça continuam como sempre foram
  if (!eu || (eu.forca === "raca" && motivo !== "morte" && motivo !== "saida")) return false;
  eu.cancelada = motivo;
  desmonta(eu);
  if (motivo === "saida" || !p.isValid) return true;
  apaga(p);
  eu.falhou();
  if (motivo === "morte") return true;
  solto(p.dimension, "mg_aura_desfaz" as Vfx, p.location, AURA_TAM[eu.forca]);
  sound(p.dimension, "random.fizz", p.location, 0.7, 0.7);
  sound(p.dimension, "random.glass", p.location, 0.4, 0.6);
  // a esquiva tem o clipe dela
  if (motivo !== "esquiva") gesto(p, "conj_desfeita", 12);
  try {
    p.onScreenDisplay.setActionBar(motivo === "golpe" ? "§cO golpe desfez a sua magia." : "§7Você desistiu da magia.");
  } catch {}
  return true;
}

function progresso(eu: Andamento) {
  const cheio = Math.min(10, Math.round(((now() - eu.t0) / eu.tempo) * 10));
  try {
    eu.p.onScreenDisplay.setActionBar(`§7${eu.nome} §b${"▮".repeat(cheio)}§8${"▮".repeat(10 - cheio)}`);
  } catch {}
}

function acompanha() {
  for (const eu of conjurando.values()) {
    const p = eu.p;
    if (!p.isValid) continue;
    if (eu.forca === "raca") continue;
    if (itensDe(p) !== eu.itens) cancela(p, "item");
    else if ((now() - eu.t0) % 2 === 0) progresso(eu);
  }
}

/**
 * Canaliza e, ao fim do tempo, chama `soltar` (false = a magia não saiu); `falhou` quando algo desfaz antes.
 * A mana só sai em `soltar`.
 */
export function conjura(p: Player, id: string, soltar: () => boolean, falhou: () => void, o: { nome?: string; raca?: boolean; ritmo?: number } = {}) {
  const forca: Forca = o.raca ? "raca" : ritualDe(id);
  const c = conjuracaoDe(id, forca);
  c.tempo = noRitmo(c.tempo, o.ritmo);
  const eu: Andamento = { id, nome: o.nome ?? id, p, forca, t0: now(), tempo: c.tempo, itens: itensDe(p), falhou };
  // um sopro ou feixe em curso dá lugar à nova magia
  if (forca !== "raca" && encerraNoGolpe(p)) encerraSustentada(p, "troca");
  conjurando.set(p.id, eu);
  brilha(p, c.tempo + RASTRO);
  comeco(p, eu, c);
  system.runTimeout(() => {
    if (conjurando.get(p.id) !== eu) return;
    desmonta(eu);
    if (!p.isValid) return;
    if (!living(p)) {
      apaga(p);
      return falhou();
    }
    const dir = aimDir(p);
    const at = maoDe(p);
    if (!soltar()) return;
    soltaSinal(p.dimension, at, dir, sinalDe(id));
    flash(p.dimension, at, 15, 4);
    if (forca === "raca") return;
    clarao(p, id, forca);
    for (const [som, vol, tom] of ESTALO[forca]) sound(p.dimension, som, p.location, vol, tom);
    tremorMagia(p, forca);
    solto(p.dimension, `mg_aura_solta_${sinalDe(id)}` as Vfx, p.location, AURA_TAM[forca], frente(p));
    // depois de `soltar`: o gesto de soltar vale sobre o que a magia tiver pedido; a contínua segue no laço dela
    if (!vivas.get(p.id)?.def.gesto) gesto(p, `solta_${forca}`, forca === "suprema" ? 16 : 11);
  }, c.tempo);
}

// ---------------- sustentada ----------------
export type Motivo = "vontade" | "mana" | "morte" | "dimensao" | "saida" | "item" | "forma" | "erro" | "troca" | "golpe" | "esquiva";
export interface Sustentada {
  nome: string;
  /** mana por segundo; função quando o custo muda (ponte que cresce) */
  mana: number | ((p: Player) => number);
  cada?: number; // ticks entre passos (padrão 2)
  /** continua ao trocar o item da mão */
  itemLivre?: boolean;
  /** golpe e esquiva encerram; sem dizer, vale para quem não tem `itemLivre` */
  golpeEncerra?: boolean;
  /** clipe do corpo em laço enquanto durar */
  gesto?: string;
  /** o corpo é posto pelo cliente enquanto o desenho existir (jorros: scripts/jorro_camada.py), e o clipe não é tocado */
  noCliente?: boolean;
  passo?: (p: Player, ticks: number) => boolean | void; // false = acabou
  /** na saída `p` já não é válido: use só `p.id` */
  aoTerminar?: (p: Player, motivo: Motivo) => void;
  recarga?: number; // ticks depois de acabar (padrão 20)
}
interface Viva {
  id: string;
  def: Sustentada;
  p: Player;
  slot: number;
  mao: string;
  outra: string;
  dim: string;
  t: number;
}
const vivas = new Map<string, Viva>();
/** preenchido por abilities.ts: forma transformada, sem magias */
export const impede: { f?: (p: Player) => boolean } = {};
export const sustentando = (p: Player): string | undefined => vivas.get(p.id)?.id;

function maos(p: Player) {
  const eq = p.getComponent("minecraft:equippable");
  return { slot: p.selectedSlotIndex, mao: eq?.getEquipment(EquipmentSlot.Mainhand)?.typeId ?? "", outra: maoEsquerda(p)?.typeId ?? "" };
}
const porSegundo = (v: Viva) => (typeof v.def.mana === "function" ? v.def.mana(v.p) : v.def.mana);

export function sustenta(p: Player, id: string, def: Sustentada): boolean {
  encerraSustentada(p, "troca");
  vivas.set(p.id, { id, def, p, ...maos(p), dim: p.dimension.id, t: 0 });
  getRT(p).sustenta = id;
  brilha(p, Infinity);
  if (def.gesto) {
    gesto(p, def.gesto, Infinity, def.noCliente);
    aura(p, id, "media");
  }
  try {
    p.onScreenDisplay.setActionBar(`§b${def.nome} ativa §7(use de novo para encerrar)`);
  } catch {}
  return true;
}

export function encerraSustentada(p: Player, motivo: Motivo = "vontade"): boolean {
  const v = vivas.get(p.id);
  if (!v) return false;
  vivas.delete(p.id);
  apaga(p);
  // quem saiu já não tem estado de luta para limpar
  if (motivo !== "saida") {
    const r = getRT(p);
    r.sustenta = undefined;
    r.cd.set(v.id, now() + Math.round((v.def.recarga ?? 20) * ajusteDe(v.p, v.id).recarga));
    if (v.def.gesto) semAura(v.p);
    if (v.def.gesto && motivo !== "esquiva") gesto(v.p, "conj_fim", 10);
  }
  try {
    v.def.aoTerminar?.(p, motivo);
  } catch (e) {
    log("fim de magia sustentada falhou", v.id, String(e));
  }
  if (motivo !== "saida" && p.isValid)
    try {
      p.onScreenDisplay.setActionBar(motivo === "mana" ? `§bSem mana: §7${v.def.nome} se desfez.` : motivo === "golpe" ? `§cO golpe desfez: §7${v.def.nome}.` : `§7${v.def.nome} encerrada.`);
    } catch {}
  return true;
}

function passo(v: Viva, cada: number) {
  const p = v.p;
  if (!p.isValid) return encerraSustentada(p, "saida");
  if (!living(p)) return encerraSustentada(p, "morte");
  if (p.dimension.id !== v.dim) return encerraSustentada(p, "dimensao");
  if (impede.f?.(p)) return encerraSustentada(p, "forma");
  const m = maos(p);
  if (!v.def.itemLivre && (m.slot !== v.slot || m.mao !== v.mao || m.outra !== v.outra)) return encerraSustentada(p, "item");
  const r = getRT(p);
  const custo = (porSegundo(v) * ajusteDe(p, v.id).mana * cada) / 20;
  if (r.mp < custo) return encerraSustentada(p, "mana");
  r.mp -= custo;
  if (v.def.passo?.(p, v.t) === false) encerraSustentada(p, "vontade");
  v.t += cada;
}

/** há uma contínua que um golpe ou esquiva interrompe? */
export function encerraNoGolpe(p: Player): boolean {
  const v = vivas.get(p.id);
  return !!v && (v.def.golpeEncerra ?? !v.def.itemLivre);
}

/** dano que não é golpe: não desfaz magia */
export const PARADO = new Set(["fire", "fireTick", "lava", "magma", "campfire", "soulCampfire", "drowning", "starve", "wither", "temperature", "freezing", "contact", "suffocation", "selfDestruct", "override", "void"]);
/** vida antes do primeiro golpe de cada tick: escudo que engole o golpe inteiro deixa a vida como estava */
const vidaAntes = new Map<string, { vida: number; tick: number }>();
const vidaDe = (e: Entity) => e.getComponent("minecraft:health")?.currentValue ?? 0;

let ligado = false;
export function startConjuracao() {
  if (ligado) return;
  ligado = true;
  startBrilho();
  let tique = 0;
  system.runInterval(() => {
    tique++;
    acompanha();
    for (const v of [...vivas.values()]) {
      const cada = Math.max(1, v.def.cada ?? 2);
      if (tique % cada) continue;
      try {
        passo(v, cada);
      } catch (e) {
        log("magia sustentada falhou", v.id, String(e));
        encerraSustentada(v.p, "erro");
      }
    }
  }, 1);
  world.afterEvents.entityDie.subscribe((ev) => {
    const e = ev.deadEntity;
    if (e.typeId !== "minecraft:player") return;
    cancela(e as Player, "morte");
    encerraSustentada(e as Player, "morte");
  });
  world.afterEvents.playerDimensionChange.subscribe((ev) => void encerraSustentada(ev.player, "dimensao"));
  world.beforeEvents.playerLeave.subscribe((ev) => {
    const p = ev.player;
    // aqui não se pode mexer no mundo: o fim roda no tick seguinte
    system.run(() => {
      cancela(p, "saida");
      encerraSustentada(p, "saida");
    });
  });
  hurtHooks.push((ev) => {
    const e = ev.hurtEntity;
    if (e.typeId !== "minecraft:player" || (!conjurando.has(e.id) && !vivas.has(e.id))) return;
    if (vidaAntes.get(e.id)?.tick !== now()) vidaAntes.set(e.id, { vida: vidaNoGolpe(e), tick: now() });
  });
  world.afterEvents.entityHurt.subscribe((ev) => {
    const e = ev.hurtEntity;
    const antes = vidaAntes.get(e.id);
    if (!antes) return;
    vidaAntes.delete(e.id);
    const causa = ev.damageSource.cause as string;
    // o veneno chega como "magic" sem autor
    if (PARADO.has(causa) || (causa === "magic" && !ev.damageSource.damagingEntity)) return;
    const p = e as Player;
    if (conjuracaoTeste.diz) log("[conjuração] golpe:", causa, `vida ${antes.vida.toFixed(1)} -> ${vidaDe(p).toFixed(1)} absorvido ${golpeAbsorvido(p)} conjurando ${conjurando.has(p.id)}`);
    if (golpeAbsorvido(p) || vidaDe(p) >= antes.vida - 0.01) return;
    if ((conjurando.has(p.id) || encerraNoGolpe(p)) && seguraMagia.some((f) => f(p))) return;
    cancela(p, "golpe");
    if (encerraNoGolpe(p)) encerraSustentada(p, "golpe");
  });
}

export const conjuracaoTeste = { vivas, conjurando, diz: false };
