/**
 * O comum às três equipes das técnicas de tiro (0.16.13). Um uso = `comeca()`: passos agendados, efeitos que somem sozinhos
 * e um fim único, por qualquer caminho (fim, morte, saída, outra arma, guarda quebrada, forma, vassoura, esquiva, erro).
 * Nada aqui gasta munição nem mexe na carga da arma.
 */
import { comoTiro } from "../combat/origens";
import { Dimension, Entity, EquipmentSlot, Player, Vector3, system, world } from "@minecraft/server";
import { ABILITIES, potencia, rayReach } from "./abilities";
import { fere, ocupa } from "./golpe_util";
import { TECNICAS_TIRO, TecnicaTiro } from "../build/tecnicas_tiro";
import { ActName, playAct, sinalDoGesto } from "../combat/anim";
import { aoEsquivar, ehChefePostura, hurtHooks } from "../combat/combat";
import { bocaDe } from "../combat/distancia";
import { guardas } from "../combat/guarda_dados";
import { aimDir, lockTarget, pontoVisivel } from "../combat/lockon";
import { leveza } from "../combat/puxao";
import { podeMover } from "../combat/pvp";
import { getRT, maxSt, naVassoura } from "../combat/state";
import { POSTURA_TIRO_CHEFE, TIROS } from "../combat/tiro_dados";
import { getData } from "../core/data";
import { raioBloco } from "../core/raio";
import { somemJunto, add, enemiesNear, living, log, morador, mul, norm, now, sub } from "../core/util";
import { apaga } from "../core/vfx";
import { forte } from "../magia/estados";
import { formaDe } from "../races/formas";

export { forte };
export { sequencia } from "./cinzas4";
export { chao, depois, em, empurra, rumo } from "./golpe_util";
export { enemiesAlong, rayReach } from "./abilities";

// ------------------------------------------------------------------ registro
/** a habilidade entra com nome, custo e recarga da tabela; `cast` devolve false quando não saiu (não cobra) */
export function registra(id: string, desc: string, cast: (p: Player) => boolean) {
  const x = TECNICAS_TIRO[id];
  ABILITIES.set(id, { id, name: x.nome, desc, st: x.st, cd: x.cd, cast });
}

// ------------------------------------------------------------------ uso
export interface Opcoes {
  /** duração total em ticks */
  dura: number;
  /** ticks iniciais em que a esquiva cancela e devolve stamina e recarga */
  preparo?: number;
  /** depois do preparo a esquiva também encerra (sem devolver) */
  esquivaEncerra?: boolean;
}
export interface Uso {
  readonly p: Player;
  readonly tec: TecnicaTiro;
  /** dano total em um alvo, já escalado pela arma */
  readonly dano: number;
  /** ticks desde o começo */
  k: number;
  vivo(): boolean;
  /** roda uma vez no tick `em` (1 ou mais); interrompido antes, não roda */
  passo(em: number, f: () => void): void;
  /** roda a cada tick enquanto durar */
  sempre(f: (k: number) => void): void;
  /** entidade ou efeito que some junto com o uso, por qualquer fim */
  efeito<T extends Entity | undefined>(e: T): T;
  /** para camada, câmera, permissão de movimento e o que mais precisar ser desfeito */
  aoFim(f: (motivo: string) => void): void;
  /** clipe do corpo (3ª pessoa) e sinal para o attachable (1ª); sem nome, `tt_<arma>` */
  gesto(clipe?: ActName): void;
  encerra(motivo?: string): void;
}
interface Interno extends Uso {
  opcoes: Opcoes;
  run: number;
  vaga: number;
  dim: string;
  passos: { em: number; f: () => void }[];
  cada: ((k: number) => void)[];
  efeitos: Entity[];
  fins: ((motivo: string) => void)[];
  acabou: boolean;
}
const usos = new Map<string, Interno>();
/** para os testes: "<id>:<motivo>" de cada uso encerrado */
export const tecTeste = { fins: [] as string[] };
export const emUso = (p: Player): Uso | undefined => usos.get(p.id);

const naMao = (p: Player) => p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId;
export const clipeDaArma = (arma: string) => `tt_${arma.replace("fendas:", "")}` as ActName;

export function comeca(p: Player, id: string, opcoes: Opcoes): Uso | undefined {
  const tec = TECNICAS_TIRO[id];
  if (!tec || usos.has(p.id) || naMao(p) !== tec.arma) return undefined;
  const u: Interno = {
    p, tec, opcoes, k: 0, run: 0, vaga: p.selectedSlotIndex, dim: p.dimension.id, passos: [], cada: [], efeitos: [], fins: [], acabou: false,
    dano: tec.base * potencia(),
    vivo: () => !u.acabou,
    passo: (em, f) => void u.passos.push({ em: Math.max(1, Math.round(em)), f }),
    sempre: (f) => void u.cada.push(f),
    efeito: (e) => {
      if (e) {
        if (u.acabou) tira(e);
        else u.efeitos.push(e);
      }
      return e;
    },
    aoFim: (f) => void u.fins.push(f),
    gesto: (clipe = clipeDaArma(tec.arma)) => {
      playAct(p, clipe);
      sinalDoGesto(p, clipe);
    },
    encerra: (motivo = "fim") => {
      if (usos.get(p.id) === u) encerra(p.id, motivo);
    },
  };
  usos.set(p.id, u);
  ocupa(p, opcoes.dura);
  u.run = system.runInterval(() => anda(u), 1);
  return u;
}

/** apaga() devolve a vaga do efeito no limite; remove() cobre o que não veio de vfx() */
function tira(e: Entity) {
  try {
    apaga(e);
    if (e.isValid) e.remove();
  } catch {}
}

function motivoDeLargar(u: Interno): string {
  const p = u.p;
  if (!p.isValid) return "saiu";
  if ((p.getComponent("minecraft:health")?.currentValue ?? 0) <= 0) return "morreu";
  if (p.dimension.id !== u.dim) return "dimensao";
  if (p.selectedSlotIndex !== u.vaga || naMao(p) !== u.tec.arma) return "trocou";
  // jogador não tem barra de postura: a quebra dele é a do escudo
  if ((guardas.get(p.id)?.quebradoAte ?? 0) > now()) return "postura";
  if (naVassoura(p)) return "vassoura";
  if (formaDe(p)?.def.semTecnicas) return "forma";
  return "";
}

function anda(u: Interno) {
  try {
    const motivo = motivoDeLargar(u);
    if (motivo) return encerra(u.p.id, motivo);
    u.k++;
    for (const x of [...u.passos])
      if (x.em === u.k && !u.acabou) x.f();
    for (const f of u.cada) if (!u.acabou) f(u.k);
    if (u.k >= u.opcoes.dura) u.encerra("fim");
  } catch (e) {
    log("técnica de tiro falhou", u.tec.id, String(e));
    u.encerra("erro");
  }
}

export function encerra(id: string, motivo: string) {
  const u = usos.get(id);
  if (!u) return;
  usos.delete(id);
  u.acabou = true;
  system.clearRun(u.run);
  for (const e of u.efeitos) tira(e);
  for (const f of u.fins) {
    try {
      f(motivo);
    } catch (e) {
      log("fim de técnica falhou", u.tec.id, String(e));
    }
  }
  const p = u.p;
  if (p.isValid) {
    sinalDoGesto(p);
    if (motivo !== "fim") {
      try {
        p.runCommand(`playanimation @s animation.fendas.clear none 0.1 "query.any_animation_finished" fendas_act`);
      } catch {}
      getRT(p).livreEm = now() + 4;
    }
  }
  tecTeste.fins.push(`${u.tec.id}:${motivo}`);
  if (tecTeste.fins.length > 100) tecTeste.fins.shift();
}

aoEsquivar.push((p) => {
  const u = usos.get(p.id);
  if (!u) return;
  if (u.k < (u.opcoes.preparo ?? 0)) {
    // cancelar o preparo sai de graça, como nas outras
    const r = getRT(p);
    r.st = Math.min(maxSt(getData(p)), r.st + u.tec.st);
    if (!r.folegoEm) r.exhaustedUntil = 0;
    r.cd.delete(u.tec.id);
    encerra(p.id, "esquiva");
  } else if (u.opcoes.esquivaEncerra) encerra(p.id, "esquiva");
});
world.afterEvents.entityDie.subscribe((ev) => void (ev.deadEntity.typeId === "minecraft:player" && encerra(ev.deadEntity.id, "morreu")));
world.afterEvents.playerLeave.subscribe((ev) => encerra(ev.playerId, "saiu"));
world.afterEvents.playerDimensionChange.subscribe((ev) => encerra(ev.player.id, "dimensao"));

// ------------------------------------------------------------------ mira
export const olho = (p: Player) => p.getHeadLocation();
/** ponta da arma, onde o efeito nasce: boca do cano, ou a flecha encaixada no arco. Chamar a cada tick para acompanhar */
export function ponta(p: Player, dir: Vector3 = aimDir(p)): Vector3 {
  const o = p.getHeadLocation();
  return TIROS[naMao(p) ?? ""]?.puxa ? add(o, add(mul(dir, 0.9), { x: 0, y: -0.1, z: 0 })) : bocaDe(o, dir);
}
/** alvo travado; sem trava, a mira (parede encurta). `dir` sai do olho e é unitária */
export function mira(p: Player, alcance: number): { dir: Vector3; ponto: Vector3; alvo?: Entity } {
  const o = p.getHeadLocation();
  const alvo = lockTarget(p);
  if (alvo && living(alvo)) {
    const ponto = pontoVisivel(p.dimension, o, alvo);
    return { dir: norm(sub(ponto, o)), ponto, alvo };
  }
  const dir = aimDir(p);
  return { dir, ponto: add(o, mul(dir, rayReach(p, o, dir, alcance))) };
}
/** sem parede entre os dois pontos */
export function visivel(dim: Dimension, de: Vector3, ate: Vector3): boolean {
  const v = sub(ate, de);
  const l = Math.hypot(v.x, v.y, v.z);
  return l < 0.1 || !raioBloco(dim, de, norm(v), l, { includePassableBlocks: false });
}

// ------------------------------------------------------------------ alvos
/** quem a técnica pode ferir em volta: sem aliado, familiar e morador */
export const inimigos = (p: Player, c: Vector3, r: number): Entity[] => enemiesNear(p.dimension, c, r, p).filter((e) => !morador(e));
/** chefe ou mini-chefe: não é pregado, arrastado, lançado nem interrompido */
export const chefe = (e: Entity) => leveza(e) < 1 || ehChefePostura(e);
export const arrastavel = (e: Entity) => !chefe(e) && podeMover(e);
export const posturaTiro = (e: Entity, q: number) => q * (chefe(e) ? POSTURA_TIRO_CHEFE : 1);
/** dano e postura (metade em chefe); vários acertos no mesmo alvo vão por sequencia() */
export const ferir = (p: Player, e: Entity, dano: number, postura: number) => living(e) && !morador(e) && comoTiro(1, () => fere(p, e, dano, posturaTiro(e, postura)));

// ------------------------------------------------------------------ queda
const semDano = somemJunto(new Map<string, number>());
export const semQueda = (e: Entity, ticks: number) => void semDano.set(e.id, now() + ticks);
hurtHooks.push((ev) => {
  if (ev.damageSource.cause === "fall" && now() < (semDano.get(ev.hurtEntity.id) ?? 0)) ev.cancel = true;
});
