/**
 * Molde COLHER: achar entre os parecidos a peça que a moradora pede, levá-la ao caldeirão e preparar. Quem pega a errada
 * não perde nada além de um passo. A escolha se faz abaixando junto da peça ou soltando a magia emprestada junto dela.
 */
import { Molde, Participante, Tentativa, diz, soma } from "../etapas";
import { P3, SEM_LUGAR, acertou, acha, bloco, brilho, lider, meio, molde, plano, poe, ponto, quadro, tira, toca, volta } from "./comum";

export interface Opcao {
  bloco: string;
  /** debaixo de uma laje: nunca viu sol */
  coberta?: boolean;
}
export interface Colher {
  texto: string;
  como: "abaixar" | "lancar";
  /** onde ficam as três peças e o caldeirão */
  lugares: P3[];
  caldeirao: P3;
  /** a primeira opção de cada rodada é a certa; a posição é sorteada */
  rodadas: { pede: string; opcoes: Opcao[] }[];
}

const LAJE = "minecraft:cobblestone_slab";

function arruma(t: Tentativa, k: Colher) {
  const c = quadro(t),
    r = k.rodadas[Math.floor(t.n)];
  recolhe(t, k);
  const ordem = [...r.opcoes.keys()].sort(() => Math.random() - 0.5);
  ordem.forEach((o, i) => {
    const p = k.lugares[i];
    poe(t, [ponto(c, p)], r.opcoes[o].bloco);
    if (r.opcoes[o].coberta) poe(t, [ponto(c, { ...p, y: 2 })], LAJE);
  });
  t.m.certa = ordem.indexOf(0);
  t.m.leva = false;
  t.m.rodada = Math.floor(t.n);
  diz(t, `§e${r.pede}`);
}
function recolhe(t: Tentativa, k: Colher) {
  for (const p of k.lugares) for (const y of [0, 2]) tira(t, ponto(quadro(t), { ...p, y }));
}

function escolhe(t: Tentativa, q: Participante, k: Colher): void {
  const c = quadro(t);
  if (t.m.leva) {
    if (plano(q.p.location, meio(ponto(c, k.caldeirao))) > 2.2) return diz(t, "§7Leve ao caldeirão.", q);
    acertou(t, ponto(c, k.caldeirao));
    soma(t);
    return;
  }
  const i = k.lugares.findIndex((p) => plano(q.p.location, meio(ponto(c, p))) <= 1.8);
  if (i < 0) return;
  if (i !== t.m.certa) {
    volta(t, "§7Essa não serve. Olhe de novo: elas mudaram de lugar.");
    t.m.rodada = -1;
    return;
  }
  recolhe(t, k);
  t.m.leva = true;
  toca(t, "random.pop", q.p.location);
  diz(t, k.como === "abaixar" ? "§aÉ essa. Agora leve ao caldeirão e abaixe lá." : "§aÉ essa. Agora leve ao caldeirão e solte a magia lá.");
}

export function colher(k: Colher): Molde {
  return molde({
    id: "colher",
    texto: k.texto,
    meta: k.rodadas.length,
    monta(t) {
      if (!acha(t, { chao: [{ d: 0, w: 0 }, ...k.lugares, k.caldeirao], ar: k.lugares.map((p) => ({ ...p, y: 2 })) })) return SEM_LUGAR;
      // um caldeirão de verdade no lugar certo serve como está
      const cal = ponto(quadro(t), k.caldeirao);
      if (bloco(t.dim, cal)?.typeId !== "minecraft:cauldron" && !poe(t, [cal], "minecraft:cauldron")) return SEM_LUGAR;
    },
    usou(t, q) {
      if (k.como === "lancar" && t.n < k.rodadas.length) escolhe(t, q, k);
    },
    passo(t, q, s) {
      if (t.n >= k.rodadas.length) return;
      if (lider(t, q)) {
        if (t.m.rodada !== Math.floor(t.n)) arruma(t, k);
        brilho(t, { ...meio(ponto(quadro(t), k.caldeirao)), y: quadro(t).base.y + 1.2 });
      }
      const abaixou = s.agachado && !q.m.abaixado;
      q.m.abaixado = s.agachado;
      if (k.como === "abaixar" && abaixou) escolhe(t, q, k);
    },
  });
}
