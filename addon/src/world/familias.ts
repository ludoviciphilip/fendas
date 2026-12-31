// ================ FAMÍLIAS DE INIMIGOS (0.16.10): tiros, brasa, onda, âncora e o que fica no chão ================
// world/enemies.ts decide quando cada golpe começa e quando fere; aqui está o que cada um faz no mundo. Tudo o que um bicho
// deixa (aviso, brasa no ar, poça, onda) sai junto quando ele morre ou some.
import { Dimension, Entity, Player, Vector3, system } from "@minecraft/server";
import { Desenhos } from "../boss/chefe_vfx";
import { chao } from "../classes/golpe_util";
import { defendeu, golpe } from "../combat/guarda_dados";
import { cancelaTiros, launch } from "../combat/projectiles";
import { puxaJogador } from "../combat/puxao";
import { alive, dealDamage, distXZ, health, living, log, now, playersNear, sound } from "../core/util";
import { estica, leva, viajante } from "../magia/vfx_segue";
import { Vfx } from "../core/vfx";
import { Dissidente } from "./dissidentes_dados";
import { raioBloco } from "../core/raio";

type Tiro = NonNullable<Dissidente["tiro"]>;
/** o que o golpe em curso já decidiu no preparo: para onde vai e o que está desenhado */
export interface Marca {
  ponto?: Vector3;
  dir?: Vector3;
  arte: (Entity | undefined)[];
}
/** o golpe visto daqui (world/enemies.ts tem o resto) */
export interface Golpe {
  kind: string;
  range: number;
  radius?: number;
  dmg: number;
}

export const POCA = { raio: 1.5, dura: 60, dano: 1.5, espera: 10, cada: 20 };
/** brasa da catapulta: ticks no ar e altura do arco */
export const BRASA = { voo: 16, alto: 4 };
/** onda do sino: ticks até a borda */
export const ONDA = { dura: 8 };
/** âncora lançada: meia largura da faixa */
export const ANCORA = { meia: 0.9, puxaAte: 2.2 };
/** dois tiros de grupo não chegam ao mesmo alvo com menos que isto, em ticks */
export const VEZ = 16;

const ARTE = new Desenhos(48);
const marcas = new Map<string, Marca>();
interface Perigo {
  dono: Entity;
  id: string;
  tipo: "brasa" | "onda" | "poca" | "ancora";
  passo: (t: number) => boolean; // false = acabou
  fim: () => void;
}
let perigos: Perigo[] = [];

// ---------------- desenhos presos a um bicho: somem junto se ele morrer ou sumir ----------------
const doDono = new Map<string, { dono: Entity; arte: Entity[] }>();
/** tiro que o script leva e o estouro de onde ele bate, por forma */
const TIRO_ARTE = { cuspe: ["fm_cuspe", "fm_respingo"], grilhao: ["fm_grilhao", "fm_elo_bate"], luz: ["fm_luz", "fm_luz_bate"], arpao: ["fm_arpao", "fm_arpao_bate"], brasa: ["fm_brasa", "fm_estouro_brasa"] } as const;
const ZERO: Vector3 = { x: 0, y: 0, z: 0 };

/** um desenho das famílias (scripts/gen_vfx.py, prefixo fm_) ligado a `dono` */
export function desenha(dono: Entity, qual: Vfx, pos: Vector3, o: { dir?: Vector3; tam?: number; ticks?: number; aviso?: boolean; longe?: number } = {}): Entity | undefined {
  const a = ARTE.poe(dono.dimension, qual, pos, o);
  if (!a) return undefined;
  if (o.longe !== undefined) {
    try {
      a.setProperty("fendas:longe", Math.min(64, o.longe));
    } catch (err) {
      log("familias: longe", qual, String(err));
    }
  }
  const d = doDono.get(dono.id) ?? { dono, arte: [] };
  d.arte = d.arte.filter((x) => ARTE.tem(x));
  d.arte.push(a);
  doDono.set(dono.id, d);
  return a;
}
/** o desenho anda com `onde`; sem resposta, sai */
export const acompanha = (a: Entity | undefined, onde: () => Vector3 | undefined) =>
  ARTE.segue(a, () => {
    const pos = onde();
    return pos && { pos };
  }, 2);
function apagaDesenhos(id: string) {
  for (const a of doDono.get(id)?.arte ?? []) ARTE.apaga(a);
  doDono.delete(id);
}

// ---------------- a vez de cada atirador ----------------
const chegadas = new Map<string, { dono: string; t: number }[]>();
export function temVez(alvo: string, dono: string, chega: number): boolean {
  const L = (chegadas.get(alvo) ?? []).filter((c) => c.t > now() - VEZ);
  chegadas.set(alvo, L);
  return L.every((c) => c.dono === dono || Math.abs(c.t - chega) >= VEZ);
}
export function marcaVez(alvo: string, dono: string, chega: number) {
  const L = (chegadas.get(alvo) ?? []).filter((c) => c.dono !== dono && c.t > now() - VEZ);
  L.push({ dono, t: chega });
  chegadas.set(alvo, L);
}
/** ticks entre o tiro sair e chegar */
export const vooDe = (t: Tiro, dist: number) => (t.forma === "brasa" ? BRASA.voo : Math.ceil(dist / t.vel));

// ---------------- mira ----------------
/** nada sólido entre os olhos dos dois (luz e planta não contam) */
export function linhaLivre(e: Entity, alvo: Entity): boolean {
  try {
    const a = e.getHeadLocation();
    const b = alvo.getHeadLocation();
    const d = { x: b.x - a.x, y: b.y - a.y, z: b.z - a.z };
    const l = Math.hypot(d.x, d.y, d.z);
    if (l < 1) return true;
    const h = raioBloco(e.dimension, a, d, l, { includeLiquidBlocks: false, includePassableBlocks: false });
    return !h || h.block.typeId.startsWith("fendas:luz_") || h.block.typeId.startsWith("minecraft:light_block");
  } catch (err) {
    log("familias: linha falhou", String(err));
    return true;
  }
}
const rumo = (de: Vector3, ate: Vector3): Vector3 => {
  const x = ate.x - de.x, z = ate.z - de.z, l = Math.hypot(x, z) || 1;
  return { x: x / l, y: 0, z: z / l };
};
/**
 * De onde o golpe sai no instante do impacto, medido nos modelos, em blocos: `frente` do eixo do corpo, `altura` do pé e
 * `lado` (positivo = à direita DELE, negativo = à esquerda).
 * Quem não está aqui usa o `boca` do contrato (dissidentes_dados.ts). Falta medir a maré.
 */
const ORIGEM: Record<string, { frente: number; altura: number; lado?: number }> = {
  sem_volta_abutre: { frente: 1.63, altura: 1.52 }, // ponta do bico
  carcereiro_besteiro: { frente: 1.02, altura: 1.32, lado: 0.19 },
  oco_catapulta: { frente: 0.1, altura: 2.48 },
  procissao_lanterneiro: { frente: 1.38, altura: 1.07, lado: -0.47 },
  mare_arpoador: { frente: 1.25, altura: 0.93, lado: -0.18 }, // meio do arpão
};
/** centro do sino do guia no toque (só o desenho do contorno; a onda é centrada no corpo) */
const SINO = { frente: 0.91, altura: 2.01, lado: 0.61 };
/** o contorno de fm_sino vai dos pés dele até 14 px: o meio fica esta altura acima de onde nasce */
const SINO_MEIO = 0.45;
/** `frente` e `lado` (direita) de um corpo virado para `dir` */
const aoLado = (l: Vector3, dir: Vector3, frente: number, lado: number, altura: number): Vector3 => ({ x: l.x + dir.x * frente - dir.z * lado, y: l.y + altura, z: l.z + dir.z * frente + dir.x * lado });
/** ponto de saída do tiro; com bloco entre o corpo e ele, recua até o corpo. `alvo` colado: não nasce além dele */
function boca(e: Entity, t: Tiro, dir: Vector3, alvo?: Vector3): Vector3 {
  const o = ORIGEM[e.typeId.slice(7)] ?? { frente: t.boca[1], altura: t.boca[0] };
  const l = e.location;
  const frente = alvo ? Math.min(o.frente, Math.max(0, distXZ(l, alvo) - 0.6)) : o.frente;
  const corpo = { x: l.x, y: l.y + Math.min(o.altura, 1.2), z: l.z };
  const ponta = aoLado(l, dir, frente, o.lado ?? 0, o.altura);
  const d = { x: ponta.x - corpo.x, y: ponta.y - corpo.y, z: ponta.z - corpo.z };
  const n = Math.hypot(d.x, d.y, d.z);
  if (n < 0.05) return ponta;
  try {
    const h = raioBloco(e.dimension, corpo, d, n, { includeLiquidBlocks: false, includePassableBlocks: false });
    return !h || h.block.typeId.startsWith("fendas:luz_") || h.block.typeId.startsWith("minecraft:light_block") ? ponta : corpo;
  } catch (err) {
    log("familias: origem do tiro", String(err));
    return corpo;
  }
}
/** segura o corpo virado para `dir` enquanto o golpe é armado */
function vira(e: Entity, dir: Vector3, ticks: number) {
  e.addEffect("slowness", ticks, { amplifier: 9, showParticles: false });
  let n = 0;
  const id = system.runInterval(() => {
    n += 2;
    if (n > ticks || !living(e)) return system.clearRun(id);
    try {
      e.setRotation({ x: 0, y: (Math.atan2(-dir.x, dir.z) * 180) / Math.PI });
    } catch (err) {
      system.clearRun(id);
      log("familias: vira falhou", String(err));
    }
  }, 2);
}

function apagaMarca(id: string) {
  const m = marcas.get(id);
  if (!m) return;
  for (const a of m.arte) ARTE.apaga(a);
  marcas.delete(id);
}

/** o golpe armado se perdeu (medo, miragem): o aviso sai junto */
export const desisteMarca = (id: string) => apagaMarca(id);

/** começo do preparo: trava o lugar ou o rumo e desenha o aviso do tamanho real. `ticks` = preparo + impacto */
export function prepara(e: Entity, move: Golpe, alvo: Entity, ticks: number): Marca {
  apagaMarca(e.id);
  const dim = e.dimension;
  const m: Marca = { dir: rumo(e.location, alvo.location), arte: [] };
  marcas.set(e.id, m);
  if (move.kind === "arco") {
    m.ponto = chao(dim, alvo.location);
    // o miolo do círculo enche até o impacto: preparo, o instante do braço e o voo da brasa (`ticks` traz 4 de folga)
    m.arte.push(ARTE.poe(dim, "fm_aviso_brasa", { x: m.ponto.x, y: m.ponto.y + 0.04, z: m.ponto.z }, { tam: move.radius!, ticks: ticks + BRASA.voo + 6, aviso: true }));
    try {
      m.arte[0]?.setProperty("fendas:longe", (ticks - 4 + BRASA.voo) / 20);
    } catch (err) {
      log("familias: aviso da brasa", String(err));
    }
    sound(dim, "random.bow", e.location, 1, 0.5);
  } else if (move.kind === "onda") {
    const c = chao(dim, e.location);
    m.arte.push(ARTE.poe(dim, "fm_aviso_sino", { x: c.x, y: c.y + 0.04, z: c.z }, { tam: move.radius!, ticks, aviso: true }));
    sound(dim, "block.bell.hit", e.location, 1, 1.4);
  } else if (move.kind === "linha") {
    m.arte.push(ARTE.faixa(dim, "fm", chao(dim, e.location), m.dir!, 0.6, move.range, ANCORA.meia, ticks));
    sound(dim, "random.anvil_land", e.location, 0.6, 0.6);
  } else return m;
  vira(e, m.dir!, ticks);
  return m;
}

/** o grilhão fecha nos tornozelos e fica enquanto a lentidão durar */
const presos = new Map<string, Entity>();
function grilhao(dono: Entity, p: Entity, ticks: number) {
  ARTE.apaga(presos.get(p.id));
  const dim = p.dimension;
  const onde = () => {
    if (!living(p) || p.dimension.id !== dim.id || !p.getEffect("slowness")) return undefined;
    const l = p.location, v = p.getVelocity(), o = p.getViewDirection();
    // dois ticks à frente: a entidade sempre chega depois do corpo no cliente
    return { pos: { x: l.x + v.x * 2, y: l.y + v.y * 2, z: l.z + v.z * 2 }, dir: { x: o.x, y: 0, z: o.z } };
  };
  const a = desenha(dono, "fm_tornozelo", p.location, { dir: rumo(ZERO, p.getViewDirection()), ticks });
  if (!a) return;
  presos.set(p.id, a);
  ARTE.segue(a, onde);
}

/** tiro reto (cuspe, grilhão, luz, arpão): sai da arma ou da boca, mirando onde o alvo está agora */
export function atira(e: Entity, d: Dissidente, move: Golpe, alvo: Entity) {
  const T = d.tiro!;
  const dim = e.dimension;
  const de = boca(e, T, rumo(e.location, alvo.location), alvo.location);
  const para = { x: alvo.location.x - de.x, y: alvo.location.y + (alvo.typeId === "minecraft:player" ? 0.8 : 0.35) - de.y, z: alvo.location.z - de.z };
  const l = Math.hypot(para.x, para.y, para.z) || 1;
  const vel = { x: (para.x / l) * T.vel, y: (para.y / l) * T.vel, z: (para.z / l) * T.vel };
  const [voa, bate] = TIRO_ARTE[T.forma];
  sound(dim, T.forma === "cuspe" ? "mob.llama.spit" : T.forma === "luz" ? "block.amethyst_block.chime" : "crossbow.shoot", de, 1, T.forma === "arpao" ? 0.6 : 1);
  const nome = T.forma === "grilhao" ? "inimigo:grilhao" : T.forma === "arpao" ? "inimigo:arpao" : "inimigo:magia";
  const corpo = viajante(dim, voa, de, vel);
  launch({
    dim,
    pos: de,
    vel,
    owner: e,
    ttl: Math.ceil((move.range + 6) / T.vel),
    radius: 0.5,
    particle: "",
    trail: corpo,
    hits: "jogadores",
    tambem: alvo.id,
    onHit: (pos, quem) => {
      // o cuspe respinga no chão, onde a poça abre; o resto quebra onde bateu
      if (living(e)) desenha(e, bate, T.poca ? chao(dim, pos) : pos, { dir: vel });
      if (T.poca && living(e)) poca(e, chao(dim, pos));
      if (!quem) return;
      const antes = health(quem)?.currentValue ?? 0;
      golpe(nome, () => dealDamage(quem, move.dmg, e, "projectile"));
      // o motor diz "acertou" mesmo quando a esquiva ou o escudo cancelam: só deixa lento quem perdeu vida e não defendeu
      if (T.lento && living(quem) && (health(quem)?.currentValue ?? 0) < antes && !defendeu(quem)) {
        quem.addEffect("slowness", Math.round(T.lento * 20), { amplifier: 1, showParticles: true });
        if (T.forma === "grilhao" && living(e)) grilhao(e, quem, Math.round(T.lento * 20));
      }
    },
  });
}

/** poça do abutre: uma por vez, some em 3 s */
export function poca(e: Entity, pos: Vector3) {
  tira("poca", e.id);
  const dim = e.dimension;
  const nasce = now();
  const arte = ARTE.poe(dim, "fm_poca", { x: pos.x, y: pos.y + 0.03, z: pos.z }, { tam: POCA.raio, ticks: POCA.dura, aviso: true });
  const levou = new Map<string, number>();
  perigos.push({
    dono: e,
    id: e.id,
    tipo: "poca",
    passo: (t) => {
      const idade = t - nasce;
      if (idade >= POCA.dura) return false;
      if (idade >= POCA.espera)
        for (const p of playersNear(dim, pos, POCA.raio + 1)) {
          if (distXZ(p.location, pos) > POCA.raio || Math.abs(p.location.y - pos.y) > 1 || t - (levou.get(p.id) ?? -99) < POCA.cada) continue;
          levou.set(p.id, t);
          golpe("inimigo:area", () => dealDamage(p, POCA.dano, e, "entityAttack"));
        }
      return true;
    },
    fim: () => ARTE.apaga(arte),
  });
}

/** brasa em arco até o ponto marcado no preparo */
export function lancaBrasa(e: Entity, d: Dissidente, move: Golpe, m: Marca) {
  if (!m.ponto) return;
  const dim = e.dimension;
  const ate = m.ponto;
  const de = boca(e, d.tiro!, m.dir!);
  const nasce = now();
  const corpo = viajante(dim, TIRO_ARTE.brasa[0], de, m.dir!);
  sound(dim, "mob.ghast.fireball", de, 1, 0.7);
  perigos.push({
    dono: e,
    id: e.id,
    tipo: "brasa",
    passo: (t) => {
      const f = Math.min(1, (t - nasce) / BRASA.voo);
      const q = { x: de.x + (ate.x - de.x) * f, y: de.y + (ate.y - de.y) * f + Math.sin(f * Math.PI) * BRASA.alto, z: de.z + (ate.z - de.z) * f };
      corpo(q);
      if (f < 1) return true;
      // os cacos foram desenhados para 2,5 blocos de raio
      desenha(e, TIRO_ARTE.brasa[1], ate, { tam: move.radius! / 2.5 });
      sound(dim, "random.explode", ate, 0.6, 1.3);
      for (const p of playersNear(dim, ate, move.radius! + 2))
        if (distXZ(p.location, ate) <= move.radius! && Math.abs(p.location.y - ate.y) <= 2.5) golpe("inimigo:brasa", () => dealDamage(p, move.dmg, e, "entityAttack"));
      return false;
    },
    fim: () => apagaMarca(e.id),
  });
}

/** toque do sino: a onda abre dos pés dele até a borda; quem está no ar quando ela passa não leva */
export function ondaSino(e: Entity, move: Golpe) {
  // o rumo travado no preparo é o do corpo
  const frente = marcas.get(e.id)?.dir ?? rumo(ZERO, e.getViewDirection());
  apagaMarca(e.id);
  const dim = e.dimension;
  const c = chao(dim, e.location);
  const raio = move.radius!;
  const nasce = now();
  let antes = -1;
  // o anel de gelo cresce no mesmo passo do dano (ONDA.dura); os cristais andam na borda dele e o sino vibra no alto
  const chaoSino = { x: c.x, y: c.y + 0.04, z: c.z };
  desenha(e, "fm_onda", chaoSino, { tam: raio / 4.5, aviso: true });
  desenha(e, "fm_onda_cristais", chaoSino, { tam: raio / 4.5 });
  desenha(e, "fm_sino", aoLado(e.location, frente, SINO.frente, SINO.lado, SINO.altura - SINO_MEIO), { dir: frente });
  sound(dim, "block.bell.hit", c, 1.4, 0.6);
  perigos.push({
    dono: e,
    id: e.id,
    tipo: "onda",
    passo: (t) => {
      const r = raio * Math.min(1, (t - nasce) / ONDA.dura);
      for (const p of playersNear(dim, c, raio + 1)) {
        const d = distXZ(p.location, c);
        if (d <= antes || d > r || Math.abs(p.location.y - c.y) > 2.5 || !p.isOnGround) continue;
        golpe("inimigo:onda", () => dealDamage(p, move.dmg, e, "entityAttack"));
      }
      antes = r;
      return r < raio;
    },
    fim: () => {}, // o desenho acaba sozinho; se o guia morrer, limpaDe o tira
  });
}

/** a âncora roda em volta dele: arco de água e cristas de espuma até a borda do golpe (o dano é de world/enemies.ts) */
export function giroAncora(e: Entity, move: Golpe) {
  const c = chao(e.dimension, e.location);
  const o = { dir: rumo(ZERO, e.getViewDirection()), tam: (move.radius ?? move.range) / 4 };
  desenha(e, "fm_agua", c, o);
  desenha(e, "fm_espuma", c, o);
  sound(e.dimension, "random.splash", c, 1, 0.8);
}

/** só o desenho: a âncora vai em 4 ticks, para 2 e volta em 6, com os elos esticados da mão até a argola dela */
function lancaAncora(e: Entity, de: Vector3, ate: Vector3) {
  tira("ancora", e.id);
  const v = { x: ate.x - de.x, y: ate.y - de.y, z: ate.z - de.z };
  const l = Math.hypot(v.x, v.y, v.z) || 1;
  const ancora = desenha(e, "fm_ancora", de, { dir: v, ticks: 16, aviso: true });
  estica(ancora, de, ate, false);
  const elos = desenha(e, "fm_corrente", de, { dir: v, ticks: 16, aviso: true, longe: 0 });
  const nasce = now();
  const solta = Math.min(1, 3.1 / l); // a do modelo some a 3,1 blocos dele: a que voa continua dali
  perigos.push({
    dono: e,
    id: e.id,
    tipo: "ancora",
    passo: (t) => {
      const k = t - nasce;
      const f = k <= 4 ? solta + (1 - solta) * (k / 4) : k <= 6 ? 1 : Math.max(0, 1 - (k - 6) / 6);
      leva(ancora, { x: de.x + v.x * f, y: de.y + v.y * f, z: de.z + v.z * f });
      const solto = Math.max(0, f - 0.75 / l); // a argola fica 0,75 atrás do meio da âncora
      ARTE.estica(elos, de, { x: de.x + v.x * solto, y: de.y + v.y * solto, z: de.z + v.z * solto });
      return k < 12;
    },
    fim: () => {
      ARTE.apaga(ancora);
      ARTE.apaga(elos);
    },
  });
}

/** âncora lançada em linha no rumo travado no preparo: fere e puxa */
export function ancora(e: Entity, move: Golpe, m: Marca) {
  apagaMarca(e.id);
  const dim = e.dimension;
  const d = m.dir!;
  const de = { x: e.location.x, y: e.location.y + 1.2, z: e.location.z };
  const ate = { x: de.x + d.x * move.range, y: de.y - 0.4, z: de.z + d.z * move.range };
  lancaAncora(e, de, ate);
  sound(dim, "random.anvil_break", de, 0.8, 0.7);
  for (const p of playersNear(dim, e.location, move.range + 1)) {
    const x = p.location.x - e.location.x, z = p.location.z - e.location.z;
    const ao = x * d.x + z * d.z;
    if (ao < 0.3 || ao > move.range || Math.abs(x * d.z - z * d.x) > ANCORA.meia + 0.3 || Math.abs(p.location.y - e.location.y) > 2.5) continue;
    const antes = health(p)?.currentValue ?? 0;
    golpe("inimigo:ancora", () => dealDamage(p, move.dmg, e, "projectile"));
    if (living(p) && (health(p)?.currentValue ?? 0) < antes && !defendeu(p))
      system.runTimeout(() => {
        if (living(e) && living(p)) puxaJogador(e, p, ao - ANCORA.puxaAte);
      }, 2); // depois do tranco do próprio dano
  }
}

/** varrida de cajado: meia volta para o lado em que ele armou */
export function varre(e: Entity, move: Golpe, m: Marca) {
  const dim = e.dimension;
  const d = m.dir!;
  // folha e lascas desenhadas para 4 blocos de alcance, na meia-volta da frente
  desenha(e, "fm_varre", { x: e.location.x, y: e.location.y + 1.1, z: e.location.z }, { dir: d, tam: move.range / 4 });
  desenha(e, "fm_varre_lascas", chao(dim, e.location), { dir: d, tam: move.range / 4 });
  sound(dim, "mob.vex.charge", e.location, 1, 0.6);
  for (const p of playersNear(dim, e.location, move.range + 0.5)) {
    const x = p.location.x - e.location.x, z = p.location.z - e.location.z;
    if (Math.hypot(x, z) > move.range || x * d.x + z * d.z < -0.2 || Math.abs(p.location.y - e.location.y) > 2.5) continue;
    golpe("inimigo:varre", () => dealDamage(p, move.dmg, e, "entityAttack"));
  }
}

// ---------------- porta do Carregador ----------------
/** meio da borda da frente da porta caída, em blocos à frente do corpo (medido no modelo, clipe attack aos .18 s) */
export const PORTA_FRENTE = 1.89;
/** a porta bate no chão: gelo rachando da borda para a frente, lascas e neve. Só desenho e som: o dano é o do golpe. */
export function bateaPorta(e: Entity) {
  const dim = e.dimension;
  const giro = (e.getRotation().y * Math.PI) / 180;
  const d = { x: -Math.sin(giro), y: 0, z: Math.cos(giro) };
  const borda = chao(dim, aoLado(e.location, d, PORTA_FRENTE, 0, 0));
  desenha(e, "fm_porta", borda, { dir: d });
  sound(dim, "mob.zombie.woodbreak", borda, 1, 0.55);
  sound(dim, "random.glass", borda, 0.8, 0.6);
}

// ---------------- limpeza ----------------
function tira(tipo: Perigo["tipo"] | undefined, id: string) {
  const fora = perigos.filter((p) => p.id === id && (!tipo || p.tipo === tipo));
  perigos = perigos.filter((p) => !fora.includes(p));
  for (const p of fora) p.fim();
}
/** o bicho morreu ou sumiu: nada dele fica */
export function limpaDe(id: string) {
  tira(undefined, id);
  apagaMarca(id);
  apagaDesenhos(id);
  cancelaTiros(id);
  for (const [alvo, L] of chegadas) chegadas.set(alvo, L.filter((c) => c.dono !== id));
}

export const familiasTeste = {
  perigos: (id?: string, tipo?: Perigo["tipo"]) => perigos.filter((p) => (!id || p.id === id) && (!tipo || p.tipo === tipo)).length,
  marca: (id: string) => marcas.get(id),
};

export function startFamilias() {
  /** quem tem desenho ou perigo guardado, para varrer quando sumir sem morrer (despawn) */
  const vistos = new Map<string, Entity>();
  system.runInterval(() => {
    if (!perigos.length && !marcas.size && !doDono.size) return;
    const t = now();
    // o que um passo criar entra depois: a lista é esvaziada antes
    const agora = perigos;
    perigos = [];
    const ficam: Perigo[] = [];
    for (const p of agora) {
      vistos.set(p.id, p.dono);
      try {
        if (living(p.dono) && p.passo(t)) ficam.push(p);
        else p.fim();
      } catch (err) {
        log("familias: perigo", p.tipo, String(err));
        p.fim();
      }
    }
    perigos = ficam.concat(perigos);
    for (const [id, d] of doDono)
      if (d.arte.some((a) => ARTE.tem(a))) vistos.set(id, d.dono);
      else doDono.delete(id);
    for (const [id, a] of presos) if (!ARTE.tem(a)) presos.delete(id);
    for (const [id, e] of vistos)
      if (!alive(e) || !living(e)) {
        limpaDe(id);
        vistos.delete(id);
      }
  }, 1);
}
