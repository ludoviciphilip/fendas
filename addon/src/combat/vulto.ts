/**
 * Vulto na esquiva (0.16.0, peça C): a esquiva e a investida deixam no ponto de partida a silhueta do jogador, na cor do
 * povo, que se desfaz em quadradinhos em 0,4 s. Só visual. Modelo, quadros e entidade: scripts/gen_vulto.py.
 */
import { Entity, Player, system, world } from "@minecraft/server";
import { getCameraMode } from "../core/camera";
import { getData } from "../core/data";
import { log } from "../core/util";
import { RACES } from "../races/defs";
import { formaDe } from "../races/formas";
import { aoEsquivar, aoInvestir, visualEsquiva } from "./combat";

/** `escondeNaFrente`: na câmera clássica (que pode ser 1ª pessoa) a esquiva para trás não deixa vulto na frente da tela */
export const VULTO = { ligado: true, escondeNaFrente: true };
/** a textura some aos 8 ticks; a entidade sai logo depois */
const VIDA = 9;
const MAXIMO = 2;
/** as alturas que a entidade sabe vestir, na ordem dos eventos fendas:v<povo>_<n> */
const TAMS = [0.88, 0.92, 0.94, 0.96, 1, 1.06];
const vivos = new Map<string, Entity[]>();
let avisou = false;

const povoDe = (p: Player) => (RACES.find((r) => r.id === getData(p).race)?.idx ?? -1) + 1;

/** a mesma faixa de altura do corpo do Fendas (art/corpo): o Feérico é menor */
function tamDe(p: Player): number {
  const corpo = Number(p.getProperty("fendas:corpo") ?? 0);
  if (corpo <= 0) return TAMS.indexOf(1);
  const faixa = getData(p).race === "feerico" ? [0.88, 0.92, 0.96] : [0.94, 1, 1.06];
  return Math.max(0, TAMS.indexOf(faixa[Math.floor((corpo - 1) / 6)] ?? 1));
}

/** quem não está à vista como gente não deixa silhueta de gente */
function escondido(p: Player): boolean {
  return !!formaDe(p) || !!p.getProperty("fendas:forma") || !!p.getEffect("invisibility") || p.hasTag("fendas_veu") || p.hasTag("fendas_manto")
    || String(p.getGameMode()).toLowerCase() === "spectator";
}

/** parado ou indo para trás (mais de 115° do olhar): o ponto de partida fica na frente de quem vê pelos olhos */
function ficaNaFrente(p: Player): boolean {
  if (getCameraMode(p) !== "vanilla") return false; // câmera de ação: sempre 3ª pessoa
  const m = p.inputInfo.getMovementVector();
  const l = Math.hypot(m.x, m.y);
  return l < 0.1 || m.y / l < -0.42;
}

function tira(e: Entity) {
  try {
    if (e.isValid) e.remove();
  } catch {} // chunk descarregado: o timer da entidade cuida
}

export function deixaVulto(p: Player): Entity | undefined {
  if (!VULTO.ligado) return undefined;
  try {
    if (escondido(p)) return undefined;
    const e = p.dimension.spawnEntity("fendas:vulto" as any, p.location, { initialRotation: p.getRotation().y, initialPersistence: false, spawnEvent: `fendas:v${povoDe(p)}_${tamDe(p)}` });
    const meus = (vivos.get(p.id) ?? []).filter((v) => v.isValid);
    meus.push(e);
    while (meus.length > MAXIMO) tira(meus.shift()!);
    vivos.set(p.id, meus);
    system.runTimeout(() => {
      tira(e);
      const resto = (vivos.get(p.id) ?? []).filter((v) => v !== e && v.isValid);
      if (resto.length) vivos.set(p.id, resto);
      else vivos.delete(p.id);
    }, VIDA);
    return e;
  } catch (x) {
    if (!avisou && !String(x).includes("nload")) log("vulto falhou", String(x));
    avisou = true;
    return undefined;
  }
}

aoEsquivar.push((p) => {
  if (VULTO.escondeNaFrente && ficaNaFrente(p)) return;
  if (deixaVulto(p)) visualEsquiva.vulto = true;
});
aoInvestir.push((p) => void deixaVulto(p)); // a investida vai para a frente: o vulto fica para trás
world.afterEvents.playerLeave.subscribe((ev) => void vivos.delete(ev.playerId));
