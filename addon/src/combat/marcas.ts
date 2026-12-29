/**
 * Corte no cenário (0.16.0, peça B): golpe final, pesado ou carregado cuja ponta passa perto do chão ou de uma parede
 * deixa ali uma marca que esfria e se desfaz. É só um efeito em entidade (art/vfx/magia_marcas.py): nenhum bloco muda.
 * Nada roda por tick enquanto não há marca no mundo; o vigia do bloco de apoio liga com a primeira e desliga com a última.
 */
import { Block, Dimension, Entity, EquipmentSlot, Player, Vector3, system } from "@minecraft/server";
import { fx, log, sound } from "../core/util";
import { apaga, vfx } from "../core/vfx";
import { BLADE } from "./blade_paths";
import { IMPACTO } from "./golpes";
import { parado } from "./peso";
import { getRT } from "./state";
import { naMedida, relToWorld } from "./weaponfx";

export const MARCAS = { ligado: true };
export const POR_JOGADOR = 3;
/** no servidor todo; cada marca ocupa uma das 80 vagas dos efeitos (duas só durante a troca quente → fria) */
export const NO_TOTAL = 12;
/** vida inteira, em ticks: a quente dura até TROCA, a fria entra ali e dura o resto */
export const VIDA = 51;
const TROCA = 7;
const PERTO = 0.6;
const SOLTA = 0.022; // afastamento da face, para não brigar com a textura do bloco

type Forma = "risco" | "fenda" | "estrela" | "furo" | "racha";
/** meio comprimento e meia largura do desenho, em blocos (o que precisa de bloco por baixo), e quantas variações há */
const FORMAS: Record<Forma, { c: number; l: number; n: number }> = {
  risco: { c: 0.58, l: 0.1, n: 2 },
  fenda: { c: 0.66, l: 0.18, n: 2 },
  estrela: { c: 0.5, l: 0.5, n: 2 },
  furo: { c: 0.34, l: 0.24, n: 2 },
  racha: { c: 0.28, l: 0.28, n: 1 },
};
const FAMILIA: Record<string, Forma> = { s: "risco", k: "risco", d: "risco", ss: "risco", a: "fenda", hx: "fenda", h: "fenda", gs: "fenda", fc: "fenda", m: "estrela", sp: "furo", tr: "furo", gl: "racha" };
const PESADAS = /^(a|h|m|gs|fc)$/;

/** blocos que deixam ver (e riscar) a face do vizinho */
const LIVRE = /^minecraft:(air|light_block(_\d+)?|short_grass|tall_grass|fern|large_fern|deadbush|short_dry_grass|tall_dry_grass|dandelion|poppy|blue_orchid|allium|azure_bluet|\w+_tulip|oxeye_daisy|cornflower|lily_of_the_valley)$|^fendas:luz_/;
/** sem face cheia para riscar: água, folhas, plantas, vidro, peças menores que o bloco */
const SEM_FACE =
  /(^|:)(air|water|flowing_water|lava|flowing_lava|structure_void|barrier|bed|chain|ladder|vine|snow_layer|scaffolding|web|bamboo|cactus|cake|frame|glow_frame|kelp|seagrass|wheat|carrots|potatoes|beetroot|reeds|sugar_cane|farmland|grass_path|dirt_path|mud|soul_sand|honey_block|slime|composter|hopper|anvil|bell|lectern|grindstone|cauldron|conduit|lever|tripwire|trip_wire|redstone_wire|enchanting_table|fire|soul_fire|portal|end_portal)$|light_block|leaves|azalea|glass|pane|_slab$|stairs|fence|_wall$|door|carpet|torch|(:|soul_|copper_)lantern$|candle|sapling|flower|tulip|_bush|short_grass|tall_grass|fern$|mushroom$|roots$|fungus|coral(_fan)?$|fan$|_bud$|cluster|dripstone|_rod$|rail$|button|pressure_plate|sign|banner|skull|_head$|chest|shulker|_pot$|campfire|pickle|egg|(pumpkin|melon)_stem|vines|sprouts|lichen|_vein$|petals|wildflowers|leaf_litter|repeater|comparator|sensor|daylight_detector|^fendas:(bilhete|corrente|feixe|luz_|marca|ponte_mana|feather_grass|starflower)/;
const cheio = (b: Block | undefined) => !!b && !b.isAir && !b.isLiquid && !SEM_FACE.test(b.typeId) && !b.isWaterlogged;
const vazio = (b: Block | undefined) => !!b && LIVRE.test(b.typeId) && !b.isWaterlogged;

const ad = (a: Vector3, b: Vector3, k = 1): Vector3 => ({ x: a.x + b.x * k, y: a.y + b.y * k, z: a.z + b.z * k });
const sub = (a: Vector3, b: Vector3): Vector3 => ad(a, b, -1);
const ponto = (a: Vector3, b: Vector3) => a.x * b.x + a.y * b.y + a.z * b.z;
const tam = (a: Vector3) => Math.hypot(a.x, a.y, a.z);
const unit = (a: Vector3): Vector3 => ad({ x: 0, y: 0, z: 0 }, a, 1 / (tam(a) || 1));
const cela = (v: Vector3): Vector3 => ({ x: Math.floor(v.x), y: Math.floor(v.y), z: Math.floor(v.z) });
/** chão, as quatro paredes e o teto */
const FACES: Vector3[] = [{ x: 0, y: 1, z: 0 }, { x: 1, y: 0, z: 0 }, { x: -1, y: 0, z: 0 }, { x: 0, y: 0, z: 1 }, { x: 0, y: 0, z: -1 }, { x: 0, y: -1, z: 0 }];
const eixo = (n: Vector3) => (n.x ? "x" : n.y ? "y" : "z") as "x" | "y" | "z";

type Ler = (v: Vector3) => Block | undefined;
function leitor(dim: Dimension): Ler {
  const visto = new Map<string, Block | undefined>();
  return (v) => {
    const c = cela(v);
    const k = `${c.x},${c.y},${c.z}`;
    if (!visto.has(k)) {
      let b: Block | undefined;
      try {
        b = dim.getBlock(c);
      } catch {}
      visto.set(k, b);
    }
    return visto.get(k);
  };
}

export interface Marca {
  dono: string;
  forma: Forma;
  pos: Vector3;
  normal: Vector3;
  /** ao longo do corte, dentro da face */
  rumo: Vector3;
  escala: number;
  dim: Dimension;
  /** bloco que segura (e o tipo que tinha) e o espaço livre na frente dele */
  apoios: { p: Vector3; tipo: string; frente: Vector3 }[];
  ent?: Entity;
}
/** da mais velha à mais nova */
const marcas: Marca[] = [];
export const listaMarcas = (): readonly Marca[] => marcas;

let vigia: number | undefined;
function tira(m: Marca) {
  const i = marcas.indexOf(m);
  if (i < 0) return;
  marcas.splice(i, 1);
  apaga(m.ent);
  if (!marcas.length && vigia !== undefined) {
    system.clearRun(vigia);
    vigia = undefined;
  }
}
export function limpaMarcas() {
  while (marcas.length) tira(marcas[0]);
}
function confere() {
  for (const m of [...marcas]) {
    const ler = leitor(m.dim);
    const caiu = m.apoios.some((a) => {
      const b = ler(a.p), f = ler(a.frente);
      // chunk descarregado (undefined) não é bloco quebrado: a marca some sozinha pelo tempo
      return (b && b.typeId !== a.tipo) || (f && !vazio(f));
    });
    if (caiu) tira(m);
  }
}

/** um pedaço a percorrer: o caminho da ponta entre dois ticks, ou a própria lâmina (do cabo à ponta) num tick */
type Trecho = { a: Vector3; b: Vector3; k: number; lamina?: boolean };
/** a face cheia mais perto da ponta: cruzou (folga 0) ou passou a até PERTO. A lâmina só conta quando atravessa a face:
 *  é o caso da arma comprida cuja ponta já começa o golpe do outro lado da parede */
function contatos(ler: Ler, trechos: Trecho[], impacto: number) {
  const achados: { pos: Vector3; n: Vector3; k: number; nota: number }[] = [];
  for (const T of trechos) {
    const passos = Math.max(1, Math.ceil(tam(sub(T.b, T.a)) / 0.1));
    for (let s = 0; s <= passos; s++) {
      const q = ad(T.a, sub(T.b, T.a), s / passos);
      for (const n of FACES) {
        const e = eixo(n);
        for (const fundo of [0.02, 0.35, PERTO]) {
          const dentro = ad(q, n, -fundo);
          const b = ler(dentro);
          if (!cheio(b)) continue;
          const c = cela(dentro);
          if (!vazio(ler(ad({ x: c.x + 0.5, y: c.y + 0.5, z: c.z + 0.5 }, n)))) continue; // face coberta
          const plano = c[e] + (n[e] > 0 ? 1 : 0);
          const d = (q[e] - plano) * n[e];
          if (d < -0.35 || d > (T.lamina ? 0.05 : PERTO)) break;
          achados.push({ pos: { ...q, [e]: plano }, n, k: T.k, nota: Math.max(0, d) + 0.03 * Math.abs(T.k - impacto) + (n.y < 0 ? 0.05 : 0) + (T.lamina ? 0.2 : 0) });
          break;
        }
      }
    }
  }
  return achados.sort((a, b) => a.nota - b.nota);
}

/** quem golpeia vê a face: não está atrás dela nem há bloco no meio */
function aVista(ler: Ler, olho: Vector3, pos: Vector3, n: Vector3) {
  const alvo = ad(pos, n, 0.08);
  if (ponto(sub(olho, pos), n) < 0.05) return false;
  const d = sub(alvo, olho);
  const passos = Math.ceil(tam(d) / 0.15);
  for (let s = 1; s <= passos; s++) if (cheio(ler(ad(olho, d, s / passos)))) return false;
  return true;
}

/** encaixa o desenho em blocos inteiros: encurta e recua da borda; sem apoio, desiste */
function encaixa(ler: Ler, forma: Forma, pos: Vector3, n: Vector3, u: Vector3) {
  const F = FORMAS[forma];
  const v = { x: n.y * u.z - n.z * u.y, y: n.z * u.x - n.x * u.z, z: n.x * u.y - n.y * u.x };
  for (const escala of [1, 0.75, 0.55]) {
    for (const desl of [0, -0.3, 0.3, -0.6, 0.6]) {
      const meio = ad(pos, u, desl * F.c * escala);
      const apoios = new Map<string, Marca["apoios"][number]>();
      let firme = true;
      for (const a of [-1, -0.5, 0, 0.5, 1]) {
        for (const l of [-1, 0, 1]) {
          const q = ad(ad(meio, u, a * F.c * escala), v, l * F.l * escala);
          const p = cela(ad(q, n, -0.05)), frente = cela(ad(q, n, 0.05));
          const b = ler(p);
          if (!cheio(b) || !vazio(ler(frente))) firme = false;
          else apoios.set(`${p.x},${p.y},${p.z}`, { p, tipo: b!.typeId, frente });
        }
        if (!firme) break;
      }
      if (firme) return { pos: meio, escala, apoios: [...apoios.values()] };
    }
  }
  return undefined;
}

/** procura onde a ponta da lâmina de `act` passou e risca ali. Devolve a marca, se nasceu. */
export function riscaGolpe(p: Player, act: string): Marca | undefined {
  if (!MARCAS.ligado || !p.isValid) return undefined;
  const arma = act.slice(0, act.indexOf("_"));
  const forma = FAMILIA[arma];
  const lamina = BLADE[act];
  const k0 = IMPACTO[act];
  if (!forma || !lamina || k0 === undefined) return undefined;
  const item = p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId;
  const dim = p.dimension;
  const olho = ad(p.location, { x: 0, y: 1.2, z: 0 });
  const giro = p.getRotation().y;
  const frente = { x: -Math.sin((giro * Math.PI) / 180), y: 0, z: Math.cos((giro * Math.PI) / 180) };
  const cabo: Vector3[] = [];
  const trilha: { p: Vector3; k: number }[] = [];
  for (let k = Math.max(0, k0 - 2); k <= Math.min(lamina.length - 1, k0 + 3); k++) {
    const s = naMedida(lamina[k], item);
    const ponta = relToWorld(p, s, 3);
    if (ponto(sub(ponta, p.location), frente) < 0.2) continue; // o preparo, atrás do corpo, não risca
    trilha.push({ p: ponta, k });
    cabo[k] = relToWorld(p, s, 0);
  }
  if (trilha.length < 2) return undefined;
  const trechos: Trecho[] = trilha.slice(1).map((t, i) => ({ a: trilha[i].p, b: t.p, k: t.k }));
  for (const t of trilha) trechos.push({ a: cabo[t.k], b: t.p, k: t.k, lamina: true });
  const ler = leitor(dim);
  const tentados = new Set<string>();
  for (const c of contatos(ler, trechos, k0)) {
    const chave = `${c.n.x}${c.n.y}${c.n.z}:${Math.round(c.pos.x * 4)},${Math.round(c.pos.y * 4)},${Math.round(c.pos.z * 4)}`;
    if (tentados.has(chave)) continue;
    tentados.add(chave);
    if (!aVista(ler, olho, c.pos, c.n)) continue;
    // o rumo do corte, deitado na face; numa estocada de frente, o da lâmina; por fim, o da frente do jogador
    const i = trilha.findIndex((t) => t.k === c.k);
    const vel = sub(trilha[Math.min(trilha.length - 1, i + 1)].p, trilha[Math.max(0, i - 1)].p);
    const naFace = (d: Vector3) => ad(d, c.n, -ponto(d, c.n));
    let u = naFace(vel);
    if (tam(u) < Math.max(0.2, 0.35 * tam(vel))) u = naFace(sub(trilha[i].p, cabo[c.k]));
    if (tam(u) < 0.15) u = naFace(c.n.y ? frente : { x: 0, y: 1, z: 0 });
    u = unit(u);
    const cabe = encaixa(ler, forma, c.pos, c.n, u);
    if (!cabe) continue;
    return nasce({ dono: p.id, forma, dim, normal: c.n, rumo: u, ...cabe });
  }
  return undefined;
}

/** põe o efeito na face: no chão e no teto vira para o rumo do corte; na parede fica em pé (inclina) e gira no plano (rola) */
function efeito(m: Marca, nome: string): Entity | undefined {
  const { normal: n, rumo: u } = m;
  const pos = ad(m.pos, n, nome.endsWith("_q") ? SOLTA * 1.6 : SOLTA);
  const parede = !n.y;
  const dir = parede ? { x: -n.x, y: 0, z: -n.z } : u;
  // direita de quem olha para a parede = (-dir.z, 0, dir.x)
  let rola = parede ? (Math.atan2(u.x * -dir.z + u.z * dir.x, u.y) * 180) / Math.PI : 0;
  if (rola < 0) rola += 180; // o desenho é uma linha: assim o lábio claro fica sempre do lado de baixo
  const e = vfx(m.dim, nome as never, pos, dir, { rola, tam: m.escala });
  if (parede) {
    try {
      e?.setProperty("fendas:inclina", -90);
    } catch {}
  }
  return e;
}

function nasce(m: Marca): Marca | undefined {
  const minhas = marcas.filter((q) => q.dono === m.dono);
  if (minhas.length >= POR_JOGADOR) tira(minhas[0]);
  while (marcas.length >= NO_TOTAL) tira(marcas[0]);
  const nome = `marca_${m.forma}${1 + Math.floor(Math.random() * FORMAS[m.forma].n)}`;
  m.ent = efeito(m, `${nome}_q`);
  if (!m.ent) return undefined; // sem vaga nos efeitos, ou chunk fora
  marcas.push(m);
  vigia ??= system.runInterval(confere, 3);
  system.runTimeout(() => {
    if (!marcas.includes(m)) return;
    const quente = m.ent;
    m.ent = efeito(m, nome);
    // a quente sai um instante depois, para a marca não piscar na troca
    system.runTimeout(() => apaga(quente), 2);
    if (!m.ent) tira(m);
  }, TROCA);
  system.runTimeout(() => tira(m), VIDA);
  fx(m.dim, "fendas:mote", ad(m.pos, m.normal, 0.12), { color: [0.55, 0.52, 0.48, 0.8], count: 4, speed: 0.9, size: 0.05, life: 0.35 });
  return m;
}

/** chamado quando o golpe sai (trails.ts); a marca nasce no tick do impacto, acertando ou não */
export function agendaMarca(p: Player, act: string) {
  if (!MARCAS.ligado || !/_(fin|heavy|charged)$/.test(act) || IMPACTO[act] === undefined) return;
  const t0 = system.currentTick - 1; // o golpe foi decidido no tick anterior (combat.ts)
  const golpe = getRT(p).golpe;
  const arma = () => p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand)?.typeId;
  const antes = arma();
  system.runTimeout(() => {
    try {
      if (!p.isValid || arma() !== antes) return;
      const m = riscaGolpe(p, act);
      // o som da pedra só no vazio: no inimigo já toca o do acerto
      const r = getRT(p);
      if (!m || r.acertouEm >= t0 - 1 || parado.get(p.id)?.golpe === golpe) return;
      const pesada = PESADAS.test(act.slice(0, act.indexOf("_")));
      sound(m.dim, "dig.stone", m.pos, pesada ? 0.8 : 0.5, pesada ? 0.6 : 1.15);
    } catch (e) {
      log("marca no cenário falhou", act, String(e));
    }
  }, IMPACTO[act]);
}
