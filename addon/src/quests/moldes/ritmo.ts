/**
 * Molde RITMO: fazer no compasso que o lugar dita.
 *  "entre"  o pêndulo bate depressa demais; a magia emprestada o atrasa, e então se golpeia no silêncio entre duas batidas;
 *  "canto"  cantar enquanto o sino toca e calar na pausa. Cada compasso inteiro baixa a água um degrau.
 */
import { Entity, system } from "@minecraft/server";
import { sustentando } from "../../magia/conjuracao";
import { Molde, diz, soma } from "../etapas";
import { SEM_LUGAR, acertou, acha, area, boneco, brilho, golpes, lider, meio, mira, molde, move, poe, ponto, quadro, tira, toca, volta } from "./comum";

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

/** três sapos coaxam um, dois, três; no quarto tempo, o silêncio é de quem rege */
export function regencia(k: { texto: string; vezes: number; batida: number; janela: number }): Molde {
  const SAPOS = [{ d: 6, w: -3 }, { d: 7, w: 0 }, { d: 6, w: 3 }];
  return molde({
    id: "ritmo",
    texto: k.texto,
    meta: k.vezes,
    comeco: { d: 1, w: 0 },
    monta(t) {
      if (!acha(t, { chao: [{ d: 0, w: 0 }, { d: 1, w: 0 }, ...SAPOS] })) return SEM_LUGAR;
      t.m.sapos = SAPOS.map((p, i) => boneco(t, meio(ponto(quadro(t), p)), ["§aBaixo", "§aMeio", "§aAgudo"][i], "fendas:sapo_brejo"));
    },
    usou(t, q) {
      if (t.n >= k.vezes) return;
      const fase = system.currentTick - t.m.agora;
      if (t.m.agora && fase >= 0 && fase <= k.janela) {
        t.m.agora = 0;
        t.m.batida = 0;
        t.m.prox = system.currentTick + 2 * k.batida;
        for (const e of t.m.sapos as Entity[]) if (e.isValid) acertou(t, e.location);
        soma(t);
      } else volta(t, "§7Fora do tempo: o Agudo ficou magoado. Espere os três coaxarem.");
    },
    passo(t, q, s) {
      if (!lider(t, q) || t.n >= k.vezes) return;
      if (s.agora < (t.m.prox ??= s.agora + 40)) return;
      t.m.batida ??= 0;
      if (t.m.batida < 3) {
        const e: Entity = t.m.sapos[t.m.batida];
        if (e.isValid) {
          toca(t, "mob.frog.ambient", e.location, 0.7 + t.m.batida * 0.3);
          brilho(t, { ...e.location, y: e.location.y + 1.3 }, [0.5, 1, 0.5, 0.9]);
        }
        t.m.batida++;
        t.m.prox = s.agora + k.batida;
      } else {
        t.m.agora = s.agora;
        t.m.batida = 0;
        t.m.prox = s.agora + k.janela + k.batida * 2;
        diz(t, "§eAgora!");
      }
    },
  });
}

/** três pedras choram em ordem sorteada; no silêncio, responde-se olhando para a que chorou por último */
export function resposta(k: { texto: string; vezes: number; passo: number; janela: number }): Molde {
  const PEDRAS = [{ d: 7, w: -5 }, { d: 9, w: 0 }, { d: 7, w: 5 }];
  return molde({
    id: "ritmo",
    texto: k.texto,
    meta: k.vezes,
    monta(t) {
      if (!acha(t, { chao: [{ d: 0, w: 0 }, ...PEDRAS] })) return SEM_LUGAR;
      for (const p of PEDRAS) if (!poe(t, [ponto(quadro(t), p)], "minecraft:mossy_cobblestone_wall")) return SEM_LUGAR;
    },
    usou(t, q) {
      if (t.n >= k.vezes) return;
      if (!t.m.ate || system.currentTick > t.m.ate) {
        t.m.fila = undefined;
        t.m.prox = system.currentTick + 60;
        return volta(t, "§7Cedo demais: não se responde por cima de quem chora.");
      }
      const p = meio(ponto(quadro(t), PEDRAS[t.m.ultima]));
      t.m.ate = 0;
      if (!mira(q.p, { ...p, y: p.y + 1 }, 20, 16)) return volta(t, "§7Resposta para a pedra errada. A última voz é a que espera.");
      acertou(t, p);
      t.m.prox = system.currentTick + 50;
      soma(t);
    },
    passo(t, q, s) {
      if (!lider(t, q) || t.n >= k.vezes) return;
      if (t.m.ate) {
        if (s.agora <= t.m.ate) return;
        t.m.ate = 0;
        t.m.prox = s.agora + 40;
        return volta(t, "§7O silêncio passou sem resposta.");
      }
      if (s.agora < (t.m.prox ??= s.agora + 40)) return;
      t.m.fila ??= [0, 1, 2].sort(() => Math.random() - 0.5);
      const i = t.m.fila.shift();
      if (i === undefined) {
        t.m.fila = undefined;
        t.m.ate = s.agora + k.janela;
        return diz(t, "§8Silêncio. Responda.");
      }
      t.m.ultima = i;
      const p = meio(ponto(quadro(t), PEDRAS[i]));
      toca(t, "mob.ghast.moan", p, 1 + i * 0.25, 0.7);
      brilho(t, { ...p, y: p.y + 1.6 }, [0.6, 0.9, 1, 0.9]);
      // cada acerto aperta um pouco o compasso
      t.m.prox = s.agora + Math.max(20, k.passo - Math.floor(t.n) * 4);
    },
  });
}

/** um bicho ronda em círculo; a cantiga só entra no bocejo, senão ele se assusta */
export function ninar(k: { texto: string; nome: string; vezes: number; alerta: number; bocejo: number }): Molde {
  const centro = { d: 6, w: 0 };
  return molde({
    id: "ritmo",
    texto: k.texto,
    meta: k.vezes,
    comeco: { d: 1, w: 0 },
    monta(t) {
      if (!acha(t, { chao: area(0, 9, -3, 3) })) return SEM_LUGAR;
      t.m.bicho = boneco(t, meio(ponto(quadro(t), { d: 9, w: 0 })), k.nome, "minecraft:fox");
    },
    usou(t) {
      if (t.n >= k.vezes) return;
      if (t.m.bocejo && system.currentTick <= t.m.bocejo + k.bocejo) {
        t.m.bocejo = 0;
        t.m.prox = system.currentTick + k.alerta;
        acertou(t, t.m.bicho.location);
        soma(t);
      } else {
        t.m.prox = system.currentTick + k.alerta;
        volta(t, "§7Ele estava de orelha em pé e se assustou. Espere o bocejo.");
      }
    },
    passo(t, q, s) {
      if (!lider(t, q) || t.n >= k.vezes) return;
      let e: Entity = t.m.bicho;
      if (!e.isValid) e = t.m.bicho = boneco(t, meio(ponto(quadro(t), { d: 9, w: 0 })), k.nome, "minecraft:fox");
      if (t.m.bocejo) {
        brilho(t, { ...e.location, y: e.location.y + 1.2 }, [0.7, 0.7, 1, 0.9]);
        if (s.agora > t.m.bocejo + k.bocejo) {
          t.m.bocejo = 0;
          t.m.prox = s.agora + k.alerta;
        }
        return;
      }
      // cada verso deixa o passo mais mole
      t.m.volta = (t.m.volta ?? 0) + 0.12 / (1 + t.n);
      move(t, e, meio(ponto(quadro(t), { d: centro.d + Math.cos(t.m.volta) * 3, w: Math.sin(t.m.volta) * 3 })));
      if (s.agora >= (t.m.prox ??= s.agora + k.alerta)) {
        t.m.bocejo = s.agora;
        toca(t, "mob.fox.sleep", e.location, 1);
        diz(t, "§eEle boceja.");
      }
    },
  });
}
