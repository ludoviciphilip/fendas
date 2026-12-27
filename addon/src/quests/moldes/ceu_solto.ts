/**
 * Lição do observatório (molde DECIFRAR): estrelas soltas no ar piscam numa ordem; a magia emprestada as prende nessa
 * ordem e, voltando à primeira, fecha o desenho. Três rodadas, com três, quatro e cinco estrelas. Só partículas:
 * nada vai ao mundo, então não há o que limpar.
 */
import { Player, Vector3, system } from "@minecraft/server";
import { getRT, maxMp } from "../../combat/state";
import { getData } from "../../core/data";
import { RGBA, fxFor } from "../../core/util";
import { semDesenho } from "../../magia/constelacao";
import { Molde, Participante, Tentativa, diz, missaoDe, soma } from "../etapas";
import { P3, SEM_LUGAR, acertou, acha, lider, meio, mira, molde, ponto, quadro, toca, volta } from "./comum";

export const RODADAS: P3[][] = [
  [{ d: 7, w: -4, y: 1 }, { d: 8, w: 0, y: 4 }, { d: 7, w: 4, y: 1 }],
  [{ d: 7, w: -4, y: 1 }, { d: 8, w: -2, y: 4 }, { d: 8, w: 3, y: 3 }, { d: 7, w: 4, y: 0 }],
  [{ d: 7, w: -4, y: 0 }, { d: 9, w: 0, y: 5 }, { d: 7, w: 4, y: 0 }, { d: 8, w: -4, y: 3 }, { d: 8, w: 4, y: 3 }],
];
/** onde cada rodada começa na conta (uma por estrela e uma para fechar) */
export const INICIOS = RODADAS.reduce<number[]>((l, r) => [...l, l[l.length - 1] + r.length + 1], [0]);
export const rodadaDe = (n: number) => Math.max(0, INICIOS.findIndex((v) => v > n) - 1);
export const estrela = (t: Tentativa, r: number, i: number): Vector3 => meio(ponto(quadro(t), RODADAS[r][i]));

const SOLTA: RGBA = [0.75, 0.82, 1, 1];
const PRESA: RGBA = [1, 0.85, 0.45, 1];
const AVISO: RGBA = [1, 1, 1, 1];
const PISCA = 16;

const quem = (t: Tentativa) => [...t.gente.values()].map((q) => q.p).filter((p: Player) => p.isValid);
const ponto_ = (l: Player[], v: Vector3, cor: RGBA, size: number) => fxFor(l, "fendas:twinkle", v, { color: cor, size, life: 0.3, count: 1, radius: 0.04 });
function linha(l: Player[], a: Vector3, b: Vector3, cor: RGBA) {
  const n = Math.min(10, Math.round(Math.hypot(b.x - a.x, b.y - a.y, b.z - a.z) / 0.8));
  for (let k = 1; k < n; k++) fxFor(l, "fendas:mote", { x: a.x + ((b.x - a.x) * k) / n, y: a.y + ((b.y - a.y) * k) / n, z: a.z + ((b.z - a.z) * k) / n }, { color: cor, count: 1, speed: 0, size: 0.05, life: 0.3 });
}

/** a magia saiu: prende a estrela que se está olhando */
function prende(t: Tentativa, q: Participante) {
  const d = getData(q.p);
  // a lição não se perde por falta de mana
  getRT(q.p).mp = maxMp(d);
  if (t.n >= INICIOS[RODADAS.length] || system.currentTick < (t.m.pausa ?? 0)) return;
  const r = rodadaDe(t.n),
    presas = Math.floor(t.n) - INICIOS[r],
    ordem: number[] = t.m.ordem;
  if (t.m.r !== r || !ordem) return;
  let i = -1;
  // o cone vai abrindo: vale a mais próxima da mira
  for (const graus of [3, 5, 8]) {
    i = RODADAS[r].findIndex((_, n) => mira(q.p, estrela(t, r, n), 24, graus));
    if (i >= 0) break;
  }
  if (i < 0) return diz(t, "§7A magia passou entre as estrelas. Mire bem numa.", q);
  const fecha = presas === ordem.length;
  if (!fecha && ordem.slice(0, presas).includes(i)) return diz(t, "§7Essa já está presa.", q);
  if (i !== ordem[fecha ? 0 : presas]) {
    t.m.mostra = system.currentTick + 20;
    if (presas) return volta(t, fecha ? "§7O desenho se fecha onde começou. Uma estrela se solta." : "§7Fora de ordem: uma estrela se solta. Olhe de novo.");
    return diz(t, "§7Não é essa a primeira. Espere o céu piscar de novo.", q);
  }
  const onde = estrela(t, r, i);
  toca(t, "chime.amethyst_block", onde, 0.7 + presas * 0.2);
  acertou(t, onde, 0.8 + presas * 0.2);
  soma(t);
  t.m.mostra = system.currentTick + 120;
  if (fecha) {
    const l = quem(t);
    ordem.forEach((n, k) => linha(l, estrela(t, r, n), estrela(t, r, ordem[(k + 1) % ordem.length]), AVISO));
    toca(t, "beacon.power", onde, 1.5);
    t.m.pausa = system.currentTick + 40;
    if (r + 1 < RODADAS.length) diz(t, "§aFechou. Outras estrelas se soltam.");
  } else if (presas + 1 === ordem.length) diz(t, "§eTodas presas. Agora volte à primeira para fechar o desenho.");
}

export function ceuSolto(): Molde {
  return molde({
    id: "decifrar",
    texto: "As estrelas piscam numa ordem. Prenda-as com a magia nessa ordem e volte à primeira.",
    meta: INICIOS[RODADAS.length],
    monta(t) {
      // com a lição em curso o lançamento não cria desenho nenhum: só escolhe estrela
      semDesenho.f = (p) => missaoDe(p)?.missao.id === "constelacao";
      if (!acha(t, { chao: [{ d: 0, w: 0 }], ar: RODADAS.flat() })) return SEM_LUGAR;
    },
    usou: prende,
    passo(t, q, s) {
      if (!lider(t, q) || t.n >= INICIOS[RODADAS.length] || s.agora < (t.m.pausa ?? 0)) return;
      const r = rodadaDe(t.n);
      if (t.m.r !== r) {
        t.m.r = r;
        t.m.ordem = [...RODADAS[r].keys()].sort(() => Math.random() - 0.5);
        t.m.mostra = s.agora + 30;
      }
      const ordem: number[] = t.m.ordem,
        presas = Math.floor(t.n) - INICIOS[r],
        l = quem(t);
      // a ordem pisca uma estrela por vez, cada vez mais aguda, e se repete
      t.m.mostra ??= s.agora;
      const passada = Math.floor((s.agora - t.m.mostra) / PISCA);
      if (s.agora >= t.m.mostra && passada < ordem.length) {
        if (t.m.tocou !== `${t.m.mostra}:${passada}`) {
          t.m.tocou = `${t.m.mostra}:${passada}`;
          toca(t, "note.bell", estrela(t, r, ordem[passada]), 0.7 + passada * 0.22);
          if (!passada) diz(t, "§eO céu pisca. Repare na ordem.");
        }
        ponto_(l, estrela(t, r, ordem[passada]), AVISO, 0.7);
      } else if (passada >= ordem.length + 8) t.m.mostra = s.agora;
      RODADAS[r].forEach((_, i) => {
        const k = ordem.indexOf(i);
        ponto_(l, estrela(t, r, i), k < presas ? PRESA : SOLTA, k < presas ? 0.4 : 0.22);
      });
      for (let k = 1; k < presas && k < ordem.length; k++) linha(l, estrela(t, r, ordem[k - 1]), estrela(t, r, ordem[k]), PRESA);
    },
  });
}
