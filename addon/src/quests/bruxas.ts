// As moradoras das casas de bruxa: falas, a lojinha de cada uma e um pedido por moradora (quests/chains.ts).
// Zulmira e Taboa cobram penas. A Vó Candeia cobra um pouco de vida, avisa antes, atende poucas vezes por dia
// e nunca deixa ninguém com menos de dois corações.
import { ItemStack, Player, system, world } from "@minecraft/server";
import { worldGet, worldSet } from "../core/data";
import { isOverworld, log, msg, rand } from "../core/util";
import { CONQUISTA, Destino } from "../build/fontes";
import { SKILLS } from "../build/memory";
import { Onde, Voz, conversaLicoes, licoesEm } from "./ensino";
import { ondeAprende } from "../magia/onde_aprende";
import { RETRATOS, conversa } from "../ui/dialogo";
import { ficha } from "../ui/ficha";
import { Janela } from "../ui/janela";
import { countItem, takeItem, vende } from "../ui/menu";
import { PLANTAS } from "../world/casas_bruxa_dados";
import { rumoDe } from "./rumo";
import { IdCasa, Sitio, TAG_CASA, casasProntas, pontoNoMundo, poeFalando } from "../world/casas_bruxa";
import { CHAINS, chainState, registerChain, startChain, tryCollectTurnIn } from "./chains";
import { conversaTrinco, startPassaroMissao, topicoTrinco } from "./passaro_missao";
import { conversaReceita, topicoReceita } from "./alquimia_favores";

export const PENA = "fendas:pena_celeste";
/** quantas compras por vida a Vó Candeia faz por dia, com cada jogador */
export const VELAS_POR_DIA = 3;
/** a vida nunca desce disto ao pagar (dois corações) */
export const VIDA_MINIMA = 4;

export interface Artigo {
  nome: string;
  icone: string;
  /** o que a ficha mostra: id de item ou "skill:<id>" */
  ficha: string;
  sobre?: string;
  /** em penas; quem cobra vida usa `parte` (fração da vida máxima) */
  penas?: number;
  parte?: number;
  entrega: () => ItemStack;
}
export const item = (nome: string, id: string, n: number, icone: string, preco: { penas?: number; parte?: number }, sobre = ""): Artigo => ({
  nome: n > 1 ? `${nome} (${n})` : nome,
  icone: `textures/${icone}`,
  ficha: id,
  sobre,
  ...preco,
  entrega: () => new ItemStack(id, n),
});
export const pocao = (nome: string, t: string, preco: { penas?: number; parte?: number }) => item(nome, `fendas:pocao_${t}`, 1, `items/pocao_${t}`, preco);

/** magias da linha da Bruxa (encantamentos) que o Mercador do Santuário também vende, ao mesmo preço */
export const magiasDaBruxa = () => Object.keys(SKILLS).filter((id) => SKILLS[id].school === "encantamento" && !SKILLS[id].art && ondeAprende(id) === "mercador");

export const LOJAS: Record<IdCasa, () => Artigo[]> = {
  torta: () => [
    ...magiasDaBruxa().map((id): Artigo => {
      const [nome, penas, icone, entrega] = vende(id);
      return { nome, penas, icone, entrega, ficha: "skill:" + id };
    }),
    pocao("Poção de Mana", "mana", { penas: 3 }),
    item("Frasco de Vidro", "minecraft:glass_bottle", 3, "items/potion_bottle_empty", { penas: 1 }, "Vazio e limpo. Toda poção começa num destes."),
  ],
  palafita: () => [
    pocao("Poção de Cura Menor", "cura_1", { penas: 2 }),
    pocao("Poção de Fôlego", "folego", { penas: 2 }),
    item("Cogumelo Vermelho", "minecraft:red_mushroom", 4, "blocks/mushroom_red", { penas: 1 }, "Colhido na beira da água. Vai na Poção de Cura."),
    item("Cogumelo Marrom", "minecraft:brown_mushroom", 4, "blocks/mushroom_brown", { penas: 1 }, "Colhido debaixo da casa."),
    item("Açúcar", "minecraft:sugar", 4, "items/sugar", { penas: 1 }, "Vai na Poção de Fôlego."),
    item("Maçã", "minecraft:apple", 3, "items/apple", { penas: 1 }, "Vai na Poção de Cura."),
  ],
  // sem poção de cura: pagar vida para receber vida seria de graça
  toco: () => [
    pocao("Poção de Mana", "mana", { parte: 0.25 }),
    pocao("Poção de Fôlego", "folego", { parte: 0.2 }),
    item("Frasco de Vidro", "minecraft:glass_bottle", 3, "items/potion_bottle_empty", { parte: 0.1 }, "Vazio e limpo. Toda poção começa num destes."),
    item("Cogumelo Vermelho", "minecraft:red_mushroom", 4, "blocks/mushroom_red", { parte: 0.1 }, "Do toco mesmo."),
    item("Pepita de Ouro", "minecraft:gold_nugget", 4, "items/gold_nugget", { parte: 0.2 }, "Vai na Poção de Cura Maior."),
    item("Pó de Pedra Luminosa", "minecraft:glowstone_dust", 3, "items/glowstone_dust", { parte: 0.2 }, "Brilha no escuro. A Vó guarda num pote."),
  ],
};

// ---------------- o preço em vida ----------------
type Vida = { currentValue: number; effectiveMax: number; setCurrentValue(v: number): boolean };
const vidaDe = (p: Player) => p.getComponent("minecraft:health") as unknown as Vida;
export const custoEmVida = (p: Player, a: Artigo) => Math.max(1, Math.ceil(vidaDe(p).effectiveMax * (a.parte ?? 0)));
export const coracoes = (pontos: number) => `${String(pontos / 2).replace(".", ",")} ${pontos > 2 ? "corações" : "coração"}`;

const chaveVelas = (s: Sitio) => `bruxa_vela_${s.key}`;
interface Velas {
  d: number;
  n: Record<string, number>;
}
function velas(s: Sitio): Velas {
  const v = worldGet<Velas>(chaveVelas(s), { d: -1, n: {} });
  const d = world.getDay();
  return v.d === d ? v : { d, n: {} };
}
export const velasRestantes = (p: Player, s: Sitio) => VELAS_POR_DIA - (velas(s).n[p.id] ?? 0);

/** por que não dá para comprar agora ("" = dá) */
export function impede(p: Player, s: Sitio | undefined, a: Artigo): string {
  if (a.parte === undefined) {
    const falta = (a.penas ?? 0) - countItem(p, PENA);
    return falta > 0 ? `Faltam ${falta} Penas Celestes.` : "";
  }
  if (velasRestantes(p, s!) <= 0) return "A Vó não tira mais nada de você hoje. Volte amanhã.";
  return vidaDe(p).currentValue - custoEmVida(p, a) < VIDA_MINIMA ? "Sua vida está baixa demais para pagar isto." : "";
}
/** cobra e entrega; devolve o motivo quando não vende */
export function compra(p: Player, s: Sitio | undefined, a: Artigo): string {
  const nao = impede(p, s, a);
  if (nao) return nao;
  let it: ItemStack;
  try {
    it = a.entrega();
  } catch {
    return "Este item não está à venda."; // nada se cobra por um item que o pacote não tem
  }
  if (a.parte === undefined) {
    if (!takeItem(p, PENA, a.penas ?? 0)) return "Penas insuficientes.";
  } else {
    const custo = custoEmVida(p, a);
    vidaDe(p).setCurrentValue(vidaDe(p).currentValue - custo);
    const v = velas(s!);
    v.n[p.id] = (v.n[p.id] ?? 0) + 1;
    worldSet(chaveVelas(s!), v);
    p.playSound("item.trident.hit", { pitch: 0.6, volume: 0.5 });
  }
  const sobra = p.getComponent("minecraft:inventory")?.container?.addItem(it);
  if (sobra) p.dimension.spawnItem(sobra, p.location);
  return "";
}

/** `s` só é preciso em quem cobra vida (a Vó Candeia) */
export async function abreLoja(p: Player, quem: string, artigos: Artigo[], s?: Sitio) {
  let foco: number | undefined;
  for (;;) {
    if (!p.isValid) return;
    const emVida = s?.casa.id === "toco";
    const penas = countItem(p, PENA);
    const corpo = emVida
      ? `§7Aqui não se paga com penas: se paga com um pouco de vida, que volta com o descanso. Hoje ela ainda faz §e${velasRestantes(p, s!)}§7 de ${VELAS_POR_DIA} trocas com você.`
      : `§7Você tem §e${penas} Penas Celestes§7.`;
    const f = new Janela().foco(foco).title(`Loja de ${quem}`).body(corpo);
    for (const a of artigos) f.button(`${a.nome}\n${impede(p, s, a) ? "§4" : "§2"}${a.parte === undefined ? `${a.penas} penas` : `custa ${coracoes(custoEmVida(p, a))}`}`, a.icone);
    f.button("§7Voltar");
    const r = await f.show(p);
    if (r.canceled || r.selection === undefined || r.selection >= artigos.length || !p.isValid) return;
    foco = r.selection;
    const a = artigos[foco];
    const nao = impede(p, s, a);
    const texto = [a.sobre, a.sobre ? "" : ficha(p, a.ficha)].filter(Boolean).join("\n\n");
    const preco = a.parte === undefined ? `§aComprar por ${a.penas} penas` : `§cPagar com vida: ${coracoes(custoEmVida(p, a))}\n§7Você tem ${coracoes(Math.floor(vidaDe(p).currentValue))}`;
    const j = new Janela().title(a.nome.replace(/ §8.*/, "")).body(texto + (nao ? `\n\n§c${nao}` : ""));
    if (!nao) j.button(preco);
    j.button("§7Voltar à loja");
    const ok = await j.show(p);
    if (ok.canceled || !p.isValid) return;
    if (nao || ok.selection !== 0) continue;
    const erro = compra(p, s, a);
    msg(p, erro ? `§c${erro}` : `§aComprou: ${a.nome.replace(/ §8.*/, "")}`);
  }
}

// ---------------- pedidos ----------------
export interface Pedido {
  id: string;
  falas: string[];
  pedido: string;
  fim: string;
  aceitar: string;
}
export const PEDIDOS: Record<IdCasa, Pedido> = {
  torta: {
    id: "bruxa_zulmira",
    falas: [
      "Entre, e limpe os pés. O chão é torto, mas é limpo.",
      "O corvo disse que vinha gente. Ele erra pouco, e nunca pede desculpa.",
      "Esta casa entorta um dedo a cada inverno. Um dia eu vou dormir de pé.",
    ],
    pedido: "\"Preciso de quatro olhos de aranha. Não me olhe assim: é para a chaminé parar de ranger. Ou para sopa. Ainda não decidi.\"",
    fim: "\"Quatro, e nenhum piscando. Tome, é justo. O corvo queria pagar menos.\"",
    aceitar: "Eu consigo os olhos",
  },
  toco: {
    id: "bruxa_candeia",
    falas: [
      "Sente, se achar onde. Aqui quem paga, paga com um calorzinho do corpo. Volta com o descanso, mas eu aviso antes.",
      "Pena eu não quero: pena não acende. Vida acende. Um tiquinho só, e você diz se quer.",
      "Este toco já foi uma árvore bem maior do que você imagina. Eu cheguei depois que ela caiu.",
    ],
    pedido: "\"Minhas velas estão sem pavio. Traga seis fios de linha, que a vista já não ajuda a fiar.\"",
    fim: "\"Linha boa. Hoje o toco fica aceso até tarde. Tome, e desta vez não lhe tiro nada.\"",
    aceitar: "Eu trago a linha",
  },
  palafita: {
    id: "bruxa_taboa",
    falas: [
      "Cuidado com o terceiro degrau! Brincadeira, está firme. Acho.",
      "Eu penduro lanterna em tudo. Se a água devolve a luz, está tudo bem lá embaixo.",
      "Aprendi a ferver antes de aprender a ler. A colher é quase do meu tamanho.",
    ],
    pedido: "\"Tem aranha tecendo na beira da água, e elas comem meus cogumelos, ou as minhas botas, ainda não sei. Dá um jeito em três?\"",
    fim: "\"Três a menos! Minhas botas agradecem. Eu também, mas as botas primeiro.\"",
    aceitar: "Deixa comigo",
  },
};

registerChain({
  id: PEDIDOS.torta.id,
  title: "Olhos para Zulmira",
  lugar: "à Casa Torta",
  steps: [{ type: "collect", text: "Leve quatro olhos de aranha a Zulmira, na Casa Torta.", item: "minecraft:spider_eye", need: 4 }],
  rewardXp: 80,
  rewardItems: [[PENA, 8], ["fendas:pocao_mana", 1]],
});
registerChain({
  id: PEDIDOS.toco.id,
  title: "Pavios da Vó Candeia",
  lugar: "à Casa do Toco",
  steps: [{ type: "collect", text: "Leve seis linhas à Vó Candeia, na Casa do Toco.", item: "minecraft:string", need: 6 }],
  rewardXp: 80,
  rewardItems: [[PENA, 8], ["fendas:pocao_folego", 1]],
});
registerChain({
  id: PEDIDOS.palafita.id,
  title: "Teias da Taboa",
  lugar: "à Palafita da Taboa",
  steps: [{ type: "kill", text: "Vença três aranhas perto da Palafita da Taboa.", need: 3, spawn: { kind: "aranha_mata", dist: [22, 32], name: "Aranha do Brejo" } }],
  rewardXp: 90,
  rewardItems: [[PENA, 6], ["fendas:pocao_folego", 2]],
});

// ---------------- conversa ----------------
// ---------------- lições (chave CONQUISTA ligada) ----------------
const DESTINO: Record<IdCasa, Destino> = { torta: "casa_torta", toco: "casa_toco", palafita: "palafita" };
export const VOZES: Record<IdCasa, Voz & { botao: string }> = {
  torta: {
    botao: "Me ensina alguma coisa?",
    oi: "\"Ensinar, ensino. Vender não: o corvo gasta tudo em botão.\"",
    nada: "\"Não sobrou nada nesta cabeça que você não tenha levado. Traga chá.\"",
    cedo: "\"Com essa cabeça de vento? Volte depois.\"",
    vai: "§7\"Limpe os pés e preste atenção.\"",
  },
  toco: {
    botao: "A senhora me ensina?",
    oi: "\"Ensino sim, filho do escuro. Sente. Isto não custa pena nem sangue.\"",
    nada: "\"Minhas velas já lhe contaram tudo.\"",
    cedo: "\"Devagar. Essa chama ainda queima você.\"",
    vai: "§7\"Vá devagar. Eu fico de olho.\"",
  },
  palafita: {
    botao: "Tem lição aí?",
    oi: "\"Tenho! Algumas molham, uma baba. Qual?\"",
    nada: "\"Acabou. Ensinei tudo, até o que eu não sabia.\"",
    cedo: "\"Ih, ainda não. Nem o terceiro degrau aguenta você nessa.\"",
    vai: "§7\"Vai lá! Se cair, caia bonito.\"",
  },
};
/** a lição monta do lado de fora, longe da porta; no brejo, sobre um assoalho */
function lugarDaLicao(s: Sitio): Onde {
  const de = pontoNoMundo(s.center, PLANTAS[s.casa.id].entrada);
  return { key: `casa:${s.key}`, origem: { x: de.x + 0.5, y: de.y, z: de.z - 2.5 }, frente: { x: 0, z: -1 } };
}

/** o que a casa ensinava e agora é de outro lugar: a moradora diz para que lado fica */
const MUDOU: Partial<Record<IdCasa, { para: "alquimista" | "circulo_druida"; tipo: string; fala: (onde: string) => string }>> = {
  toco: { para: "alquimista", tipo: "casa_alquimica", fala: (o) => `§7\"Mistura e têmpera é com o Silvério, o das plantas. ${o}.\"` },
  palafita: { para: "circulo_druida", tipo: "circulo_druida", fala: (o) => `§7\"Coisa de raiz e de maré grande é com a Aroeira, da árvore. ${o}.\"` },
};
export function comRumor(p: Player, casa: IdCasa): Voz {
  const v = VOZES[casa],
    m = MUDOU[casa];
  if (!m || !licoesEm(p, [m.para]).length) return v;
  const onde = rumoDe(p, m.tipo);
  if (!onde) return v;
  const extra = `\n\n${m.fala(onde)}`;
  return { ...v, oi: v.oi + extra, nada: v.nada + extra };
}

export type Mostra = (fala: string, respostas: string[]) => Promise<number>;
const falando = new Set<string>();

/** `mostra` só é trocada nos testes: jogador simulado não responde formulário */
export async function falaComBruxa(p: Player, s: Sitio, mostra?: Mostra): Promise<void> {
  if (falando.has(p.id)) return;
  const pid = p.id;
  falando.add(pid);
  try {
    const m: Mostra = mostra ?? ((fala, resp) => {
      poeFalando(s.key);
      return conversa(p, s.casa.moradora, fala, resp, RETRATOS[s.casa.id]);
    });
    const d = PEDIDOS[s.casa.id];
    let fala = `"${rand.pick(d.falas)}"`;
    for (;;) {
      if (!p.isValid) return;
      poeFalando(s.key);
      const st = chainState(p, d.id);
      const def = CHAINS.get(d.id)!;
      const step = def.steps[0];
      const entrega = st && !st.done && step.type === "collect" && countItem(p, step.item!) >= (step.need ?? 1);
      const assunto = st?.done ? undefined : !st ? "Precisa de alguma coisa?" : entrega ? `Entregar (${step.need})` : "Sobre o pedido";
      const licao = CONQUISTA.ligada ? [VOZES[s.casa.id].botao] : [];
      const corvo = s.casa.id === "torta" ? topicoTrinco(p) : undefined;
      const receita = topicoReceita(p, s.casa.id);
      const opcoes = ["Ver o que você tem", ...(assunto ? [assunto] : []), ...licao, ...(corvo ? [corvo] : []), ...(receita ? [receita] : []), "§7Até mais"];
      const r = await m(fala, opcoes);
      if (r < 0 || !p.isValid) return;
      if (receita && opcoes[r] === receita) {
        const volta = await conversaReceita(p, s.casa.id, m, pontoNoMundo(s.center, PLANTAS[s.casa.id].entrada));
        if (volta === undefined) return;
        fala = volta;
        continue;
      }
      if (corvo && r === 1 + (assunto ? 1 : 0) + licao.length) {
        const volta = await conversaTrinco(p, m, pontoNoMundo(s.center, PLANTAS[s.casa.id].entrada));
        if (volta === undefined) return;
        fala = volta;
        continue;
      }
      if (licao.length && r === (assunto ? 2 : 1)) {
        if (await conversaLicoes(p, m, () => licoesEm(p, [DESTINO[s.casa.id]]), comRumor(p, s.casa.id), lugarDaLicao(s))) return;
        continue;
      }
      if (r === 0) {
        if (mostra) return;
        return void (await abreLoja(p, s.casa.moradora, LOJAS[s.casa.id](), s));
      }
      if (!assunto || r !== 1) return;
      if (!st) {
        if ((await m(d.pedido, [d.aceitar, "§7Agora não"])) !== 0 || !p.isValid) return;
        startChain(p, d.id, pontoNoMundo(s.center, PLANTAS[s.casa.id].entrada));
        fala = "\"Combinado, então.\"";
      } else if (entrega) {
        tryCollectTurnIn(p, d.id);
        if (chainState(p, d.id)!.done) fala = d.fim;
      } else if (step.type === "collect") fala = `§7Você tem ${countItem(p, step.item!)} de ${step.need}.§r\n\n${d.pedido}`;
      else fala = `§7Até agora: ${st.have} de ${step.need}. As aranhas aparecem em volta da casa.§r\n\n${d.pedido}`;
      // o pedido de vencer algo paga na hora; o fim é ouvido na volta
      if (chainState(p, d.id)?.done && step.type === "kill") fala = d.fim;
    }
  } catch (e) {
    log("casa de bruxa: conversa interrompida", String(e));
  } finally {
    falando.delete(pid);
  }
}

export function startBruxas() {
  startPassaroMissao();
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    const tag = ev.target.getTags().find((t) => t.startsWith(TAG_CASA));
    if (!tag) return;
    ev.cancel = true;
    const p = ev.player, key = tag.slice(TAG_CASA.length);
    system.run(() => {
      const s = casasProntas().find((q) => q.key === key);
      if (s && p.isValid && isOverworld(p.dimension)) void falaComBruxa(p, s);
    });
  });
}

