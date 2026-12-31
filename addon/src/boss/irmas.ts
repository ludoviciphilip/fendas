/**
 * As Três Irmãs, chefes do coven (regras de docs/CHEFES.md). Uma principal ataca e vai para cima (investidas), outra apoia de longe, a terceira observa na
 * pedra dela, e trocam. Cada uma tem a própria vida; quem cai deixa um golpe para as outras, e a ordem das quedas muda
 * o fim. A última queima o que resta e tenta um ritual no fogo verde, que o grupo pode interromper.
 * A luta começa com o coven limpo, agachando junto ao fogo. Os golpes estão em boss/irmas_golpes.ts.
 * Nada da luta é gravado além de "já foram acordadas": depois de um reinício, o que sobrou é varrido.
 */
import { entregaDoLugar } from "../magia/artefatos_dados";
import { Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { CONQUISTA } from "../build/fontes";
import { depoisDasBarreiras, getMarks } from "../combat/combat";
import { apaga } from "../core/vfx";
import { xpDeChefe } from "../combat/xp";
import { saveData, worldGet, worldSet } from "../core/data";
import { add, distXZ, fx, golpeAgora, hashStr, health, living, log, msg, mul, now, rand, rng, showTitle, sound, up } from "../core/util";
import { premioDoChefe } from "../magia/supremas";
import { spawnMob } from "../realm/mobs";
import { guardasDePe, covens, meio, pontoNoMundo, type Sitio } from "../world/coven";
import { COVEN } from "../world/coven_dados";
import { noiteDeRitual } from "../world/coven_ritual";
import { BREJO, CHEGADA, COR, FINAIS, LUTO, NOMES, SOZINHA } from "./irmas_falas";
import { APOIO, Cena, DANO, DE, EST, GOLPES, HERANCA, INVESTIDA, Irma, PALIDO, Papel, Qual, VERDE, alcanceDe, anota, arte, clareia, efeito, em, formaDe, limpaDesenhos, mostra, passaPerigos, poe, pontas, registro, rumo, solo, sozinho, toca, vira } from "./irmas_golpes";
import { abreNevoa, registraForma, vigiaArena } from "./nevoa";

export const TAG_IRMA = "fendas_irma";
export const TAG_SELO = "fendas_irmas_selo";
const SELO = "fendas:selo_ritual";
export const BRASA = "fendas:brasa_das_irmas";
/** o que serve de oferenda para quem não quer esperar a lua */
export const OFERENDAS = [BRASA, "minecraft:golden_apple"];
export const REGRAS = {
  gesto: 60, // agachado junto ao fogo: 3 s
  perto: 4,
  abandono: 200, // 10 s sem ninguém de pé na arena
  parada: 3600, // 3 min sem ninguém ferir ninguém
  troca: 360,
  /** distância mínima entre dois golpes cheios de irmãs diferentes: sozinho e em grupo */
  folgaSo: 30,
  folga: 16,
  /** em volta de uma investida (e entre dois golpes grandes), nada marcado de outra irmã por 2 s */
  folgaInvestida: 44,
  vidaPorPessoa: 0.85,
  posturaPorPessoa: 0.6,
  brejoEm: 0.5,
  ritualEm: 0.25,
  ultimaNoMaximo: 0.6,
  observando: 0.4,
  veu: 0.5,
  guarda: 0.2,
  prazo: 400,
  cura: 0.12,
};
export const vidaPara = (n: number) => 1 + REGRAS.vidaPorPessoa * (Math.min(6, Math.max(1, n)) - 1);
const posturaPara = (n: number) => 1 + REGRAS.posturaPorPessoa * (Math.min(6, Math.max(1, n)) - 1);
/** passa vida e postura de um tamanho de grupo para outro; a fração da barra não muda */
function ajusta(e: Entity, de: number, para: number) {
  e.setDynamicProperty("fendas:hpmul", (Number(e.getDynamicProperty("fendas:hpmul") ?? 1) * vidaPara(para)) / vidaPara(de));
  e.setDynamicProperty("fendas:postmax", (Number(e.getDynamicProperty("fendas:postmax") ?? 200) * posturaPara(para)) / posturaPara(de));
}
const TIPO: Record<Qual, string> = { hag: "irma_hag", triste: "irma_triste", maj: "irma_majestosa" };
const ORDEM: Qual[] = ["hag", "triste", "maj"];
/** distância que cada uma gosta de manter do alvo */
const DISTANCIA: Record<string, number> = { hag: 3, brejo: 2.5, triste: 11, maj: 7 };
const VELOCIDADE: Record<string, number> = { hag: 0.12, brejo: 0.09, triste: 0.1, maj: 0.09 };
/** quem lidera chega mais perto e anda mais depressa (ainda abaixo do passo do jogador: quem alcança é a investida) */
const DIST_LIDER: Record<string, number> = { hag: 2.5, brejo: 2.2, triste: 4, maj: 3.5 };
const VEL_LIDER: Record<string, number> = { hag: 0.17, brejo: 0.15, triste: 0.15, maj: 0.15 };
const lidera = (I: Irma) => I.papel === "principal" || I.papel === "final";

interface Ritual {
  selos: Entity[];
  prazoEm: number;
  luzEm: number;
  fechando: boolean;
}
export interface Luta extends Cena {
  key: string;
  sitio: Sitio;
  id: string;
  comecou: number;
  grupo: number;
  trocaEm: number;
  ordem: Qual[];
  participantes: Set<string>;
  vazioDesde?: number;
  ultimoDano: number;
  ritual?: Ritual;
  ritualFeito: boolean;
  /** irmãs caindo ou mudando de forma: entidade que sai depois do clipe */
  saindo: { e: Entity; em: number }[];
  vigiaEm: number;
  /** a próxima investida de qualquer uma delas só depois disto */
  investeEm: number;
  fim?: boolean;
}

const lutas = new Map<string, Luta>();
export const irmasTeste = {
  lutas,
  registro,
  /** lugares de teste, além dos covens do mundo */
  sitios: [] as Sitio[],
  pausa: false,
  folgaUsada: 0,
  comeca: (s: Sitio) => comeca(s),
  acaba: (L: Luta) => acaba(L, false),
  usa: (L: Luta, q: Qual, g: string, alvo: Player) => usa(L, L.irmas.find((i) => i.q === q)!, g, alvo),
  salta: (L: Luta, q: Qual, para: Vector3) => salta(L, L.irmas.find((i) => i.q === q)!, para),
  /** o que o gancho decidiu no último golpe numa irmã, para o teste dizer por que um golpe não contou */
  golpe: undefined as undefined | { q: Qual; motivo: string; papel: Papel; fase: string; bruto: number; dano: number; vida: number },
  /** como se o servidor tivesse reiniciado: a memória some, as entidades ficam */
  esquece: () => lutas.clear(),
  varre: () => varre(),
};

const chaveDesperto = (s: Sitio) => `irmas_desperto_${s.key}`;
export const desperto = (s: Sitio) => worldGet<boolean>(chaveDesperto(s), false);
export const desperta = (s: Sitio, v: boolean) => worldSet(chaveDesperto(s), v);

// ------------------------------------------------------------------ começo
export const fogoDe = (s: Sitio): Vector3 => meio(pontoNoMundo(s.center, COVEN.centro));
export function arenaDe(s: Sitio) {
  const a = COVEN.arena;
  const de = pontoNoMundo(s.center, { dx: a.x0, dy: a.y0, dz: a.z0 }),
    ate = pontoNoMundo(s.center, { dx: a.x1, dy: a.y0, dz: a.z1 });
  return { x0: de.x, x1: ate.x + 1, z0: de.z, z1: ate.z + 1, chao: de.y };
}
const naArena = (L: Luta, p: Vector3, folga = 1) => p.x >= L.arena.x0 - folga && p.x <= L.arena.x1 + folga && p.z >= L.arena.z0 - folga && p.z <= L.arena.z1 + folga && p.y > L.chao - 4 && p.y < L.chao + 16;

const daArena = (L: Luta) => world.getDimension("overworld").getPlayers({ location: L.fogo, maxDistance: 30 }).filter((p) => living(p) && naArena(L, p.location));

function fala(L: Luta, q: Qual, texto: string) {
  anota("fala:" + q + ":" + texto);
  for (const id of L.participantes) {
    const p = world.getAllPlayers().find((x) => x.id === id);
    if (p) msg(p, `${COR[q]}${NOMES[q]}§f: §o${texto}`);
  }
}
function titulo(L: Luta, sub: string) {
  for (const p of L.gente) showTitle(p, "§2As Três Irmãs", { subtitle: sub, fadeInDuration: 8, stayDuration: 45, fadeOutDuration: 12 });
}

function nasce(L: Luta, q: Qual, onde: Vector3, brejo = false): Entity | undefined {
  const e = spawnMob(world.getDimension("overworld"), brejo ? "irma_hag_brejo" : TIPO[q], onde, { name: COR[q] + NOMES[q] + (brejo ? " do Brejo" : "") });
  if (!e) return undefined;
  e.addTag(TAG_IRMA);
  e.addTag("fendas_inimigo");
  ajusta(e, 1, L.grupo);
  return e;
}

/** começa a luta neste coven; devolve o motivo quando não dá */
export function comeca(s: Sitio): string | Luta {
  if (lutas.has(s.key)) return "Elas já estão de pé.";
  const dim = world.getDimension("overworld");
  if (!dim.isChunkLoaded(s.center)) return "O lugar ainda está adormecido.";
  const a = arenaDe(s);
  const L: Luta = {
    key: s.key,
    sitio: s,
    id: "irmas:" + s.key,
    comecou: now(),
    chao: a.chao,
    arena: a,
    fogo: fogoDe(s),
    fila: [],
    perigos: [],
    irmas: [],
    gente: [],
    marcados: [],
    batido: new Map(),
    zonas: [],
    grupo: 1,
    trocaEm: now() + REGRAS.troca,
    ordem: [],
    participantes: new Set(),
    ultimoDano: now(),
    ritualFeito: false,
    saindo: [],
    vigiaEm: 0,
    investeEm: now() + 90,
    desenhos: new Map(),
  };
  L.gente = daArena(L);
  L.grupo = Math.max(1, Math.min(6, L.gente.length));
  for (const p of L.gente) L.participantes.add(p.id);
  // uma principal, outra no apoio, a terceira na pedra
  const papeis: Record<Qual, Papel> = { hag: "principal", triste: "apoio", maj: "observa" };
  for (const q of ORDEM) {
    const posto = meio(pontoNoMundo(s.center, COVEN.irmas[{ maj: 0, triste: 1, hag: 2 }[q]]));
    const e = nasce(L, q, posto);
    if (!e) {
      for (const i of L.irmas) i.e.remove();
      return "Algo calou as pedras.";
    }
    const I: Irma = { q, e, vida: health(e)!.currentValue, brejo: false, caida: false, papel: papeis[q], vez: 0, livreEm: now() + 50, ocupadaAte: 0, abertaAte: 0, veuAte: 0, intocavelAte: now() + 30, recarga: {}, herdou: [], dir: { x: 0, y: 0, z: -1 }, posto, estado: -1, avisos: [] };
    mostra(I, EST.idle);
    vira(I, L.fogo);
    arte(I, `splash_${q}`, posto, 1.6);
    L.irmas.push(I);
  }
  lutas.set(s.key, L);
  registraForma(L.id, { t: "caixa", x0: a.x0, x1: a.x1, z0: a.z0, z1: a.z1, y0: a.chao - 3, y1: a.chao + 14, chao: a.chao });
  vigia(L);
  anota("comeco", L.grupo);
  sound(dim, "mob.wither.spawn", L.fogo, 1.5, 1.4);
  titulo(L, "§7O fogo verde reconhece a casa.");
  CHEGADA.forEach(([q, texto], k) => em(L, undefined, 8 + k * 26, () => fala(L, q, texto)));
  log("irmãs: luta começa", s.key, "grupo", L.grupo);
  return L;
}

// ------------------------------------------------------------------ fim
function vigia(L: Luta) {
  const chefe = L.irmas.find((i) => !i.caida && living(i.e))?.e;
  if (chefe) vigiaArena({ siteId: L.id, centro: { ...L.fogo, y: L.chao }, raio: 18, chefe, grupo: true });
}
function tiraSelos(L: Luta) {
  for (const s of L.ritual?.selos ?? []) if (s.isValid) s.remove();
  if (L.ritual) L.ritual.selos = [];
}
function acaba(L: Luta, venceu: boolean) {
  if (L.fim) return;
  L.fim = true;
  L.fila = [];
  L.perigos = [];
  limpaDesenhos(L, true);
  for (const I of L.irmas) I.avisos.splice(0).forEach(apaga);
  tiraSelos(L);
  abreNevoa(L.id, venceu ? "vitória" : "luta desfeita");
  for (const I of L.irmas) {
    if (!I.e.isValid) continue;
    if (venceu) continue; // a última ainda está caindo
    arte(I, `splash_${I.q}`, I.e.location, 2);
    I.e.remove();
  }
  if (!venceu) {
    for (const x of L.saindo) if (x.e.isValid) x.e.remove();
    lutas.delete(L.key);
  }
  anota(venceu ? "vitoria" : "desfeita");
  log("irmãs:", venceu ? "vencidas" : "luta desfeita", L.key);
}

function premia(L: Luta) {
  xpDeChefe(world.getAllPlayers().filter((p) => L.participantes.has(p.id)), "irma_hag", 260, "As Três Irmãs");
  for (const id of L.participantes) {
    const p = world.getAllPlayers().find((x) => x.id === id);
    if (!p?.isValid) continue;
    const r = rng((hashStr(L.id + p.id) ^ now()) >>> 0);
    const itens = [new ItemStack(BRASA, 1), new ItemStack("fendas:pena_celeste", r.int(10, 16)), new ItemStack("minecraft:diamond", r.int(2, 4)), new ItemStack("minecraft:emerald", r.int(4, 8))];
    const inv = p.getComponent("minecraft:inventory")?.container;
    for (const it of itens) {
      const sobra = inv?.addItem(it);
      if (!inv || sobra) p.dimension.spawnItem(sobra ?? it, p.location);
    }
    msg(p, "§2Uma §aBrasa das Três§2 ficou na sua mão. §7O fogo verde a reconheceria.");
    const deu = CONQUISTA.ligada && premioDoChefe(p, "tres_irmas");
    entregaDoLugar(p, "tres_irmas");
    if (!deu) showTitle(p, "§2O coven se calou", { subtitle: "§7As três pedras ficam.", fadeInDuration: 10, stayDuration: 50, fadeOutDuration: 15 });
    saveData(p);
    anota("premio:" + p.id);
  }
}

// ------------------------------------------------------------------ quedas e formas
const vivas = (L: Luta) => L.irmas.filter((i) => !i.caida);
function corta(L: Luta, I: Irma) {
  // cortada no meio do salto ou do mergulho: volta ao chão
  if ((I.golpe === "salto" || I.golpe === "mergulho") && I.e.isValid) I.e.teleport(solo(L, I.e.location));
  I.vez++;
  I.golpe = undefined;
  I.ocupadaAte = 0;
  I.avisos.splice(0).forEach(apaga);
  L.marcados = L.marcados.filter((m) => m.q !== I.q);
  L.zonas = L.zonas.filter((z) => z.q !== I.q);
}
/** pose longa sem golpe (luto, rugido) */
function ocupa(L: Luta, I: Irma, estado: number, t: number) {
  corta(L, I);
  toca(L, I, estado);
  I.ocupadaAte = I.livreEm = now() + t;
  em(L, I, t, () => mostra(I, EST.idle));
}

function viraBrejo(L: Luta, I: Irma) {
  corta(L, I);
  I.brejo = true;
  I.intocavelAte = now() + 80;
  I.ocupadaAte = I.livreEm = now() + 80;
  mostra(I, EST.cai);
  anota("brejo");
  const velha = I.e;
  const fracao = () => {
    const h = health(velha)!;
    return h.currentValue / h.effectiveMax;
  };
  em(L, I, 36, () => {
    const f = velha.isValid ? fracao() : REGRAS.brejoEm;
    const onde = velha.isValid ? velha.location : I.posto;
    const e = nasce(L, "hag", onde, true);
    if (!e) return;
    const h = health(e)!;
    h.setCurrentValue(Math.max(1, h.effectiveMax * f));
    I.vida = h.currentValue;
    if (velha.isValid) velha.remove();
    I.e = e;
    I.estado = -1;
    ocupa(L, I, EST.luto, 40);
    vira(I, L.gente[0]?.location ?? L.fogo);
    vigia(L);
    sound(e.dimension, "mob.ravager.roar", e.location, 1.5, 0.5);
    arte(I, "splash_hag", e.location, 3);
    arte(I, "onda_hag", up(e.location, 0.1), 1);
    arte(I, "ossos", e.location, 2);
    fala(L, "hag", BREJO);
  });
}

function cai(L: Luta, I: Irma) {
  if (I.caida) return;
  corta(L, I);
  I.caida = true;
  L.ordem.push(I.q);
  anota("cai:" + I.q);
  L.perigos = L.perigos.filter((p) => p.dona !== I.q);
  if (I.e.isValid) {
    I.estado = -1;
    mostra(I, EST.cai);
    sound(I.e.dimension, "mob.witch.death", I.e.location, 1.6, 0.7);
    arte(I, `clarao_${I.q}`, up(I.e.location, 1.4), 2.5);
    L.saindo.push({ e: I.e, em: now() + 36 });
  }
  const restam = vivas(L);
  if (!restam.length) {
    const ultima = I.q;
    const chave = L.ordem.join(",");
    anota("final:" + chave);
    fala(L, ultima, FINAIS[chave] ?? "");
    desperta(L.sitio, false);
    premia(L);
    acaba(L, true);
    return;
  }
  for (const o of restam) {
    o.herdou.push(I.q);
    o.veuAte = 0;
    if (!(o.brejo && o.ocupadaAte > now() && o.intocavelAte > now())) ocupa(L, o, EST.luto, 40);
  }
  restam.forEach((o, k) => em(L, undefined, 10 + k * 30, () => fala(L, o.q, LUTO[o.q + ">" + I.q] ?? "")));
  if (restam.length === 2) {
    restam[0].papel = "principal";
    restam[1].papel = "apoio";
    L.trocaEm = now() + REGRAS.troca;
    titulo(L, "§7Uma cadeira ficou vazia.");
  } else {
    const u = restam[0];
    u.papel = "final";
    // a última queima o que resta: a fase final é curta
    const h = health(u.e);
    if (h && h.currentValue > h.effectiveMax * REGRAS.ultimaNoMaximo) h.setCurrentValue((u.vida = h.effectiveMax * REGRAS.ultimaNoMaximo));
    titulo(L, SOZINHA[u.q]);
  }
  vigia(L);
}

// ------------------------------------------------------------------ ritual no fogo
export const numSelos = (n: number) => Math.min(4, 2 + Math.floor((Math.max(1, n) - 1) / 2));
function comecaRitual(L: Luta, I: Irma) {
  corta(L, I);
  L.ritualFeito = true;
  L.perigos = [];
  L.zonas = [];
  anota("ritual");
  const lugar = clareia(L, add(L.fogo, { x: 0, y: 0, z: 2.5 }));
  I.intocavelAte = now() + 20;
  I.ocupadaAte = I.livreEm = now() + 100000;
  desliza(L, I, lugar);
  em(L, I, 10, () => vira(I, L.fogo));
  em(L, I, 14, () => {
    mostra(I, EST.magia);
    sound(I.e.dimension, "block.end_portal.spawn", L.fogo, 0.8, 1.4);
    const R = L.ritual!;
    const n = numSelos(L.grupo);
    for (let k = 0; k < n; k++) {
      const a = (k / n) * Math.PI * 2 + 0.6;
      const q = clareia(L, add(L.fogo, { x: Math.cos(a) * 6, y: 0, z: Math.sin(a) * 6 }));
      const s = I.e.dimension.spawnEntity(SELO as any, up(q, 0.8));
      s.addTag(TAG_SELO);
      s.addTag("fendas_inimigo");
      s.addTag("fendas_boss_add");
      s.nameTag = "§2Vela das Irmãs";
      s.setDynamicProperty("fendas:posto", up(q, 0.8));
      R.selos.push(s);
      arte(I, "aviso_maj", up(q, 0.05), 0.9);
      arte(I, "labareda", q, 1, rumo(q, L.fogo));
    }
    R.prazoEm = now() + REGRAS.prazo;
    anota("selos", R.selos.length);
  });
  L.ritual = { selos: [], prazoEm: 0, luzEm: now() + 120, fechando: false };
  titulo(L, "§2As pedras se inclinam para o fogo.");
}
function cuidaRitual(L: Luta, I: Irma) {
  const R = L.ritual!;
  if (!R.prazoEm || R.fechando) return;
  const t = now();
  for (const s of R.selos) {
    if (!living(s)) continue;
    const q = s.getDynamicProperty("fendas:posto") as Vector3;
    if (distXZ(s.location, q) > 0.2) s.teleport(q);
    // o selo e a chama de cada vela se renovam enquanto ela está de pé
    if (t % 70 === 0) arte(I, "aviso_maj", up(q, 0.05), 0.9);
    if (t % 24 === 0) arte(I, `clarao_maj`, up(q, 0.6), 1.2);
    if (t % 6 === 0) poe(I.e, "fendas:streak", up(q, 0.4), { color: VERDE, dir: rumo(q, L.fogo), radius: 1.5, size: 0.07, life: 0.4 });
  }
  if (!R.selos.some(living)) {
    anota("ritual:quebrado");
    tiraSelos(L);
    L.ritual = undefined;
    corta(L, I);
    mostra(I, EST.cansada);
    I.abertaAte = I.ocupadaAte = I.livreEm = t + 120;
    em(L, I, 120, () => mostra(I, EST.idle));
    sound(I.e.dimension, "random.glass", L.fogo, 2, 0.5);
    titulo(L, "§7O fogo engasga.");
    return;
  }
  // as que caíram ainda sopram uma luz de vez em quando
  if (t >= R.luzEm && L.gente.length) {
    R.luzEm = t + 90;
    anota("aviso:luz");
    efeito(L, { tipo: "luz", dona: I.q, pos: clareia(L, L.fogo), raio: 0.8, nasce: t + 24, ate: t + 160, dano: DANO.luz, vel: 0.1, alvo: L.gente[rand.int(0, L.gente.length - 1)].id });
  }
  if (t < R.prazoEm) return;
  // prazo: aviso longo, uma onda a partir do fogo e um pouco de vida de volta
  R.fechando = true;
  anota("ritual:completo");
  anota("aviso:onda");
  // segura conjurando e só então ergue: o fogo estoura no impacto do clipe
  mostra(I, EST.magia);
  em(L, I, 18, () => toca(L, I, EST.area));
  sound(I.e.dimension, "mob.warden.sonic_charge", L.fogo, 2, 0.8);
  for (let k = 1; k < 40; k += 8) em(L, I, k, () => arte(I, "splash_maj", L.fogo, 1.5 + k / 20));
  em(L, I, 40, () => {
    tiraSelos(L);
    L.ritual = undefined;
    const h = health(I.e)!;
    h.setCurrentValue((I.vida = Math.min(h.effectiveMax, h.currentValue + h.effectiveMax * REGRAS.cura)));
    sound(I.e.dimension, "mob.warden.sonic_boom", L.fogo, 1.5, 0.8);
    for (const q of pontas(I, "area")) arte(I, `clarao_${I.q}`, q, 1.8);
    arte(I, "selo_cai", L.fogo, 2.5);
    L.perigos = [];
    efeito(L, { tipo: "anel", dona: I.q, pos: solo(L, L.fogo), raio: 12, nasce: now(), ate: now() + 30, dano: DANO.onda, vel: 0.5, ja: new Set() });
    mostra(I, EST.cansada);
    I.abertaAte = I.ocupadaAte = I.livreEm = now() + 60;
    em(L, I, 60, () => mostra(I, EST.idle));
  });
}

// ------------------------------------------------------------------ condução
const passoDe = (L: Luta) => (L.gente.length > 1 ? REGRAS.folga : REGRAS.folgaSo);

/** o golpe, se couber sem cair junto de outro */
function cabe(L: Luta, I: Irma, g: string): boolean {
  const folga = passoDe(L);
  const G = GOLPES[g];
  // com a troca no meio de um golpe, três poderiam agir juntas
  if (L.irmas.filter((o) => o !== I && o.golpe).length >= 2) return false;
  return G.impactos.every((o) => L.marcados.every((m) => m.q === I.q || Math.abs(m.t - (now() + o)) >= (G.investida || m.investida || (G.grande && m.grande) ? REGRAS.folgaInvestida : folga)));
}
export const investindo = (L: Luta) => L.irmas.some((o) => !!o.golpe && !!GOLPES[o.golpe].investida);
/** a líder vai para cima quando o alvo está ao alcance e nenhuma outra investida corre */
function investida(L: Luta, I: Irma, alvo: Player): string | undefined {
  if (!lidera(I) || now() < L.investeEm || investindo(L)) return undefined;
  const g = INVESTIDA[formaDe(I)];
  const G = GOLPES[g];
  const d = distXZ(alvo.location, I.e.location);
  if (now() < (I.recarga[g] ?? 0) || d < G.perto! || d > G.longe! || Math.abs(alvo.location.y - L.chao) > 3 || !cabe(L, I, g)) return undefined;
  return g;
}
export function usa(L: Luta, I: Irma, g: string, alvo: Player) {
  const G = GOLPES[g];
  corta(L, I);
  I.golpe = g;
  I.ultimo = g;
  anota("usa:" + I.q + ":" + g);
  for (const o of G.impactos) {
    L.marcados.push({ t: now() + o, q: I.q, investida: G.investida, grande: G.grande });
    anota("impacto:" + I.q + ":" + g, now() + o);
  }
  if (G.recarga) I.recarga[g] = now() + G.recarga;
  if (G.investida) {
    anota("investida:" + I.q);
    L.investeEm = now() + G.dura + 60;
  }
  G.faz(L, I, alvo);
  // sozinha no fim, o descanso é curto; no apoio, é longo
  const descanso = I.papel === "final" ? 10 : I.papel === "apoio" ? (L.gente.length > 1 ? 70 : 130) : 16;
  I.ocupadaAte = now() + G.dura;
  I.livreEm = I.ocupadaAte + descanso;
  em(L, I, G.dura, () => {
    I.golpe = undefined;
    mostra(I, EST.idle);
  });
}
function escolheGolpe(L: Luta, I: Irma, alvo: Player): string | undefined {
  const d = distXZ(alvo.location, I.e.location);
  let pool = I.papel === "apoio" ? APOIO[formaDe(I)] : [...DE[formaDe(I)], ...I.herdou.map((q) => HERANCA[q])];
  if (I.papel === "apoio") pool = [...pool, ...I.herdou.map((q) => HERANCA[q])];
  const op = [...new Set(pool)].filter((g) => {
    const G = GOLPES[g];
    if (g === "veu" && !L.irmas.some((o) => o !== I && !o.caida)) return false;
    // sozinho, o que fica na arena só entra com ela limpa
    if (G.efeito && sozinho(L) && (L.perigos.length || L.irmas.some((o) => o !== I && o.golpe && GOLPES[o.golpe].efeito))) return false;
    return now() >= (I.recarga[g] ?? 0) && d <= (G.corpo ? alcanceDe(I, G) + 0.8 : (G.longe ?? 99)) && d >= (G.perto ?? 0) && cabe(L, I, g);
  });
  const peso = (g: string) => GOLPES[g].peso * (g === I.ultimo ? 0.3 : 1);
  let s = rand.next() * op.reduce((a, g) => a + peso(g), 0);
  for (const g of op) if ((s -= peso(g)) <= 0) return g;
  return undefined;
}

/** anda um passo na direção de `para`; devolve se andou */
function anda(L: Luta, I: Irma, para: Vector3, vel: number): boolean {
  const q = clareia(L, para);
  const o = I.e.location;
  const d = distXZ(o, q);
  if (d < 0.4) return false;
  const r = rumo(o, q);
  const k = Math.min(vel, d);
  let prox = { x: o.x + r.x * k, y: L.chao, z: o.z + r.z * k };
  // o fogo fica no meio: contorna em vez de atravessar
  if (distXZ(prox, L.fogo) < 3 && distXZ(q, L.fogo) > 3) {
    const u = rumo(L.fogo, prox);
    prox = { x: L.fogo.x + u.x * 3, y: L.chao, z: L.fogo.z + u.z * 3 };
  }
  I.e.teleport(solo(L, prox));
  return true;
}
/** o clipe 'passo': parada no começo, o deslocamento entre 0,1 e 0,45 s, e o pouso */
function desliza(L: Luta, I: Irma, q: Vector3) {
  toca(L, I, EST.passo);
  const de = { ...I.e.location };
  for (let t = 2; t <= 9; t++)
    em(L, I, t, () => {
      const f = (t - 1) / 8;
      I.e.teleport(f < 1 ? { x: de.x + (q.x - de.x) * f, y: Math.max(de.y, q.y), z: de.z + (q.z - de.z) * f } : q);
    });
}
/** some num passo de sombra e reaparece em `para` */
function salta(L: Luta, I: Irma, para: Vector3) {
  corta(L, I);
  anota("passo:" + I.q);
  I.ocupadaAte = I.livreEm = now() + 16;
  const q = clareia(L, para);
  sound(I.e.dimension, "mob.endermen.portal", I.e.location, 1, 0.7);
  poe(I.e, "fendas:smoke", up(q, 0.6), { color: [0.3, 0.35, 0.55, 0.7], count: 14, radius: 0.7, size: 0.6, speed: 0.5 });
  desliza(L, I, q);
  em(L, I, 13, () => mostra(I, EST.idle));
}
/** o ponto da arena mais longe de toda a gente */
function refugio(L: Luta, I: Irma): Vector3 {
  const pontos = [0, 1, 2, 3, 4, 5, 6, 7].map((i) => add(L.fogo, { x: Math.cos((i * Math.PI) / 4) * 11, y: 0, z: Math.sin((i * Math.PI) / 4) * 11 }));
  const longe = (q: Vector3) => Math.min(...L.gente.map((p) => distXZ(p.location, q)), 99) - distXZ(q, I.e.location) * 0.1;
  return pontos.map((q) => clareia(L, q)).sort((a, b) => longe(b) - longe(a))[0];
}

function conduz(L: Luta, I: Irma) {
  const t = now();
  const m = getMarks(I.e);
  if (t < m.stunUntil) {
    // postura quebrada: corta o golpe e abre a brecha
    if (I.golpe) {
      corta(L, I);
      mostra(I, EST.cansada);
      I.abertaAte = m.stunUntil;
      I.livreEm = m.stunUntil + 10;
      em(L, I, m.stunUntil - t, () => mostra(I, EST.idle));
    }
    return;
  }
  const alvo = [...L.gente].sort((a, b) => distXZ(a.location, I.e.location) - distXZ(b.location, I.e.location))[0];
  if (!alvo) return;
  if (t < I.ocupadaAte) return;
  if (I.papel === "observa") {
    const andou = anda(L, I, I.posto, 0.18);
    if (andou) vira(I, I.posto);
    else vira(I, L.fogo);
    mostra(I, andou ? EST.anda : EST.observa);
    return;
  }
  if (irmasTeste.pausa) return void mostra(I, EST.idle);
  // a da lanterna não deixa chegar perto de graça
  if (I.q === "triste" && I.papel === "apoio" && distXZ(alvo.location, I.e.location) < 4.5 && t >= (I.recarga.passo ?? 0)) {
    I.recarga.passo = t + (L.gente.length > 1 ? 140 : 220);
    return salta(L, I, refugio(L, I));
  }
  const voando = L.gente.find((p) => p.location.y > L.chao + 3.5);
  if (voando && t >= I.livreEm && t >= (I.recarga.raio ?? 0) && cabe(L, I, "raio")) return usa(L, I, "raio", voando);
  if (t >= I.livreEm) {
    const vez = L.gente.length > 1 && rand.next() < 0.45 ? L.gente[rand.int(0, L.gente.length - 1)] : alvo;
    const g = investida(L, I, vez) ?? escolheGolpe(L, I, vez);
    if (g) return usa(L, I, g, vez);
  }
  // sem golpe agora: busca a distância que gosta
  const quer = I.papel === "apoio" ? Math.max(9, DISTANCIA[formaDe(I)]) : lidera(I) ? DIST_LIDER[formaDe(I)] : DISTANCIA[formaDe(I)];
  const vel = lidera(I) ? VEL_LIDER[formaDe(I)] : VELOCIDADE[formaDe(I)];
  const d = distXZ(alvo.location, I.e.location);
  let andou = false;
  if (d > quer + 0.5) {
    if (d > quer + 9 && t >= (I.recarga.passo ?? 0)) {
      I.recarga.passo = t + 100;
      return salta(L, I, add(alvo.location, mul(rumo(alvo.location, I.e.location), quer)));
    }
    andou = anda(L, I, add(alvo.location, mul(rumo(alvo.location, I.e.location), quer)), vel);
  } else if (d < quer - 3) andou = anda(L, I, add(I.e.location, mul(rumo(alvo.location, I.e.location), 2)), vel * 0.6);
  else if (I.papel === "apoio") {
    // no apoio ela rodeia, em vez de esperar parada
    const r = rumo(alvo.location, I.e.location);
    const lado = I.q === "maj" ? -1 : 1;
    andou = anda(L, I, add(I.e.location, { x: -r.z * lado * 2, y: 0, z: r.x * lado * 2 }), 0.05);
  }
  vira(I, alvo.location);
  mostra(I, andou ? EST.anda : EST.idle);
}

function troca(L: Luta) {
  const v = vivas(L);
  // só espera a investida em curso: esperar todas paradas atrasava a troca e uma irmã ficava sem liderar
  if (v.length < 2 || investindo(L)) return;
  const papeis: Papel[] = v.length === 3 ? ["principal", "apoio", "observa"] : ["principal", "apoio"];
  for (const I of v) {
    I.papel = papeis[(papeis.indexOf(I.papel) + 1) % papeis.length];
    I.livreEm = Math.max(I.ocupadaAte, now() + 30);
  }
  L.trocaEm = now() + REGRAS.troca;
  anota("troca:" + v.map((i) => i.q + "=" + i.papel).join(","));
  sound(world.getDimension("overworld"), "block.bell.hit", L.fogo, 2, 0.4);
}

function passo(L: Luta) {
  const t = now();
  L.saindo = L.saindo.filter((x) => {
    if (t < x.em) return true;
    if (x.e.isValid) x.e.remove();
    return false;
  });
  if (L.fim) {
    if (!L.saindo.length) lutas.delete(L.key);
    return;
  }
  L.gente = daArena(L);
  // ninguém de pé: tudo para; passado o prazo, elas voltam para as pedras
  if (!L.gente.length) {
    L.vazioDesde ??= t;
    if (t - L.vazioDesde >= REGRAS.abandono) acaba(L, false);
    return;
  }
  L.vazioDesde = undefined;
  for (const p of L.gente) L.participantes.add(p.id);
  if (t - L.ultimoDano >= REGRAS.parada) return acaba(L, false);
  if (L.gente.length > L.grupo && L.grupo < 6) {
    // quem chega depois também conta; a fração da barra não pula
    const n = Math.min(6, L.gente.length);
    for (const I of vivas(L)) if (I.e.isValid) ajusta(I.e, L.grupo, n);
    L.grupo = n;
    anota("grupo", n);
  }
  for (const I of vivas(L)) {
    if (!I.e.isValid || !living(I.e)) {
      cai(L, I); // tirada do mundo por fora da luta
      if (L.fim) return;
    }
  }
  L.marcados = L.marcados.filter((m) => m.t > t - 60);
  const fila = L.fila;
  L.fila = [];
  const depois: typeof fila = [];
  for (const s of fila) {
    if (s.t > t) depois.push(s);
    else if (!s.dona || (s.dona.vez === s.vez && !s.dona.caida && s.dona.e.isValid)) {
      try {
        s.f();
      } catch (e) {
        log("irmãs: passo falhou", String(e), (e as Error).stack ?? "");
      }
    }
    if (L.fim) return;
  }
  L.fila = depois.concat(L.fila);
  passaPerigos(L, L.irmas[0].e);
  for (const I of vivas(L)) {
    if (!I.e.isValid) continue;
    const h = health(I.e)!;
    I.vida = h.currentValue;
    const f = I.vida / h.effectiveMax;
    if (I.q === "hag" && !I.brejo && f <= REGRAS.brejoEm + 0.001) viraBrejo(L, I);
    else if (I.papel === "final" && !L.ritualFeito && f <= REGRAS.ritualEm + 0.001 && !(I.q === "hag" && !I.brejo)) comecaRitual(L, I);
    else if (h.currentValue <= 1.001) {
      cai(L, I);
      if (L.fim) return;
      continue;
    }
    if (L.ritual && I.papel === "final") cuidaRitual(L, I);
    // nunca fora da arena nem dentro do chão
    const o = I.e.location;
    if (!naArena(L, o, 0) || Math.abs(o.y - L.chao) > 3) I.e.teleport(clareia(L, o));
    conduz(L, I);
    if (I.veuAte > t && t % 8 === 0) poe(I.e, "fendas:mote", up(I.e.location, 2.3), { color: PALIDO, count: 3, size: 0.18, life: 0.4, speed: 0.4 });
  }
  if (t >= L.trocaEm) troca(L);
  if (t >= L.vigiaEm) {
    L.vigiaEm = t + 10;
    vigia(L);
  }
}

// ------------------------------------------------------------------ dano nelas
/**
 * Roda por último, com o dano já fechado. NÃO ler a vida da entidade aqui: dentro do beforeEvents o motor já a entrega com
 * o dano BRUTO descontado, e o piso de cada fase virava "golpe zero" (ninguém as matava). A vida é `I.vida`, lida fora do
 * evento a cada tick e descontada aqui golpe a golpe.
 */
depoisDasBarreiras.push((ev) => {
  if (!lutas.size) return;
  const alvo = ev.hurtEntity;
  const autor = ev.damageSource.damagingEntity;
  const causa = ev.damageSource.cause as string;
  if (causa === "override" || causa === "selfDestruct" || causa === "void") return;
  // o corpo anda pelo script (e mergulha na lama): bloco em volta não a fere
  if (causa === "suffocation" && alvo.hasTag(TAG_IRMA)) {
    ev.cancel = true;
    return;
  }
  // as velas do ritual caem em dois golpes, com a arma que for
  if (alvo.hasTag(TAG_SELO)) {
    const h = autor?.typeId === "minecraft:player" ? health(alvo) : undefined;
    if (h) ev.damage = h.effectiveMax / 2 + 0.01;
    return;
  }
  if (!alvo.hasTag(TAG_IRMA)) {
    if (autor?.hasTag(TAG_IRMA)) for (const L of lutas.values()) L.ultimoDano = now();
    return;
  }
  for (const L of lutas.values()) {
    const I = L.irmas.find((i) => i.e.id === alvo.id);
    if (!I) continue;
    const t = now();
    const nota = (motivo: string) =>
      (irmasTeste.golpe = { q: I.q, motivo, papel: I.papel, fase: L.ritual ? "ritual" : I.brejo ? "brejo" : "primeira", bruto: golpeAgora.bruto, dano: ev.cancel ? 0 : ev.damage, vida: I.vida });
    if (I.caida || t < I.intocavelAte || autor?.hasTag(TAG_IRMA)) {
      ev.cancel = true;
      return void nota(I.caida ? "recusado: caindo" : t < I.intocavelAte ? `recusado: intocável por mais ${I.intocavelAte - t}` : "recusado: veio de uma irmã");
    }
    L.ultimoDano = t;
    const porque: string[] = [];
    const vezes = (n: number, motivo: string) => ((ev.damage *= n), porque.push(motivo));
    if (I.papel === "observa") vezes(REGRAS.observando, "observando");
    if (t < I.veuAte) vezes(REGRAS.veu, "véu");
    if (L.ritual?.selos.some(living) && I.papel === "final") vezes(REGRAS.guarda, "velas de pé");
    else if (t < I.abertaAte) vezes(1.25, "brecha");
    // um golpe na da lanterna desfaz o véu (ou o interrompe)
    if (I.q === "triste" && (I.golpe === "veu" || L.irmas.some((o) => o.veuAte > t))) {
      for (const o of L.irmas) o.veuAte = 0;
      anota("veu:partido");
      system.run(() => {
        if (L.fim || I.caida || !I.e.isValid || I.golpe !== "veu") return;
        corta(L, I);
        mostra(I, EST.cansada);
        I.abertaAte = I.ocupadaAte = I.livreEm = now() + 40;
        em(L, I, 40, () => mostra(I, EST.idle));
      });
    }
    const max = health(alvo)!.effectiveMax;
    let piso = 1;
    if (I.q === "hag" && !I.brejo) piso = max * REGRAS.brejoEm;
    else if (I.papel === "final" && !L.ritualFeito) piso = max * REGRAS.ritualEm;
    if (ev.damage > I.vida - piso) {
      ev.damage = Math.max(0, I.vida - piso);
      porque.push("segurado no piso da fase");
    }
    nota("aceito" + (porque.length ? ": " + porque.join(", ") : ""));
    I.vida -= ev.damage;
    return;
  }
});

// ------------------------------------------------------------------ o gesto no fogo
const gesto = new Map<string, { n: number; aviso: number }>();
/** o que falta para este jogador chamá-las aqui; vazio = pode */
export function faltaPara(p: Player, s: Sitio): string {
  if (guardasDePe(p.dimension, s)) return "§7O fogo não responde enquanto houver cultista de pé.";
  if (noiteDeRitual() || desperto(s)) return "";
  const na = p.getComponent("minecraft:inventory")?.container?.getItem(p.selectedSlotIndex)?.typeId ?? "";
  return OFERENDAS.includes(na) ? "" : "§7O fogo dorme. Volte na lua cheia ou nova, ou traga uma §6maçã dourada§7 na mão.";
}
/** tira a oferenda da mão quando é ela que acorda */
function cobra(p: Player, s: Sitio) {
  if (noiteDeRitual() || desperto(s)) return;
  const inv = p.getComponent("minecraft:inventory")!.container!;
  const it = inv.getItem(p.selectedSlotIndex);
  if (!it || !OFERENDAS.includes(it.typeId)) return;
  if (it.amount <= 1) inv.setItem(p.selectedSlotIndex, undefined);
  else (it.amount -= 1), inv.setItem(p.selectedSlotIndex, it);
  anota("oferenda");
}
export function passoGesto(s: Sitio, volta = 5) {
  if (lutas.has(s.key)) return;
  const dim = world.getDimension("overworld");
  const fogo = fogoDe(s);
  if (!dim.isChunkLoaded(fogo)) return;
  for (const p of dim.getPlayers({ location: fogo, maxDistance: REGRAS.perto + 2 })) {
    const g = gesto.get(p.id) ?? { n: 0, aviso: 0 };
    gesto.set(p.id, g);
    if (!living(p) || distXZ(p.location, fogo) > REGRAS.perto || Math.abs(p.location.y - fogo.y) > 2.5) {
      g.n = 0;
      continue;
    }
    const falta = faltaPara(p, s);
    if (!p.isSneaking || falta) {
      g.n = 0;
      if (now() >= g.aviso) {
        g.aviso = now() + 40;
        try {
          p.onScreenDisplay.setActionBar(falta || "§aAgache junto ao fogo verde para chamá-las.");
        } catch {}
      }
      continue;
    }
    g.n += volta;
    g.aviso = 0;
    const cheio = Math.min(10, Math.round((g.n / REGRAS.gesto) * 10));
    try {
      p.onScreenDisplay.setActionBar("§2" + "▮".repeat(cheio) + "§8" + "▮".repeat(10 - cheio));
    } catch {}
    fx(dim, "fendas:converge", up(fogo, 1.2), { color: VERDE, count: 6, radius: 1.5 });
    if (g.n % 20 < volta) sound(dim, "block.beacon.power", fogo, 1.2, 0.6 + g.n / 100);
    if (g.n < REGRAS.gesto) continue;
    g.n = 0;
    cobra(p, s);
    desperta(s, true);
    const r = comeca(s);
    if (typeof r === "string") msg(p, "§7" + r);
    return;
  }
}

/** irmãs ou velas sem luta (mundo recarregado, chunk que voltou) */
function varre() {
  const dim = world.getDimension("overworld");
  const minhas = new Set<string>();
  for (const L of lutas.values()) {
    for (const I of L.irmas) minhas.add(I.e.id);
    for (const x of L.saindo) minhas.add(x.e.id);
    for (const s of L.ritual?.selos ?? []) minhas.add(s.id);
  }
  for (const tag of [TAG_IRMA, TAG_SELO]) for (const e of dim.getEntities({ tags: [tag] })) if (!minhas.has(e.id)) e.remove();
}

let ligado = false;
export function startIrmas() {
  if (ligado) return;
  ligado = true;
  system.runInterval(() => {
    for (const L of [...lutas.values()]) {
      try {
        passo(L);
      } catch (e) {
        log("irmãs: luta falhou, desfeita", String(e), (e as Error).stack ?? "");
        acaba(L, false);
        lutas.delete(L.key);
      }
    }
  }, 1);
  system.runInterval(() => {
    try {
      for (const s of [...covens(), ...irmasTeste.sitios]) passoGesto(s);
    } catch (e) {
      log("irmãs: gesto", String(e));
    }
  }, 5);
  system.runInterval(() => {
    try {
      varre();
    } catch (e) {
      log("irmãs: varrer", String(e));
    }
  }, 100);
  world.afterEvents.playerLeave.subscribe((ev) => gesto.delete(ev.playerId));
  world.afterEvents.entityDie.subscribe((ev) => {
    if (ev.deadEntity?.typeId === "minecraft:player") gesto.delete(ev.deadEntity.id);
  });
}
