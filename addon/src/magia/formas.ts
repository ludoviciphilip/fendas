/**
 * Formas reutilizáveis: o mesmo domínio sai como projétil, cone/toque, área com aviso, muralha ou aura.
 * O dano e o estado só acontecem quando o efeito encosta. Cada forma devolve false quando não há lugar
 * para mais um efeito, e aí a magia não é cobrada.
 */
import { Dimension, Entity, Player, Vector3, system } from "@minecraft/server";
import { aimDir } from "../combat/lockon";
import { addPostureExt } from "../combat/combat";
import { launch } from "../combat/projectiles";
import { escalaArea } from "./ajustes";
import { focoNoAlvo } from "./passivas";
import { COL, RGBA, add, alive, dealDamage, enemiesNear, fx, janelaGuardada, living, log, mul, norm, now, sub, up } from "../core/util";
import type { Tipo } from "../realm/afinidades";
import { Elemento, atinge } from "./estados";
import { raioBloco } from "../core/raio";

export type Dominio = "fogo" | "agua" | "gelo" | "raio" | "luz" | "sombra" | "arcano";
export const DOMINIOS: Record<Dominio, { elemento?: Elemento; tipo: Tipo; cor: RGBA }> = {
  fogo: { elemento: "fogo", tipo: "fogo", cor: COL.fogo },
  // as afinidades não têm água: ela fere como magia neutra
  agua: { elemento: "agua", tipo: "arcano", cor: [0.3, 0.6, 1, 0.9] },
  gelo: { elemento: "gelo", tipo: "gelo", cor: COL.gelo },
  raio: { elemento: "raio", tipo: "tempestade", cor: COL.raio },
  // luz e sombra não deixam estado nem reagem
  luz: { tipo: "sagrado", cor: COL.sagrado },
  sombra: { tipo: "trevas", cor: COL.sombra },
  arcano: { tipo: "arcano", cor: [0.62, 0.55, 1, 0.9] },
};

export interface Golpe {
  dominio: Dominio;
  dano: number;
  postura?: number;
  empurra?: number;
  semReacao?: boolean;
  /** um de muitos golpes pequenos seguidos: a couraça pesa menos em cada um */
  /** trilha própria na janela de meio segundo (core/util.ts) */
  trilha?: string;
  miudo?: boolean;
  /** golpe enfraquecido: fere com o tipo do domínio, sem o estado nem a reação do elemento */
  semElemento?: boolean;
  aoTocar?: (alvo: Entity) => void;
  /** vezes o dano neste alvo (queima-roupa, metal) */
  mult?: (alvo: Entity) => number;
  /** golpe que não é magia lançada (artefato): não gasta a carga do Feiticeiro */
  semFoco?: boolean;
}

/** o efeito encostou: dano com o tipo certo, depois estado e reação */
export function toca(p: Player, alvo: Entity, g: Golpe, de: Vector3 = p.location) {
  if (!alive(alvo) || !living(alvo)) return;
  // um golpe da Sarça acabou de entrar neste alvo: este espera a vez, ou o jogo o engole (o tiro da Centelha)
  const guardado = g.dano > 0 && !g.trilha ? (janelaGuardada.get(`${alvo.id}|${p.id}`) ?? 0) - now() : 0;
  if (guardado > 0) return void system.runTimeout(() => toca(p, alvo, g, de), guardado);
  const d = DOMINIOS[g.dominio];
  const dano = g.dano * (g.mult?.(alvo) ?? 1) * (g.dano > 0 && !g.semFoco ? focoNoAlvo(p, alvo, g.dominio) : 1);
  if (dano > 0 && dealDamage(alvo, dano, p, "magic", d.tipo, g.miudo, g.trilha) && g.postura) addPostureExt(alvo, g.postura);
  if (d.elemento && !g.semElemento) atinge(alvo, d.elemento, p, dano, { semReacao: g.semReacao });
  if (g.empurra && alive(alvo)) {
    const q = sub(alvo.location, de);
    const dir = norm({ x: q.x, y: 0, z: q.z });
    try {
      alvo.applyKnockback({ x: dir.x * g.empurra, z: dir.z * g.empurra }, 0.25);
    } catch {} // chefes e alguns bichos não aceitam empurrão
  }
  g.aoTocar?.(alvo);
}

// ---------------- limite de efeitos ----------------
export const MAX_EFEITOS = 20;
export const MAX_POR_JOGADOR = 4;
const ativos = new Set<{ dono: string; ate: number; parado?: boolean }>();
export function efeitosAtivos(dono?: string) {
  const t = now();
  for (const x of ativos) if (t >= x.ate) ativos.delete(x);
  return dono ? [...ativos].filter((x) => x.dono === dono).length : ativos.size;
}
/** corta os efeitos que duram (de um jogador, ou todos) */
export function paraEfeitos(dono?: string) {
  for (const x of ativos)
    if (!dono || x.dono === dono) {
      x.parado = true;
      ativos.delete(x);
    }
}
export interface Lugar {
  solta: () => void;
  parado: () => boolean;
}
/** reserva um lugar por `ticks`; undefined se não couber */
export function reserva(p: Player, ticks: number): Lugar | undefined {
  if (efeitosAtivos() >= MAX_EFEITOS || efeitosAtivos(p.id) >= MAX_POR_JOGADOR) {
    try {
      p.onScreenDisplay.setActionBar("§7Há magia demais no ar. Espere um instante.");
    } catch {}
    return undefined;
  }
  const x: { dono: string; ate: number; parado?: boolean } = { dono: p.id, ate: now() + ticks };
  ativos.add(x);
  return { solta: () => void ativos.delete(x), parado: () => !!x.parado };
}

/** roda `passo` a cada `cada` ticks por `dura`; para se quem lançou sair ou trocar de dimensão */
function mantem(p: Player, dim: Dimension, dura: number, cada: number, passo: (t: number) => void, fim?: () => void): boolean {
  const lugar = reserva(p, dura);
  if (!lugar) return false;
  let t = 0;
  const id = system.runInterval(() => {
    const acabou = t >= dura || lugar.parado() || !p.isValid || p.dimension.id !== dim.id;
    if (!acabou) {
      try {
        passo(t);
      } catch (e) {
        log("efeito de magia falhou", String(e));
      }
      t += cada;
      return;
    }
    system.clearRun(id);
    lugar.solta();
    fim?.();
  }, cada);
  return true;
}

/** como um efeito que dura, mas devolve quem o desfaz antes da hora (e libera o lugar); `passo` false = acabou */
export function pulso(p: Player, dura: number, cada: number, passo: (t: number) => boolean | void, fim?: () => void): (() => void) | undefined {
  const lugar = reserva(p, dura);
  if (!lugar) return undefined;
  const dim = p.dimension.id;
  let t = 0;
  let vivo = true;
  const solta = () => {
    if (!vivo) return;
    vivo = false;
    system.clearRun(id);
    lugar.solta();
  };
  const id = system.runInterval(() => {
    let segue = false;
    try {
      segue = t < dura && !lugar.parado() && p.isValid && p.dimension.id === dim && passo(t) !== false;
    } catch (e) {
      log("efeito de magia falhou", String(e));
    }
    t += cada;
    if (segue) return;
    solta();
    fim?.();
  }, cada);
  return solta;
}

/** sem parede entre `de` e o meio do alvo */
export function alcanca(dim: Dimension, de: Vector3, alvo: Entity): boolean {
  const q = sub(up(alvo.location, 0.9), de);
  const l = Math.hypot(q.x, q.y, q.z);
  if (l < 1.2) return true;
  try {
    const b = raioBloco(dim, de, q, l, { includePassableBlocks: false, includeLiquidBlocks: false });
    return !b;
  } catch (e) {
    log("visada falhou", String(e));
    return false;
  }
}

// ---------------- projétil ----------------
export function projetil(p: Player, g: Golpe, o: { dir?: Vector3; vel?: number; vida?: number; raio?: number; atravessa?: boolean; rastro: (pos: Vector3, dir: Vector3, idade: number) => void; fim?: (pos: Vector3) => void }): boolean {
  const vida = o.vida ?? 24;
  const lugar = reserva(p, vida + 1);
  if (!lugar) return false;
  const dim = p.dimension;
  const dir = o.dir ?? aimDir(p);
  launch({
    dim,
    pos: add(p.getHeadLocation(), mul(dir, 0.9)),
    vel: mul(dir, o.vel ?? 1.4),
    owner: p,
    ttl: vida,
    radius: o.raio ?? 0.6,
    particle: "",
    pierce: o.atravessa,
    trail: (pos, idade) => o.rastro(pos, dir, idade),
    hits: "inimigos",
    onHit: (pos, alvo) => {
      if (alvo && p.isValid) toca(p, alvo, g);
      if (!alvo || !o.atravessa) lugar.solta();
      o.fim?.(pos);
    },
  });
  return true;
}

// ---------------- cone e toque ----------------
/** abre à frente; cada alvo é atingido quando a frente do efeito chega nele (toque = alcance curto) */
export function cone(p: Player, g: Golpe, o: { alcance: number; abertura: number; vel?: number; frente: (de: Vector3, dir: Vector3, dist: number, abertura: number) => void }): boolean {
  const vel = o.vel ?? 0.8;
  o = { ...o, alcance: o.alcance * escalaArea(p) };
  const passos = Math.ceil(o.alcance / vel);
  const dim = p.dimension;
  const de = { ...p.getHeadLocation() };
  de.y -= 0.4;
  const dir = aimDir(p);
  const min = Math.cos((o.abertura / 2) * (Math.PI / 180));
  const pegos = new Set<string>();
  return mantem(p, dim, passos + 1, 1, (t) => {
    const frente = Math.min(o.alcance, (t + 1) * vel);
    o.frente(de, dir, frente, o.abertura);
    for (const e of enemiesNear(dim, de, frente + 1, p)) {
      if (pegos.has(e.id)) continue;
      const q = sub(up(e.location, 0.9), de);
      const l = Math.hypot(q.x, q.y, q.z) || 1;
      // colado no lançador vale sempre: o ângulo não faz sentido ali
      if (l > 1.3 && (q.x * dir.x + q.y * dir.y + q.z * dir.z) / l < min) continue;
      if (l > frente + 0.6 || !alcanca(dim, de, e)) continue;
      pegos.add(e.id);
      toca(p, e, g);
    }
  });
}

// ---------------- área com aviso ----------------
export function area(p: Player, g: Golpe, o: { centro: Vector3; raio: number; aviso: number; dura: number; cada?: number; visual: (c: Vector3, t: number) => void; aoPasso?: (c: Vector3) => void; fim?: () => void }): boolean {
  const cada = o.cada ?? 5;
  o = { ...o, raio: o.raio * escalaArea(p) };
  const dim = p.dimension;
  const c = { ...o.centro };
  const feito = new Map<string, number>();
  return mantem(p, dim, o.aviso + o.dura, cada, (t) => {
    if (t < o.aviso) {
      // aviso discreto: só alguns pontos na borda, sem disco no chão
      for (let k = 0; k < 8; k++) {
        const a = (k / 8) * Math.PI * 2 + t * 0.1;
        fx(dim, "fendas:mote", { x: c.x + Math.cos(a) * o.raio, y: c.y + 0.2, z: c.z + Math.sin(a) * o.raio }, { color: DOMINIOS[g.dominio].cor, count: 1, speed: 0.2, size: 0.1 });
      }
      return;
    }
    o.visual(c, t - o.aviso);
    o.aoPasso?.(c);
    for (const e of enemiesNear(dim, c, o.raio, p)) {
      if (now() < (feito.get(e.id) ?? 0)) continue;
      feito.set(e.id, now() + 20);
      toca(p, e, g, c);
    }
  }, o.fim);
}

// ---------------- muralha ----------------
export function muralha(p: Player, g: Golpe, o: { centro: Vector3; frente: Vector3; largura: number; dura: number; visual: (pontos: Vector3[], t: number) => void; fim?: () => void }): boolean {
  const dim = p.dimension;
  const f = norm({ x: o.frente.x, y: 0, z: o.frente.z });
  const lado = { x: -f.z, y: 0, z: f.x };
  o = { ...o, largura: o.largura * escalaArea(p) };
  const c = { ...o.centro };
  const pontos: Vector3[] = [];
  for (let s = -o.largura / 2; s <= o.largura / 2 + 0.01; s += 1) pontos.push(add(c, mul(lado, s)));
  const feito = new Map<string, number>();
  return mantem(p, dim, o.dura, 2, (t) => {
    o.visual(pontos, t);
    for (const e of enemiesNear(dim, c, o.largura / 2 + 2, p)) {
      const q = sub(e.location, c);
      const aoLongo = q.x * lado.x + q.z * lado.z;
      const atraves = q.x * f.x + q.z * f.z;
      if (Math.abs(aoLongo) > o.largura / 2 + 0.4 || Math.abs(atraves) > 0.8 || q.y > 2.2 || q.y < -1.5) continue;
      if (now() < (feito.get(e.id) ?? 0)) continue;
      feito.set(e.id, now() + 20);
      toca(p, e, g, c);
    }
  }, o.fim);
}

// ---------------- aura ----------------
/** acompanha um portador; fere quem chega a `raio` dele (raio 0 = só o desenho e o `aoPasso`) */
export function aura(p: Player, g: Golpe, o: { portador?: Entity; raio: number; dura: number; cada?: number; visual: (c: Vector3, t: number) => void; aoPasso?: (portador: Entity) => void; fim?: () => void }): boolean {
  const portador = o.portador ?? p;
  o = { ...o, raio: o.raio * escalaArea(p) };
  const dim = p.dimension;
  const feito = new Map<string, number>();
  return mantem(
    p,
    dim,
    o.dura,
    o.cada ?? 5,
    (t) => {
      if (!alive(portador) || !living(portador) || portador.dimension.id !== dim.id) return;
      o.visual(portador.location, t);
      o.aoPasso?.(portador);
      if (o.raio <= 0) return;
      for (const e of enemiesNear(dim, portador.location, o.raio, p)) {
        if (now() < (feito.get(e.id) ?? 0)) continue;
        feito.set(e.id, now() + 20);
        toca(p, e, g, portador.location);
      }
    },
    o.fim
  );
}

export const formasTeste = { ativos };
