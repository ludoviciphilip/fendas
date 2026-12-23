/**
 * Efeito próprio de cada arma especial (0.13.18), conforme a raridade:
 *   comum: fio limpo | rara: cor no rastro | épica: também aura leve e espetáculo nos golpes grandes | lendária: tudo próprio.
 * O encantamento continua somando por cima. É só visual: não muda dano nem alcance.
 */
import { Player, Vector3, system } from "@minecraft/server";
import { RGBA, basisFromYaw, fx, log, sound } from "../core/util";
import type { Draw } from "./weaponfx";

interface Assinatura {
  cor: RGBA;
  luz: number;
  aura: (draw: Draw, pos: Vector3) => void;
  /** golpes grandes, quando a lâmina chega na frente; `chao` é o ponto à frente, na altura dos pés */
  grande: (p: Player, act: string, chao: Vector3) => void;
}
const CEU: RGBA = [0.62, 0.86, 1, 1];
const OURO: RGBA = [1, 0.86, 0.5, 1];
const RUNA: RGBA = [0.2, 0.85, 1, 1];
const em = (o: Vector3, x: number, y: number, z: number): Vector3 => ({ x: o.x + x, y: o.y + y, z: o.z + z });

export const ASSINATURA: Record<string, Assinatura> = {
  "fendas:celeste_sword": {
    cor: CEU,
    luz: 5,
    aura: (draw, pos) => draw("fendas:twinkle", pos, { color: Math.random() < 0.25 ? OURO : CEU, count: 1, size: 0.11, life: 0.5, radius: 0.08 }),
    grande: (p, act, chao) => {
      const d = p.dimension;
      const giro = act.endsWith("_fin");
      const forte = act.endsWith("_charged");
      const c = giro ? p.location : chao;
      // estrelas abrem em roda (giro) ou caem onde a lâmina bateu
      for (let i = 0; i < 10; i++) {
        const a = (i / 10) * Math.PI * 2;
        const r = giro ? 2.1 : 0.9;
        fx(d, "fendas:twinkle", em(c, Math.cos(a) * r, giro ? 1 : 0.5 + (i % 3) * 0.4, Math.sin(a) * r), { color: i % 3 ? CEU : OURO, count: 1, size: 0.24, life: 0.6, radius: 0.1 });
      }
      fx(d, "fendas:ring", em(c, 0, 0.15, 0), { color: CEU, radius: giro ? 2.4 : 1.5, count: 22 });
      fx(d, "fendas:feathers", em(c, 0, 1.2, 0), { color: [0.95, 0.98, 1, 1], count: forte ? 7 : 4, size: 0.16, speed: 0.9 });
      if (!giro) fx(d, "fendas:column", c, { color: CEU, radius: 0.35, count: forte ? 34 : 20, speed: 4 });
      sound(d, "block.amethyst_block.chime", c, 0.9, 1.3);
    },
  },
  "fendas:runic_axe": {
    cor: RUNA,
    luz: 5,
    aura: (draw, pos) => draw("fendas:mote", pos, { color: RUNA, count: 1, size: 0.05, speed: 0.25, life: 0.6 }),
    grande: (p, act, chao) => {
      const d = p.dimension;
      const giro = act.endsWith("_fin") || act.endsWith("_charged");
      const { fwd, right } = basisFromYaw(p.getRotation().y);
      // a pedra racha: em linha à frente, ou em leque quando o golpe varre
      const n = giro ? 5 : 3;
      for (let i = 0; i < n; i++) {
        const lado = giro ? (i - 2) * 0.9 : 0;
        const longe = giro ? 0.5 - Math.abs(i - 2) * 0.35 : i * 0.9;
        const q = em(chao, right.x * lado + fwd.x * longe, 0.06, right.z * lado + fwd.z * longe);
        system.runTimeout(() => {
          if (!p.isValid) return;
          fx(d, "fendas:crack", q, { color: RUNA, radius: giro ? 0.8 : 1.1 - i * 0.2, life: 0.9 });
          fx(d, "fendas:shards", em(q, 0, 0.2, 0), { color: [0.5, 0.52, 0.52, 1], count: 4, speed: 3.2, size: 0.1 });
        }, i);
      }
      fx(d, "fendas:runes", em(chao, 0, 0.6, 0), { color: RUNA, count: 6, radius: 0.9, size: 0.18, speed: 0.6 });
      sound(d, "dig.deepslate", chao, 1, 0.6);
      sound(d, "block.amethyst_block.resonate", chao, 0.8, 0.6);
    },
  },
};

/** chamado no instante em que a lâmina chega, acertando ou não */
export function espetaculo(p: Player, act: string, item: string | undefined) {
  const a = ASSINATURA[item ?? ""];
  if (!a || !/_(fin|heavy|charged)$/.test(act)) return;
  try {
    const { fwd } = basisFromYaw(p.getRotation().y);
    a.grande(p, act, em(p.location, fwd.x * 1.7, 0, fwd.z * 1.7));
  } catch (e) {
    log("efeito da arma falhou", String(e));
  }
}
