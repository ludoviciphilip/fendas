/**
 * Conjuração por magia (tempo, gesto, cor, som) e magia sustentada.
 *
 * Magia comum: `defineConjuracao(id, {...})`; quem não declarar fica com o ritual de sempre.
 *
 * Magia sustentada: dentro do `cast` da habilidade, `return sustenta(p, id, def)`. O `mp` da habilidade é o custo de
 * entrada; `def.mana` é cobrado por segundo, sem recuperação de mana enquanto durar. Usar a mesma magia de novo
 * encerra, e ela também acaba sem mana, na morte, ao trocar de dimensão, sair ou trocar o item da mão.
 * Quem altera o mundo (ponte, por exemplo) precisa anotar antes e desfazer em `aoTerminar` e na volta do servidor
 * (magia/temporarios.ts faz isso para blocos).
 */
import { EquipmentSlot, Player, system, world } from "@minecraft/server";
import { playAct as anim } from "../combat/anim";
import { aimDir } from "../combat/lockon";
import { getRT } from "../combat/state";
import { flash, lightNear } from "../core/light";
import { COL, RGBA, fx, living, log, now, sound } from "../core/util";
import { apaga, brilha, startBrilho } from "./brilho";
import { maoDe, segue, tira } from "./efeitos";
import { juntaSinal, sinalDe, soltaSinal } from "./sinais";

export const RITUAL = 9; // ticks do ritual padrão
/** o cajado segue "conjurando" um instante depois de soltar, senão as folhas e o clarão nem aparecem */
const RASTRO = 16;
export interface Conjuracao {
  tempo?: number;
  gesto?: string; // clipe do jogador (cast_forward, cast_raise, channel, slam...)
  cor?: RGBA;
  som?: string;
  tom?: number;
  /** um golpe de 25% da vida desfaz a conjuração */
  interrompe?: boolean;
}
const PADRAO: Required<Conjuracao> = { tempo: RITUAL, gesto: "channel", cor: COL.arcano, som: "mob.evocation_illager.prepare_attack", tom: 1.5, interrompe: false };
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
  explosao_arcana: COL.arcano,
  prisao_gelo: COL.gelo,
  fogo_juizo: COL.sagrado,
  marca_destino: COL.arcano,
  punho_fe: COL.sagrado,
  laco_espinhos: COL.feerico,
};
const PROPRIAS = new Map<string, Conjuracao>();
export const defineConjuracao = (id: string, c: Conjuracao) => void PROPRIAS.set(id, c);
export function conjuracaoDe(id: string): Required<Conjuracao> {
  const c = PROPRIAS.get(id);
  return c ? { ...PADRAO, cor: CORES[id] ?? PADRAO.cor, ...c } : { ...PADRAO, cor: CORES[id] ?? PADRAO.cor };
}

// ---------------- ritual ----------------
function comeco(p: Player, id: string, c: Required<Conjuracao>, vivo: () => boolean): () => void {
  const col = c.cor;
  anim(p, c.gesto);
  const sinal = juntaSinal(p.dimension, maoDe(p), aimDir(p), sinalDe(id));
  const tirar = segue(sinal, () => (p.isValid && vivo() ? maoDe(p) : undefined), c.tempo + 2);
  fx(p.dimension, "fendas:converge", maoDe(p), { color: col, radius: 0.8, life: c.tempo / 20, count: 14 });
  for (let k = 0; k < c.tempo; k += 2)
    system.runTimeout(() => {
      if (!p.isValid || !vivo()) return;
      lightNear(p.dimension, maoDe(p), Math.round(6 + (k / c.tempo) * 8), 3);
    }, k);
  sound(p.dimension, c.som, p.location, 0.5, c.tom);
  return tirar;
}
function solta(p: Player, id: string) {
  const at = maoDe(p);
  soltaSinal(p.dimension, at, aimDir(p), sinalDe(id));
  flash(p.dimension, at, 15, 4);
}

interface Andamento {
  id: string;
  interrompe: boolean;
  cancelada?: "golpe" | "morte";
}
const conjurando = new Map<string, Andamento>();
export const estaConjurando = (p: Player) => conjurando.has(p.id);

/** canaliza e, ao fim do tempo, chama `soltar`; `falhou` quando um golpe ou a morte desfaz. A mana só sai em `soltar`. */
export function conjura(p: Player, id: string, soltar: () => void, falhou: () => void) {
  const c = conjuracaoDe(id);
  const eu: Andamento = { id, interrompe: c.interrompe };
  const chave = p.id;
  conjurando.set(chave, eu);
  brilha(p, c.tempo + RASTRO);
  const tirar = comeco(p, id, c, () => conjurando.get(chave) === eu && !eu.cancelada);
  system.runTimeout(() => {
    conjurando.delete(chave);
    tirar();
    if (!p.isValid) return;
    if (eu.cancelada || !living(p)) {
      apaga(p);
      return falhou();
    }
    solta(p, id);
    soltar();
  }, c.tempo);
}

// ---------------- sustentada ----------------
export type Motivo = "vontade" | "mana" | "morte" | "dimensao" | "saida" | "item" | "forma" | "erro" | "troca";
export interface Sustentada {
  nome: string;
  /** mana por segundo; função quando o custo muda (ponte que cresce) */
  mana: number | ((p: Player) => number);
  cada?: number; // ticks entre passos (padrão 2)
  /** continua ao trocar o item da mão */
  itemLivre?: boolean;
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
  return { slot: p.selectedSlotIndex, mao: eq?.getEquipment(EquipmentSlot.Mainhand)?.typeId ?? "", outra: eq?.getEquipment(EquipmentSlot.Offhand)?.typeId ?? "" };
}
const porSegundo = (v: Viva) => (typeof v.def.mana === "function" ? v.def.mana(v.p) : v.def.mana);

export function sustenta(p: Player, id: string, def: Sustentada): boolean {
  encerraSustentada(p, "troca");
  vivas.set(p.id, { id, def, p, ...maos(p), dim: p.dimension.id, t: 0 });
  getRT(p).sustenta = id;
  brilha(p, Infinity);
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
    r.cd.set(v.id, now() + (v.def.recarga ?? 20));
  }
  try {
    v.def.aoTerminar?.(p, motivo);
  } catch (e) {
    log("fim de magia sustentada falhou", v.id, String(e));
  }
  if (motivo !== "saida" && p.isValid)
    try {
      p.onScreenDisplay.setActionBar(motivo === "mana" ? `§bSem mana: §7${v.def.nome} se desfez.` : `§7${v.def.nome} encerrada.`);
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
  const custo = (porSegundo(v) * cada) / 20;
  if (r.mp < custo) return encerraSustentada(p, "mana");
  r.mp -= custo;
  if (v.def.passo?.(p, v.t) === false) encerraSustentada(p, "vontade");
  v.t += cada;
}

let ligado = false;
export function startConjuracao() {
  if (ligado) return;
  ligado = true;
  startBrilho();
  let tique = 0;
  system.runInterval(() => {
    tique++;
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
    const c = conjurando.get(e.id);
    if (c) c.cancelada = "morte";
    encerraSustentada(e as Player, "morte");
  });
  world.afterEvents.playerDimensionChange.subscribe((ev) => void encerraSustentada(ev.player, "dimensao"));
  world.beforeEvents.playerLeave.subscribe((ev) => {
    const p = ev.player;
    // aqui não se pode mexer no mundo: o fim roda no tick seguinte
    system.run(() => {
      conjurando.delete(p.id);
      encerraSustentada(p, "saida");
    });
  });
  // só magias longas, que o jogador escolhe fazer exposto: no ritual curto não há como reagir, seria só castigo
  world.afterEvents.entityHurt.subscribe((ev) => {
    const c = conjurando.get(ev.hurtEntity.id);
    if (!c || !c.interrompe || c.cancelada) return;
    const max = ev.hurtEntity.getComponent("minecraft:health")?.effectiveMax ?? 20;
    if (ev.damage < max * 0.25) return;
    c.cancelada = "golpe";
    apaga(ev.hurtEntity as Player);
    try {
      (ev.hurtEntity as Player).onScreenDisplay.setActionBar("§cO golpe desfez a sua magia.");
    } catch {}
  });
}

export const conjuracaoTeste = { vivas, conjurando };
