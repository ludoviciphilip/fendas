/** Feitiços de Transmutação (INT): endurecer a pele, trocar um material por outro e mudar o que a arma fere. */
import { Block, Entity, EntityDamageCause, ItemLockMode, ItemStack, Player, system, world } from "@minecraft/server";
import { CATALYSTS, mainhand, weaponKind } from "../build/scaling";
import { ABILITIES, Ability, afterSpell } from "../classes/abilities";
import { hurtHooks, tipoDaMao } from "../combat/combat";
import { type CameraMode, getCameraMode } from "../core/camera";
import { flash } from "../core/light";
import { vfx } from "../core/vfx";
import { RGBA, basisFromYaw, fx, living, log, msg, now, sound, up } from "../core/util";
import { TIPO_NOME, Tipo } from "../realm/afinidades";
import { defineConjuracao } from "./conjuracao";
import { aura, pulso } from "./formas";
import { junto } from "./vfx_segue";
import { acende, apaga } from "../core/camadas";
import { raioBloco } from "../core/raio";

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
        if (!empedrado(p.id) || t % 40 !== 0) return;
        fx(dim, "fendas:mote", up(c, 0.4), { color: PEDRA, count: 3, speed: 0.2, size: 0.09 });
      },
      fim: () => {
        pedras.delete(p.id);
        apaga(p, "pedrinhas");
        if (!p.isValid || !living(p)) return;
        vfx(p.dimension, "mg_pedra_quebra", p.location, p.getViewDirection());
        sound(p.dimension, "dig.stone", p.location, 0.9, 0.8);
      },
    });
    if (!ok) return false;
    pedras.set(p.id, now() + PEDRA_DURA);
    p.addEffect("slowness", PEDRA_DURA, { amplifier: 0, showParticles: false });
    junto(p, "mg_placas");
    acende(p, "pedrinhas", PEDRA_DURA, { enquanto: () => empedrado(p.id) });
    system.runTimeout(() => {
      if (!p.isValid) return;
      sound(p.dimension, "random.anvil_land", p.location, 0.25, 0.6);
    }, 6);
    afterSpell(p);
    return true;
  },
});

// ======================= TRANSMUTAR =======================
/**
 * Só material comum, e cada grupo é fechado: nada entra nem sai dele, e toda troca devolve MENOS unidades do que levou.
 * Nenhuma receita, fornalha ou cortador dentro de um grupo devolve mais unidades do que consome, e o que sai de um grupo
 * não volta (tora vira tábua, tábua não vira tora): nenhum ciclo aumenta o que se tem (sim_transmuta confere).
 * Ficaram de fora minérios e metais (compram coisas e cumprem missões), cristais, cascalho (vira sílex, que aldeão compra),
 * argila (um bloco vira quatro bolas), terra grossa (a bancada dobra a terra usada nela) e enraizada (a enxada tira raízes).
 */
const CORES = ["white", "light_gray", "gray", "black", "brown", "red", "orange", "yellow", "lime", "green", "cyan", "light_blue", "blue", "purple", "magenta", "pink"];
const MADEIRAS = ["oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak"];
export const MATERIAIS: { nome: string; itens: string[] }[] = [
  { nome: "madeira em tora", itens: MADEIRAS.map((m) => `${m}_log`) },
  { nome: "tábuas", itens: [...MADEIRAS, "bamboo", "crimson", "warped"].map((m) => `${m}_planks`) },
  { nome: "pedra bruta", itens: ["cobblestone", "cobbled_deepslate", "andesite", "diorite", "granite", "tuff"] },
  { nome: "pedra lisa", itens: ["stone", "smooth_stone", "deepslate", "polished_andesite", "polished_diorite", "polished_granite", "polished_deepslate", "polished_tuff", "stone_bricks", "deepslate_bricks", "tuff_bricks"] },
  { nome: "arenito", itens: ["sandstone", "red_sandstone", "smooth_sandstone", "smooth_red_sandstone"] },
  { nome: "areia", itens: ["sand", "red_sand"] },
  { nome: "terra", itens: ["dirt", "mud"] },
  { nome: "terracota", itens: ["hardened_clay", ...CORES.map((c) => `${c}_terracotta`)] },
  { nome: "lã", itens: CORES.map((c) => `${c}_wool`) },
].map((g) => ({ nome: g.nome, itens: g.itens.map((i) => "minecraft:" + i) }));
export const GRUPOS: string[][] = MATERIAIS.map((g) => g.itens);
export const POR_VEZ = 16;
/** quanto sai de `n` unidades: sempre menos do que entrou */
export const rende = (n: number) => Math.floor((n * 3) / 4);
/** pilha com nome, anotação ou trava pode ser algo de alguém: não se desfaz */
const comum = (i: ItemStack) => !i.nameTag && !i.getLore().length && !i.getDynamicPropertyIds().length && i.lockMode === ItemLockMode.none && !i.keepOnDeath && !i.getCanDestroy().length && !i.getCanPlaceOn().length;
export const ALCANCE_MODELO = 8;
/** onde o centro da tela passa em relação aos olhos nas câmeras próprias (scripts/gen_cameras.py): lado e altura */
const TELA: Partial<Record<CameraMode, [number, number]>> = { acao: [0.8, 1.25] };
const AVISO_OLHAR = "§7Olhe para um bloco de madeira, pedra, arenito, areia, terra, terracota ou lã.";

/** o bloco que a pessoa está olhando que se deixa copiar; a neve em cima dele não conta */
export function modeloOlhado(p: Player): string | undefined {
  const de = (b: Block | undefined) => {
    for (let i = 0; b && b.typeId === "minecraft:snow_layer" && i < 3; i++) b = b.below();
    return b && GRUPOS.some((g) => g.includes(b!.typeId)) ? b.typeId : undefined;
  };
  try {
    const olhos = de(raioBloco(p.dimension, p.getHeadLocation(), p.getViewDirection(), ALCANCE_MODELO, { includePassableBlocks: false })?.block);
    const tela = TELA[getCameraMode(p)];
    if (olhos || !tela) return olhos;
    // na câmera de 3ª pessoa o centro da tela passa acima e ao lado dos olhos
    const { right } = basisFromYaw(p.getRotation().y);
    const h = p.getHeadLocation();
    const o = { x: h.x + right.x * tela[0], y: h.y + tela[1], z: h.z + right.z * tela[0] };
    return de(raioBloco(p.dimension, o, p.getViewDirection(), ALCANCE_MODELO + 4, { includePassableBlocks: false })?.block);
  } catch {
    return undefined;
  }
}

/** a primeira pilha comum do mesmo grupo e de outro material (a barra vem primeiro) vira o material do bloco olhado */
export function transmuta(p: Player): boolean {
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (!inv) return false;
  const modelo = modeloOlhado(p);
  if (!modelo) {
    msg(p, AVISO_OLHAR);
    return false;
  }
  const grupo = MATERIAIS.find((g) => g.itens.includes(modelo))!;
  let slot = -1;
  let pouco = false;
  for (let i = 0; i < inv.size && slot < 0; i++) {
    const it = inv.getItem(i);
    if (!it || it.typeId === modelo || !grupo.itens.includes(it.typeId) || !comum(it)) continue;
    if (rende(Math.min(it.amount, POR_VEZ)) < 1) pouco = true;
    else slot = i;
  }
  if (slot < 0) {
    msg(p, pouco ? "§7É pouco demais: a troca consumiria tudo." : `§7Falta na mochila outra pilha comum de ${grupo.nome}, diferente desse bloco.`);
    return false;
  }
  const antes = inv.getItem(slot)!;
  const gasta = Math.min(antes.amount, POR_VEZ);
  const novo = new ItemStack(modelo, rende(gasta));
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
  desc: "Olhe para um bloco: até 16 peças parecidas da sua mochila viram aquele material, e um quarto se perde. Vale para toras, tábuas, pedras, arenitos, areias, terras, terracotas e lãs.",
  mp: 14,
  cd: 40,
  cast: (p) => {
    if (!transmuta(p)) return false;
    const dim = p.dimension;
    const { fwd, right } = basisFromYaw(p.getRotation().y);
    const q = { x: p.location.x + fwd.x * 0.8 + right.x * 0.4, y: p.location.y + 1.1, z: p.location.z + fwd.z * 0.8 + right.z * 0.4 };
    vfx(dim, "mg_troca", q, fwd);
    system.runTimeout(() => {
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
    const estilo = tipo === "tempestade" ? "raio" : (tipo as "fogo" | "gelo");
    // o desenho na arma é a camada do jogador (combat/weaponfx.ts, via tipoDaMao); aqui só o prazo
    const solta = pulso(
      p,
      MUDADA_DURA,
      2,
      () => {},
      () => {
        armas.delete(p.id);
        if (p.isValid && living(p)) msg(p, "§7A arma volta ao que era.");
      }
    );
    if (!solta) return false;
    ultimo.set(p.id, i);
    armas.set(p.id, { tipo, slot: p.selectedSlotIndex, arma: item.typeId, ate: now() + MUDADA_DURA, solta });
    const q = up(p.location, 1.2);
    const { fwd, right } = basisFromYaw(p.getRotation().y);
    // na altura da mão e à frente, de lado: o elemento sobe pela arma sem cruzar a mira
    vfx(dim, `mg_forja_${estilo === "raio" ? "tempestade" : estilo}`, { x: p.location.x + fwd.x * 0.8 + right.x * 0.55, y: p.location.y + 0.55, z: p.location.z + fwd.z * 0.8 + right.z * 0.55 }, fwd);
    system.runTimeout(() => {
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
