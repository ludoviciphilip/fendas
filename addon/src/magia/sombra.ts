/**
 * Sombra Desobediente: a sombra do inimigo se levanta e briga com ele, copiando os golpes que ele dá (docs/MAGIA.md).
 * É uma entidade nossa com a silhueta do bicho (nunca uma cópia dele): não dá saque, experiência nem conta de missão,
 * e inimigo nenhum a escolhe como alvo.
 */
import { Dimension, Entity, Player, Vector3, system } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { ABILITIES, afterSpell, overchargeMult, potencia } from "../classes/abilities";
import { hurtHooks } from "../combat/combat";
import { lockTarget } from "../combat/lockon";
import { getData } from "../core/data";
import { RGBA, add, alive, danoDoMod, enemiesNear, fx, living, msg, mul, naMira, norm, sound, sub, up } from "../core/util";
import { podeFerir } from "../combat/pvp";
import { defineConjuracao } from "./conjuracao";
import { forte } from "./estados";
import { pulso, toca } from "./formas";
import { nivelDe } from "./maestria";
import { nasce, some } from "./seguidores";
import { aoPerderDono, firma, inimigoDe, plano, poeProp, vira, vivoPerto } from "./travessas";

export const SOMBRA_ID = "sombra_desobediente";
export const TIPO_SOMBRA = "fendas:sombra_desobediente";
const BREU: RGBA = [0.12, 0.05, 0.2, 0.85];

/** ⚖ tempos em ticks; dano como fração da potência da magia */
export const SOMBRA = {
  dura: 240,
  alcance: 20,
  longeDoDono: 32,
  surge: 12,
  /** do golpe do inimigo ao dela */
  resposta: 8,
  atraso: 18,
  /** o clipe do deboche inteiro (0,8 s), depois do soco; o soco seguinte o interrompe */
  deboche: 16,
  /** nunca mais depressa que isto */
  cadencia: 20,
  /** sem o inimigo golpear por este tempo, ela soca de leve neste ritmo */
  parado: 40,
  soco: 30,
  fraco: 0.35,
  /** o golpe dele vezes isto, entre o piso e o teto */
  copia: 1.5,
  piso: 0.6,
  teto: { comum: 1.3, forte: 0.9, jogador: 0.8 },
  total: { comum: 10, forte: 8, jogador: 6 },
  passa: 10,
  some: 12,
};

export interface Sombra {
  p: Player;
  e: Entity;
  dim: Dimension;
  dano: number;
  rancor: boolean;
  contagio: boolean;
  alvo: Entity;
  dura: number;
  /** ticks que faltam para sumir de vez */
  t: number;
  idade: number;
  /** o maior golpe que o inimigo deu, e o último ainda sem resposta */
  maior: number;
  visto?: number;
  ultimoVisto: number;
  /** golpe armado: quando sai, quanto fere e o clipe que ainda não começou (o impacto do desenho é 0,4 s depois do início) */
  golpe?: { em: number; dano: number; clipe?: number };
  /** terminado o soco, caçoa */
  deboche?: boolean;
  prox: number;
  total: number;
  /** fim do gesto em curso */
  gesto: number;
  fim?: () => void;
}
const sombras = new Map<string, Sombra>();
/** verdadeiro durante o golpe de uma sombra: nenhuma outra copia (no PvP seria um vaivém sem fim) */
let batendo = false;
/** os testes trocam o sorteio */
export const sorteio = { f: Math.random };

export function encerraSombra(dono: string) {
  const s = sombras.get(dono);
  if (!s) return;
  sombras.delete(dono);
  if (s.e.isValid) fx(s.dim, "fendas:smoke", up(s.e.location, 0.8), { color: BREU, count: 10, speed: 1, size: 0.14 });
  some(s.e);
  s.fim?.();
}

/** a silhueta mais parecida (scripts/gen_sombra.py): vulto, esqueleto, aranha, creeper, quadrúpede ou brutamontes */
export function formaDe(tipo: string): number {
  if (/skeleton|stray|bogged|esqueleto|ossos/.test(tipo)) return 1;
  if (/spider|aranha/.test(tipo)) return 2;
  if (/creeper/.test(tipo)) return 3;
  if (/wolf|hoglin|zoglin|ravager|bear|lobo|javali|urso|fera|besta|alcateia/.test(tipo)) return 4;
  if (/brute|golem|warden|colosso|devorador/.test(tipo)) return 5;
  return 0;
}
const categoria = (e: Entity) => (e.typeId === "minecraft:player" ? "jogador" : forte(e) ? "forte" : "comum");

function veste(s: Sombra) {
  const a = s.alvo;
  const alto = a.getHeadLocation().y - a.location.y + 0.3;
  poeProp(s.e, "fendas:forma", formaDe(a.typeId));
  try {
    s.e.setProperty("fendas:porte", Math.max(0.6, Math.min(1.8, alto / 1.9)));
  } catch {}
}
function gesto(s: Sombra, estado: number, ticks: number) {
  poeProp(s.e, "fendas:estado", estado);
  s.gesto = s.idade + ticks;
}

/** às costas do inimigo, olhando para ele */
function segue(s: Sombra) {
  const a = s.alvo,
    q = s.e.location;
  const v = a.getViewDirection();
  const f = norm({ x: v.x || 0, y: 0, z: v.z || 0.01 });
  const para = { x: a.location.x - f.x * 1.2, y: a.location.y, z: a.location.z - f.z * 1.2 };
  const d = sub(para, q);
  const l = Math.hypot(d.x, d.y, d.z);
  if (l > 0.2) s.e.teleport(l > 6 ? para : add(q, mul(d, Math.min(1, 0.4 / l))));
  vira(s.e, a.location);
}

/** um golpe dela: dano sem postura, para não travar nem interromper ninguém */
function bate(s: Sombra, dano: number) {
  const a = s.alvo;
  if (dano <= 0 || (a.typeId === "minecraft:player" && !podeFerir(s.p, a))) return;
  s.total += dano;
  const meio = up(a.location, 1);
  fx(s.dim, "fendas:burst", meio, { color: BREU, count: 6, speed: 2, size: 0.1 });
  sound(s.dim, "mob.vex.hurt", meio, 0.5, 0.6);
  batendo = true;
  try {
    toca(s.p, a, { dominio: "sombra", dano, miudo: true }, s.e.location);
  } finally {
    batendo = false;
  }
  firma(a);
}

/** arma o golpe: só o visual desobedece */
function arma(s: Sombra, dano: number) {
  const r = sorteio.f();
  const atrasa = r >= 0.12 && r < 0.24;
  const errado = r >= 0.24 && r < 0.36;
  const debocha = r < 0.12;
  const em = s.idade + (atrasa ? SOMBRA.atraso : SOMBRA.resposta);
  s.golpe = { em, dano, clipe: errado ? 5 : 2 };
  s.deboche = debocha;
  s.prox = em + SOMBRA.cadencia - SOMBRA.resposta;
  comeca(s);
}
/** começa o clipe do golpe armado na hora em que o impacto do desenho cai junto com o dano */
function comeca(s: Sombra) {
  const g = s.golpe;
  if (!g || g.clipe === undefined || s.idade < g.em - SOMBRA.resposta) return;
  gesto(s, g.clipe, g.em - s.idade + 4);
  g.clipe = undefined;
}

function proximo(s: Sombra): Entity | undefined {
  const de = s.e.location;
  return enemiesNear(s.dim, de, SOMBRA.passa, s.p)
    .filter((e) => e.id !== s.alvo.id && e.typeId !== "minecraft:player" && inimigoDe(s.p, e) && vivoPerto(s.p, e, SOMBRA.longeDoDono))
    .sort((a, b) => plano(a.location, de) - plano(b.location, de))[0];
}

/** um tick. false = acabou */
function passo(s: Sombra): boolean {
  if (!s.e.isValid || !living(s.p)) return false;
  s.idade++;
  if (s.t > 0) return --s.t > 0;
  if (!vivoPerto(s.p, s.alvo, SOMBRA.longeDoDono)) {
    // caiu (ou sumiu): com o Contágio ela passa para outro
    const outro = s.contagio && !(alive(s.alvo) && living(s.alvo)) ? proximo(s) : undefined;
    if (!outro) return acaba(s);
    s.alvo = outro;
    s.golpe = undefined;
    s.visto = undefined;
    veste(s);
    gesto(s, 1, SOMBRA.surge);
    sound(s.dim, "mob.endermen.portal", outro.location, 0.4, 1.6);
  }
  if (s.idade >= s.dura) return acaba(s);
  segue(s);
  if (s.gesto && s.idade >= s.gesto) {
    s.gesto = 0;
    if (s.deboche && !s.golpe) {
      s.deboche = false;
      gesto(s, 3, SOMBRA.deboche);
      sound(s.dim, "mob.witch.ambient", s.e.location, 0.4, 1.7);
    } else poeProp(s.e, "fendas:estado", 0);
  }
  if (s.idade < SOMBRA.surge) return true;
  if (s.idade % 8 === 0) fx(s.dim, "fendas:mote", up(s.e.location, 0.3), { color: BREU, count: 2, speed: 0.3, size: 0.09 });
  if (s.golpe) {
    comeca(s);
    if (s.idade >= s.golpe.em) {
      bate(s, s.golpe.dano);
      s.golpe = undefined;
    }
    return true;
  }
  const c = categoria(s.alvo);
  const sobra = SOMBRA.total[c] * s.dano - s.total;
  // o último golpe do Rancor vale pelo maior que o inimigo deu
  if (s.rancor && s.idade >= s.dura - 16) {
    // espera o soco anterior baixar o braço, para o clipe recomeçar
    if (s.gesto && s.e.getProperty("fendas:estado") === 2 && s.idade < s.dura - 9) return true;
    s.rancor = false;
    s.deboche = false;
    const dano = Math.max(s.dano * SOMBRA.fraco * 2, Math.min(s.dano * SOMBRA.teto[c] * 2, s.maior * SOMBRA.copia));
    // o dano espera o braço descer, sem passar do fim da sombra
    const em = Math.min(s.idade + SOMBRA.resposta, s.dura - 1);
    if (em <= s.idade) bate(s, dano);
    else s.golpe = { em, dano };
    gesto(s, 2, 12);
    return true;
  }
  if (s.idade < s.prox || sobra <= 0.01) return true;
  // perto do fim não levanta o braço para um golpe que não daria tempo de cair
  if (s.idade + SOMBRA.resposta >= s.dura) return true;
  if (s.visto !== undefined) {
    arma(s, Math.min(sobra, s.dano * SOMBRA.teto[c], Math.max(s.dano * SOMBRA.piso, s.visto * SOMBRA.copia)));
    s.visto = undefined;
  } else if (s.idade - s.ultimoVisto >= SOMBRA.parado) {
    arma(s, Math.min(sobra, s.dano * SOMBRA.fraco));
    s.prox = s.idade + SOMBRA.soco;
  }
  return true;
}
function acaba(s: Sombra) {
  s.golpe = undefined;
  s.t = SOMBRA.some;
  poeProp(s.e, "fendas:estado", 4);
  sound(s.dim, "random.fizz", s.e.location, 0.4, 0.6);
  return true;
}

/** o que a mira (travada ou não) escolhe */
export function naSombra(p: Player): Entity | undefined {
  const vale = (e: Entity | undefined) => vivoPerto(p, e, SOMBRA.alcance) && (e.typeId === "minecraft:player" ? podeFerir(p, e) : inimigoDe(p, e));
  const t = lockTarget(p);
  if (t && vale(t)) return t;
  return naMira(p, SOMBRA.alcance)
    .map((h) => h.entity)
    .find(vale);
}

function solta(p: Player, alvo: Entity, dano: number): boolean {
  encerraSombra(p.id); // uma por jogador
  const dim = p.dimension;
  const v = alvo.getViewDirection();
  const f = norm({ x: v.x || 0, y: 0, z: v.z || 0.01 });
  const onde = { x: alvo.location.x - f.x * 1.2, y: alvo.location.y, z: alvo.location.z - f.z * 1.2 };
  const e = nasce(dim, TIPO_SOMBRA, onde);
  if (!e) return false;
  const d = getData(p);
  const via = nivelDe(d, SOMBRA_ID) >= 5 ? d.maestria?.[SOMBRA_ID]?.via : undefined;
  const s: Sombra = {
    p, e, dim, dano, alvo, rancor: via === "a", contagio: via === "b", t: 0, idade: 0, maior: 0, ultimoVisto: 0, prox: 0, total: 0, gesto: 0, dura: SOMBRA.dura,
  };
  const fim = pulso(p, SOMBRA.dura + SOMBRA.some + 10, 1, () => passo(s), () => encerraSombra(p.id));
  if (!fim) {
    some(e);
    return false;
  }
  s.fim = fim;
  sombras.set(p.id, s);
  veste(s);
  vira(e, alvo.location);
  gesto(s, 1, SOMBRA.surge);
  sound(dim, "mob.endermen.portal", onde, 0.6, 0.6);
  fx(dim, "fendas:smoke", up(onde, 0.3), { color: BREU, count: 14, speed: 1.2, size: 0.14 });
  return true;
}

defineConjuracao(SOMBRA_ID, { tempo: 36, gesto: "cast_raise", cor: BREU, som: "mob.endermen.portal", tom: 0.7 });
ABILITIES.set(SOMBRA_ID, {
  id: SOMBRA_ID,
  name: "Sombra Desobediente",
  desc: "Mire num inimigo: a sombra dele se levanta às costas e briga com ele, copiando os golpes que ele der. Se ele ficar parado, ela dá socos fracos. Nem sempre leva o serviço a sério. Contra os fortes e os chefes, cada golpe tem um limite menor.",
  mp: 45,
  cd: 400,
  cast: (p) => {
    const alvo = naSombra(p);
    if (!alvo) return (msg(p, "§7Sombra sem dono não se levanta: mire num inimigo."), false);
    if (!solta(p, alvo, SKILLS[SOMBRA_ID].base * potencia() * overchargeMult(p).mult)) return false;
    afterSpell(p);
    return true;
  },
});
aoPerderDono(encerraSombra);

// o golpe do inimigo, visto na hora em que sai
hurtHooks.push((ev) => {
  if (batendo || !sombras.size || (danoDoMod.agora && danoDoMod.miudo) || ev.damage <= 0) return;
  const a = ev.damageSource.damagingEntity;
  if (!a) return;
  for (const s of sombras.values()) {
    if (s.alvo.id !== a.id) continue;
    s.visto = ev.damage;
    s.maior = Math.max(s.maior, ev.damage);
    s.ultimoVisto = s.idade;
  }
});

export const sombraTeste = { sombras };
