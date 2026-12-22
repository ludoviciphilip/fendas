// Primeira história completa. Roteiro e intenção: docs/privado/HISTORIA_1.md (fora do Git; não resumir em commit nem na wiki).
// Uma vila por mundo. O estado fica em worldGet("historia1"); cada jogador guarda só as pistas que conhece.
import { BlockPermutation, Dimension, Player, Vector3, system, world } from "@minecraft/server";
import { getData, markDirty, worldGet, worldSet } from "../core/data";
import { COL, distXZ, fx, fxFor, hashStr, isOverworld, log, msg } from "../core/util";
import { conversa, retratoNpc } from "../ui/dialogo";
import { nearbySites } from "../world/placement";
import { rumo } from "./chains";
import { aprende, aprendemJuntos, novidade, sabe } from "./pistas";
import { PistaMundo, garanteEm, idDiario, marcaPista, soltaPista } from "./pistas_mundo";
import { SONHOS, idSonho } from "./sonhos";
import { Votacao, abreVotacao, emVotacao } from "./votacao";

type P3 = [number, number, number];
export interface Estado {
  vila: string;
  c: Vector3;
  /** centro do terreno; y = camada do chão */
  l: Vector3;
  /** direção da frente do terreno, para o centro da vila */
  f: [number, number];
  antes: [number, number, number, string][];
  /** -1 em aberto; 0, 1, 2 = opção escolhida */
  fase: number;
  pintado?: boolean;
}
export interface Vila {
  id: string;
  raceId: string;
  center: Vector3;
  posts: { role: string; pos: Vector3; tag: string }[];
}
export const estado = () => worldGet<Estado | null>("historia1", null) ?? undefined;
export const salva = (e: Estado | undefined) => worldSet("historia1", e ?? null);

// ---------------- textos ----------------
const pista = (id: string, forma: "bilhete" | "marca", nome: string, texto: string): PistaMundo => ({ id: "seis_" + id, arte: "historia", junto: 0, forma, nome, texto });
const PORTAO = pista("portao", "marca", "O marco do portão", "Um marco de portão, desses com o sobrenome da casa. O nome foi raspado.\n\nNão foi com raiva. Rasparam devagar, letra por letra, e limparam o pó depois.");
const DESENHO = pista("desenho", "bilhete", "Desenho de criança", "Quatro pessoas de mãos dadas na frente de uma casa. Atrás, a vila inteira, bem desenhada: dá para reconhecer o moinho.\n\nContei as casas do desenho. Contei as da vila. Falta uma.");
const PAO = pista("pao", "bilhete", "A conta do pão", "\"Segunda: um pão por casa, sobrou um. Terça: sobrou um. Quarta: errei de novo, sobrou um.\"\n\nA conta segue por meses. Em nenhum dia alguém pensou em assar um pão a menos.");
const PORTAO_DEPOIS = [
  pista("portao_0", "marca", "O marco do portão", "\"Casa dos Teixeira.\" Embaixo, quatro nomes: Abel, Dalva, Nico e Lia.\n\nForam gravados de novo, cada letra por uma mão diferente. A vila toda quis ajudar."),
  undefined,
  pista("portao_2", "marca", "O marco do portão", "O nome continua raspado. Mas agora eu sei o que estava escrito, e leio assim mesmo:\n\n\"Casa dos Teixeira.\" Abel, Dalva, Nico e Lia."),
];
const VILA = "seis:vila";
const ESPERA = "seis:espera";
const TUDO = "seis:tudo";
export const BOATO_PAO = 8; // índice em BOATOS (nomades_historias.ts)
const BOATO = "seis:boato";
const PISTAS = [idDiario(PORTAO), idDiario(DESENHO), idDiario(PAO), VILA];
const quantas = (p: Player) => PISTAS.filter((q) => sabe(p, q)).length;
export const PRECISA = 3;

const MORADORES = [
  "Ali? Ali não tem nada. Nunca teve. ...Engraçado, eu ia dizer \"coitados\". Coitados de quem?",
  "É só um terreno. Bom, até. Já pensei em plantar ali, mas chego perto e começo a falar baixo. Não sei por quê.",
];
const GUARDA = "Faço a ronda por ali toda noite. Sempre paro no mesmo ponto e bato duas vezes no ar, como quem bate numa porta. Só reparei quando me perguntaram.";
const DEPOIS: string[][] = [
  ["A gente se reveza nas flores. Hoje é o meu dia. Dói, sim. Mas agora dói no lugar certo.", "A Lia tinha seis anos e corrigia o meu troco. ...Obrigado por me devolver isso. Não me peça para sorrir hoje."],
  ["Que jardim bonito, não é? Nem sei quem plantou. Dormi tão bem esta noite.", "Hoje a conta do pão fechou certinho. Primeira vez em meses! ...Por que você está me olhando assim?"],
  ["Tem uma vela acesa naquele terreno. Ninguém sabe quem acende. Ninguém apaga, também.", "Não sei o que vocês fizeram, mas o ar daqui ficou mais leve. Tome cuidado: vocês é que parecem cansados."],
];

const VOTO: Votacao = {
  id: "historia1",
  pergunta: "O que fazer com a lembrança?",
  texto: "Quem espera estende as mãos vazias, como se segurasse algo pesado. \"Decidam vocês. Eu já decidi uma vez.\"",
  opcoes: [
    { nome: "Devolver à vila", figura: "doa1", texto: "A vila volta a saber de tudo: dos nomes, das vozes e daquela noite.", depois: "Primeiro veio um silêncio. Depois alguém disse um nome em voz alta, e a vila inteira respondeu. Choraram até de manhã, juntos." },
    { nome: "Deixar no esquecimento", figura: "dlc1", texto: "Ninguém mais carrega isso, nem quem espera. Os nomes acabam aqui.", depois: "A névoa subiu do terreno e não sobrou ninguém ali. De manhã, a vila acordou contente. Só nós ficamos parados na estrada, tentando lembrar um nome." },
    { nome: "Carregar junto", figura: "dob2", texto: "A vila segue em paz. O grupo passa a guardar os nomes, com o peso que eles têm.", depois: "Abel, Dalva, Nico e Lia. Repetimos os quatro nomes até ninguém mais errar. Quem espera sorriu e, pela primeira vez, sentou." },
  ],
  decide: (o) => {
    const e = estado();
    if (!e) return;
    salva({ ...e, fase: o, pintado: false });
  },
};

// ---------------- terreno ----------------
const CHAO = /^minecraft:(grass_block|dirt|coarse_dirt|podzol|moss_block)$/;
const LIVRE = /^(minecraft:(air|short_grass|tall_grass|fern|leaf_litter|dandelion|poppy|oxeye_daisy|cornflower|azure_bluet)|fendas:luz_.*)$/;
/** ponto do terreno: u para o lado, v da frente (-3) ao fundo (3) */
const ponto = (e: Pick<Estado, "l" | "f">, u: number, v: number, dy: number): Vector3 => ({ x: e.l.x - e.f[1] * u - e.f[0] * v, y: e.l.y + dy, z: e.l.z + e.f[0] * u - e.f[1] * v });

/** procura 9x9 planos e vazios dentro da vila; null = não há, undefined = área não carregada */
export function* procura(dim: Dimension, c: Vector3, out: { l?: Vector3 | null }): Generator<void, void, void> {
  const y = Math.round(c.y) - 1;
  const cand: [number, number][] = [];
  for (let dx = -36; dx <= 36; dx += 2) for (let dz = -36; dz <= 36; dz += 2) {
    const d = Math.hypot(dx, dz);
    if (d >= 12 && d <= 36) cand.push([dx, dz]);
  }
  cand.sort((a, b) => Math.abs(Math.hypot(...a) - 22) - Math.abs(Math.hypot(...b) - 22));
  let vistos = 0;
  for (const [dx, dz] of cand) {
    const l = { x: Math.round(c.x) + dx, y, z: Math.round(c.z) + dz };
    let ok = true;
    // cantos antes do meio: a maioria das recusas sai barata
    const pontos: [number, number][] = [[-4, -4], [4, 4], [-4, 4], [4, -4], [0, 0]];
    for (let a = -4; a <= 4; a++) for (let b = -4; b <= 4; b++) pontos.push([a, b]);
    for (const [a, b] of pontos) {
      const g = dim.getBlock({ x: l.x + a, y, z: l.z + b });
      if (!g) return void (out.l = undefined);
      if (!CHAO.test(g.typeId) || ![1, 2, 3, 4].every((k) => LIVRE.test(g.above(k)?.typeId ?? "x"))) {
        ok = false;
        break;
      }
      if (++vistos % 150 === 0) yield;
    }
    if (ok) return void (out.l = l);
  }
  out.l = null;
}
function troca(dim: Dimension, e: Estado, q: Vector3, id: string, st?: Record<string, string | number | boolean>, guarda = true) {
  const b = dim.getBlock(q);
  if (!b) return;
  if (guarda && !e.antes.some((a) => a[0] === q.x && a[1] === q.y && a[2] === q.z)) e.antes.push([q.x, q.y, q.z, b.typeId]);
  b.setPermutation(BlockPermutation.resolve("minecraft:" + id, st));
}
export function instala(dim: Dimension, vila: string, c: Vector3, l: Vector3): Estado {
  const [dx, dz] = [c.x - l.x, c.z - l.z];
  const e: Estado = { vila, c: { ...c }, l, f: Math.abs(dx) > Math.abs(dz) ? [Math.sign(dx), 0] : [0, Math.sign(dz) || 1], antes: [], fase: -1 };
  for (let u = -3; u <= 3; u++) for (let v = -3; v <= 3; v++) {
    const h = hashStr(`${u},${v}`) % 10;
    const borda = Math.abs(u) === 3 || Math.abs(v) === 3;
    if (borda ? h < 8 : h < 7) troca(dim, e, ponto(e, u, v, 0), borda ? (h % 2 ? "cobblestone" : "mossy_cobblestone") : "coarse_dirt");
    const acima = ponto(e, u, v, 1);
    if (!dim.getBlock(acima)?.isAir) troca(dim, e, acima, "air");
  }
  for (const v of [-4, -5, -6]) if (CHAO.test(dim.getBlock(ponto(e, 0, v, 0))?.typeId ?? "") && dim.getBlock(ponto(e, 0, v, 1))?.isAir) troca(dim, e, ponto(e, 0, v, 0), "grass_path");
  for (const [u, v] of [[-3, 3], [-3, 2], [3, 3], [2, 3]]) troca(dim, e, ponto(e, u, v, 1), "cobblestone_wall");
  troca(dim, e, ponto(e, 1, 2, 1), "campfire", { extinguished: true });
  salva(e);
  log("história 1: terreno pronto @", l.x, l.y, l.z);
  return e;
}
const posPortao = (e: Estado) => ponto(e, 1, -4, 1);
const posDesenho = (e: Estado) => ponto(e, -1, 0, 1);
export const posEspera = (e: Estado) => ponto(e, 0, 1, 1);

function poe(dim: Dimension, pos: Vector3, q: PistaMundo): boolean {
  const b = dim.getBlock(pos);
  if (!b) return false;
  const id = "fendas:" + q.forma;
  if (b.typeId !== id) {
    if (!LIVRE.test(b.typeId)) return false;
    b.setType(id);
  }
  marcaPista(pos, q);
  return true;
}
/** repõe as pistas e devolve onde estão */
export function pistas(dim: Dimension, e: Estado, vila?: Vila): [Vector3, PistaMundo][] {
  const out: [Vector3, PistaMundo][] = [];
  const no = (pos: Vector3, q: PistaMundo) => poe(dim, pos, q) && out.push([pos, q]);
  if (e.fase === 1) return out;
  no(posPortao(e), PORTAO_DEPOIS[e.fase] ?? PORTAO);
  if (e.fase !== -1) return out;
  no(posDesenho(e), DESENHO);
  const venda = vila?.posts.find((q) => q.role === "mercador");
  if (venda) {
    const pos = garanteEm(dim, PAO, { x: Math.floor(venda.pos.x), y: Math.floor(venda.pos.y), z: Math.floor(venda.pos.z) });
    if (pos) out.push([pos, PAO]);
  }
  return out;
}
/** aplica a decisão no terreno, quando ele está carregado */
export function pinta(dim: Dimension, e: Estado, vila?: Vila): boolean {
  if (![[-4, -4], [4, 4], [-4, 4], [4, -4]].every(([u, v]) => dim.getBlock(ponto(e, u, v, 1)))) return false;
  const tira = (pos: Vector3) => {
    const b = dim.getBlock(pos);
    if (b?.typeId === "fendas:bilhete" || b?.typeId === "fendas:marca") b.setType("minecraft:air");
    soltaPista(pos);
  };
  const venda = vila?.posts.find((q) => q.role === "mercador");
  if (e.fase === 1 && venda) {
    const pos = garanteEm(dim, PAO, { x: Math.floor(venda.pos.x), y: Math.floor(venda.pos.y), z: Math.floor(venda.pos.z) });
    if (pos) tira(pos);
  }
  tira(posDesenho(e));
  if (e.fase === 1) {
    tira(posPortao(e));
    for (const [x, y, z, id] of [...e.antes].reverse()) dim.getBlock({ x, y, z })?.setType(id);
  }
  const flores = e.fase === 0 ? ["poppy", "white_tulip", "oxeye_daisy"] : e.fase === 1 ? ["dandelion", "cornflower", "azure_bluet", "poppy"] : [];
  if (flores.length)
    for (let u = -2; u <= 2; u++) for (let v = -2; v <= 2; v++) {
      const h = hashStr(`f${u},${v}`);
      const q = ponto(e, u, v, 1);
      if (h % 5 < 3 && dim.getBlock(q)?.isAir && CHAO.test(dim.getBlock(ponto(e, u, v, 0))?.typeId ?? "")) troca(dim, e, q, flores[h % flores.length], undefined, false);
    }
  const velas: P3[] = e.fase === 0 ? [[-2, 3, 4], [0, 3, 2], [1, 3, 3]] : e.fase === 2 ? [[0, 3, 1]] : [];
  for (const [u, v, n] of velas) if (dim.getBlock(ponto(e, u, v, 1))?.isAir && !dim.getBlock(ponto(e, u, v, 0))?.isAir) troca(dim, e, ponto(e, u, v, 1), "candle", { candles: n - 1, lit: true }, false);
  salva({ ...e, pintado: true });
  fx(dim, "fendas:ring", { x: e.l.x + 0.5, y: e.l.y + 1.2, z: e.l.z + 0.5 }, { color: COL.sagrado, radius: 4, count: 30 });
  log("história 1: terreno mudou");
  return true;
}

// ---------------- quem espera ----------------
const TAG = "fendas_espera";
const NOME = "Quem Espera";
const deNoite = () => {
  const t = world.getTimeOfDay();
  return t > 13200 && t < 23200;
};
export function cuidaDeQuemEspera(dim: Dimension, e: Estado, perto: Player[]) {
  const pos = posEspera(e);
  if (!dim.isChunkLoaded(pos)) return;
  const L = dim.getEntities({ type: "fendas:npc", tags: [TAG] });
  const vem = (emVotacao() && L.length > 0) || (deNoite() && (e.fase === 2 || (e.fase === -1 && perto.some((p) => sabe(p, idDiario(PORTAO))))));
  L.slice(vem ? 1 : 0).forEach((q) => {
    fx(dim, "fendas:mist", q.location, { color: [0.7, 0.9, 0.85, 0.5], count: 8, radius: 1 });
    q.remove();
  });
  if (!vem || L.length) return;
  const n = dim.spawnEntity("fendas:npc" as never, { x: pos.x + 0.5, y: pos.y, z: pos.z + 0.5 });
  n.addTag(TAG);
  n.triggerEvent("fendas:set_raca_3");
  n.triggerEvent("fendas:set_papel_4");
  n.addTag("fendas_papel");
  n.triggerEvent("fendas:fixar");
  n.nameTag = `§b${NOME}`;
}
type Mostra = (fala: string, respostas: string[]) => Promise<number>;
const falando = new Set<string>();
export async function falaComQuemEspera(p: Player, mostra?: Mostra): Promise<void> {
  const e = estado();
  if (!e || falando.has(p.id) || emVotacao()) return;
  const id = p.id;
  falando.add(id);
  const m: Mostra = mostra ?? ((f, r) => conversa(p, NOME, f, r, retratoNpc(3, 4)));
  try {
    if (e.fase === 2) {
      await m(["\"Hoje foi mais leve. Alguém de vocês pensou neles, não foi? Eu senti.\"", "\"Diga os nomes comigo. Devagar. Abel, Dalva, Nico... isso. E Lia.\"", "\"Achei que eu voltava por dever. Acho que volto pela companhia.\""][world.getDay() % 3], ["§7Boa noite"]);
      return;
    }
    if (e.fase !== -1) return;
    aprendemJuntos(p, ESPERA, "Quem espera à noite");
    if (quantas(p) < PRECISA) {
      let corpo = "\"Boa noite. Pode ficar. Só não pise ali, por favor. Ali era...\"\n\nA frase para no meio.";
      for (;;) {
        const r = await m(corpo, ["Quem morava aqui?", "O que você faz aqui?", "§7Boa noite"]);
        if (r === 0) corpo = "Silêncio.\n\nQuem é do Orvalho nunca mente. Quando a resposta é pesada demais, só não responde.";
        else if (r === 1) corpo = "\"Espero. Alguém tem que esperar.\"\n\n\"Não posso contar o que você não sabe. Mas o que você souber, eu não vou negar. Olhe a vila com calma. Pergunte.\"";
        else return;
      }
    }
    if (!sabe(p, TUDO)) {
      for (const [fala, resp] of [
        ["\"Você contou as casas.\"\n\nPela primeira vez, a voz não treme.", "Havia sete"],
        ["\"Quatro pessoas moravam aqui. Houve um incêndio, de noite. A vila tentou. Todos tentaram.\"\n\n\"Depois, ninguém mais comia. Ninguém mais falava. Uma pessoa daqui me pediu um favor: que parasse de doer.\"", "E você aceitou"],
        ["\"Aceitei. Tirei daqui a casa, os nomes, a noite. Só que uma lembrança não some. Ela muda de mãos.\"\n\n\"Eu carrego. E estou ficando sem força. Quando eu esquecer, não sobra ninguém que saiba.\"", "O que podemos fazer?"],
      ] as const) if ((await m(fala, [resp])) !== 0) return;
      aprendemJuntos(p, TUDO, "O que havia ali");
    }
    const r = await m("\"Não é uma escolha para uma pessoa só. Tragam quem viaja com vocês. O que decidirem fica decidido.\"", ["Estamos aqui. Vamos decidir", "§7Ainda não"]);
    if (r === 0 && p.isValid) void abreVotacao(p, VOTO);
  } catch (err) {
    log("história 1: conversa interrompida", String(err));
  } finally {
    falando.delete(id);
  }
}

// ---------------- ligações com o resto do jogo ----------------
/** assunto extra para moradores e guardas da vila da história */
export function temaDaVila(p: Player, q: { tag: string; role: string; raceId: string; center: Vector3 }): { botao: string; fala: string; ouviu: () => void } | undefined {
  const e = estado();
  if (!e || q.raceId !== "herdeiro" || distXZ(q.center, e.c) > 12) return undefined;
  const n = hashStr(q.tag) % 2;
  if (e.fase >= 0) return { botao: e.fase === 1 ? "Bonito aquele jardim" : "E aquele terreno?", fala: DEPOIS[e.fase][n], ouviu: () => {} };
  if (!sabe(p, idDiario(PORTAO)) && !sabe(p, idDiario(DESENHO))) return undefined;
  return { botao: "O que havia naquele terreno vazio?", fala: q.role === "guarda" ? GUARDA : MORADORES[n], ouviu: () => aprendemJuntos(p, VILA, "O que a vila não lembra") };
}
/** segunda chance: o nômade tende a contar este boato a quem ainda não achou a história */
export function boatoPara(p: Player, i: number): number {
  const e = estado();
  if (i === BOATO_PAO && e && e.fase >= 0) return 2;
  return (!e || e.fase === -1) && !sabe(p, BOATO) && !quantas(p) && Math.random() < 0.4 ? BOATO_PAO : i;
}
export function ouviuPao(p: Player, i: number) {
  if (i === BOATO_PAO) aprendemJuntos(p, BOATO, "Um pão a mais");
}
/** página do Diário; undefined = o jogador ainda não sabe de nada */
export function paginaHistoria(p: Player): { nome: string; texto: string; id?: string; sei: () => string } | undefined {
  const e = estado();
  const notas: [string, string][] = [
    [BOATO, "Contaram na estrada de uma vila que assa um pão a mais do que tem de casas. Ninguém sabe para quem é, e ninguém come."],
    [idDiario(PORTAO), "Numa vila dos Herdeiros há um terreno vazio com alicerce, lareira e portão. Rasparam o nome do marco. Devagar."],
    [idDiario(DESENHO), "No chão, um desenho de criança. A vila do desenho tem uma casa a mais."],
    [idDiario(PAO), "A conta do pão nunca fecha, e ninguém pensa em assar um a menos."],
    [VILA, "Perguntei do terreno. Dizem que não há nada ali, e dizem baixinho."],
    [idSonho(SONHOS.find((s) => s.id === "p_seis")!), "Sonhei que batia na porta daquela casa. Alguém respondeu \"já vai\"."],
    [ESPERA, "À noite, alguém do Orvalho espera no terreno. Fiz uma pergunta, e a resposta foi silêncio. Quem não mente se cala."],
    [TUDO, "Havia uma sétima casa e quatro pessoas. A vila esqueceu porque pediu para esquecer. Alguém carrega isso desde então."],
  ];
  const L = notas.filter(([id]) => sabe(p, id));
  if (!L.length) return undefined;
  const nova = L.find(([id]) => novidade(p, id));
  return {
    nome: "Um pão a mais",
    id: nova?.[0],
    texto: L.map(([, t]) => t).join("\n\n") + (e && e.fase >= 0 ? "\n\n§6O que fizemos está em \"O que decidimos\".§r" : ""),
    sei: () => {
      if (e && e.fase >= 0) return "§aEsta história terminou.";
      if (!isOverworld(p.dimension)) return "Isso é no mundo de baixo.";
      const s = e ? { x: e.c.x, z: e.c.z } : nearbySites(p.location, { type: "vila_herdeiro", regions: 3 }).map((q) => ({ x: q.cx, z: q.cz }))[0];
      const onde = s ? `A vila dos Herdeiros fica a uns ${Math.max(10, Math.round(Math.hypot(s.x - p.location.x, s.z - p.location.z) / 10) * 10)} blocos ao ${rumo(s.x - p.location.x, s.z - p.location.z)}.` : "Preciso achar uma vila dos Herdeiros.";
      if (sabe(p, TUDO)) return `${onde}\n\nÀ noite, voltar ao terreno com pelo menos três pessoas e decidir.`;
      if (quantas(p) >= PRECISA) return `${onde}\n\nJá sei o bastante. Falta voltar ao terreno à noite.`;
      return `${onde}\n\nDar uma volta com calma: há um terreno vazio, uma conta perto de quem vende e gente para perguntar.`;
    },
  };
}

// ---------------- relógio ----------------
let vilas: () => Vila[] = () => [];
let procurando = false;
const semTerreno = new Set<string>();
/** os sims criam vilas aqui; a história de verdade nunca pode nascer numa delas */
const zonaDeTeste = (c: Vector3) => c.x > 45000 && c.z > 45000;
function tick() {
  const dim = world.getDimension("overworld");
  const ps = world.getAllPlayers().filter((p) => isOverworld(p.dimension));
  const e = estado();
  if (!e) {
    if (procurando) return;
    const v = vilas().find((q) => q.raceId === "herdeiro" && !semTerreno.has(q.id) && !zonaDeTeste(q.center) && ps.some((p) => distXZ(p.location, q.center) < 60) && dim.isChunkLoaded(q.center));
    if (!v) return;
    procurando = true;
    const out: { l?: Vector3 | null } = {};
    system.runJob(
      (function* () {
        try {
          yield* procura(dim, v.center, out);
          if (out.l) instala(dim, v.id, v.center, out.l);
          else if (out.l === null) semTerreno.add(v.id), log("história 1: sem terreno livre em", v.id);
        } catch (err) {
          log("história 1: procura falhou", String(err));
        }
        procurando = false;
      })()
    );
    return;
  }
  const perto = ps.filter((p) => distXZ(p.location, e.l) < 56);
  if (!perto.length) return;
  const vila = vilas().find((q) => q.id === e.vila);
  if (e.fase >= 0 && !e.pintado) return void pinta(dim, e, vila);
  for (const [pos, q] of pistas(dim, e, vila)) {
    // de perto só: nada deve chamar atenção de longe
    const vê = perto.filter((p) => e.fase === -1 && distXZ(p.location, pos) < 9 && !sabe(p, idDiario(q)));
    if (vê.length) fxFor(vê, "fendas:twinkle", { x: pos.x + 0.5, y: pos.y + 0.5, z: pos.z + 0.5 }, { color: COL.sagrado, count: 2, radius: 0.3 });
  }
  cuidaDeQuemEspera(dim, e, perto);
}
export function startHistoria1(lista: () => Vila[]) {
  vilas = lista;
  system.runInterval(() => {
    try {
      tick();
    } catch (err) {
      log("história 1 falhou", String(err));
    }
  }, 40);
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    if (ev.target.typeId !== "fendas:npc" || !ev.target.hasTag(TAG)) return;
    ev.cancel = true;
    const p = ev.player;
    system.run(() => void falaComQuemEspera(p));
  });
}
/** para o teste */
export const paraTeste = { PISTAS, VOTO, TAG, aprendeTudo: (p: Player) => PISTAS.forEach((q) => aprende(p, q)), esquece: (p: Player) => (Object.assign(getData(p), { pistas: [], pistasNovas: [] }), markDirty(p)), msg };
