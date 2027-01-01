// Itens que se conquistam jogando. Roteiro e intenção: docs/privado (fora do Git; não resumir em commit, wiki nem lista de testes).
// O que é de cada jogador fica salvo nele (missão em data.chains, prêmio em data.guardadas); os combates vivem só na memória e,
// se o servidor cair, o que sobrar deles é varrido. Teste: fendas:simguardadas
import { Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { ajustaGrupo } from "../boss/coop";
import { maoEsquerda } from "../build/scaling";
import { ESCUDOS, aoDefender } from "../combat/guarda_dados";
import { getData, markDirty, saveData } from "../core/data";
import { entregaUnico } from "../core/entregas";
import { COL, distXZ, fx, isOverworld, living, log, msg, sound } from "../core/util";
import { chaoEm } from "../magia/seguidores";
import { spawnMob } from "../realm/mobs";
import { conversa } from "../ui/dialogo";
import { abadias, pontoNoMundo } from "../world/abadia";
import { ABADIA } from "../world/abadia_dados";
import { estruturasProntas } from "../world/castles";
import { CHAINS, chainState, passoAdiante, registerChain, startChain } from "./chains";
import { sabe } from "./pistas";
import { PISTAS_MUNDO, ancora, aoLerPista, idDiario } from "./pistas_mundo";

export const FOICE = "fendas:ultimo_sineiro";
export const PORTAO_ID = "fendas:escudo_portao";
export const LUA_ID = "fendas:escudo_lua";

export const MISSAO = "guardada_a";
/** passos da missão: juntar, fazer, enfrentar, responder */
export const PASSO = { vozes: 0, toque: 1, luta: 2, fim: 3 };
export const VOZES = ["voz_torre", "voz_castelo", "voz_acampamento"];
export const PEDRA = "voz_pedra";
export const REGRA = {
  /** o eco leva isto para morrer; tocar antes perde a conta */
  eco: 80,
  /** depois disto a conta recomeça sem aviso */
  espera: 400,
  toques: 3,
  /** golpes segurados antes de o adversário cair */
  golpes: 3,
  /** agachado no lugar, com escudo */
  agachado: 60,
  /** quem está até aqui conta como junto */
  junto: 48,
  /** sem ninguém de pé por isto, o combate se desfaz */
  abandono: 200,
};
export const TAG_LUTA = "fendas_guardada";
/** as sims não esperam o calendário e medem o caminho sem o puxão */
export const teste: { fase?: number; semPuxao?: boolean } = {};
const TAG_NPC = "fendas_guardada_npc";
const NOME_NPC = "O Sineiro";

registerChain({
  id: MISSAO,
  title: "O toque sem resposta",
  lugar: "à abadia",
  // "reach" sem local: quem avança é este módulo
  steps: [
    { type: "reach", need: VOZES.length, text: "Outros ouviram o sino. Procure o que deixaram escrito: quem olhava o céu, quem guardava um portão e quem dorme ao relento." },
    { type: "reach", text: "Junte o que leu e faça, na pedra da abadia, o que o sineiro fazia." },
    { type: "reach", text: "Alguma coisa ouviu. Fique junto da pedra da abadia e não a deixe falar sozinha." },
    { type: "reach", text: "Ele ainda espera uma resposta, junto da pedra." },
  ],
  rewardXp: 600,
});

// ---------------- prêmio ----------------
export const jaGanhou = (p: Player, id: string) => !!getData(p).guardadas?.includes(id);
/** uma vez por pessoa: marca e entrega na mesma volta; mochila cheia e caído esperam na fila */
export function premia(p: Player, id: string): boolean {
  if (!p.isValid || jaGanhou(p, id)) return false;
  const d = getData(p);
  d.guardadas = [...(d.guardadas ?? []), id];
  markDirty(p);
  entregaUnico(p, "item:" + id);
  saveData(p);
  return true;
}
const online = (ids: Iterable<string>) => {
  const s = new Set(ids);
  return world.getAllPlayers().filter((p) => p.isValid && s.has(p.id));
};
const perto = (c: Vector3, r: number) => world.getAllPlayers().filter((p) => p.isValid && isOverworld(p.dimension) && distXZ(p.location, c) <= r && Math.abs(p.location.y - c.y) <= 24);

// ---------------- combates ----------------
interface Bicho {
  kind: string;
  nome?: string;
  hp?: number;
}
interface Combate {
  centro: Vector3;
  ondas: Bicho[][];
  onda: number;
  vivos: { e: Entity; q: Bicho }[];
  /** quem esteve junto em algum momento */
  gente: Set<string>;
  sozinho: number;
  refeitos: number;
  /** há quanto tempo a onda dura */
  dura: number;
  vence: (gente: Player[]) => void;
}
export const combates = new Map<string, Combate>();
const PASSO_COMBATE = 10;

/** raio, a pé, em que se procura onde pôr quem chega */
const ALCANCE = 7;
/** células a que se chega andando a partir do centro (degrau de até 1): ficam de fora o telhado, o outro lado da parede e o
 *  próprio centro, que pode ter um bloco */
export function pontosLivres(dim: Dimension, centro: Vector3): Vector3[] {
  const x0 = Math.floor(centro.x), z0 = Math.floor(centro.z);
  const visto = new Set([x0 + "," + z0]);
  const fila: Vector3[] = [{ x: x0, y: centro.y, z: z0 }];
  const achados: Vector3[] = [];
  for (let i = 0; i < fila.length; i++) {
    const de = fila[i];
    for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const x = de.x + dx, z = de.z + dz;
      if (visto.has(x + "," + z) || Math.hypot(x - x0, z - z0) > ALCANCE) continue;
      const y = chaoEm(dim, x + 0.5, de.y, z + 0.5);
      if (y === undefined || Math.abs(y - de.y) > 1.05 || Math.abs(y - centro.y) > 1.6) continue;
      visto.add(x + "," + z);
      fila.push({ x, y, z });
      achados.push({ x: x + 0.5, y, z: z + 0.5 });
    }
  }
  return achados;
}
/** o ponto do quinhão `i` de `n` em volta do centro; sem chão nenhum, junto de alguém de pé */
function vaga(c: Combate, i: number, n: number): Vector3 | undefined {
  const livres = pontosLivres(world.getDimension("overworld"), c.centro);
  const longe = livres.filter((p) => distXZ(p, c.centro) >= 3);
  const rumo = (i / Math.max(1, n)) * Math.PI * 2;
  const nota = (p: Vector3) => {
    const giro = Math.atan2(p.z - c.centro.z, p.x - c.centro.x) - rumo;
    return Math.abs(Math.atan2(Math.sin(giro), Math.cos(giro))) * 3 + Math.abs(distXZ(p, c.centro) - 5);
  };
  const serve = longe.length ? longe : livres;
  return serve.sort((p, q) => nota(p) - nota(q))[0] ?? perto(c.centro, 40).find(living)?.location;
}

function nasce(c: Combate, q: Bicho, i: number, n: number): Entity | undefined {
  const dim = world.getDimension("overworld");
  const onde = vaga(c, i, n);
  if (!onde) return undefined;
  const e = spawnMob(dim, q.kind, onde, { tag: TAG_LUTA, name: q.nome, hpmul: q.hp });
  if (!e) return undefined;
  ajustaGrupo(e, perto(c.centro, 40).length);
  fx(dim, "fendas:mist", e.location, { color: [0.55, 0.65, 0.85, 0.6], count: 10, radius: 0.8 });
  return e;
}

function chamaOnda(c: Combate): boolean {
  const onda = c.ondas[c.onda];
  c.vivos = [];
  c.dura = 0;
  onda.forEach((q, i) => {
    const e = nasce(c, q, i, onda.length);
    if (e) c.vivos.push({ e, q });
  });
  return c.vivos.length > 0;
}

export function desfaz(chave: string, aviso?: string): void {
  const c = combates.get(chave);
  if (!c) return;
  combates.delete(chave);
  for (const { e } of c.vivos) {
    try {
      if (e.isValid) e.remove();
    } catch {}
  }
  if (aviso) for (const p of online(c.gente)) msg(p, aviso);
}

export function comeca(chave: string, centro: Vector3, ondas: Bicho[][], vence: (gente: Player[]) => void): boolean {
  if (combates.has(chave)) return false;
  const c: Combate = { centro, ondas, onda: 0, vivos: [], gente: new Set(perto(centro, 40).map((p) => p.id)), sozinho: 0, refeitos: 0, dura: 0, vence };
  combates.set(chave, c);
  if (chamaOnda(c)) return true;
  desfaz(chave, "§7Nada veio. Tente outra vez daqui a pouco.");
  return false;
}

const caidos = new Set<string>();
function tickCombates(): void {
  for (const [chave, c] of combates) {
    const gente = perto(c.centro, 40).filter(living);
    for (const p of gente) c.gente.add(p.id);
    if (!gente.length) {
      if ((c.sozinho += PASSO_COMBATE) >= REGRA.abandono) desfaz(chave, "§7O que veio foi embora sem resposta. Dá para chamar de novo.");
      continue;
    }
    c.sozinho = 0;
    c.dura += PASSO_COMBATE;
    // quem ficou atrás de parede ou noutro piso vem até alguém: a onda nunca fica presa
    const puxa = !teste.semPuxao && c.dura >= 600 && c.dura % 300 < PASSO_COMBATE;
    let falta = 0;
    for (const v of c.vivos) {
      if (caidos.has(v.e.id)) continue;
      falta++;
      if (!v.e.isValid) {
        // sumiu sem morrer (varredura, pedaço descarregado): volta
        const e = ++c.refeitos <= 6 ? nasce(c, v.q, 0, 1) : undefined;
        if (e) v.e = e;
        else {
          desfaz(chave, "§7O silêncio engoliu tudo. Tente outra vez daqui a pouco.");
          break;
        }
      } else if (distXZ(v.e.location, c.centro) > 36) {
        const volta = vaga(c, 0, 1);
        if (volta) v.e.tryTeleport(volta);
      }
      else if (puxa && !gente.some((p) => distXZ(p.location, v.e.location) < 4 && Math.abs(p.location.y - v.e.location.y) < 2)) v.e.tryTeleport(gente[0].location);
    }
    if (falta || !combates.has(chave)) continue;
    if (++c.onda < c.ondas.length) {
      if (!chamaOnda(c)) desfaz(chave, "§7Nada mais veio. Tente outra vez daqui a pouco.");
      continue;
    }
    combates.delete(chave);
    c.vence(online(c.gente));
  }
  if (!combates.size) caidos.clear();
}

/** sobras de um combate que o servidor não terminou */
function varre(): void {
  const meus = new Set([...combates.values()].flatMap((c) => c.vivos.map((v) => v.e.id)));
  for (const e of world.getDimension("overworld").getEntities({ tags: [TAG_LUTA] })) if (!meus.has(e.id)) e.remove();
}

// ---------------- a missão ----------------
const passoDe = (p: Player) => {
  const s = chainState(p, MISSAO);
  return s && !s.done ? s.step : undefined;
};
/** leva a pessoa até o passo `alvo` (quem ainda não tinha a missão passa a ter) */
function puxa(p: Player, alvo: number): void {
  if (jaGanhou(p, FOICE)) return;
  if (!chainState(p, MISSAO)) startChain(p, MISSAO);
  while ((passoDe(p) ?? 99) < alvo) passoAdiante(p, MISSAO);
}

export function contaVozes(p: Player): void {
  if (passoDe(p) !== PASSO.vozes) return;
  const s = chainState(p, MISSAO)!;
  const n = VOZES.filter((v) => sabe(p, "lugar:" + v)).length;
  if (n >= VOZES.length) return passoAdiante(p, MISSAO);
  if (n !== s.have) {
    s.have = n;
    markDirty(p);
    msg(p, `§e${CHAINS.get(MISSAO)!.title}§7: ${n}/${VOZES.length}`);
  }
}

const toques = new Map<string, { n: number; t: number }>();
const deNoite = () => {
  const t = world.getTimeOfDay();
  return t >= 13000 && t < 23000;
};
const chaveLuta = (pos: Vector3) => `a:${Math.round(pos.x)},${Math.round(pos.z)}`;
function sinoEm(pos: Vector3): Vector3 {
  const s = abadias().find((a) => distXZ(a.center, pos) < 60);
  return s ? pontoNoMundo(s.center, ABADIA.sino) : { x: pos.x, y: pos.y + 20, z: pos.z };
}

export const ONDAS_A: Bicho[][] = [
  [{ kind: "procissao_andarilho" }, { kind: "procissao_andarilho" }, { kind: "procissao_lanterneiro" }],
  [{ kind: "procissao_guia", nome: "§cO Último da Fila", hp: 3 }],
];

function venceuToque(gente: Player[]): void {
  for (const p of gente) {
    if (jaGanhou(p, FOICE)) continue;
    puxa(p, PASSO.fim);
    msg(p, "§7A fila se apaga. Fica alguém ao lado da pedra, olhando para cima.");
  }
}

/** um toque na pedra; devolve o que aconteceu */
export function toca(p: Player, pos: Vector3): "dia" | "luta" | "toque" | "cedo" | "chamou" {
  const chave = chaveLuta(pos);
  if (combates.has(chave)) return "luta";
  if (!deNoite()) {
    msg(p, "§7A pedra não responde enquanto há sol.");
    return "dia";
  }
  const agora = system.currentTick;
  const antes = toques.get(chave);
  const passou = antes ? agora - antes.t : Infinity;
  if (antes && passou < REGRA.eco) {
    toques.delete(chave);
    for (const q of perto(pos, 16)) msg(q, "§7Um toque atropela o outro. O sino se cala.");
    sound(p.dimension, "block.bell.hit", pos, 1, 0.4);
    return "cedo";
  }
  const n = antes && passou <= REGRA.espera ? antes.n + 1 : 1;
  const sino = sinoEm(pos);
  for (const [t, vol, tom] of [[0, 6, 0.55], [30, 3, 0.52], [60, 1.2, 0.5]] as const)
    system.runTimeout(() => {
      for (const q of perto(pos, 40)) q.playSound("block.bell.hit", { location: sino, volume: vol, pitch: tom });
    }, Math.max(1, t));
  fx(p.dimension, "fendas:ring", { x: pos.x + 0.5, y: pos.y + 0.6, z: pos.z + 0.5 }, { color: COL.sagrado, radius: 1 + n, count: 12 * n });
  if (n < REGRA.toques) {
    toques.set(chave, { n, t: agora });
    for (const q of perto(pos, 16)) msg(q, "§7O sino da torre responde à pedra, longe.");
    return "toque";
  }
  toques.delete(chave);
  if (!comeca(chave, { x: pos.x + 0.5, y: pos.y, z: pos.z + 0.5 }, ONDAS_A, venceuToque)) return "toque";
  for (const q of perto(pos, 16)) {
    puxa(q, PASSO.luta);
    msg(q, "§7Do escuro vêm lanternas em fila.");
  }
  return "chamou";
}

type Mostra = (fala: string, respostas: string[]) => Promise<number>;
const falando = new Set<string>();
const REPLICAS = [
  "\"Vocês. Aqui embaixo.\"\n\nEle demora a entender. \"Então era só olhar para o lado.\"",
  "\"Pode ser. Quem toca não manda na resposta.\"\n\nEle quase sorri. \"Só manda em continuar ouvindo.\"",
  "\"Descansar.\"\n\nEle repete devagar, como uma palavra de outra língua. \"Alguém fica escutando, então?\"",
];
export async function responde(p: Player, mostra?: Mostra): Promise<void> {
  if (passoDe(p) !== PASSO.fim || falando.has(p.id)) return;
  const id = p.id;
  falando.add(id);
  const m: Mostra = mostra ?? ((f, r) => conversa(p, NOME_NPC, f, r));
  try {
    if ((await m("\"Três. Eu ouvi três.\"\n\nEle não olha para você. Olha para cima, como quem ainda conta.\n\n\"Vieram de lá?\"", ["Fomos nós", "Ainda pode haver resposta", "Pode descansar"])) < 0) return;
    const s = chainState(p, MISSAO);
    if (!p.isValid || !s || s.done) return;
    const r = (await m("\"Faz tanto tempo que ninguém me responde que eu já tinha esquecido de perguntar quem.\"", ["Responder: fomos nós", "Responder: continue ouvindo", "Responder: descanse"]));
    if (r < 0 || !p.isValid || passoDe(p) !== PASSO.fim) return;
    (s.resp ??= {})[PASSO.fim] = r;
    await m(REPLICAS[r] + "\n\n\"Leve. Ficou pesado demais para quem só queria ouvir.\"", ["Receber"]);
    // a resposta já foi dada: fechar a última fala não perde o prêmio
    if (!p.isValid || passoDe(p) !== PASSO.fim) return;
    passoAdiante(p, MISSAO);
    premia(p, FOICE);
  } catch (e) {
    log("guardadas: conversa interrompida", String(e));
  } finally {
    falando.delete(id);
  }
}

/** quem espera a resposta aparece ao lado da pedra, e some quando não há mais quem a dê */
export function cuidaDoNpc(pedra: Vector3): void {
  const dim = world.getDimension("overworld");
  if (!dim.isChunkLoaded(pedra)) return;
  const ja = dim.getEntities({ type: "fendas:npc", tags: [TAG_NPC], location: pedra, maxDistance: 12 });
  const vem = perto(pedra, 40).some((p) => passoDe(p) === PASSO.fim);
  ja.slice(vem ? 1 : 0).forEach((q) => {
    fx(dim, "fendas:mist", q.location, { color: [0.7, 0.8, 1, 0.5], count: 8, radius: 1 });
    q.remove();
  });
  if (!vem || ja.length) return;
  const y = chaoEm(dim, pedra.x + 1.5, pedra.y, pedra.z + 0.5) ?? pedra.y;
  const n = dim.spawnEntity("fendas:npc" as never, { x: pedra.x + 1.5, y, z: pedra.z + 0.5 });
  n.addTag(TAG_NPC);
  n.triggerEvent("fendas:set_raca_3");
  n.triggerEvent("fendas:set_papel_4");
  n.addTag("fendas_papel");
  n.triggerEvent("fendas:fixar");
  n.nameTag = `§e${NOME_NPC}`;
}

/** a pedra: a primeira leitura abre a missão; depois ela é usada */
function lePedra(p: Player, pos: Vector3): boolean {
  if (jaGanhou(p, FOICE)) return false;
  const passo = passoDe(p);
  if (passo === undefined) {
    // quem está junto começa junto
    for (const q of [p, ...perto(pos, 16).filter((o) => o.id !== p.id)]) {
      if (jaGanhou(q, FOICE) || !startChain(q, MISSAO)) continue;
      contaVozes(q);
    }
    return false;
  }
  if (passo === PASSO.vozes) {
    contaVozes(p);
    return false;
  }
  if (passo === PASSO.fim) void responde(p);
  else toca(p, pos);
  return true;
}

// ---------------- o adversário e a porta ----------------
const ADVERSARIO = "fendas:carcereiro_diretor";
const P_GOLPES = "fendas:guardada_golpes";
const P_QUEM = "fendas:guardada_quem";
const ultimoGolpe = new Map<string, number>();
export function segurou(p: Player, fonte: Entity | undefined): void {
  if (!fonte?.isValid || fonte.typeId !== ADVERSARIO) return;
  if (system.currentTick - (ultimoGolpe.get(fonte.id) ?? -99) < 5) return;
  ultimoGolpe.set(fonte.id, system.currentTick);
  const n = Number(fonte.getDynamicProperty(P_GOLPES) ?? 0) + 1;
  fonte.setDynamicProperty(P_GOLPES, n);
  const quem = String(fonte.getDynamicProperty(P_QUEM) ?? "").split(",").filter(Boolean);
  if (!quem.includes(p.id)) fonte.setDynamicProperty(P_QUEM, [...quem, p.id].join(","));
  if (n === REGRA.golpes) msg(p, "§7Ele hesita. Faz muito tempo que ninguém segura a porta contra ele.");
}
export function caiuAdversario(e: Entity): void {
  if (Number(e.getDynamicProperty(P_GOLPES) ?? 0) < REGRA.golpes) return;
  const quem = String(e.getDynamicProperty(P_QUEM) ?? "").split(",");
  const gente = new Set([...online(quem), ...perto(e.location, REGRA.junto)]);
  for (const p of gente) if (premia(p, PORTAO_ID)) msg(p, "§6Ele solta a porta que guardava. Agora é sua.");
}

// ---------------- a lua ----------------
export const ONDAS_C: Bicho[][] = [
  [{ kind: "cultista_iniciado" }, { kind: "cultista_iniciado" }, { kind: "fanatico_adaga" }],
  [{ kind: "fanatico_adaga", nome: "§cDevoto da Metade Escura", hp: 3 }],
];
export const meiaLua = () => {
  const f = teste.fase ?? (world.getMoonPhase() as number);
  return f === 2 || f === 6;
};
const abaixado = new Map<string, number>();
const PISTA_LUA = "lugar:marca_lua";
/** o ponto de observação da torre mais próxima, se a pessoa está nele */
function noMirante(p: Player): Vector3 | undefined {
  const q = PISTAS_MUNDO.find((x) => idDiario(x) === PISTA_LUA)!;
  for (const s of estruturasProntas()) {
    if (s.raceId !== q.arte || distXZ(p.location, s.center) > 60) continue;
    const a = ancora(q, s.center);
    if (a && distXZ(p.location, a) <= 7 && Math.abs(p.location.y - a.y) <= 3) return a;
  }
  return undefined;
}
function venceuLua(gente: Player[]): void {
  for (const p of gente) if (premia(p, LUA_ID)) msg(p, "§bA outra metade desce e se encaixa no que você carrega.");
}
/** chamado a cada 10 ticks com o lugar já conferido */
export function esperaALua(p: Player, onde: Vector3, ticks = 10): "nada" | "esperando" | "fora" | "desceu" {
  const chave = "c:" + Math.round(onde.x) + "," + Math.round(onde.z);
  const escudo = maoEsquerda(p);
  if (!p.isSneaking || !escudo || !ESCUDOS[escudo.typeId] || jaGanhou(p, LUA_ID) || combates.has(chave)) {
    abaixado.delete(p.id);
    return "nada";
  }
  const t = (abaixado.get(p.id) ?? 0) + ticks;
  abaixado.set(p.id, t);
  if (t < REGRA.agachado) return "esperando";
  abaixado.delete(p.id);
  if (!meiaLua() || !deNoite()) {
    if (sabe(p, PISTA_LUA)) msg(p, "§7Nada desce. O céu ainda não está como no desenho.");
    return "fora";
  }
  if (!comeca(chave, { x: p.location.x, y: p.location.y, z: p.location.z }, ONDAS_C, venceuLua)) return "nada";
  sound(p.dimension, "beacon.activate", p.location, 1, 0.7);
  for (const q of perto(onde, 16)) msg(q, "§7A luz desce pela metade. Não foi só você que esperava.");
  return "desceu";
}

// ---------------- ligações ----------------
export function startGuardadas(): void {
  aoLerPista[PEDRA] = lePedra;
  aoDefender.push(segurou);
  world.afterEvents.entityDie.subscribe((ev) => {
    const e = ev.deadEntity;
    try {
      if (e.typeId === "minecraft:player") return;
      if (e.hasTag(TAG_LUTA)) caidos.add(e.id);
      else if (e.typeId === ADVERSARIO) caiuAdversario(e);
    } catch (err) {
      log("guardadas: queda", String(err));
    }
  });
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    if (!ev.target.hasTag(TAG_NPC)) return;
    ev.cancel = true;
    const p = ev.player;
    system.run(() => p.isValid && void responde(p));
  });
  system.runInterval(() => {
    try {
      tickCombates();
      for (const p of world.getAllPlayers()) {
        if (!isOverworld(p.dimension)) continue;
        const onde = p.isSneaking ? noMirante(p) : undefined;
        if (onde) esperaALua(p, onde);
        else abaixado.delete(p.id);
      }
    } catch (e) {
      log("guardadas: passo", String(e));
    }
  }, PASSO_COMBATE);
  system.runInterval(() => {
    try {
      if (!world.getAllPlayers().length) return;
      varre();
      for (const p of world.getAllPlayers()) contaVozes(p);
      const q = PISTAS_MUNDO.find((x) => x.id === PEDRA)!;
      for (const s of abadias()) {
        const a = ancora(q, s.center);
        if (a && perto(a, 56).length) cuidaDoNpc(a);
      }
    } catch (e) {
      log("guardadas: ronda", String(e));
    }
  }, 40);
}
