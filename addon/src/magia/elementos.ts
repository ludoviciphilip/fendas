/** Feitiços de Fogo, Água, Gelo e Raio (cajado, Intelecto), montados sobre formas, estados e conjuração. */
import { Block, BlockPermutation, Player, Vector3, system, world } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { ABILITIES, Ability, afterSpell, eyeRay, overchargeMult, potencia, rayReach, targetPoint } from "../classes/abilities";
import { playAct as anim } from "../combat/anim";
import { aimDir } from "../combat/lockon";
import { flash, lightAt } from "../core/light";
import { COL, add, dist, enemiesNear, fx, living, msg, mul, norm, now, playersNear, sound, up, naMira } from "../core/util";
import type { Entity } from "@minecraft/server";
import { aponta, liga, solto, tira } from "./efeitos";
import { BARREIRA_BOLHA, barreira } from "../core/camadas";
import { soltaSinal } from "./sinais";
import { defineConjuracao, sustenta } from "./conjuracao";
import { aoTrocarBarreira, quebrou, registraBarreira, trocaBarreira } from "./barreiras";
import { marcaRaio, queima } from "./segundo";
import { EL, baque, brasa } from "./elementais";
import { aplica, congela, retira, tem } from "./estados";
import { DOMINIOS, alcanca, area, cone, muralha, projetil, pulso, reserva, toca } from "./formas";
import { mudaBloco, temporario } from "./temporarios";
import { dura, larga } from "./favores";

const def = (a: Ability) => ABILITIES.set(a.id, a);
const AGUA = DOMINIOS.agua.cor;
const forca = (p: Player, id: string) => SKILLS[id].base * potencia() * overchargeMult(p).mult;
const escala = (e: Entity | undefined, t: number) => {
  try {
    e?.setProperty("fendas:tam", t);
  } catch {}
};
const plano = (v: Vector3) => norm({ x: v.x, y: 0, z: v.z });
const bloco = (p: Player, x: number, y: number, z: number): Block | undefined => {
  try {
    return p.dimension.getBlock({ x, y, z });
  } catch {
    return undefined; // fora do mundo carregado
  }
};

// ======================= FOGO =======================
defineConjuracao("labareda", { tempo: 7, gesto: "cast_forward", cor: COL.fogo, som: "mob.blaze.breathe", tom: 1.2 });
def({
  id: "labareda",
  name: "Cone de Labareda",
  desc: "Um sopro de fogo curto e largo. Quanto mais perto, mais forte: encostado, a chama sai branca, dobra o dano e joga o inimigo para trás. Causa 14 de dano e deixa brasa em quem pegar. Melhora com o cajado.",
  mp: 22,
  cd: 60,
  cast: (p) => {
    const dim = p.dimension;
    // a mesma origem e direção do cone do dano
    const head = p.getHeadLocation();
    const boca = { x: head.x, y: head.y - 0.4, z: head.z };
    const rumo = aimDir(p);
    const dano = forca(p, "labareda");
    const de = { ...p.location };
    const colado = (e: Entity) => dist(de, e.location) <= EL.labareda.perto;
    const aoTocar = (e: Entity) => {
      queima(p, e, dano * 0.11);
      if (!colado(e)) return;
      solto(dim, "el_branca", up(e.location, 0.5), 1);
      sound(dim, "random.explode", e.location, 0.5, 1.7);
      const d = plano({ x: e.location.x - de.x, y: 0, z: e.location.z - de.z });
      try {
        e.applyKnockback({ x: d.x * EL.labareda.empurra, z: d.z * EL.labareda.empurra }, 0.3);
      } catch {} // chefes não saem do lugar
    };
    const ok = cone(p, { dominio: "fogo", dano, mult: (e) => (colado(e) ? EL.labareda.mult : 1), aoTocar }, {
      alcance: larga(p, "labareda", 6.5),
      abertura: 60,
      frente: (de, dir, dist) => {
        fx(dim, "fendas:embers", add(de, mul(dir, dist)), { count: 2, radius: 0.6 });
        lightAt(dim, add(de, mul(dir, dist)), 13, 4);
      },
    });
    if (!ok) return false;
    escala(aponta(dim, "mg_labareda", boca, rumo), 1.25);
    sound(dim, "mob.blaze.shoot", p.location, 0.8, 1.1);
    afterSpell(p);
    return true;
  },
});

defineConjuracao("muralha_chamas", { tempo: 14, gesto: "slam", cor: COL.fogo, som: "item.firecharge.use", tom: 0.8 });
def({
  id: "muralha_chamas",
  name: "Muralha de Chamas",
  desc: "Ergue uma parede de fogo por 6 segundos. Ela não deixa passar: quem encosta se queima e é jogado de volta, com 7 de dano, e a brasa segue queimando. Chefes atravessam, mas se queimam.",
  mp: 35,
  cd: 360,
  cast: (p) => {
    const dim = p.dimension;
    const frente = plano(aimDir(p));
    const centro = add(p.location, mul(frente, 4));
    let cortina: Entity | undefined;
    const dano = forca(p, "muralha_chamas");
    const volta = (e: Entity) => {
      system.runTimeout(() => queima(p, e, dano * 0.25, 2), 12);
      // de volta para o lado de onde veio; uma língua de fogo mostra quem empurrou
      const lado = (e.location.x - centro.x) * frente.x + (e.location.z - centro.z) * frente.z >= 0 ? 1 : -1;
      solto(dim, "el_lambe", e.location, 1.2);
      sound(dim, "mob.blaze.shoot", e.location, 0.5, 1.4);
      try {
        e.applyKnockback({ x: frente.x * lado * EL.muralha.empurra, z: frente.z * lado * EL.muralha.empurra }, 0.3);
      } catch {} // chefes não saem do lugar
    };
    const ok = muralha(p, { dominio: "fogo", dano, aoTocar: volta }, {
      centro,
      frente,
      largura: larga(p, "muralha_chamas", 7),
      dura: 120,
      visual: (pontos, t) => {
        if (t % 10 === 0) for (const q of [pontos[0], pontos[pontos.length >> 1], pontos[pontos.length - 1]]) lightAt(dim, up(q, 1), 13, 12);
        if (t % 8 === 0) fx(dim, "fendas:embers", up(pontos[(t / 8) % pontos.length], 0.6), { count: 3, radius: 0.5 });
        if (t % 20 === 0) sound(dim, "block.campfire.crackle", pontos[pontos.length >> 1], 1, 0.9);
      },
      fim: () => tira(cortina),
    });
    if (ok) cortina = aponta(dim, "mg_muralha", centro, frente);
    if (!ok) return false;
    sound(dim, "mob.blaze.shoot", centro, 1, 0.7);
    afterSpell(p);
    return true;
  },
});

// ---------------- brasa: luz e degelo ----------------
export const BRASA_DURA = 400;
const FIRME = /(^minecraft:)(stone|cobblestone|dirt|grass_block|podzol|sand|sandstone|gravel|clay|deepslate|andesite|diorite|granite|ice|packed_ice|blue_ice|snow|water|flowing_water)$|planks$|_log$|bricks$/;
/** água solta escorreria e levaria tochas e pó: só derrete gelo cercado por coisa firme */
const contido = (b: Block) => [b.below(), b.north(), b.south(), b.east(), b.west()].every((v) => !!v && FIRME.test(v.typeId));
export function derrete(p: Player, c: Vector3, ticks: number): number {
  let n = 0;
  const [X, Y, Z] = [Math.floor(c.x), Math.floor(c.y), Math.floor(c.z)];
  for (let x = -3; x <= 3; x++)
    for (let z = -3; z <= 3; z++) {
      if (x * x + z * z > 10) continue;
      for (let y = -2; y <= 1; y++) {
        const b = bloco(p, X + x, Y + y, Z + z);
        if (!b) continue;
        if (b.typeId === "minecraft:snow_layer") n += mudaBloco(b, "minecraft:air", ticks) ? 1 : 0;
        else if ((b.typeId === "minecraft:ice" || b.typeId === "minecraft:frosted_ice") && contido(b)) n += mudaBloco(b, "minecraft:water", ticks) ? 1 : 0;
      }
    }
  return n;
}

defineConjuracao("brasa", { tempo: 8, gesto: "cast_forward", cor: COL.fogo, som: "item.firecharge.use", tom: 1.4 });
def({
  id: "brasa",
  name: "Brasa Viva",
  desc: "Uma brasa que gruda. Lançada num inimigo, fica presa nele; no chão, espera e pula no primeiro que passar. Cada golpe forte a alimenta e no terceiro ela estoura, ou estoura sozinha depois de um tempo. Água a apaga. No chão ela ilumina e derrete neve e gelo.",
  mp: 15,
  cd: 200,
  cast: (p) => {
    const dim = p.dimension;
    const c = targetPoint(p, 16);
    const ok = brasa(p, c, eyeRay(p, 16), { dano: forca(p, "brasa"), raio: larga(p, "brasa", EL.brasa.pulo), tocaia: BRASA_DURA });
    if (!ok) return false;
    soltaSinal(dim, up(c, 0.5), aimDir(p), "fogo", 1.6);
    derrete(p, c, BRASA_DURA);
    sound(dim, "item.firecharge.use", c, 1, 1.2);
    afterSpell(p);
    return true;
  },
});

// ======================= ÁGUA =======================
defineConjuracao("jato_dagua", { tempo: 7, gesto: "cast_forward", cor: AGUA, som: "bucket.fill_water", tom: 1.3 });
def({
  id: "jato_dagua",
  name: "Jato d'Água",
  desc: "Um jato que molha, apaga o fogo e empurra com força. Quem é jogado contra uma parede leva um segundo baque, mais forte que o primeiro. Molhado conduz raio e congela com gelo. Causa 8 de dano.",
  mp: 18,
  cd: 50,
  cast: (p) => {
    const dim = p.dimension;
    const dir = aimDir(p);
    const boca = add(p.getHeadLocation(), mul(dir, 0.9));
    let respingos = 0;
    const dano = forca(p, "jato_dagua");
    const ok = projetil(p, { dominio: "agua", dano, empurra: 1.3, aoTocar: (e) => baque(p, e, dano, boca) }, {
      vel: 1.5,
      vida: Math.round(larga(p, "jato_dagua", 12)),
      raio: 0.8,
      atravessa: true,
      rastro: (q, _, idade) => {
        if (idade % 2 === 0) fx(dim, "fendas:mote", q, { color: [0.75, 0.9, 1, 0.8], count: 2, speed: 1, size: 0.08 });
      },
      fim: (q) => {
        if (respingos++ < 2) solto(dim, "mg_jato_bate", q, 1.5);
        sound(dim, "random.splash", q, 0.4, 1.4);
      },
    });
    if (!ok) return false;
    aponta(dim, "mg_jato_agua", boca, dir, rayReach(p, boca, dir, 18));
    sound(dim, "random.splash", p.location, 0.6, 1.7);
    afterSpell(p);
    return true;
  },
});

export const BOLHA_DURA = 200;
interface Bolha {
  resto: number;
  ate: number;
  /** tira o desenho e o efeito; `estoura` = partiu-se */
  sai: (estoura: boolean) => void;
}
const bolhas = new Map<string, Bolha>();
export const bolhaDe = (p: Player) => bolhas.get(p.id);
registraBarreira("bolha", (p, dano) => {
  const b = bolhas.get(p.id);
  if (!b || b.resto <= 0 || now() >= b.ate) return dano;
  // engole o golpe inteiro, até o que passa do limite: o último é o que estoura
  b.resto -= dano;
  system.run(() => {
    if (b.resto <= 0 && bolhas.get(p.id) === b) {
      b.sai(true);
      quebrou(p);
    } else if (p.isValid) sound(p.dimension, "bubble.pop", p.location, 0.7, 1.4);
  });
  return 0;
});
aoTrocarBarreira("bolha", (p) => bolhas.get(p.id)?.sai(false));
// quem está dentro morreu, saiu ou mudou de dimensão: a bolha acaba
const larga_ = (id: string) => bolhas.get(id)?.sai(false);
world.afterEvents.entityDie.subscribe((ev) => larga_(ev.deadEntity.id));
world.afterEvents.playerDimensionChange.subscribe((ev) => larga_(ev.player.id));
world.afterEvents.playerLeave.subscribe((ev) => larga_(ev.playerId));

defineConjuracao("bolha", { gesto: "cast_raise", cor: AGUA, som: "bubble.up", tom: 1 });
def({
  id: "bolha",
  name: "Bolha",
  desc: "Envolve você, ou o amigo na mira, numa bolha por 10 segundos: ela engole os golpes por inteiro até estourar, apaga o fogo, e o fôlego debaixo d'água dura 30 segundos. O que ela segura não desfaz a magia de quem está dentro.",
  mp: 30,
  cd: 500,
  cast: (p) => {
    const dim = p.dimension;
    let quem: Player = p;
    for (const h of naMira(p, 12))
      if (h.entity.typeId === "minecraft:player" && living(h.entity)) {
        quem = h.entity as Player;
        break;
      }
    const tempo = dura(p, "bolha", BOLHA_DURA);
    const b: Bolha = { resto: forca(p, "bolha"), ate: now() + tempo, sai: () => {} };
    const acaba = (estoura: boolean) => {
      if (bolhas.get(quem.id) === b) bolhas.delete(quem.id);
      barreira(quem, "bolha", 0);
      if (!quem.isValid) return;
      retira(quem, "bolha");
      if (!estoura) return;
      solto(quem.dimension, "mg_bolha_estoura", quem.location, 1.3);
      sound(quem.dimension, "bubble.pop", quem.location, 1, 0.9);
    };
    const para = pulso(p, tempo, 10, () => (living(quem) ? void retira(quem, "chamas") : false), () => acaba(true));
    if (!para) return false;
    // bolha nova ou outra barreira: a anterior sai
    bolhas.get(quem.id)?.sai(false);
    trocaBarreira(quem, "bolha");
    b.sai = (estoura) => {
      para();
      acaba(estoura);
    };
    bolhas.set(quem.id, b);
    barreira(quem, "bolha", BARREIRA_BOLHA); // camada no próprio protegido: anda junto com o corpo
    quem.addEffect("water_breathing", 600, { amplifier: 0, showParticles: false });
    aplica(quem, "bolha", p, tempo);
    retira(quem, "chamas");
    if (quem.id !== p.id) msg(quem, `§b${p.name} envolveu você numa bolha.`);
    sound(dim, "bubble.upinside", quem.location, 1, 1);
    afterSpell(p);
    return true;
  },
});

export const CHUVA_DURA = 160;
/** fogo sobre netherrack, magma ou areia das almas é enfeite de construção: a chuva não mexe */
function apagaBlocos(p: Player, c: Vector3, r: number) {
  const [X, Y, Z] = [Math.floor(c.x), Math.floor(c.y), Math.floor(c.z)];
  for (let x = -r; x <= r; x++)
    for (let z = -r; z <= r; z++)
      for (let y = -2; y <= 2; y++) {
        const b = bloco(p, X + x, Y + y, Z + z);
        if (b?.typeId !== "minecraft:fire" || /netherrack|magma|soul|campfire/.test(b.below()?.typeId ?? "")) continue;
        b.setType("minecraft:air");
      }
}
defineConjuracao("chuva_mansa", { tempo: 22, gesto: "cast_raise", cor: AGUA, som: "ambient.weather.rain", tom: 1, interrompe: true });
def({
  id: "chuva_mansa",
  name: "Chuva Mansa",
  desc: "Chama uma nuvem por 8 segundos sobre onde você olha: apaga o fogo e molha os inimigos. A conjuração é longa, e levar um golpe a desfaz.",
  mp: 40,
  cd: 600,
  cast: (p) => {
    const dim = p.dimension;
    const c = targetPoint(p, 22);
    let nuvem: Entity | undefined;
    const ok = area(p, { dominio: "agua", dano: 0 }, {
      centro: c,
      raio: 5,
      aviso: 10,
      dura: dura(p, "chuva_mansa", CHUVA_DURA),
      visual: (q, t) => {
        for (let k = 0; k < 3; k++) {
          const a = Math.random() * Math.PI * 2;
          const r = Math.sqrt(Math.random()) * 5;
          fx(dim, "fendas:mote", { x: q.x + Math.cos(a) * r, y: q.y + 0.15, z: q.z + Math.sin(a) * r }, { color: [0.6, 0.8, 1, 0.8], count: 2, speed: 0.8, size: 0.07 });
        }
        if (t % 40 === 0) sound(dim, "ambient.weather.rain", q, 1, 1);
      },
      aoPasso: (q) => {
        for (const a of playersNear(dim, q, 5)) retira(a, "chamas");
        apagaBlocos(p, q, 5);
      },
      fim: () => tira(nuvem),
    });
    if (ok) nuvem = aponta(dim, "mg_chuva", c, { x: 0, y: 0, z: 1 });
    if (!ok) return false;
    afterSpell(p);
    return true;
  },
});

// ======================= GELO E RAIO =======================
export const TRILHA_DURA = 160; // quanto cada bloco de gelo fica
export const TRILHA_MANA = 4;
/** congela a superfície da água aos pés e à frente; nunca o bloco onde há alguém */
export function congelaCaminho(p: Player) {
  const fica = dura(p, "trilha_gelo", TRILHA_DURA);
  const l = p.location;
  const f = plano(p.getViewDirection());
  const ocupados = new Set<string>();
  for (const e of p.dimension.getEntities({ location: l, maxDistance: 7, excludeFamilies: ["fendas_vfx"] })) ocupados.add(`${Math.floor(e.location.x)},${Math.floor(e.location.y)},${Math.floor(e.location.z)}`);
  const vistos = new Set<string>();
  for (let s = 0; s <= 3; s++)
    for (const [dx, dz] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const x = Math.floor(l.x + f.x * s) + dx;
      const z = Math.floor(l.z + f.z * s) + dz;
      if (vistos.has(`${x},${z}`)) continue;
      vistos.add(`${x},${z}`);
      for (let y = Math.floor(l.y - 0.1); y >= Math.floor(l.y) - 2; y--) {
        const b = bloco(p, x, y, z);
        // gelo da própria trilha sob os pés: renova o prazo e a idade, ou derrete com a gente em cima
        if (b?.typeId === "minecraft:frosted_ice" && temporario(p.dimension, b.location)) {
          if (mudaBloco(b, "minecraft:frosted_ice", fica)) b.setPermutation(BlockPermutation.resolve("minecraft:frosted_ice"));
          break;
        }
        if (!b || b.typeId !== "minecraft:water" || b.permutation.getState("liquid_depth") !== 0) continue;
        const acima = b.above();
        if (!acima || acima.isLiquid || ocupados.has(`${x},${y},${z}`)) continue;
        if (mudaBloco(b, "minecraft:frosted_ice", fica)) fx(p.dimension, "fendas:flakes", { x: x + 0.5, y: y + 1.1, z: z + 0.5 }, { color: COL.gelo, count: 1, size: 0.09, speed: 0.2 });
        break;
      }
    }
}
defineConjuracao("trilha_gelo", { tempo: 8, gesto: "cast_forward", cor: COL.gelo, som: "random.glass", tom: 1.6 });
def({
  id: "trilha_gelo",
  name: "Trilha de Gelo",
  desc: "Enquanto durar, a água congela sob os seus pés e à sua frente, e o frio prende o inimigo molhado que chegar perto. Gasta mana o tempo todo; use de novo para encerrar.",
  mp: 10,
  cd: 40,
  cast: (p) => {
    sound(p.dimension, "mob.player.hurt_freeze", p.location, 0.6, 1.4);
    let ultimo = { ...p.location };
    let quando = 0;
    return sustenta(p, "trilha_gelo", {
      nome: "Trilha de Gelo",
      mana: TRILHA_MANA,
      golpeEncerra: false,
      passo: (q, t) => {
        congelaCaminho(q);
        if (t % 20 === 0)
          for (const e of enemiesNear(q.dimension, q.location, EL.trilha.raio, q)) if (living(e) && tem(e, "molhado")) congela(e, q);
        const l = q.location;
        const d = Math.hypot(l.x - ultimo.x, l.z - ultimo.z);
        if (d < 1.2 || t - quando < 6) return;
        // os cristais nascem onde a pessoa acabou de passar
        const atras = { x: l.x - ((l.x - ultimo.x) / d) * 1.1, y: l.y, z: l.z - ((l.z - ultimo.z) / d) * 1.1 };
        solto(q.dimension, "mg_cristais", atras);
        ultimo = { ...l };
        quando = t;
      },
    });
  },
});

export const SALTOS_RAIO = 3;
function faisca(p: Player, de: Vector3, ate: Vector3) {
  liga(p.dimension, "mg_raio_liga", de, ate);
  flash(p.dimension, ate, 13, 3);
}
defineConjuracao("raio_saltador", { tempo: 11, gesto: "cast_forward", cor: COL.raio, som: "mob.evocation_illager.prepare_attack", tom: 1.9 });
def({
  id: "raio_saltador",
  name: "Raio Saltador",
  desc: "Um raio que atinge o alvo e salta para até 3 inimigos próximos, indo mais longe atrás dos molhados. Causa 15 de dano, cada salto um pouco menos, e o primeiro alvo fica marcado para um segundo choque.",
  mp: 30,
  cd: 80,
  cast: (p) => {
    const dim = p.dimension;
    const head = p.getHeadLocation();
    const alvo = eyeRay(p, larga(p, "raio_saltador", 16));
    if (!alvo) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    const dano = forca(p, "raio_saltador");
    const lugar = reserva(p, 4 * (SALTOS_RAIO + 1));
    if (!lugar) return false;
    const pegos = new Set<string>([alvo.id]);
    faisca(p, add(head, add(mul(aimDir(p), 0.8), { x: 0, y: -0.35, z: 0 })), up(alvo.location, 1));
    toca(p, alvo, { dominio: "raio", dano });
    solto(dim, "relampago", alvo.location, 1.2);
    marcaRaio(p, alvo, dano * 0.4);
    let de = up(alvo.location, 1);
    const salta = (n: number) => {
      if (n > SALTOS_RAIO || !p.isValid) return lugar.solta();
      const perto = enemiesNear(dim, de, 8, p)
        .filter((e) => !pegos.has(e.id) && living(e) && alcanca(dim, de, e))
        .map((e) => ({ e, molhado: tem(e, "molhado"), d: Math.hypot(e.location.x - de.x, e.location.z - de.z) }))
        .filter((c) => c.molhado || c.d <= 5)
        .sort((a, b) => Number(b.molhado) - Number(a.molhado) || a.d - b.d)[0];
      if (!perto) return lugar.solta();
      const e = perto.e;
      pegos.add(e.id);
      faisca(p, de, up(e.location, 1));
      // o salto da magia só deixa o estado: a reação em cadeia já saiu no primeiro alvo
      toca(p, e, { dominio: "raio", dano: dano * 0.6, semReacao: true });
      de = up(e.location, 1);
      system.runTimeout(() => salta(n + 1), 3);
    };
    system.runTimeout(() => salta(1), 3);
    sound(dim, "ambient.weather.lightning.impact", p.location, 0.35, 1.5);
    afterSpell(p);
    return true;
  },
});
