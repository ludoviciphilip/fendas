/**
 * Efeitos de encantamento em malha desenhada (efeitos `enc_` de scripts/gen_vfx.py). Só visual: nada aqui muda dano.
 *   1. lâmina: uma aura fina que acompanha a arma;
 *   2. corte: a meia-lua ganha o material do encantamento (chamado por cortaOAr);
 *   3. impacto: um desenho no inimigo atingido.
 * Com mais de um encantamento, o primeiro da lista manda (aura e corte); o segundo só aparece no impacto.
 * Armas especiais (ASSINATURA) mantêm o efeito próprio e recebem só o impacto.
 */
import { EnchantmentType, Entity, EntityDamageCause, EquipmentSlot, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { health, log, msg, norm } from "../core/util";
import { Vfx, vfx } from "../core/vfx";
import { lastAct } from "./anim";
import { ASSINATURA } from "./assinatura";
import { getRT } from "./state";

export type Estilo = "fogo" | "sagrado" | "arcano" | "veneno" | "gelo" | "raio" | "agua" | "sombra" | "vento" | "sorte";
/** encantamento, estilo, nível máximo; a ordem é a prioridade */
const ENCH: [string, Estilo, number][] = [
  ["fire_aspect", "fogo", 2],
  ["flame", "fogo", 1],
  ["channeling", "raio", 1],
  ["smite", "sagrado", 5],
  ["bane_of_arthropods", "veneno", 5],
  ["sharpness", "arcano", 5],
  ["impaling", "gelo", 5],
  ["riptide", "agua", 3],
  ["density", "sombra", 5],
  ["breach", "sombra", 4],
  ["wind_burst", "vento", 3],
  ["knockback", "vento", 2],
  ["punch", "vento", 2],
  ["looting", "sorte", 3],
  ["loyalty", "agua", 3],
];
export interface Encanto {
  estilo: Estilo;
  nivel: number;
  /** 0 no nível I, 1 no máximo */
  forca: number;
}
export function encantosDe(item: ItemStack | undefined): Encanto[] {
  const out: Encanto[] = [];
  if (!item) return out;
  try {
    const lore = item.getLore().join(" ").toLowerCase();
    if (lore.includes("fendas:lamina") || lore.includes("tempestade")) out.push({ estilo: "raio", nivel: 3, forca: 1 });
    const lista = item.getComponent("minecraft:enchantable")?.getEnchantments() ?? [];
    for (const [id, estilo, max] of ENCH) {
      const e = lista.find((x) => x.type.id.replace(/^minecraft:/, "") === id);
      if (!e || out.some((o) => o.estilo === estilo)) continue;
      out.push({ estilo, nivel: e.level, forca: max > 1 ? Math.max(0, Math.min(1, (e.level - 1) / (max - 1))) : 1 });
    }
  } catch {}
  return out;
}

/** a sim desliga para comparar o dano com e sem o visual */
export const visual = { ligado: true };

/** os nomes só entram em VFX_DURA quando o build roda o gen_vfx.py */
const enc = (nome: string) => `enc_${nome}` as Vfx;
const cheio = (e: Encanto) => e.forca >= 0.75;
const naMao = (p: Player) => {
  try {
    return p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
  } catch {
    return undefined;
  }
};
const invisivel = (p: Player) => {
  try {
    return String(p.getGameMode()).toLowerCase() === "spectator" || !!p.getEffect("invisibility");
  } catch {
    return false;
  }
};

// ---------------- 2. corte ----------------
/** o corte encantado da arma na mão; nada para armas especiais (o efeito delas fica) */
export function corteDe(p: Player): { qual: Vfx; estocada: Vfx; tam: (grande: boolean) => number } | undefined {
  if (!visual.ligado) return undefined;
  const item = naMao(p);
  if (!item || ASSINATURA[item.typeId]) return undefined;
  const e = encantosDe(item)[0];
  if (!e) return undefined;
  // pequeno de propósito: em primeira pessoa o corte não pode encher a tela
  return { qual: enc(`corte_${e.estilo}`), estocada: enc(`aura${cheio(e) ? "m" : ""}_${e.estilo}`), tam: (grande) => (grande ? 0.82 : 0.6) * (0.85 + 0.25 * e.forca) };
}

// ---------------- 1. aura ----------------
interface Aura {
  e: Entity;
  nasceu: number;
  qual: Vfx;
}
const auras = new Map<string, Aura>();
/**
 * Mantém a aura `chave` esticada de `de` até `ate` (a mais baixa vira a base: chama sempre sobe).
 * Chamada a cada 2 ticks; quando para de ser chamada, a entidade acaba sozinha em até 0,6 s.
 */
export function auraNaArma(p: Player, chave: string, encanto: Encanto, de: Vector3, ate: Vector3, tam?: number) {
  if (!visual.ligado || invisivel(p)) return;
  const [a, b] = de.y <= ate.y ? [de, ate] : [ate, de];
  const d = { x: b.x - a.x, y: b.y - a.y, z: b.z - a.z };
  const chao = Math.hypot(d.x, d.z);
  const comp = Math.hypot(chao, d.y);
  const vista = p.getViewDirection();
  const dir = chao > 0.05 ? d : { x: vista.x, y: 0, z: vista.z };
  const qual = enc(`aura${cheio(encanto) ? "m" : ""}_${encanto.estilo}`);
  const t = system.currentTick;
  const id = `${p.id}:${chave}`;
  let au = auras.get(id);
  try {
    if (!au || !au.e.isValid || au.qual !== qual || t - au.nasceu >= 11) {
      if (au && au.qual !== qual && au.e.isValid) au.e.remove();
      const e = vfx(p.dimension, qual, a, dir, { tam: tam ?? Math.max(0.3, Math.min(2.2, comp)) });
      if (!e) return;
      au = { e, nasceu: t, qual };
      auras.set(id, au);
    } else {
      au.e.teleport(a, { rotation: { x: 0, y: (Math.atan2(-dir.x, dir.z) * 180) / Math.PI } });
    }
    au.e.setProperty("fendas:inclina", Math.max(-90, Math.min(90, (-Math.atan2(d.y, chao) * 180) / Math.PI)));
  } catch {}
}
/** golpe em curso ou arma guardada: a aura sai na hora */
export function tiraAura(p: Player) {
  for (const chave of ["a", "b"]) {
    const id = `${p.id}:${chave}`;
    const au = auras.get(id);
    if (!au) continue;
    auras.delete(id);
    try {
      if (au.e.isValid) au.e.remove();
    } catch {}
  }
}

// ---------------- 3. impacto ----------------
/** malhas de impacto por golpe: o leve tem 1 (com o corte, 2); o grande tem 3 (com o corte, 4) */
const gasto = new Map<string, { golpe: number; t: number; usados: number }>();
const familia = (e: Entity, f: string) => {
  try {
    return e.matches({ families: [f] });
  } catch {
    return false;
  }
};
function medidas(alvo: Entity) {
  try {
    const b = alvo.getAABB();
    return { alto: b.extent.y * 2, meio: Math.max(b.extent.x, b.extent.z) };
  } catch {
    return { alto: 1.9, meio: 0.3 };
  }
}
function desenha(p: Player, alvo: Entity, e: Encanto) {
  const l = alvo.location;
  const { alto, meio } = medidas(alvo);
  let dir = { x: l.x - p.location.x, y: 0, z: l.z - p.location.z };
  dir = Math.hypot(dir.x, dir.z) > 0.05 ? norm(dir) : { x: 0, y: 0, z: 1 };
  const tam = Math.max(0.7, Math.min(1.6, alto / 1.9)) * (0.75 + 0.3 * e.forca);
  // um pouco para o lado de quem bate, para não nascer dentro do corpo
  const em = (h: number): Vector3 => ({ x: l.x - dir.x * meio * 0.6, y: l.y + h, z: l.z - dir.z * meio * 0.6 });
  const dim = alvo.dimension;
  const hit = enc(`hit${cheio(e) ? "m" : ""}_${e.estilo}`);
  if (e.estilo === "sagrado" && !familia(alvo, "undead")) return vfx(dim, enc("brilho"), em(alto * 0.65), dir, { tam });
  if (e.estilo === "veneno" && familia(alvo, "arthropod")) return vfx(dim, enc("patas"), em(alto * 0.55), dir, { tam: Math.max(0.8, meio * 1.6) * (0.8 + 0.3 * e.forca) });
  // os que nascem no chão
  if (e.estilo === "sagrado" || e.estilo === "gelo" || e.estilo === "sombra") return vfx(dim, hit, l, dir, { tam });
  return vfx(dim, hit, em(alto * 0.55), dir, { tam });
}
/** `item` é a arma que acertou (a da mão, ou o tridente que foi arremessado) */
export function impacto(p: Player, alvo: Entity, item: ItemStack | undefined, corpoACorpo = true) {
  if (!visual.ligado || !item || !alvo.isValid) return;
  const lista = encantosDe(item);
  if (!lista.length) return;
  const especial = !!ASSINATURA[item.typeId];
  const grande = corpoACorpo && /_(fin|heavy|charged)(_hit)?$/.test(lastAct.get(p.id) ?? "");
  const golpe = getRT(p).golpe;
  const t = system.currentTick;
  let g = gasto.get(p.id);
  if (!g || g.golpe !== golpe || t - g.t > 10) gasto.set(p.id, (g = { golpe, t, usados: 0 }));
  const teto = especial || !grande ? 1 : 3;
  let quais = especial ? [lista[0]] : grande ? lista.slice(0, 2) : [lista[1] ?? lista[0]];
  const sorte = lista.find((e) => e.estilo === "sorte");
  const morreu = (health(alvo)?.currentValue ?? 1) <= 0;
  // na morte o lampejo dourado toma o lugar do impacto da Pilhagem (no leve, o lugar do único impacto)
  if (sorte && morreu) quais = grande && !especial ? quais.filter((e) => e !== sorte).slice(0, 1) : [];
  for (const e of quais) {
    if (g.usados >= teto) return;
    g.usados++;
    desenha(p, alvo, e);
  }
  if (sorte && morreu && g.usados < teto) {
    g.usados++;
    const l = alvo.location;
    vfx(alvo.dimension, enc("morte"), { x: l.x, y: l.y + medidas(alvo).alto * 0.6, z: l.z }, p.getViewDirection(), { tam: 0.85 + 0.35 * sorte.forca });
  }
}

let ligado = false;
export function startEncantos() {
  if (ligado) return;
  ligado = true;
  const tridente = new Map<string, ItemStack>(); // o arremessado sai da mão: guarda qual era
  world.afterEvents.itemStartUse.subscribe((ev) => void (ev.itemStack?.typeId === "minecraft:trident" && tridente.set(ev.source.id, ev.itemStack)));
  world.afterEvents.entityHurt.subscribe((ev) => {
    const p = ev.damageSource.damagingEntity;
    const alvo = ev.hurtEntity;
    if (!(p instanceof Player) || alvo.typeId === "minecraft:player") return;
    try {
      const causa = ev.damageSource.cause;
      if (causa === EntityDamageCause.entityAttack) impacto(p, alvo, naMao(p));
      else if (causa === EntityDamageCause.projectile) {
        const tipo = ev.damageSource.damagingProjectile?.typeId;
        impacto(p, alvo, tipo === "minecraft:thrown_trident" ? tridente.get(p.id) : naMao(p), false);
      }
    } catch (e) {
      log("impacto encantado falhou", String(e));
    }
  });
  world.afterEvents.playerLeave.subscribe((ev) => {
    gasto.delete(ev.playerId);
    tridente.delete(ev.playerId);
    auras.delete(`${ev.playerId}:a`);
    auras.delete(`${ev.playerId}:b`);
  });
}

// ---------------- demonstração ----------------
/** uma espada de ferro por encantamento de espada no nível máximo, mais um tridente e uma maça */
export function mostraEncantos(p: Player) {
  const kit: [string, string, [string, number][]][] = [
    ["minecraft:iron_sword", "Aspecto Flamejante II", [["fire_aspect", 2]]],
    ["minecraft:iron_sword", "Julgamento V", [["smite", 5]]],
    ["minecraft:iron_sword", "Ruína dos Artrópodes V", [["bane_of_arthropods", 5]]],
    ["minecraft:iron_sword", "Afiação V", [["sharpness", 5]]],
    ["minecraft:iron_sword", "Repulsão II", [["knockback", 2]]],
    ["minecraft:iron_sword", "Pilhagem III", [["looting", 3]]],
    ["minecraft:trident", "Tridente: Canalização, Empalamento V, Lealdade III", [["channeling", 1], ["impaling", 5], ["loyalty", 3]]],
    ["minecraft:mace", "Maça: Densidade V, Explosão de Vento III", [["density", 5], ["wind_burst", 3]]],
  ];
  const mochila = p.getComponent("minecraft:inventory")?.container;
  let dados = 0;
  for (const [id, nome, lista] of kit) {
    try {
      const item = new ItemStack(id, 1);
      item.nameTag = nome;
      const en = item.getComponent("minecraft:enchantable");
      for (const [tipo, level] of lista) en?.addEnchantment({ type: new EnchantmentType(tipo), level });
      if (mochila && mochila.emptySlotsCount > 0) mochila.addItem(item);
      else p.dimension.spawnItem(item, p.location);
      dados++;
    } catch (e) {
      log("kit de encantos", nome, String(e));
    }
  }
  msg(p, `§dEncantos: ${dados} armas entregues. A aura da lâmina aparece na câmera de 3ª pessoa.`);
}
