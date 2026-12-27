/**
 * Molde IMITAR: o mestre mostra uma sequência de gestos e a pessoa repete, na ordem, sem deixar esfriar. Errou, ele mostra
 * de novo. Só pede o que o controle faz: abaixar, saltar, golpear (de um lado, no ar ou em série) e olhar.
 */
import { system } from "@minecraft/server";
import { weaponOk } from "../../build/memory";
import { mainhand, weaponKind } from "../../build/scaling";
import { RACE_BY_ID } from "../../races/defs";
import { Molde, Participante, Sinais, Tentativa, diz, soma } from "../etapas";
import { SEM_LUGAR, acertou, acha, area, boneco, golpes, lider, meio, molde, ponto, quadro, relativo, toca } from "./comum";

export type Gesto = "abaixar" | "saltar" | "ceu" | "chao" | "golpe" | "golpe_ar" | "golpe_esquerda" | "golpe_direita" | "golpe_atras" | "dois_golpes" | "tres_golpes" | "tiro" | "lancar";

const FALA: Record<Gesto, string> = {
  abaixar: "Abaixe e segure um instante",
  saltar: "Salte",
  ceu: "Olhe o céu",
  chao: "Olhe o chão",
  golpe: "Um golpe",
  golpe_ar: "Golpe no alto do salto",
  golpe_esquerda: "Golpe pela esquerda",
  golpe_direita: "Golpe pela direita",
  golpe_atras: "Golpe por trás",
  dois_golpes: "Dois golpes, e pare",
  tres_golpes: "Três golpes, e pare",
  tiro: "Acerte um disparo",
  lancar: "Solte a magia",
};

export interface Imitar {
  texto: string;
  mestre: string;
  /** uma sequência por rodada */
  rodadas: Gesto[][];
  /** os golpes só valem de mãos vazias */
  maoVazia?: boolean;
  /** um povo (índice da aparência): alguém de verdade mostra o movimento ao lado do boneco */
  guia?: { raca: number; nome: string };
  /** por rodada: o movimento que o guia faz (clipe do projeto) e o que ele diz */
  clipes?: string[];
  falas?: string[];
  /** os golpes só valem com este tipo de arma na mão (como em SKILLS.weapon) */
  arma?: string;
}

/** quanto dura a demonstração de cada gesto, e o silêncio que encerra a tentativa de repetir */
export const MOSTRA = 30;
export const ESFRIA = 200;
/** depois de tocar o chão, o golpe ainda vale como "no alto" por este tempo */
const FOLGA_DO_SALTO = 10;
const M = { d: 4, w: 0 };
const golpe = (g: Gesto) => g.includes("golpe");

function mostra(t: Tentativa, seq: Gesto[]) {
  t.m.demo = { seq, i: -1, em: system.currentTick };
  for (const q of t.gente.values()) q.m.i = 0;
}
function errou(t: Tentativa, q: Participante, seq: Gesto[], por: string) {
  diz(t, `§7${por} Veja de novo.`, q);
  toca(t, "note.bass", q.p.location, 0.6, 0.6);
  mostra(t, seq);
}

/** o que a pessoa acabou de fazer (cada gesto conta uma vez, ao começar) */
function feitos(t: Tentativa, q: Participante, s: Sinais, k: Imitar, quer?: Gesto): Gesto[] {
  const out: Gesto[] = [];
  const v = q.p.getViewDirection();
  const agora = { abaixar: s.agachado, saltar: !s.noChao && !s.naAgua, ceu: v.y > 0.65, chao: v.y < -0.65 };
  if (agora.saltar) q.m.voo = s.agora;
  const antes = q.m.antes ?? agora;
  for (const g of Object.keys(agora) as (keyof typeof agora)[]) if (agora[g] && !antes[g]) out.push(g);
  q.m.antes = agora;
  for (const h of golpes(t, q)) {
    if (!h.fisico && !(k.arma && h.tiro)) continue;
    if (k.arma && !weaponOk(k.arma, weaponKind(mainhand(q.p)))) {
      diz(t, "§7Com a arma certa na mão.", q);
      continue;
    }
    if (h.tiro) {
      out.push("tiro");
      continue;
    }
    if (k.maoVazia && s.mao) {
      diz(t, "§7De mãos vazias.", q);
      continue;
    }
    const r = relativo(quadro(t), s.pos);
    // o alto só importa quando é o que se pede; nos outros golpes vale o lado, mesmo pulando
    const alto = quer === "golpe_ar" && (h.noAr || s.agora - (q.m.voo ?? -Infinity) <= FOLGA_DO_SALTO);
    out.push(alto ? "golpe_ar" : r.d > M.d + 0.8 ? "golpe_atras" : r.w > 1 ? "golpe_direita" : r.w < -1 ? "golpe_esquerda" : "golpe");
  }
  if (q.m.lancou) out.push("lancar");
  q.m.lancou = false;
  return out;
}

export function imitar(k: Imitar): Molde {
  return molde({
    id: "imitar",
    texto: k.texto,
    meta: k.rodadas.length,
    comeco: { d: 1, w: 0 },
    olha: { d: M.d, w: 0, y: 1 },
    monta(t) {
      if (!acha(t, { chao: area(0, M.d + 2, -2, 2) })) return SEM_LUGAR;
      t.m.mestre = boneco(t, meio(ponto(quadro(t), M)), k.mestre);
      if (k.guia) {
        const g = boneco(t, meio(ponto(quadro(t), { d: 3, w: -2 })), k.guia.nome, "fendas:npc");
        g.triggerEvent(`fendas:set_raca_${RACE_BY_ID.get(t.raca ?? "")?.idx ?? k.guia.raca}`);
        g.triggerEvent("fendas:set_papel_5");
        t.m.guia = g;
      }
    },
    usou(t, q) {
      q.m.lancou = true;
    },
    passo(t, q, s) {
      if (t.n >= k.rodadas.length) return;
      const rodada = Math.floor(t.n),
        seq = k.rodadas[rodada];
      const onde = meio(ponto(quadro(t), M));
      if (lider(t, q) && t.m.rodada !== rodada) {
        t.m.rodada = rodada;
        mostra(t, seq);
        t.m.demo.em += 20;
        if (k.falas?.[rodada]) diz(t, `§6${k.falas[rodada]}`);
        t.m.demo.em += k.falas ? 40 : 0;
      }
      const demo = t.m.demo;
      if (!demo) return;
      if (demo.i < demo.seq.length) {
        if (lider(t, q) && s.agora >= demo.em) {
          demo.i++;
          demo.em = s.agora + MOSTRA;
          const g: Gesto | undefined = demo.seq[demo.i];
          t.m.mestre.nameTag = g ? `§e${FALA[g]}` : k.mestre;
          diz(t, g ? `§e${demo.i + 1}. ${FALA[g]}` : "§aSua vez.");
          const clipe = k.clipes?.[rodada];
          if (g && clipe && t.m.guia?.isValid && (golpe(g) || g === "tiro")) t.m.guia.playAnimation(`animation.fendas.${clipe}`);
          if (g) toca(t, golpe(g) ? "game.player.attack.strong" : "note.hat", onde, 1 + demo.i * 0.1);
          else for (const x of t.gente.values()) x.m.ate = s.agora + ESFRIA;
        }
        feitos(t, q, s, k); // o que se faz durante a demonstração não conta
        return;
      }
      for (const g of feitos(t, q, s, k, seq[q.m.i ?? 0])) {
        const i = q.m.i ?? 0,
          quer = seq[i];
        if (!quer) return;
        // o salto vem antes do golpe no alto, e a postura não atrapalha quem vai golpear
        if (golpe(quer) && !golpe(g)) continue;
        // olhar em volta nunca é erro
        if ((g === "ceu" || g === "chao") && g !== quer) continue;
        const serie = quer === "dois_golpes" ? 2 : quer === "tres_golpes" ? 3 : 0;
        if (serie) {
          if (!golpe(g)) return errou(t, q, seq, "Era uma série de golpes.");
          q.m.serie = (q.m.serie ?? 0) + 1;
          q.m.solta = s.agora + 20;
          if (q.m.serie > serie) return errou(t, q, seq, "Golpes demais.");
          q.m.ate = s.agora + ESFRIA;
          continue;
        }
        if (quer !== g && !(quer === "golpe" && golpe(g))) return errou(t, q, seq, "Não foi assim.");
        q.m.i = i + 1;
        q.m.ate = s.agora + ESFRIA;
        toca(t, "random.click", q.p.location, 1.4, 0.6);
      }
      // a série termina na pausa
      const quer = seq[q.m.i ?? 0];
      if (q.m.serie && s.agora >= q.m.solta) {
        const n = q.m.serie;
        q.m.serie = 0;
        if (n !== (quer === "dois_golpes" ? 2 : 3)) return errou(t, q, seq, "Poucos golpes.");
        q.m.i++;
        toca(t, "random.click", q.p.location, 1.4, 0.6);
      }
      if ((q.m.i ?? 0) >= seq.length) {
        acertou(t, onde);
        for (const x of t.gente.values()) x.m.i = 0;
        t.m.demo = undefined;
        soma(t);
      } else if (q.m.i && s.agora > q.m.ate) errou(t, q, seq, "Esfriou.");
      else if (!q.m.i && s.agora > (q.m.ate ?? s.agora)) {
        q.m.ate = s.agora + ESFRIA;
        if (lider(t, q)) mostra(t, seq);
      }
    },
  });
}
