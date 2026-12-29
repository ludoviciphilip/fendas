// ======================= NÔMADES (v0.11.30) =======================
// Viajantes dos seis povos na estrada, sozinhos ou em caravana. Cada encontro sorteia quem é, por que viaja, o que
// perdeu, quem levou e onde está. No fim há uma escolha, e a pessoa volta outro dia lembrando dela (até 3 encontros).
// O registro é do MUNDO (worldSet), não do jogador: quem estava junto participa da mesma história.
import { BlockPermutation, Dimension, Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { getData, markDirty, worldGet, worldSet } from "../core/data";
import { distXZ, foraDeCena, fx, isOverworld, log, msg, rand, sound } from "../core/util";
import { addXp } from "../combat/state";
import { killHooks, spawnMob } from "../realm/mobs";
import { RACES, RACE_BY_ID } from "../races/defs";
import { BANDOS, bandosPara, nearAnyVillage, nearWorldSpawn, pickSpawnSpot, spawnBando } from "../world/enemies";
import { conversa, retratoNpc } from "../ui/dialogo";
import { groundSpot, rumo } from "./chains";
import { boatoPara, ouviuPao } from "./historia1";
import { nomesPara } from "../races/nomes";
import { ouviuBoato } from "./pistas";
import { ADEUS, BOATOS, HISTORIAS, Historia, MOTIVO, boatoDe, historiaDe } from "./nomades_historias";

type Estado = "estrada" | "cerco" | "busca" | "volta" | "partiu";
export interface Nomade {
  id: string;
  raca: string;
  papel: number;
  nome: string;
  prof: string;
  motivo: number;
  boato: number;
  hist: string;
  vistas: string[];
  cap: number; // encontros concluídos
  estado: Estado;
  pos: Vector3;
  alvo?: Vector3;
  bando: string; // chave de BANDOS ou "bandidos"
  need: number;
  mortos: number;
  nasceu?: boolean;
  cena?: [number, number, number, string, string?][]; // x, y, z, posto, o que havia antes (mato/neve)
  donos: string[];
  escolha?: number;
  junto: number[]; // papéis de quem viaja junto
  t: number; // última mudança (ms reais)
}

const MAX_CAP = 3;
const VOLTA_MS = 20 * 60e3; // tempo real mínimo até o reencontro
const VALIDADE_MS = 5 * 24 * 3600e3;
const CHANCE = 0.014; // a cada 10 s de exploração: em média um encontro a cada ~12 min
const PROFS = ["Mascate", "Guia de estrada", "Artista de estrada", "Vigia de caravana", "Intérprete", "Mensagens e encomendas"];
const QUEM: Record<string, string> = {
  desbotados: "um bando de gente cinza que não pisca",
  sem_volta: "um bando de feras que já foram gente",
  quebra_juras: "um bando sorridente que tinha jurado não me fazer mal",
  carcereiros: "um bando de guardas com correntes nas mãos",
  ocos: "um bando de construtos sem luz no peito",
  bandidos: "um bando de salteadores",
};
/** o que o jogador encontra montado no lugar (some quando a história termina) */
export const CENA: Record<string, [number, number, number, string, Record<string, string | number | boolean>?][]> = {
  companheiro: [[0, 0, 0, "campfire", { extinguished: true }], [2, 0, 0, "oak_log", { pillar_axis: "x" }]],
  nome: [[0, 0, 0, "coarse_dirt"], [1, 0, 0, "coarse_dirt"], [0, 1, 0, "poppy"], [-1, 0, 0, "mossy_cobblestone_wall"]],
  carta: [[0, 0, 0, "oak_log"], [0, 1, 0, "oak_log"], [1, 0, 0, "oak_leaves", { persistent_bit: true }]],
  sino: [[0, 0, 0, "bell"]],
  caminho: [[0, 0, 0, "mossy_stone_bricks"], [0, 1, 0, "mossy_cobblestone_wall"], [1, 0, 0, "mossy_cobblestone_slab"]],
};

let cache: Nomade[] | undefined;
export const nomades = (): Nomade[] => (cache ??= worldGet<Nomade[]>("nomades", []));
export const salva = () => worldSet("nomades", nomades());
const histDe = (n: Nomade): Historia => historiaDe(n.hist, n.raca);
const tagAlvo = (n: Nomade) => `nomade_alvo:${n.id}`;
const cor = (n: Nomade) => RACE_BY_ID.get(n.raca)!.color;
const titulo = (n: Nomade) => `${n.nome}, ${n.prof.toLowerCase()}`;
function texto(n: Nomade, t: string): string {
  const q = QUEM[n.bando] ?? QUEM.bandidos;
  const r = n.alvo ? rumo(n.alvo.x - n.pos.x, n.alvo.z - n.pos.z) : "horizonte";
  return t.replace(/(^|[.!?] )\{quem\}/g, (_m, a: string) => a + q[0].toUpperCase() + q.slice(1)).replace(/\{quem\}/g, q).replace(/\{rumo\}/g, r);
}
const perto = (dim: Dimension, c: Vector3, r: number) => dim.getPlayers().filter((p) => distXZ(p.location, c) <= r);
const donosPerto = (n: Nomade, c: Vector3, r: number) => perto(world.getDimension("overworld"), c, r).filter((p) => n.donos.includes(p.id));

// ---------------- criar e fazer nascer ----------------
/** põe um viajante na estrada em `pos`. `opts` serve ao reencontro, ao comando e ao teste */
export function criaNomade(p: Player, pos: Vector3, opts: { de?: Nomade; hist?: string; junto?: number; cerco?: boolean } = {}): Nomade {
  const dim = world.getDimension("overworld");
  let bioma = "";
  try {
    bioma = dim.getBiome(pos).id;
  } catch {}
  const bandos = bandosPara(bioma, false).concat(bandosPara(bioma, true));
  const bando = bandos.length && rand.chance(0.75) ? rand.pick(bandos) : "bandidos";
  const usadas = new Set(nomades().filter((q) => q.donos.includes(p.id)).flatMap((q) => q.vistas));
  if (opts.de) opts.de.vistas.forEach((v) => usadas.add(v));
  const livres = HISTORIAS.filter((h) => !usadas.has(h.id));
  const hist = opts.hist ?? rand.pick(livres.length ? livres : HISTORIAS.filter((h) => !opts.de?.vistas.includes(h.id))).id;
  let n: Nomade;
  if (opts.de) {
    n = opts.de;
    Object.assign(n, { hist, bando, pos, estado: "estrada", alvo: undefined, nasceu: false, mortos: 0, need: 0, cena: undefined, t: Date.now(), boato: rand.int(0, BOATOS.length - 1) });
  } else {
    const race = rand.pick(RACES);
    const vivos = new Set(nomades().map((q) => q.nome));
    const papel = rand.int(0, 5);
    const nomes = nomesPara(race.id, papel);
    const nomesLivres = nomes.filter((x) => !vivos.has(x));
    n = {
      id: Date.now().toString(36) + rand.int(0, 1295).toString(36), raca: race.id, papel, nome: rand.pick(nomesLivres.length ? nomesLivres : nomes),
      prof: rand.pick(PROFS), motivo: rand.int(0, 2), boato: rand.int(0, BOATOS.length - 1), hist, vistas: [], cap: 0, estado: "estrada", pos, bando, need: 0, mortos: 0, donos: [],
      junto: Array.from({ length: opts.junto ?? (rand.chance(0.35) ? rand.int(1, 3) : 0) }, () => rand.int(0, 5)), t: Date.now(),
    };
    nomades().push(n);
  }
  if (opts.cerco) {
    n.estado = "cerco";
    n.donos = perto(dim, pos, 64).map((q) => q.id);
  }
  garante(n);
  if (n.estado === "cerco") chamaBando(n, groundSpot(dim, Math.floor(pos.x) + 6, Math.floor(pos.z) + 3) ?? pos);
  salva();
  return n;
}

function nasce(dim: Dimension, n: Nomade, pos: Vector3, papel: number, lider: boolean) {
  const race = RACE_BY_ID.get(n.raca)!;
  const e = dim.spawnEntity("fendas:npc" as never, pos);
  e.addTag("fendas_nomade");
  e.addTag(`nomade:${n.id}`);
  e.addTag(lider ? "nomade_lider" : "nomade_junto");
  e.triggerEvent(`fendas:set_raca_${race.idx}`);
  e.triggerEvent(`fendas:set_papel_${papel}`);
  e.addTag("fendas_papel");
  e.triggerEvent("fendas:fixar"); // parou para descansar: quem recebeu a missão precisa achar a pessoa no mesmo lugar
  e.nameTag = lider ? `${race.color}${n.nome}§r §7— ${n.prof}\n§7viajante` : `${race.color}Viajante§r\n§7com ${n.nome}`;
}
/** mantém a pessoa (e a caravana) de pé enquanto a história está aberta */
function garante(n: Nomade) {
  const dim = world.getDimension("overworld");
  if (!dim.isChunkLoaded(n.pos)) return;
  const eu = dim.getEntities({ tags: [`nomade:${n.id}`] });
  const lideres = eu.filter((e) => e.hasTag("nomade_lider"));
  lideres.slice(1).forEach((e) => e.remove());
  if (!lideres.length) nasce(dim, n, n.pos, n.papel, true);
  const juntos = eu.filter((e) => e.hasTag("nomade_junto"));
  juntos.slice(n.junto.length).forEach((e) => e.remove());
  for (let i = juntos.length; i < n.junto.length; i++) {
    const a = (i / 3) * Math.PI * 2 + 0.6;
    const at = groundSpot(dim, Math.floor(n.pos.x + Math.cos(a) * 3), Math.floor(n.pos.z + Math.sin(a) * 3));
    if (at && Math.abs(at.y - n.pos.y) < 5) nasce(dim, n, at, n.junto[i], false);
  }
}
function chamaBando(n: Nomade, at: Vector3) {
  const dim = world.getDimension("overworld");
  let es: (Entity | undefined)[];
  if (n.bando in BANDOS) es = spawnBando(dim, n.bando, at, tagAlvo(n));
  else es = ["bandido_raso", "bandido_arqueiro", "bandido_raso"].map((k, i) => spawnMob(dim, k, groundSpot(dim, Math.floor(at.x) + i * 2 - 2, Math.floor(at.z) + (i % 2)) ?? at, { tag: tagAlvo(n) }));
  n.need = Math.max(1, es.filter(Boolean).length);
  n.mortos = 0;
  n.nasceu = true;
}

// ---------------- a história ----------------
/** aceita a busca: escolhe o lugar e chama quem está por perto para a mesma história */
export function aceita(n: Nomade, p: Player): boolean {
  if (n.estado !== "estrada") return false;
  if (!n.alvo && !marcaLugar(n)) return false;
  for (const q of perto(world.getDimension("overworld"), n.pos, 32).concat(p)) if (!n.donos.includes(q.id)) n.donos.push(q.id);
  n.estado = "busca";
  n.t = Date.now();
  salva();
  for (const q of donosPerto(n, n.pos, 40)) {
    msg(q, "§7Anotado no Diário, em §fGente da estrada§7.");
    sound(q.dimension, "item.book.page_turn", q.location, 1, 1);
  }
  return true;
}
/** mato rasteiro e neve fina dão lugar à cena e voltam depois */
const RASTEIRO = /^minecraft:(short_grass|fern|snow_layer|leaf_litter|deadbush)$/;
const cabe = (dim: Dimension, x: number, y: number, z: number, noChao: boolean) => {
  const b = dim.getBlock({ x, y, z });
  if (!b || !(b.isAir || RASTEIRO.test(b.typeId))) return false;
  const sob = b.below(1);
  return !noChao || (!!sob && !sob.isAir && !sob.isLiquid && !RASTEIRO.test(sob.typeId));
};
const cenaCabe = (dim: Dimension, hist: string, g: Vector3) => (CENA[hist] ?? []).every(([dx, dy, dz]) => cabe(dim, Math.floor(g.x) + dx, Math.floor(g.y) + dy, Math.floor(g.z) + dz, dy === 0));
/** decide onde está o que se perdeu ANTES da fala, porque a fala diz o rumo */
function marcaLugar(n: Nomade): boolean {
  const dim = world.getDimension("overworld");
  for (const [lo, hi] of [[60, 85], [45, 65], [28, 45]]) {
    for (let i = 0; i < 40; i++) {
      const a = rand.next() * Math.PI * 2;
      const r = lo + rand.next() * (hi - lo);
      const x = Math.floor(n.pos.x + Math.cos(a) * r);
      const z = Math.floor(n.pos.z + Math.sin(a) * r);
      const g = groundSpot(dim, x, z);
      if (!g || Math.abs(g.y - n.pos.y) > 30 || nearAnyVillage(g) || !cenaCabe(dim, n.hist, g)) continue;
      n.alvo = g;
      return true;
    }
  }
  log("nomades: sem lugar para a história perto de", Math.round(n.pos.x), Math.round(n.pos.z));
  return false;
}
function montaCena(n: Nomade) {
  const dim = world.getDimension("overworld");
  const a = n.alvo!;
  n.cena = [];
  if (n.hist === "animal") {
    const b = dim.spawnEntity("minecraft:donkey", groundSpot(dim, Math.floor(a.x) + 3, Math.floor(a.z)) ?? a);
    b.addTag("fendas_nomade");
    b.addTag(`nomade:${n.id}`);
    b.nameTag = "§7Burro";
  }
  for (const [dx, dy, dz, id, st] of CENA[n.hist] ?? []) {
    const pos = { x: Math.floor(a.x) + dx, y: Math.floor(a.y) + dy, z: Math.floor(a.z) + dz };
    const b = dim.getBlock(pos);
    if (!b || !cabe(dim, pos.x, pos.y, pos.z, dy === 0)) continue; // nunca troca um bloco de verdade do mundo
    const antes = b.isAir ? undefined : b.typeId;
    b.setPermutation(BlockPermutation.resolve("minecraft:" + id, st));
    n.cena.push([pos.x, pos.y, pos.z, b.typeId, antes]);
  }
}
/** devolve true quando não sobrou nada para desmontar */
function desmonta(n: Nomade): boolean {
  if (!n.cena?.length) return (n.cena = undefined), true;
  const dim = world.getDimension("overworld");
  if (!dim.isChunkLoaded({ x: n.cena[0][0], y: 64, z: n.cena[0][2] })) return false;
  for (const [x, y, z, id, antes] of [...n.cena].reverse()) {
    const b = dim.getBlock({ x, y, z });
    if (b?.typeId === id) b.setType(antes ?? "minecraft:air");
  }
  n.cena = undefined;
  return true;
}
function achou(n: Nomade) {
  n.estado = "volta";
  n.t = Date.now();
  salva();
  for (const p of donosPerto(n, n.alvo ?? n.pos, 48)) {
    sound(p.dimension, "random.orb", p.location, 0.6, 0.7);
    void conversa(p, "O que restou", texto(n, histDe(n).acha), ["§7Guardar isso comigo"]);
  }
}
/** a escolha vale para todos que viveram a história */
export function conclui(n: Nomade, i: number): boolean {
  if (n.estado !== "volta") return false;
  const h = histDe(n);
  const e = h.escolhas[i] ?? h.escolhas[0];
  n.escolha = i;
  n.vistas.push(h.id);
  n.cap++;
  n.estado = "partiu";
  n.t = Date.now();
  const laco = e.peso === "rep";
  for (const p of donosPerto(n, n.pos, 48)) {
    const d = getData(p);
    d.rep[n.raca] = Math.min(100, (d.rep[n.raca] ?? 0) + (laco ? 10 : 4));
    markDirty(p);
    addXp(p, 80 + 40 * n.cap, "Gente da estrada");
    da(p, "fendas:pena_celeste", laco ? 2 + n.cap : 6 + 3 * n.cap);
    if (n.cap >= MAX_CAP) da(p, "fendas:cristal_brisa", 4);
    msg(p, `§7${n.nome} vai se lembrar disso. ${laco ? `§a+10 de reputação com ${RACE_BY_ID.get(n.raca)!.plural}` : "§eVocê recebeu um bom pagamento"}§7.`);
  }
  salva();
  return true;
}
function da(p: Player, id: string, q: number) {
  const sobra = p.getComponent("minecraft:inventory")?.container?.addItem(new ItemStack(id, q));
  if (sobra) p.dimension.spawnItem(sobra, p.location);
}
/** como a pessoa cumprimenta: motivo da viagem no primeiro encontro, a lembrança da escolha nos seguintes */
export function saudacao(n: Nomade): string {
  if (!n.cap) return MOTIVO[n.raca][n.motivo];
  const h = historiaDe(n.vistas[n.vistas.length - 1], n.raca);
  return `Você! Eu sabia que esta estrada ainda ia dar em você.\n\n${h.escolhas[n.escolha ?? 0].depois}`;
}

const falando = new Set<string>();
async function fala(p: Player, n: Nomade, junto: boolean, papel: number) {
  if (falando.has(p.id)) return;
  falando.add(p.id);
  try {
    const c = cor(n);
    const nome = titulo(n);
    const h = histDe(n);
    const ret = retratoNpc(RACE_BY_ID.get(n.raca)!.idx, papel);
    if (junto) {
      const i = rand.chance(0.4) ? rand.int(0, BOATOS.length - 1) : -1;
      if (i >= 0) ouviuBoato(p, i), ouviuPao(p, i);
      await conversa(p, `Viaja com ${n.nome}`, `${c}"${i >= 0 ? boatoDe(i, n.raca) : rand.pick(RACE_BY_ID.get(n.raca)!.talk)}"`, ["§7Boa viagem"], ret);
    } else if (n.estado === "cerco") {
      msg(p, `${c}${n.nome}: §f"Depois a gente se apresenta! Atrás de você!"`);
    } else if (n.estado === "estrada") {
      let corpo = `"${saudacao(n)}"`;
      for (;;) {
        const r = await conversa(p, nome, c + corpo, [n.cap ? "E agora, o que houve?" : "Você parece ter perdido alguma coisa", "Que notícias você traz?", "§7Boa viagem"], ret);
        if (r === 1) {
          n.boato = boatoPara(p, n.boato);
          corpo = `"${boatoDe(n.boato, n.raca)}"`;
          ouviuBoato(p, n.boato);
          ouviuPao(p, n.boato);
          continue;
        }
        if (r !== 0 || n.estado !== "estrada") return;
        break;
      }
      if (!n.alvo && !marcaLugar(n)) return void (await conversa(p, nome, `${c}"Deixa pra lá. Por aqui não tem nem onde perder as coisas."`, ["§7Boa viagem"], ret));
      const r = await conversa(p, nome, `${c}"${texto(n, h.abre)}"`, ["Vou ver o que encontro", "§7Hoje não posso"], ret);
      if (r === 0) aceita(n, p);
    } else if (n.estado === "busca") {
      if (!n.donos.includes(p.id)) n.donos.push(p.id), salva();
      await conversa(p, nome, `${c}"Ainda não? Tudo bem. Daqui eu não saio.\n\n${texto(n, h.abre)}"`, ["§7Já volto"], ret);
    } else if (n.estado === "volta") {
      const r = await conversa(p, nome, `${c}"${texto(n, h.volta)}"`, [h.escolhas[0].botao, h.escolhas[1].botao, "§7Preciso pensar"], ret);
      if ((r === 0 || r === 1) && conclui(n, r)) await conversa(p, nome, `${c}"${h.escolhas[r].fala}${n.cap >= MAX_CAP ? "\n\n" + ADEUS[n.raca] : ""}"`, ["§7Boa viagem"], ret);
    } else msg(p, `${c}${n.nome}: §f"A estrada é comprida. A gente se vê."`);
  } finally {
    falando.delete(p.id);
  }
}

// ---------------- relógio ----------------
function andamento(n: Nomade) {
  const dim = world.getDimension("overworld");
  if (n.estado === "partiu") {
    desmonta(n);
    return;
  }
  garante(n);
  if (n.estado === "cerco") {
    if (n.mortos >= n.need) {
      Object.assign(n, { estado: "estrada", nasceu: false, mortos: 0, need: 0, t: Date.now() }); // zera o ataque: a busca conta os próprios alvos
      salva();
      for (const p of perto(dim, n.pos, 48)) msg(p, `${cor(n)}${n.nome}: §f"Eu já tinha até escolhido as últimas palavras. Eram péssimas. Chega mais."`);
    } else repoe(n, n.pos);
    return;
  }
  if (n.estado !== "busca" || !n.alvo) return;
  const a = n.alvo;
  const aqui = donosPerto(n, a, 44);
  if (!aqui.length || !dim.isChunkLoaded(a)) return;
  if (histDe(n).tipo === "caca") {
    if (!n.nasceu) chamaBando(n, a), salva();
    else if (n.mortos >= n.need) achou(n);
    else repoe(n, a);
  } else {
    if (!n.nasceu) (n.nasceu = true), montaCena(n), salva();
    fx(dim, "fendas:mote", { x: a.x, y: a.y + 1, z: a.z }, { color: [1, 0.86, 0.5, 1], count: 3, speed: 0.4, size: 0.08 });
    if (aqui.some((p) => distXZ(p.location, a) < 4.5 && Math.abs(p.location.y - a.y) < 6)) achou(n);
  }
}
/** se o alvo sumiu sem morrer (queda, sol, limpeza), nasce outro para a história não travar */
const vazio = new Map<string, number>();
function repoe(n: Nomade, at: Vector3) {
  const dim = world.getDimension("overworld");
  if (!dim.isChunkLoaded(at) || !perto(dim, at, 44).length) return;
  const vivos = dim.getEntities({ tags: [tagAlvo(n)] }).length;
  if (vivos) return void vazio.delete(n.id);
  const v = (vazio.get(n.id) ?? 0) + 1;
  vazio.set(n.id, v);
  if (v < 5) return;
  vazio.delete(n.id);
  const kinds = n.bando in BANDOS ? BANDOS[n.bando].comuns : ["bandido_raso", "bandido_arqueiro"];
  for (let i = n.mortos; i < n.need; i++) spawnMob(dim, rand.pick(kinds), groundSpot(dim, Math.floor(at.x) + rand.int(-4, 4), Math.floor(at.z) + rand.int(-4, 4)) ?? at, { tag: tagAlvo(n) });
}
/** guia discreto: só o assunto, a distância e o rumo */
function guia(p: Player) {
  if (foraDeCena.has(p.id)) return;
  let melhor: { d: number; t: string } | undefined;
  for (const n of nomades()) {
    if (!n.donos.includes(p.id) || (n.estado !== "busca" && n.estado !== "volta")) continue;
    const q = n.estado === "busca" ? n.alvo! : n.pos;
    const d = distXZ(p.location, q);
    if (d < 8 || d > 260 || (melhor && melhor.d < d)) continue;
    melhor = { d, t: `§6${n.estado === "busca" ? histDe(n).coisa : n.nome + " espera"}§7 · ${Math.round(d)} blocos ao §f${rumo(q.x - p.location.x, q.z - p.location.z)}` };
  }
  if (melhor) p.onScreenDisplay.setActionBar(melhor.t);
}
const longe = new Map<string, number>();
function limpeza() {
  const dim = world.getDimension("overworld");
  const L = nomades();
  let mudou = false;
  for (const n of [...L]) {
    const some = () => {
      if (n.cap && n.cap < MAX_CAP) n.estado = "partiu"; // já se conheciam: fica para outro dia
      else L.splice(L.indexOf(n), 1);
      mudou = true;
    };
    if (n.estado === "estrada" || n.estado === "cerco") {
      const c = perto(dim, n.pos, 110).length ? 0 : (longe.get(n.id) ?? 0) + 1;
      longe.set(n.id, c);
      if (c >= 3) longe.delete(n.id), some();
    } else if (n.estado === "partiu") {
      if (n.cap >= MAX_CAP && Date.now() - n.t > VALIDADE_MS && desmonta(n)) L.splice(L.indexOf(n), 1), (mudou = true);
    } else if (Date.now() - n.t > VALIDADE_MS && desmonta(n)) some();
  }
  // limite do registro: some primeiro quem partiu há mais tempo
  const idos = L.filter((n) => n.estado === "partiu" && !n.cena?.length).sort((a, b) => a.t - b.t);
  while (idos.length > 40) L.splice(L.indexOf(idos.shift()!), 1), (mudou = true);
  if (mudou) salva();
  const abertos = new Map(L.map((n) => [n.id, n]));
  for (const e of dim.getEntities({ tags: ["fendas_nomade"] })) {
    const n = abertos.get(e.getTags().find((t) => t.startsWith("nomade:"))?.slice(7) ?? "");
    if ((!n || n.estado === "partiu") && !perto(dim, e.location, 36).length) e.remove(); // vai embora quando ninguém está olhando
  }
  for (const e of dim.getEntities({ tags: ["fendas_mob"] })) {
    const t = e.getTags().find((q) => q.startsWith("nomade_alvo:"));
    if (t && !["cerco", "busca"].includes(abertos.get(t.slice(12))?.estado ?? "")) e.remove();
  }
}
/** um encontro natural perto do jogador; exportado para o teste do caminho natural */
export function encontro(p: Player, chance = CHANCE): Nomade | undefined {
  const dim = p.dimension;
  if (!isOverworld(dim) || Math.random() >= chance || nearWorldSpawn(p.location) || nearAnyVillage(p.location)) return undefined;
  const L = nomades();
  if (L.some((n) => n.estado !== "partiu" && distXZ(n.pos, p.location) < 160)) return undefined;
  if (L.some((n) => (n.estado === "busca" || n.estado === "volta") && n.donos.includes(p.id))) return undefined; // uma história por vez
  const t = pickSpawnSpot(dim, p.location);
  const spot = t && groundSpot(dim, Math.floor(t.x), Math.floor(t.z));
  if (!spot || Math.abs(spot.y - p.location.y) > 20) return undefined;
  const velhos = L.filter((n) => n.estado === "partiu" && n.cap < MAX_CAP && n.donos.includes(p.id) && Date.now() - n.t > VOLTA_MS && !n.cena?.length);
  const de = velhos.length && rand.chance(0.6) ? rand.pick(velhos) : undefined;
  const n = criaNomade(p, spot, { de, cerco: !de && rand.chance(0.25) });
  log(`nomade ${n.nome} (${n.raca}) ${n.estado} cap ${n.cap} ${n.hist} @ ${Math.round(spot.x)} ${Math.round(spot.z)}`);
  for (const q of perto(dim, spot, 64)) msg(q, n.estado === "cerco" ? `§cGritos na estrada, ao §f${rumo(spot.x - q.location.x, spot.z - q.location.z)}§c.` : n.cap ? `§7Alguém acena de longe, ao §f${rumo(spot.x - q.location.x, spot.z - q.location.z)}§7. Você conhece esse aceno.` : `§7Há alguém na estrada, ao §f${rumo(spot.x - q.location.x, spot.z - q.location.z)}§7.`);
  return n;
}

/** página "Gente da estrada" do Diário: anotação do personagem + resumo em linguagem direta */
/** uma entrada por pessoa encontrada: primeiro as histórias em aberto (com `sei`), depois quem já seguiu viagem */
export function encontrosDe(p: Player): { nome: string; texto: string; sei?: string }[] {
  const meus = nomades().filter((n) => n.donos.includes(p.id)).sort((a, b) => b.t - a.t);
  const aberta = (n: Nomade) => n.estado === "busca" || n.estado === "volta";
  return [
    ...meus.filter(aberta).map((n) => {
      const h = histDe(n);
      const q = n.estado === "busca" ? n.alvo! : n.pos;
      const onde = `a uns ${Math.round(distXZ(p.location, q) / 10) * 10} blocos ao ${rumo(q.x - p.location.x, q.z - p.location.z)}, perto de X ${Math.round(q.x)} Z ${Math.round(q.z)}`;
      return { nome: n.nome, texto: texto(n, h.nota) + (n.estado === "volta" ? "\n\n" + texto(n, h.acha) : ""), sei: n.estado === "volta" ? `Encontrei. ${n.nome} espera ${onde}.` : h.tipo === "caca" ? `Quem levou está ${onde}. Vai ter luta.` : `O lugar fica ${onde}.` };
    }),
    ...meus.filter((n) => n.cap > 0 && !aberta(n)).map((n) => ({ nome: n.nome, texto: `${titulo(n)}. Perdeu ${n.vistas.map((v) => historiaDe(v, n.raca).coisa).join(", ")}.\n\n${n.cap >= MAX_CAP ? "Nos despedimos." : "Acho que ainda nos vemos."}` })),
  ];
}
export function notasEstrada(p: Player): string {
  const meus = nomades().filter((n) => n.donos.includes(p.id));
  const out: string[] = [];
  for (const n of meus.filter((q) => q.estado === "busca" || q.estado === "volta")) {
    const h = histDe(n);
    const q = n.estado === "busca" ? n.alvo! : n.pos;
    const onde = `~${Math.round(distXZ(p.location, q) / 10) * 10} blocos ao ${rumo(q.x - p.location.x, q.z - p.location.z)}, perto de X ${Math.round(q.x)} Z ${Math.round(q.z)}`;
    const sei = n.estado === "volta" ? `encontrei. ${n.nome} espera, ${onde}.` : h.tipo === "caca" ? `quem levou está a ${onde}. Vai ter luta.` : `o lugar fica a ${onde}.`;
    out.push(`${cor(n)}${titulo(n)}§r\n§7§o${texto(n, h.nota)}${n.estado === "volta" ? "\n" + texto(n, h.acha) : ""}§r\n§fO que eu sei: §e${sei}`);
  }
  const idos = meus.filter((n) => n.cap > 0 && n.estado !== "busca" && n.estado !== "volta").sort((a, b) => b.t - a.t).slice(0, 8);
  if (idos.length) out.push("§6Quem já cruzou meu caminho§r\n" + idos.map((n) => `§7• ${cor(n)}${n.nome}§7: ${n.vistas.map((v) => historiaDe(v, n.raca).coisa).join(", ")}.${n.cap >= MAX_CAP ? " Nos despedimos." : " Acho que ainda nos vemos."}`).join("\n"));
  return out.length ? out.join("\n\n") : "§7§oPáginas em branco. Dizem que a estrada, longe das vilas, tem mais gente do que parece.";
}

/** /fendas:invocar nomade | caravana | cerco */
export function invocaNomade(p: Player, tipo: string): boolean {
  if (!isOverworld(p.dimension)) return false;
  const v = p.getViewDirection();
  const L = Math.hypot(v.x, v.z) || 1;
  const g = groundSpot(p.dimension, Math.floor(p.location.x + (v.x / L) * 6), Math.floor(p.location.z + (v.z / L) * 6)) ?? p.location;
  const de = tipo === "reencontro" ? nomades().find((n) => n.estado === "partiu" && n.cap < MAX_CAP && n.donos.includes(p.id) && !n.cena?.length) : undefined;
  if (tipo === "reencontro" && !de) return false;
  criaNomade(p, g, { de, junto: tipo === "caravana" ? 3 : tipo === "nomade" ? 0 : undefined, cerco: tipo === "cerco" });
  return true;
}
export const NOMADE_TIPOS = ["nomade", "caravana", "cerco", "reencontro"];

export function startNomades() {
  killHooks.push((_k, dead) => {
    let t: string | undefined;
    try {
      t = dead.getTags().find((q) => q.startsWith("nomade_alvo:"));
    } catch {}
    const n = t && nomades().find((q) => q.id === t!.slice(12));
    if (n) n.mortos++, salva();
  });
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    const tags = ev.target.getTags();
    const t = tags.find((q) => q.startsWith("nomade:"));
    if (!t || ev.target.typeId !== "fendas:npc") return;
    ev.cancel = true;
    const p = ev.player;
    const n = nomades().find((q) => q.id === t.slice(7));
    if (n) {
      const papel = Number(ev.target.getComponent("minecraft:mark_variant")?.value ?? n.papel);
      system.run(() => void fala(p, n, tags.includes("nomade_junto"), papel));
    }
  });
  const seguro = (nome: string, f: () => void) => () => {
    try {
      f();
    } catch (e) {
      log("nomades:", nome, "falhou", String(e));
    }
  };
  system.runInterval(seguro("andamento", () => nomades().forEach(andamento)), 20);
  system.runInterval(seguro("guia", () => world.getAllPlayers().filter((p) => isOverworld(p.dimension)).forEach(guia)), 40);
  system.runInterval(seguro("encontro", () => world.getAllPlayers().forEach((p) => encontro(p))), 200);
  system.runInterval(seguro("limpeza", limpeza), 300);
}
