/**
 * Origens físicas (0.16.14): os números das cinco e o estado curto de cada regra. Quem aplica é combat.ts (dano, custo,
 * postura) e, para defesa, guarda.ts e as técnicas que aparam. Só importa core/, para não fechar ciclo.
 */
import { Entity, Player, system } from "@minecraft/server";
import { getData } from "../core/data";
import { COL, basisFromYaw, fx, log, now, sound, up } from "../core/util";
import { TETO_BONUS } from "./tiro_dados";

/** tempos em ticks (20 = 1 s) */
export const ORIGENS = {
  guerreiro: { reducao: 0.1, pesado: 0.8, revide: { dura: 80, custo: 0.5, postura: 1.3 } },
  paladino: { aura: 0.08, auraDefesa: 0.16, dura: 60, raio: 6, mortosVivos: 1.5 },
  arqueiro: { esquiva: 0.8, de: 10, ate: 20, min: 0.1, max: 0.25 },
  assassino: { costas: 2.2, esquiva: 1.5, sombra: 60, alcanceTecnica: 6 },
  monge: { socoBase: 6, luvas: 1.15, esquivaCada: 80 },
};

const depois = (p: Player, f: () => void) =>
  system.run(() => {
    try {
      if (p.isValid) f();
    } catch (x) {
      log("origem: sinal falhou", String(x));
    }
  });

// ------------------------------------------------------------------ Guerreiro e Paladino: defender
const revide = new Map<string, number>();
const escudoAlto = new Map<string, number>();

/** um golpe acabou de ser defendido ou aparado (chamada de dentro do evento de dano) */
export function aoDefender(p: Player, comEscudo: boolean) {
  const cls = getData(p).cls;
  if (cls === "guerreiro") {
    revide.set(p.id, now() + ORIGENS.guerreiro.revide.dura); // um só: defender de novo só renova o tempo
    depois(p, () => {
      const { fwd, right } = basisFromYaw(p.getRotation().y);
      const l = p.location;
      // brilho discreto na altura da arma, fora do meio da tela; sem clarão
      fx(p.dimension, "fendas:mote", { x: l.x + fwd.x * 0.5 + right.x * 0.4, y: l.y + 1, z: l.z + fwd.z * 0.5 + right.z * 0.4 }, { color: COL.sagrado, count: 4, radius: 0.15, size: 0.06, speed: 0.3, life: 0.5 });
      system.runTimeout(() => p.isValid && sound(p.dimension, "block.amethyst_block.chime", p.location, 0.7, 1.8), 3);
    });
  }
  if (comEscudo && cls === "paladino") {
    escudoAlto.set(p.id, now() + ORIGENS.paladino.dura);
    depois(p, () => {
      fx(p.dimension, "fendas:ring", up(p.location, 0.15), { color: COL.sagrado, radius: 1.4, count: 16 });
      sound(p.dimension, "block.amethyst_block.chime", p.location, 0.6, 1.1);
    });
  }
}
export const revidePronto = (p: Player) => getData(p).cls === "guerreiro" && now() < (revide.get(p.id) ?? 0);
export const gastaRevide = (p: Player) => void revide.delete(p.id);
/** quanto este paladino protege `quem` agora; o reforço da defesa vale para os outros, não para ele */
export const auraDe = (paladino: Player, quem: Player) =>
  paladino.id !== quem.id && now() < (escudoAlto.get(paladino.id) ?? 0) ? ORIGENS.paladino.auraDefesa : ORIGENS.paladino.aura;

// ------------------------------------------------------------------ Arqueiro: distância
/** o fator de distância não passa o teto dos bônus de tiro, contado o que o tiro já tinha */
export const comTeto = (fator: number, ja: number) => Math.max(1, Math.min(fator, TETO_BONUS / ja));
export function fatorDistancia(d: number): number {
  const a = ORIGENS.arqueiro;
  if (d < a.de) return 1;
  return 1 + a.min + (a.max - a.min) * Math.min(1, (d - a.de) / (a.ate - a.de));
}
/** `bonus`: o que o tiro já ganhou (cabeça); `aplicado`: o fator de distância que entrou no golpe em curso */
export const tiroEmCurso = { n: 0, bonus: 1, aplicado: 1 };
/** o dano aplicado dentro de `f` é de tiro (bala ou técnica de arco/arma de fogo), mesmo com elemento */
export function comoTiro<T>(bonus: number, f: () => T): T {
  const antes = tiroEmCurso.bonus;
  tiroEmCurso.n++;
  tiroEmCurso.bonus = bonus;
  try {
    return f();
  } finally {
    tiroEmCurso.n--;
    tiroEmCurso.bonus = antes;
  }
}

// ------------------------------------------------------------------ Assassino: sombra
const sombra = new Map<string, number>();
const sombraEm = new Map<string, number>();
/** dentro de `f` o dano é de técnica com arma, mesmo com elemento */
export const golpeDeTecnica = { n: 0 };
export function comoGolpe<T>(f: () => T): T {
  golpeDeTecnica.n++;
  try {
    return f();
  } finally {
    golpeDeTecnica.n--;
  }
}
/** Passo Sombrio ou esquiva perfeita: o próximo golpe de perto conta como pelas costas */
export function armaSombra(p: Player) {
  if (getData(p).cls === "assassino") sombra.set(p.id, now() + ORIGENS.assassino.sombra);
}
export const sombraPronta = (p: Player) => getData(p).cls === "assassino" && now() < (sombra.get(p.id) ?? 0);
export function gastaSombra(p: Player, alvo: Entity) {
  sombra.delete(p.id);
  if (sombraEm.size > 100) sombraEm.clear();
  sombraEm.set(alvo.id, now());
}
/** o golpe deste tick neste alvo saiu pela sombra (números de dano) */
export const foiSombra = (alvo: Entity) => sombraEm.get(alvo.id) === now();

// ------------------------------------------------------------------ Monge
/** o que pede mãos vazias vale com luvas para o Monge */
export const punhosValem = (cls: string, arma: string) => arma === "fists" || (cls === "monge" && arma === "gauntlet");

/** testes */
export const origensTeste = { revide, escudoAlto, sombra };
