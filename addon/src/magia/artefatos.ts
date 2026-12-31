/**
 * Artefatos flutuantes: na mão secundária, dão ao cajado um ataque básico no clique esquerdo.
 * Longe (ou sem alvo) sai um projétil do elemento; com inimigo perto, o artefato toma a forma de ataque.
 * Agachado, o clique prepara o ataque forte: a forma nasce grande em cima do alvo, a qualquer distância, e gasta mana.
 * ⚖ os números a equilibrar estão no topo.
 */
import { Dimension, Entity, EquipmentSlot, Player, Vector3, system, world } from "@minecraft/server";
import { bossHooks } from "../boss/zefira";
import { VARINHA } from "./varinhas_dados";
import { CATALYSTS, bonusArma, mainhand } from "../build/scaling";
import { COST, addPostureExt, cliqueHooks } from "../combat/combat";
import { ARTEFATO } from "../combat/postura_regras";
import { viraParaAlvo } from "../combat/camera_acao";
import { hitFeel } from "../combat/feel";
import { aimDir, lockTarget } from "../combat/lockon";
import { custoPossivel, exhausted, getRT, semFolego, spendSt } from "../combat/state";
import { getData } from "../core/data";
import { COL, add, alive, distXZ, enemiesNear, fx, isEnemy, isTarget, living, log, mul, norm, now, sound, sub, up } from "../core/util";
import { maoEsquerda } from "../build/scaling";
import { apaga, voa, vfx } from "../core/vfx";
import { VFX_VOO } from "../core/vfx_dados";
import { rewardItems } from "../realm/mobs";
import { Artefato, CENTELHA, ElementoArtefato, artefatoDe, premioDoArtefato } from "./artefatos_dados";
import * as H from "./artefatos_historia";
import { estaConjurando, sustentando } from "./conjuracao";
import { aplica, congela, forte } from "./estados";
import { DOMINIOS, Lugar, alcanca, projetil, reserva, toca } from "./formas";
import { MAX_NIVEL, ehMagia, ganha, nivelDe } from "./maestria";
import { SINAL_DE } from "./sinais";
import { porte, segue } from "./vfx_segue";
import { efeitoHostil } from "../combat/pvp";
import { chao } from "../classes/golpe_util";
import { raioBloco } from "../core/raio";

// ---------------- ⚖ números ----------------
export const RITMO_TIRO = 18;
export const RITMO_FORMA = 30;
/** fôlego de cada golpe comum (menos que o de uma arma: o golpe sai num passo que dá para manter) */
export const FOLEGO_GOLPE = { tiro: 6, forma: 10 };
const DURA_FORMA = 18;
export const GOLPE_EM = 9; // 0,45 s: o momento do golpe no desenho
const ALCANCE_TIRO = 18;
/** dano antes do cajado: golpe leve e quarto golpe de uma espada de ferro */
const DANO_TIRO = 4.8;
const DANO_FORMA = 7.5;
const DANO_CHICOTE = 6;
const PARTE_SALTO = 0.7;
/** quanto cada forma alcança, e até onde o clique a escolhe no lugar do projétil */
const ALCANCE: Record<ElementoArtefato, number> = { fogo: 4.5, gelo: 3.8, raio: 5, sombra: 4, arcano: 3 };
const PERTO = 4.5;
/** Centelha do Aprendiz: fração do dano dos outros de longe, e o pulso de perto (fere menos, mas afasta) */
const CENTELHA_TIRO = 0.9;
const CENTELHA_PULSO = 7;
const CENTELHA_EMPURRA = 0.9;
/** mana que cada golpe comum gasta; sem ela o golpe ainda sai, com parte do dano e sem o efeito do elemento */
export const CUSTO = { tiro: 3, forma: 5, centelha: 2, semMana: 0.5 };
/** ticks que cada movimento do artefato dura no corpo (os mesmos tempos de scripts/gen_artefatos.py) */
const DURA_GESTO = { tiro: 11, forma: 26 };
/** o desenho do tiro sai quando o artefato avança (o dano não espera) */
const SAI_EM = 2;
/** quanto o artefato avança no tiro, em px do modelo */
const AVANCO = 7;
const SEGURA = 16; // 0,8 s
/** ataque forte: custo, preparo, descanso, dano antes do cajado, postura, raio em volta do alvo e tamanho do desenho */
export const FORTE = { mana: 35, preparo: 18, ritmo: 100, dano: 17, postura: 38, raio: 2.8, tam: 1.7 };
/** maestria: acertos para valer um ponto, e quanto um mesmo inimigo comum ensina (bem menos que uma magia) */
const ACERTOS_POR_PONTO = 8;
const PONTOS_POR_INIMIGO = 2;
/** o desenho nasce com a base no chão e à frente do corpo: com isto ele alcança o mesmo que o dano */
const FRENTE_EFEITO = 1.75;
/** onde o artefato flutua, em px do modelo (esquerda, altura, atrás): o mesmo ONDE de scripts/gen_artefatos.py */
const FLUTUA = { x: 15, y: 31, z: 12 };

/** o lugar do artefato no mundo, para o desenho do projétil sair dele */
function doArtefato(p: Player, avanco = 0): Vector3 {
  const v = p.getViewDirection();
  const d = norm({ x: v.x, y: 0, z: v.z });
  const k = 0.9375 / 16;
  return add(add(p.location, mul({ x: d.z, y: 0, z: -d.x }, FLUTUA.x * k)), add({ x: 0, y: FLUTUA.y * k, z: 0 }, mul(d, (avanco - FLUTUA.z) * k)));
}

// ---------------- efeitos ----------------
function desenhoVoa(dim: Dimension, el: ElementoArtefato, de: Vector3, ate: Vector3) {
  voa(dim, `art_${el}`, de, ate);
}
const corDe = (a: Artefato) => (a.historia ? H.COR[a.historia] : DOMINIOS[a.el as ElementoArtefato].cor);
const nomeForma = (a: Artefato) => (a.historia ? `at_forma_${a.historia}` : `art_${a.el}`) as Parameters<typeof vfx>[1];
H.ligaVoo((dim, de, ate) => voa(dim, "at_almas" as Parameters<typeof voa>[1], de, ate));
/** blocos por tick do desenho que voa, para o dano andar junto dele */
const velocidade = (el: ElementoArtefato) => VFX_VOO[`art_${el}`] / 20;

// ---------------- quem pode ----------------
/** o que a mão principal precisa ter: cajado ou varinha; a Centelha aceita também selo */
export function canaliza(p: Player): boolean {
  const it = mainhand(p);
  const tipo = it && CATALYSTS[it.typeId]?.kind;
  return tipo === "cajado" || tipo === "varinha" || (tipo === "selo" && secundaria(p)?.typeId === CENTELHA);
}
/** com arma de duas mãos não há artefato: nem ataque, nem passivo, nem o desenho */
const secundaria = (p: Player) => maoEsquerda(p);
const naMao = (p: Player) => artefatoDe(secundaria(p)?.typeId);

function impedido(p: Player): boolean {
  const r = getRT(p);
  return !living(p) || exhausted(p) || semFolego(p) || estaConjurando(p) || !!sustentando(p) || now() < r.dodgeUntil || now() < r.livreEm || (p.getEffect("slowness")?.amplifier ?? 0) >= 3; // atordoado, preso ou enraizado
}

// ---------------- estado por jogador ----------------
interface Forma {
  marca: string;
  passos: number[];
  lugar: Lugar;
  efeito?: Entity;
}
const livre = new Map<string, number>();
const formas = new Map<string, Forma>();
const presos = new Map<string, () => void>();
const acertos = new Map<string, number>();
const ensinou = new Map<string, number>();
/** quando o ataque forte volta a sair */
const descanso = new Map<string, number>();
/** movimento em curso: 1 e 2 tiro, 3 e 4 forma de perto, 5 preparo do forte. Os pares se alternam para o golpe seguinte recomeçar */
const gestos = new Map<string, { g: number; par: number; ate: number }>();
const gestoDe = (id: string) => {
  const x = gestos.get(id);
  return x && now() < x.ate ? x.g : 0;
};
/** `fendas:artefato` leva o número do artefato e o movimento juntos: n + 16 × movimento (não há propriedade sobrando para gastar) */
const valorDe = (p: Player, n: number) => (n ? n + 16 * gestoDe(p.id) : 0);
function move(p: Player, a: Artefato, tipo: "tiro" | "forma" | "forte") {
  const par = (gestos.get(p.id)?.par ?? 0) ^ 1;
  const g = tipo === "tiro" ? 1 + par : tipo === "forma" ? 3 + par : 5;
  gestos.set(p.id, { g, par, ate: now() + (tipo === "forte" ? FORTE.preparo : DURA_GESTO[tipo]) });
  prop(p, "fendas:artefato", valorDe(p, a.n));
}
/** o preparo do forte acabou (golpe saiu ou desistiu): o artefato volta ao repouso */
function solta_preparo(id: string) {
  const x = gestos.get(id);
  if (x?.g === 5) x.ate = 0;
}
function aviso(p: Player, texto: string) {
  try {
    p.onScreenDisplay.setActionBar(texto);
  } catch {}
}
/** há mana para o golpe inteiro? */
const temMana = (p: Player, custo: number) => getRT(p).mp >= custo;
/** cobra uma vez o golpe que saiu; sem mana avisa que ele saiu fraco */
function cobra(p: Player, custo: number, cheio: boolean) {
  const r = getRT(p);
  if (!cheio) return aviso(p, "§9Sem mana: golpe fraco.");
  r.mp -= custo;
  r.lastCombat = now();
}

/** muda a propriedade só quando precisa; sem ela no pacote, não faz nada */
function prop(p: Player, nome: string, v: number | boolean) {
  try {
    const atual = p.getProperty(nome);
    if (atual !== undefined && atual !== v) p.setProperty(nome, v);
  } catch (e) {
    log("propriedade do artefato", nome, String(e));
  }
}
/** dimensão, casa da barra e as duas mãos: qualquer troca desfaz a forma */
const marcaDe = (p: Player) => `${p.dimension.id}|${p.selectedSlotIndex}|${mainhand(p)?.typeId}|${secundaria(p)?.typeId}`;

function desfaz(id: string) {
  const f = formas.get(id);
  if (!f) return;
  formas.delete(id);
  solta_preparo(id);
  for (const t of f.passos) system.clearRun(t);
  f.lugar.solta();
  apaga(f.efeito);
}
function limpa(id: string) {
  desfaz(id);
  presos.get(id)?.();
}

// ---------------- dano ----------------
/** o cajado escala o golpe, e a maestria do domínio soma um pouco (até 16%) */
function potencia(p: Player, el: ElementoArtefato): number {
  const cat = CATALYSTS[mainhand(p)?.typeId ?? ""];
  if (!cat) return 1;
  const d = getData(p);
  let n = 1;
  for (const id of Object.keys(d.maestria ?? {})) if (SINAL_DE[id] === el) n = Math.max(n, nivelDe(d, id));
  return (1 + bonusArma(p, cat.sc)) * (1 + 0.04 * (n - 1)) * (cat.kind === "varinha" ? VARINHA.artefatoDano : 1);
}

/** um golpe que acertou: a cada tantos, ensina uma magia memorizada do domínio */
function acertou(p: Player, el: ElementoArtefato, alvo: Entity) {
  const d = getData(p);
  if (!alive(alvo) || !isEnemy(alvo)) return;
  const k = `${p.id}:${alvo.id}`;
  if (!forte(alvo) && (ensinou.get(k) ?? 0) >= PONTOS_POR_INIMIGO) return;
  const n = (acertos.get(p.id) ?? 0) + 1;
  acertos.set(p.id, n % ACERTOS_POR_PONTO);
  if (n < ACERTOS_POR_PONTO) return;
  const id = d.equip?.find((x) => SINAL_DE[x] === el && ehMagia(x) && nivelDe(d, x) < MAX_NIVEL);
  if (!id) return;
  ensinou.set(k, (ensinou.get(k) ?? 0) + 1);
  ganha(p, id, 1);
}

// ---------------- projétil ----------------
/** sem trava, quem está bem na frente recebe o tiro mesmo com a câmera um pouco baixa ou alta */
function naLinha(p: Player): Entity | undefined {
  const v = p.getViewDirection();
  const dir = norm({ x: v.x, y: 0, z: v.z });
  const de = p.getHeadLocation();
  return enemiesNear(p.dimension, p.location, ALCANCE_TIRO, p)
    .filter(living)
    .map((e) => ({ e, m: medida(p.location, dir, e) }))
    .filter(({ e, m }) => m.frente > 0 && m.lado <= 0.8 + m.folga + m.dist * 0.05 && m.alto <= 1 + m.dist * 0.6 && alcanca(p.dimension, de, e))
    .sort((x, y) => x.m.dist - y.m.dist)[0]?.e;
}
/** projétil de um artefato de história: sai do artefato e converge para a linha dos olhos; `desvio` abre o leque (radianos) */
function disparaHistoria(p: Player, a: Artefato, cheio: boolean, alvo: Entity | undefined): H.Dispara {
  return (o) => {
    const olhos = p.getHeadLocation();
    let dir = alvo ? norm(sub(up(alvo.location, 1), olhos)) : aimDir(p);
    if (o.desvio) {
      const c = Math.cos(o.desvio), s = Math.sin(o.desvio);
      dir = { x: dir.x * c - dir.z * s, y: dir.y, z: dir.x * s + dir.z * c };
    }
    const qual = o.visual as keyof typeof VFX_VOO;
    const vel = VFX_VOO[qual] / 20;
    let pago = false;
    const cor = corDe(a);
    const saiu = projetil(
      p,
      {
        dominio: a.el as ElementoArtefato,
        dano: o.dano * (cheio ? 1 : CUSTO.semMana) * potencia(p, a.el as ElementoArtefato),
        postura: (o.postura ?? 8) * ARTEFATO,
        semFoco: true,
        aoTocar: (e) => {
          if (!p.isValid) return;
          if (!pago) acertou(p, a.el as ElementoArtefato, e);
          pago = true;
          o.aoTocar?.(e);
        },
      },
      {
        dir,
        vel,
        vida: Math.ceil(ALCANCE_TIRO / vel),
        rastro: (pos) => fx(p.dimension, "fendas:mote", pos, { color: cor, count: 1, speed: 0.2, size: 0.1 }),
        fim: (pos) => fx(p.dimension, "fendas:burst", pos, { color: cor, count: 8, speed: 2.5, size: 0.1 }),
      }
    );
    if (!saiu) return false;
    const de = add(olhos, mul(dir, 0.9));
    const fim = add(de, mul(dir, alcanceDaLinha(p, de, dir)));
    system.runTimeout(() => {
      if (p.isValid) voa(p.dimension, qual, doArtefato(p, AVANCO), fim);
    }, SAI_EM);
    sound(p.dimension, a.historia === "musica" ? "note.bell" : "mob.evocation_illager.cast_spell", p.location, 0.35, 1.5);
    return true;
  };
}
/** o desenho para no primeiro obstáculo ou alvo da linha */
function alcanceDaLinha(p: Player, de: Vector3, dir: Vector3): number {
  let longe = ALCANCE_TIRO;
  try {
    const b = raioBloco(p.dimension, de, dir, ALCANCE_TIRO, { includePassableBlocks: false });
    if (b) longe = b.dist;
    const e = p.dimension.getEntitiesFromRay(de, dir, { maxDistance: longe }).sort((a, b) => a.distance - b.distance).find((h) => isTarget(h.entity, p));
    if (e) longe = e.distance;
  } catch {}
  return longe;
}
const ctx = (p: Player, a: Artefato, cheio: boolean): H.Ctx => ({ p, h: a.historia!, cheio, k: potencia(p, a.el as ElementoArtefato) * (cheio ? 1 : CUSTO.semMana) });

function atira(p: Player, a: Artefato, cheio: boolean, alvo?: Entity): boolean {
  if (a.historia) return H.longe(ctx(p, a, cheio), disparaHistoria(p, a, cheio, alvo), alvo);
  const olhos = p.getHeadLocation();
  const dir = alvo ? norm(sub(up(alvo.location, 1), olhos)) : aimDir(p);
  const de = add(p.getHeadLocation(), mul(dir, 0.9));
  const el = a.el as ElementoArtefato;
  const vel = velocidade(el);
  let pago = false;
  const cor = corDe(a);
  const saiu = projetil(
    p,
    {
      dominio: el,
      dano: DANO_TIRO * (el === "arcano" ? CENTELHA_TIRO : 1) * (cheio ? 1 : CUSTO.semMana) * potencia(p, el),
      postura: 8 * ARTEFATO,
      semElemento: !cheio,
      semFoco: true,
      aoTocar: (e) => {
        if (pago || !p.isValid) return;
        pago = true;
        acertou(p, el, e);
      },
    },
    {
      dir,
      vel,
      vida: Math.ceil(ALCANCE_TIRO / vel),
      rastro: (pos) => fx(p.dimension, "fendas:mote", pos, { color: cor, count: 2, speed: 0.2, size: 0.12 }),
      fim: (pos) => fx(p.dimension, "fendas:burst", pos, { color: cor, count: 10, speed: 2.5, size: 0.1 }),
    }
  );
  if (!saiu) return false;
  const longe = alcanceDaLinha(p, de, dir);
  // o dano segue a linha dos olhos; só o desenho sai do artefato e converge para o mesmo ponto
  const fim = add(de, mul(dir, longe));
  system.runTimeout(() => {
    if (p.isValid) desenhoVoa(p.dimension, el, doArtefato(p, AVANCO), fim);
  }, SAI_EM);
  sound(p.dimension, "mob.evocation_illager.cast_spell", p.location, 0.35, 1.7);
  return true;
}

// ---------------- formas ----------------
/** posição de `e` vista de `de` na direção `dir`; `folga` estende o alcance para corpos grandes */
function medida(de: Vector3, dir: Vector3, e: Entity) {
  const q = sub(e.location, de);
  const dist = Math.hypot(q.x, q.z);
  const frente = q.x * dir.x + q.z * dir.z;
  return { dist, frente, lado: Math.abs(q.x * dir.z - q.z * dir.x), cos: dist > 0.05 ? frente / dist : 1, alto: Math.abs(q.y), folga: Math.max(0, porte(e) - 1) * 0.6 };
}
type Medida = ReturnType<typeof medida>;

const NA_FORMA: Record<ElementoArtefato, (m: Medida) => boolean> = {
  fogo: (m) => m.frente > 0 && m.frente <= ALCANCE.fogo + m.folga && m.lado <= 0.9 + m.folga,
  gelo: (m) => m.dist <= ALCANCE.gelo + m.folga && (m.dist < 0.8 || m.cos >= Math.cos((75 * Math.PI) / 180)),
  raio: (m) => m.frente > 0 && m.dist <= ALCANCE.raio + m.folga && (m.cos >= Math.cos((20 * Math.PI) / 180) || m.lado <= 0.7 + m.folga),
  sombra: (m) => m.dist <= ALCANCE.sombra + m.folga && (m.dist < 0.8 || m.cos >= Math.cos((35 * Math.PI) / 180)),
  arcano: (m) => m.dist <= ALCANCE.arcano + m.folga, // o pulso abre em volta
};

/** acumula queimadura ou frio a cada bote da forma */
const marcas = new Map<string, { n: number; ate: number }>();
function acumula(p: Player, el: ElementoArtefato, e: Entity) {
  if (!alive(e) || !living(e) || (el !== "fogo" && el !== "gelo")) return;
  if (marcas.size > 300) marcas.clear();
  const k = `${e.id}:${el}`;
  const m = marcas.get(k);
  const n = m && now() < m.ate ? m.n + 1 : 1;
  marcas.set(k, { n, ate: now() + 100 });
  if (el === "fogo") aplica(e, "chamas", p, Math.min(160, 60 + 20 * n));
  else if (n >= 3) {
    congela(e, p, 30);
    marcas.delete(k);
  } else aplica(e, "gelado", p, 60 + 20 * n);
}

/** a mão segura o inimigo comum no lugar */
function agarra(p: Player, e: Entity) {
  presos.get(p.id)?.();
  if (e.typeId === "minecraft:player") return efeitoHostil(e, "slowness", SEGURA, { amplifier: 9, showParticles: false });
  const onde = { ...e.location };
  e.addEffect("slowness", SEGURA, { amplifier: 9, showParticles: false });
  let t = 0;
  const solta = () => {
    system.clearRun(id);
    presos.delete(p.id);
  };
  const id = system.runInterval(() => {
    t += 2;
    if (t > SEGURA || !alive(e) || !living(e)) return solta();
    try {
      e.clearVelocity();
      if (distXZ(e.location, onde) > 0.3) e.tryTeleport(onde);
    } catch (x) {
      log("agarrão do artefato falhou", String(x));
      solta();
    }
  }, 2);
  presos.set(p.id, solta);
}

/** onde a forma dos de história alcança: à frente, num arco largo */
const NA_HISTORIA = (m: Medida) => m.dist <= 3.8 + m.folga && (m.dist < 0.8 || m.cos >= 0.35);

/** o golpe da forma, no instante em que o desenho encosta */
function golpeia(p: Player, a: Artefato, cheio: boolean, dir: Vector3, mira?: Entity) {
  const dim = p.dimension;
  const de = up(p.location, 1.4);
  const pegos = enemiesNear(dim, p.location, 8, p)
    .filter(living)
    .map((e) => ({ e, m: medida(p.location, dir, e) }))
    .filter(({ e, m }) => m.alto <= 2.5 && (a.historia ? NA_HISTORIA : NA_FORMA[a.el as ElementoArtefato])(m) && alcanca(dim, de, e))
    // o alvo escolhido no clique primeiro, depois o mais perto
    .sort((x, y) => Number(y.e.id === mira?.id) - Number(x.e.id === mira?.id) || x.m.dist - y.m.dist)
    .map((x) => x.e);
  if (!pegos.length) return;
  const principal = pegos[0];
  const el = a.el as ElementoArtefato;
  if (a.historia) {
    H.perto(ctx(p, a, cheio), pegos, dir);
    return acertou(p, el, principal);
  }
  const k = potencia(p, el) * (cheio ? 1 : CUSTO.semMana);
  let pago = false;
  const fere = (e: Entity, dano: number, postura: number, origem: Vector3 = p.location) => {
    toca(p, e, { dominio: el, dano: dano * k, postura: postura * ARTEFATO, semElemento: !cheio, semFoco: true }, origem);
    if (!pago) {
      pago = true;
      acertou(p, el, e);
    }
    if (cheio) acumula(p, el, e);
  };
  if (a.el === "fogo") pegos.forEach((e, i) => fere(e, DANO_FORMA * (i ? 0.6 : 1), 20));
  else if (a.el === "gelo") for (const e of pegos) fere(e, DANO_FORMA, 18);
  else if (a.el === "arcano") {
    for (const e of pegos) {
      toca(p, e, { dominio: "arcano", dano: CENTELHA_PULSO * k, postura: 10 * ARTEFATO, empurra: forte(e) || !cheio ? 0 : CENTELHA_EMPURRA, semElemento: !cheio });
    }
    acertou(p, el, principal);
  }
  else if (a.el === "raio") {
    const centro = up(principal.location, 1);
    // o salto é o efeito do raio: sem mana o chicote para no primeiro
    const outro = (cheio ? enemiesNear(dim, principal.location, 4, p) : [])
      .filter((e) => e.id !== principal.id && living(e) && alcanca(dim, centro, e))
      .sort((x, y) => distXZ(x.location, principal.location) - distXZ(y.location, principal.location))[0];
    fere(principal, DANO_CHICOTE, 14);
    if (outro) {
      for (let i = 1; i < 6; i++) fx(dim, "fendas:mote", add(centro, mul(sub(up(outro.location, 1), centro), i / 6)), { color: COL.raio, count: 2, speed: 0.3, size: 0.12 });
      fere(outro, DANO_CHICOTE * PARTE_SALTO, 10);
    }
  } else {
    const pesado = forte(principal) || porte(principal) > 1.5;
    fere(principal, DANO_FORMA, 22);
    if (!alive(principal) || !living(principal)) return;
    // chefe e pesado não são presos nem puxados: só levam mais postura
    if (pesado) addPostureExt(principal, 20 * ARTEFATO);
    else if (cheio) agarra(p, principal);
  }
}

function transforma(p: Player, a: Artefato, cheio: boolean, mira: Entity): boolean {
  desfaz(p.id);
  const lugar = reserva(p, DURA_FORMA + 1);
  if (!lugar) return false;
  const q = sub(mira.location, p.location);
  const dir = Math.hypot(q.x, q.z) > 0.1 ? norm({ x: q.x, y: 0, z: q.z }) : norm({ x: p.getViewDirection().x, y: 0, z: p.getViewDirection().z });
  const onde = () => add(p.location, mul(dir, FRENTE_EFEITO));
  const efeito = vfx(p.dimension, nomeForma(a), onde(), dir);
  const f: Forma = { marca: marcaDe(p), passos: [], lugar, efeito };
  const vale = () => p.isValid && formas.get(p.id) === f && !lugar.parado() && living(p) && marcaDe(p) === f.marca;
  formas.set(p.id, f);
  segue(efeito, () => (vale() ? { pos: onde(), dir } : undefined));
  prop(p, "fendas:artefato_some", true);
  f.passos.push(
    system.runTimeout(() => {
      try {
        if (vale()) golpeia(p, a, cheio, dir, mira);
      } catch (e) {
        log("forma do artefato falhou", a.el, String(e));
      }
    }, GOLPE_EM),
    system.runTimeout(() => {
      desfaz(p.id);
      if (p.isValid) prop(p, "fendas:artefato_some", false);
    }, DURA_FORMA)
  );
  sound(p.dimension, "mob.evocation_illager.prepare_attack", p.location, 0.5, 1.4);
  return true;
}

/** brilho que se junta no artefato durante o preparo */
function carrega(p: Player, a: Artefato, t: number) {
  const c = doArtefato(p);
  const cor = corDe(a);
  const k = 1.1 * (1 - t / FORTE.preparo);
  for (let i = 0; i < 3; i++) {
    const g = t * 0.6 + (i * Math.PI * 2) / 3;
    fx(p.dimension, "fendas:mote", add(c, { x: Math.cos(g) * k, y: Math.sin(g * 1.3) * k * 0.6, z: Math.sin(g) * k }), { color: cor, count: 1, speed: 0.1, size: 0.14 });
  }
  if (t % 4 === 0) sound(p.dimension, "mob.evocation_illager.prepare_attack", p.location, 0.4, 0.9 + t * 0.05);
}

/** o golpe forte, quando o desenho encosta: fere em volta do ponto; o alvo do meio leva o efeito do elemento */
function golpeiaForte(p: Player, a: Artefato, onde: Vector3, mira?: Entity) {
  const dim = p.dimension;
  const centro = up(onde, 1);
  const perto = (r: number) =>
    enemiesNear(dim, onde, r + 2, p)
      .filter(living)
      .map((e) => ({ e, d: distXZ(e.location, onde) - Math.max(0, porte(e) - 1) * 0.6 }))
      .filter(({ e, d }) => d <= r && Math.abs(e.location.y - onde.y) <= 3 && alcanca(dim, centro, e))
      .sort((x, y) => Number(y.e.id === mira?.id) - Number(x.e.id === mira?.id) || x.d - y.d)
      .map((x) => x.e);
  const pegos = perto(FORTE.raio);
  fx(dim, "fendas:burst", centro, { color: corDe(a), count: 26, speed: 5, size: 0.14 });
  sound(dim, "random.explode", onde, 0.45, 1.5);
  const el = a.el as ElementoArtefato;
  if (a.historia) {
    H.pesado(ctx(p, a, true), onde, mira);
    if (pegos.length) {
      acertou(p, el, pegos[0]);
      hitFeel(p, "heavy");
    }
    return;
  }
  if (!pegos.length) return;
  const k = potencia(p, el);
  const principal = pegos[0];
  // o raio salta mais longe, mas para poucos
  const L = a.el === "raio" ? [principal, ...perto(6).filter((e) => e.id !== principal.id).slice(0, 3)] : pegos;
  L.forEach((e, i) => {
    toca(p, e, { dominio: el, dano: FORTE.dano * k * (i ? 0.7 : 1), postura: (i ? FORTE.postura / 2 : FORTE.postura) * ARTEFATO, semFoco: true }, onde);
    if (a.el === "raio" && i) for (let j = 1; j < 6; j++) fx(dim, "fendas:mote", add(centro, mul(sub(up(e.location, 1), centro), j / 6)), { color: COL.raio, count: 2, speed: 0.3, size: 0.12 });
    acumula(p, el, e);
  });
  acertou(p, el, principal);
  hitFeel(p, "heavy");
  if (a.el !== "sombra" || !alive(principal) || !living(principal)) return;
  if (forte(principal) || porte(principal) > 1.5) addPostureExt(principal, 20 * ARTEFATO);
  else agarra(p, principal);
}

/** Agachar + golpe: 0,9 s juntando força, depois a forma nasce em cima do alvo travado, de quem está na mira ou à frente */
function ataqueForte(p: Player, a: Artefato) {
  const r = getRT(p);
  const forte = custoPossivel(getData(p), FORTE.mana);
  if (r.mp < forte) {
    livre.set(p.id, now() + 10);
    aviso(p, `§9Falta mana: o ataque forte pede ${FORTE.mana}.`);
    return;
  }
  desfaz(p.id);
  const lugar = reserva(p, FORTE.preparo + DURA_FORMA + 2);
  if (!lugar) return;
  const t = lockTarget(p);
  const travado = t && alive(t) && living(t) && isTarget(t, p) && t.dimension.id === p.dimension.id ? t : undefined;
  const mira = travado ?? naLinha(p);
  const f: Forma = { marca: marcaDe(p), passos: [], lugar };
  const vale = () => p.isValid && formas.get(p.id) === f && !lugar.parado() && living(p) && marcaDe(p) === f.marca;
  formas.set(p.id, f);
  viraParaAlvo(p);
  spendSt(p, COST.heavy);
  // o golpe comum só espera o forte terminar; o descanso longo é só do forte, e só conta se ele sair
  livre.set(p.id, now() + FORTE.preparo + DURA_FORMA);
  move(p, a, "forte");
  for (let i = 0; i < FORTE.preparo; i += 2) f.passos.push(system.runTimeout(() => void (vale() && carrega(p, a, i)), i || 1));
  f.passos.push(
    system.runTimeout(() => {
      try {
        // esquivar, ser atordoado ou ficar sem mana no preparo desiste do golpe, sem cobrar mana
        if (!vale() || now() < r.dodgeUntil || (p.getEffect("slowness")?.amplifier ?? 0) >= 3 || r.mp < forte) {
          livre.delete(p.id);
          return desfaz(p.id);
        }
        r.mp -= forte;
        r.lastCombat = now();
        descanso.set(p.id, now() - FORTE.preparo + FORTE.ritmo);
        solta_preparo(p.id);
        const dim = p.dimension;
        const v = p.getViewDirection();
        const frente = norm({ x: v.x, y: 0, z: v.z });
        let alvo = mira && alive(mira) && living(mira) && mira.dimension.id === dim.id && distXZ(mira.location, p.location) <= ALCANCE_TIRO + 4 && alcanca(dim, p.getHeadLocation(), mira) ? mira : naLinha(p);
        let onde = alvo ? { ...alvo.location } : undefined;
        if (!onde) {
          const b = raioBloco(dim, p.getHeadLocation(), v, ALCANCE_TIRO, { includePassableBlocks: false });
          onde = b ? { x: b.block.x + 0.5, y: b.block.y + 1, z: b.block.z + 0.5 } : add(p.location, mul(frente, 5));
        }
        onde = chao(dim, onde, 8);
        const q = sub(onde, p.location);
        const dir = Math.hypot(q.x, q.z) > 0.1 ? norm({ x: q.x, y: 0, z: q.z }) : frente;
        prop(p, "fendas:artefato_some", true);
        f.efeito = vfx(dim, nomeForma(a), sub(onde, mul(dir, FRENTE_EFEITO)), dir, { tam: FORTE.tam });
        sound(dim, "mob.evocation_illager.cast_spell", onde, 0.9, 0.8);
        const lugarDoGolpe = onde;
        f.passos.push(
          system.runTimeout(() => {
            try {
              if (vale()) golpeiaForte(p, a, lugarDoGolpe, alvo);
            } catch (e) {
              log("ataque forte do artefato falhou", a.el, String(e));
            }
          }, GOLPE_EM),
          system.runTimeout(() => {
            desfaz(p.id);
            if (p.isValid) prop(p, "fendas:artefato_some", false);
          }, DURA_FORMA)
        );
      } catch (e) {
        log("preparo do ataque forte falhou", a.el, String(e));
        desfaz(p.id);
      }
    }, FORTE.preparo)
  );
}

/** inimigo que pede a forma: o travado, se estiver perto; sem trava, o mais perto à frente */
function presa(p: Player, a: Artefato): { perto?: Entity; travado: boolean } {
  const alc = a.historia ? 3.8 : Math.min(PERTO, ALCANCE[a.el as ElementoArtefato]);
  const dim = p.dimension;
  const de = up(p.location, 1.4);
  const serve = (e: Entity, m: Medida) => m.dist - m.folga <= alc && m.alto <= 2.5 && alcanca(dim, de, e);
  const t = lockTarget(p);
  if (t && alive(t) && living(t) && isTarget(t, p) && t.dimension.id === dim.id) return { perto: serve(t, medida(p.location, p.getViewDirection(), t)) ? t : undefined, travado: true };
  const v = p.getViewDirection();
  const dir = norm({ x: v.x, y: 0, z: v.z });
  const perto = enemiesNear(dim, p.location, alc + 2, p)
    .filter(living)
    .map((e) => ({ e, m: medida(p.location, dir, e) }))
    .filter(({ e, m }) => (m.dist < 1.3 || m.cos >= 0.5) && serve(e, m))
    .sort((x, y) => x.m.dist - y.m.dist)[0]?.e;
  return { perto, travado: false };
}

/** o clique esquerdo com cajado e artefato; roda fora do evento */
function ataca(p: Player, agachado: boolean) {
  if (!p.isValid || impedido(p) || !canaliza(p)) return;
  const a = naMao(p);
  if (!a) return;
  // a Centelha não tem ataque forte: agachado sai o comum
  const pesado = agachado && a.id !== CENTELHA;
  const falta = (descanso.get(p.id) ?? 0) - now();
  if (now() < (livre.get(p.id) ?? 0)) return;
  if (pesado) return falta > 0 ? aviso(p, `§7Ataque forte descansando: ${Math.ceil(falta / 20)} s.`) : ataqueForte(p, a);
  const { perto, travado } = presa(p, a);
  const longe = perto || travado ? undefined : naLinha(p);
  // sem inimigo e olhando um bloco ao alcance da mão: está quebrando, não atacando (o alcance curto do jogo na diagonal é
  // bem-vindo aqui: com raioBloco, olhar para o chão adiante engoliria o ataque)
  if (!perto && !travado && !longe && p.getBlockFromViewDirection({ maxDistance: 6 })) return;
  viraParaAlvo(p);
  const custo = a.id === CENTELHA ? CUSTO.centelha : perto ? CUSTO.forma : CUSTO.tiro;
  const cheio = temMana(p, custo);
  if (!(perto ? transforma(p, a, cheio, perto) : atira(p, a, cheio, longe))) return;
  cobra(p, custo, cheio);
  move(p, a, perto ? "forma" : "tiro");
  spendSt(p, perto ? FOLEGO_GOLPE.forma : FOLEGO_GOLPE.tiro);
  const passo = CATALYSTS[mainhand(p)?.typeId ?? ""]?.kind === "varinha" ? VARINHA.artefatoRitmo : 1;
  livre.set(p.id, now() + Math.round((perto ? RITMO_FORMA : RITMO_TIRO) * passo));
}

// o clique pode chegar de dentro do evento de dano: aqui só se lê; o golpe do cajado é engolido por combat.ts
cliqueHooks.push((p) => {
  if (!canaliza(p) || !naMao(p)) return false;
  const agachado = p.isSneaking;
  system.run(() => {
    try {
      ataca(p, agachado);
    } catch (e) {
      log("ataque do artefato falhou", String(e));
    }
  });
  return true;
});

/** mantém as propriedades (elas ficam salvas no jogador) e corta a forma quando algo muda */
function vigia() {
  for (const p of world.getAllPlayers()) {
    try {
      const vivo = living(p);
      prop(p, "fendas:artefato", vivo ? valorDe(p, naMao(p)?.n ?? 0) : 0);
      const f = formas.get(p.id);
      if (!vivo || (f && f.marca !== marcaDe(p))) limpa(p.id);
      if (!formas.has(p.id)) prop(p, "fendas:artefato_some", false);
    } catch (e) {
      log("vigia do artefato falhou", String(e));
    }
  }
}

// Zéfira não passa pelo salão de world/dungeons.ts
bossHooks.push((players) => {
  for (const p of players) {
    const it = premioDoArtefato(p, "zefira");
    if (it) rewardItems(p, [it]);
  }
});

world.afterEvents.worldLoad.subscribe(() => {
  system.runInterval(vigia, 2);
  world.afterEvents.playerDimensionChange.subscribe((ev) => limpa(ev.player.id));
  world.afterEvents.playerLeave.subscribe((ev) => {
    limpa(ev.playerId);
    livre.delete(ev.playerId);
    acertos.delete(ev.playerId);
    descanso.delete(ev.playerId);
    gestos.delete(ev.playerId);
    H.esquece(ev.playerId);
  });
  system.runInterval(() => ensinou.size > 2000 && ensinou.clear(), 1200);
});

export const artefatoTeste = { livre, descanso, formas, presos, ataca };
