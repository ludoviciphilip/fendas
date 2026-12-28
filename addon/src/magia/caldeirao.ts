/**
 * O caldeirão da alquimia: o do próprio Minecraft, com água e fogo embaixo (ou os das bruxas, do alquimista e do coven).
 * Nada fica guardado dentro dele: os ingredientes só saem da mochila no instante em que o preparo entra nela, então fechar,
 * sair, cair o servidor ou quebrar o bloco não perde coisa nenhuma. Teste: fendas:simalquimia
 */
import { Block, Dimension, Entity, ItemStack, Player, Vector3, system, world } from "@minecraft/server";
import { getData, markDirty } from "../core/data";
import { RGBA, fx, isOverworld, log, msg, sound } from "../core/util";
import {
  BONUS_BRUXA, BORRA, COR_PROP, DESCOBERTA, FORCA_POR_NIVEL, INGREDIENTE, PAPEIS, PONTOS, POUPA, REPETICOES, REPETIR, RECEITAS, UM_A_MAIS,
  anotada, dica, marcas, nivelDeXp, resultado,
} from "./alquimia_dados";
import { vantagemDeBruxa } from "./caldeirao_vantagem";
import { obraEm } from "./grimorio";
import { FORCA_ITEM, PREPAROS } from "./preparos_dados";

export const sorte = { rnd: Math.random };
export const nomePreparo = (id: string) => PREPAROS.find((x) => x.id === id)?.nome ?? id;

// ---------------- o que a pessoa sabe ----------------
export const saber = (p: Player) => {
  const d = getData(p);
  const a = (d.alquimia ??= {});
  return { ing: (a.ing ??= []), rec: (a.rec ??= {}), get xp() { return a.xp ?? 0; }, set xp(v: number) { a.xp = v; } };
};
export const nivel = (p: Player) => nivelDeXp(getData(p).alquimia?.xp ?? 0);
export const conhece = (p: Player, preparo: string) => !!getData(p).alquimia?.rec?.[preparo];
/** aprende a receita anotada, sem a ter preparado; false = já sabia */
export function ensina(p: Player, preparo: string): boolean {
  if (!RECEITAS[preparo] || conhece(p, preparo)) return false;
  saber(p).rec[preparo] = { c: [...anotada(preparo)], n: 0 };
  markDirty(p);
  msg(p, `§dReceita anotada no Diário: §f${nomePreparo(preparo)}§d.`);
  try {
    p.playSound("item.book.page_turn");
  } catch {}
  return true;
}
function ganhaXp(p: Player, n: number) {
  const s = saber(p);
  const antes = nivelDeXp(s.xp);
  s.xp = Math.min(PONTOS[PONTOS.length - 1], s.xp + n);
  const agora = nivelDeXp(s.xp);
  if (agora > antes) {
    msg(p, `§a§lAlquimia nível ${agora}!§r §7Os seus preparos ficam melhores.`);
    sound(p.dimension, "random.levelup", p.location, 0.6, 1.1);
  }
}

// ---------------- a mochila ----------------
const mochila = (p: Player) => p.getComponent("minecraft:inventory")!.container;
export function quantos(p: Player, id: string): number {
  const inv = mochila(p);
  let n = 0;
  for (let i = 0; i < inv.size; i++) {
    const it = inv.getItem(i);
    if (it?.typeId === id) n += it.amount;
  }
  return n;
}
function tiraUm(p: Player, id: string) {
  const inv = mochila(p);
  for (let i = 0; i < inv.size; i++) {
    const it = inv.getItem(i);
    if (it?.typeId !== id) continue;
    if (it.amount > 1) {
      it.amount -= 1;
      inv.setItem(i, it);
    } else inv.setItem(i, undefined);
    return;
  }
}
function poeNaMochila(p: Player, it: ItemStack) {
  const sobra = mochila(p).addItem(it);
  if (sobra) p.dimension.spawnItem(sobra, p.location);
}
function cria(id: string, forca: number): ItemStack {
  const it = new ItemStack(id, 1);
  if (forca > 1 && id !== BORRA)
    try {
      it.setDynamicProperty(FORCA_ITEM, forca);
    } catch (e) {
      log("alquimia: o item não aceita força (precisa não empilhar)", id, String(e));
    }
  return it;
}

// ---------------- o bloco ----------------
const FOGO = new Set(["minecraft:fire", "minecraft:soul_fire", "minecraft:magma"]);
const FOGUEIRA = new Set(["minecraft:campfire", "minecraft:soul_campfire"]);
/** obras em que o caldeirão da casa já serve como está */
const DA_CASA = new Set(["casa_bruxa_torta", "casa_bruxa_toco", "casa_bruxa_palafita", "casa_alquimica", "coven"]);
const estado = (b: Block, n: string) => (b.permutation as unknown as { getState(k: string): unknown }).getState(n);
export type Situacao = "ok" | "sem_agua" | "sem_fogo" | "nao";
export function situacao(b: Block | undefined): Situacao {
  try {
    if (!b || b.typeId !== "minecraft:cauldron") return "nao";
    const liquido = estado(b, "cauldron_liquid") ?? "water";
    const cheio = Number(estado(b, "fill_level") ?? 0) > 0;
    if (cheio && liquido !== "water") return "nao";
    const baixo = b.below();
    const fogo = !!baixo && (FOGO.has(baixo.typeId) || (FOGUEIRA.has(baixo.typeId) && !estado(baixo, "extinguished")));
    if (fogo && cheio) return "ok";
    if (isOverworld(b.dimension) && DA_CASA.has(obraEm(b.location)?.tipo ?? "")) return "ok";
    return !cheio ? (fogo ? "sem_agua" : "nao") : "sem_fogo";
  } catch {
    return "nao"; // bloco fora do mundo carregado
  }
}
export interface Panela {
  dim: Dimension;
  pos: Vector3;
}
export const panela = (b: Block): Panela => ({ dim: b.dimension, pos: { ...b.location } });
const chave = (k: Panela) => `${k.dim.id}:${k.pos.x},${k.pos.y},${k.pos.z}`;
const bloco = (k: Panela) => {
  try {
    return k.dim.getBlock(k.pos);
  } catch {
    return undefined;
  }
};
/** por que não dá para mexer nesta panela agora ("" = dá) */
export function impede(p: Player, k: Panela): string {
  if (!p.isValid) return "fora";
  if (situacao(bloco(k)) !== "ok") return "O caldeirão não está mais pronto.";
  if (p.dimension.id !== k.dim.id || Math.hypot(p.location.x - k.pos.x - 0.5, p.location.y - k.pos.y, p.location.z - k.pos.z - 0.5) > 7) return "Você se afastou do caldeirão.";
  return "";
}

// ---------------- uma pessoa por panela ----------------
const donos = new Map<string, { quem: string; ate: number }>();
const PRAZO = 20 * 60 * 5;
export function ocupa(p: Player, k: Panela, prazo = PRAZO): boolean {
  const d = donos.get(chave(k));
  if (d && d.quem !== p.id && d.ate > system.currentTick) return false;
  donos.set(chave(k), { quem: p.id, ate: system.currentTick + prazo });
  return true;
}
export function larga(quem: string, k?: Panela) {
  for (const [c, d] of donos) if (d.quem === quem && (!k || c === chave(k))) donos.delete(c);
}
export const donoDe = (k: Panela) => {
  const d = donos.get(chave(k));
  return d && d.ate > system.currentTick ? d.quem : undefined;
};

// ---------------- o que se vê (todos veem) ----------------
export function corDe(ids: string[]): RGBA {
  const m = marcas(ids);
  let n = 0;
  const c = [0, 0, 0];
  for (const [p, q] of Object.entries(m))
    for (let i = 0; i < q * q; i++, n++) COR_PROP[p as keyof typeof COR_PROP].forEach((v, k) => (c[k] += v));
  return n ? [c[0] / n, c[1] / n, c[2] / n, 1] : [0.45, 0.6, 0.85, 1];
}
export function caldo(k: Panela, cor: RGBA, forte = false) {
  const o = { x: k.pos.x + 0.5, y: k.pos.y + 0.95, z: k.pos.z + 0.5 };
  for (let i = 0; i < (forte ? 4 : 2); i++)
    fx(k.dim, "fendas:mote", { x: o.x + (sorte.rnd() - 0.5) * 0.6, y: o.y, z: o.z + (sorte.rnd() - 0.5) * 0.6 }, { color: cor, count: 3, speed: forte ? 0.5 : 0.15, size: 0.09, life: 0.7 });
  if (forte || sorte.rnd() < 0.4) fx(k.dim, "fendas:mist", { x: o.x, y: o.y + 0.35, z: o.z }, { color: [0.6 + cor[0] * 0.4, 0.6 + cor[1] * 0.4, 0.6 + cor[2] * 0.4, 0.5], count: 1, speed: 0.1, size: 0.25 });
  if (sorte.rnd() < 0.5) sound(k.dim, "bubble.pop", o, 0.6, 0.6 + sorte.rnd() * 0.8);
}
function fervura(k: Panela, cor: RGBA) {
  let n = 0;
  const id = system.runInterval(() => {
    if (++n > 12 || !bloco(k)) return system.clearRun(id);
    caldo(k, cor, n < 9);
  }, 5);
}

const TAG_SAPO = "fendas_sapo_borra";
const sapos = new Set<string>();
/** quando a mistura não presta, às vezes acontece alguma coisa (nunca fere) */
export function acontecimento(p: Player, k: Panela): string {
  const r = sorte.rnd();
  const o = { x: k.pos.x + 0.5, y: k.pos.y + 1.1, z: k.pos.z + 0.5 };
  if (r < 0.15) {
    for (let i = 0; i < 5; i++) fx(k.dim, "fendas:mist", { x: o.x, y: o.y + i * 0.35, z: o.z }, { color: [0.3, 0.28, 0.25, 0.8], count: 2, speed: 0.2, size: 0.5 });
    sound(k.dim, "random.fizz", o, 0.8, 0.7);
    msg(p, "§7Sobe uma fumaça gorda, que demora a ir embora.");
    return "fumaca";
  }
  if (r < 0.3) {
    fx(k.dim, "fendas:mote", o, { color: [0.6, 0.7, 0.2, 1], count: 16, speed: 0.6, size: 0.1 });
    msg(p, "§7Um cheiro de meia esquecida toma conta do lugar.");
    return "cheiro";
  }
  if (r < 0.4) {
    try {
      const sapo: Entity = k.dim.spawnEntity("minecraft:frog" as never, o);
      sapo.addTag(TAG_SAPO);
      sapos.add(sapo.id);
      sapo.applyImpulse({ x: (sorte.rnd() - 0.5) * 0.3, y: 0.45, z: (sorte.rnd() - 0.5) * 0.3 });
      system.runTimeout(() => {
        sapos.delete(sapo.id);
        if (sapo.isValid) sapo.remove();
      }, 100);
    } catch (e) {
      log("alquimia: o sapo não veio", String(e));
    }
    sound(k.dim, "mob.frog.ambient", o, 1, 1);
    msg(p, "§aUm sapo pula de dentro da panela. Ninguém pôs sapo nenhum.");
    return "sapo";
  }
  return "";
}

// ---------------- preparar ----------------
export interface Feito {
  preparo: string;
  quantos: number;
  poupou?: string;
  novo: boolean;
  dica: string;
  /** ingredientes cujas propriedades se descobriram agora */
  aprendeu: string[];
}
/** uma leva; devolve o motivo (texto) quando não sai nada, e então nada foi gasto */
export function prepara(p: Player, k: Panela, ids: string[]): Feito | string {
  if (new Set(ids).size !== 3 || !ids.every((x) => INGREDIENTE.has(x))) return "Escolha três ingredientes diferentes.";
  const nao = impede(p, k);
  if (nao) return nao;
  const falta = ids.find((x) => !quantos(p, x));
  if (falta) return `Falta ${INGREDIENTE.get(falta)!.nome}.`;
  const preparo = resultado(ids);
  const borra = preparo === BORRA;
  const n = nivel(p);
  let item: ItemStack;
  try {
    item = cria(preparo, FORCA_POR_NIVEL[n - 1]);
  } catch (e) {
    log("alquimia: preparo sem item", preparo, String(e));
    return "Este preparo ainda não existe no mundo. Nada foi gasto.";
  }
  const bruxa = preparo.startsWith("fendas:bruxa_") && vantagemDeBruxa(p) ? BONUS_BRUXA : 0;
  for (const x of ids) tiraUm(p, x);
  poeNaMochila(p, item);
  let feitos = 1;
  if (!borra && sorte.rnd() < UM_A_MAIS[n - 1] + bruxa) {
    poeNaMochila(p, cria(preparo, FORCA_POR_NIVEL[n - 1]));
    feitos++;
  }
  let poupou: string | undefined;
  if (!borra && sorte.rnd() < POUPA[n - 1] + bruxa) {
    poupou = ids[Math.min(2, Math.floor(sorte.rnd() * 3))];
    poeNaMochila(p, new ItemStack(poupou, 1));
  }
  const s = saber(p);
  const aprendeu = ids.filter((x) => !s.ing.includes(x));
  s.ing.push(...aprendeu);
  let novo = false;
  if (!borra) {
    const r = s.rec[preparo] ?? { c: ids, n: 0 };
    novo = r.n === 0;
    const xp = novo ? DESCOBERTA : r.n <= REPETICOES ? REPETIR : 0;
    s.rec[preparo] = { c: [...ids], n: r.n + 1 };
    if (xp) ganhaXp(p, xp);
  }
  markDirty(p);
  return { preparo, quantos: feitos, poupou, novo, dica: borra ? dica(ids) : "", aprendeu };
}

/** uma leva contada a quem fez, com o que se vê e se ouve */
export function mistura(p: Player, k: Panela, ids: string[]): Feito | string {
  const f = prepara(p, k, ids);
  if (typeof f === "string") {
    msg(p, `§c${f}`);
    return f;
  }
  ocupa(p, k, 70); // a fervura é dele; depois a panela se solta sozinha
  fervura(k, corDe(ids));
  sound(k.dim, "random.splash", k.pos, 0.6, 1.3);
  if (f.preparo === BORRA) {
    msg(p, "§8A panela azeda: saiu Borra do Caldeirão.");
    if (f.dica) msg(p, `§e${f.dica}`);
    acontecimento(p, k);
  } else {
    system.runTimeout(() => sound(k.dim, "random.orb", k.pos, 0.7, 1.2), 30);
    msg(p, f.novo ? `§d§lDescoberta!§r §f${nomePreparo(f.preparo)}` : `§aPreparado: §f${nomePreparo(f.preparo)}`);
    if (f.quantos > 1) msg(p, "§aA panela rendeu um a mais.");
    if (f.poupou) msg(p, `§aSobrou: ${INGREDIENTE.get(f.poupou)!.nome}.`);
  }
  for (const x of f.aprendeu) {
    const g = INGREDIENTE.get(x)!;
    msg(p, `§7Agora você conhece §f${g.nome}§7: ${g.props.map((q) => (q === "espirito" ? "espírito" : q)).join(" e ")}.`);
  }
  return f;
}

/** quantas levas de uma receita conhecida a mochila aguenta */
export const daPara = (p: Player, preparo: string): number => {
  const c = getData(p).alquimia?.rec?.[preparo]?.c;
  return c ? Math.min(...c.map((x) => quantos(p, x))) : 0;
};
/** refaz uma receita conhecida até `n` vezes; devolve quantos preparos saíram ou o motivo */
export function refaz(p: Player, k: Panela, preparo: string, n: number): number | string {
  const c = getData(p).alquimia?.rec?.[preparo]?.c;
  if (!c) return "Você não conhece essa receita.";
  let feitos = 0,
    poupados = 0;
  const levas = Math.min(n, daPara(p, preparo));
  if (!levas) {
    const falta = c.filter((x) => !quantos(p, x)).map((x) => INGREDIENTE.get(x)!.nome);
    const nao = `Falta ${falta.join(" e ")}.`;
    msg(p, `§c${nao}`);
    return nao;
  }
  for (let i = 0; i < levas; i++) {
    const f = prepara(p, k, c);
    if (typeof f === "string") {
      if (!feitos) return msg(p, `§c${f}`), f;
      break;
    }
    feitos += f.quantos;
    if (f.poupou) poupados++;
  }
  ocupa(p, k, 70);
  fervura(k, corDe(c));
  sound(k.dim, "random.splash", k.pos, 0.6, 1.3);
  msg(p, `§aPreparado: §f${feitos} x ${nomePreparo(preparo)}${poupados ? ` §7(sobraram ${poupados} ingredientes)` : ""}`);
  return feitos;
}

// ---------------- papéis nos baús ----------------
/** a receita anotada que o baú desta obra guarda para quem ainda não a tem */
export function papelDoBau(p: Player, tipo: string): string | undefined {
  const id = PAPEIS[tipo]?.find((x) => !conhece(p, x));
  if (!id) return undefined;
  msg(p, "§7Entre as coisas do baú há um papel manchado, com uma receita.");
  ensina(p, id);
  return id;
}

/** o main liga a tela (este módulo não importa janelas) */
export const aoMexer: { abre?: (p: Player, k: Panela) => void } = {};
/** coisas que o próprio caldeirão (ou o ar) já usa: com elas na mão, o jogo segue como sempre */
const DO_JOGO = new Set(["minecraft:ink_sac", "minecraft:glow_ink_sac", "minecraft:snowball", "minecraft:ender_pearl"]);
export const abreCom = (item: string | undefined) => !item || (INGREDIENTE.has(item) && !DO_JOGO.has(item));

let ligado = false;
export function startCaldeirao() {
  if (ligado) return;
  ligado = true;
  world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    const b = ev.block;
    if (b.typeId !== "minecraft:cauldron") return;
    const p = ev.player;
    // agachado, ou com balde, garrafa, tinta, armadura de couro: é o Minecraft de sempre
    if (p.isSneaking || !abreCom(ev.itemStack?.typeId)) return;
    const s = situacao(b);
    if (s !== "ok") {
      if (ev.isFirstEvent && !ev.itemStack && s !== "nao")
        system.run(() => p.isValid && p.onScreenDisplay.setActionBar(s === "sem_fogo" ? "§7Com fogo embaixo, este caldeirão faria alquimia." : "§7Com água dentro, este caldeirão faria alquimia."));
      return;
    }
    ev.cancel = true;
    const k = panela(b);
    if (ev.isFirstEvent) system.run(() => p.isValid && aoMexer.abre?.(p, k));
  });
  // baús: o papel entra junto, sem atrapalhar o baú
  world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    if (!ev.isFirstEvent || ev.block.typeId !== "minecraft:chest" || !isOverworld(ev.block.dimension)) return;
    const p = ev.player;
    const q = { ...ev.block.location };
    system.run(() => {
      try {
        if (!p.isValid) return;
        const obra = obraEm(q);
        if (!obra || !PAPEIS[obra.tipo]) return;
        // o baú do coven não cede com os cultistas de pé, e o papel está dentro dele (a marca é TAG_GUARDA_COVEN, world/coven.ts)
        if (obra.tipo === "coven" && p.dimension.getEntities({ tags: ["fendas_cov_guarda"], location: q, maxDistance: 48 }).length) return;
        papelDoBau(p, obra.tipo);
      } catch (e) {
        log("alquimia: papel do baú", String(e));
      }
    });
  });
  world.afterEvents.playerLeave.subscribe((ev) => larga(ev.playerId));
  // sapo que sobrou de um reinício
  system.runInterval(() => {
    try {
      for (const e of world.getDimension("overworld").getEntities({ tags: [TAG_SAPO] })) if (!sapos.has(e.id)) e.remove();
    } catch (e) {
      log("alquimia: varredura", String(e));
    }
  }, 600);
}
export const caldeiraoTeste = { donos, sapos };
