/**
 * Molde GUARDAR: manter de pé algo que as ameaças (ou o cansaço) querem derrubar. Nada se fere: o que chega só faz a leva
 * recomeçar.
 *  "cristal"    ecos vêm de todos os lados e a explosão precisa pegar mais de um de uma vez;
 *  "porta"      uma coluna de ecos marcha para a porta; o que a magia tocar se desfaz;
 *  "sineiro"    a bênção na hora em que os braços dele fraquejam, nem antes nem depois;
 *  "peregrino"  travessia por trechos: ficar do lado de onde vem a pedra e amparar antes que caia.
 */
import { Entity, system } from "@minecraft/server";
import { Molde, Participante, Tentativa, diz, soma } from "../etapas";
import { SEM_LUGAR, acertou, acha, area, boneco, brilho, golpes, lider, meio, molde, move, plano, poe, ponto, quadro, relativo, some, toca, volta } from "./comum";

export type Guardar =
  | { modo: "cristal"; texto: string; levas: number[]; distancia: number; passo: number; juntos: number }
  | { modo: "porta"; texto: string; levas: number[]; comprimento: number; passo: number }
  | { modo: "sineiro"; texto: string; vezes: number; espera: number; janela: number; alcance: number }
  | { modo: "peregrino"; texto: string; trechos: number; espera: number; janela: number; alcance: number };

interface Vindo {
  e?: Entity;
  d: number;
  w: number;
  /** quando começa a andar */
  em: number;
  morto?: boolean;
}

function monta(t: Tentativa, k: Guardar): string | undefined {
  const chao =
    k.modo === "cristal"
      ? area(-k.distancia, k.distancia, -1, 1).concat(area(-1, 1, -k.distancia, k.distancia))
      : k.modo === "porta"
        ? area(0, k.comprimento, -1, 1)
        : k.modo === "sineiro"
          ? area(0, 4, -2, 2)
          : area(0, k.trechos * 3, -2, 2);
  if (!acha(t, { chao })) return SEM_LUGAR;
  const c = quadro(t);
  if (k.modo === "cristal" && !poe(t, [ponto(c, { d: 0, w: 0 })], "minecraft:amethyst_block")) return SEM_LUGAR;
  if (k.modo === "porta" && !poe(t, [-1, 0, 1].map((w) => ponto(c, { d: 0, w })), "minecraft:dark_oak_fence")) return SEM_LUGAR;
  if (k.modo === "sineiro") {
    if (!poe(t, [ponto(c, { d: 4, w: 0, y: 2 })], "minecraft:bell")) return SEM_LUGAR;
    t.m.npc = boneco(t, meio(ponto(c, { d: 4, w: 0 })), "§eSineiro", "fendas:npc");
  }
  if (k.modo === "peregrino") {
    for (let d = 3; d <= k.trechos * 3; d += 3) if (!poe(t, [ponto(c, { d, w: 0 })], "minecraft:brown_carpet")) return SEM_LUGAR;
    t.m.npc = boneco(t, meio(ponto(c, { d: 0, w: 0 })), "§ePeregrino", "fendas:npc");
  }
}

function leva(t: Tentativa, k: Extract<Guardar, { modo: "cristal" | "porta" }>) {
  const i = Math.floor(t.n);
  for (const v of (t.m.vindos ?? []) as Vindo[]) some(t, v.e);
  t.m.leva = i;
  const agora = system.currentTick;
  const lados = [[1, 0], [0, 1], [-1, 0], [0, -1]];
  const giro = Math.floor(Math.random() * 4);
  t.m.vindos = Array.from({ length: k.levas[i] }, (_, j) => {
    if (k.modo === "porta") return { d: k.comprimento, w: (j % 3) - 1, em: agora + 60 + j * 30 } as Vindo;
    const [d, w] = lados[(giro + j) % 4];
    // saem em tempos diferentes: chega a hora em que dois estão juntos ao alcance
    return { d: d * k.distancia, w: w * k.distancia, em: agora + 60 + Math.floor(j / 2) * 40 + (j % 2) * 8 } as Vindo;
  });
  diz(t, k.modo === "porta" ? "§eVêm pela frente da porta." : "§eVêm de todos os lados.");
}

function marcha(t: Tentativa, k: Extract<Guardar, { modo: "cristal" | "porta" }>) {
  if (t.m.leva !== Math.floor(t.n)) leva(t, k);
  const c = quadro(t);
  for (const v of t.m.vindos as Vindo[]) {
    if (v.morto || system.currentTick < v.em) continue;
    if (!v.e?.isValid) v.e = boneco(t, meio(ponto(c, { d: v.d, w: v.w })), "§dEco");
    if (k.modo === "porta") v.d -= k.passo;
    else {
      const n = Math.hypot(v.d, v.w);
      v.d -= (v.d / n) * k.passo;
      v.w -= (v.w / n) * k.passo;
    }
    move(t, v.e, meio(ponto(c, { d: v.d, w: v.w })));
    if (k.modo === "porta" ? v.d <= 1 : Math.hypot(v.d, v.w) <= 1.2) {
      toca(t, "mob.zombie.wood", meio(ponto(c, { d: 0, w: 0 })), 0.8);
      diz(t, k.modo === "porta" ? "§7Chegaram à porta. A leva recomeça." : "§7Tocaram o cristal. A leva recomeça.");
      t.m.leva = -1;
      return;
    }
  }
}

function ecosFeridos(t: Tentativa, k: Extract<Guardar, { modo: "cristal" | "porta" }>, q: Participante) {
  const gs: Set<string> = (t.m.acertos ??= new Set<string>());
  for (const g of golpes(t, q)) if (!g.fisico) {
    if (!gs.size) t.m.desde = system.currentTick;
    gs.add(g.alvo);
  }
  if (!gs.size || system.currentTick - t.m.desde < 4) return;
  const vivos = ((t.m.vindos ?? []) as Vindo[]).filter((v) => !v.morto);
  const pegos = vivos.filter((v) => v.e && gs.has(v.e.id));
  gs.clear();
  if (k.modo === "cristal" && pegos.length < Math.min(k.juntos, vivos.length)) return diz(t, "§7Um só não basta: a explosão tem de pegar um grupo.");
  for (const v of pegos) {
    v.morto = true;
    if (v.e) acertou(t, v.e.location);
    some(t, v.e);
  }
  if (pegos.length && ((t.m.vindos ?? []) as Vindo[]).every((v) => v.morto)) soma(t);
}

/** sineiro e peregrino: um aviso, e a bênção dentro dele */
function apoio(t: Tentativa, k: Extract<Guardar, { modo: "sineiro" | "peregrino" }>) {
  const c = quadro(t),
    agora = system.currentTick,
    npc: Entity = t.m.npc;
  if (t.m.aviso) {
    brilho(t, { ...npc.location, y: npc.location.y + 2.3 }, [1, 0.4, 0.3, 0.9]);
    if (agora < t.m.aviso + k.janela) return;
    t.m.aviso = 0;
    t.m.em = agora + k.espera;
    volta(t, k.modo === "sineiro" ? "§7Os braços dele cederam. O sino perde um toque." : "§7A pedra caiu perto. Ele recua um trecho.");
  } else if (agora >= (t.m.em ??= agora + k.espera)) {
    t.m.aviso = agora;
    if (k.modo === "sineiro") {
      diz(t, "§eAs mãos dele tremem.");
      toca(t, "mob.villager.no", npc.location, 0.7);
    } else {
      t.m.lado = Math.random() < 0.5 ? -1 : 1;
      diz(t, `§eUma pedra estala à ${t.m.lado > 0 ? "direita" : "esquerda"} da ponte.`);
      toca(t, "dig.stone", meio(ponto(c, { d: t.n * 3, w: t.m.lado * 3, y: 2 })), 0.6, 1.5);
    }
  }
  if (k.modo === "peregrino") move(t, npc, meio(ponto(c, { d: Math.floor(t.n) * 3, w: 0 })));
}

export function guardar(k: Guardar): Molde {
  const meta = k.modo === "cristal" || k.modo === "porta" ? k.levas.length : k.modo === "sineiro" ? k.vezes : k.trechos;
  return molde({
    id: "guardar",
    texto: k.texto,
    meta,
    monta: (t) => monta(t, k),
    comeco: k.modo === "cristal" ? { d: -1, w: -1 } : k.modo === "porta" ? { d: 2, w: 0 } : { d: 1, w: 1 },
    usou(t, q) {
      if (k.modo !== "sineiro" && k.modo !== "peregrino") return;
      const npc: Entity = t.m.npc;
      if (plano(q.p.location, npc.location) > k.alcance) return diz(t, "§7Longe demais: ele não sente a bênção.", q);
      if (!t.m.aviso) {
        t.m.em = system.currentTick + k.espera;
        return diz(t, "§7Cedo demais: a bênção se gasta antes da hora.", q);
      }
      if (k.modo === "peregrino" && Math.sign(relativo(quadro(t), q.p.location).w) !== t.m.lado) return diz(t, "§7Fique entre ele e a pedra, e ampare de novo.", q);
      t.m.aviso = 0;
      t.m.em = system.currentTick + k.espera;
      if (k.modo === "sineiro") toca(t, "block.bell.hit", npc.location, 0.8, 2);
      else acertou(t, npc.location);
      soma(t);
    },
    passo(t, q) {
      if (k.modo === "cristal" || k.modo === "porta") {
        ecosFeridos(t, k, q);
        if (lider(t, q) && t.n < meta) marcha(t, k);
      } else if (lider(t, q)) apoio(t, k);
    },
  });
}
