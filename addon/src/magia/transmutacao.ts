/** Feitiços de Transmutação (INT): endurecer a pele, trocar um material por outro e mudar o que a arma fere. */
import { EntityDamageCause, ItemLockMode, ItemStack, Player, system, world } from "@minecraft/server";
import { CATALYSTS, mainhand, weaponKind } from "../build/scaling";
import { ABILITIES, Ability, afterSpell } from "../classes/abilities";
import { hurtHooks, tipoDaMao } from "../combat/combat";
import { flash } from "../core/light";
import { RGBA, basisFromYaw, fx, living, log, msg, now, sound, up } from "../core/util";
import { TIPO_NOME, Tipo } from "../realm/afinidades";
import { defineConjuracao } from "./conjuracao";
import { aura, pulso } from "./formas";

const def = (a: Ability) => ABILITIES.set(a.id, a);
const PEDRA: RGBA = [0.56, 0.54, 0.5, 1];
const MUSGO: RGBA = [0.42, 0.47, 0.36, 0.9];
const OCRE: RGBA = [0.85, 0.66, 0.3, 1];
const nada = { dominio: "luz" as const, dano: 0 };

// ======================= PELE DE PEDRA =======================
export const PEDRA_DURA = 160;
export const PEDRA_DANO = 0.65;
/** quanto do empurrão sobra */
export const PEDRA_EMPURRAO = 0.25;
const pedras = new Map<string, number>();
const empedrado = (id: string) => now() < (pedras.get(id) ?? 0);
const LETAIS = new Set<string>([EntityDamageCause.void, EntityDamageCause.override, EntityDamageCause.selfDestruct]);

defineConjuracao("pele_pedra", { tempo: 12, gesto: "slam", cor: PEDRA, som: "dig.stone", tom: 0.5 });
def({
  id: "pele_pedra",
  name: "Pele de Pedra",
  desc: "Por 8 segundos a sua pele vira pedra: os golpes doem bem menos e quase não empurram, mas você anda mais devagar.",
  mp: 22,
  cd: 400,
  cast: (p) => {
    const dim = p.dimension;
    const ok = aura(p, nada, {
      raio: 0,
      dura: PEDRA_DURA,
      cada: 8,
      visual: (c, t) => {
        if (!empedrado(p.id)) return;
        const a = t * 0.21;
        for (const k of [0, Math.PI]) fx(dim, "fendas:mote", { x: c.x + Math.cos(a + k) * 0.55, y: c.y + 0.5 + ((t / 8) % 4) * 0.3, z: c.z + Math.sin(a + k) * 0.55 }, { color: k ? MUSGO : PEDRA, count: 1, speed: 0.1, size: 0.11 });
      },
      fim: () => {
        pedras.delete(p.id);
        if (!p.isValid || !living(p)) return;
        fx(p.dimension, "fendas:shards", up(p.location, 1), { color: PEDRA, count: 16, speed: 2.5, radius: 0.5 });
        sound(p.dimension, "dig.stone", p.location, 0.9, 0.8);
      },
    });
    if (!ok) return false;
    pedras.set(p.id, now() + PEDRA_DURA);
    p.addEffect("slowness", PEDRA_DURA, { amplifier: 0, showParticles: false });
    fx(dim, "fendas:converge", up(p.location, 1), { color: PEDRA, radius: 1.5, life: 0.35, count: 40 });
    system.runTimeout(() => {
      if (!p.isValid) return;
      fx(p.dimension, "fendas:shards", up(p.location, 0.3), { color: PEDRA, count: 20, speed: 2, radius: 0.6 });
      fx(p.dimension, "fendas:burst", up(p.location, 1), { color: MUSGO, count: 14, speed: 1.5, size: 0.14 });
      sound(p.dimension, "random.anvil_land", p.location, 0.25, 0.6);
    }, 6);
    afterSpell(p);
    return true;
  },
});

// ======================= TRANSMUTAR =======================
/**
 * Só material comum, e cada grupo é fechado: nada entra nem sai dele, e toda troca devolve MENOS unidades do que levou.
 * Assim nenhuma sequência de trocas aumenta o que se tem. Ficaram de fora minérios e metais (compram coisas e cumprem
 * missões) e o cascalho (vira sílex, que aldeão compra).
 */
export const GRUPOS: string[][] = [
  ["oak_log", "spruce_log", "birch_log", "jungle_log", "acacia_log", "dark_oak_log", "mangrove_log", "cherry_log", "pale_oak_log"],
  ["cobblestone", "cobbled_deepslate", "andesite", "diorite", "granite", "tuff"],
  ["sand", "red_sand"],
].map((g) => g.map((i) => "minecraft:" + i));
export const POR_VEZ = 16;
/** quanto sai de `n` unidades: sempre menos do que entrou */
export const rende = (n: number) => Math.floor((n * 3) / 4);
const grupoDe = (id: string) => GRUPOS.find((g) => g.includes(id));
/** pilha com nome, anotação ou trava pode ser algo de alguém: não se desfaz */
const comum = (i: ItemStack) => !i.nameTag && !i.getLore().length && !i.getDynamicPropertyIds().length && i.lockMode === ItemLockMode.none && !i.keepOnDeath && !i.getCanDestroy().length && !i.getCanPlaceOn().length;
export const ALCANCE_MODELO = 8;

/** a pilha logo à direita na barra vira o material do bloco que se olha */
export function transmuta(p: Player): boolean {
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return false;
  const slot = (p.selectedSlotIndex + 1) % 9;
  const antes = inv.getItem(slot);
  const grupo = antes && grupoDe(antes.typeId);
  if (!antes || !grupo || !comum(antes)) {
    msg(p, "§7Ponha ao lado do cajado, à direita na barra, uma pilha de madeira em tora, pedra comum ou areia.");
    return false;
  }
  const modelo = p.getBlockFromViewDirection({ maxDistance: ALCANCE_MODELO })?.block.typeId;
  if (!modelo || modelo === antes.typeId || !grupo.includes(modelo)) {
    msg(p, "§7Olhe de perto para um bloco do material que você quer: só dá para trocar por outro do mesmo tipo.");
    return false;
  }
  const gasta = Math.min(antes.amount, POR_VEZ);
  const sai = rende(gasta);
  if (sai < 1) {
    msg(p, "§7É pouco demais: a troca consumiria tudo.");
    return false;
  }
  const novo = new ItemStack(modelo, sai);
  const resto = antes.clone();
  try {
    if (antes.amount > gasta) {
      resto.amount = antes.amount - gasta;
      inv.setItem(slot, resto);
      const sobra = inv.addItem(novo);
      if (sobra) p.dimension.spawnItem(sobra, p.location);
    } else inv.setItem(slot, novo);
  } catch (e) {
    log("transmutar falhou", antes.typeId, modelo, String(e));
    // devolve a pilha como estava; o que já tiver ido para outro espaço fica de brinde, nunca se perde
    inv.setItem(slot, antes);
    return false;
  }
  return true;
}

defineConjuracao("trocar_material", { tempo: 16, gesto: "channel", cor: OCRE, som: "block.enchanting_table.use", tom: 0.8 });
def({
  id: "trocar_material",
  name: "Transmutar",
  desc: "Ponha uma pilha à direita do cajado na barra e olhe para um bloco parecido: até 16 peças viram aquele material, e um quarto se perde. Vale para toras, pedras comuns e areias.",
  mp: 14,
  cd: 40,
  cast: (p) => {
    if (!transmuta(p)) return false;
    const dim = p.dimension;
    const { fwd, right } = basisFromYaw(p.getRotation().y);
    const q = { x: p.location.x + fwd.x * 0.8 + right.x * 0.4, y: p.location.y + 1.1, z: p.location.z + fwd.z * 0.8 + right.z * 0.4 };
    fx(dim, "fendas:converge", q, { color: OCRE, radius: 0.9, life: 0.3, count: 26 });
    fx(dim, "fendas:shards", q, { color: PEDRA, count: 8, speed: 1, radius: 0.2 });
    system.runTimeout(() => {
      fx(dim, "fendas:burst", q, { color: OCRE, count: 16, speed: 2.5, size: 0.08 });
      fx(dim, "fendas:twinkle", q, { color: [1, 0.95, 0.75, 1], count: 3, size: 0.3, life: 0.4 });
      sound(dim, "random.orb", q, 0.5, 0.6);
      flash(dim, q, 10, 4);
    }, 5);
    afterSpell(p);
    return true;
  },
});

// ======================= ARMA MUDADA =======================
export const MUDADA_DURA = 600;
const ELEMENTOS: Tipo[] = ["fogo", "gelo", "tempestade"];
const COR_EL: Partial<Record<Tipo, RGBA>> = { fogo: [1, 0.45, 0.15, 1], gelo: [0.6, 0.92, 1, 1], tempestade: [1, 0.95, 0.4, 1] };
/** a mudança vale para a arma daquele espaço; o item guardado não é tocado */
const armas = new Map<string, { tipo: Tipo; slot: number; arma: string; ate: number; solta: () => void }>();
/** último elemento de cada um: usar de novo passa para o próximo */
const ultimo = new Map<string, number>();

export function tipoMudado(p: Player): Tipo | undefined {
  const m = armas.get(p.id);
  if (!m || now() >= m.ate || p.selectedSlotIndex !== m.slot || mainhand(p)?.typeId !== m.arma) return undefined;
  return m.tipo;
}
tipoDaMao.f = tipoMudado;

defineConjuracao("arma_mudada", { tempo: 9, gesto: "cast_raise", cor: OCRE, som: "block.enchanting_table.use", tom: 1.4 });
def({
  id: "arma_mudada",
  name: "Arma Mudada",
  desc: "Com a arma na mão principal e o cajado na outra: por 30 segundos a arma fere com fogo. Usar de novo passa para gelo, depois tempestade. A arma em si não muda.",
  mp: 20,
  cd: 60,
  cast: (p) => {
    const item = mainhand(p);
    if (!item || weaponKind(item) === "fists" || CATALYSTS[item.typeId]) {
      msg(p, "§7Empunhe uma arma na mão principal e o cajado na outra.");
      return false;
    }
    const ativa = armas.get(p.id);
    const i = ((ultimo.get(p.id) ?? -1) + (ativa || !ultimo.has(p.id) ? 1 : 0)) % ELEMENTOS.length;
    const tipo = ELEMENTOS[i];
    const cor = COR_EL[tipo]!;
    const dim = p.dimension;
    ativa?.solta();
    armas.delete(p.id);
    const solta = pulso(
      p,
      MUDADA_DURA,
      4,
      () => {
        if (tipoMudado(p) !== tipo) return;
        const c = p.location;
        const { fwd, right } = basisFromYaw(p.getRotation().y);
        const q = { x: c.x + right.x * 0.4 + fwd.x * 0.45, y: c.y + 1.05 + Math.random() * 0.45, z: c.z + right.z * 0.4 + fwd.z * 0.45 };
        fx(dim, "fendas:mote", q, { color: cor, count: 1, speed: 0.3, size: 0.07 });
      },
      () => {
        armas.delete(p.id);
        if (p.isValid && living(p)) msg(p, "§7A arma volta ao que era.");
      }
    );
    if (!solta) return false;
    ultimo.set(p.id, i);
    armas.set(p.id, { tipo, slot: p.selectedSlotIndex, arma: item.typeId, ate: now() + MUDADA_DURA, solta });
    const q = up(p.location, 1.2);
    fx(dim, "fendas:converge", q, { color: cor, radius: 1.1, life: 0.3, count: 30 });
    system.runTimeout(() => {
      fx(dim, "fendas:burst", q, { color: cor, count: 20, speed: 3.5, size: 0.09 });
      fx(dim, "fendas:column", up(q, -0.6), { color: cor, radius: 0.35, count: 12, speed: 2.5 });
      sound(dim, "random.anvil_use", q, 0.35, 1.7);
      flash(dim, q, 12, 4);
    }, 5);
    p.onScreenDisplay.setActionBar(`§fA arma agora fere com ${TIPO_NOME[tipo]}§f.`);
    afterSpell(p);
    return true;
  },
});

function liga() {
  hurtHooks.push((ev) => {
    if (empedrado(ev.hurtEntity.id) && !LETAIS.has(ev.damageSource.cause)) ev.damage *= PEDRA_DANO;
  });
  // a API não mexe na resistência a empurrão: freia o que o golpe deu, logo em seguida
  world.afterEvents.entityHurt.subscribe((ev) => {
    const p = ev.hurtEntity as Player;
    if (!ev.damageSource.damagingEntity || !empedrado(p.id)) return;
    system.run(() => {
      if (!p.isValid || !living(p)) return;
      try {
        const v = p.getVelocity();
        p.applyKnockback({ x: v.x * PEDRA_EMPURRAO, z: v.z * PEDRA_EMPURRAO }, Math.min(0, v.y));
      } catch (e) {
        log("pele de pedra: não segurou o empurrão", String(e));
      }
    });
  });
  const esquece = (id: string) => {
    pedras.delete(id);
    armas.get(id)?.solta();
    armas.delete(id);
  };
  world.afterEvents.entityDie.subscribe((ev) => esquece(ev.deadEntity.id));
  world.beforeEvents.playerLeave.subscribe((ev) => {
    const id = ev.player.id;
    system.run(() => (esquece(id), ultimo.delete(id)));
  });
}
world.afterEvents.worldLoad.subscribe(() => system.run(liga));

export const transmutaTeste = { pedras, armas, ultimo };
