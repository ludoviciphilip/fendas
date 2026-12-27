/**
 * Molde ACHAR: coisas escondidas que só a magia emprestada faz responder. O eco diz de que lado e a que distância; cada
 * uma pede um jeito de chamar (de perto, abaixado, olhando o alto) e depois ir até ela.
 */
import { Molde, Participante, Tentativa, diz, soma } from "../etapas";
import { P3, SEM_LUGAR, acertou, acha, brilho, dist, lider, meio, molde, plano, poe, ponto, quadro, toca, tira } from "./comum";

export interface Achado extends P3 {
  pista: string;
  como: "perto" | "abaixado" | "alto";
}
export interface Achar {
  texto: string;
  coisas: Achado[];
  revela: number;
}

const onde = (t: Tentativa, c: Achado) => meio(ponto(quadro(t), c));

function lado(q: Participante, alvo: { x: number; z: number }) {
  const v = q.p.getViewDirection(),
    x = alvo.x - q.p.location.x,
    z = alvo.z - q.p.location.z;
  const a = Math.atan2(v.x * z - v.z * x, v.x * x + v.z * z);
  return Math.abs(a) < Math.PI / 4 ? "à sua frente" : Math.abs(a) > (3 * Math.PI) / 4 ? "atrás de você" : a > 0 ? "à sua direita" : "à sua esquerda";
}

export function achar(k: Achar): Molde {
  return molde({
    id: "achar",
    texto: k.texto,
    meta: k.coisas.length,
    monta(t) {
      if (!acha(t, { chao: [{ d: 0, w: 0 }, ...k.coisas.map((c) => ({ d: c.d, w: c.w }))], ar: k.coisas })) return SEM_LUGAR;
      t.m.achadas = k.coisas.map(() => 0); // 1 = à vista, 2 = colhida
    },
    usou(t, q) {
      const faltam = k.coisas.map((c, i) => ({ c, i, d: plano(q.p.location, onde(t, c)) })).filter((x) => t.m.achadas[x.i] !== 2).sort((a, b) => a.d - b.d);
      const x = faltam[0];
      if (!x) return;
      const o = onde(t, x.c);
      toca(t, "block.bell.hit", o, 1.4, Math.max(0.4, 2 - x.d / 8));
      if (x.d > k.revela) return diz(t, `§7Um eco responde ${lado(q, o)}, ${x.d > 12 ? "longe" : "não muito longe"}.`, q);
      const jeito = x.c.como === "perto" || (x.c.como === "abaixado" ? q.p.isSneaking : q.p.getViewDirection().y > 0.5);
      if (!jeito) return diz(t, `§7Está aqui perto, mas não respondeu direito. §f${x.c.pista}`, q);
      if (!t.m.achadas[x.i]) {
        if (!poe(t, [ponto(quadro(t), x.c)], "minecraft:lectern")) return diz(t, "§7Algo ocupa o lugar dela. Cante de novo daqui a pouco.", q);
        t.m.achadas[x.i] = 1;
        diz(t, "§aUma folha aparece. Vá buscá-la.", q);
      }
    },
    passo(t, q, s) {
      k.coisas.forEach((c, i) => {
        if (t.m.achadas[i] !== 1) return;
        const o = onde(t, c);
        if (lider(t, q)) brilho(t, { ...o, y: o.y + 1.4 });
        if (plano(s.pos, o) > 1.8 || dist(s.pos, o) > 4) return;
        t.m.achadas[i] = 2;
        tira(t, ponto(quadro(t), c));
        acertou(t, o);
        soma(t);
        const prox = k.coisas.find((_, j) => t.m.achadas[j] !== 2);
        if (prox) diz(t, `§7${prox.pista}`);
      });
    },
  });
}
