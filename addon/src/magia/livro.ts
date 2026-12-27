/**
 * Livro Faminto: um grimório solto que persegue, morde e engorda; ao se fechar estoura em páginas cortantes, tantas
 * quanto comeu (docs/MAGIA.md). Lançar de novo fecha na hora que o dono quiser.
 */
import { Dimension, Entity, Player, Vector3, system } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { ABILITIES, afterSpell, overchargeMult, potencia } from "../classes/abilities";
import { lockTarget } from "../combat/lockon";
import { getRT, maxMp } from "../combat/state";
import { getData } from "../core/data";
import { flash } from "../core/light";
import { RGBA, add, alive, enemiesNear, fx, living, msg, mul, norm, now, sound, sub, up } from "../core/util";
import { ajusteDe, ajustes } from "./ajustes";
import { defineConjuracao } from "./conjuracao";
import { alcanca, pulso, toca } from "./formas";
import { nivelDe } from "./maestria";
import { chaoEm, nasce, some } from "./seguidores";
import { aoPerderDono, firma, inimigoDe, plano, poeProp, vira, vivoPerto } from "./travessas";

export const LIVRO_ID = "livro_faminto";
export const TIPO_LIVRO = "fendas:livro_faminto";
const TINTA: RGBA = [0.55, 0.3, 0.75, 0.9];
const PAGINA: RGBA = [1, 0.96, 0.82, 1];

/** ⚖ tempos em ticks; dano como fração da potência da magia */
export const LIVRO = {
  dura: 200,
  surge: 12,
  vel: 0.34,
  busca: 14,
  longeDoDono: 28,
  morde: 9,
  impacto: 5,
  /** pausa mastigando entre uma mordida e outra */
  mastiga: 20,
  mastigaGuloso: 10,
  mordida: 0.5,
  gula: 8,
  fecha: 16,
  estoura: 8,
  some: 12,
  solta: 2,
  voo: 6,
  alcancePagina: 9,
  pagina: 0.35,
  /** páginas num mesmo inimigo: todas contam, senão engordar o livro contra um só não valeria a pena */
  porAlvo: 8,
  manaPorPagina: 2,
  /** nunca mais perto do dono que isto (no plano), e sempre acima do chão */
  afastado: 2,
  doChao: 0.6,
  recarga: 280,
};

type Fase = "surge" | "voa" | "morde" | "fecha" | "estoura" | "some";
/** fendas:estado de cada fase (contrato com o modelo); 0 = parado ao lado do dono */
const ESTADO: Record<Fase, number> = { surge: 1, voa: 2, morde: 3, fecha: 4, estoura: 5, some: 6 };

export interface Livro {
  p: Player;
  e: Entity;
  dim: Dimension;
  dano: number;
  guloso: boolean;
  bibliotecario: boolean;
  fase: Fase;
  t: number;
  idade: number;
  alvo?: Entity;
  mordido?: string;
  prox: number;
  gula: number;
  /** quando foi lançado e quanto descansa */
  desde: number;
  recarga: number;
  fim?: () => void;
}
const livros = new Map<string, Livro>();

/** a recarga conta do lançamento; com o livro fora ela fica aberta, para o dono poder fechá-lo */
function descansa(p: Player, desde: number, recarga: number) {
  system.run(() => {
    if (p.isValid) getRT(p).cd.set(LIVRO_ID, Math.max(now() + 10, desde + recarga));
  });
}

export function encerraLivro(dono: string) {
  const s = livros.get(dono);
  if (!s) return;
  livros.delete(dono);
  some(s.e);
  s.fim?.();
  if (s.p.isValid) descansa(s.p, s.desde, s.recarga);
}

function vai(s: Livro, fase: Fase) {
  s.fase = fase;
  s.t = 0;
  poeProp(s.e, "fendas:estado", ESTADO[fase]);
}

/** o travado manda; senão troca de vítima a cada mordida */
function escolhe(s: Livro): Entity | undefined {
  const travado = lockTarget(s.p);
  const L = enemiesNear(s.dim, s.e.location, LIVRO.busca, s.p)
    .filter((e) => inimigoDe(s.p, e) && e.typeId !== "minecraft:player" && vivoPerto(s.p, e, LIVRO.busca + 4) && alcanca(s.dim, s.e.location, e));
  if (vivoPerto(s.p, travado, LIVRO.busca + 4) && (travado.typeId !== "minecraft:player" || inimigoDe(s.p, travado))) {
    // uma mordida no travado, uma em quem estiver ao lado
    if (s.mordido !== travado.id) return travado;
    return L.find((e) => e.id !== travado.id && plano(e.location, travado.location) < 7) ?? travado;
  }
  if (s.alvo && s.alvo.id !== s.mordido && vivoPerto(s.p, s.alvo, LIVRO.busca + 4)) return s.alvo;
  const perto = L.sort((a, b) => plano(a.location, s.e.location) - plano(b.location, s.e.location));
  return perto.find((e) => e.id !== s.mordido) ?? perto[0];
}

const meio = (e: Entity) => up(e.location, Math.max(0.3, Math.min(1.3, e.getHeadLocation().y - e.location.y - 0.2)));

/** o destino empurrado para longe da cara do dono e erguido do chão */
function lugar(s: Livro, q: Vector3): Vector3 {
  const o = s.p.location;
  let dx = q.x - o.x,
    dz = q.z - o.z;
  const h = Math.hypot(dx, dz);
  if (h < LIVRO.afastado) {
    if (h < 0.1) {
      const v = s.p.getViewDirection();
      (dx = -v.z), (dz = v.x);
    }
    const k = LIVRO.afastado / (Math.hypot(dx, dz) || 1);
    (dx *= k), (dz *= k);
  }
  const x = o.x + dx,
    z = o.z + dz;
  const chao = chaoEm(s.dim, x, q.y, z);
  return { x, y: chao === undefined ? q.y : Math.max(q.y, chao + LIVRO.doChao), z };
}
/** a boca fica um pouco acima e à frente da origem */
function boca(s: Livro): Vector3 {
  const a = (s.e.getRotation().y * Math.PI) / 180;
  return add(s.e.location, { x: -Math.sin(a) * 0.5, y: 0.35, z: Math.cos(a) * 0.5 });
}

function voa(s: Livro, para: Vector3, vel = LIVRO.vel) {
  const q = s.e.location,
    d = sub(lugar(s, para), q);
  const l = Math.hypot(d.x, d.y, d.z);
  if (l < 0.05) return;
  s.e.teleport(add(q, mul(d, Math.min(1, vel / l))));
}

function morde(s: Livro) {
  const a = s.alvo;
  // colado no dono, o livro morde de um pouco mais longe
  if (!a || !vivoPerto(s.p, a, LIVRO.busca + 6) || plano(a.location, s.e.location) > LIVRO.afastado + 1) return;
  const onde = meio(a);
  s.mordido = a.id;
  if (s.gula < LIVRO.gula) poeProp(s.e, "fendas:gula", ++s.gula);
  fx(s.dim, "fendas:burst", onde, { color: PAGINA, count: 6, speed: 2, size: 0.07 });
  sound(s.dim, "random.eat", onde, 0.8, 0.7 + s.gula * 0.04);
  toca(s.p, a, { dominio: "arcano", dano: s.dano * LIVRO.mordida, miudo: true }, s.e.location);
  firma(a);
}

/** um risco de papel de `de` até `ate`, em `LIVRO.voo` instantes */
function pagina(dim: Dimension, de: Vector3, ate: Vector3) {
  const d = sub(ate, de);
  let k = 0;
  const id = system.runInterval(() => {
    k++;
    try {
      fx(dim, "fendas:streak", add(de, mul(d, k / LIVRO.voo)), { color: PAGINA, dir: norm(d), radius: 0.25, size: 0.07, count: 1 });
    } catch {} // área descarregada
    if (k >= LIVRO.voo) system.clearRun(id);
  }, 1);
}

/** leque: as páginas se repartem entre quem está perto; o que sobra voa para os lados */
function estoura(s: Livro) {
  const n = s.gula;
  const q = boca(s);
  flash(s.dim, q, 12, 3);
  fx(s.dim, "fendas:burst", q, { color: TINTA, count: 10, speed: 2.5, size: 0.11 });
  sound(s.dim, "item.book.page_turn", q, 1, 0.8);
  if (!n) return;
  const perto = enemiesNear(s.dim, q, LIVRO.alcancePagina, s.p)
    .filter((e) => inimigoDe(s.p, e) && vivoPerto(s.p, e, LIVRO.longeDoDono) && alcanca(s.dim, q, e))
    .sort((a, b) => Number(b.id === s.alvo?.id) - Number(a.id === s.alvo?.id) || plano(a.location, q) - plano(b.location, q));
  const em = new Map<string, { e: Entity; k: number }>();
  const giro = (s.e.getRotation().y * Math.PI) / 180;
  for (let i = 0; i < n; i++) {
    const e = perto.length ? perto[i % perto.length] : undefined;
    const x = e && (em.get(e.id) ?? { e, k: 0 });
    if (x && x.k < LIVRO.porAlvo) {
      x.k++;
      em.set(x.e.id, x);
      const m = meio(x.e);
      pagina(s.dim, q, { x: m.x + (Math.random() - 0.5) * 0.5, y: m.y + (Math.random() - 0.5) * 0.5, z: m.z + (Math.random() - 0.5) * 0.5 });
    } else {
      const a = giro + ((i + 0.5) / n - 0.5) * 2.6;
      pagina(s.dim, q, add(q, { x: -Math.sin(a) * 4, y: 0.2, z: Math.cos(a) * 4 }));
    }
  }
  const { p, dim, dano, bibliotecario } = s;
  system.runTimeout(() => {
    if (!p.isValid || !living(p) || p.dimension.id !== dim.id) return;
    let acertos = 0;
    for (const { e, k } of em.values()) {
      if (!alive(e) || !living(e)) continue;
      const onde = meio(e);
      toca(p, e, { dominio: "arcano", dano: dano * LIVRO.pagina * k, miudo: true }, q);
      firma(e);
      acertos += k;
      if (bibliotecario) pagina(dim, onde, up(p.location, 1));
    }
    if (!bibliotecario || !acertos) return;
    system.runTimeout(() => {
      if (!p.isValid || !living(p)) return;
      const r = getRT(p);
      r.mp = Math.min(maxMp(getData(p)), r.mp + acertos * LIVRO.manaPorPagina);
      sound(p.dimension, "random.orb", p.location, 0.5, 1.6);
    }, LIVRO.voo);
  }, LIVRO.voo);
}

/** um tick. false = acabou */
function passo(s: Livro): boolean {
  const e = s.e;
  if (!e.isValid || !living(s.p)) return false;
  if (plano(e.location, s.p.location) > LIVRO.longeDoDono) e.teleport(up(s.p.location, 1.6));
  s.idade++;
  s.t++;
  if ((s.fase === "voa" || s.fase === "morde") && s.idade >= LIVRO.dura) fecha(s);
  switch (s.fase) {
    case "surge":
      if (s.t >= LIVRO.surge) vai(s, "voa");
      return true;
    case "morde":
      if (s.alvo && alive(s.alvo)) voa(s, meio(s.alvo), LIVRO.vel);
      if (s.t === LIVRO.impacto) morde(s);
      if (s.t >= LIVRO.morde) {
        s.prox = s.idade + (s.guloso ? LIVRO.mastigaGuloso : LIVRO.mastiga);
        vai(s, "voa");
      }
      return true;
    case "fecha":
      // treme inchado
      e.teleport(add(e.location, { x: s.t % 2 ? 0.07 : -0.07, y: 0, z: 0 }));
      if (s.t % 4 === 0) sound(s.dim, "item.book.put", e.location, 0.7, 0.6 + s.t * 0.05);
      if (s.t >= LIVRO.fecha) vai(s, "estoura");
      return true;
    case "estoura":
      if (s.t === LIVRO.solta) estoura(s);
      if (s.t >= LIVRO.estoura) vai(s, "some");
      return true;
    case "some":
      return s.t < LIVRO.some;
  }
  s.alvo = escolhe(s);
  if (!s.alvo) {
    const v = s.p.getViewDirection();
    const f = norm({ x: v.x || 0, y: 0, z: v.z || 0.01 });
    // ao lado, abaixo da mira e sem encostar no dono
    voa(s, add(s.p.location, { x: -f.z * 2.1 + f.x * 0.6, y: 0.8, z: f.x * 2.1 + f.z * 0.6 }));
    poeProp(e, "fendas:estado", 0);
    return true;
  }
  poeProp(e, "fendas:estado", ESTADO.voa);
  const m = meio(s.alvo);
  vira(e, m);
  const junto = lugar(s, m);
  const d = Math.hypot(junto.x - e.location.x, junto.y - e.location.y, junto.z - e.location.z);
  if (s.idade >= s.prox) {
    voa(s, m);
    if (d < 1.2) vai(s, "morde");
  } else {
    // mastiga rodeando a presa
    const a = s.idade * 0.22;
    voa(s, add(m, { x: Math.cos(a) * 1.5, y: 0.5, z: Math.sin(a) * 1.5 }));
    if (s.idade % 7 === 0) sound(s.dim, "random.eat", e.location, 0.25, 1.4);
  }
  return true;
}

function fecha(s: Livro) {
  if (s.fase === "fecha" || s.fase === "estoura" || s.fase === "some") return false;
  vai(s, "fecha");
  return true;
}

function solta(p: Player, dano: number): boolean {
  const dim = p.dimension;
  const v = p.getViewDirection();
  const f = norm({ x: v.x || 0, y: 0, z: v.z || 0.01 });
  const onde = add(p.location, { x: f.x * 0.9 - f.z * 2, y: 0.9, z: f.z * 0.9 + f.x * 2 });
  const e = nasce(dim, TIPO_LIVRO, onde);
  if (!e) return false;
  const d = getData(p);
  const via = nivelDe(d, LIVRO_ID) >= 5 ? d.maestria?.[LIVRO_ID]?.via : undefined;
  const s: Livro = {
    p, e, dim, dano, guloso: via === "a", bibliotecario: via === "b", fase: "surge", t: 0, idade: 0, prox: 0, gula: 0,
    desde: now(), recarga: Math.round(LIVRO.recarga * ajusteDe(p, LIVRO_ID).recarga),
  };
  const fim = pulso(p, LIVRO.dura + LIVRO.fecha + LIVRO.estoura + LIVRO.some + 10, 1, () => passo(s), () => encerraLivro(p.id));
  if (!fim) {
    some(e);
    return false;
  }
  s.fim = fim;
  livros.set(p.id, s);
  e.setRotation({ x: 0, y: p.getRotation().y });
  vai(s, "surge");
  sound(dim, "item.book.page_turn", onde, 1, 0.6);
  fx(dim, "fendas:burst", onde, { color: TINTA, count: 10, speed: 2, size: 0.11 });
  return true;
}

function lanca(p: Player): boolean {
  const s = livros.get(p.id);
  if (s) {
    if (!fecha(s)) return (msg(p, "§7O livro já está se fechando."), false);
    descansa(p, s.desde, s.recarga);
    return true;
  }
  if (!solta(p, SKILLS[LIVRO_ID].base * potencia() * overchargeMult(p).mult)) return false;
  afterSpell(p);
  // aberta: o próximo lançamento fecha o livro
  system.run(() => livros.has(p.id) && getRT(p).cd.delete(LIVRO_ID));
  return true;
}

defineConjuracao(LIVRO_ID, { tempo: 20, gesto: "cast_raise", cor: TINTA, som: "item.book.page_turn", tom: 0.8 });
ABILITIES.set(LIVRO_ID, {
  id: LIVRO_ID,
  name: "Livro Faminto",
  desc: "Um grimório sai voando e mordendo. Quanto mais morde, mais páginas cortantes solta quando se fecha. Trave a mira para escolher a primeira vítima. Lance de novo, sem gastar mana, para fechá-lo na hora.",
  mp: 35,
  cd: LIVRO.recarga,
  cast: lanca,
});
// fechar não custa mana e sai depressa
ajustes.push((p, id, a) => {
  if (id !== LIVRO_ID || !livros.has(p.id)) return;
  a.mana = 0;
  a.tempo *= 0.35;
});
aoPerderDono(encerraLivro);

export const livroTeste = { livros };
