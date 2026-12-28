/**
 * O pedido de Zulmira que entrega o Trinco (quests/bruxas.ts abre a conversa). Três provas e uma resposta: achar pelo
 * ouvido, responder com mesuras e trazê-lo sem olhar. O passo fica salvo no jogador (quests/chains.ts, aparece no
 * Diário); a cena vive só na memória e é refeita quando alguém volta, então nada trava.
 */
import { Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { conquista, tem } from "../magia/familiares";
import { chaoEm, estado, nasce, some } from "../magia/seguidores";
import { TIPO_PASSARO } from "../magia/passaro";
import { alive, distXZ, fx, isOverworld, living, log, msg, rand, sound, up } from "../core/util";
import { CHAINS, chainState, passoAdiante, registerChain, startChain } from "./chains";

export const PEDIDO_TRINCO = "zulmira_trinco";
export const REGRA_TRINCO = {
  /** quem está mais longe que isto da porta não conta, e a cena se desfaz sem ninguém */
  area: 48,
  achar: 2.8,
  esconderijos: 3,
  rodadas: 3,
  /** onde começa a volta para casa */
  volta: 20,
  /** ninguém chegou até ele neste tempo: muda de lugar (telhado, barranco) */
  desiste: 1800,
};

registerChain({
  id: PEDIDO_TRINCO,
  title: "A chave de Zulmira",
  lugar: "à Casa Torta",
  // "reach" sem local: quem avança é a cena daqui
  steps: [
    { type: "reach", text: "Ache o corvo de Zulmira pelo grasnido, em volta da Casa Torta. Ele muda de esconderijo." },
    { type: "reach", text: "Fique perto do corvo, conte os grasnidos e responda com o mesmo número de mesuras, agachando." },
    { type: "reach", text: "Leve o corvo até a porta da casa indo na frente. Ele só vem enquanto ninguém olha para ele." },
    { type: "reach", text: "Conte a Zulmira, na Casa Torta." },
  ],
  rewardXp: 150,
});

interface Cena {
  ave: Entity;
  passo: number;
  porta: Vector3;
  dim: Dimension;
  /** esconderijo ou rodada em que está */
  n: number;
  /** próximo grasnido solto e até quando o bico fica aberto */
  grito: number;
  abre: number;
  /** mesuras: quantos grasnidos esta rodada pede e quantos faltam soltar (-1 = ainda não começou) */
  pede: number;
  solta: number;
  ouvindo: number;
  conta: Map<string, { n: number; t: number; agachado: boolean }>;
  /** volta para casa */
  inicio: Vector3;
  olhado: number;
  aviso: number;
  /** quando alguém esteve perto pela última vez (ou ele mudou de lugar) */
  desde: number;
}
const cenas = new Map<string, Cena>();

const chave = (porta: Vector3, passo: number) => `${Math.round(porta.x)}_${Math.round(porta.z)}:${passo}`;

/** um lugar firme a `r` blocos da porta; sem nenhum, a própria porta (nunca trava) */
function lugar(dim: Dimension, porta: Vector3, r: number, rumo: number): Vector3 {
  for (let i = 0; i < 12; i++) {
    const a = rumo + i * 0.55,
      d = r - (i % 3) * 3;
    const x = porta.x + Math.cos(a) * d,
      z = porta.z + Math.sin(a) * d;
    const y = chaoEm(dim, x, porta.y, z);
    if (y !== undefined) return { x, y, z };
  }
  return { ...porta };
}

const PONTOS = ["leste", "sudeste", "sul", "sudoeste", "oeste", "noroeste", "norte", "nordeste"];
const rumoDe = (de: Vector3, ate: Vector3) => PONTOS[((Math.round(Math.atan2(ate.z - de.z, ate.x - de.x) / (Math.PI / 4)) % 8) + 8) % 8];

function grasna(c: Cena, gente: Player[], escreve = false) {
  estado(c.ave, 4);
  c.abre = system.currentTick + 14;
  // o som sai de onde ele está: é por ele que se acha
  sound(c.dim, "mob.parrot.idle", c.ave.location, 2, 0.6);
  fx(c.dim, "fendas:mote", up(c.ave.location, 0.8), { color: [0.95, 0.75, 0.25, 1], count: 4, speed: 0.6, size: 0.1 });
  if (escreve) for (const p of gente) if (distXZ(p.location, c.ave.location) > 6) msg(p, `§7Um grasnido, ao ${rumoDe(p.location, c.ave.location)}.`);
}

function monta(k: string, porta: Vector3, passo: number): Cena | undefined {
  const dim = world.getDimension("overworld");
  const R = REGRA_TRINCO;
  const onde = passo === 0 ? lugar(dim, porta, 17, rand.next() * 6.28) : passo === 1 ? lugar(dim, porta, 8, rand.next() * 6.28) : lugar(dim, porta, R.volta, rand.next() * 6.28);
  const ave = nasce(dim, TIPO_PASSARO, onde);
  if (!ave) return undefined;
  ave.nameTag = "§7Corvo de chapéu";
  const c: Cena = { ave, passo, porta, dim, n: 0, grito: 0, abre: 0, pede: 0, solta: -1, ouvindo: 0, conta: new Map(), inicio: onde, olhado: 0, aviso: 0, desde: system.currentTick };
  cenas.set(k, c);
  return c;
}

/** todos os que estão na cena cumpriram a parte */
function cumpre(k: string, c: Cena, gente: Player[], fala: string) {
  for (const p of gente) {
    msg(p, fala);
    sound(c.dim, "random.orb", p.location, 0.6, 1.4);
    passoAdiante(p, PEDIDO_TRINCO);
  }
  cenas.delete(k);
  some(c.ave);
}

function acha(k: string, c: Cena, gente: Player[]) {
  const t = system.currentTick;
  if (t >= c.grito) {
    grasna(c, gente, t % 3 === 0 || c.grito === 0);
    c.grito = t + 50;
  }
  if (t - c.desde > REGRA_TRINCO.desiste) {
    c.desde = t;
    c.ave.tryTeleport(lugar(c.dim, c.porta, 14, rand.next() * 6.28));
  }
  if (!gente.some((p) => distXZ(p.location, c.ave.location) <= REGRA_TRINCO.achar && Math.abs(p.location.y - c.ave.location.y) < 4.5)) return;
  c.desde = t;
  if (++c.n >= REGRA_TRINCO.esconderijos) return cumpre(k, c, gente, "§eAchado. Ele finge que queria ser achado e voa para perto da casa.");
  fx(c.dim, "fendas:smoke", up(c.ave.location, 0.5), { color: [0.2, 0.24, 0.34, 1], count: 8, radius: 0.3, size: 0.3, speed: 0.8 });
  sound(c.dim, "mob.parrot.fly", c.ave.location, 1, 0.8);
  c.ave.tryTeleport(lugar(c.dim, c.porta, 17, rand.next() * 6.28));
  c.grito = t + 30;
  for (const p of gente) msg(p, "§7Ele some num bater de asas. Ainda não está satisfeito.");
}

function responde(k: string, c: Cena, gente: Player[]) {
  const t = system.currentTick;
  const perto = gente.filter((p) => distXZ(p.location, c.ave.location) <= 8);
  if (perto.length) c.desde = t;
  else if (t - c.desde > REGRA_TRINCO.desiste) {
    c.desde = t;
    c.inicio = lugar(c.dim, c.porta, 6, rand.next() * 6.28);
    c.ave.tryTeleport(c.inicio);
  }
  if (!perto.length) {
    c.solta = -1;
    if (t >= c.grito) {
      grasna(c, gente, true);
      c.grito = t + 80;
    }
    return;
  }
  if (c.solta < 0) {
    // rodada nova: 2 a 5, crescendo
    c.pede = c.solta = 2 + c.n + (rand.next() < 0.5 ? 0 : 1);
    c.grito = t + 30;
    c.ouvindo = 0;
    c.conta.clear();
    c.ave.tryTeleport(c.inicio, { facingLocation: perto[0].location });
    return;
  }
  if (c.solta > 0) {
    if (t < c.grito) return;
    grasna(c, perto);
    c.solta--;
    c.grito = t + 22;
    if (!c.solta) c.ouvindo = t + 16;
    return;
  }
  if (t < c.ouvindo) return;
  for (const p of perto) {
    const q = c.conta.get(p.id) ?? { n: 0, t: 0, agachado: p.isSneaking };
    c.conta.set(p.id, q);
    if (p.isSneaking && !q.agachado) {
      q.n++;
      q.t = t;
    }
    q.agachado = p.isSneaking;
    // um respiro depois da última mesura: aí ele julga
    if (!q.n || t - q.t < 40) continue;
    if (q.n === c.pede) {
      estado(c.ave, 2);
      c.abre = t + 14;
      if (++c.n >= REGRA_TRINCO.rodadas) return cumpre(k, c, gente, "§eEle devolve a mesura. Parece que você foi aprovado, por enquanto.");
      for (const x of perto) msg(x, "§aEle balança a cabeça, satisfeito. E começa de novo.");
    } else msg(p, "§7Ele vira o bico para o outro lado. De novo, do começo da frase.");
    c.solta = -1;
    return;
  }
  // ninguém respondeu: repete a mesma rodada
  if (t - c.ouvindo > 160 && ![...c.conta.values()].some((q) => q.n)) c.solta = -1;
}

function olha(p: Player, e: Entity): boolean {
  const h = p.getHeadLocation(),
    v = p.getViewDirection();
  const d = { x: e.location.x - h.x, y: e.location.y + 0.3 - h.y, z: e.location.z - h.z };
  const n = Math.hypot(d.x, d.y, d.z);
  return n < 32 && (d.x * v.x + d.y * v.y + d.z * v.z) / (n || 1) > 0.75;
}

/** a cada 2 ticks */
function segue(k: string, c: Cena, gente: Player[]) {
  const t = system.currentTick;
  const l = c.ave.location;
  if (distXZ(l, c.porta) <= 3.5 && gente.some((p) => distXZ(p.location, c.porta) <= 6))
    return cumpre(k, c, gente, "§eEle pousa na soleira como se a ideia tivesse sido dele.");
  const guia = [...gente].sort((a, b) => distXZ(a.location, l) - distXZ(b.location, l))[0];
  const d = distXZ(guia.location, l);
  if (gente.some((p) => olha(p, c.ave))) {
    if (!c.olhado) c.olhado = t;
    if (t >= c.abre) estado(c.ave, 0);
    if (t - c.olhado >= 60) {
      c.olhado = t;
      c.ave.tryTeleport({ x: (l.x + c.inicio.x) / 2, y: chaoEm(c.dim, (l.x + c.inicio.x) / 2, l.y, (l.z + c.inicio.z) / 2) ?? l.y, z: (l.z + c.inicio.z) / 2 });
      for (const p of gente) msg(p, "§7Encarado por tempo demais, ele recua uns passos, ofendido.");
    }
    return;
  }
  c.olhado = 0;
  if (d > 24) {
    if (t >= c.aviso) {
      c.aviso = t + 100;
      grasna(c, gente, true);
    }
    return;
  }
  // perto de casa ele vai sozinho até a soleira
  const alvo = distXZ(guia.location, c.porta) <= 6 ? c.porta : guia.location;
  const falta = distXZ(alvo, l);
  if (falta <= (alvo === c.porta ? 0.2 : 3)) return void (t >= c.abre && estado(c.ave, 0));
  if (t >= c.grito) {
    c.grito = t + 60;
    grasna(c, gente);
    return;
  }
  const passo = Math.min(0.35, falta) / falta;
  const q = { x: l.x + (alvo.x - l.x) * passo, y: l.y, z: l.z + (alvo.z - l.z) * passo };
  q.y = chaoEm(c.dim, q.x, l.y, q.z) ?? l.y + (alvo.y - l.y) * passo;
  c.ave.tryTeleport(q, { rotation: { x: 0, y: (Math.atan2(-(alvo.x - l.x), alvo.z - l.z) * 180) / Math.PI } });
  if (t >= c.abre) estado(c.ave, 1);
}

/** quem está em cada cena agora (mesmo passo, perto da mesma porta) */
function participantes(): Map<string, { porta: Vector3; passo: number; gente: Player[] }> {
  const out = new Map<string, { porta: Vector3; passo: number; gente: Player[] }>();
  for (const p of world.getAllPlayers()) {
    const s = chainState(p, PEDIDO_TRINCO);
    if (!s || s.done || s.step > 2 || !s.loc || !isOverworld(p.dimension) || !living(p)) continue;
    if (distXZ(p.location, s.loc) > REGRA_TRINCO.area) continue;
    const k = chave(s.loc, s.step);
    let c = out.get(k);
    if (!c) out.set(k, (c = { porta: s.loc, passo: s.step, gente: [] }));
    c.gente.push(p);
  }
  return out;
}

export function passoDoPedido() {
  const vivas = participantes();
  for (const [k, c] of cenas)
    if (!vivas.has(k)) {
      cenas.delete(k);
      some(c.ave);
    }
  for (const [k, v] of vivas) {
    let c = cenas.get(k);
    if (!c || !alive(c.ave)) {
      if (!v.gente[0].dimension.isChunkLoaded(v.porta)) continue;
      c = monta(k, v.porta, v.passo);
      if (!c) continue;
    }
    if (c.abre && system.currentTick >= c.abre) {
      c.abre = 0;
      estado(c.ave, 0);
    }
    if (c.passo === 0) acha(k, c, v.gente);
    else if (c.passo === 1) responde(k, c, v.gente);
    else segue(k, c, v.gente);
  }
}

// ---------------- a conversa ----------------
type Mostra = (fala: string, respostas: string[]) => Promise<number>;

const LEMBRETE = [
  '"Ele está lá fora, achando que se escondeu muito bem. Não procure com os olhos: escute."',
  '"Achou. Agora ele quer conversa. Quantas vezes ele falar, tantas mesuras você faz. Ele conta. Melhor que o meu boticário."',
  '"Traga o ingrato até a porta. Vá na frente e não olhe para ele. Olhou, empacou. Puxou a mim."',
];

/** o botão na conversa de Zulmira; undefined = nada a dizer */
export function topicoTrinco(p: Player): string | undefined {
  if (tem(p, "passaro")) return undefined;
  return chainState(p, PEDIDO_TRINCO) ? "Sobre o outro corvo" : "Que grasnido é esse lá fora?";
}

/** devolve a fala com que a conversa continua */
export async function conversaTrinco(p: Player, m: Mostra, porta: Vector3): Promise<string | undefined> {
  const s = chainState(p, PEDIDO_TRINCO);
  if (!s) {
    const r = await m(
      '"Este no meu ombro é o velho, e o velho já tem dona. O problema é o filhote. Trinco. Pegou a chave da minha despensa faz três anos, amarrou na própria pata, e desde então eu tomo chá sem açúcar."',
      ["E o que se faz?", "§7Agora não"],
    );
    if (r !== 0 || !p.isValid) return undefined;
    const r2 = await m(
      '"Ele só vai com quem prova que escuta. Eu, pelo visto, nunca provei. Tente você, que ainda tem os ouvidos novos. A chave eu resolvo depois."',
      ["Vou ouvir esse pássaro", "§7Agora não"],
    );
    if (r2 !== 0 || !p.isValid) return undefined;
    startChain(p, PEDIDO_TRINCO, porta);
    return LEMBRETE[0];
  }
  if (!s.done && s.step < 3) return LEMBRETE[s.step];
  if (!s.done) {
    const r = await m('"Três anos. E ele vem atrás de você feito pato. E a chave: vai pedir de volta, ou deixa com ele?"', ["Deixa com ele", "Devolva a chave, Trinco"]);
    if (r < 0 || !p.isValid) return undefined;
    passoAdiante(p, PEDIDO_TRINCO);
    conquista(p, "passaro");
    const fim =
      r === 0
        ? '"Boa resposta. Eu tenho outra chave. Sempre tive. É que chá com açúcar engorda."'
        : '"Ele olhou para você, olhou para a chave e guardou a pata debaixo da barriga. Pronto. Agora os dois sabem quem manda."';
    return `${fim} "Leve o Trinco. Quando ele grasnar sem motivo, procure o motivo."`;
  }
  // cumprido e sem o familiar (dados de antes): ele volta
  conquista(p, "passaro");
  return '"Fugiu de você e veio reclamar comigo. Tome de volta."';
}

let ligado = false;
export function startPassaroMissao() {
  if (ligado) return;
  ligado = true;
  system.runInterval(() => {
    try {
      passoDoPedido();
    } catch (e) {
      log("pedido do corvo falhou", String(e));
    }
  }, 2);
}

export const trincoTeste = { cenas, chave };
