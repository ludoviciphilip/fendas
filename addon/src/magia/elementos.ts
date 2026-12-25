/** Feitiços de Fogo, Água, Gelo e Raio (cajado, Intelecto), montados sobre formas, estados e conjuração. */
import { Block, BlockPermutation, Player, Vector3, system } from "@minecraft/server";
import { SKILLS } from "../build/memory";
import { ABILITIES, Ability, afterSpell, eyeRay, overchargeMult, potencia, targetPoint } from "../classes/abilities";
import { playAct as anim } from "../combat/anim";
import { aimDir } from "../combat/lockon";
import { flash, lightAt } from "../core/light";
import { COL, RGBA, add, enemiesNear, fx, living, msg, mul, norm, playersNear, sound, sub, up } from "../core/util";
import { vfx } from "../core/vfx";
import { defineConjuracao, sustenta } from "./conjuracao";
import { aplica, retira, tem } from "./estados";
import { DOMINIOS, alcanca, area, aura, cone, muralha, projetil, reserva, toca } from "./formas";
import { mudaBloco, temporario } from "./temporarios";

const def = (a: Ability) => ABILITIES.set(a.id, a);
const AGUA = DOMINIOS.agua.cor;
const forca = (p: Player, id: string) => SKILLS[id].base * potencia() * overchargeMult(p).mult;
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
  desc: "Um sopro de fogo curto e largo que incendeia todos à frente. Causa 9 de dano, mais com um cajado melhor.",
  mp: 22,
  cd: 60,
  cast: (p) => {
    const dim = p.dimension;
    const ok = cone(p, { dominio: "fogo", dano: forca(p, "labareda") }, {
      alcance: 5.5,
      abertura: 60,
      frente: (de, dir, dist) => {
        const lado = norm({ x: -dir.z, y: 0, z: dir.x });
        for (const k of [-1, 0, 1]) {
          const q = add(de, add(mul(dir, dist), mul(lado, k * dist * 0.4)));
          fx(dim, "fendas:flame", q, { color: [1, 0.5, 0.12, 0.8], size: 0.35, life: 0.35, speed: 0.6, radius: 0.3 });
        }
        fx(dim, "fendas:embers", add(de, mul(dir, dist)), { count: 3, radius: 0.6 });
        lightAt(dim, add(de, mul(dir, dist)), 13, 4);
      },
    });
    if (!ok) return false;
    sound(dim, "mob.blaze.shoot", p.location, 0.8, 1.1);
    afterSpell(p);
    return true;
  },
});

defineConjuracao("muralha_chamas", { tempo: 14, gesto: "slam", cor: COL.fogo, som: "item.firecharge.use", tom: 0.8 });
def({
  id: "muralha_chamas",
  name: "Muralha de Chamas",
  desc: "Ergue uma parede de fogo por 6 segundos. Quem a atravessa se queima: 5 de dano a cada segundo dentro dela.",
  mp: 35,
  cd: 360,
  cast: (p) => {
    const dim = p.dimension;
    const frente = plano(aimDir(p));
    const centro = add(p.location, mul(frente, 4));
    const ok = muralha(p, { dominio: "fogo", dano: forca(p, "muralha_chamas") }, {
      centro,
      frente,
      largura: 7,
      dura: 120,
      visual: (pontos, t) => {
        // línguas baixas e separadas: dá para ver quem está do outro lado
        for (let i = t % 4 === 0 ? 0 : 1; i < pontos.length; i += 2)
          fx(dim, "fendas:flame", up(pontos[i], 0.25), { color: [1, 0.45, 0.1, 0.75], size: 0.45, life: 0.45, speed: 1, radius: 0.35 });
        if (t % 10 === 0) for (const q of [pontos[0], pontos[pontos.length >> 1], pontos[pontos.length - 1]]) lightAt(dim, up(q, 1), 13, 12);
        if (t % 20 === 0) sound(dim, "block.campfire.crackle", pontos[pontos.length >> 1], 1, 0.9);
      },
    });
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
  desc: "Deixa uma brasa onde você olha por 20 segundos: ela ilumina, derrete neve e gelo em volta e queima quem encostar.",
  mp: 15,
  cd: 200,
  cast: (p) => {
    const dim = p.dimension;
    const c = targetPoint(p, 16);
    const ok = area(p, { dominio: "fogo", dano: forca(p, "brasa") }, {
      centro: c,
      raio: 1.4,
      aviso: 0,
      dura: BRASA_DURA,
      visual: (q, t) => {
        fx(dim, "fendas:flame", up(q, 0.5), { color: [1, 0.55, 0.15, 0.9], size: 0.3, life: 0.45, speed: 0.4, radius: 0.15 });
        if (t % 20 === 0) {
          fx(dim, "fendas:embers", up(q, 0.6), { count: 4, radius: 0.4 });
          lightAt(dim, up(q, 0.7), 15, 25);
        }
      },
    });
    if (!ok) return false;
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
  desc: "Um jato que molha e empurra. Quem está molhado conduz raio e congela com gelo. Causa 6 de dano.",
  mp: 18,
  cd: 50,
  cast: (p) => {
    const dim = p.dimension;
    const ok = projetil(p, { dominio: "agua", dano: forca(p, "jato_dagua"), empurra: 1.3 }, {
      vel: 1.5,
      vida: 12,
      raio: 0.8,
      atravessa: true,
      rastro: (q, dir) => {
        fx(dim, "fendas:streak", q, { color: AGUA, dir, radius: 1.5, size: 0.22, life: 0.2 });
        fx(dim, "fendas:mote", q, { color: [0.75, 0.9, 1, 0.8], count: 3, speed: 1, size: 0.09 });
      },
      fim: (q) => {
        fx(dim, "fendas:burst", q, { color: AGUA, count: 10, speed: 3, size: 0.09 });
        sound(dim, "random.splash", q, 0.4, 1.4);
      },
    });
    if (!ok) return false;
    sound(dim, "random.splash", p.location, 0.6, 1.7);
    afterSpell(p);
    return true;
  },
});

export const BOLHA_DURA = 200;
defineConjuracao("bolha", { tempo: 10, gesto: "cast_raise", cor: AGUA, som: "bubble.up", tom: 1 });
def({
  id: "bolha",
  name: "Bolha",
  desc: "Envolve você, ou o amigo na mira, numa bolha: por 10 segundos ela reduz o dano e apaga o fogo, e o fôlego debaixo d'água dura 30 segundos.",
  mp: 30,
  cd: 500,
  cast: (p) => {
    const dim = p.dimension;
    let quem: Player = p;
    for (const h of p.getEntitiesFromViewDirection({ maxDistance: 12 }))
      if (h.entity.typeId === "minecraft:player" && living(h.entity)) {
        quem = h.entity as Player;
        break;
      }
    const ok = aura(p, { dominio: "agua", dano: 0 }, {
      portador: quem,
      raio: 0,
      dura: BOLHA_DURA,
      cada: 10,
      visual: (c) => {
        for (let k = 0; k < 6; k++) {
          const a = (k / 6) * Math.PI * 2 + system.currentTick * 0.07;
          fx(dim, "fendas:mote", { x: c.x + Math.cos(a) * 0.9, y: c.y + 0.3 + (k % 3) * 0.7, z: c.z + Math.sin(a) * 0.9 }, { color: [0.6, 0.85, 1, 0.7], count: 1, speed: 0.1, size: 0.11 });
        }
      },
      aoPasso: (e) => retira(e, "chamas"),
    });
    if (!ok) return false;
    quem.addEffect("water_breathing", 600, { amplifier: 0, showParticles: false });
    quem.addEffect("resistance", BOLHA_DURA, { amplifier: 0, showParticles: false });
    aplica(quem, "bolha", p, BOLHA_DURA);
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
  desc: "Chama uma nuvem por 8 segundos sobre onde você olha: apaga o fogo e molha os inimigos. A conjuração é longa, e um golpe forte a desfaz.",
  mp: 40,
  cd: 600,
  cast: (p) => {
    const dim = p.dimension;
    const c = targetPoint(p, 22);
    const ok = area(p, { dominio: "agua", dano: 0 }, {
      centro: c,
      raio: 5,
      aviso: 10,
      dura: CHUVA_DURA,
      visual: (q, t) => {
        if (t % 10 === 0) fx(dim, "fendas:smoke", up(q, 8), { color: [0.55, 0.62, 0.75, 0.55], count: 8, radius: 4, size: 1.4, speed: 0.2 });
        for (let k = 0; k < 8; k++) {
          const a = Math.random() * Math.PI * 2;
          const r = Math.sqrt(Math.random()) * 5;
          fx(dim, "fendas:streak", { x: q.x + Math.cos(a) * r, y: q.y + 1 + Math.random() * 5, z: q.z + Math.sin(a) * r }, { color: [0.55, 0.75, 1, 0.55], dir: { x: 0, y: -1, z: 0 }, radius: 0.7, size: 0.03, life: 0.2 });
        }
        if (t % 40 === 0) sound(dim, "ambient.weather.rain", q, 1, 1);
      },
      aoPasso: (q) => {
        for (const a of playersNear(dim, q, 5)) retira(a, "chamas");
        apagaBlocos(p, q, 5);
      },
    });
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
  const l = p.location;
  const f = plano(p.getViewDirection());
  const ocupados = new Set<string>();
  for (const e of p.dimension.getEntities({ location: l, maxDistance: 7 })) ocupados.add(`${Math.floor(e.location.x)},${Math.floor(e.location.y)},${Math.floor(e.location.z)}`);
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
          if (mudaBloco(b, "minecraft:frosted_ice", TRILHA_DURA)) b.setPermutation(BlockPermutation.resolve("minecraft:frosted_ice"));
          break;
        }
        if (!b || b.typeId !== "minecraft:water" || b.permutation.getState("liquid_depth") !== 0) continue;
        const acima = b.above();
        if (!acima || acima.isLiquid || ocupados.has(`${x},${y},${z}`)) continue;
        if (mudaBloco(b, "minecraft:frosted_ice", TRILHA_DURA)) fx(p.dimension, "fendas:flakes", { x: x + 0.5, y: y + 1.1, z: z + 0.5 }, { color: COL.gelo, count: 1, size: 0.09, speed: 0.2 });
        break;
      }
    }
}
defineConjuracao("trilha_gelo", { tempo: 8, gesto: "cast_forward", cor: COL.gelo, som: "random.glass", tom: 1.6 });
def({
  id: "trilha_gelo",
  name: "Trilha de Gelo",
  desc: "Enquanto durar, a água congela sob os seus pés e à sua frente. Gasta mana o tempo todo; use de novo para encerrar.",
  mp: 10,
  cd: 40,
  cast: (p) => {
    sound(p.dimension, "mob.player.hurt_freeze", p.location, 0.6, 1.4);
    return sustenta(p, "trilha_gelo", {
      nome: "Trilha de Gelo",
      mana: TRILHA_MANA,
      passo: (q, t) => {
        congelaCaminho(q);
        if (t % 10 === 0) fx(q.dimension, "fendas:flakes", up(q.location, 0.2), { color: COL.gelo, count: 3, size: 0.1, speed: 0.4 });
      },
    });
  },
});

export const SALTOS_RAIO = 3;
function faisca(p: Player, de: Vector3, ate: Vector3, cor: RGBA) {
  const q = sub(ate, de);
  const l = Math.hypot(q.x, q.y, q.z) || 1;
  const dir = mul(q, 1 / l);
  let antes = de;
  for (let s = 1.2; ; s += 1.2) {
    const fim = s >= l;
    const agora = fim ? ate : add(add(de, mul(dir, s)), { x: (Math.random() - 0.5) * 0.5, y: (Math.random() - 0.5) * 0.5, z: (Math.random() - 0.5) * 0.5 });
    const seg = sub(agora, antes);
    const sl = Math.hypot(seg.x, seg.y, seg.z) || 1;
    fx(p.dimension, "fendas:streak", add(antes, mul(seg, 0.5)), { color: cor, dir: mul(seg, 1 / sl), radius: sl, size: 0.1, life: 0.22 });
    antes = agora;
    if (fim) break;
  }
  flash(p.dimension, ate, 13, 3);
}
defineConjuracao("raio_saltador", { tempo: 11, gesto: "cast_forward", cor: COL.raio, som: "mob.evocation_illager.prepare_attack", tom: 1.9 });
def({
  id: "raio_saltador",
  name: "Raio Saltador",
  desc: "Um raio que atinge o alvo e salta para até 3 inimigos próximos, indo mais longe atrás dos molhados. Causa 8 de dano; cada salto, um pouco menos.",
  mp: 30,
  cd: 80,
  cast: (p) => {
    const dim = p.dimension;
    const head = p.getHeadLocation();
    const alvo = eyeRay(p, 16);
    if (!alvo) {
      msg(p, "§7Nenhum alvo à vista.");
      return false;
    }
    const dano = forca(p, "raio_saltador");
    const lugar = reserva(p, 4 * (SALTOS_RAIO + 1));
    if (!lugar) return false;
    const pegos = new Set<string>([alvo.id]);
    faisca(p, add(head, mul(aimDir(p), 0.8)), up(alvo.location, 1), COL.raio);
    toca(p, alvo, { dominio: "raio", dano });
    let de = up(alvo.location, 1);
    const salta = (n: number) => {
      if (n > SALTOS_RAIO || !p.isValid) return lugar.solta();
      const perto = enemiesNear(dim, de, 8)
        .filter((e) => !pegos.has(e.id) && living(e) && alcanca(dim, de, e))
        .map((e) => ({ e, molhado: tem(e, "molhado"), d: Math.hypot(e.location.x - de.x, e.location.z - de.z) }))
        .filter((c) => c.molhado || c.d <= 5)
        .sort((a, b) => Number(b.molhado) - Number(a.molhado) || a.d - b.d)[0];
      if (!perto) return lugar.solta();
      const e = perto.e;
      pegos.add(e.id);
      faisca(p, de, up(e.location, 1), COL.raio);
      // o salto da magia só deixa o estado: a reação em cadeia já saiu no primeiro alvo
      toca(p, e, { dominio: "raio", dano: dano * 0.6, semReacao: true });
      de = up(e.location, 1);
      system.runTimeout(() => salta(n + 1), 3);
    };
    system.runTimeout(() => salta(1), 3);
    vfx(dim, "relampago", { ...alvo.location }, { x: 0, y: 0, z: 1 }, { tam: 0.6 });
    sound(dim, "ambient.weather.lightning.impact", p.location, 0.35, 1.5);
    afterSpell(p);
    return true;
  },
});
