// Pistas nas construções: bilhetes e pedras marcadas perto dos baús e das salas de chefe.
// Nada é salvo no mundo: ao chegar perto, o jogo procura a pista no lugar dela e a repõe se faltar. Por isso vale também para
// construções que já existiam. O que cada jogador leu fica em quests/pistas.ts, e o Diário mostra na aba Lugares.
import { Block, Dimension, Player, Vector3, system, world } from "@minecraft/server";
import { distXZ, fxFor, COL, isOverworld, log, sound } from "../core/util";
import { conversa } from "../ui/dialogo";
import { estruturasProntas, marcoPos } from "../world/castles";
import { bossSiteNearXZ } from "../world/dungeons";
import { MARCOS } from "../world/vila_layouts";
import { aprendemJuntos, sabe } from "./pistas";

type Forma = "bilhete" | "marca";
export interface PistaMundo {
  id: string;
  /** nome da construção em art/vilas */
  arte: string;
  /** número do baú, ou a sala do chefe */
  junto: number | "chefe";
  forma: Forma;
  /** ponto próprio, na conta dos marcos, no lugar do baú ou da sala */
  rel?: { dx: number; dy: number; dz: number };
  nome: string;
  texto: string;
}
export const PISTAS_MUNDO: PistaMundo[] = [
  { id: "castelo_ordem", arte: "castelo", junto: 1, forma: "bilhete", nome: "Ordem do dia", texto: "\"Trancar os portões. Por dentro. A quem perguntar do inimigo, responder que ele já chegou.\"\n\nA letra é firme até a última linha. Depois treme." },
  { id: "castelo_carta", arte: "castelo", junto: 2, forma: "bilhete", nome: "Carta que não saiu", texto: "\"Mãe, aqui dentro está tudo bem. O rei dorme no chão do salão, com o ouvido na pedra. Diz que assim escuta melhor. Ninguém pergunta o quê.\"" },
  { id: "castelo_riscos", arte: "castelo", junto: "chefe", forma: "marca", nome: "Quarenta e um riscos", texto: "Quarenta e um riscos na pedra, na altura de quem está no chão. Um para cada dia de cerco, imagino.\n\nProcurei de onde se veria o acampamento inimigo. Ninguém que ficasse aqui olhava para fora." },
  { id: "forte_carta", arte: "forte", junto: 1, forma: "bilhete", nome: "Conversa de sentinela", texto: "\"Passamos pelo castelo de novo. O capitão jura que viu as fogueiras do exército em volta, no ano em que caiu. Eu estava com ele. Não tinha fogueira nenhuma.\"" },
  { id: "acampamento_lista", arte: "acampamento", junto: 0, forma: "bilhete", nome: "Lista de dívidas", texto: "\"Devemos: dois sacos de farinha. Uma cabra. O conserto da cerca. Devolver quando der.\"\n\nA lista começou há três invernos, e alguém ainda a mantém em dia." },
  { id: "torre_conta", arte: "torre_mago", junto: 1, forma: "bilhete", nome: "A conta das estrelas", texto: "\"Sexta noite: 2.114. Sétima noite: 2.113. Refiz a conta.\"\n\nO resto da página é a mesma conta, refeita até acabar a tinta." },
  { id: "torre_fim", arte: "torre_mago", junto: 0, forma: "bilhete", nome: "Última página", texto: "\"Ela não sumiu. Fechou. Esperei a noite inteira, e ela voltou a abrir no mesmo lugar.\n\nParei de contar estrelas. Agora conto o tempo entre uma vez e outra. Está diminuindo.\"" },
  { id: "neve_tampas", arte: "cripta_neve", junto: 0, forma: "marca", nome: "Nomes do avesso", texto: "Os nomes foram gravados no lado de dentro das tampas. Do lado de fora há uma frase só:\n\n\"Para que leiam de onde estão.\"" },
  { id: "afundada_agua", arte: "cripta_afundada", junto: 0, forma: "bilhete", nome: "Relato do coveiro", texto: "\"Cavamos fundo, como pediram. A água veio de baixo e subiu até o joelho. Não estava fria.\"" },
  { id: "templo_mural", arte: "templo_selva", junto: "chefe", forma: "marca", nome: "A roda de pedra", texto: "Um desenho gasto: gente de mãos dadas em volta de um buraco. Pensei que fosse uma dança.\n\nDepois reparei nos calcanhares, fincados no chão. Ninguém dança assim. Assim se segura uma porta." },
  { id: "mina_batidas", arte: "mina_deserto", junto: "chefe", forma: "bilhete", nome: "Último turno", texto: "\"Bati três vezes na parede, para avisar o pessoal do outro túnel. Responderam três vezes.\n\nSó depois lembrei que não existe outro túnel.\"" },
  // 0.16.19
  { id: "voz_pedra", arte: "abadia", junto: 0, rel: { dx: 0, dy: 4, dz: 25 }, forma: "marca", nome: "A pedra do sineiro", texto: "Letras fundas, abertas com a ponta de um ferro:\n\n\"Toquei três. De lá de cima vinham três.\nUma noite vieram duas.\nToquei até o bronze abrir.\"\n\nPor baixo, mais fraco: \"Se alguém ouvir, me responda.\"" },
  { id: "voz_torre", arte: "torre_mago", junto: 2, forma: "bilhete", nome: "Sobre o sino do vale", texto: "\"O homem do sino só toca depois que escurece. Três toques, e no alto uma luz pisca três vezes, com o atraso de quem está muito longe.\n\nNa noite 212 piscou duas. Fiquei esperando a terceira até clarear. Ele também.\"" },
  { id: "voz_castelo", arte: "castelo", junto: 3, forma: "bilhete", nome: "Registro do portão", texto: "\"Pediu passagem um sineiro com um caco de sino nas costas, afiado feito foice. Disse que já tinha tocado para o céu e agora ia ceifar, porque as mãos precisavam de serviço.\n\nMandei seguir. De longe ele ainda parava, de vez em quando, para escutar.\"" },
  { id: "voz_acampamento", arte: "acampamento", junto: 0, forma: "marca", nome: "Riscos na pedra do acampamento", texto: "\"Passou uma fila de lanternas. Perguntei o que procuravam. O terceiro, disseram.\n\nUm deles bateu num ferro e ficou quieto até o som morrer inteiro, e só então bateu de novo. Um dos nossos, por graça, bateu por cima. Foram todos embora na mesma hora, como quem perde a vez.\"" },
  { id: "queixa_serra", arte: "forte", junto: 0, forma: "bilhete", nome: "Queixa de um salteador", texto: "\"Fomos tomar a carroça dos carcereiros, na serra, em plena luz. O grandão da alabarda guarda a porta de uma cela como quem guarda um filho, e diz que só larga para quem souber segurar uma.\n\nAguentei o primeiro golpe na tampa do barril, e o segundo. No terceiro eu corri. Quem segurasse os três e ainda o derrubasse saía dali de porta.\"" },
  { id: "marca_lua", arte: "torre_mago", junto: 0, forma: "marca", nome: "Desenho riscado no alto da torre", texto: "Uma lua partida ao meio. Em volta, miúdo:\n\n\"A outra metade não some. Fica sem quem a segure.\nQuando o céu mostrar só meia, suba aqui, abaixe-se com um escudo no braço e espere.\nOutros também a esperam.\"" },
];
/** quem usa uma pista além de lê-la (quests/guardadas.ts); true = não abre a janela da leitura */
export const aoLerPista: Record<string, (p: Player, pos: Vector3) => boolean> = {};
export const idDiario = (q: PistaMundo) => "lugar:" + q.id;

const chave = (d: Vector3) => `${d.x},${d.y},${d.z}`;
const postas = new Map<string, PistaMundo>();
const SEM_APOIO = /slab|stairs|carpet|chest|torch|lantern|rail|fence|wall|campfire|trapdoor|plate|candle|pot|web|bars|chain|ladder|grass$|fern|bush|flower|snow_layer|vine|leaves|bed$|door|farmland|sand_layer|luz_|bilhete|marca/;
const VAZIO = /^(minecraft:air|minecraft:(short_grass|fern|leaf_litter|deadbush|snow_layer)|fendas:luz_.*)$/;

export function ancora(q: PistaMundo, center: Vector3): Vector3 | undefined {
  if (q.rel) return marcoPos(center, q.rel);
  if (q.junto !== "chefe") {
    const m = MARCOS[q.arte]?.chests[q.junto];
    return m && marcoPos(center, m);
  }
  const m = MARCOS[q.arte]?.boss;
  if (m) return marcoPos(center, m);
  const a = bossSiteNearXZ(center.x, center.z, 100)?.arena;
  return a && { x: Math.floor(a.x), y: Math.floor(a.y), z: Math.floor(a.z) };
}
/** acha a pista que já está ali ou o melhor canto livre; undefined = área ainda não carregada, null = não coube */
function lugar(dim: Dimension, q: PistaMundo, a: Vector3): { b: Block; pronta: boolean } | null | undefined {
  // no salão das masmorras a pista fica junto da parede: o meio é da luta
  const [min, max] = q.junto !== "chefe" ? [1, 4] : MARCOS[q.arte]?.boss ? [3, 7] : [9, 12];
  let melhor: { b: Block; nota: number } | undefined;
  for (let dx = -max; dx <= max; dx++)
    for (let dz = -max; dz <= max; dz++)
      for (const dy of Math.max(Math.abs(dx), Math.abs(dz)) < min ? [] : [0, -1, 1]) {
        const b = dim.getBlock({ x: a.x + dx, y: a.y + dy, z: a.z + dz });
        if (!b) return undefined;
        if (b.typeId === "fendas:" + q.forma && (postas.get(chave(b.location)) ?? q) === q) return { b, pronta: true };
        const d = Math.max(Math.abs(dx), Math.abs(dz));
        if (d < min || !VAZIO.test(b.typeId) || !b.above(1)?.isAir) continue;
        const chao = b.below(1);
        if (!chao || chao.isAir || chao.isLiquid || SEM_APOIO.test(chao.typeId)) continue;
        const lados = [b.north(1), b.south(1), b.east(1), b.west(1)].filter((v) => v && !VAZIO.test(v.typeId)).length;
        if (lados > 2) continue;
        // encostada numa parede, fora da passagem
        const nota = d + Math.abs(dy) * 2 + (lados ? 0 : 5);
        if (!melhor || nota < melhor.nota) melhor = { b, nota };
      }
  return melhor ? { b: melhor.b, pronta: false } : null;
}
const recusadas = new Set<string>();
/** coloca a pista se faltar; devolve onde ela está */
export function garante(dim: Dimension, q: PistaMundo, center: Vector3): Vector3 | undefined {
  const a = ancora(q, center);
  return a && garanteEm(dim, q, a);
}
/** o mesmo, em volta de um ponto dado (histórias) */
export function garanteEm(dim: Dimension, q: PistaMundo, a: Vector3): Vector3 | undefined {
  const k = `${q.id}@${chave(a)}`;
  if (recusadas.has(k)) return undefined;
  const l = lugar(dim, q, a);
  if (l === undefined) return undefined;
  if (l === null) {
    recusadas.add(k);
    log(`pista ${q.id}: não coube perto de`, chave(a));
    return undefined;
  }
  if (!l.pronta) l.b.setType("fendas:" + q.forma);
  postas.set(chave(l.b.location), q);
  return { ...l.b.location };
}
export const marcaPista = (pos: Vector3, q: PistaMundo) => void postas.set(chave(pos), q);
export const soltaPista = (pos: Vector3) => void postas.delete(chave(pos));
export const pistaEm = (pos: Vector3) => postas.get(chave(pos));

export function le(p: Player, pos: Vector3): boolean {
  const q = pistaEm(pos);
  if (!q) return false;
  aprendemJuntos(p, idDiario(q), q.nome);
  if (aoLerPista[q.id]?.(p, pos)) return true;
  sound(p.dimension, q.forma === "bilhete" ? "item.book.page_turn" : "dig.stone", pos, 1, 0.8);
  void conversa(p, q.nome, q.texto, ["Guardar"]).catch(() => {});
  return true;
}

function tick() {
  const locais = estruturasProntas();
  for (const p of world.getAllPlayers()) {
    if (!isOverworld(p.dimension)) continue;
    for (const s of locais) {
      if (distXZ(p.location, s.center) > 110) continue;
      for (const q of PISTAS_MUNDO) {
        if (q.arte !== s.raceId) continue;
        const a = ancora(q, s.center);
        if (!a || distXZ(p.location, a) > 28 || Math.abs(p.location.y - a.y) > 14) continue;
        const pos = garante(p.dimension, q, s.center);
        // só quem ainda não leu vê o brilho
        if (pos && !sabe(p, idDiario(q))) fxFor([p], "fendas:twinkle", { x: pos.x + 0.5, y: pos.y + (q.forma === "marca" ? 1 : 0.35), z: pos.z + 0.5 }, { color: COL.sagrado, count: 3, radius: 0.3 });
      }
    }
  }
}

system.beforeEvents.startup.subscribe((ev) => {
  ev.blockComponentRegistry.registerCustomComponent("fendas:ler", {
    onPlayerInteract: ({ block, player }) => void (player && le(player, block.location)),
  });
});
export function startPistasMundo() {
  system.runInterval(() => {
    try {
      tick();
    } catch (e) {
      log("pistas do mundo falharam", String(e));
    }
  }, 30);
}
