/**
 * PvP: quem pode ferir quem, a preferência de cada jogador e os limites de dano e de controle entre jogadores.
 * Só importa core/util: o que vem de outros módulos (criação, névoa, expedição) entra por `pvpGanchos`, preenchido no main.ts.
 */
import { Entity, GameMode, Player, system, world } from "@minecraft/server";
import { alvoJogador, isTarget, living, msg, now } from "../core/util";

export const PVP = {
  /** fração do dano do mod que passa de um jogador para outro */
  fator: 0.5,
  /** teto por golpe do mod, em fração da vida máxima de quem leva */
  teto: 0.45,
  /** ticks depois de ferir ou ser ferido por jogador em que não dá para desligar */
  combate: 300,
  /** duração máxima de um controle (prender, atordoar, puxar) em jogador */
  controle: 20,
  /** depois do controle, o mesmo efeito não pega de novo por isto */
  imune: 120,
  /** golpe do vencedor de um duelo de feixes, antes do fator */
  dueloDano: 16,
};
/** jogadores na luta de um chefe (névoa fechada) não se ferem */
export const PAUSA_ARENA = true;
/** nem dentro da mesma expedição */
export const PAUSA_EXPEDICAO = true;

const CHAVE = "fendas:pvp";
export const pvpGanchos = {
  /** valor para quem nunca escolheu */
  padrao: (_p: Player): boolean => true,
  criando: (_p: Player): boolean => false,
  arena: (_p: Player): boolean => false,
  mesmaExpedicao: (_a: Player, _b: Player): boolean => false,
};

export function pvpLigado(p: Player): boolean {
  const v = p.getDynamicProperty(CHAVE);
  return typeof v === "boolean" ? v : pvpGanchos.padrao(p);
}

const joga = (p: Player) => {
  const m = p.getGameMode();
  return m === GameMode.Survival || m === GameMode.Adventure;
};
export const emPausa = (a: Player, b: Player) =>
  (PAUSA_ARENA && (pvpGanchos.arena(a) || pvpGanchos.arena(b))) || (PAUSA_EXPEDICAO && pvpGanchos.mesmaExpedicao(a, b));

/** `dono` é quem lança. Alvo que não é jogador segue a regra de sempre (isTarget). Só lê: pode ser chamada em beforeEvents. */
export function podeFerir(dono: Entity | undefined, alvo: Entity): boolean {
  return regra(dono, alvo, false);
}
/**
 * A mesma regra para dentro de beforeEvents.entityHurt. Ali a vida do alvo já vem com o dano bruto descontado: um golpe grande o fazia
 * parecer morto e era recusado inteiro, e ninguém conseguia matar ninguém.
 */
export const podeFerirNoGolpe = (dono: Entity | undefined, alvo: Entity) => regra(dono, alvo, true);
function regra(dono: Entity | undefined, alvo: Entity, noGolpe: boolean): boolean {
  try {
    if (alvo.typeId !== "minecraft:player") return isTarget(alvo, dono);
    if (!dono?.isValid || dono.typeId !== "minecraft:player" || dono.id === alvo.id) return false;
    const a = dono as Player, b = alvo as Player;
    return (
      pvpLigado(a) && pvpLigado(b) && living(a) && (noGolpe || living(b)) && joga(a) && joga(b) && a.dimension.id === b.dimension.id &&
      !pvpGanchos.criando(a) && !pvpGanchos.criando(b) && !emPausa(a, b)
    );
  } catch {
    return false; // saiu do mundo no meio da conta
  }
}
alvoJogador.f = podeFerir;

// ---------------- combate entre jogadores ----------------
const brigou = new Map<string, number>();
/** um golpe entre jogadores passou: os dois ficam em combate */
export function entraEmCombate(a: Entity, b: Entity) {
  brigou.set(a.id, now());
  brigou.set(b.id, now());
}
/** ticks que faltam para poder desligar */
export const faltaParaDesligar = (p: Player) => Math.max(0, (brigou.get(p.id) ?? -PVP.combate) + PVP.combate - now());

/** sem `quer`, alterna. Devolve se o PvP ficou ligado. Escreve no mundo: fora de beforeEvents. */
export function definePvp(p: Player, quer?: boolean): boolean {
  const era = pvpLigado(p);
  const liga = quer ?? !era;
  if (!liga && era) {
    const falta = faltaParaDesligar(p);
    if (falta > 0) {
      msg(p, `§cVocê está em combate com outro jogador. Espere §f${Math.ceil(falta / 20)} s§c para desligar o PvP.`);
      return true;
    }
  }
  p.setDynamicProperty(CHAVE, liga);
  msg(p, liga ? "§cPvP ligado.§7 Magias, técnicas e golpes podem ferir você e outros jogadores com o PvP ligado." : "§aPvP desligado.§7 Nenhum jogador fere você, e você não fere nenhum.");
  return liga;
}

// ---------------- controle em jogador ----------------
const travas = new Map<string, { ate: number; livre: number }>();
/** abre uma janela curta de controle; fora dela e ainda imune, devolve 0. Devolve os ticks que restam */
function janela(e: Entity, tipo: string): number {
  const k = `${e.id}|${tipo}`, t = now();
  let x = travas.get(k);
  if (!x || t >= x.livre) travas.set(k, (x = { ate: t + PVP.controle, livre: t + PVP.controle + PVP.imune }));
  return Math.max(0, x.ate - t);
}
/** puxar, arrastar, levar pelo ar: em jogador, no máximo um segundo e depois imunidade */
export const podeMover = (e: Entity): boolean => e.typeId !== "minecraft:player" || janela(e, "puxao") > 0;
/**
 * Efeito ruim de um jogador em alguém. Em criatura é o addEffect de sempre; em jogador, o que prende, desarma ou cega
 * dura no máximo um segundo e não se repete logo; lentidão leve passa, curta.
 */
export function efeitoHostil(e: Entity, id: string, ticks: number, o: { amplifier?: number; showParticles?: boolean } = {}) {
  if (e.typeId === "minecraft:player") {
    const controla = id === "blindness" || id === "levitation" || (o.amplifier ?? 0) >= 3;
    ticks = Math.min(Math.floor(ticks), controla ? janela(e, id) : 100);
    if (ticks < 1) return;
  }
  e.addEffect(id, ticks, o);
}

export const pvpTeste = { brigou, travas };

world.afterEvents.worldLoad.subscribe(
  () =>
    void system.runInterval(() => {
      const t = now();
      for (const [k, x] of travas) if (t >= x.livre) travas.delete(k);
    }, 200),
);
