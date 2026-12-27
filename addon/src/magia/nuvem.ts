/**
 * Nuvem de Estimação: uma nuvenzinha emburrada que persegue um inimigo, chove nele e solta um raio (docs/MAGIA.md).
 *
 * Voa e decide por script, como o Sapo do Brejo. A chuva e o raio são partículas; o raio é nosso, nunca o do jogo
 * (não põe fogo nem transforma bicho). Nada é gravado: o que sobrar de um reinício a varredura de seguidores.ts tira.
 */
import { Dimension, Entity, Player, Vector3, world, system } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { ABILITIES, afterSpell, overchargeMult, potencia } from "../classes/abilities";
import { lockTarget } from "../combat/lockon";
import { efeitoHostil, podeFerir } from "../combat/pvp";
import { getData } from "../core/data";
import { flash } from "../core/light";
import { RGBA, add, alive, enemiesNear, fx, isEnemy, living, mul, norm, sound, sub, up } from "../core/util";
import { defineConjuracao } from "./conjuracao";
import { tem } from "./estados";
import { alcanca, pulso, toca } from "./formas";
import { nivelDe } from "./maestria";
import { nasce, some } from "./seguidores";

export const NUVEM_ID = "nuvem_estimacao";
export const TIPO_NUVEM = "fendas:nuvem_estimacao";
const AGUA: RGBA = [0.45, 0.65, 1, 0.8];
const RAIO: RGBA = [1, 0.96, 0.55, 1];
const CINZA: RGBA = [0.62, 0.66, 0.75, 0.8];

/** ⚖ tempos em ticks; dano como fração da potência da magia */
export const NUVEM = {
  dura: 280,
  duraCompanhia: 360,
  /** nos últimos 4 s ela cansa: chuva fina e nenhum raio novo */
  cansa: 80,
  surge: 12,
  /** demora a obedecer */
  emburra: 16,
  vel: 0.26,
  busca: 18,
  longeDoDono: 32,
  /** raio da chuva no chão */
  chuva: 1.8,
  cadaChuva: 20,
  parteChuva: 0.12,
  /** chuva acumulada antes do primeiro raio, antes dele em quem já vinha molhado, e entre os seguintes */
  primeiro: 40,
  molhado: 16,
  entre: 45,
  incha: 12,
  raio: 8,
  impacto: 2,
  some: 16,
  /** sem ninguém para molhar por este tempo, vai embora */
  espera: 60,
  salto: 6,
  parteSalto: 0.6,
};

type Fase = "surge" | "emburra" | "voa" | "chove" | "incha" | "raio" | "some";
/** fendas:estado de cada fase (contrato com o modelo) */
const ESTADO: Record<Fase, number> = { surge: 1, emburra: 0, voa: 0, chove: 2, incha: 3, raio: 4, some: 5 };

export interface Nuvem {
  p: Player;
  e: Entity;
  dim: Dimension;
  dano: number;
  temporal: boolean;
  companhia: boolean;
  dura: number;
  fase: Fase;
  t: number;
  idade: number;
  alvo?: Entity;
  /** chuva acumulada desde o último raio, e quanto falta juntar */
  carga: number;
  precisa: number;
  proxChuva: number;
  semAlvo: number;
  cansada: boolean;
  /** quem ela mesma já molhou: água de outra magia é a de quem não está aqui */
  chovidos: Set<string>;
  fim?: () => void;
}
const nuvens = new Map<string, Nuvem>();

const plano = (a: Vector3, b: Vector3) => Math.hypot(a.x - b.x, a.z - b.z);
const yawPara = (de: Vector3, q: Vector3) => (Math.atan2(-(q.x - de.x), q.z - de.z) * 180) / Math.PI;
const centro = (s: Nuvem) => up(s.e.location, 0.4);

/** quanto de altura há: a face de baixo do primeiro bloco sobre `de` */
function teto(dim: Dimension, de: Vector3): number {
  try {
    const b = dim.getBlockFromRay(de, { x: 0, y: 1, z: 0 }, { maxDistance: 8, includePassableBlocks: false, includeLiquidBlocks: false });
    return b ? b.block.y : Infinity;
  } catch {
    return Infinity;
  }
}

/** sobre `base` (pés do alvo ou do dono), sem atravessar o teto e sem tapar o olho de ninguém */
export function pouso(dim: Dimension, base: Vector3, cabeca: number): Vector3 {
  const q = { x: base.x, y: cabeca + 1.2, z: base.z };
  const limite = teto(dim, { x: base.x, y: base.y + 0.3, z: base.z }) - 0.85;
  q.y = Math.max(base.y + 0.3, Math.min(q.y, limite));
  for (const pl of dim.getPlayers({ location: q, maxDistance: 6 })) {
    const olho = pl.getHeadLocation().y;
    if (plano(pl.location, q) >= 1.7 || q.y > olho + 0.7 || q.y + 0.8 < olho - 0.5) continue;
    let dir = { x: q.x - pl.location.x, y: 0, z: q.z - pl.location.z };
    if (Math.hypot(dir.x, dir.z) < 0.1) {
      const v = pl.getViewDirection();
      dir = { x: -v.x, y: 0, z: -v.z };
    }
    const d = norm(dir);
    q.x = pl.location.x + d.x * 1.7;
    q.z = pl.location.z + d.z * 1.7;
  }
  return q;
}

export function encerraNuvem(dono: string) {
  const s = nuvens.get(dono);
  if (!s) return;
  nuvens.delete(dono);
  some(s.e);
  s.fim?.();
}

// ---------------- alvo ----------------
function vale(s: Nuvem, e: Entity): boolean {
  return alive(e) && living(e) && e.dimension.id === s.dim.id && !e.hasTag("fendas_engolido") && plano(e.location, s.p.location) <= NUVEM.busca + 6;
}
function escolhe(s: Nuvem): Entity | undefined {
  const t = lockTarget(s.p);
  if (t && podeFerir(s.p, t) && vale(s, t)) return t;
  if (s.alvo && vale(s, s.alvo)) return s.alvo;
  const de = s.e.location;
  const dist = (e: Entity) => plano(e.location, de) + Math.abs(e.location.y - de.y);
  // sozinha ela só escolhe monstro; o resto, só quando o dono trava a mira
  return enemiesNear(s.dim, de, NUVEM.busca)
    .filter((e) => isEnemy(e) && vale(s, e) && (alcanca(s.dim, centro(s), e) || alcanca(s.dim, s.p.getHeadLocation(), e)))
    .sort((a, b) => dist(a) - dist(b))[0];
}

// ---------------- efeitos ----------------
function vai(s: Nuvem, fase: Fase) {
  s.fase = fase;
  s.t = 0;
  try {
    s.e.setProperty("fendas:estado", ESTADO[fase]);
  } catch {}
}
const vira = (s: Nuvem, q: Vector3) => {
  try {
    s.e.setRotation({ x: 0, y: yawPara(s.e.location, q) });
  } catch {}
};
const barulho = (s: Nuvem, som: string, vol: number, tom: number) => sound(s.dim, som, s.e.location, vol, tom);

/** poucas gotas em risco, do corpo da nuvem até o chão */
function gotas(s: Nuvem, chao: number) {
  if (s.t % 3) return;
  const q = s.e.location, alto = Math.max(0.4, q.y - chao);
  for (let k = 0; k < (s.cansada ? 1 : 3); k++) {
    const a = Math.random() * Math.PI * 2, r = Math.random() * 0.55;
    fx(s.dim, "fendas:streak", { x: q.x + Math.cos(a) * r, y: q.y - Math.random() * alto, z: q.z + Math.sin(a) * r }, { color: AGUA, dir: { x: 0, y: -1, z: 0 }, radius: 0.3, size: 0.035, count: 1 });
  }
}

/** nem gota nem raio empurram */
const firma = (e: Entity) => {
  const para = () => void (alive(e) && e.clearVelocity());
  para();
  system.run(para);
};

/** a chuva: fere de leve, molha, apaga fogo e atrasa quem está embaixo */
function chove(s: Nuvem) {
  const alvo = s.alvo!;
  const q = s.e.location;
  const embaixo = enemiesNear(s.dim, { x: q.x, y: alvo.location.y, z: q.z }, NUVEM.chuva + 0.6, s.p)
    .filter((e) => e.id !== alvo.id && isEnemyOuJogador(e) && plano(e.location, q) <= NUVEM.chuva);
  if (plano(alvo.location, q) <= NUVEM.chuva + 0.6) embaixo.unshift(alvo);
  for (const e of embaixo) {
    if (!vale(s, e) || !alcanca(s.dim, centro(s), e)) continue;
    s.chovidos.add(e.id);
    toca(s.p, e, { dominio: "agua", dano: s.dano * NUVEM.parteChuva, miudo: true }, q);
    firma(e);
    if (alive(e) && living(e)) efeitoHostil(e, "slowness", NUVEM.cadaChuva + 10, { amplifier: 0, showParticles: false });
  }
  barulho(s, "liquid.water", 0.35, 1.8);
}
const isEnemyOuJogador = (e: Entity) => e.typeId === "minecraft:player" || isEnemy(e);

/** risco em zigue-zague, só partículas */
function risco(s: Nuvem, de: Vector3, ate: Vector3) {
  const d = sub(ate, de);
  const n = Math.max(3, Math.min(10, Math.round(Math.hypot(d.x, d.y, d.z) * 3)));
  for (let k = 0; k <= n; k++) {
    const desvio = k && k < n ? (k % 2 ? 0.18 : -0.18) : 0;
    fx(s.dim, "fendas:mote", add(add(de, mul(d, k / n)), { x: desvio, y: 0, z: -desvio }), { color: RAIO, count: 1, speed: 0, size: 0.13, life: 0.2 });
  }
}

function cai(s: Nuvem) {
  const alvo = s.alvo;
  if (!alvo || !vale(s, alvo)) return;
  const meio = up(alvo.location, 1);
  risco(s, centro(s), meio);
  fx(s.dim, "fendas:burst", meio, { color: RAIO, count: 10, speed: 3, size: 0.09 });
  flash(s.dim, meio, 14, 3);
  sound(s.dim, "ambient.weather.lightning.impact", alvo.location, 0.35, 1.6);
  // sem a reação do jogo entre molhados: o salto é o caminho Temporal
  toca(s.p, alvo, { dominio: "raio", dano: s.dano, postura: 8, semReacao: true }, s.e.location);
  firma(alvo);
  if (!s.temporal) return;
  const outro = enemiesNear(s.dim, meio, NUVEM.salto, s.p).filter((e) => e.id !== alvo.id && isEnemyOuJogador(e) && vale(s, e) && tem(e, "molhado"))[0];
  if (!outro) return;
  risco(s, meio, up(outro.location, 1));
  toca(s.p, outro, { dominio: "raio", dano: s.dano * NUVEM.parteSalto, postura: 4, semReacao: true }, meio);
  firma(outro);
}

// ---------------- voo ----------------
function voa(s: Nuvem, para: Vector3) {
  const q = s.e.location, d = sub(para, q);
  const l = Math.hypot(d.x, d.y, d.z);
  const k = l > NUVEM.vel ? NUVEM.vel / l : 1;
  const n = add(q, mul(d, k));
  // o teto vale onde ela está agora, não só no destino
  const limite = teto(s.dim, { x: n.x, y: Math.min(n.y, para.y) - 0.1, z: n.z }) - 0.85;
  if (n.y > limite && limite > para.y - 2) n.y = limite;
  s.e.teleport(n);
}

/** um tick. false = acabou */
function passo(s: Nuvem): boolean {
  const e = s.e;
  if (!e.isValid || !living(s.p) || plano(e.location, s.p.location) > NUVEM.longeDoDono) {
    // a companheira alcança o dono em vez de se perder
    if (!(e.isValid && living(s.p) && s.companhia)) return false;
    e.teleport(pouso(s.dim, s.p.location, s.p.getHeadLocation().y));
  }
  s.idade++;
  s.t++;
  if (!s.cansada && s.idade >= s.dura - NUVEM.cansa) {
    s.cansada = true;
    e.setProperty("fendas:cansada", true);
  }
  if (s.fase !== "some" && s.idade >= s.dura - NUVEM.some) vai(s, "some");

  if (s.fase === "some") {
    if (s.t === 1) {
      barulho(s, "random.fizz", 0.5, 0.6);
      fx(s.dim, "fendas:burst", centro(s), { color: CINZA, count: 10, speed: 1.5, size: 0.12 });
    }
    return s.t < NUVEM.some;
  }
  if (s.fase === "surge") {
    if (s.t >= NUVEM.surge) vai(s, "emburra");
    return true;
  }
  if (s.fase === "emburra") {
    // de costas para o dono, resmunga antes de ir
    if (s.t === 1) vira(s, add(e.location, sub(e.location, s.p.location)));
    if (s.t === 3) barulho(s, "mob.cat.hiss", 0.35, 0.6);
    if (s.t >= NUVEM.emburra) vai(s, "voa");
    return true;
  }

  const antes = s.alvo?.id;
  if (s.fase !== "raio") s.alvo = escolhe(s);
  if (!s.alvo) {
    if (s.fase !== "voa") vai(s, "voa");
    const v = s.p.getViewDirection();
    const atras = add(s.p.location, mul(norm({ x: -v.x || 0.01, y: 0, z: -v.z }), 1.8));
    voa(s, pouso(s.dim, { x: atras.x, y: s.p.location.y, z: atras.z }, s.p.getHeadLocation().y));
    vira(s, s.p.location);
    if (s.companhia) {
      if (s.p.getComponent("minecraft:onfire") && plano(e.location, s.p.location) < 4) {
        s.p.extinguishFire(true);
        barulho(s, "random.fizz", 0.6, 1.2);
        fx(s.dim, "fendas:burst", up(s.p.location, 1), { color: AGUA, count: 10, speed: 2, size: 0.07 });
      }
    } else if (++s.semAlvo >= NUVEM.espera) vai(s, "some");
    return true;
  }
  s.semAlvo = 0;
  const alvo = s.alvo;
  const destino = pouso(s.dim, alvo.location, alvo.getHeadLocation().y);
  // já vinha molhado de outra magia: o raio não se faz esperar
  if (alvo.id !== antes && !s.chovidos.has(alvo.id) && tem(alvo, "molhado")) s.precisa = Math.min(s.precisa, NUVEM.molhado);
  if (s.fase !== "raio") vira(s, alvo.location);
  voa(s, destino);
  const sobre = plano(e.location, destino) <= 1;
  if (s.fase === "voa") {
    if (sobre) {
      vai(s, "chove");
      s.proxChuva = Math.max(s.proxChuva, s.idade + 2);
    }
    return true;
  }
  if (s.fase === "incha") {
    if (s.t >= NUVEM.incha) vai(s, "raio");
    return true;
  }
  if (s.fase === "raio") {
    if (s.t === NUVEM.impacto) cai(s);
    if (s.t >= NUVEM.raio) {
      s.carga = 0;
      s.precisa = NUVEM.entre;
      // longe do raio no tempo: o jogo engole golpe pequeno logo depois de um grande
      s.proxChuva = s.idade + 12;
      vai(s, "chove");
    }
    return true;
  }
  // chovendo
  if (plano(e.location, alvo.location) > NUVEM.chuva + 1.5) {
    vai(s, "voa");
    return true;
  }
  gotas(s, alvo.location.y);
  s.carga++;
  if (s.idade >= s.proxChuva) {
    s.proxChuva = s.idade + NUVEM.cadaChuva;
    chove(s);
  }
  if (s.carga >= s.precisa && !s.cansada && s.idade <= s.proxChuva - 8) {
    vai(s, "incha");
    barulho(s, "mob.cat.hiss", 0.7, 0.5);
    barulho(s, "random.fuse", 0.6, 0.7);
  }
  return true;
}

export function chamaNuvem(p: Player, dano: number): boolean {
  encerraNuvem(p.id); // uma por jogador: lançar de novo troca
  const dim = p.dimension;
  const v = p.getViewDirection();
  const f = norm({ x: v.x || 0, y: 0, z: v.z || 0.01 });
  const q = add(add(p.location, mul(f, 1.2)), { x: -f.z * 1.3, y: 0, z: f.x * 1.3 });
  const onde = pouso(dim, { x: q.x, y: p.location.y, z: q.z }, p.getHeadLocation().y - 0.6);
  const e = nasce(dim, TIPO_NUVEM, onde);
  if (!e) return false;
  const m = getData(p).maestria?.[NUVEM_ID];
  const via = nivelDe(getData(p), NUVEM_ID) >= 5 ? m?.via : undefined;
  const s: Nuvem = {
    p, e, dim, dano, temporal: via === "a", companhia: via === "b", dura: via === "b" ? NUVEM.duraCompanhia : NUVEM.dura,
    fase: "surge", t: 0, idade: 0, carga: 0, precisa: NUVEM.primeiro, proxChuva: 0, semAlvo: 0, cansada: false, chovidos: new Set(),
  };
  const fim = pulso(p, s.dura + 4, 1, () => passo(s), () => encerraNuvem(p.id));
  if (!fim) {
    some(e);
    return false;
  }
  s.fim = fim;
  nuvens.set(p.id, s);
  e.setRotation({ x: 0, y: p.getRotation().y });
  vai(s, "surge");
  sound(dim, "random.pop", onde, 0.9, 0.6);
  fx(dim, "fendas:burst", up(onde, 0.4), { color: CINZA, count: 14, speed: 2, size: 0.14 });
  return true;
}

defineConjuracao(NUVEM_ID, { tempo: 20, gesto: "cast_raise", cor: AGUA, som: "liquid.water", tom: 1.2 });
ABILITIES.set(NUVEM_ID, {
  id: NUVEM_ID,
  name: "Nuvem de Estimação",
  desc: "Uma nuvenzinha emburrada persegue um inimigo, chove nele e, já molhado, solta um raio. A chuva deixa lento e apaga fogo. Se ele morrer, ela procura outro. Trave a mira para escolher quem. Lançar de novo troca a nuvem.",
  mp: 30,
  cd: 240,
  cast: (p) => {
    if (!chamaNuvem(p, SKILLS[NUVEM_ID].base * potencia() * overchargeMult(p).mult)) return false;
    afterSpell(p);
    return true;
  },
});

world.afterEvents.worldLoad.subscribe(() =>
  system.run(() => {
    world.afterEvents.entityDie.subscribe((ev) => {
      if (ev.deadEntity.typeId === "minecraft:player") encerraNuvem(ev.deadEntity.id);
    });
    world.afterEvents.playerDimensionChange.subscribe((ev) => encerraNuvem(ev.player.id));
    world.afterEvents.playerLeave.subscribe((ev) => encerraNuvem(ev.playerId));
  }),
);

export const nuvemTeste = { nuvens };
