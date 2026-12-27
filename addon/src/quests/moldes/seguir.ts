/**
 * Molde SEGUIR: alguém (ou uma luz) vai de marco em marco e espera quem o alcança. Com `comMagia`, só vale chegar usando a
 * magia emprestada. Quem se perde reencontra o alvo no último marco; nada corre contra o relógio.
 */
import { Entity, system } from "@minecraft/server";
import { Molde, diz, soma } from "../etapas";
import { P3, SEM_LUGAR, acertou, acha, boneco, brilho, lider, meio, molde, move, plano, ponto, quadro, toca } from "./comum";

export interface Seguir {
  texto: string;
  nome: string;
  marcos: P3[];
  comMagia?: boolean;
  chegada: number;
}

export function seguir(k: Seguir): Molde {
  return molde({
    id: "seguir",
    texto: k.texto,
    meta: k.marcos.length,
    monta(t) {
      if (!acha(t, { chao: [{ d: 0, w: 0 }, ...k.marcos] })) return SEM_LUGAR;
      t.m.npc = boneco(t, meio(ponto(quadro(t), k.marcos[0])), k.nome, "fendas:npc");
    },
    usou(t, q) {
      q.m.lancou = system.currentTick;
    },
    passo(t, q, s) {
      if (t.n >= k.marcos.length) return;
      let npc: Entity = t.m.npc;
      const onde = meio(ponto(quadro(t), k.marcos[Math.floor(t.n)]));
      if (lider(t, q)) {
        if (!npc.isValid) npc = t.m.npc = boneco(t, onde, k.nome, "fendas:npc");
        brilho(t, { ...onde, y: onde.y + 2.4 }, [0.7, 0.6, 1, 0.9]);
      }
      if (plano(s.pos, onde) > k.chegada || Math.abs(s.pos.y - onde.y) > 2) return;
      if (k.comMagia && !(q.m.lancou && s.agora - q.m.lancou <= 50)) {
        if (s.agora >= (q.m.falou ?? 0)) {
          q.m.falou = s.agora + 80;
          diz(t, "§7Ele finge que não viu. Aqui não se chega andando.", q);
        }
        return;
      }
      q.m.lancou = 0;
      soma(t);
      acertou(t, onde);
      if (t.n >= k.marcos.length) return;
      const prox = meio(ponto(quadro(t), k.marcos[Math.floor(t.n)]));
      move(t, npc, prox);
      toca(t, "mob.endermen.portal", prox, 1.3, 1);
    },
  });
}
