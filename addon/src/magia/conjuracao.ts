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
import { COL, RGBA, add, basisFromYaw, fx, living, log, mul, now, sound, up } from "../core/util";

export const RITUAL = 9; // ticks do ritual padrão
export interface Conjuracao {
  tempo?: number;
  gesto?: string; // clipe do jogador (cast_forward, cast_raise, channel, slam...)
  cor?: RGBA;
  som?: string;
  tom?: number;
  /** círculo aos pés: só o ritual antigo usa */
  circulo?: boolean;
  /** um golpe de 25% da vida desfaz a conjuração */
  interrompe?: boolean;
}
const PADRAO: Required<Conjuracao> = { tempo: RITUAL, gesto: "channel", cor: COL.arcano, som: "mob.evocation_illager.prepare_attack", tom: 1.5, circulo: true, interrompe: false };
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
  return c ? { ...PADRAO, circulo: false, cor: CORES[id] ?? PADRAO.cor, ...c } : { ...PADRAO, cor: CORES[id] ?? PADRAO.cor };
}

// ---------------- ritual ----------------
function maoDe(p: Player) {
  const { fwd, right } = basisFromYaw(p.getRotation().y);
  const l = p.location;
  return { x: l.x + right.x * 0.25 + fwd.x * 0.55, y: l.y + 1.25, z: l.z + right.z * 0.25 + fwd.z * 0.55 };
}
function comeco(p: Player, c: Required<Conjuracao>, vivo: () => boolean) {
  const dim = p.dimension;
  const col = c.cor;
  anim(p, c.gesto);
  if (c.circulo) {
    fx(dim, "fendas:circle", up(p.location, 0.06), { color: col, radius: 3.2, life: 1.1 });
    fx(dim, "fendas:runes", up(p.location, 0.1), { color: col, radius: 1.3, count: 10 });
  }
  fx(dim, "fendas:spiral", p.location, { color: col, radius: 0.9, count: c.circulo ? 24 : 12, speed: 2.4 });
  fx(dim, "fendas:converge", maoDe(p), { color: col, radius: 1.7, life: c.tempo / 20, count: 70 });
  for (let k = 0; k < c.tempo; k += 2)
    system.runTimeout(() => {
      if (!p.isValid || !vivo()) return;
      const h = maoDe(p);
      const f = (k / c.tempo) * RITUAL;
      fx(p.dimension, "fendas:glow", h, { color: [col[0], col[1], col[2], 0.7], size: 0.4 + f * 0.09, life: 0.12 });
      fx(p.dimension, "fendas:glow", h, { color: [1, 1, 1, 0.8], size: 0.15 + f * 0.03, life: 0.1 });
      lightNear(p.dimension, h, Math.round(6 + f), 3);
    }, k);
  sound(dim, c.som, p.location, 0.5, c.tom);
}
function solta(p: Player, col: RGBA) {
  const dim = p.dimension;
  const dir = aimDir(p);
  const at = add(p.getHeadLocation(), add(mul(dir, 1.1), { x: 0, y: -0.25, z: 0 }));
  fx(dim, "fendas:sigil", at, { color: col, dir, radius: 1.5, life: 0.5 });
  fx(dim, "fendas:glow", at, { color: [1, 1, 1, 0.9], size: 1.2, life: 0.08 });
  fx(dim, "fendas:glow", at, { color: [col[0], col[1], col[2], 0.7], size: 2, life: 0.2 });
  fx(dim, "fendas:burst", at, { color: col, count: 16, speed: 4, size: 0.08 });
  flash(dim, at, 15, 4);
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
  comeco(p, c, () => conjurando.get(chave) === eu && !eu.cancelada);
  system.runTimeout(() => {
    conjurando.delete(chave);
    if (!p.isValid) return;
    if (eu.cancelada || !living(p)) return falhou();
    solta(p, c.cor);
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
  try {
    p.onScreenDisplay.setActionBar(`§b${def.nome} ativa §7(use de novo para encerrar)`);
  } catch {}
  return true;
}

export function encerraSustentada(p: Player, motivo: Motivo = "vontade"): boolean {
  const v = vivas.get(p.id);
  if (!v) return false;
  vivas.delete(p.id);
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
    try {
      (ev.hurtEntity as Player).onScreenDisplay.setActionBar("§cO golpe desfez a sua magia.");
    } catch {}
  });
}

export const conjuracaoTeste = { vivas, conjurando };
