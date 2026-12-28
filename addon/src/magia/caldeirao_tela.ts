/** A janela do caldeirão: escolher três ingredientes da mochila, ou refazer uma receita conhecida. Mostra propriedades, nunca a receita. */
import { Player, system, world } from "@minecraft/server";
import { log, msg } from "../core/util";
import { Janela } from "../ui/janela";
import { INGREDIENTES, Ingrediente, NOME_PROP, RECEITAS } from "./alquimia_dados";
import { Panela, aoMexer, caldeiraoTeste, caldo, corDe, daPara, impede, larga, mistura, nivel, nomePreparo, ocupa, quantos, refaz, saber } from "./caldeirao";

const ICONE: Record<string, string> = {
  coal: "items/coal", gunpowder: "items/gunpowder", sugar: "items/sugar", apple: "items/apple", brown_mushroom: "blocks/mushroom_brown", red_mushroom: "blocks/mushroom_red",
  spider_eye: "items/spider_eye", snowball: "items/snowball", ink_sac: "items/dye_powder_black", sweet_berries: "items/sweet_berries", rotten_flesh: "items/rotten_flesh",
  redstone: "items/redstone_dust", kelp: "items/kelp", feather: "items/feather", glowstone_dust: "items/glowstone_dust", blaze_powder: "items/blaze_powder", magma_cream: "items/magma_cream",
  glow_berries: "items/glow_berries", prismarine_crystals: "items/prismarine_crystals", amethyst_shard: "items/amethyst_shard", phantom_membrane: "items/phantom_membrane",
  ender_pearl: "items/ender_pearl", ghast_tear: "items/ghast_tear", slime_ball: "items/slimeball", echo_shard: "items/echo_shard",
};
const icone = (id: string) => {
  const i = ICONE[id.replace("minecraft:", "")];
  return i ? `textures/${i}` : id.startsWith("fendas:") ? `textures/items/${id.slice(7)}` : undefined;
};
export const propriedades = (p: Player, g: Ingrediente) => (saber(p).ing.includes(g.id) ? g.props.map((q) => NOME_PROP[q]).join(", ") : "?, ?");

/** o que a janela mostra e o que a pessoa escolheu; -1 = fechou */
export type Mostra = (titulo: string, corpo: string, botoes: [string, string?][], foco?: number) => Promise<number>;
const janela = (p: Player): Mostra => async (titulo, corpo, botoes, foco) => {
  const j = new Janela().compacta().title(titulo).body(corpo).foco(foco);
  for (const [t, i] of botoes) j.button(t, i);
  const r = await j.show(p);
  return r.canceled || r.selection === undefined ? -1 : r.selection;
};

const aberta = new Set<string>();
export const QUANTIDADES = [1, 5, 64];

async function receitas(p: Player, k: Panela, mostra: Mostra, estado: { q: number }): Promise<boolean> {
  let foco: number | undefined;
  for (;;) {
    if (!p.isValid) return false;
    const conhecidas = Object.keys(RECEITAS).filter((id) => saber(p).rec[id]);
    const n = QUANTIDADES[estado.q];
    const botoes: [string, string?][] = [
      [`Quantidade: §e${n === 64 ? "tudo" : n}§r §7(trocar)`],
      ...conhecidas.map((id): [string] => {
        const d = daPara(p, id);
        return [`${nomePreparo(id)} §7· ${d ? `§2dá para ${d}` : "§4falta"}`];
      }),
      ["§7Voltar"],
    ];
    const r = await mostra("Receitas conhecidas", conhecidas.length ? "§7Um toque prepara. A anotação completa está no Diário." : "§7Nenhuma receita ainda. Misture e descubra.", botoes, foco);
    if (r < 0 || !p.isValid) return false;
    if (r === botoes.length - 1) return true;
    foco = r;
    if (r === 0) estado.q = (estado.q + 1) % QUANTIDADES.length;
    else if (typeof refaz(p, k, conhecidas[r - 1], n) === "number") return false;
    else if (impede(p, k)) return false;
  }
}

/** `mostra` só é trocada nos testes: jogador simulado não responde formulário */
export async function abreCaldeirao(p: Player, k: Panela, mostra: Mostra = janela(p)): Promise<void> {
  const pid = p.id;
  if (aberta.has(pid)) return;
  if (!ocupa(p, k)) return void p.onScreenDisplay.setActionBar("§7Outra pessoa está mexendo neste caldeirão.");
  aberta.add(pid);
  const escolha: string[] = [];
  const estado = { q: 0 };
  // o caldo toma a cor do que está sendo escolhido, e quem estiver perto vê
  const fogo = system.runInterval(() => {
    try {
      if (escolha.length) caldo(k, corDe(escolha));
    } catch (e) {
      log("alquimia: caldo", String(e));
    }
  }, 10);
  try {
    let foco: number | undefined;
    for (;;) {
      if (!p.isValid) return;
      const nao = impede(p, k);
      if (nao) return msg(p, `§c${nao}`);
      ocupa(p, k);
      for (let i = escolha.length - 1; i >= 0; i--) if (!quantos(p, escolha[i])) escolha.splice(i, 1);
      const tem = INGREDIENTES.filter((g) => quantos(p, g.id));
      const nomes = escolha.map((id) => {
        const g = INGREDIENTES.find((x) => x.id === id)!;
        return `§f${g.nome}§7: ${propriedades(p, g)}`;
      });
      const corpo = `§7Alquimia nível ${nivel(p)}. Escolha três.\n${nomes.length ? nomes.join("\n") : tem.length ? "§8A água ferve, à espera." : "§8Você não tem nada que sirva na mochila."}`;
      const botoes: [string, string?][] = [
        [escolha.length === 3 ? "§aMisturar" : `§7Misturar (${escolha.length} de 3)`],
        ["Receitas conhecidas"],
        ...tem.map((g): [string, string?] => [`${escolha.includes(g.id) ? "§e> " : ""}${g.nome} §7x${quantos(p, g.id)} · ${propriedades(p, g)}`, icone(g.id)]),
        ["§7Fechar"],
      ];
      const r = await mostra("Caldeirão", corpo, botoes, foco);
      if (r < 0 || r >= botoes.length - 1 || !p.isValid) return;
      foco = r;
      if (r === 0) {
        if (escolha.length === 3) return void mistura(p, k, escolha);
      } else if (r === 1) {
        if (!(await receitas(p, k, mostra, estado))) return;
      } else {
        const id = tem[r - 2].id;
        const i = escolha.indexOf(id);
        if (i >= 0) escolha.splice(i, 1);
        else if (escolha.length < 3) escolha.push(id);
        else p.onScreenDisplay.setActionBar("§7Já são três. Toque num escolhido para tirar.");
        if (escolha.length === 3 && i < 0) foco = 0;
      }
    }
  } catch (e) {
    log("alquimia: janela interrompida", String(e));
  } finally {
    system.clearRun(fogo);
    aberta.delete(pid);
    // se a panela está fervendo, o prazo curto da fervura a solta
    if (!fervendo(k, pid)) larga(pid, k);
  }
}
const fervendo = (k: Panela, pid: string) => {
  const d = caldeiraoTeste.donos.get(`${k.dim.id}:${k.pos.x},${k.pos.y},${k.pos.z}`);
  return !!d && d.quem === pid && d.ate - system.currentTick <= 70;
};
aoMexer.abre = (p, k) => void abreCaldeirao(p, k);
// quem sai com a janela aberta pode voltar e abrir de novo
world.afterEvents.playerLeave.subscribe((ev) => aberta.delete(ev.playerId));
export const telaTeste = { aberta };
