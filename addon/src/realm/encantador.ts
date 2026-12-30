/** Encantamentos (0.15). A mesa do Minecraft vai até o nível III; acima disso, o Encantador do Santuário, com material de chefe,
 *  Cristais de Brisa e Inteligência. Quem tem Inteligência alta também grava no item de um companheiro, mais barato e com o aceite dele.
 *
 *  Duas regras de segurança: o item é trocado por uma cópia já pronta (nome, lore, Cinza e desgaste vão junto) e só depois se cobra;
 *  e o limite da mesa e da bigorna só mexe no que acabou de nascer ali, nunca no que a pessoa já tinha. */
import { Block, EnchantmentType, EquipmentSlot, GameMode, ItemStack, Player, system, Vector3, world } from "@minecraft/server";
import { semRequisito } from "../build/memory";
import { total } from "../combat/state";
import { getData } from "../core/data";
import { fx, health, log, msg, playersNear, sound } from "../core/util";
import { Janela } from "../ui/janela";
import { MATERIAIS_CHEFE } from "./armaduras_dados";

/** maior nível que a mesa (e a bigorna, juntando dois) produz */
export const TETO_MESA = 3;
export const CRISTAL = "fendas:cristal_brisa";
/** distância máxima entre quem grava e quem recebe */
export const ALCANCE = 8;

export interface Alto {
  nome: string;
  max: number;
  material: string;
  /** encantamentos do mesmo grupo não convivem num item (regra do próprio Minecraft) */
  grupo?: "dano" | "protecao";
}
const M = (m: string) => `fendas:${m}`;
export const ALTOS: Record<string, Alto> = {
  sharpness: { nome: "Afiação", max: 5, material: M("ferro_coroado"), grupo: "dano" },
  smite: { nome: "Julgamento", max: 5, material: M("relicario_profanado"), grupo: "dano" },
  bane_of_arthropods: { nome: "Ruína dos Artrópodes", max: 5, material: M("espinho_ancestral"), grupo: "dano" },
  density: { nome: "Densidade", max: 5, material: M("ferro_coroado"), grupo: "dano" },
  breach: { nome: "Ruptura", max: 4, material: M("relicario_profanado"), grupo: "dano" },
  efficiency: { nome: "Eficiência", max: 5, material: M("carapaca_verme") },
  power: { nome: "Força", max: 5, material: M("engrenagem_roubada") },
  piercing: { nome: "Perfuração", max: 4, material: M("engrenagem_roubada") },
  impaling: { nome: "Empalamento", max: 5, material: M("coracao_geada") },
  protection: { nome: "Proteção", max: 4, material: M("carapaca_verme"), grupo: "protecao" },
  fire_protection: { nome: "Proteção contra Fogo", max: 4, material: M("coracao_geada"), grupo: "protecao" },
  blast_protection: { nome: "Proteção contra Explosões", max: 4, material: M("engrenagem_roubada"), grupo: "protecao" },
  projectile_protection: { nome: "Proteção contra Projéteis", max: 4, material: M("relicario_profanado"), grupo: "protecao" },
  feather_falling: { nome: "Peso-pena", max: 4, material: M("espinho_ancestral") },
};
export interface Preco {
  material: number;
  cristais: number;
  int: number;
}
/** por nível: para si mesmo, e gravando para um companheiro (mais barato, pede mais Inteligência) */
export const PRECOS: Record<number, { si: Preco; grupo: Preco }> = {
  4: { si: { material: 1, cristais: 6, int: 14 }, grupo: { material: 1, cristais: 3, int: 18 } },
  5: { si: { material: 2, cristais: 12, int: 20 }, grupo: { material: 1, cristais: 8, int: 24 } },
};
const ROMANO = ["", "I", "II", "III", "IV", "V"];
export const nomeDe = (id: string, nivel: number) => `${ALTOS[id]?.nome ?? "Encantamento"} ${ROMANO[nivel] ?? nivel}`;
const nomeMaterial = (m: string) => MATERIAIS_CHEFE[m]?.nome ?? "material de chefe";

// ---------------- inventário ----------------
const mochila = (p: Player) => p.getComponent("minecraft:inventory")!.container!;
function conta(p: Player, id: string): number {
  const c = mochila(p);
  let n = 0;
  for (let i = 0; i < c.size; i++) {
    const it = c.getItem(i);
    if (it?.typeId === id) n += it.amount;
  }
  return n;
}
function tira(p: Player, id: string, n: number) {
  const c = mochila(p);
  for (let i = 0; i < c.size && n > 0; i++) {
    const it = c.getItem(i);
    if (it?.typeId !== id) continue;
    const q = Math.min(n, it.amount);
    n -= q;
    if (q === it.amount) c.setItem(i, undefined);
    else {
      it.amount -= q;
      c.setItem(i, it);
    }
  }
}
const encantosDoItem = (it: ItemStack) => it.getComponent("minecraft:enchantable")?.getEnchantments() ?? [];
const curto = (id: string) => id.replace(/^minecraft:/, "");
/** tudo o que distingue um item do outro */
function assinatura(it: ItemStack): string {
  const e = encantosDoItem(it).map((x) => `${curto(x.type.id)}:${x.level}`).sort();
  let gasto = 0;
  try {
    gasto = it.getComponent("minecraft:durability")?.damage ?? 0;
  } catch {} // o escudo do jogo não informa o desgaste
  return JSON.stringify([it.typeId, it.nameTag ?? "", it.getLore(), e, gasto]);
}

// ---------------- gravar ----------------
/** cópia do item com o encantamento no nível pedido, ou o motivo da recusa */
export function copiaGravada(item: ItemStack, id: string, nivel: number): ItemStack | string {
  const a = ALTOS[id];
  if (!a || !PRECOS[nivel] || nivel > a.max) return "§cO Encantador não grava isso.";
  if (item.typeId === "minecraft:book" || item.typeId === "minecraft:enchanted_book") return "§cO Encantador grava na peça, não em livros.";
  const novo = item.clone();
  const en = novo.getComponent("minecraft:enchantable");
  if (!en) return "§cEste item não aceita encantamentos.";
  const tipo = new EnchantmentType(id);
  const atual = en.getEnchantment(tipo)?.level ?? 0;
  if (atual >= nivel) return `§7Este item já tem ${nomeDe(id, atual)}.`;
  if (a.grupo) {
    const outro = en.getEnchantments().map((x) => curto(x.type.id)).find((x) => x !== id && ALTOS[x]?.grupo === a.grupo);
    if (outro) return `§c${a.nome} não convive com ${ALTOS[outro].nome} no mesmo item.`;
  }
  if (atual) en.removeEnchantment(tipo);
  if (!en.canAddEnchantment({ type: tipo, level: nivel })) return `§c${a.nome} não combina com este item ou com o que já está gravado nele.`;
  en.addEnchantment({ type: tipo, level: nivel });
  if (en.getEnchantment(tipo)?.level !== nivel) return "§cA gravação não pegou. Nada foi cobrado.";
  return novo;
}

const inteligencia = (p: Player) => total(getData(p), "int");
/** o que impede a gravação agora, ou "". `mestre` é quem sabe; `dono` tem o item e paga */
export function impedimento(mestre: Player, dono: Player, slot: number, id: string, nivel: number): string {
  if (!mestre.isValid || !dono.isValid) return "§cAlguém saiu antes do fim. Nada foi cobrado.";
  const grupo = mestre.id !== dono.id;
  const preco = PRECOS[nivel]?.[grupo ? "grupo" : "si"];
  const a = ALTOS[id];
  if (!a || !preco) return "§cO Encantador não grava isso.";
  if (grupo) {
    const perto = mestre.dimension.id === dono.dimension.id && Math.hypot(mestre.location.x - dono.location.x, mestre.location.y - dono.location.y, mestre.location.z - dono.location.z) <= ALCANCE;
    if (!perto) return "§cVocês precisam estar lado a lado.";
  }
  if (!semRequisito.has(mestre.id) && inteligencia(mestre) < preco.int) return `§cPede Inteligência ${preco.int}. A sua é ${inteligencia(mestre)}.`;
  const item = mochila(dono).getItem(slot);
  if (!item) return grupo ? "§cNão há item na mão de quem vai receber." : "§cSegure na mão o item a gravar.";
  const c = copiaGravada(item, id, nivel);
  if (typeof c === "string") return c;
  const quem = grupo ? `${dono.name} não tem` : "Falta";
  if (conta(dono, a.material) < preco.material) return `§c${quem} ${preco.material} de ${nomeMaterial(a.material)}.`;
  if (conta(dono, CRISTAL) < preco.cristais) return `§c${quem} ${preco.cristais} Cristais de Brisa.`;
  return "";
}

/** grava e só então cobra. "ok" ou o motivo; em qualquer falha o item e o material ficam como estavam */
export function grava(mestre: Player, dono: Player, slot: number, id: string, nivel: number): string {
  try {
    const nao = impedimento(mestre, dono, slot, id, nivel);
    if (nao) return nao;
    const preco = PRECOS[nivel][mestre.id === dono.id ? "si" : "grupo"];
    const c = mochila(dono);
    const antes = c.getItem(slot)!;
    const novo = copiaGravada(antes, id, nivel) as ItemStack;
    try {
      c.setItem(slot, novo);
      const posto = c.getItem(slot);
      if (!posto || assinatura(posto) !== assinatura(novo)) throw new Error("o item no inventário não é o gravado");
    } catch (e) {
      c.setItem(slot, antes);
      throw e;
    }
    tira(dono, ALTOS[id].material, preco.material);
    tira(dono, CRISTAL, preco.cristais);
    const l = dono.location;
    fx(dono.dimension, "fendas:converge", { x: l.x, y: l.y + 1.2, z: l.z }, { color: [0.95, 0.85, 0.5, 1], radius: 1.3, life: 0.6, count: 26 });
    sound(dono.dimension, "random.anvil_use", l, 0.5, 1.6);
    return "ok";
  } catch (e) {
    log("encantador: gravar", id, nivel, String(e), (e as Error)?.stack ?? "");
    return "§cAlgo falhou na gravação. Nada foi cobrado.";
  }
}

const texto = (a: Alto, q: Preco) => `${q.material} ${nomeMaterial(a.material)} e ${q.cristais} Cristais de Brisa`;

/** a sim troca: jogador simulado não responde janela */
export const aceite = {
  pergunta: async (dono: Player, corpo: string): Promise<boolean> => {
    const r = await new Janela().title("Gravação oferecida").retrato("r0p2").body(corpo).button("§aAceitar").button("§7Recusar").show(dono);
    return !r.canceled && r.selection === 0;
  },
};
const pendentes = new Set<string>();

/** gravar no item de um companheiro: pergunta a quem recebe e confere tudo de novo depois da resposta */
export async function gravaParaOutro(mestre: Player, dono: Player, id: string, nivel: number): Promise<string> {
  const slot = dono.selectedSlotIndex;
  const nao = impedimento(mestre, dono, slot, id, nivel);
  if (nao) return nao;
  if (pendentes.has(dono.id)) return `§7${dono.name} ainda está respondendo a outra oferta.`;
  pendentes.add(dono.id);
  try {
    const item = mochila(dono).getItem(slot)!;
    const marca = assinatura(item);
    const sim = await aceite.pergunta(dono, `§f${mestre.name}§r quer gravar §e${nomeDe(id, nivel)}§r no item da sua mão.\n\nSai da sua mochila: ${texto(ALTOS[id], PRECOS[nivel].grupo)}.\n\n§7A pedra de amolar apaga a gravação e não devolve o material.`);
    if (!sim) return `§7${dono.name} recusou. Nada foi cobrado.`;
    const agora = dono.isValid ? mochila(dono).getItem(slot) : undefined;
    if (!agora || assinatura(agora) !== marca) return "§cO item mudou de lugar antes do fim. Nada foi cobrado.";
    const r = grava(mestre, dono, slot, id, nivel);
    if (r === "ok") msg(dono, `§e${nomeDe(id, nivel)}§7 agora está no seu item, pela mão de ${mestre.name}.`);
    return r;
  } catch (e) {
    log("encantador: oferta", String(e), (e as Error)?.stack ?? "");
    return "§cA oferta se perdeu. Nada foi cobrado.";
  } finally {
    pendentes.delete(dono.id);
  }
}

// ---------------- janela ----------------
const FALA = "§o\"Já gravei nomes em lâminas que o céu esqueceu. A mesa alcança o terceiro traço. Do quarto em diante, o aço quer o que um chefe deixou ao cair.\"§r";

export async function encantadorMenu(p: Player): Promise<void> {
  let foco: number | undefined, aviso = "";
  for (;;) {
    const f = new Janela().title("Encantador do Santuário").retrato("r0p2").foco(foco).body(`${FALA}\n\n§7Sua Inteligência: §f${inteligencia(p)}§7. Para gravar em si: ${PRECOS[4].si.int} no nível IV, ${PRECOS[5].si.int} no V. Para gravar no item de outra pessoa: ${PRECOS[4].grupo.int} e ${PRECOS[5].grupo.int}.${aviso ? "\n\n" + aviso : ""}`);
    f.button("§eGravar no meu item\n§7O que está na sua mão", "textures/items/book_enchanted");
    f.button("Gravar para alguém\n§7Quem estiver ao seu lado, por menos", "textures/items/cristal_brisa");
    f.button("§7Sair");
    const r = await f.show(p);
    if (r.canceled || r.selection === undefined || r.selection > 1 || !p.isValid) return;
    foco = r.selection;
    aviso = "";
    if (foco === 0) await listaMenu(p, p);
    else {
      const perto = playersNear(p.dimension, p.location, ALCANCE).filter((o) => o.id !== p.id);
      if (!perto.length) {
        aviso = "§7Não há ninguém ao seu lado.";
        continue;
      }
      const g = new Janela().title("Para quem?").retrato("r0p2").body("§7Peça que segure na mão o que vai ser gravado. O material sai da mochila de quem recebe.");
      for (const o of perto) g.button(o.name);
      g.button("§7Voltar");
      const s = await g.show(p);
      if (s.selection !== undefined && s.selection < perto.length && perto[s.selection].isValid) await listaMenu(p, perto[s.selection]);
    }
    if (!p.isValid) return;
  }
}

/** o que dá para gravar no item que `dono` segura */
export function opcoes(dono: Player, slot = dono.selectedSlotIndex): { id: string; nivel: number }[] {
  const item = mochila(dono).getItem(slot);
  if (!item) return [];
  const out: { id: string; nivel: number }[] = [];
  for (const [id, a] of Object.entries(ALTOS))
    for (let nivel = TETO_MESA + 1; nivel <= a.max; nivel++) if (typeof copiaGravada(item, id, nivel) !== "string") out.push({ id, nivel });
  return out;
}

async function listaMenu(mestre: Player, dono: Player): Promise<void> {
  const grupo = mestre.id !== dono.id;
  let foco: number | undefined, aviso = "";
  for (;;) {
    if (!dono.isValid) return;
    const slot = dono.selectedSlotIndex;
    const lista = opcoes(dono, slot);
    const f = new Janela().title(grupo ? `Para ${dono.name}` : "Gravar").retrato("r0p2").foco(foco);
    f.body((lista.length ? "§7Níveis que este item aceita:" : "§7Não há nada que eu possa aprofundar no que está na mão.") + (aviso ? "\n\n" + aviso : ""));
    for (const o of lista) {
      const q = PRECOS[o.nivel][grupo ? "grupo" : "si"];
      const pode = !impedimento(mestre, dono, slot, o.id, o.nivel);
      f.button(`${nomeDe(o.id, o.nivel)}\n${pode ? "§2" : "§4"}${q.material} ${nomeMaterial(ALTOS[o.id].material)}, ${q.cristais} cristais`);
    }
    f.button("§7Voltar");
    const r = await f.show(mestre);
    if (r.canceled || r.selection === undefined || r.selection >= lista.length || !mestre.isValid) return;
    foco = r.selection;
    const o = lista[r.selection];
    const nao = impedimento(mestre, dono, slot, o.id, o.nivel);
    if (nao) {
      aviso = nao;
      continue;
    }
    const q = PRECOS[o.nivel][grupo ? "grupo" : "si"];
    const c = new Janela().title(nomeDe(o.id, o.nivel)).retrato("r0p2");
    c.body(`Custa ${texto(ALTOS[o.id], q)}${grupo ? `, da mochila de ${dono.name}` : ""}.\n\n§7A pedra de amolar apaga a gravação e não devolve o material.`);
    c.button(grupo ? "§aOferecer" : "§aGravar").button("§7Voltar");
    const s = await c.show(mestre);
    if (!mestre.isValid) return;
    if (s.canceled || s.selection !== 0) continue;
    // o item pode ter trocado de mão com a janela aberta
    const res = grupo ? await gravaParaOutro(mestre, dono, o.id, o.nivel) : grava(mestre, dono, slot, o.id, o.nivel);
    aviso = res === "ok" ? `§aGravado: ${nomeDe(o.id, o.nivel)}.` : res;
  }
}

// ---------------- limite da mesa e da bigorna ----------------
type Oficina = "mesa" | "bigorna";
interface Sessao {
  tipo: Oficina;
  pos: Vector3;
  dim: string;
  desde: number;
  nivel: number;
  gastou: boolean;
  antes: ItemStack[];
}
const sessoes = new Map<string, Sessao>();
const OFICINAS: Record<string, Oficina> = { "minecraft:enchanting_table": "mesa", "minecraft:anvil": "bigorna", "minecraft:chipped_anvil": "bigorna", "minecraft:damaged_anvil": "bigorna" };
const VESTES = [EquipmentSlot.Head, EquipmentSlot.Chest, EquipmentSlot.Legs, EquipmentSlot.Feet, EquipmentSlot.Offhand];

interface Posto {
  item: ItemStack;
  poe: (i: ItemStack) => void;
}
function postos(p: Player): Posto[] {
  const out: Posto[] = [];
  const c = mochila(p);
  for (let i = 0; i < c.size; i++) {
    const item = c.getItem(i);
    if (item) out.push({ item, poe: (x) => c.setItem(i, x) });
  }
  const eq = p.getComponent("minecraft:equippable");
  for (const s of VESTES) {
    const item = eq?.getEquipment(s);
    if (item) out.push({ item, poe: (x) => void eq!.setEquipment(s, x) });
  }
  return out;
}

export function abreOficina(p: Player, tipo: Oficina, pos: Vector3) {
  sessoes.set(p.id, { tipo, pos, dim: p.dimension.id, desde: system.currentTick, nivel: p.level, gastou: false, antes: postos(p).map((x) => x.item) });
  p.onScreenDisplay.setActionBar(
    tipo === "mesa" ? "§dA mesa sustenta até o nível III. §7Acima disso, o Encantador do Santuário." : "§dJuntar dois níveis III não passa de III. §7Acima disso, o Encantador do Santuário."
  );
}

const livros = (id: string) => (id === "minecraft:enchanted_book" ? "minecraft:book" : id);
const semEncanto = (lista: ItemStack[], tipo: string) => lista.reduce((n, i) => n + (livros(i.typeId) === tipo && !encantosDoItem(i).length ? i.amount : 0), 0);
const comEncanto = (lista: ItemStack[], id: string, nivel: number) => lista.filter((i) => encantosDoItem(i).some((e) => curto(e.type.id) === id && e.level === nivel)).length;

/** olha o que nasceu desde que a oficina foi aberta e corta o que passou do limite */
function confere(p: Player, s: Sessao) {
  if (p.level < s.nivel) s.gastou = true;
  s.nivel = p.level;
  if (!s.gastou) return; // mesa e bigorna cobram níveis: sem cobrança, nada nasceu ali
  const agora = postos(p);
  const itens = agora.map((x) => x.item);
  const velhos = new Map<string, number>();
  for (const i of s.antes) velhos.set(assinatura(i), (velhos.get(assinatura(i)) ?? 0) + 1);
  const novos = agora.filter(({ item }) => {
    const k = assinatura(item), n = velhos.get(k) ?? 0;
    if (n > 0) velhos.set(k, n - 1);
    return n <= 0 && encantosDoItem(item).length > 0;
  });
  if (!novos.length) return; // o item ainda está na janela ou no cursor
  for (const posto of novos) corta(p, s, posto, itens);
  s.gastou = false;
  s.antes = postos(p).map((x) => x.item);
}

function corta(p: Player, s: Sessao, posto: Posto, itens: ItemStack[]) {
  const item = posto.item;
  // na mesa, um item sem encanto precisa ter virado este; senão ele veio de outro lugar
  if (s.tipo === "mesa" && semEncanto(itens, livros(item.typeId)) >= semEncanto(s.antes, livros(item.typeId))) return;
  const excesso = encantosDoItem(item).filter((e) => {
    const id = curto(e.type.id);
    if (e.level <= TETO_MESA) return false;
    if (s.tipo === "mesa") return true;
    // na bigorna só conta a soma: dois do nível anterior sumiram. Livro ou item que já vinha alto passa direto
    return comEncanto(s.antes, id, e.level - 1) - comEncanto(itens, id, e.level - 1) >= 2;
  });
  if (!excesso.length) return;
  try {
    const novo = item.clone();
    const en = novo.getComponent("minecraft:enchantable")!;
    const sobras: ItemStack[] = [];
    const nomes: string[] = [];
    for (const e of excesso) {
      const id = curto(e.type.id);
      const teto = s.tipo === "mesa" ? TETO_MESA : e.level - 1;
      const tipo = new EnchantmentType(id);
      en.removeEnchantment(tipo);
      en.addEnchantment({ type: tipo, level: teto });
      nomes.push(nomeDe(id, teto));
      if (s.tipo === "bigorna") {
        // a metade que a soma consumiu volta em livro; se o livro não puder ser feito, o corte inteiro é abandonado
        const livro = new ItemStack("minecraft:enchanted_book", 1);
        livro.getComponent("minecraft:enchantable")!.addEnchantment({ type: tipo, level: teto });
        sobras.push(livro);
      }
    }
    posto.poe(novo);
    for (const livro of sobras) {
      const resto = mochila(p).addItem(livro);
      if (resto) p.dimension.spawnItem(resto, p.location);
    }
    msg(
      p,
      s.tipo === "mesa"
        ? `§dA mesa não sustenta além do nível III: ficou ${nomes.join(", ")}. §7Quem grava mais fundo é o Encantador, no Santuário.`
        : `§dA bigorna não passa do nível III ao juntar: ficou ${nomes.join(", ")}, e a outra metade voltou em livro. §7Procure o Encantador, no Santuário.`
    );
  } catch (e) {
    log("encantador: limite", s.tipo, item.typeId, String(e), (e as Error)?.stack ?? "");
  }
}

function vigia(p: Player) {
  const s = sessoes.get(p.id);
  if (!s) return;
  const l = p.location;
  const longe = p.dimension.id !== s.dim || Math.hypot(l.x - s.pos.x, l.y - s.pos.y, l.z - s.pos.z) > 9;
  if (longe || system.currentTick - s.desde > 2400 || (health(p)?.currentValue ?? 0) <= 0) return void sessoes.delete(p.id);
  if (p.getGameMode() !== GameMode.Creative) confere(p, s);
}

let ligado = false;
export function startEncantador() {
  if (ligado) return;
  ligado = true;
  world.beforeEvents.playerInteractWithBlock.subscribe((ev) => {
    if (!ev.isFirstEvent) return;
    const p = ev.player, b: Block = ev.block;
    const tipo = OFICINAS[b.typeId], pos = b.location;
    // outro bloco (baú, pedra de amolar...) encerra a vigia: o que vier dali não é da mesa
    system.run(() => {
      try {
        if (!p.isValid) return;
        vigia(p);
        if (tipo) abreOficina(p, tipo, pos);
        else sessoes.delete(p.id);
      } catch (e) {
        log("encantador: abrir", String(e));
      }
    });
  });
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    const p = ev.player;
    system.run(() => sessoes.delete(p.id));
  });
  world.afterEvents.playerLeave.subscribe((ev) => void sessoes.delete(ev.playerId));
  system.runInterval(() => {
    for (const p of world.getAllPlayers())
      try {
        vigia(p);
      } catch (e) {
        log("encantador: vigia", String(e));
        sessoes.delete(p.id);
      }
  }, 4);
}
export const encantadorTeste = { vigia, aberta: (p: Player) => sessoes.has(p.id), fecha: (p: Player) => void sessoes.delete(p.id) };
