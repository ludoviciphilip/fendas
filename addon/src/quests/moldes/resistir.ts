/**
 * Molde RESISTIR: ficar de pé no círculo com a defesa emprestada. Cada golpe é avisado; a defesa erguida durante o aviso
 * aguenta, a de antes já rachou. Nada tira vida: quem cede só volta um golpe.
 */
import { system } from "@minecraft/server";
import { Molde, diz, soma } from "../etapas";
import { SEM_LUGAR, acertou, acha, area, boneco, brilho, lider, meio, molde, move, plano, ponto, quadro, toca, volta } from "./comum";

export interface Resistir {
  texto: string;
  mestre: string;
  golpes: number;
  aviso: number;
  folga: number;
  raio: number;
}

export function resistir(k: Resistir): Molde {
  return molde({
    id: "resistir",
    texto: k.texto,
    meta: k.golpes,
    monta(t) {
      if (!acha(t, { chao: area(-2, 4, -2, 2) })) return SEM_LUGAR;
      t.m.mestre = boneco(t, meio(ponto(quadro(t), { d: 4, w: 0 })), k.mestre);
    },
    usou(t, q) {
      q.m.jurou = system.currentTick;
      if (!t.m.golpe) diz(t, "§7Cedo: o juramento vai rachar antes do golpe.", q);
    },
    passo(t, q) {
      if (!lider(t, q) || t.n >= k.golpes) return;
      const c = quadro(t),
        centro = meio(ponto(c, { d: 0, w: 0 })),
        agora = system.currentTick;
      for (const [x, z] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) brilho(t, { x: centro.x + x * k.raio, y: centro.y + 0.2, z: centro.z + z * k.raio });
      // o mestre muda de lado a cada golpe
      const lados = [{ d: 4, w: 0 }, { d: 0, w: 2 }, { d: -2, w: 0 }, { d: 0, w: -2 }];
      if (!t.m.golpe) {
        if (agora < (t.m.em ??= agora + k.folga)) return;
        t.m.golpe = agora;
        move(t, t.m.mestre, meio(ponto(c, lados[(t.m.vez = (t.m.vez ?? 0) + 1) % lados.length])));
        diz(t, "§eO golpe vem. Erga o juramento.");
        toca(t, "random.anvil_use", t.m.mestre.location, 0.6);
        return;
      }
      if (agora < t.m.golpe + k.aviso) return;
      const firme = [...t.gente.values()].some((x) => x.p.isValid && x.m.jurou >= t.m.golpe && plano(x.p.location, centro) <= k.raio);
      t.m.golpe = 0;
      t.m.em = agora + k.folga;
      toca(t, "item.shield.block", centro, 0.8, 1.5);
      if (firme) {
        acertou(t, centro);
        soma(t);
      } else volta(t, "§7O golpe passou. Dentro do círculo, com o juramento erguido no aviso.");
    },
  });
}
