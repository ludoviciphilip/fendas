/**
 * Molde PREÇO: dar um pouco de si e tomar de volta. Abaixar junto da vela entrega um coração; a sombra que leva a chama
 * só o devolve à magia emprestada. A vida nunca desce de dois corações, e o que ficou devendo volta quando a lição acaba,
 * de qualquer jeito que acabe.
 */
import { Entity, Player } from "@minecraft/server";
import { Molde, Participante, Tentativa, diz, soma } from "../etapas";
import { P3, SEM_LUGAR, acertou, acha, boneco, brilho, golpes, lider, meio, molde, poe, ponto, quadro, some, toca, troca } from "./comum";

export interface Preco {
  texto: string;
  passos: number;
  /** quanto se dá de cada vez, em meios corações */
  custo: number;
}
/** a vida nunca fica abaixo disto (dois corações) */
export const VIDA_MINIMA = 4;
const VELA: P3 = { d: 3, w: 0 };
const SOMBRAS: P3[] = [{ d: 7, w: -3 }, { d: 8, w: 3 }, { d: 9, w: 0 }];

type Vida = { currentValue: number; effectiveMax: number; setCurrentValue(v: number): boolean };
const vidaDe = (p: Player) => p.getComponent("minecraft:health") as unknown as Vida;

function devolve(q: Participante) {
  if (!q.m.dado || !q.p.isValid) return;
  const h = vidaDe(q.p);
  if (h.currentValue > 0) h.setCurrentValue(Math.min(h.effectiveMax, h.currentValue + q.m.dado));
  q.m.dado = 0;
}

export function preco(k: Preco): Molde {
  return molde({
    id: "preco",
    texto: k.texto,
    meta: k.passos,
    monta(t) {
      if (!acha(t, { chao: [{ d: 0, w: 0 }, VELA, ...SOMBRAS] })) return SEM_LUGAR;
      if (!poe(t, [ponto(quadro(t), VELA)], "minecraft:black_candle")) return SEM_LUGAR;
    },
    sai: (_t, q) => devolve(q),
    limpa(t) {
      for (const q of t.gente.values()) devolve(q);
    },
    passo(t, q, s) {
      if (t.n >= k.passos) return;
      const c = quadro(t),
        vela = meio(ponto(c, VELA)),
        sombra: Entity | undefined = t.m.sombra;
      const abaixou = s.agachado && !q.m.abaixado;
      q.m.abaixado = s.agachado;
      if (abaixou && !t.m.sombra && Math.hypot(s.pos.x - vela.x, s.pos.z - vela.z) <= 2) {
        const h = vidaDe(q.p);
        if (h.currentValue - k.custo < VIDA_MINIMA) return diz(t, "§7A vela recusa: você está fraco demais para dar.", q);
        h.setCurrentValue(h.currentValue - k.custo);
        q.m.dado = (q.m.dado ?? 0) + k.custo;
        troca(t, ponto(c, VELA), "minecraft:black_candle", { lit: true, candles: Math.min(3, Math.floor(t.n)) });
        t.m.sombra = boneco(t, meio(ponto(c, SOMBRAS[Math.floor(t.n) % SOMBRAS.length])), "§8Sombra da chama");
        toca(t, "random.click", vela, 0.6);
        return diz(t, "§eA chama pegou, e uma sombra a levou. Tome de volta o que é seu.");
      }
      for (const g of golpes(t, q)) {
        if (g.fisico || !sombra || g.alvo !== sombra.id) continue;
        for (const x of t.gente.values()) devolve(x);
        some(t, sombra);
        t.m.sombra = undefined;
        acertou(t, vela);
        soma(t);
      }
      if (lider(t, q)) brilho(t, { ...vela, y: vela.y + 1 });
    },
  });
}
