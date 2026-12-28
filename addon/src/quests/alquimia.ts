// O alquimista e a guardiã do círculo: falas, a lojinha e um pedido de cada um, e as lições montadas no lugar de verdade.
// Vendem coisas, poções e ingredientes; magia não se compra. O morador e a obra ficam em world/alq.ts.
import { Player, system, world } from "@minecraft/server";
import { CONQUISTA } from "../build/fontes";
import { isOverworld, log, msg, rand } from "../core/util";
import { RETRATOS, conversa } from "../ui/dialogo";
import { countItem } from "../ui/menu";
import { IdLugar, Ponto, Sitio, TAG_LUGAR, poeFalando, pontoNoMundo, prontos } from "../world/alq";
import { CASA_ALQ, CIRCULO } from "../world/alq_dados";
import { Artigo, PENA, abreLoja, item, pocao } from "./bruxas";
import { CHAINS, chainState, registerChain, startChain, tryCollectTurnIn } from "./chains";
import { conversaReceita, topicoReceita } from "./alquimia_favores";
import { Onde, Voz, conversaLicoes, licoesEm } from "./ensino";
import { Missao, MISSOES, Opcoes } from "./etapas";
import { colher } from "./moldes/colher";
import { mudar } from "./moldes/mudar";

export const LOJAS_DE_ENSINO: Record<IdLugar, () => Artigo[]> = {
  alquimista: () => [
    pocao("Poção de Cura Menor", "cura_1", { penas: 2 }),
    pocao("Poção de Cura", "cura_2", { penas: 4 }),
    pocao("Poção de Mana", "mana", { penas: 3 }),
    item("Fungo do Nether", "minecraft:nether_wart", 4, "items/nether_wart", { penas: 2 }, "Cultivado num vaso, contra a vontade dele."),
    item("Pó de Pedra Luminosa", "minecraft:glowstone_dust", 3, "items/glowstone_dust", { penas: 2 }, "Guardado longe da janela."),
    item("Pó de Redstone", "minecraft:redstone", 4, "items/redstone_dust", { penas: 1 }, "Faz uma mistura durar mais."),
    item("Frasco de Vidro", "minecraft:glass_bottle", 3, "items/potion_bottle_empty", { penas: 1 }, "Lavado. Quase sempre."),
  ],
  circulo_druida: () => [
    pocao("Poção de Cura Menor", "cura_1", { penas: 2 }),
    pocao("Poção de Fôlego", "folego", { penas: 2 }),
    item("Farinha de Osso", "minecraft:bone_meal", 8, "items/dye_powder_white", { penas: 1 }, "O que a terra devolve, volta para a terra."),
    item("Muda de Carvalho", "minecraft:oak_sapling", 3, "blocks/sapling_oak", { penas: 1 }, "Filha de uma árvore que viu muita coisa."),
    item("Muda de Bétula", "minecraft:birch_sapling", 3, "blocks/sapling_birch", { penas: 1 }, "Cresce depressa e reclama pouco."),
    item("Bagas Doces", "minecraft:sweet_berries", 6, "items/sweet_berries", { penas: 1 }, "Colhidas no canteiro do outono."),
    item("Pote de Mel", "minecraft:honey_bottle", 1, "items/honey_bottle", { penas: 2 }, "As abelhas deram. Ela perguntou antes."),
  ],
};

export interface Morador {
  id: string;
  titulo: string;
  lugar: string;
  falas: string[];
  pedido: string;
  fim: string;
  aceitar: string;
  item: string;
  need: number;
  texto: string;
  voz: Voz & { botao: string };
}
export const MORADORES: Record<IdLugar, Morador> = {
  alquimista: {
    id: "ensino_silverio",
    titulo: "Cana para o Silvério",
    lugar: "à casa alquímica",
    falas: [
      "...Não pise na samambaia. Ela lembra.",
      "Gente fala muito. Planta só fala quando precisa.",
      "Se a fumaça sair rosa, está tudo bem. Se sair azul, não sei.",
      "Queimei a mão de novo. A esquerda. Ela já está acostumada.",
    ],
    pedido: "\"Cana. Oito. A roda precisa de calço e eu não saio de perto do fogo.\"",
    fim: "\"Oito. Boas, firmes.\" Ele demora um pouco. \"...Obrigado.\"",
    aceitar: "Eu busco a cana",
    item: "minecraft:sugar_cane",
    need: 8,
    texto: "Leve oito canas-de-açúcar ao Silvério, na casa alquímica.",
    voz: {
      botao: "Pode me ensinar?",
      oi: "\"Ensinar.\" Ele pensa. \"Está bem. Olhe mais, pergunte menos.\"",
      nada: "\"Não sobrou. O resto ainda está fermentando.\"",
      cedo: "\"Ainda não. Você queimaria.\"",
      vai: "§7\"Devagar. Planta nenhuma tem pressa.\"",
    },
  },
  circulo_druida: {
    id: "ensino_aroeira",
    titulo: "O canteiro da Aroeira",
    lugar: "ao círculo druida",
    falas: [
      "Sente um pouco. A árvore gosta de visita que não corre.",
      "Aqui é primavera de um lado e inverno do outro. A gente se acostuma, ela não.",
      "Antes de cortar um galho, pergunte. Ela demora, mas responde.",
      "Guardo este círculo desde que as folhas de lá eram verdes. Ou desde ontem. Aqui dá no mesmo.",
    ],
    pedido: "\"O canteiro do inverno está fraco. Oito punhados de farinha de osso, que eu cuido do resto.\"",
    fim: "\"Obrigada. Na primavera que vem, e ela é logo ali, alguma coisa vai brotar com o seu nome.\"",
    aceitar: "Eu trago a farinha",
    item: "minecraft:bone_meal",
    need: 8,
    texto: "Leve oito farinhas de osso a Aroeira, no círculo druida.",
    voz: {
      botao: "Me ensina o que a árvore sabe?",
      oi: "\"Eu ensino. Quem aprende é você; a árvore só assiste.\"",
      nada: "\"Por agora, é tudo. Volte quando mudar a estação.\"",
      cedo: "\"Essa semente ainda não pega em você.\"",
      vai: "§7\"Respire com o lugar. E vá.\"",
    },
  },
};

for (const m of Object.values(MORADORES))
  registerChain({
    id: m.id,
    title: m.titulo,
    lugar: m.lugar,
    steps: [{ type: "collect", text: m.texto, item: m.item, need: m.need }],
    rewardXp: 80,
    rewardItems: [[PENA, 8], ["fendas:pocao_cura_2", 1]],
  });

// ---------------- as lições no lugar de verdade ----------------
interface NoLugar {
  /** onde se começa, a partir do centro da obra */
  base: Ponto;
  /** para onde a cena se abre */
  f: { x: number; z: number };
  molde?: () => Missao["molde"];
}
const AMOSTRAS = [{ d: 1, w: 2 }, { d: 1, w: -2 }, { d: 4, w: 0 }];
const caldeirao = CASA_ALQ.caldeirao;
/** dois passos antes do caldeirão da sala: as três amostras ficam fora do tapete, em volta dele */
const NO_CALDEIRAO = { base: { dx: caldeirao.dx, dy: caldeirao.dy, dz: caldeirao.dz - 2 }, f: { x: 0, z: 1 } };
const naSala = (texto: string, como: "abaixar" | "lancar", rodadas: Parameters<typeof colher>[0]["rodadas"]) => () =>
  colher({ texto, como, lugares: AMOSTRAS, caldeirao: { d: 2, w: 0 }, rodadas });

const fogo = (w: number) => ({ d: 1, w, nome: "Fogareiro", bloco: "minecraft:campfire", depois: "minecraft:campfire", depoisEstados: { extinguished: true } });
const vaso = (w: number) => ({ d: 1, w, nome: "Vaso seco", bloco: "minecraft:coarse_dirt", depois: "minecraft:moss_block", apos: 3 });
const horta = (w: number) => ({ d: 5, w, nome: "Canteiro", bloco: "minecraft:coarse_dirt", depois: "minecraft:moss_block", apos: 1, vezes: 2 });

/** o meio da clareira do círculo */
const centro = CIRCULO.licao.centro;
export const NO_LUGAR: Record<string, NoLugar> = {
  trocar_material: { ...NO_CALDEIRAO, molde: naSala("Abaixe junto da amostra certa para pegar, e junto do caldeirão do Silvério para pôr.", "abaixar", [
    { pede: "Pedra que nunca viu sol.", opcoes: [{ bloco: "minecraft:cobblestone", coberta: true }, { bloco: "minecraft:cobblestone" }, { bloco: "minecraft:cobblestone" }] },
    { pede: "Terra que ainda guarda a água.", opcoes: [{ bloco: "minecraft:mud" }, { bloco: "minecraft:coarse_dirt" }, { bloco: "minecraft:sand" }] },
    { pede: "A lenha mais escura da mesa.", opcoes: [{ bloco: "minecraft:dark_oak_planks" }, { bloco: "minecraft:birch_planks" }, { bloco: "minecraft:oak_planks" }] },
  ]) },
  arma_mudada: { ...NO_CALDEIRAO, molde: naSala("Arma numa mão, cajado na outra: lance junto da amostra certa e depois no caldeirão.", "lancar", [
    { pede: "Primeiro o que queima.", opcoes: [{ bloco: "minecraft:magma" }, { bloco: "minecraft:blue_ice" }, { bloco: "minecraft:lightning_rod" }] },
    { pede: "Agora o que endurece de frio.", opcoes: [{ bloco: "minecraft:blue_ice" }, { bloco: "minecraft:magma" }, { bloco: "minecraft:lightning_rod" }] },
    { pede: "Por fim o que chama o trovão.", opcoes: [{ bloco: "minecraft:lightning_rod" }, { bloco: "minecraft:magma" }, { bloco: "minecraft:blue_ice" }] },
  ]) },
  // no corredor da estufa, entre as plantas: fogareiros de um lado, vasos do outro
  chuva_mansa: {
    base: CASA_ALQ.estufa,
    f: { x: 1, z: 0 },
    molde: () => mudar({ modo: "pecas", texto: "Na estufa: com a Chuva Mansa, apague os três fogareiros; depois regue os dois vasos secos.", alcance: 8, graus: 14, itens: [fogo(-3), fogo(-2), fogo(-1), vaso(1), vaso(2)] }),
  },
  // de costas para a árvore, na beira do espelho d'água: a água do verão na frente, o canteiro do inverno logo depois
  mare: {
    base: { dx: CIRCULO.agua_verao.dx, dy: CIRCULO.agua_verao.dy + 1, dz: CIRCULO.agua_verao.dz - 2 },
    f: { x: 0, z: 1 },
    molde: () => mudar({ modo: "pecas", texto: "Solte a Maré na água do verão; depois corra a água nos canteiros secos do inverno.", alcance: 10, graus: 14, continua: true, itens: [
      { d: 2, w: 0, y: -1, nome: "Água do verão", bloco: "minecraft:water", depois: "minecraft:water" }, horta(-2), horta(0), horta(2),
    ] }),
  },
  raizes_vivas: { base: { dx: centro.dx, dy: centro.dy, dz: centro.dz + 5 }, f: { x: 0, z: -1 } },
  sementes_travessas: { base: { dx: centro.dx, dy: centro.dy, dz: centro.dz + 5 }, f: { x: 0, z: -1 } },
  dom_vida: { base: { dx: centro.dx, dy: centro.dy, dz: centro.dz - 5 }, f: { x: 0, z: 1 } },
};
const prontas = new Map<string, Missao>();
/** a lição montada nos pontos deste lugar; undefined = sem ponto próprio (procura espaço em volta) */
export function noLugar(s: Sitio, id: string): Partial<Opcoes> | undefined {
  const k = NO_LUGAR[id];
  if (!k) return undefined;
  const base = pontoNoMundo(s.center, k.base);
  let missao = prontas.get(id);
  if (!missao && k.molde) prontas.set(id, (missao = { ...MISSOES.get(id)!, molde: k.molde() }));
  return { origem: { x: base.x + 0.5, y: base.y, z: base.z + 0.5 }, missao, quadro: { base, f: k.f, s: { x: -k.f.z || 0, z: k.f.x } } };
}
export function lugarDaLicao(s: Sitio): Onde {
  const de = pontoNoMundo(s.center, s.lugar.entrada);
  // sem ponto próprio, a cena se abre no terreiro da chegada, virada para fora
  return { key: `ensino:${s.key}`, origem: { x: de.x + 0.5, y: de.y, z: de.z - 1.5 }, frente: { x: 0, z: -1 }, noLugar: (id) => noLugar(s, id) };
}

// ---------------- conversa ----------------
export type Mostra = (fala: string, respostas: string[]) => Promise<number>;
const falando = new Set<string>();

/** `mostra` só é trocada nos testes: jogador simulado não responde formulário */
export async function falaComMorador(p: Player, s: Sitio, mostra?: Mostra): Promise<void> {
  if (falando.has(p.id)) return;
  const pid = p.id;
  falando.add(pid);
  try {
    const m: Mostra = mostra ?? ((fala, resp) => {
      poeFalando(s.key);
      return conversa(p, s.lugar.morador, fala, resp, RETRATOS[s.lugar.id]);
    });
    const d = MORADORES[s.lugar.id];
    let fala = `"${rand.pick(d.falas)}"`;
    for (;;) {
      if (!p.isValid) return;
      poeFalando(s.key);
      const st = chainState(p, d.id);
      const def = CHAINS.get(d.id)!;
      const step = def.steps[0];
      const entrega = st && !st.done && countItem(p, step.item!) >= (step.need ?? 1);
      const assunto = st?.done ? undefined : !st ? "Precisa de alguma coisa?" : entrega ? `Entregar (${step.need})` : "Sobre o pedido";
      const licao = CONQUISTA.ligada ? [d.voz.botao] : [];
      const receita = topicoReceita(p, s.lugar.id);
      const opcoes = ["Ver o que você tem", ...(assunto ? [assunto] : []), ...licao, ...(receita ? [receita] : []), "§7Até mais"];
      const r = await m(fala, opcoes);
      if (r < 0 || !p.isValid) return;
      if (receita && opcoes[r] === receita) {
        const volta = await conversaReceita(p, s.lugar.id, m, pontoNoMundo(s.center, s.lugar.entrada));
        if (volta === undefined) return;
        fala = volta;
        continue;
      }
      if (licao.length && r === (assunto ? 2 : 1)) {
        if (await conversaLicoes(p, m, () => licoesEm(p, [s.lugar.id]), d.voz, lugarDaLicao(s))) return;
        continue;
      }
      if (r === 0) {
        if (mostra) return;
        return void (await abreLoja(p, s.lugar.morador, LOJAS_DE_ENSINO[s.lugar.id]()));
      }
      if (!assunto || r !== 1) return;
      if (!st) {
        if ((await m(d.pedido, [d.aceitar, "§7Agora não"])) !== 0 || !p.isValid) return;
        startChain(p, d.id, pontoNoMundo(s.center, s.lugar.entrada));
        fala = "\"Está bem.\"";
      } else if (entrega) {
        tryCollectTurnIn(p, d.id);
        if (chainState(p, d.id)!.done) fala = d.fim;
      } else fala = `§7Você tem ${countItem(p, step.item!)} de ${step.need}.§r\n\n${d.pedido}`;
    }
  } catch (e) {
    log("ensino: conversa interrompida", String(e));
    if (p.isValid) msg(p, "§7A conversa se perdeu. Fale de novo.");
  } finally {
    falando.delete(pid);
  }
}

export function startAlquimia() {
  world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
    const tag = ev.target.getTags().find((t) => t.startsWith(TAG_LUGAR));
    if (!tag) return;
    ev.cancel = true;
    const p = ev.player,
      key = tag.slice(TAG_LUGAR.length);
    system.run(() => {
      const s = prontos().find((q) => q.key === key);
      if (s && p.isValid && isOverworld(p.dimension)) void falaComMorador(p, s);
    });
  });
}