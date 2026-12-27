/**
 * Molde DECIFRAR: o lugar mostra, a pessoa entende e responde com a magia.
 *  "som"    hastes que cantam fora de ordem; respondem-se da nota mais grave para a mais aguda;
 *  "vasos"  três vasos quebram um depois do outro; consertam-se do último para o primeiro, voltando a cada um.
 */
import { Vector3, system } from "@minecraft/server";
import { Molde, Participante, Tentativa, diz, soma } from "../etapas";
import { P3, SEM_LUGAR, acertou, acha, brilho, lider, meio, mira, molde, plano, poe, ponto, quadro, toca, troca, volta } from "./comum";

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
