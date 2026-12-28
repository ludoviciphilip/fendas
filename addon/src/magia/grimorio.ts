/**
 * Grimório (0.15.47): o item de todos, o livro 3D que abre no ar enquanto se lê (scripts/gen_grimorio.py) e as páginas
 * perdidas. A janela fica em ui/grimorio.ts. Teste: scriptevent fendas:simgrimorio.
 */
import { Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { PlayerData, getData, markDirty } from "../core/data";
import { isOverworld, log, msg, showTitle, sound } from "../core/util";
import { structureSites } from "../world/placement";
import { aoCombinar } from "./combinadas";
import { PAGINA, PAGINAS, Pagina } from "./grimorio_paginas";

export const GRIMORIO = "fendas:grimorio";
export const PAGINA_ITEM = "fendas:pagina_perdida";
export const LIVRO = "fendas:grimorio_livro";
const MARCA = "§0pg:";

export const dadosDe = (d: PlayerData) => (d.grimorio ??= {});

aoCombinar.push((p, nome) => {
  const g = dadosDe(getData(p));
  if (g.combos?.includes(nome)) return;
  (g.combos ??= []).push(nome);
  markDirty(p);
  msg(p, `§d${nome}§7 foi escrita no seu Grimório.`);
});

// ---------------------------------------------------------------- páginas
/** a única forma de criar uma página: o item cru não diz nada (nunca `new ItemStack` numa tabela de saque) */
export function makePage(id: string): ItemStack {
  const pg = PAGINA.get(id);
  if (!pg) throw new Error("página desconhecida: " + id);
  const it = new ItemStack(PAGINA_ITEM, 1);
  it.nameTag = `§fPágina perdida: §d${pg.titulo}`;
  it.setLore(["§7Use para guardar no seu Grimório.", MARCA + id]);
  return it;
}
export function paginaDoItem(it: ItemStack | undefined): Pagina | undefined {
  if (it?.typeId !== PAGINA_ITEM) return undefined;
  const t = it.getLore().find((l) => l.startsWith(MARCA));
  return t ? PAGINA.get(t.slice(MARCA.length)) : undefined;
}
export const achadas = (d: PlayerData): Pagina[] => PAGINAS.filter((q) => d.grimorio?.paginas?.includes(q.id));

/** usar a página na mão: entra no Grimório e o papel se desfaz; repetida fica na mão, para dar a um amigo */
export function usaPagina(p: Player): boolean {
  const inv = p.getComponent("minecraft:inventory")?.container;
  const slot = p.selectedSlotIndex;
  const it = inv?.getItem(slot);
  const pg = paginaDoItem(it);
  if (!pg) return false;
  const g = dadosDe(getData(p));
  if (g.paginas?.includes(pg.id)) {
    msg(p, "§7Essa página já está no seu Grimório. Dê a alguém que não a tenha.");
    return false;
  }
  (g.paginas ??= []).push(pg.id);
  markDirty(p);
  if (it!.amount > 1) {
    it!.amount--;
    inv!.setItem(slot, it);
  } else inv!.setItem(slot, undefined);
  showTitle(p, "§dPágina guardada", { subtitle: `§f${pg.titulo}`, fadeInDuration: 5, stayDuration: 40, fadeOutDuration: 10 });
  sound(p.dimension, "item.book.page_turn", p.location, 1, 0.9);
  if (pg.combo) msg(p, `§7O Grimório agora conhece a combinação §d${pg.combo}§7.`);
  return true;
}

/** o que falta para este jogador: nem no livro, nem na mochila */
export function faltam(p: Player): Pagina[] {
  const d = getData(p);
  const naMochila = new Set<string>();
  const inv = p.getComponent("minecraft:inventory")?.container;
  if (inv)
    for (let i = 0; i < inv.size; i++) {
      const q = paginaDoItem(inv.getItem(i));
      if (q) naMochila.add(q.id);
    }
  return PAGINAS.filter((q) => !d.grimorio?.paginas?.includes(q.id) && !naMochila.has(q.id));
}

// ---------------------------------------------------------------- baús
/** tipo de obra -> alcance do baú até o centro (blocos) e chance de haver uma página. ⚖ a equilibrar */
export const FONTES_PAGINA: Record<string, { raio: number; chance: number }> = {
  dungeon_cripta_neve: { raio: 64, chance: 0.4 },
  dungeon_templo_selva: { raio: 64, chance: 0.4 },
  dungeon_mina_deserto: { raio: 64, chance: 0.4 },
  dungeon_cripta_afundada: { raio: 64, chance: 0.4 },
  laboratorio: { raio: 52, chance: 0.35 },
  academia_magia: { raio: 72, chance: 0.3 },
  abadia_alagada: { raio: 56, chance: 0.3 },
  torre_mago: { raio: 18, chance: 0.3 },
  coven: { raio: 36, chance: 0.3 },
  casa_bruxa_torta: { raio: 24, chance: 0.25 },
  casa_bruxa_toco: { raio: 24, chance: 0.25 },
  casa_bruxa_palafita: { raio: 24, chance: 0.25 },
  casa_alquimica: { raio: 28, chance: 0.25 },
  circulo_druida: { raio: 36, chance: 0.25 },
};
/** dias do jogo até o mesmo lugar poder dar outra página ao mesmo jogador */
export const DIAS = 7;
export const sorteio = { rnd: Math.random, dia: () => world.getDay() };

/** a obra mágica ou masmorra em cujo terreno está este ponto */
export function obraEm(q: Vector3): { tipo: string; chave: string } | undefined {
  for (const s of structureSites({ includeForce: true })) {
    const f = FONTES_PAGINA[s.type];
    const c = s.center;
    if (!f || s.status !== "done" || !c) continue;
    if (Math.abs(q.x - c.x) <= f.raio && Math.abs(q.z - c.z) <= f.raio && Math.abs(q.y - c.y) <= 64) return { tipo: s.type, chave: `${s.type}:${Math.round(c.x)},${Math.round(c.z)}` };
  }
  return undefined;
}

/** um sorteio por jogador e por lugar (não por baú: pôr e tirar baús não rende mais), e de novo depois de DIAS */
export function abreBau(p: Player, obra: { tipo: string; chave: string }): Pagina | undefined {
  const livres = faltam(p);
  if (!livres.length) return undefined;
  const g = dadosDe(getData(p));
  const dia = sorteio.dia();
  const antes = g.baus?.[obra.chave];
  if (antes !== undefined && dia - antes < DIAS) return undefined;
  (g.baus ??= {})[obra.chave] = dia;
  markDirty(p);
  if (sorteio.rnd() >= FONTES_PAGINA[obra.tipo].chance) return undefined;
  const pg = livres[Math.min(livres.length - 1, Math.floor(sorteio.rnd() * livres.length))];
  const sobra = p.getComponent("minecraft:inventory")?.container?.addItem(makePage(pg.id));
  if (sobra) p.dimension.spawnItem(sobra, p.location);
  msg(p, "§dUma página solta estava entre as coisas do baú.");
  sound(p.dimension, "item.book.page_turn", p.location, 1, 1.2);
  return pg;
}

// sem cancelar nada: o baú (e o prêmio de quem cuida dele) segue como sempre
world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
  if (!ev.isFirstEvent || ev.block.typeId !== "minecraft:chest" || !isOverworld(ev.block.dimension)) return;
  const p = ev.player;
  const q = ev.block.location;
  system.run(() => {
    if (!p.isValid) return;
    const obra = obraEm(q);
    if (obra) abreBau(p, obra);
  });
});

// ---------------------------------------------------------------- o livro no ar
/** onde ele flutua, a partir dos olhos, em blocos: à frente, à esquerda (a janela fica à direita) e abaixo da mira */
export const ONDE = { frente: 1.7, lado: -0.82, cima: -0.3, deita: 26 };
/** ticks do abrir (antes da janela) e do fechar (antes de sumir) */
export const ABRE = 12;
export const FECHA = 8;

interface Livro {
  p: Player;
  e: Entity;
  dim: string;
  /** alterna a cada folha virada: duas no mesmo sentido precisam mudar o número da propriedade */
  par?: boolean;
}
export const abertos = new Map<string, Livro>();

/** fase da noite no desenho da capa: 0 cheia, 1 minguante, 2 nova, 3 crescente */
export const faseDaCapa = (lua: number) => (lua === 0 ? 0 : lua < 4 ? 1 : lua === 4 ? 2 : 3);

/** posição, giro, inclinação e tamanho para os olhos e o olhar de agora; parede perto encolhe tudo junto (mesma vista) */
export function lugarDoLivro(p: Player): { pos: Vector3; yaw: number; inclina: number; tam: number } {
  const o = p.getHeadLocation();
  const v = p.getViewDirection();
  const L = Math.hypot(v.x, v.z);
  const gira = (p.getRotation().y * Math.PI) / 180;
  const fx = L > 0.01 ? v.x / L : -Math.sin(gira);
  const fz = L > 0.01 ? v.z / L : Math.cos(gira);
  const dir = { x: -fz, y: 0, z: fx }; // a direita de quem olha
  const cima = { x: -v.y * fx, y: L, z: -v.y * fz };
  let k = 1;
  try {
    const bate = p.dimension.getBlockFromRay(o, v, { maxDistance: ONDE.frente + 0.5, includePassableBlocks: false, includeLiquidBlocks: false });
    if (bate) {
      const q = { x: bate.block.location.x + bate.faceLocation.x, y: bate.block.location.y + bate.faceLocation.y, z: bate.block.location.z + bate.faceLocation.z };
      k = Math.max(0.35, Math.min(1, (Math.hypot(q.x - o.x, q.y - o.y, q.z - o.z) - 0.35) / ONDE.frente));
    }
  } catch {} // raio para fora do mundo carregado
  const pos = {
    x: o.x + (v.x * ONDE.frente + dir.x * ONDE.lado + cima.x * ONDE.cima) * k,
    y: o.y + (v.y * ONDE.frente + cima.y * ONDE.cima) * k,
    z: o.z + (v.z * ONDE.frente + dir.z * ONDE.lado + cima.z * ONDE.cima) * k,
  };
  const d = { x: o.x - pos.x, y: o.y - pos.y, z: o.z - pos.z };
  const eleva = (Math.atan2(d.y, Math.hypot(d.x, d.z)) * 180) / Math.PI;
  return { pos, yaw: (Math.atan2(-d.x, d.z) * 180) / Math.PI, inclina: Math.max(-90, Math.min(90, -(eleva + ONDE.deita))), tam: k };
}

export function sobeLivro(p: Player): boolean {
  tiraLivro(p.id);
  try {
    const l = lugarDoLivro(p);
    const e = p.dimension.spawnEntity(LIVRO as any, l.pos, { initialRotation: l.yaw, initialPersistence: false });
    e.setProperty("fendas:fase", faseDaCapa(world.getMoonPhase()));
    e.setProperty("fendas:inclina", l.inclina);
    e.setProperty("fendas:tam", l.tam);
    abertos.set(p.id, { p, e, dim: p.dimension.id });
    sound(p.dimension, "item.book.page_turn", l.pos, 1, 0.8);
    return true;
  } catch (e) {
    log("grimório: o livro não apareceu", String(e));
    return false; // sem o modelo a janela abre do mesmo jeito
  }
}

/** tira já, sem animação */
export function tiraLivro(id: string) {
  const l = abertos.get(id);
  if (!l) return;
  abertos.delete(id);
  try {
    if (l.e.isValid) l.e.remove();
  } catch {} // chunk descarregado: a entidade não é salva
}

/** uma folha vira no ar: para a frente ou, `volta`, para trás (o clipe está em scripts/gen_grimorio.py) */
export function viraFolha(p: Player, volta: boolean) {
  const l = abertos.get(p.id);
  if (!l) return;
  l.par = !l.par;
  try {
    l.e.setProperty("fendas:folha", (volta ? 3 : 1) + (l.par ? 0 : 1));
  } catch {} // chunk descarregado
}

/** fecha as capas e some; um livro novo aberto no meio disso não é tocado */
export function fechaLivro(p: Player) {
  const l = abertos.get(p.id);
  if (!l) return;
  try {
    l.e.setProperty("fendas:folha", 0);
    l.e.setProperty("fendas:fecha", 1);
    sound(p.dimension, "item.book.put", l.e.location, 1, 1);
  } catch {}
  system.runTimeout(() => {
    if (abertos.get(p.id) === l) tiraLivro(p.id);
  }, FECHA);
}

function acompanha() {
  for (const [id, l] of abertos) {
    try {
      if (!l.p.isValid || !l.e.isValid || l.p.dimension.id !== l.dim) {
        tiraLivro(id);
        continue;
      }
      const q = lugarDoLivro(l.p);
      const a = l.e.location;
      if (Math.hypot(q.pos.x - a.x, q.pos.y - a.y, q.pos.z - a.z) < 0.02) continue;
      l.e.teleport(q.pos, { rotation: { x: 0, y: q.yaw } });
      l.e.setProperty("fendas:inclina", q.inclina);
      l.e.setProperty("fendas:tam", q.tam);
    } catch (e) {
      log("grimório: o livro não acompanhou", String(e)); // destino fora do mundo carregado
      tiraLivro(id);
    }
  }
}

system.runInterval(() => {
  if (abertos.size) acompanha();
}, 1);
world.afterEvents.playerLeave.subscribe((ev) => tiraLivro(ev.playerId));
// scripts recarregados com um livro no ar: ninguém mais o conhece, e ele ficaria solto
world.afterEvents.worldLoad.subscribe(() =>
  system.run(() => {
    for (const d of ["overworld", "nether", "the_end"])
      try {
        for (const e of world.getDimension(d).getEntities({ type: LIVRO })) if (![...abertos.values()].some((l) => l.e.id === e.id)) e.remove();
      } catch {}
  }),
);
world.afterEvents.entityDie.subscribe((ev) => {
  if (ev.deadEntity?.typeId === "minecraft:player") tiraLivro(ev.deadEntity.id);
});
world.afterEvents.playerDimensionChange.subscribe((ev) => tiraLivro(ev.player.id));
