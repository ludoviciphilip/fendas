/** Milagres e encantamentos de selo: Coluna de Aurora, Sudário, Hino, Sentença, Lamento e Último Canto. */
import { Entity, Player, Vector3, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { ABILITIES, Ability, afterSpell, eyeRay, overchargeMult, potencia, targetPoint } from "../classes/abilities";
import { hurtHooks } from "../combat/combat";
import { aimDir } from "../combat/lockon";
import { cura } from "../core/cura";
import { flash, lightNear } from "../core/light";
import { vfx, type Vfx } from "../core/vfx";
import { COL, RGBA, add, alive, dealDamage, enemiesNear, fx, isEnemy, living, log, msg, mul, norm, now, playersNear, sound, up } from "../core/util";
import { defineConjuracao, sustenta } from "./conjuracao";
import { aponta, move, segue, tira } from "./efeitos";
import { forte } from "./estados";
import { alcanca, projetil, pulso, toca } from "./formas";
import { freios } from "./freios";
import { registraSinal } from "./sinais";
import { junto, porte, viajante } from "./vfx_segue";
import { dura, larga } from "./favores";

const def = (a: Ability) => ABILITIES.set(a.id, a);
const dano = (p: Player, id: string) => SKILLS[id].base * potencia() * overchargeMult(p).mult;
const AURORA: RGBA = [0.65, 1, 0.82, 0.95];
const VEU: RGBA = [0.28, 0.16, 0.42, 0.95];
const ESPECTRO: RGBA = [0.62, 0.95, 0.92, 0.9];
const FRENTE: Vector3 = { x: 0, y: 0, z: 1 };
const chao = (v: Vector3): Vector3 => norm({ x: v.x, y: 0, z: v.z || 1e-6 });
const seguro = (nome: string, f: () => void) => () => {
  try {
    f();
  } catch (e) {
    log(nome, String(e));
  }
};

// ======================= COLUNA DE AURORA =======================
export const COLUNA_RAIO = 1.6;
export const COLUNA_CURA = 0.02; // fração da vida máxima, por segundo
const COLUNA_NASCE = 8;
const colunas = new Map<string, { em: Vector3 }>();
export const colunaEm = (p: Player) => colunas.get(p.id)?.em;

defineConjuracao("coluna_aurora", { tempo: 20, gesto: "cast_raise", cor: AURORA, som: "beacon.activate", tom: 1.3, interrompe: true });
registraSinal("coluna_aurora", "luz");
def({
  id: "coluna_aurora",
  name: "Coluna de Aurora",
  desc: "Uma coluna de luz desce do céu onde você olha e segue o seu olhar enquanto houver mana. Fere os inimigos que toca e devolve um pouco da vida aos amigos dentro dela. Use de novo para encerrar.",
  mp: 20,
  cd: 80,
  cast: (p) => {
    const dim = p.dimension;
    const forca = dano(p, "coluna_aurora");
    const em = { ...targetPoint(p, 14) };
    const c = { em };
    const raio = larga(p, "coluna_aurora", COLUNA_RAIO);
    const feito = new Map<string, number>();
    let e: Entity | undefined;
    let t = 0;
    const ok = sustenta(p, "coluna_aurora", {
      nome: "Coluna de Aurora",
      mana: 9,
      cada: 2,
      gesto: "conj_feixe",
      golpeEncerra: true,
      recarga: 80,
      passo: (q) => {
        const alvo = targetPoint(q, 14);
        // a coluna desliza: saltar de um ponto a outro feriria sem passar por ninguém
        const dx = alvo.x - em.x,
          dy = alvo.y - em.y,
          dz = alvo.z - em.z;
        const d = Math.hypot(dx, dy, dz);
        const k = d > 0.45 ? 0.45 / d : 1;
        em.x += dx * k;
        em.y += dy * k;
        em.z += dz * k;
        t += 2;
        if (t < COLUNA_NASCE) return;
        if (!e?.isValid) e = vfx(dim, "mg_aurora", em, FRENTE);
        move(e, em);
        if (t % 10 === 0) lightNear(dim, up(em, 1.5), 14, 12);
        if (t % 40 === 0) sound(dim, "beacon.ambient", em, 0.9, 1.6);
        const dentro = (x: Entity) => Math.hypot(x.location.x - em.x, x.location.z - em.z) <= raio && x.location.y - em.y > -1.5 && x.location.y - em.y < 5;
        for (const alvo2 of enemiesNear(dim, em, 6)) {
          if (!dentro(alvo2) || now() < (feito.get(alvo2.id) ?? 0)) continue;
          feito.set(alvo2.id, now() + 12);
          toca(q, alvo2, { dominio: "luz", miudo: true, dano: forca }, em);
          // a luz cai do céu: sem isto o tranco do golpe joga o inimigo para longe de quem conjurou, fora da coluna
          system.run(() => alive(alvo2) && alvo2.clearVelocity());
        }
        for (const a of playersNear(dim, em, 6)) {
          if (!dentro(a) || !living(a) || now() < (feito.get(a.id) ?? 0)) continue;
          feito.set(a.id, now() + 20);
          const h = a.getComponent("minecraft:health");
          if (!h || h.currentValue >= h.effectiveMax) continue;
          cura(a, h.effectiveMax * COLUNA_CURA);
          fx(dim, "fendas:mote", up(a.location, 1), { color: AURORA, count: 3, speed: 0.5, size: 0.07 });
        }
      },
      aoTerminar: (q) => {
        colunas.delete(q.id);
        tira(e);
        if (!q.isValid || q.dimension.id !== dim.id) return;
        vfx(dim, "mg_aurora_fim", em, FRENTE);
        sound(dim, "beacon.deactivate", em, 0.8, 1.4);
      },
    });
    colunas.set(p.id, c);
    vfx(dim, "mg_aurora_nasce", em, FRENTE);
    sound(dim, "beacon.power", em, 1, 1.7);
    afterSpell(p);
    return ok;
  },
});

// ======================= SUDÁRIO DE SOMBRA =======================
export const SUDARIO_ALCANCE = 12;
const SUDARIO_VEL = 0.45;
const cegos = new Map<string, number>(); // inimigo → até quando não vê ninguém
const fracos = new Map<string, { ate: number; mult: number }>();
export const veladoAte = (e: Entity) => fracos.get(e.id)?.ate ?? 0;

function vela(p: Player, e: Entity, forca: number) {
  const grande = forte(e);
  toca(p, e, { dominio: "sombra", dano: forca });
  if (!alive(e) || !living(e)) return;
  const dura = grande ? 80 : 160;
  // o mais forte dos dois véus vale; a marca não passa de um alvo a outro
  fracos.set(e.id, { ate: now() + dura, mult: grande ? 0.85 : 0.7 });
  try {
    e.addEffect("weakness", dura, { amplifier: grande ? 0 : 1, showParticles: false });
    if (!grande) {
      cegos.set(e.id, now() + 60);
      e.addEffect("blindness", 80, { showParticles: false });
    }
  } catch (x) {
    log("sudário: efeito", String(x));
  }
  junto(e, "mg_sudario_cego", e.getHeadLocation().y - e.location.y + 0.55, { tam: porte(e), enquanto: () => living(e) });
}

defineConjuracao("sudario_sombra", { tempo: 20, gesto: "cast_forward", cor: VEU, som: "mob.phantom.swoop", tom: 0.5, interrompe: true });
registraSinal("sudario_sombra", "sombra");
def({
  id: "sudario_sombra",
  name: "Sudário de Sombra",
  desc: "Um véu rasgado avança pela sua frente e passa através dos inimigos. Os comuns ficam cegos por um momento e ferem com menos força; os maiores só perdem um pouco do vigor.",
  mp: 34,
  cd: 320,
  cast: (p) => {
    const dim = p.dimension;
    const forca = dano(p, "sudario_sombra");
    const dir = chao(aimDir(p));
    const de = add(p.location, mul(dir, 1.6));
    const passos = Math.ceil((larga(p, "sudario_sombra", SUDARIO_ALCANCE) - 1.6) / SUDARIO_VEL);
    const pegos = new Set<string>();
    let veu: Entity | undefined;
    let onde = de;
    const ok = pulso(
      p,
      passos,
      1,
      (t) => {
        const d = t * SUDARIO_VEL;
        onde = add(de, mul(dir, d));
        move(veu, onde);
        for (const e of enemiesNear(dim, onde, 4.5, p)) {
          if (pegos.has(e.id)) continue;
          const x = e.location.x - onde.x,
            z = e.location.z - onde.z;
          const frente = x * dir.x + z * dir.z;
          if (frente > 0.7 || frente < -1 || Math.abs(x * -dir.z + z * dir.x) > 3 || Math.abs(e.location.y - onde.y) > 2.5) continue;
          if (!alcanca(dim, up(p.location, 1.4), e)) continue;
          pegos.add(e.id);
          vela(p, e, forca);
        }
      },
      () => {
        tira(veu);
        vfx(dim, "mg_sudario_fim", onde, dir);
      }
    );
    if (!ok) return false;
    veu = vfx(dim, "mg_sudario", de, dir);
    sound(dim, "mob.phantom.swoop", p.location, 0.9, 0.45);
    sound(dim, "mob.vex.ambient", p.location, 0.6, 0.5);
    afterSpell(p);
    return true;
  },
});

// ======================= HINO DE GUERRA =======================
export const HINO_DURA = 400;
export const HINO_ALCANCE = 12;
export const HINO_MAX = 5;
export const HINO_BASE = 0.06;
export const HINO_PASSO = 0.05;
interface Coro {
  p: Player;
  ate: number;
  vozes: number;
  e?: Entity;
  solta?: () => void;
}
const hinos = new Map<string, Coro>();
export const hinoDe = (p: Player) => hinos.get(p.id);
export const hinoMult = (vozes: number) => 1 + HINO_BASE + HINO_PASSO * vozes;

/** os sinos sobre a cabeça: um, mais um por voz ganha */
function sinos(c: Coro) {
  c.solta?.();
  c.e = aponta(c.p.dimension, "mg_hino_coro", c.p.location, FRENTE, c.vozes + 1);
  c.solta = segue(c.e, () => (c.p.isValid ? c.p.location : undefined), Math.max(1, c.ate - now()));
}
function cala(id: string, mostra = true) {
  const c = hinos.get(id);
  if (!c) return;
  hinos.delete(id);
  c.solta?.();
  if (mostra && c.p.isValid) {
    vfx(c.p.dimension, "mg_hino_fim", c.p.location, FRENTE);
    msg(c.p, "§7O hino se calou.");
  }
}
function responde(c: Coro) {
  if (!c.p.isValid || hinos.get(c.p.id) !== c) return;
  const dim = c.p.dimension;
  sinos(c);
  vfx(dim, "mg_hino_sobe", c.p.location, FRENTE);
  sound(dim, "note.bell", c.p.location, 1, 0.7 + c.vozes * 0.15);
  const h = c.p.getComponent("minecraft:health");
  if (h) cura(c.p, h.effectiveMax * 0.03);
}

defineConjuracao("hino_guerra", { tempo: 36, gesto: "cast_raise", cor: COL.sagrado, som: "block.bell.hit", tom: 0.8, interrompe: true });
registraSinal("hino_guerra", "bencao");
def({
  id: "hino_guerra",
  name: "Hino de Guerra",
  desc: "Um canto toma você e os amigos por perto por 20 segundos: todos ferem um pouco mais. Cada inimigo que cai junto do grupo soma uma voz ao coro, até cinco, e o canto pesa mais.",
  mp: 45,
  cd: 900,
  cast: (p) => {
    const dim = p.dimension;
    for (const q of playersNear(dim, p.location, HINO_ALCANCE)) {
      if (!living(q)) continue;
      cala(q.id, false);
      const c: Coro = { p: q, ate: now() + dura(p, "hino_guerra", HINO_DURA), vozes: 0 };
      hinos.set(q.id, c);
      sinos(c);
      vfx(dim, "mg_hino_sobe", q.location, FRENTE);
      if (q.id !== p.id) msg(q, `§6${p.name} ergueu o Hino de Guerra.`);
    }
    vfx(dim, "mg_hino_canta", p.location, chao(p.getViewDirection()));
    flash(dim, up(p.location, 1), 14, 6);
    [0.6, 0.75, 0.9].forEach((tom, i) => system.runTimeout(() => sound(dim, "note.bell", p.location, 1, tom), i * 5));
    sound(dim, "block.bell.hit", p.location, 1, 0.6);
    afterSpell(p);
    return true;
  },
});

// ======================= SENTENÇA =======================
export const SENTENCA_DURA = 160;
export const SENTENCA_PARTE = 0.4;
export const SENTENCA_PARTE_FORTE = 0.2;
interface Pena {
  e: Entity;
  dono: Player;
  ate: number;
  soma: number;
  teto: number;
  parte: number;
  ultimo: number;
  marca?: Entity;
  solta?: () => void;
}
const penas = new Map<string, Pena>();
export const penaDe = (e: Entity) => penas.get(e.id);

function esqueceSentenca(id: string) {
  penas.get(id)?.solta?.();
  penas.delete(id);
}
export function condena(dono: Player, e: Entity, base: number) {
  if (!living(e) || e.typeId === "minecraft:player") return;
  // cada um mantém uma sentença; refazer não soma duas sobre o mesmo alvo
  for (const [id, x] of penas) if (x.dono.id === dono.id || id === e.id) esqueceSentenca(id);
  const grande = forte(e);
  const max = e.getComponent("minecraft:health")?.effectiveMax ?? 20;
  const s: Pena = { e, dono, ate: now() + SENTENCA_DURA, soma: 0, ultimo: 0, parte: grande ? SENTENCA_PARTE_FORTE : SENTENCA_PARTE, teto: grande ? Math.min(base * 1.5, max * 0.06) : base * 5 };
  penas.set(e.id, s);
  const alto = e.getHeadLocation().y - e.location.y + 0.75;
  s.marca = aponta(e.dimension, "mg_sent_marca", up(e.location, alto), FRENTE, 0);
  s.solta = segue(s.marca, () => (e.isValid && living(e) ? up(e.location, alto) : undefined), SENTENCA_DURA + 40);
  sound(e.dimension, "block.bell.hit", e.location, 0.9, 0.5);
}

function cumpre(s: Pena) {
  const { e } = s;
  s.solta?.();
  if (!alive(e) || !living(e) || s.soma <= 0) return void penas.delete(e.id);
  const dim = e.dimension;
  const alto = e.getHeadLocation().y - e.location.y;
  const lamina = vfx(dim, "mg_sent_cai", e.location, s.dono.isValid ? chao(s.dono.getViewDirection()) : FRENTE, { tam: porte(e) });
  segue(lamina, () => (e.isValid ? e.location : undefined), 16);
  sound(dim, "mob.vex.charge", e.location, 0.8, 0.5);
  let tentativas = 0;
  // o jogo engole um golpe logo depois de outro: a sentença espera a brecha
  const desce = () => {
    if (!alive(e) || !living(e)) return void penas.delete(e.id);
    if (now() - s.ultimo < 11 && ++tentativas < 4) return void system.runTimeout(desce, 6);
    if (!dealDamage(e, s.soma, s.dono.isValid ? s.dono : undefined, "override") && ++tentativas < 8) return void system.runTimeout(desce, 6);
    penas.delete(e.id);
    fx(dim, "fendas:burst", up(e.location, alto * 0.6), { color: COL.sagrado, count: 16, speed: 4, size: 0.09 });
    sound(dim, "random.anvil_land", e.location, 0.7, 0.5);
    flash(dim, up(e.location, 1), 15, 4);
  };
  system.runTimeout(desce, 7);
}

defineConjuracao("sentenca", { tempo: 20, gesto: "cast_forward", cor: COL.sagrado, som: "block.bell.hit", tom: 0.5, interrompe: true });
registraSinal("sentenca", "maldicao");
def({
  id: "sentenca",
  name: "Sentença",
  desc: "Uma lâmina suspensa passa a pesar sobre o inimigo por 8 segundos. Parte de todo dano que ele sofrer fica guardada ali e cai de uma só vez no fim. Nos grandes, pesa bem menos.",
  mp: 30,
  cd: 320,
  cast: (p) => {
    const longe = larga(p, "sentenca", 18);
    if (!eyeRay(p, longe)) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    const dim = p.dimension;
    const base = dano(p, "sentenca");
    let voo: ((q: Vector3) => void) | undefined;
    const ok = projetil(p, { dominio: "sombra", dano: 0, aoTocar: (e) => condena(p, e, base) }, {
      vel: 1.4,
      vida: Math.round(larga(p, "sentenca", 16)),
      raio: 0.8,
      rastro: (q, dir) => {
        (voo ??= viajante(dim, "mg_sent_voa", q, dir))(q);
        fx(dim, "fendas:mote", q, { color: COL.sagrado, count: 1, speed: 0.2, size: 0.06 });
      },
    });
    if (!ok) return false;
    afterSpell(p);
    return true;
  },
});

// ======================= LAMENTO =======================
export const LAMENTO_RAIO = 7;
const LAMENTO_VEL = 0.6;
export const LAMENTO_POSTURA_FORTE = 30;

defineConjuracao("lamento", { tempo: 20, gesto: "roar", cor: ESPECTRO, som: "mob.ghast.moan", tom: 1.4, interrompe: true });
registraSinal("lamento", "necromancia");
def({
  id: "lamento",
  name: "Lamento",
  desc: "Uma alma chora através de você. A onda do pranto fere de leve e quebra a postura dos inimigos próximos, que cambaleiam. Os grandes apenas vacilam um pouco.",
  mp: 36,
  cd: 260,
  cast: (p) => {
    const dim = p.dimension;
    const forca = dano(p, "lamento");
    const c = { ...p.location };
    const pegos = new Set<string>();
    const alcance = larga(p, "lamento", LAMENTO_RAIO);
    const ok = pulso(p, Math.ceil(alcance / LAMENTO_VEL) + 1, 1, (t) => {
      const r = Math.min(alcance, (t + 1) * LAMENTO_VEL);
      for (const e of enemiesNear(dim, c, r + 0.4, p)) {
        if (pegos.has(e.id) || !alcanca(dim, up(c, 1.4), e)) continue;
        pegos.add(e.id);
        // a postura dos comuns vai de 30 a mais de 200: o pranto pesa o que cada um aguenta
        const toda = Number(e.getDynamicProperty("fendas:postmax") ?? 100);
        toca(p, e, { dominio: "sombra", dano: forca, postura: forte(e) ? LAMENTO_POSTURA_FORTE : toda }, c);
        if (alive(e)) vfx(dim, "mg_lamento_quebra", up(e.location, e.getHeadLocation().y - e.location.y + 0.2), FRENTE, { tam: porte(e) });
      }
    });
    if (!ok) return false;
    // a alma sobe atrás de quem canta: à frente dos olhos ela taparia a luta
    const v = chao(p.getViewDirection());
    vfx(dim, "mg_lamento", add(c, mul(v, -0.8)), v);
    vfx(dim, "mg_lamento_onda", c, v);
    sound(dim, "mob.ghast.scream", p.location, 0.6, 1.5);
    sound(dim, "mob.allay.hurt", p.location, 1, 0.5);
    afterSpell(p);
    return true;
  },
});

// ======================= ÚLTIMO CANTO =======================
// A API estável não ergue quem morreu (e os itens já caíram): a suprema é um milagre de área.
export const CANTO_RAIO = 14;
export const CANTO_ALVOS = 12;
export const CANTO_CURA = 0.35;
const CANTO_ESPERA = 20;
const CANTO_ENTRE = 3;
const CANTO_QUEDA = 7;

defineConjuracao("ultimo_canto", { tempo: 60, gesto: "cast_raise", cor: [1, 0.93, 0.78, 1], som: "beacon.activate", tom: 0.6, interrompe: true });
registraSinal("ultimo_canto", "luz");
def({
  id: "ultimo_canto",
  name: "Último Canto",
  desc: "Um anjo de asa partida canta sobre você pela última vez. Uma pena de luz desce sobre cada inimigo ao redor, e os amigos recuperam mais de um terço da vida.",
  mp: 90,
  cd: 3600,
  cast: (p) => {
    const dim = p.dimension;
    const forca = dano(p, "ultimo_canto");
    const c = { ...p.location };
    const raio = larga(p, "ultimo_canto", CANTO_RAIO);
    const alvos = enemiesNear(dim, c, raio)
      .filter((e) => Math.abs(e.location.y - c.y) <= 6)
      .sort((a, b) => Math.hypot(a.location.x - c.x, a.location.z - c.z) - Math.hypot(b.location.x - c.x, b.location.z - c.z))
      .slice(0, CANTO_ALVOS);
    let prox = 0;
    const caindo: { e: Entity; quando: number }[] = [];
    const ok = pulso(p, CANTO_ESPERA + CANTO_ALVOS * CANTO_ENTRE + CANTO_QUEDA + 2, 1, (t) => {
      if (t >= CANTO_ESPERA && (t - CANTO_ESPERA) % CANTO_ENTRE === 0 && prox < alvos.length) {
        const e = alvos[prox++];
        if (alive(e) && living(e)) {
          const pena = vfx(dim, "mg_canto_pena", e.location, chao(p.getViewDirection()), { tam: porte(e) });
          segue(pena, () => (e.isValid ? e.location : undefined), 18);
          caindo.push({ e, quando: t + CANTO_QUEDA });
        }
      }
      for (const x of caindo) {
        if (x.quando !== t || !alive(x.e) || !living(x.e)) continue;
        toca(p, x.e, { dominio: "luz", dano: forca, postura: forte(x.e) ? 40 : 100 }, c);
        flash(dim, up(x.e.location, 1), 14, 4);
        sound(dim, "block.bell.hit", x.e.location, 0.6, 1.4);
      }
      if (t === CANTO_ESPERA)
        for (const a of playersNear(dim, c, raio)) {
          if (!living(a)) continue;
          const h = a.getComponent("minecraft:health");
          if (h) cura(a, h.effectiveMax * CANTO_CURA);
          junto(a, "mg_canto_graca");
          if (a.id !== p.id) msg(a, `§6O canto de ${p.name} alcançou você.`);
        }
    });
    if (!ok) return false;
    const v = chao(p.getViewDirection());
    vfx(dim, "mg_canto_anjo", add(up(c, 3.6), mul(v, -1.5)), v);
    flash(dim, up(c, 4), 15, 30);
    [0.5, 0.63, 0.75, 1].forEach((tom, i) => system.runTimeout(() => sound(dim, "note.chime", c, 1, tom), i * 7));
    sound(dim, "mob.allay.ambient", c, 1, 0.5);
    sound(dim, "block.bell.hit", c, 1, 0.45);
    afterSpell(p);
    return true;
  },
});

// ======================= GANCHOS =======================
const FORA = new Set(["override", "void", "selfDestruct"]);
function inicia() {
  // encadeia: outros domínios usam o mesmo freio
  const antes = freios.distraido;
  freios.distraido = (e) => !!antes?.(e) || (now() < (cegos.get(e.id) ?? 0) && !forte(e));

  hurtHooks.push((ev) => {
    if (FORA.has(ev.damageSource.cause as string)) return;
    const de = ev.damageSource.damagingEntity;
    if (!de) return;
    const alvo = ev.hurtEntity;
    if (alvo.typeId === "minecraft:player") {
      const f = fracos.get(de.id);
      if (f && now() < f.ate) ev.damage *= f.mult;
      return;
    }
    const c = de.typeId === "minecraft:player" ? hinos.get(de.id) : undefined;
    if (c && now() < c.ate) ev.damage *= hinoMult(c.vozes);
  });

  world.afterEvents.entityHurt.subscribe((ev) => {
    const s = penas.get(ev.hurtEntity.id);
    if (!s || (ev.damageSource.cause as string) === "override") return;
    s.ultimo = now();
    if (now() >= s.ate) return;
    s.soma = Math.min(s.teto, s.soma + ev.damage * s.parte);
    try {
      s.marca?.setProperty("fendas:longe", Math.ceil((s.soma / s.teto) * 5));
    } catch {} // a marca já saiu
  });

  world.afterEvents.entityDie.subscribe((ev) => {
    const m = ev.deadEntity;
    const id = m.id;
    esqueceSentenca(id);
    cegos.delete(id);
    fracos.delete(id);
    if (m.typeId === "minecraft:player") return cala(id, false);
    if (!hinos.size) return;
    try {
      if (!isEnemy(m)) return;
      const quem = ev.damageSource.damagingEntity?.id;
      for (const c of hinos.values()) {
        if (!c.p.isValid || c.vozes >= HINO_MAX || c.p.dimension.id !== m.dimension.id) continue;
        const d = Math.hypot(c.p.location.x - m.location.x, c.p.location.y - m.location.y, c.p.location.z - m.location.z);
        if (c.p.id !== quem && d > 16) continue;
        c.vozes++;
        responde(c);
      }
    } catch (e) {
      log("hino não contou a queda", String(e));
    }
  });

  system.runInterval(
    seguro("selos falharam", () => {
      const t = now();
      for (const [id, s] of [...penas]) {
        if (!alive(s.e)) esqueceSentenca(id);
        else if (t >= s.ate && s.ate) {
          s.ate = 0; // cumpre uma vez só
          cumpre(s);
        }
      }
      for (const [id, c] of hinos)
        if (!c.p.isValid) cala(id, false);
        else if (t >= c.ate) cala(id);
        else if (c.e && !c.e.isValid) sinos(c);
      for (const [id, ate] of cegos) if (t >= ate) cegos.delete(id);
      for (const [id, f] of fracos) if (t >= f.ate) fracos.delete(id);
    }),
    2
  );
  world.afterEvents.entityRemove.subscribe((ev) => {
    esqueceSentenca(ev.removedEntityId);
    cegos.delete(ev.removedEntityId);
    fracos.delete(ev.removedEntityId);
  });
  world.afterEvents.playerLeave.subscribe((ev) => cala(ev.playerId, false));
}
world.afterEvents.worldLoad.subscribe(() => system.run(seguro("selos não ligaram", inicia)));

export const selosTeste = { penas, hinos, cegos, fracos, colunas, cumpre };
