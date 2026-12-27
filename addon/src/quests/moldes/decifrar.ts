/**
 * Molde DECIFRAR: o lugar mostra, a pessoa entende e responde com a magia.
 *  "som"    hastes que cantam fora de ordem; respondem-se da nota mais grave para a mais aguda;
 *  "vasos"  três vasos quebram um depois do outro; consertam-se do último para o primeiro, voltando a cada um.
 */
import { Entity, Vector3, system } from "@minecraft/server";
import { Molde, Participante, Tentativa, diz, soma } from "../etapas";
import { P3, SEM_LUGAR, acertou, acha, boneco, brilho, golpes, lider, meio, mira, molde, move, plano, poe, ponto, quadro, some, toca, troca, volta } from "./comum";

export type Decifrar = { modo: "som"; texto: string; pecas: P3[]; canto: number } | { modo: "vasos"; texto: string; pecas: P3[]; canto: number; longe: number };

const NOTAS = [0.6, 0.85, 1.15, 1.55, 1.9];
const INTEIRO = { som: "minecraft:lightning_rod", vasos: "minecraft:decorated_pot" } as const;

function embaralha(n: number): number[] {
  const l = [...Array(n).keys()];
  for (let i = n - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [l[i], l[j]] = [l[j], l[i]];
  }
  return l;
}
const lugar = (t: Tentativa, k: Decifrar, i: number): Vector3 => meio(ponto(quadro(t), k.pecas[i]));

/** a ordem certa de resposta (índices das peças) */
const resposta = (t: Tentativa, k: Decifrar): number[] => (k.modo === "som" ? [...t.m.notas.keys()].sort((a: any, b: any) => t.m.notas[a] - t.m.notas[b]) as number[] : [...t.m.quebra].reverse());

function canta(t: Tentativa, k: Decifrar) {
  const agora = system.currentTick;
  if (agora >= (t.m.proximo ??= agora + 30)) {
    t.m.proximo = agora + k.canto;
    t.m.fila = k.modo === "som" ? embaralha(k.pecas.length) : [...t.m.quebra];
    t.m.batida = agora;
    diz(t, k.modo === "som" ? "§eO telhado canta." : "§eOuça a ordem em que quebraram.");
  }
  if (t.m.fila?.length && agora >= t.m.batida) {
    const i = t.m.fila.shift();
    const q = lugar(t, k, i);
    toca(t, k.modo === "som" ? "note.bell" : "random.glass", q, k.modo === "som" ? t.m.notas[i] : 1, 1.5);
    for (const y of [1.2, 1.6, 2]) brilho(t, { ...q, y: q.y + y }, [0.6, 0.85, 1, 0.9]);
    t.m.batida = agora + 20;
  }
}

function certo(t: Tentativa, k: Decifrar, i: number) {
  if (k.modo === "vasos") troca(t, ponto(quadro(t), k.pecas[i]), INTEIRO.vasos);
  acertou(t, lugar(t, k, i), 1 + Math.floor(t.n) * 0.15);
  soma(t);
}
function errado(t: Tentativa, k: Decifrar, texto: string) {
  if (k.modo === "vasos" && t.n > 0) troca(t, ponto(quadro(t), k.pecas[resposta(t, k)[Math.floor(t.n) - 1]]), "minecraft:flower_pot");
  volta(t, texto);
}

export function decifrar(k: Decifrar): Molde {
  return molde({
    id: "decifrar",
    texto: k.texto,
    meta: k.pecas.length,
    monta(t) {
      if (!acha(t, { chao: [{ d: 0, w: 0 }, ...k.pecas] })) return SEM_LUGAR;
      for (const p of k.pecas) if (!poe(t, [ponto(quadro(t), p)], k.modo === "som" ? INTEIRO.som : "minecraft:flower_pot")) return SEM_LUGAR;
      if (k.modo === "som") t.m.notas = embaralha(k.pecas.length).map((i) => NOTAS[i]);
      else t.m.quebra = embaralha(k.pecas.length);
    },
    usou(t, q) {
      if (k.modo === "vasos") {
        // a magia leva de volta: o que vale é onde se está logo depois
        q.m.confere = system.currentTick + 8;
        return;
      }
      const i = k.pecas.findIndex((_, n) => mira(q.p, { ...lugar(t, k, n), y: quadro(t).base.y + 0.6 }, 16, 9));
      if (i < 0) return diz(t, "§7O raio não achou haste nenhuma. Mire numa.", q);
      const ja = resposta(t, k).indexOf(i);
      if (ja < t.n) return diz(t, "§7Essa já respondeu.", q);
      if (ja === Math.floor(t.n)) certo(t, k, i);
      else errado(t, k, "§7Fora do tom. Comece pela voz mais grave.");
    },
    passo(t, q, s) {
      if (lider(t, q) && t.n < k.pecas.length) canta(t, k);
      if (k.modo !== "vasos") return;
      const h: Vector3[] = (q.m.passos ??= []);
      if (q.m.confere && s.agora >= q.m.confere) {
        q.m.confere = 0;
        const i = k.pecas.findIndex((_, n) => plano(s.pos, lugar(t, k, n)) <= 2.5);
        const ja = resposta(t, k).indexOf(i);
        if (i < 0 || ja < t.n) diz(t, "§7O tempo voltou, mas não até um vaso partido.", q);
        else if (!h.some((v) => plano(v, lugar(t, k, i)) >= k.longe)) diz(t, "§7Você nem saiu do lugar. Toque o vaso, afaste-se e volte no tempo.", q);
        else if (ja === Math.floor(t.n)) certo(t, k, i);
        else errado(t, k, "§7Esse não é a vez. O último a cair é o primeiro a voltar.");
        h.length = 0;
      }
      h.push({ ...s.pos });
      // os últimos seis segundos
      if (h.length > 30) h.shift();
    },
  });
}

const TRES: P3[] = [{ d: 7, w: -4 }, { d: 8, w: 0 }, { d: 7, w: 4 }];
const LADO = ["da esquerda", "do meio", "da direita"];
const sorteado = <T>(l: T[]) => [...l].sort(() => Math.random() - 0.5);

/** três ninhos no alto: a magia mostra o que há em cada um, e responde-se abaixando debaixo do certo */
export function ninhos(k: { texto: string; coisas: string[]; vezes: number }): Molde {
  const alto = (t: Tentativa, i: number) => ({ ...meio(ponto(quadro(t), TRES[i])), y: quadro(t).base.y + 3.5 });
  return molde({
    id: "decifrar",
    texto: k.texto,
    meta: k.vezes,
    monta(t) {
      if (!acha(t, { chao: [{ d: 0, w: 0 }, ...TRES], ar: TRES.flatMap((p) => [1, 2, 3].map((y) => ({ ...p, y }))) })) return SEM_LUGAR;
      for (const p of TRES) {
        if (!poe(t, [0, 1, 2].map((y) => ponto(quadro(t), { ...p, y })), "minecraft:oak_fence")) return SEM_LUGAR;
        if (!poe(t, [ponto(quadro(t), { ...p, y: 3 })], "minecraft:hay_block")) return SEM_LUGAR;
      }
    },
    usou(t, q) {
      if (!t.m.dentro) return;
      const i = TRES.findIndex((_, n) => mira(q.p, alto(t, n), 20, 14));
      if (i < 0) return diz(t, "§7Olhe para um dos ninhos ao lançar.", q);
      q.m.viu = true;
      diz(t, `§dNo ninho ${LADO[i]} há ${t.m.dentro[i]}.`, q);
    },
    passo(t, q, s) {
      if (t.n >= k.vezes) return;
      if (lider(t, q) && t.m.rodada !== Math.floor(t.n)) {
        t.m.rodada = Math.floor(t.n);
        t.m.dentro = sorteado(k.coisas).slice(0, 3);
        t.m.quer = Math.floor(Math.random() * 3);
        for (const x of t.gente.values()) x.m.viu = false;
        diz(t, `§eOnde está ${t.m.dentro[t.m.quer]}? Abaixe debaixo do ninho certo.`);
      }
      const abaixou = s.agachado && !q.m.abaixado;
      q.m.abaixado = s.agachado;
      if (!abaixou) return;
      const i = TRES.findIndex((p) => plano(s.pos, meio(ponto(quadro(t), p))) <= 1.8);
      if (i < 0) return;
      if (!q.m.viu) return diz(t, "§7Primeiro olhe lá em cima. Chute não vale.", q);
      if (i === t.m.quer) {
        acertou(t, alto(t, i));
        soma(t);
      } else {
        t.m.rodada = -1;
        volta(t, "§7Ninho errado. Ela resmunga e troca tudo de lugar.");
      }
    },
  });
}

/** três visitantes, um mente: a leitura mostra a verdade, e o golpe aponta o mentiroso (nada fere ninguém) */
export function mentiroso(k: { texto: string; falas: [string, string, string][]; vezes: number }): Molde {
  const limpa = (t: Tentativa) => {
    for (const e of (t.m.gente ?? []) as Entity[]) some(t, e);
    t.m.gente = [];
  };
  return molde({
    id: "decifrar",
    texto: k.texto,
    meta: k.vezes,
    monta(t) {
      if (!acha(t, { chao: [{ d: 0, w: 0 }, ...TRES] })) return SEM_LUGAR;
    },
    usou(t, q) {
      const i = ((t.m.gente ?? []) as Entity[]).findIndex((e) => e.isValid && mira(q.p, { ...e.location, y: e.location.y + 1.2 }, 20, 10));
      if (i < 0) return diz(t, "§7A leitura não achou ninguém. Olhe para um visitante.", q);
      const f = t.m.fala[i];
      diz(t, `§dLeitura do visitante ${LADO[i]}: ${i === t.m.falso ? f[2] : f[1]}.`, q);
    },
    passo(t, q) {
      if (t.n >= k.vezes) return;
      if (lider(t, q) && (t.m.rodada !== Math.floor(t.n) || (t.m.gente as Entity[]).some((e) => !e.isValid))) {
        limpa(t);
        t.m.rodada = Math.floor(t.n);
        t.m.fala = sorteado(k.falas).slice(0, 3);
        t.m.falso = Math.floor(Math.random() * 3);
        t.m.gente = TRES.map((p, i) => boneco(t, meio(ponto(quadro(t), p)), `§7"${t.m.fala[i][0]}"`));
        golpes(t, q);
        diz(t, "§eTrês à porta, um mente. Leia cada um e acerte o mentiroso.");
      }
      for (const g of golpes(t, q)) {
        if (!g.fisico) continue;
        const i = (t.m.gente as Entity[]).findIndex((e) => e.id === g.alvo);
        if (i < 0) continue;
        t.m.rodada = -1;
        if (i === t.m.falso) {
          acertou(t, q.p.location);
          soma(t);
        } else volta(t, "§7Esse falava a verdade, e saiu ofendido.");
        return;
      }
    },
  });
}

/** três mestres iguais: quando as miragens passam, as cópias perdem o peso e saem do chão */
export function mestres(k: { texto: string; nome: string; raca: number; vezes: number }): Molde {
  const limpa = (t: Tentativa) => {
    for (const e of (t.m.gente ?? []) as Entity[]) some(t, e);
    t.m.gente = [];
  };
  const chao = (t: Tentativa, i: number) => meio(ponto(quadro(t), TRES[i]));
  return molde({
    id: "decifrar",
    texto: k.texto,
    meta: k.vezes,
    monta(t) {
      if (!acha(t, { chao: [{ d: 0, w: 0 }, ...TRES] })) return SEM_LUGAR;
    },
    usou(t) {
      if (!t.m.gente?.length) return;
      t.m.ate = system.currentTick + 60;
      (t.m.gente as Entity[]).forEach((e, i) => {
        if (i !== t.m.certo && e.isValid) move(t, e, { ...chao(t, i), y: chao(t, i).y + 0.6 });
      });
      diz(t, "§dSuas miragens passam por eles. Repare nos pés.");
    },
    passo(t, q, s) {
      if (t.n >= k.vezes) return;
      if (lider(t, q)) {
        if (t.m.rodada !== Math.floor(t.n) || (t.m.gente as Entity[]).some((e) => !e.isValid)) {
          limpa(t);
          t.m.rodada = Math.floor(t.n);
          t.m.certo = Math.floor(Math.random() * 3);
          t.m.ate = 0;
          t.m.gente = TRES.map((_, i) => {
            const e = boneco(t, chao(t, i), k.nome, "fendas:npc");
            e.triggerEvent(`fendas:set_raca_${k.raca}`);
            e.triggerEvent("fendas:set_papel_1");
            return e;
          });
          for (const x of t.gente.values()) x.m.viu = false;
          diz(t, "§eQual é o Mestre? Solte as miragens e abaixe ao lado dele.");
        }
        if (t.m.ate && s.agora > t.m.ate) {
          t.m.ate = 0;
          (t.m.gente as Entity[]).forEach((e, i) => e.isValid && move(t, e, chao(t, i)));
        }
      }
      if (t.m.ate) q.m.viu = true;
      const abaixou = s.agachado && !q.m.abaixado;
      q.m.abaixado = s.agachado;
      if (!abaixou) return;
      const i = TRES.findIndex((_, n) => plano(s.pos, chao(t, n)) <= 1.8);
      if (i < 0) return;
      if (!q.m.viu) return diz(t, "§7Os três parecem iguais. Primeiro solte as miragens.", q);
      t.m.rodada = -1;
      if (i === t.m.certo) {
        acertou(t, chao(t, i));
        soma(t);
      } else volta(t, "§7Era uma cópia: desfez-se em vento, rindo.");
    },
  });
}
