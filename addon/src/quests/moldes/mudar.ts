/**
 * Molde MUDAR: alterar o lugar com a magia emprestada. Quatro jeitos:
 *  "pecas"  peças que a magia muda quando se olha para elas (livre, em ordem ou só aos pares);
 *  "levar"  bonecos-peso que se levam, sem tocar, até o prato da mesma cor;
 *  "luz"    de um espelho ao outro, até o fundo;
 * A dificuldade é entender de onde, para onde e em que ordem. Errar desfaz pouco.
 */
import { Entity, Vector3 } from "@minecraft/server";
import { sustentando } from "../../magia/conjuracao";
import { Molde, Participante, Tentativa, diz, soma } from "../etapas";
import { P3, SEM_LUGAR, acertou, acha, area, bloco, boneco, brilho, dist, estado, lider, meio, mira, molde, plano, poe, ponto, quadro, relativo, toca, troca, volta } from "./comum";

export interface Item extends P3 {
  nome: string;
  bloco: string;
  estados?: Record<string, boolean | number | string>;
  /** como fica depois */
  depois: string;
  depoisEstados?: Record<string, boolean | number | string>;
  /** mesmo número: só mudam juntas, num lançamento */
  par?: number;
  /** quantos lançamentos a peça pede */
  vezes?: number;
  /** só depois de tantas mudanças */
  apos?: number;
  /** só vale lançando deste lado do cenário (-1 esquerda, 1 direita) */
  lado?: number;
}
export interface Peso {
  nome: string;
  prato: P3;
  de: P3;
  tapete: string;
}
export type Mudar =
  | { modo: "pecas"; texto: string; itens: Item[]; ordem?: boolean; alcance: number; graus: number; leste?: boolean; comeco?: P3; continua?: boolean }
  | { modo: "levar"; texto: string; pesos: Peso[] }
  | { modo: "luz"; texto: string; espelhos: P3[]; fundo: P3 };

const total = (k: Mudar) => (k.modo === "pecas" ? k.itens.reduce((n, i) => n + (i.vezes ?? 1), 0) : k.modo === "levar" ? k.pesos.length : k.espelhos.length);

function montaPecas(t: Tentativa, k: Extract<Mudar, { modo: "pecas" }>) {
  const c = k.comeco ?? { d: 0, w: 0 };
  if (!acha(t, { chao: [c, { d: c.d + 1, w: c.w }], ar: k.itens, leste: k.leste })) return SEM_LUGAR;
  // peça que já está no lugar (a água do verão) não se monta nem se troca
  for (const i of k.itens) if (!(i.bloco === i.depois && bloco(t.dim, ponto(quadro(t), i))?.typeId === i.bloco) && !poe(t, [ponto(quadro(t), i)], i.bloco, i.estados)) return SEM_LUGAR;
  t.m.feito = k.itens.map(() => 0);
}

/** peças na mira, da mais centrada para a menos */
function naMira(t: Tentativa, q: Participante, k: Extract<Mudar, { modo: "pecas" }>): number[] {
  const p = q.p,
    o = p.getHeadLocation(),
    v = p.getViewDirection();
  return k.itens
    .map((i, n) => ({ i, n, c: { ...meio(ponto(quadro(t), i)), y: quadro(t).base.y + (i.y ?? 0) + 0.5 } }))
    .filter((x) => t.m.feito[x.n] < (x.i.vezes ?? 1) && mira(p, x.c, k.alcance, k.graus))
    .map((x) => ({ n: x.n, g: ((x.c.x - o.x) * v.x + (x.c.y - o.y) * v.y + (x.c.z - o.z) * v.z) / Math.max(0.1, dist(x.c, o)) }))
    .sort((a, b) => b.g - a.g)
    .map((x) => x.n);
}

function muda(t: Tentativa, k: Extract<Mudar, { modo: "pecas" }>, n: number) {
  const i = k.itens[n],
    q = ponto(quadro(t), i);
  t.m.feito[n]++;
  if (t.m.feito[n] >= (i.vezes ?? 1) && (i.bloco !== i.depois || i.depoisEstados)) troca(t, q, i.depois, i.depoisEstados);
  acertou(t, q);
  soma(t);
}

function usouPecas(t: Tentativa, q: Participante, k: Extract<Mudar, { modo: "pecas" }>) {
  let alvo = naMira(t, q, k);
  if (!alvo.length) return diz(t, "§7A magia se perdeu. Olhe para a peça, de perto.", q);
  if (k.ordem) {
    // a próxima da ordem é a primeira que falta na lista
    const vez = t.m.feito.findIndex((f: number, n: number) => f < (k.itens[n].vezes ?? 1));
    if (alvo[0] === vez) return muda(t, k, vez);
    k.itens.forEach((i, n) => t.m.feito[n] && (troca(t, ponto(quadro(t), i), i.bloco, i.estados), (t.m.feito[n] = 0)));
    t.n = 0;
    return diz(t, "§7Fora de ordem: tudo se fecha de novo.");
  }
  if (k.itens[alvo[0]].par !== undefined) {
    // basta um par inteiro dentro do sopro, o mais centrado primeiro
    const irmas = alvo.map((n) => k.itens.map((i, j) => (i.par === k.itens[n].par ? j : -1)).filter((j) => j >= 0)).find((l) => l.every((j) => alvo.includes(j)));
    if (!irmas) return diz(t, "§7Um sopro só tem de pegar as duas do par. Ache de onde.", q);
    for (const n of irmas) muda(t, k, n);
    return;
  }
  alvo = alvo.filter((n) => (k.itens[n].apos ?? 0) <= t.n);
  if (!alvo.length) return diz(t, "§7Ainda não: resolva antes o que arde.", q);
  const i = k.itens[alvo[0]];
  if (i.lado && Math.sign(relativo(quadro(t), q.p.location).w - i.w) !== i.lado) return diz(t, "§7Por este lado ela não gira. Olhe onde estão as pás.", q);
  muda(t, k, alvo[0]);
}

function montaPesos(t: Tentativa, k: Extract<Mudar, { modo: "levar" }>) {
  const pontos = k.pesos.flatMap((p) => [p.de, p.prato]);
  if (!acha(t, { chao: [{ d: 0, w: 0 }, ...pontos.filter((p) => !p.y)], ar: pontos })) return SEM_LUGAR;
  const c = quadro(t);
  t.m.pesos = [] as Entity[];
  for (const p of k.pesos) {
    // o prato no alto ganha uma prateleira; no chão, só o tapete
    if (p.prato.y) {
      if (!poe(t, [ponto(c, p.prato)], p.tapete.replace("carpet", "wool"))) return SEM_LUGAR;
    } else if (!poe(t, [ponto(c, p.prato)], p.tapete)) return SEM_LUGAR;
    t.m.pesos.push(boneco(t, meio(ponto(c, p.de)), p.nome, "minecraft:husk", false));
  }
  t.m.posto = k.pesos.map(() => 0);
}

function passoPesos(t: Tentativa, k: Extract<Mudar, { modo: "levar" }>) {
  const c = quadro(t);
  const segurando = [...t.gente.values()].some((x) => sustentando(x.p) === "mao_mana");
  k.pesos.forEach((p, i) => {
    const e: Entity = t.m.pesos[i];
    const prato = meio(ponto(c, p.prato));
    if (p.prato.y) prato.y += 1;
    if (!e.isValid) t.m.pesos[i] = boneco(t, meio(ponto(c, p.de)), p.nome, "minecraft:husk", false);
    else if (dist(e.location, meio(ponto(c, p.de))) > 20) e.teleport(meio(ponto(c, p.de)));
    if (t.m.posto[i] >= 3) return;
    const la = e.isValid && plano(e.location, prato) <= 1.3 && Math.abs(e.location.y - prato.y) < 0.8;
    t.m.posto[i] = la && !segurando ? t.m.posto[i] + 1 : 0;
    brilho(t, { ...prato, y: prato.y + 0.3 });
    if (t.m.posto[i] === 3) {
      acertou(t, prato);
      // pousado, fica: a mão não o pega de novo
      e.nameTag = `§a${p.nome.slice(2)} ✔`;
      soma(t);
    }
  });
}

function montaLuz(t: Tentativa, k: Extract<Mudar, { modo: "luz" }>) {
  const todos = [...k.espelhos, k.fundo];
  if (!acha(t, { chao: [{ d: 0, w: 0 }, ...todos] })) return SEM_LUGAR;
  const c = quadro(t);
  for (const p of k.espelhos) if (!poe(t, [ponto(c, p)], "minecraft:light_gray_carpet")) return SEM_LUGAR;
  if (!poe(t, [ponto(c, k.fundo)], "minecraft:chiseled_stone_bricks")) return SEM_LUGAR;
}
function raio(t: Tentativa, a: Vector3, b: Vector3) {
  const n = Math.ceil(dist(a, b));
  for (let i = 0; i <= n; i++) brilho(t, { x: a.x + ((b.x - a.x) * i) / n, y: a.y + 1.2, z: a.z + ((b.z - a.z) * i) / n });
}
function usouLuz(t: Tentativa, q: Participante, k: Extract<Mudar, { modo: "luz" }>) {
  const c = quadro(t),
    todos = [...k.espelhos, k.fundo].map((p) => meio(ponto(c, p)));
  const i = Math.floor(t.n);
  if (plano(q.p.location, todos[i]) > 1.3) return diz(t, "§7A luz está parada em outro espelho. Vá até onde ela termina.", q);
  const prox = { ...todos[i + 1], y: todos[i + 1].y + 1.2 };
  const o = q.p.getViewDirection();
  const x = prox.x - q.p.location.x,
    z = prox.z - q.p.location.z;
  const alinhado = (x * o.x + z * o.z) / Math.max(0.01, Math.hypot(x, z) * Math.hypot(o.x, o.z)) > Math.cos((18 * Math.PI) / 180);
  if (!alinhado) return volta(t, "§7O reflexo foi para a parede e a luz recuou um espelho.");
  acertou(t, todos[i + 1]);
  soma(t);
}

export function mudar(k: Mudar): Molde {
  return molde({
    id: "mudar",
    texto: k.texto,
    meta: total(k),
    comeco: k.modo === "pecas" ? k.comeco : undefined,
    monta: (t) => (k.modo === "pecas" ? montaPecas(t, k) : k.modo === "levar" ? montaPesos(t, k) : montaLuz(t, k)),
    usou(t, q) {
      if (k.modo === "pecas") {
        if (!k.continua) usouPecas(t, q, k);
      }
      else if (k.modo === "luz") usouLuz(t, q, k);
    },
    passo(t, q, s) {
      // magia que corre (a Maré): enquanto durar, muda o que se olha, uma vez por segundo
      if (k.modo === "pecas" && k.continua && sustentando(q.p) === t.missao.magia && s.agora >= (q.m.jorra ?? 0) && t.n < total(k)) {
        q.m.jorra = s.agora + 20;
        usouPecas(t, q, k);
      }
      // o fogo da lição nunca queima quem a faz
      if (k.modo === "pecas" && k.itens.some((i) => i.bloco === "minecraft:campfire")) q.p.addEffect("fire_resistance", 60, { showParticles: false });
      if (!lider(t, q)) return;
      if (k.modo === "levar") passoPesos(t, k);
      else if (k.modo === "luz") {
        const c = quadro(t),
          todos = [...k.espelhos, k.fundo].map((p) => meio(ponto(c, p)));
        brilho(t, { ...todos[0], y: todos[0].y + 2.5 });
        for (let i = 0; i < t.n; i++) raio(t, todos[i], todos[i + 1]);
      } else
        k.itens.forEach((i, n) => {
          if (t.m.feito[n] < (i.vezes ?? 1) && (i.apos ?? 0) <= t.n) brilho(t, { ...meio(ponto(quadro(t), i)), y: quadro(t).base.y + (i.y ?? 0) + 1.2 });
        });
    },
  });
}
