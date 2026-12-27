/**
 * Molde TRAVESSIA: atravessar a água congelando o caminho com a magia emprestada. A missão traz o próprio obstáculo:
 * usa a água que houver no lugar ou monta um tanque no chão, e devolve os blocos no fim. Cair leva de volta ao começo,
 * sem dano. Serve de exemplo para os outros moldes (docs/MISSOES.md).
 */
import { Block, Dimension, Vector3 } from "@minecraft/server";
import { emCenario, poeCenario, temporario, tiraCenario } from "../../magia/temporarios";
import { Molde, Tentativa, diz, registraMissao, soma } from "../etapas";

export interface Travessia {
  largura: number;
  comprimento: number;
}

interface Cena {
  /** bloco do começo, na altura de quem está de pé */
  base: Vector3;
  f: { x: number; z: number };
  s: { x: number; z: number };
  /** o que a missão mudou (vazio quando a água já estava lá) */
  celulas: Vector3[];
}

const AGUA = "minecraft:water";
const GELO = "minecraft:frosted_ice";
/** blocos com conteúdo ou função: nunca viram água */
const INTOCAVEL = /chest|barrel|furnace|smoker|shulker|hopper|dropper|dispenser|brewing|crafter|_bed$|door|sign|frame|rail|portal|command|structure|jigsaw|spawner|banner|skull|head|beacon|lectern|jukebox|bedrock|ice|leaves/;

/** ponto a `d` blocos à frente e `w` ao lado da base */
const ponto = (c: Pick<Cena, "base" | "f" | "s">, d: number, w: number, y = 0): Vector3 => ({ x: c.base.x + c.f.x * d + c.s.x * w, y: c.base.y + y, z: c.base.z + c.f.z * d + c.s.z * w });
/** posição em relação à base: quanto avançou e quanto está de lado */
function relativo(c: Cena, q: Vector3) {
  const dx = q.x - (c.base.x + 0.5),
    dz = q.z - (c.base.z + 0.5);
  return { d: dx * c.f.x + dz * c.f.z, w: dx * c.s.x + dz * c.s.z };
}
export const comecoDe = (c: Cena): Vector3 => ({ x: c.base.x + 0.5, y: c.base.y, z: c.base.z + 0.5 });

const bloco = (dim: Dimension, q: Vector3): Block | undefined => {
  try {
    return dim.getBlock(q);
  } catch {
    return undefined; // fora do mundo carregado
  }
};
const solido = (b: Block | undefined) => !!b && !b.isAir && !b.isLiquid;
const livre = (b: Block | undefined) => !!b && (b.isAir || b.typeId.startsWith("minecraft:light_block"));
const fonte = (b: Block) => b.typeId === AGUA && b.permutation.getState("liquid_depth") === 0;

/** cabe aqui? devolve os blocos a encher, ou undefined */
function mede(dim: Dimension, c: Pick<Cena, "base" | "f" | "s">, k: Travessia): Block[] | undefined {
  const h = Math.floor(k.largura / 2),
    L = k.comprimento;
  const encher: Block[] = [];
  const chao = (d: number, w: number) => bloco(dim, ponto(c, d, w, -1));
  const vago = (d: number, w: number) => livre(bloco(dim, ponto(c, d, w))) && livre(bloco(dim, ponto(c, d, w, 1)));
  // as duas margens
  for (const d of [0, L + 1]) for (let w = -h; w <= h; w++) if (!solido(chao(d, w)) || !vago(d, w)) return undefined;
  for (let d = 1; d <= L; d++)
    for (let w = -h; w <= h; w++) {
      const b = chao(d, w);
      const q = ponto(c, d, w, -1);
      if (!b || !vago(d, w) || emCenario(dim, q) || temporario(dim, q)) return undefined;
      if (fonte(b)) continue;
      // o tanque precisa de fundo, e nada de valor vira água
      if (!solido(b) || INTOCAVEL.test(b.typeId) || !solido(bloco(dim, ponto(c, d, w, -2)))) return undefined;
      encher.push(b);
    }
  // água que a missão põe tem de ficar presa pelos lados; um lago de verdade já se segura
  if (encher.length) {
    for (let d = 1; d <= L; d++) for (const w of [-h - 1, h + 1]) if (!solido(chao(d, w))) return undefined;
  }
  return encher;
}

function acha(t: Tentativa<Travessia>): { cena: Cena; encher: Block[] } | undefined {
  const v = t.frente;
  const f0 = Math.abs(v.x) > Math.abs(v.z) ? { x: Math.sign(v.x), z: 0 } : { x: 0, z: Math.sign(v.z) || 1 };
  const o = { x: Math.floor(t.origem.x), y: Math.floor(t.origem.y + 0.1), z: Math.floor(t.origem.z) };
  for (const f of [f0, { x: -f0.z, z: f0.x }, { x: f0.z, z: -f0.x }, { x: -f0.x, z: -f0.z }]) {
    const s = { x: -f.z, z: f.x };
    for (const d0 of [1, 3, 6])
      for (const lado of [0, -3, 3])
        for (const dy of [0, -1, 1]) {
          const base = { x: o.x + f.x * d0 + s.x * lado, y: o.y + dy, z: o.z + f.z * d0 + s.z * lado };
          const encher = mede(t.dim, { base, f, s }, t.missao.config);
          if (encher) return { cena: { base, f, s, celulas: encher.map((b) => ({ x: b.x, y: b.y, z: b.z })) }, encher };
        }
  }
  return undefined;
}

export const TRAVESSIA: Molde<Travessia> = {
  id: "travessia",
  vagas: 6,
  dura: 20 * 240,
  raio: 32,
  prepara(t) {
    const achado = acha(t);
    if (!achado) return "Aqui não há um trecho plano e aberto para a travessia. Tente num pátio.";
    if (achado.encher.length && !poeCenario(achado.encher, AGUA, t.missao.molde.dura + 100)) return "Há magia demais solta por aqui. Tente daqui a pouco.";
    t.m.cena = achado.cena;
    return undefined;
  },
  chega(t, q) {
    const c: Cena = t.m.cena;
    const fim = ponto(c, t.missao.config.comprimento + 1, 0);
    q.p.teleport(comecoDe(c), { facingLocation: { x: fim.x + 0.5, y: fim.y + 1, z: fim.z + 0.5 } });
  },
  etapas: [
    {
      texto: "Atravesse a água até a outra margem, congelando o caminho. Cair devolve ao começo.",
      meta: 1,
      passo(t, q, s) {
        const c: Cena = t.m.cena;
        const L = t.missao.config.comprimento,
          h = Math.floor(t.missao.config.largura / 2);
        const { d, w } = relativo(c, s.pos);
        const sobre = d > 0.5 && d < L + 0.5 && Math.abs(w) <= h + 0.5;
        if (sobre && s.pos.y < c.base.y + 0.6 && (s.naAgua || s.pos.y < c.base.y - 0.4)) {
          q.m.meio = false;
          q.p.teleport(comecoDe(c), { keepVelocity: false });
          return diz(t, "§bMolhou. De volta ao começo.", q);
        }
        if (d <= 0.5) q.m.meio = false;
        // só vale quem passou do meio por cima do gelo
        if (sobre && d >= (L + 1) / 2 && Math.abs(s.pos.y - c.base.y) < 0.6 && s.bloco({ x: s.pos.x, y: c.base.y - 1, z: s.pos.z }) === GELO) q.m.meio = true;
        if (d >= L + 0.5 && Math.abs(w) <= h + 1.5 && Math.abs(s.pos.y - c.base.y) < 1.6) {
          if (q.m.meio) soma(t);
          else diz(t, "§7Pela água, não pela margem.", q);
        }
      },
    },
  ],
  limpa(t) {
    const c: Cena | undefined = t.m.cena;
    if (!c?.celulas.length) return;
    const L = t.missao.config.comprimento,
      h = Math.floor(t.missao.config.largura / 2);
    // ninguém fica dentro do chão que volta
    try {
      for (const e of t.dim.getEntities({ location: comecoDe(c), maxDistance: L + 8 })) {
        const { d, w } = relativo(c, e.location);
        if (d > 0.3 && d < L + 0.7 && Math.abs(w) <= h + 0.8 && e.location.y < c.base.y - 0.05 && e.location.y > c.base.y - 2) e.teleport({ x: e.location.x, y: c.base.y, z: e.location.z });
      }
    } finally {
      tiraCenario(t.dim, c.celulas);
    }
  },
};

registraMissao<Travessia>({
  id: "trilha_gelo",
  nome: "A outra margem",
  pede: "O gelo só aparece para quem não para no meio. Atravesse.",
  fim: "Do outro lado. Sem molhar os pés.",
  molde: TRAVESSIA,
  config: { largura: 5, comprimento: 10 },
  magia: "trilha_gelo",
});
