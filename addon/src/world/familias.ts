// ================ FAMÍLIAS DE INIMIGOS (0.16.10): tiros, brasa, onda, âncora e o que fica no chão ================
// world/enemies.ts decide quando cada golpe começa e quando fere; aqui está o que cada um faz no mundo. Tudo o que um bicho
// deixa (aviso, brasa no ar, poça, onda) sai junto quando ele morre ou some.
import { Dimension, Entity, Player, Vector3, system } from "@minecraft/server";
import { Desenhos } from "../boss/chefe_vfx";
import { chao } from "../classes/golpe_util";
import { defendeu, golpe } from "../combat/guarda_dados";
import { cancelaTiros, launch } from "../combat/projectiles";
import { puxaJogador } from "../combat/puxao";
import { COL, alive, dealDamage, distXZ, fx, health, living, log, now, playersNear, sound } from "../core/util";
import { Elemento, avisoNoChao, bola, clarao, estouro } from "../magia/feiticos";
import { viajante } from "../magia/vfx_segue";
import { vfx } from "../core/vfx";
import { DISSIDENTES, Dissidente } from "./dissidentes_dados";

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
  tipo: "brasa" | "onda" | "poca";
  passo: (t: number) => boolean; // false = acabou
  fim: () => void;
}
let perigos: Perigo[] = [];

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
    const h = e.dimension.getBlockFromRay(a, d, { maxDistance: l, includeLiquidBlocks: false, includePassableBlocks: false });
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
const boca = (e: Entity, t: Tiro, dir: Vector3): Vector3 => ({ x: e.location.x + dir.x * t.boca[1], y: e.location.y + t.boca[0], z: e.location.z + dir.z * t.boca[1] });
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

/** começo do preparo: trava o lugar ou o rumo e desenha o aviso do tamanho real. `ticks` = preparo + impacto */
export function prepara(e: Entity, move: Golpe, alvo: Entity, ticks: number): Marca {
  apagaMarca(e.id);
  const dim = e.dimension;
  const m: Marca = { dir: rumo(e.location, alvo.location), arte: [] };
  marcas.set(e.id, m);
  const id = e.typeId.slice(7);
  if (move.kind === "arco") {
    m.ponto = chao(dim, alvo.location);
    m.arte.push(avisoNoChao(dim, m.ponto, "fogo", move.radius!));
    sound(dim, "random.bow", e.location, 1, 0.5);
    clarao(dim, boca(e, DISSIDENTES[id].tiro!, m.dir!), "fogo", 1.2);
  } else if (move.kind === "onda") {
    m.arte.push(avisoNoChao(dim, chao(dim, e.location), "gelo", move.radius!));
    sound(dim, "block.bell.hit", e.location, 1, 1.4);
  } else if (move.kind === "linha") {
    m.arte.push(ARTE.faixa(dim, "dv", chao(dim, e.location), m.dir!, 0.6, move.range, ANCORA.meia, ticks));
    sound(dim, "random.anvil_land", e.location, 0.6, 0.6);
  } else return m;
  vira(e, m.dir!, ticks);
  return m;
}

/** tiro reto (cuspe, grilhão, luz, arpão): sai da arma ou da boca, mirando onde o alvo está agora */
export function atira(e: Entity, d: Dissidente, move: Golpe, alvo: Entity) {
  const T = d.tiro!;
  const dim = e.dimension;
  const de = boca(e, T, rumo(e.location, alvo.location));
  const para = { x: alvo.location.x - de.x, y: alvo.location.y + (alvo.typeId === "minecraft:player" ? 0.8 : 0.35) - de.y, z: alvo.location.z - de.z };
  const l = Math.hypot(para.x, para.y, para.z) || 1;
  const vel = { x: (para.x / l) * T.vel, y: (para.y / l) * T.vel, z: (para.z / l) * T.vel };
  const el: Elemento = T.forma === "cuspe" ? "natureza" : T.forma === "luz" ? "gelo" : T.forma === "arpao" ? "alma" : "vento";
  const nome = T.forma === "grilhao" ? "inimigo:grilhao" : T.forma === "arpao" ? "inimigo:arpao" : "inimigo:magia";
  clarao(dim, de, el);
  sound(dim, T.forma === "cuspe" ? "mob.llama.spit" : T.forma === "luz" ? "block.amethyst_block.chime" : "crossbow.shoot", de, 1, T.forma === "arpao" ? 0.6 : 1);
  // o grilhão é um pedaço de corrente e o arpão uma haste; o resto é uma bola do elemento
  const corpo = T.forma === "grilhao" ? viajante(dim, "cle_corrente", de, vel) : T.forma === "arpao" ? viajante(dim, "cle_lanca", de, vel) : bola(dim, el, de, vel);
  launch({
    dim,
    pos: de,
    vel,
    owner: e,
    ttl: Math.ceil((move.range + 6) / T.vel),
    radius: 0.5,
    particle: "",
    trail: (pos) => {
      corpo(pos);
      fx(dim, "fendas:mote", pos, { color: COL[d.cor], count: 1, speed: 0.3, size: 0.1 });
    },
    hits: "jogadores",
    tambem: alvo.id,
    onHit: (pos, quem) => {
      estouro(dim, pos, el, 0.8);
      if (T.poca && living(e)) poca(e, chao(dim, pos));
      if (!quem) return;
      const antes = health(quem)?.currentValue ?? 0;
      golpe(nome, () => dealDamage(quem, move.dmg, e, "projectile"));
      // o motor diz "acertou" mesmo quando a esquiva ou o escudo cancelam: só deixa lento quem perdeu vida e não defendeu
      if (T.lento && living(quem) && (health(quem)?.currentValue ?? 0) < antes && !defendeu(quem)) quem.addEffect("slowness", Math.round(T.lento * 20), { amplifier: 1, showParticles: true });
    },
  });
}

/** poça do abutre: uma por vez, some em 3 s */
export function poca(e: Entity, pos: Vector3) {
  tira("poca", e.id);
  const dim = e.dimension;
  const nasce = now();
  const arte = ARTE.poe(dim, "ir_poca", pos, { tam: POCA.raio, ticks: POCA.dura, aviso: true });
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
      if (idade % 8 === 0) fx(dim, "fendas:burst", { x: pos.x, y: pos.y + 0.2, z: pos.z }, { color: COL.natureza, count: 4, speed: 1, size: 0.08 });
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
  const corpo = bola(dim, "fogo", de, { x: ate.x - de.x, y: ate.y - de.y, z: ate.z - de.z }, 1.6);
  sound(dim, "mob.ghast.fireball", de, 1, 0.7);
  perigos.push({
    dono: e,
    id: e.id,
    tipo: "brasa",
    passo: (t) => {
      const f = Math.min(1, (t - nasce) / BRASA.voo);
      const q = { x: de.x + (ate.x - de.x) * f, y: de.y + (ate.y - de.y) * f + Math.sin(f * Math.PI) * BRASA.alto, z: de.z + (ate.z - de.z) * f };
      corpo(q);
      fx(dim, "fendas:embers", q, { count: 2, radius: 0.15 });
      if (f < 1) return true;
      estouro(dim, ate, "fogo", move.radius!);
      vfx(dim, "el_estouro_brasa", ate, { x: 0, y: 0, z: 1 }, { tam: 1.4 });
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
  apagaMarca(e.id);
  const dim = e.dimension;
  const c = chao(dim, e.location);
  const raio = move.radius!;
  const nasce = now();
  let antes = -1;
  const arte = [vfx(dim, "onda_gelo", c, { x: 0, y: 0, z: 1 }, { tam: raio / 4 }), vfx(dim, "mg_sino", { x: c.x, y: c.y + 2.2, z: c.z }, { x: 0, y: 0, z: 1 })];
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
      for (let i = 0; i < 12; i++) {
        const a = (i / 12) * Math.PI * 2;
        fx(dim, "fendas:mote", { x: c.x + Math.cos(a) * r, y: c.y + 0.2, z: c.z + Math.sin(a) * r }, { color: COL.gelo, count: 1, speed: 0.2, size: 0.14 });
      }
      antes = r;
      return r < raio;
    },
    fim: () => arte.forEach((x) => ARTE.apaga(x)),
  });
}

/** âncora lançada em linha no rumo travado no preparo: fere e puxa */
export function ancora(e: Entity, move: Golpe, m: Marca) {
  apagaMarca(e.id);
  const dim = e.dimension;
  const d = m.dir!;
  const de = { x: e.location.x, y: e.location.y + 1.2, z: e.location.z };
  const ate = { x: de.x + d.x * move.range, y: de.y - 0.4, z: de.z + d.z * move.range };
  ARTE.voa(dim, "cle_corrente", de, ate, 4, 1.8);
  ARTE.fio(dim, "ex_gelo_fio", de, ate, 8);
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
  vfx(dim, "corte_gelo", { x: e.location.x + d.x, y: e.location.y + 1.1, z: e.location.z + d.z }, d, { tam: 1.3 });
  sound(dim, "mob.vex.charge", e.location, 1, 0.6);
  for (const p of playersNear(dim, e.location, move.range + 0.5)) {
    const x = p.location.x - e.location.x, z = p.location.z - e.location.z;
    if (Math.hypot(x, z) > move.range || x * d.x + z * d.z < -0.2 || Math.abs(p.location.y - e.location.y) > 2.5) continue;
    golpe("inimigo:varre", () => dealDamage(p, move.dmg, e, "entityAttack"));
  }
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
    if (!perigos.length && !marcas.size) return;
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
    for (const [id, e] of vistos)
      if (!alive(e) || !living(e)) {
        limpaDe(id);
        vistos.delete(id);
      }
  }, 1);
}
