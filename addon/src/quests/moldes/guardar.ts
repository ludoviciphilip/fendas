/**
 * Molde GUARDAR: manter de pé algo que as ameaças (ou o cansaço) querem derrubar. Nada se fere: o que chega só faz a leva
 * recomeçar.
 *  "cristal"    ecos vêm de todos os lados e a explosão precisa pegar mais de um de uma vez;
 *  "porta"      uma coluna de ecos marcha para a porta; o que a magia tocar se desfaz;
 *  "sineiro"    a bênção na hora em que os braços dele fraquejam, nem antes nem depois;
 *  "peregrino"  travessia por trechos: ficar do lado de onde vem a pedra e amparar antes que caia.
 */
import { Entity, Player, system } from "@minecraft/server";
import { feridoNaAula } from "../../magia/aula";
import { Molde, Participante, Tentativa, diz, soma } from "../etapas";
import { P3, SEM_LUGAR, acertou, acha, area, boneco, brilho, golpes, lider, meio, mira, molde, move, plano, poe, ponto, quadro, relativo, some, tira, toca, volta } from "./comum";

export type Guardar =
  | { modo: "cristal"; texto: string; levas: number[]; distancia: number; passo: number; juntos: number }
  | { modo: "porta"; texto: string; levas: number[]; comprimento: number; passo: number; peca?: string; falas?: { vem: string; chegou: string } }
  | ({ modo: "sineiro"; texto: string; vezes: number; espera: number; janela: number; alcance: number } & Apoiado)
  | ({ modo: "peregrino"; texto: string; trechos: number; espera: number; janela: number; alcance: number } & Apoiado);

/** quem se protege e o que se ouve, no lugar do sineiro e do peregrino */
export interface Apoiado {
  quem?: string;
  figura?: string;
  peca?: string;
  falas?: { aviso: string; cedo: string; cedeu: string };
}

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
  if (k.modo === "porta" && !poe(t, [-1, 0, 1].map((w) => ponto(c, { d: 0, w })), k.peca ?? "minecraft:dark_oak_fence")) return SEM_LUGAR;
  if (k.modo === "sineiro") {
    if (!poe(t, [ponto(c, { d: 4, w: 0, y: 2 })], k.peca ?? "minecraft:bell")) return SEM_LUGAR;
    t.m.npc = boneco(t, meio(ponto(c, { d: 4, w: 0 })), k.quem ?? "§eSineiro", k.figura ?? "fendas:npc");
  }
  if (k.modo === "peregrino") {
    for (let d = 3; d <= k.trechos * 3; d += 3) if (!poe(t, [ponto(c, { d, w: 0 })], "minecraft:brown_carpet")) return SEM_LUGAR;
    t.m.npc = boneco(t, meio(ponto(c, { d: 0, w: 0 })), k.quem ?? "§ePeregrino", k.figura ?? "fendas:npc");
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
  diz(t, k.modo === "porta" ? (k.falas?.vem ?? "§eVêm pela frente da porta.") : "§eVêm de todos os lados.");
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
      diz(t, k.modo === "porta" ? (k.falas?.chegou ?? "§7Chegaram à porta. A leva recomeça.") : "§7Tocaram o cristal. A leva recomeça.");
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
    volta(t, k.falas?.cedeu ?? (k.modo === "sineiro" ? "§7Os braços dele cederam. O sino perde um toque." : "§7A pedra caiu perto. Ele recua um trecho."));
  } else if (agora >= (t.m.em ??= agora + k.espera)) {
    t.m.aviso = agora;
    if (k.modo === "sineiro") {
      diz(t, k.falas?.aviso ?? "§eAs mãos dele tremem.");
      toca(t, "mob.villager.no", npc.location, 0.7);
    } else {
      t.m.lado = Math.random() < 0.5 ? -1 : 1;
      diz(t, `${k.falas?.aviso ?? "§eUma pedra estala à"} ${t.m.lado > 0 ? "direita" : "esquerda"}.`);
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
        return diz(t, k.falas?.cedo ?? "§7Cedo demais: a bênção se gasta antes da hora.", q);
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

// ---------------- o bicho ferido ----------------
type Vida = { currentValue: number; effectiveMax: number; setCurrentValue(v: number): boolean };
const vida = (e: Entity) => e.getComponent("minecraft:health") as unknown as Vida;
/** o bicho que o Dom da Vida pode curar, por pessoa, enquanto a lição dura */
const feridoDe = new Map<string, Entity>();
let curaLigada = false;
function ligaCura() {
  if (curaLigada) return;
  curaLigada = true;
  // em cima do que a Abadia já faz (aula do Dom da Vida)
  const antes = feridoNaAula.f;
  feridoNaAula.f = (p) => {
    const e = feridoDe.get(p.id);
    return e?.isValid && plano(e.location, p.location) <= 8 ? e : antes?.(p);
  };
}
const RAIZES: P3[] = [{ d: 8, w: -4 }, { d: 9, w: 3 }, { d: 6, w: 5 }];

/** curar o bicho e levá-lo ao círculo, um de cada vez; a vida dada volta a quem a deu */
export function ferido(k: { texto: string; nome: string; vezes: number; alcance: number }): Molde {
  const devolve = (q: Participante) => {
    feridoDe.delete(q.id);
    if (!q.m.vida || !q.p.isValid) return;
    const h = vida(q.p);
    if (h.currentValue > 0 && h.currentValue < q.m.vida) h.setCurrentValue(Math.min(h.effectiveMax, q.m.vida));
    q.m.vida = 0;
  };
  return molde({
    id: "guardar",
    texto: k.texto,
    meta: k.vezes * 2,
    monta(t) {
      ligaCura();
      if (!acha(t, { chao: [...area(0, 2, -1, 1), ...RAIZES] })) return SEM_LUGAR;
    },
    sai: (_t, q) => devolve(q),
    limpa(t) {
      for (const q of t.gente.values()) devolve(q);
    },
    usou(t, q) {
      const e: Entity | undefined = t.m.bicho;
      if (!e?.isValid || Math.floor(t.n) % 2) return;
      if (plano(q.p.location, e.location) > k.alcance) return diz(t, "§7Longe demais: chegue mais perto dele.", q);
      q.m.devolver = system.currentTick + 16;
      t.m.fugiu = false;
      acertou(t, e.location);
      soma(t);
      diz(t, "§aEle levanta. Leve-o até o círculo, sem correr demais.");
    },
    passo(t, q, s) {
      if (t.n >= k.vezes * 2) return;
      const c = quadro(t),
        circulo = meio(ponto(c, { d: 1, w: 0 })),
        i = Math.floor(t.n / 2);
      if (q.m.devolver && s.agora >= q.m.devolver) {
        q.m.devolver = 0;
        devolve(q);
      } else if (!q.m.devolver) q.m.vida = vida(q.p).currentValue;
      let e: Entity | undefined = t.m.bicho;
      if (lider(t, q)) {
        brilho(t, { ...circulo, y: circulo.y + 0.3 }, [0.5, 1, 0.6, 0.9]);
        if (!e?.isValid || t.m.qual !== i) {
          some(t, e);
          e = t.m.bicho = boneco(t, meio(ponto(c, RAIZES[i % RAIZES.length])), k.nome, "minecraft:fox");
          t.m.qual = i;
        }
        if (Math.floor(t.n) % 2 === 0) {
          const h = vida(e);
          if (h && h.currentValue > 4) h.setCurrentValue(4);
          if (s.agora % 80 < 4) toca(t, "mob.fox.hurt", e.location, 1.2);
        }
      }
      if (!e?.isValid) return;
      if (Math.floor(t.n) % 2 === 0) {
        feridoDe.set(q.id, e);
        return;
      }
      feridoDe.delete(q.id);
      const d = plano(e.location, s.pos);
      // vai atrás de quem cuidou, sem pular ninguém
      if (d > 2 && d < 8) {
        const passo = Math.min(0.7, d - 2);
        move(t, e, { x: e.location.x + ((s.pos.x - e.location.x) / d) * passo, y: circulo.y, z: e.location.z + ((s.pos.z - e.location.z) / d) * passo });
      }
      if (plano(e.location, circulo) <= 1.6) {
        acertou(t, circulo);
        soma(t);
      }
    },
  });
}

// ---------------- a cozinha da Taboa ----------------
export interface Prato {
  d: number;
  w: number;
  bloco: string;
  /** como se defende: ficar ao lado, abaixar junto, encarar o sapo, pular junto, ou fazer cócegas na barriga cheia */
  como: "guarda" | "abaixar" | "encarar" | "pular" | "cocegas";
  aviso: string;
  salvo: string;
  comeu: string;
}
/** clipes do sapo (docs/MAGIA.md) */
const SAPO = { parado: 0, pulo: 2, lingua: 3, engole: 4, cheio: 5, cospe: 6 };
const PULO = 16,
  OLHA = 100;

export function cozinha(k: { texto: string; nome: string; pratos: Prato[] }): Molde {
  const onde = (t: Tentativa, p: Prato) => meio(ponto(quadro(t), p));
  const pose = (t: Tentativa, estado: number, lingua = 0) => {
    const e: Entity = t.m.sapo;
    if (!e?.isValid) return;
    e.setProperty("fendas:estado", estado);
    e.setProperty("fendas:lingua", Math.max(0, Math.min(9, lingua)));
  };
  const vai = (t: Tentativa, fase: string) => {
    t.m.fase = fase;
    t.m.desde = system.currentTick;
  };
  return molde({
    id: "guardar",
    texto: k.texto,
    meta: k.pratos.length,
    monta(t) {
      if (!acha(t, { chao: [{ d: 0, w: 0 }, ...area(3, 9, -5, 5)] })) return SEM_LUGAR;
      for (const p of k.pratos) if (!poe(t, [ponto(quadro(t), p)], p.bloco)) return SEM_LUGAR;
      t.m.sapo = boneco(t, meio(ponto(quadro(t), { d: 9, w: 0 })), k.nome, "fendas:sapo_brejo");
      vai(t, "nova");
    },
    passo(t, q, s) {
      if (t.n >= k.pratos.length) return;
      const p = k.pratos[Math.floor(t.n)],
        alvo = onde(t, p);
      const abaixou = s.agachado && !q.m.abaixado;
      q.m.abaixado = s.agachado;
      let sapo: Entity = t.m.sapo;
      if (!sapo.isValid) {
        if (!lider(t, q)) return;
        sapo = t.m.sapo = boneco(t, meio(ponto(quadro(t), { d: 9, w: 0 })), k.nome, "fendas:sapo_brejo");
        vai(t, "nova");
      }
      const t0 = s.agora - t.m.desde;
      // o jeito de defender conta a cada pessoa, a qualquer momento enquanto ele olha
      if (t.m.fase === "olha") {
        const perto = plano(s.pos, alvo) <= 2.2;
        if (p.como === "guarda" && plano(s.pos, alvo) <= 1.6 && t0 > OLHA - 12) t.m.salvo = true;
        if (p.como === "abaixar" && perto && s.agachado) t.m.salvo = true;
        if (p.como === "pular" && perto && !s.noChao) t.m.salvo = true;
        if (p.como === "encarar") {
          q.m.encara = mira(q.p, { ...sapo.location, y: sapo.location.y + 0.6 }, 16, 9) ? (q.m.encara ?? 0) + 4 : 0;
          if (q.m.encara >= 40) t.m.salvo = true;
        }
      }
      if (t.m.fase === "cheio" && abaixou && plano(s.pos, sapo.location) <= 2.2) {
        t.m.cocegas = (t.m.cocegas ?? 0) + 1;
        toca(t, "mob.frog.ambient", sapo.location, 1.6);
        diz(t, ["§aEle segura o riso.", "§aEle está quase.", "§a§lBLEEEERGH!"][Math.min(2, t.m.cocegas - 1)]);
      }
      if (!lider(t, q)) return;
      const lugar = { x: alvo.x, y: alvo.y, z: alvo.z };
      // ele para a dois blocos do que quer
      const c = quadro(t);
      lugar.x += c.f.x * 2;
      lugar.z += c.f.z * 2;
      const vira = () => sapo.setRotation({ x: 0, y: (Math.atan2(-(alvo.x - sapo.location.x), alvo.z - sapo.location.z) * 180) / Math.PI });
      switch (t.m.fase) {
        case "nova":
          t.m.de = { ...sapo.location };
          t.m.salvo = false;
          t.m.cocegas = 0;
          q.m.encara = 0;
          vai(t, "pulo");
          pose(t, SAPO.pulo);
          toca(t, "mob.frog.jump_to_block", sapo.location, 0.7);
          break;
        case "pulo": {
          const f = Math.min(1, t0 / PULO);
          move(t, sapo, { x: t.m.de.x + (lugar.x - t.m.de.x) * f, y: lugar.y + Math.sin(f * Math.PI), z: t.m.de.z + (lugar.z - t.m.de.z) * f });
          vira();
          if (f < 1) break;
          if (p.como === "cocegas") {
            // este ele engole antes de alguém piscar
            tira(t, ponto(c, p));
            vai(t, "cheio");
            pose(t, SAPO.cheio);
            toca(t, "mob.frog.eat", sapo.location, 0.5);
          } else {
            vai(t, "olha");
            pose(t, SAPO.parado);
          }
          diz(t, p.aviso);
          break;
        }
        case "olha":
          vira();
          brilho(t, { ...alvo, y: alvo.y + 1.3 }, [1, 0.45, 0.55, 0.9]);
          if (t0 % 30 < 4) toca(t, "mob.frog.ambient", sapo.location, 0.8, 0.6);
          if (t0 < OLHA) break;
          vai(t, "lingua");
          pose(t, SAPO.lingua, plano(sapo.location, alvo));
          toca(t, "mob.frog.tongue", sapo.location, 0.6);
          break;
        case "lingua":
          if (t0 < 12) break;
          if (t.m.salvo) {
            pose(t, SAPO.parado);
            diz(t, p.salvo);
            acertou(t, alvo);
            vai(t, "nova");
            soma(t);
          } else {
            tira(t, ponto(c, p));
            pose(t, SAPO.engole);
            diz(t, p.comeu);
            vai(t, "comeu");
          }
          break;
        case "comeu":
          if (t0 < 40) break;
          pose(t, SAPO.cospe);
          toca(t, "random.burp", sapo.location, 0.7);
          poe(t, [ponto(c, p)], p.bloco);
          vai(t, "nova");
          volta(t, "§7Ele devolve, todo babado, e vai atrás da anterior.");
          break;
        case "cheio":
          if (t.m.cocegas >= 3) {
            pose(t, SAPO.cospe);
            toca(t, "random.burp", sapo.location, 0.6);
            poe(t, [ponto(c, p)], p.bloco);
            diz(t, p.salvo);
            soma(t);
          } else if (t0 > 600) {
            pose(t, SAPO.cospe);
            poe(t, [ponto(c, p)], p.bloco);
            vai(t, "nova");
            diz(t, p.comeu);
          }
          break;
      }
    },
  });
}
