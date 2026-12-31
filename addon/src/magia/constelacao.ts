/**
 * Constelação: estrelas presas no ar, uma por lançamento; ao fechar o desenho, quem está dentro queima (docs/MAGIA.md).
 *
 * As estrelas e as linhas são só partículas guardadas na memória: nada vai ao mundo, então não há o que limpar depois
 * de um reinício. Tomar dano não as apaga; morrer, sair ou trocar de dimensão, sim.
 */
import { Dimension, Entity, Player, Vector3, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { ABILITIES, afterSpell, overchargeMult, potencia } from "../classes/abilities";
import { getRT, maxMp } from "../combat/state";
import { ajusteDe } from "./ajustes";
import { getData } from "../core/data";
import { flash } from "../core/light";
import { RGBA, add, alive, dot, enemiesNear, fx, living, mul, msg, norm, now, playersNear, showTitle, sound, sub, up } from "../core/util";
import { ehForte } from "../realm/faixas";
import { ajustes } from "./ajustes";
import { defineConjuracao } from "./conjuracao";
import { pulso, toca } from "./formas";
import { nivelDe } from "./maestria";
import { chaoEm } from "./seguidores";
import { raioBloco } from "../core/raio";

export const CONSTELACAO_ID = "constelacao";
const ESTRELA: RGBA = [0.85, 0.9, 1, 1];
const LINHA: RGBA = [0.55, 0.65, 1, 0.55];
const FOGO: RGBA = [1, 0.85, 0.45, 1];

/** ⚖ tempos em ticks; dano como fração da potência da magia */
export const CONSTELA = {
  min: 3,
  max: 6,
  alcance: 16,
  /** altura do peito */
  altura: 1.2,
  /** fecha quem mira a até isto da primeira (no chão)... */
  perto: 2.4,
  /** ...ou quem mira nela mesma, com esta folga em graus */
  folga: 9,
  /** duas estrelas não ficam mais juntas que isto */
  separa: 1.6,
  expira: 240,
  devolve: 0.5,
  /** quem anda para longe da primeira perde o desenho */
  longe: 32,
  ondas: 3,
  entreOndas: 14,
  porEstrela: 0.15,
  areaCheia: 90,
  areaMax: 240,
  piso: 0.6,
  descanso: 200,
  queda: 0.6,
  /** quanto além da linha ainda vale: para quem nunca foi pego e para quem já levou uma onda deste desenho */
  beira: 0.5,
  preso: 1.5,
  /** o baque das estrelas cadentes, sempre para o miolo do desenho */
  baque: 0.35,
  raioQueda: 2.5,
  manaAliado: 4,
};

interface Desenho {
  p: Player;
  dim: string;
  estrelas: Vector3[];
  /** mana paga pelas estrelas, para devolver parte se apagarem */
  gasto: number;
  ate: number;
}
const desenhos = new Map<string, Desenho>();
/** o clique saiu sem mana porque parecia fechar: não vale estrela */
const deGraca = new Set<string>();

const plano = (a: Vector3, b: Vector3) => Math.hypot(a.x - b.x, a.z - b.z);

// ---------------- geometria (no plano do chão) ----------------
const lado = (a: Vector3, b: Vector3, q: Vector3) => (b.x - a.x) * (q.z - a.z) - (q.x - a.x) * (b.z - a.z);
/** número de voltas diferente de zero: num desenho cruzado vale tudo o que o contorno de fora cerca */
export function dentro(v: Vector3[], q: Vector3, folga = CONSTELA.beira): boolean {
  let voltas = 0;
  for (let i = 0; i < v.length; i++) {
    const a = v[i], b = v[(i + 1) % v.length];
    const dx = b.x - a.x, dz = b.z - a.z;
    // a beirada conta
    const k = Math.max(0, Math.min(1, ((q.x - a.x) * dx + (q.z - a.z) * dz) / (dx * dx + dz * dz || 1)));
    if (Math.hypot(q.x - a.x - dx * k, q.z - a.z - dz * k) <= folga) return true;
    if (a.z <= q.z) {
      if (b.z > q.z && lado(a, b, q) > 0) voltas++;
    } else if (b.z <= q.z && lado(a, b, q) < 0) voltas--;
  }
  return voltas !== 0;
}
/** área do laço de fora que os pontos esticariam */
export function areaDe(v: Vector3[]): number {
  if (v.length < 3) return 0;
  const P = [...v].sort((a, b) => a.x - b.x || a.z - b.z);
  const meia = (L: Vector3[]) => {
    const out: Vector3[] = [];
    for (const q of L) {
      while (out.length > 1 && lado(out[out.length - 2], out[out.length - 1], q) <= 0) out.pop();
      out.push(q);
    }
    out.pop();
    return out;
  };
  const casco = [...meia(P), ...meia([...P].reverse())];
  let s = 0;
  for (let i = 0; i < casco.length; i++) {
    const a = casco[i], b = casco[(i + 1) % casco.length];
    s += a.x * b.z - b.x * a.z;
  }
  return Math.abs(s) / 2;
}
function cruzamentos(v: Vector3[]): number {
  let n = 0;
  for (let i = 0; i < v.length; i++)
    for (let j = i + 2; j < v.length; j++) {
      if (i === 0 && j === v.length - 1) continue;
      const a = v[i], b = v[i + 1], c = v[j], d = v[(j + 1) % v.length];
      if (lado(a, b, c) * lado(a, b, d) < 0 && lado(c, d, a) * lado(c, d, b) < 0) n++;
    }
  return n;
}
/** figuras que o céu reconhece. A lista é surpresa: fora das fichas e dos documentos de jogador */
export function figura(v: Vector3[]): { nome: string; bonus: number } | undefined {
  const L = v.map((a, i) => plano(a, v[(i + 1) % v.length]));
  const parelho = Math.max(...L) <= Math.min(...L) * 1.25;
  const x = cruzamentos(v);
  if (v.length === 3 && parelho) return { nome: "Ponta de Lança", bonus: 1.15 };
  if (v.length === 4 && parelho && !x && areaDe(v) > Math.min(...L) ** 2 * 0.4) return { nome: "Diamante do Norte", bonus: 1.15 };
  if (v.length === 5 && x === 5) return { nome: "Estrela-d'Alva", bonus: 1.25 };
  return undefined;
}

// ---------------- mira ----------------
/** onde a estrela ficaria: o ponto mirado, na altura do peito acima do chão. Vale a vista, não a mira travada */
export function pontoMirado(p: Player): Vector3 | undefined {
  const olho = p.getHeadLocation(), dir = p.getViewDirection(), dim = p.dimension;
  let q = add(olho, mul(dir, CONSTELA.alcance));
  try {
    const b = raioBloco(dim, olho, dir, CONSTELA.alcance, { includePassableBlocks: false, includeLiquidBlocks: false });
    if (b) {
      q = add(b.block.location, b.faceLocation);
      // bateu numa parede: um passo para trás dela
      if (b.face !== "Up") q = sub(q, mul(dir, 0.6));
    }
  } catch {
    return undefined;
  }
  const chao = chaoEm(dim, q.x, q.y, q.z) ?? chaoEm(dim, q.x, p.location.y, q.z);
  return chao === undefined ? undefined : { x: q.x, y: chao + CONSTELA.altura, z: q.z };
}
/** mirar perto da primeira estrela (no chão ou nela mesma) fecha */
export function fecharia(p: Player, estrelas: Vector3[], ponto = pontoMirado(p)): boolean {
  if (estrelas.length < CONSTELA.min) return false;
  const a = estrelas[0];
  if (ponto && plano(ponto, a) <= CONSTELA.perto) return true;
  const olho = p.getHeadLocation(), dir = norm(p.getViewDirection());
  const d = sub(a, olho);
  const ao = dot(d, dir);
  if (ao <= 0 || ao > CONSTELA.alcance + 8) return false;
  const fora = sub(d, mul(dir, ao));
  return Math.hypot(fora.x, fora.y, fora.z) <= Math.max(1.1, ao * Math.tan((CONSTELA.folga * Math.PI) / 180));
}

// ---------------- desenho no ar ----------------
function linha(dim: Dimension, a: Vector3, b: Vector3, cor: RGBA, passo: number, tam: number, vida: number) {
  const d = sub(b, a);
  const n = Math.min(20, Math.max(1, Math.round(Math.hypot(d.x, d.y, d.z) / passo)));
  for (let k = 1; k < n; k++) fx(dim, "fendas:mote", add(a, mul(d, k / n)), { color: cor, count: 1, speed: 0, size: tam, life: vida });
}
function brilho(dim: Dimension, q: Vector3, tam: number, vida: number, cor = ESTRELA) {
  fx(dim, "fendas:twinkle", q, { color: cor, size: tam, life: vida, count: 1, radius: 0.05 });
}

export function apagaDesenho(dono: string, devolve = false) {
  const s = desenhos.get(dono);
  if (!s) return;
  desenhos.delete(dono);
  if (!devolve || !s.p.isValid || !living(s.p)) return;
  const r = getRT(s.p);
  r.mp = Math.min(maxMp(getData(s.p)), r.mp + s.gasto * CONSTELA.devolve);
  sound(s.p.dimension, "random.fizz", s.p.location, 0.5, 1.6);
  msg(s.p, "§7As estrelas se apagaram. Parte da mana voltou.");
}

function mostra() {
  const t = now();
  for (const [dono, s] of desenhos) {
    const p = s.p;
    if (!p.isValid || !living(p) || p.dimension.id !== s.dim) {
      apagaDesenho(dono);
      continue;
    }
    if (t >= s.ate || plano(p.location, s.estrelas[0]) > CONSTELA.longe) {
      apagaDesenho(dono, true);
      continue;
    }
    try {
      const dim = p.dimension, v = s.estrelas;
      if (t % 8 < 2) {
        for (const q of v) brilho(dim, q, 0.22, 0.5);
        for (let i = 1; i < v.length; i++) linha(dim, v[i - 1], v[i], LINHA, 0.9, 0.05, 0.5);
      }
      // a primeira acena quando a mira está em posição de fechar
      if (t % 6 < 2 && fecharia(p, v))
        for (let k = 0; k < 8; k++) {
          const a = (k / 8) * Math.PI * 2 + t * 0.1;
          fx(dim, "fendas:mote", add(v[0], { x: Math.cos(a) * 0.55, y: 0, z: Math.sin(a) * 0.55 }), { color: FOGO, count: 1, speed: 0, size: 0.07, life: 0.3 });
        }
    } catch {} // área descarregada
  }
}

// ---------------- fechar ----------------
/** segura o tranco do golpe na hora e no tick seguinte; o que ainda passar, a folga das ondas cobre */
const firma = (e: Entity) => {
  const para = () => void (alive(e) && e.clearVelocity());
  para();
  system.run(para);
};
/** depois de parado o tranco do jogo, um empurrão curto para o miolo; quem é forte nem se mexe */
function baque(e: Entity, centro: Vector3) {
  firma(e);
  system.runTimeout(() => {
    if (!alive(e) || !living(e) || ehForte(e) || plano(e.location, centro) < 1) return;
    const d = norm({ x: centro.x - e.location.x, y: 0, z: centro.z - e.location.z });
    try {
      e.applyKnockback({ x: d.x * CONSTELA.baque, z: d.z * CONSTELA.baque }, 0.12);
    } catch {} // alguns bichos não aceitam empurrão
  }, 2);
}
function fecha(p: Player, s: Desenho, poder: number): boolean {
  const v = [...s.estrelas], n = v.length;
  const area = areaDe(v);
  if (area < 3) {
    msg(p, "§7As estrelas estão quase em linha: não cercam nada.");
    return false;
  }
  const dim = p.dimension;
  const centro = mul(v.reduce((a, b) => add(a, b), { x: 0, y: 0, z: 0 }), 1 / n);
  const alcance = Math.max(...v.map((q) => Math.hypot(q.x - centro.x, q.y - centro.y, q.z - centro.z))) + 5;
  const baixo = Math.min(...v.map((q) => q.y)) - CONSTELA.altura - 3, alto = Math.max(...v.map((q) => q.y)) + 3;
  const fig = figura(v);
  const m = getData(p).maestria?.[CONSTELACAO_ID];
  const via = nivelDe(getData(p), CONSTELACAO_ID) >= 5 ? m?.via : undefined;
  const dano = SKILLS[CONSTELACAO_ID].base * poder * (1 + CONSTELA.porEstrela * (n - CONSTELA.min)) * (fig?.bonus ?? 1) * Math.max(CONSTELA.piso, Math.min(1, Math.sqrt(CONSTELA.areaCheia / area)));
  const ultima = 2 + (CONSTELA.ondas - 1) * CONSTELA.entreOndas;
  const queda = ultima + CONSTELA.entreOndas;
  const fim = via === "a" ? queda + 4 : ultima + 6;

  const acende = () => {
    for (const q of v) brilho(dim, q, 0.4, 0.5, FOGO);
    for (let i = 0; i < n; i++) linha(dim, v[i], v[(i + 1) % n], FOGO, 0.7, 0.1, 0.45);
  };
  const marcados = new Set<string>();
  const onda = () => {
    acende();
    // brasas baixas espalhadas por dentro: poucas, para não esconder ninguém
    for (let k = 0, feitas = 0; k < 40 && feitas < 10; k++) {
      const q = { x: centro.x + (Math.random() - 0.5) * alcance * 2, y: centro.y - 1, z: centro.z + (Math.random() - 0.5) * alcance * 2 };
      if (!dentro(v, q)) continue;
      feitas++;
      fx(dim, "fendas:mote", q, { color: FOGO, count: 2, speed: 0.8, size: 0.1, life: 0.5 });
    }
    sound(dim, "mob.blaze.shoot", centro, 0.45, 1.5);
    for (const e of enemiesNear(dim, centro, alcance, p))
      if (e.location.y >= baixo && e.location.y <= alto && dentro(v, e.location, marcados.has(e.id) ? CONSTELA.preso : CONSTELA.beira)) {
        marcados.add(e.id);
        toca(p, e, { dominio: "arcano", dano, miudo: true }, centro);
        firma(e);
      }
    if (via !== "b") return;
    for (const q of playersNear(dim, centro, alcance)) {
      if (q.id === p.id || !living(q) || !dentro(v, q.location)) continue;
      const r = getRT(q);
      r.mp = Math.min(maxMp(getData(q)), r.mp + CONSTELA.manaAliado);
      fx(dim, "fendas:mote", up(q.location, 1), { color: ESTRELA, count: 4, speed: 0.6, size: 0.08 });
    }
  };
  const impacto = () => {
    const pegos = new Set<string>();
    for (const q of v) {
      const chao = { x: q.x, y: q.y - CONSTELA.altura, z: q.z };
      fx(dim, "fendas:burst", up(chao, 0.3), { color: FOGO, count: 12, speed: 3.5, size: 0.11 });
      flash(dim, up(chao, 1), 13, 4);
      for (const e of enemiesNear(dim, chao, CONSTELA.raioQueda, p)) {
        if (pegos.has(e.id)) continue;
        pegos.add(e.id);
        toca(p, e, { dominio: "arcano", dano: dano * CONSTELA.queda, postura: 8 }, chao);
        baque(e, centro);
      }
    }
    sound(dim, "random.explode", centro, 0.6, 1.6);
  };
  let t = 0;
  const solta = pulso(p, fim + 2, 1, () => {
    t++;
    if (!living(p)) return false;
    if (t >= 2 && t <= ultima && (t - 2) % CONSTELA.entreOndas === 0) onda();
    // Cadente: as estrelas descem até os vértices
    if (via === "a" && t > ultima && t < queda)
      for (const q of v) {
        const alto = (queda - t) / (queda - ultima);
        brilho(dim, up(q, alto * 7 - (1 - alto) * CONSTELA.altura), 0.3, 0.2, FOGO);
      }
    if (via === "a" && t === queda) impacto();
    return t < fim;
  });
  if (!solta) return false;
  desenhos.delete(p.id);
  acende();
  sound(dim, "beacon.power", centro, 0.8, 1.5);
  if (fig) {
    showTitle(p, `§e✦ ${fig.nome}`, { fadeInDuration: 3, stayDuration: 25, fadeOutDuration: 8 });
    sound(dim, "random.levelup", p.location, 0.5, 1.7);
  }
  return true;
}

// ---------------- o lançamento ----------------
/** quem usa o lançamento para outra coisa (a lição do observatório): sai o gesto, sem estrela nem desenho */
export const semDesenho: { f?: (p: Player) => boolean } = {};
function lanca(p: Player): boolean {
  const gratis = deGraca.delete(p.id);
  if (semDesenho.f?.(p)) return true;
  const s = desenhos.get(p.id);
  const ponto = pontoMirado(p);
  const r = getRT(p);
  const antes = r.mp;
  if (s && fecharia(p, s.estrelas, ponto)) {
    if (!fecha(p, s, potencia() * overchargeMult(p).mult)) return false;
    afterSpell(p);
    system.run(() => {
      // fechar não custa; o descanso vem depois de um desenho inteiro
      r.mp = Math.max(r.mp, antes);
      r.cd.set(CONSTELACAO_ID, now() + Math.round(CONSTELA.descanso * ajusteDe(p, CONSTELACAO_ID).recarga));
    });
    return true;
  }
  if (gratis) return (msg(p, "§bMana insuficiente para outra estrela."), false);
  if (s && s.estrelas.length >= CONSTELA.max) return (msg(p, "§7O céu está cheio: mire na primeira estrela para fechar."), false);
  if (!ponto) return (msg(p, "§7Ali não há chão para segurar uma estrela."), false);
  if (s && s.estrelas.some((q) => plano(q, ponto) < CONSTELA.separa)) return (msg(p, "§7Muito perto de outra estrela."), false);
  if (s && areaDe([...s.estrelas, ponto]) > CONSTELA.areaMax) return (msg(p, "§7O desenho ficaria grande demais."), false);
  const d = s ?? { p, dim: p.dimension.id, estrelas: [], gasto: 0, ate: 0 };
  d.estrelas.push(ponto);
  d.ate = now() + CONSTELA.expira;
  desenhos.set(p.id, d);
  system.run(() => (d.gasto += Math.max(0, antes - r.mp)));
  const n = d.estrelas.length, dim = p.dimension;
  brilho(dim, ponto, 0.45, 0.5);
  fx(dim, "fendas:burst", ponto, { color: ESTRELA, count: 8, speed: 1.6, size: 0.08 });
  // o som sobe a cada estrela
  sound(dim, "chime.amethyst_block", ponto, 1, 0.6 + 0.22 * n);
  sound(dim, "note.bell", ponto, 0.6, 0.6 + 0.2 * n);
  // outro som avisa que dá para fechar
  if (n === CONSTELA.min) sound(p.dimension, "random.orb", p.location, 0.8, 0.8);
  system.runTimeout(() => {
    try {
      p.onScreenDisplay.setActionBar(n < CONSTELA.min ? `§bEstrela ${n} §7de ${CONSTELA.max}` : `§bEstrela ${n} §7de ${CONSTELA.max} · §emire na primeira para fechar`);
    } catch {}
  }, 1);
  return true;
}

defineConjuracao(CONSTELACAO_ID, { gesto: "cast_forward", cor: ESTRELA, som: "chime.amethyst_block", tom: 1.4 });
ABILITIES.set(CONSTELACAO_ID, {
  id: CONSTELACAO_ID,
  name: "Constelação",
  desc: "Você prende estrelas no ar, uma por vez, onde estiver olhando. A partir da terceira, olhe de novo para a primeira e lance: ao fechar o desenho, as linhas acendem e queimam quem ficou dentro. Mais estrelas, mais forte. A mana é por estrela. Dizem que o céu reconhece alguns desenhos.",
  mp: 8,
  cd: 8,
  cast: lanca,
});

// sem mana para mais uma estrela ainda dá para fechar
ajustes.push((p, id, a) => {
  if (id !== CONSTELACAO_ID) return;
  deGraca.delete(p.id);
  const s = desenhos.get(p.id);
  if (!s || getRT(p).mp >= 8 * a.mana || !fecharia(p, s.estrelas)) return;
  a.mana = 0;
  deGraca.add(p.id);
});

world.afterEvents.worldLoad.subscribe(() =>
  system.run(() => {
    system.runInterval(mostra, 2);
    world.afterEvents.entityDie.subscribe((ev) => {
      if (ev.deadEntity.typeId === "minecraft:player") apagaDesenho(ev.deadEntity.id);
    });
    world.afterEvents.playerDimensionChange.subscribe((ev) => apagaDesenho(ev.player.id));
    world.afterEvents.playerLeave.subscribe((ev) => apagaDesenho(ev.playerId));
  }),
);

export const constelaTeste = { desenhos };
