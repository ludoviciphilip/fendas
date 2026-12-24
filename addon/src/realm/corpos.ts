/** Corpo do Fendas (0.14): "criar no Fendas" troca a skin por um corpo nosso; "usar a minha skin" não muda nada. Só visual.
 *  Desenho em scripts/gen_corpos.py (art/corpo/). Os índices das opções ficam salvos no jogador. */
import { Player, system } from "@minecraft/server";
import { CorpoFendas, getData, markDirty } from "../core/data";
import { log } from "../core/util";
import { POVOS_CORPO, PORTES, ALTURAS } from "./corpos_dados";

/** povo tem corpo próprio? (hoje os seis). No Forjado, o tipo "m"/"f" é só a silhueta: robusto ou esbelto */
export const temCorpo = (povo: string): boolean => povo in POVOS_CORPO;

export const CORPO_PADRAO: CorpoFendas = { porte: 1, altura: 1, pele: 1, rosto: 0, olhos: 0, tatuagem: 0 };

const dentro = (v: number, n: number) => (Number.isInteger(v) && v >= 0 && v < n ? v : 0);

/** valores das três propriedades do jogador; tudo zero = a skin da pessoa */
export function codigoCorpo(povo: string, tipo: "m" | "f", c: CorpoFendas | undefined): { corpo: number; pele: number; face: number } {
  const P = POVOS_CORPO[povo];
  if (!c || !P) return { corpo: 0, pele: 0, face: 0 };
  const corpo = 1 + (tipo === "f" ? PORTES.length : 0) + dentro(c.porte, PORTES.length) + 2 * PORTES.length * dentro(c.altura, ALTURAS.length);
  const pele = (P.n - 1) * 8 + dentro(c.pele, P.peles.length);
  const face = dentro(c.rosto, P.rostos.length) + 8 * dentro(c.olhos, P.olhos.length) + 64 * dentro(c.tatuagem, P.tatuagens.length);
  return { corpo, pele, face };
}

/** a arma na mão fica presa ao corpo de antes (parada enquanto o braço golpeia): passa um instante por outro espaço da barra */
export function reempunha(p: Player) {
  if (!p.isValid) return;
  const era = p.selectedSlotIndex, mira = p.getDynamicProperty("fendas:slotMira");
  const inv = p.getComponent("minecraft:inventory")?.container;
  const atual = inv?.getItem(era)?.typeId;
  if (!inv || !atual) return;
  const outro = [1, 2, 3, 4, 5, 6, 7, 8].map((i) => (era + i) % 9).find((i) => i + 1 !== mira && inv.getItem(i)?.typeId !== atual);
  if (outro === undefined) return;
  p.selectedSlotIndex = outro;
  system.runTimeout(() => {
    if (p.isValid && p.selectedSlotIndex === outro) p.selectedSlotIndex = era;
  }, 3);
}

let temProp = true;
/** põe no personagem o que está salvo. Chamar ao entrar e depois de mudar povo, corpo ou opção; repetir não custa */
export function aplicaCorpo(p: Player) {
  if (!temProp) return;
  const d = getData(p);
  const v = codigoCorpo(d.race, d.corpo ?? "m", d.corpoFendas);
  const trocou = p.getProperty("fendas:corpo") !== v.corpo;
  try {
    for (const k of ["pele", "face", "corpo"] as const) if (p.getProperty(`fendas:${k}`) !== v[k]) p.setProperty(`fendas:${k}`, v[k]);
  } catch (e) {
    temProp = false;
    log("corpos: propriedade ausente", String(e));
  }
  if (trocou && temProp) system.runTimeout(() => reempunha(p), 4);
}

/** escolhe no criador: só o que vier muda. "skin" volta à skin da pessoa (e esquece as opções do corpo) */
export function escolheCorpo(p: Player, op: "skin" | (Partial<CorpoFendas> & { tipo?: "m" | "f" })) {
  const d = getData(p);
  if (op === "skin") d.corpoFendas = undefined;
  else {
    const { tipo, ...resto } = op;
    // o tipo é o mesmo campo que já decide o corte das armaduras
    if (tipo) d.corpo = tipo;
    d.corpoFendas = { ...CORPO_PADRAO, ...d.corpoFendas, ...resto };
  }
  markDirty(p);
  aplicaCorpo(p);
}
