/**
 * Molde RITMO: fazer no compasso que o lugar dita.
 *  "entre"  o pêndulo bate depressa demais; a magia emprestada o atrasa, e então se golpeia no silêncio entre duas batidas;
 *  "canto"  cantar enquanto o sino toca e calar na pausa. Cada compasso inteiro baixa a água um degrau.
 */
import { system } from "@minecraft/server";
import { sustentando } from "../../magia/conjuracao";
import { Molde, diz, soma } from "../etapas";
import { SEM_LUGAR, acertou, acha, area, boneco, brilho, golpes, lider, meio, molde, poe, ponto, quadro, tira, toca, volta } from "./comum";

export type Ritmo =
  | { modo: "entre"; texto: string; vezes: number; depressa: number; devagar: number; dura: number }
  | { modo: "canto"; texto: string; compassos: number; verso: number; pausa: number };

const coluna = { d: 4, w: 0 };

export function ritmo(k: Ritmo): Molde {
  const meta = k.modo === "entre" ? k.vezes : k.compassos;
  return molde({
    id: "ritmo",
    texto: k.texto,
    meta,
    comeco: { d: 1, w: 0 },
    olha: { d: 4, w: 0, y: 1 },
    monta(t) {
      if (!acha(t, { chao: area(0, 4, -1, 1), ar: Array.from({ length: k.modo === "canto" ? meta : 1 }, (_, y) => ({ ...coluna, y })) })) return SEM_LUGAR;
      if (k.modo === "entre") t.m.pendulo = boneco(t, meio(ponto(quadro(t), coluna)), "§6Pêndulo");
      else
        for (let y = 0; y < meta; y++) if (!poe(t, [ponto(quadro(t), { ...coluna, y })], "minecraft:blue_stained_glass")) return SEM_LUGAR;
    },
    usou(t) {
      if (k.modo === "entre") {
        t.m.lento = system.currentTick + k.dura;
        t.m.batida = system.currentTick;
        diz(t, "§bO relógio engrossa. Golpeie entre uma batida e outra.");
      }
    },
    passo(t, q, s) {
      const onde = meio(ponto(quadro(t), coluna));
      if (k.modo === "entre") {
        const lento = s.agora < (t.m.lento ?? 0),
          passo = lento ? k.devagar : k.depressa;
        if (lider(t, q) && s.agora >= (t.m.batida ?? 0) + (t.m.batida ? passo : 0)) {
          t.m.batida = s.agora;
          toca(t, "block.bell.hit", onde, lento ? 0.6 : 1.3, 0.9);
          brilho(t, { ...onde, y: onde.y + 2.4 });
        }
        for (const g of golpes(t, q)) {
          if (!g.fisico || t.n >= meta) continue;
          const fase = (g.quando - t.m.batida) / passo;
          if (!lento) diz(t, "§7Rápido demais: não há vão entre as batidas. Faça o tempo engrossar.", q);
          else if (fase >= 0.3 && fase <= 0.75) {
            acertou(t, onde);
            soma(t);
          } else volta(t, "§7Em cima da batida. O golpe é no silêncio.");
        }
        return;
      }
      if (!lider(t, q) || t.n >= meta) return;
      const fase = (t.m.fase ??= { verso: false, em: s.agora + 60 - k.pausa, medido: true, certo: true });
      if (s.agora >= fase.em + (fase.verso ? k.verso : k.pausa)) {
        // fim de um trecho; o compasso fecha no fim da pausa
        if (!fase.verso && t.m.cantou) {
          if (fase.certo) {
            tira(t, ponto(quadro(t), { ...coluna, y: meta - 1 - Math.floor(t.n) }));
            acertou(t, onde);
            soma(t);
          } else {
            if (t.n > 0) poe(t, [ponto(quadro(t), { ...coluna, y: meta - Math.floor(t.n) })], "minecraft:blue_stained_glass");
            volta(t, "§7O compasso se perdeu e a água subiu um degrau.");
          }
          fase.certo = true;
        }
        fase.verso = !fase.verso;
        fase.em = s.agora;
        fase.medido = false;
        diz(t, fase.verso ? "§eO sino toca: cante." : "§8Pausa: cale.");
        if (fase.verso) t.m.cantou = true;
      }
      if (fase.verso && (s.agora - fase.em) % 20 < 4) toca(t, "block.bell.hit", onde, 0.8, 1);
      // confere nos dois terços de cada trecho: dá tempo de entrar e de sair
      const limite = ((fase.verso ? k.verso : k.pausa) * 2) / 3;
      if (!fase.medido && s.agora - fase.em >= limite) {
        fase.medido = true;
        const canta = [...t.gente.values()].some((x) => sustentando(x.p) === t.missao.magia);
        if (canta !== fase.verso) fase.certo = false;
      }
    },
  });
}
