/**
 * Molde TRAVESSIA: atravessar a água congelando o caminho com a magia emprestada. A missão traz o próprio obstáculo:
 * usa a água que houver no lugar ou monta um tanque no chão, e devolve os blocos no fim. Cair leva de volta ao começo,
 * sem dano. Serve de exemplo para os outros moldes (docs/MISSOES.md).
 */
import { Block, BlockPermutation, Dimension, Vector3, system } from "@minecraft/server";
import { emCenario, poeCenario, temporario, tiraCenario } from "../../magia/temporarios";
import { Molde, Participante, Sinais, Tentativa, diz, registraMissao, soma } from "../etapas";
import { P3, SEM_LUGAR, acertou, acha as achaLivre, area, bloco, brilho, lider, meio, molde, poe, ponto, quadro, relativo, tira, toca } from "./comum";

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
const celula = (c: Pick<Cena, "base" | "f" | "s">, d: number, w: number, y = 0): Vector3 => ({ x: c.base.x + c.f.x * d + c.s.x * w, y: c.base.y + y, z: c.base.z + c.f.z * d + c.s.z * w });
export const comecoDe = (c: Cena): Vector3 => ({ x: c.base.x + 0.5, y: c.base.y, z: c.base.z + 0.5 });

const solido = (b: Block | undefined) => !!b && !b.isAir && !b.isLiquid;
const livre = (b: Block | undefined) => !!b && (b.isAir || b.typeId.startsWith("minecraft:light_block"));
const fonte = (b: Block) => b.typeId === AGUA && b.permutation.getState("liquid_depth") === 0;

/** cabe aqui? devolve os blocos a encher, ou undefined */
function mede(dim: Dimension, c: Pick<Cena, "base" | "f" | "s">, k: Travessia): Block[] | undefined {
  const h = Math.floor(k.largura / 2),
    L = k.comprimento;
  const encher: Block[] = [];
  const chao = (d: number, w: number) => bloco(dim, celula(c, d, w, -1));
  const vago = (d: number, w: number) => livre(bloco(dim, celula(c, d, w))) && livre(bloco(dim, celula(c, d, w, 1)));
  // as duas margens
  for (const d of [0, L + 1]) for (let w = -h; w <= h; w++) if (!solido(chao(d, w)) || !vago(d, w)) return undefined;
  for (let d = 1; d <= L; d++)
    for (let w = -h; w <= h; w++) {
      const b = chao(d, w);
      const q = celula(c, d, w, -1);
      if (!b || !vago(d, w) || emCenario(dim, q) || temporario(dim, q)) return undefined;
      if (fonte(b)) continue;
      // o tanque precisa de fundo, e nada de valor vira água
      if (!solido(b) || INTOCAVEL.test(b.typeId) || !solido(bloco(dim, celula(c, d, w, -2)))) return undefined;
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
    const fim = celula(c, t.missao.config.comprimento + 1, 0);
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

// ---------------- travessias sem água: o obstáculo montado no ar ou em portas ----------------
export type NoAr =
  /** duas margens altas e nada no meio */
  | { modo: "vao"; texto: string; vao: number }
  /** degraus soltos, um mais alto que o outro */
  | { modo: "degraus"; texto: string; degraus: P3[] }
  /** grades com passagem em lados diferentes, que se abrem com a magia e fecham uma depois da outra */
  | { modo: "portas"; texto: string; portas: { d: number; w: number }[]; tempo: number; intervalo: number };

const ALTO = 3;
const placa = (d0: number, d1: number, y: number, w0 = -1, w1 = 1): P3[] => area(d0, d1, w0, w1).map((p) => ({ ...p, y }));

function montaNoAr(t: Tentativa, k: NoAr): string | undefined {
  if (k.modo === "portas") {
    const fim = k.portas[k.portas.length - 1].d + 2;
    if (!achaLivre(t, { chao: area(0, fim, -2, 2) })) return SEM_LUGAR;
    fecha(t, k);
    return undefined;
  }
  const blocos =
    k.modo === "vao"
      ? [...placa(0, 1, ALTO - 1), ...placa(k.vao + 2, k.vao + 3, ALTO - 1)]
      : [...placa(0, 1, 0), ...k.degraus.flatMap((p) => area(p.d - 1, p.d + 1, p.w - 1, p.w + 1).map((q) => ({ ...q, y: p.y! - 1 })))];
  const altura = k.modo === "vao" ? ALTO + 2 : Math.max(...k.degraus.map((p) => p.y!)) + 2;
  const fundo = k.modo === "vao" ? k.vao + 3 : Math.max(...k.degraus.map((p) => p.d)) + 1;
  const lado = k.modo === "vao" ? 1 : Math.max(1, ...k.degraus.map((p) => Math.abs(p.w) + 1));
  const ar: P3[] = [];
  for (let y = 0; y <= altura; y++) ar.push(...placa(0, fundo, y, -lado, lado));
  if (!achaLivre(t, { ar })) return SEM_LUGAR;
  const c = quadro(t);
  return poe(t, blocos.map((p) => ponto(c, p)), k.modo === "vao" ? "minecraft:deepslate_tiles" : "minecraft:chiseled_deepslate") ? undefined : SEM_LUGAR;
}

const grade = (t: Tentativa, p: { d: number; w: number }) => [0, 1].flatMap((y) => [-2, -1, 0, 1, 2].map((w) => ({ ...ponto(quadro(t), { d: p.d, w, y }), vao: w === p.w })));
/** fecha a grade inteira (a passagem volta a ser grade) */
function fecha(t: Tentativa, k: Extract<NoAr, { modo: "portas" }>, i?: number) {
  for (const p of i === undefined ? k.portas : [k.portas[i]]) for (const g of grade(t, p)) poe(t, [g], "minecraft:iron_bars");
}
function abre(t: Tentativa, p: { d: number; w: number }) {
  for (const g of grade(t, p)) if (g.vao) tira(t, g);
}

function passoNoAr(t: Tentativa, q: Participante, s: Sinais, k: NoAr) {
  const c = quadro(t);
  const r = relativo(c, s.pos);
  if (k.modo === "vao") {
    if (s.pos.y < c.base.y + ALTO - 1.2 && r.d > 1) return cai(t, q, meio(ponto(c, { d: 0, w: 0, y: ALTO })), "§7Caiu no vão. De volta à margem.");
    if (s.noChao && r.d >= k.vao + 1.4 && Math.abs(r.w) <= 1.6 && Math.abs(r.y - ALTO) < 0.6) q.m.fim = true;
  } else if (k.modo === "degraus") {
    const i = q.m.degrau ?? 0,
      p = k.degraus[i];
    if (!p) return;
    const de = i ? k.degraus[i - 1] : { d: 0, w: 0, y: 1 };
    // rede de segurança: quem despenca do último degrau pousa de leve e volta a ele
    if (r.y < de.y! - 1.5) {
      q.p.addEffect("slow_falling", 40, { showParticles: false });
      return cai(t, q, meio(ponto(c, de)), "§7Caiu. De volta ao último degrau.");
    }
    brilho(t, { ...meio(ponto(c, p)), y: c.base.y + p.y! + 0.6 });
    if (s.noChao && Math.hypot(r.d - p.d, r.w - p.w) <= 1 && Math.abs(r.y - p.y!) < 0.4) {
      q.m.degrau = i + 1;
      acertou(t, s.pos, 1 + i * 0.15);
      if (q.m.degrau === k.degraus.length) q.m.fim = true;
    }
  } else {
    if (lider(t, q) && t.m.fechaEm) {
      k.portas.forEach((p, i) => {
        const em = t.m.fechaEm[i];
        if (!em || s.agora < em) return;
        // ninguém fica preso dentro da grade
        if ([...t.gente.values()].some((x) => Math.abs(relativo(c, x.p.location).d - p.d) < 0.8)) return;
        fecha(t, k, i);
        t.m.fechaEm[i] = 0;
      });
    }
    const i = q.m.porta ?? 0;
    const p = k.portas[i];
    const antes = q.m.d ?? r.d;
    q.m.d = r.d;
    if (p && antes <= p.d && r.d > p.d) {
      if (Math.abs(r.w) <= 2.6) {
        q.m.porta = i + 1;
        acertou(t, s.pos, 1 + i * 0.15);
      } else diz(t, "§7Pela porta, não por fora.", q);
    }
    const fim = k.portas[k.portas.length - 1].d;
    if ((q.m.porta ?? 0) === k.portas.length && r.d >= fim + 0.8) q.m.fim = true;
    else if (t.m.fechaEm && t.m.fechaEm.every((v: number) => !v) && r.d > 1) {
      q.m.porta = 0;
      cai(t, q, meio(ponto(c, { d: 0, w: 0 })), "§7As portas fecharam. Do começo.");
      q.m.d = 0;
    }
  }
  if (q.m.fim && !q.m.contou) {
    q.m.contou = true;
    soma(t);
  }
}
function cai(t: Tentativa, q: Participante, para: Vector3, texto: string) {
  q.p.teleport(para, { keepVelocity: false });
  diz(t, texto, q);
}

export function travessiaNoAr(k: NoAr): Molde {
  return molde({
    id: "travessia",
    texto: k.texto,
    meta: 1,
    monta: (t) => montaNoAr(t, k),
    comeco: k.modo === "vao" ? { d: 0, w: 0, y: ALTO } : { d: 0, w: 0, y: k.modo === "degraus" ? 1 : 0 },
    usou(t) {
      if (k.modo !== "portas") return;
      for (const p of k.portas) abre(t, p);
      t.m.fechaEm = k.portas.map((_, i) => system.currentTick + k.tempo + i * k.intervalo);
      toca(t, "random.door_open", ponto(quadro(t), { d: k.portas[0].d, w: 0 }), 0.8);
    },
    passo: (t, q, s) => passoNoAr(t, q, s, k),
    // o chão da lição some no fim (ou na desistência): quem está em cima desce de leve
    limpa(t) {
      if (k.modo === "portas" || !quadro(t)) return;
      for (const p of t.dim.getPlayers({ location: quadro(t).base, maxDistance: 32 }))
        if (p.location.y > quadro(t).base.y + 0.5) p.addEffect("slow_falling", 100, { showParticles: false });
    },
  });
}

/** pedras soltas sobre o vão: quem demora em cima afunda; a lanterna espera na outra margem */
export function boias(k: { texto: string; pedras: { d: number; w: number }[]; peso: number; volta: number }): Molde {
  const fundo = k.pedras[k.pedras.length - 1].d + 3;
  const margem = { d: fundo, w: k.pedras[k.pedras.length - 1].w };
  return molde({
    id: "travessia",
    texto: k.texto,
    meta: 1,
    comeco: { d: 0, w: 0, y: ALTO },
    monta(t) {
      const lado = Math.max(2, ...k.pedras.map((p) => Math.abs(p.w) + 1));
      const ar: P3[] = [];
      for (let y = 0; y <= ALTO + 2; y++) ar.push(...placa(0, fundo + 1, y, -lado, lado));
      if (!achaLivre(t, { ar })) return SEM_LUGAR;
      const c = quadro(t);
      const blocos = [...placa(0, 1, ALTO - 1), ...placa(fundo - 1, fundo + 1, ALTO - 1, margem.w - 1, margem.w + 1), ...k.pedras.map((p) => ({ ...p, y: ALTO - 1 }))];
      if (!poe(t, blocos.map((p) => ponto(c, p)), "minecraft:spruce_planks")) return SEM_LUGAR;
      if (!poe(t, [ponto(c, { d: fundo + 1, w: margem.w, y: ALTO })], "minecraft:lantern")) return SEM_LUGAR;
    },
    passo(t, q, s) {
      const c = quadro(t),
        r = relativo(c, s.pos);
      t.m.pedras ??= k.pedras.map(() => ({ desde: 0, some: 0 }));
      if (lider(t, q)) {
        k.pedras.forEach((p, i) => {
          const x = t.m.pedras[i];
          if (x.some && s.agora >= x.some + k.volta) {
            if (poe(t, [ponto(c, { ...p, y: ALTO - 1 })], "minecraft:spruce_planks")) x.some = x.desde = 0;
          } else if (!x.some && x.desde && s.agora >= x.desde + k.peso) {
            tira(t, ponto(c, { ...p, y: ALTO - 1 }));
            x.some = s.agora;
            toca(t, "random.splash", ponto(c, p), 1.2, 0.6);
          }
        });
        brilho(t, { ...meio(ponto(c, { d: fundo + 1, w: margem.w, y: ALTO })), y: c.base.y + ALTO + 0.8 });
      }
      if (s.pos.y < c.base.y + ALTO - 1.2 && r.d > 1) return cai(t, q, meio(ponto(c, { d: 0, w: 0, y: ALTO })), "§7Tchibum imaginário. De volta à margem.");
      const i = k.pedras.findIndex((p) => Math.hypot(r.d - p.d, r.w - p.w) <= 0.8);
      if (i >= 0 && s.noChao && !t.m.pedras[i].desde) t.m.pedras[i].desde = s.agora;
      if (s.noChao && r.d >= fundo - 0.8 && Math.abs(r.w - margem.w) <= 1.6 && Math.abs(r.y - ALTO) < 0.6 && !q.m.fim) {
        q.m.fim = true;
        acertou(t, s.pos);
        soma(t);
      }
    },
  });
}

/**
 * Um corredor vigiado. "olhos": pedras que abrem os olhos de tempos em tempos; "lanternas": acendem em quem passa.
 * A magia emprestada esconde por alguns segundos; quem é visto volta ao começo, sem dano.
 */
export function vigia(k: { modo: "olhos" | "lanternas"; texto: string; comprimento: number; escondido: number; cada: number; aberto: number }): Molde {
  const L = k.comprimento;
  const postos = Array.from({ length: Math.floor((L - 2) / 3) }, (_, i) => ({ d: 3 + i * 3, w: i % 2 ? 2 : -2 }));
  const luz = (t: Tentativa, i: number, lit: boolean) => bloco(t.dim, ponto(quadro(t), { ...postos[i], y: 1 }))?.setPermutation(BlockPermutation.resolve("minecraft:copper_bulb", { lit } as any));
  return molde({
    id: "travessia",
    texto: k.texto,
    meta: 1,
    monta(t) {
      if (!achaLivre(t, { chao: area(0, L + 1, -2, 2) })) return SEM_LUGAR;
      const c = quadro(t);
      for (const p of postos) {
        if (!poe(t, [ponto(c, p)], k.modo === "olhos" ? "minecraft:polished_blackstone_wall" : "minecraft:dark_oak_fence")) return SEM_LUGAR;
        if (!poe(t, [ponto(c, { ...p, y: 1 })], k.modo === "olhos" ? "minecraft:chiseled_polished_blackstone" : "minecraft:copper_bulb")) return SEM_LUGAR;
      }
    },
    usou(t, q) {
      q.m.ate = system.currentTick + k.escondido;
    },
    passo(t, q, s) {
      const c = quadro(t),
        r = relativo(c, s.pos),
        coberto = s.agora < (q.m.ate ?? 0),
        dentro = r.d > 1.2 && r.d < L - 0.2;
      const volta = (texto: string) => {
        q.m.coberto = false;
        q.m.ate = 0;
        cai(t, q, meio(ponto(c, { d: 0, w: 0 })), texto);
      };
      if (dentro && Math.abs(r.w) > 2.4) return volta("§7Por fora do caminho não vale.");
      if (k.modo === "olhos") {
        const fase = s.agora % k.cada;
        const aberto = fase >= k.cada - k.aberto;
        if (lider(t, q)) {
          if (fase >= k.cada - k.aberto - 24 && fase < k.cada - k.aberto - 20) diz(t, "§eAs pedras vão abrir os olhos.");
          if (aberto) for (const p of postos) brilho(t, { ...meio(ponto(c, p)), y: c.base.y + 2.3 }, [0.4, 1, 0.5, 0.95]);
        }
        if (aberto && dentro) {
          if (!coberto) return volta("§7As pedras viram você. Do começo.");
          q.m.coberto = true;
        }
      } else if (dentro) {
        const i = postos.findIndex((p) => Math.hypot(r.d - p.d, r.w - p.w) <= 2.6);
        if (i >= 0) {
          if (!coberto) {
            luz(t, i, true);
            t.m.apaga = { i, em: s.agora + 30 };
            return volta("§7Uma lanterna acendeu. Do começo.");
          }
          q.m.coberto = true;
        }
      }
      if (lider(t, q) && t.m.apaga && s.agora >= t.m.apaga.em) {
        luz(t, t.m.apaga.i, false);
        t.m.apaga = undefined;
      }
      if (r.d >= L - 0.2 && Math.abs(r.w) <= 2.4 && !q.m.fim) {
        if (!q.m.coberto) return volta(k.modo === "olhos" ? "§7Elas dormiam: assim não conta. Cruze debaixo do olhar." : "§7Assim não conta: passe coberto entre elas.");
        q.m.fim = true;
        acertou(t, s.pos);
        soma(t);
      }
    },
  });
}

registraMissao<Travessia>({
  id: "trilha_gelo",
  nome: "A outra margem",
  pede: "O gelo só aparece para quem não para no meio. Atravesse.",
  fim: "Do outro lado. Sem molhar os pés.",
  molde: TRAVESSIA,
  config: { largura: 5, comprimento: 10 },
  magia: "trilha_gelo",
});
