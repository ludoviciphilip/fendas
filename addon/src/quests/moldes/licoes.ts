/**
 * As lições da Academia e da Abadia: molde, configuração, falas e onde montar. A conversa dos Mestres
 * (world/academia_ensino.ts e abadia_ensino.ts) e o comando de teste começam por aqui.
 */
import { Player, Vector3 } from "@minecraft/server";
import { Destino, FONTE } from "../../build/fontes";
import { Molde, MISSOES, iniciar, registraMissao } from "../etapas";
import { achar } from "./achar";
import { ceuSolto } from "./ceu_solto";
import { INICIO_NUVEM, nuvemFujona } from "./nuvem_fujona";
import { SEM_LUGAR } from "./comum";
import { decifrar } from "./decifrar";
import { duelo } from "./duelo";
import { guardar } from "./guardar";
import { imitar } from "./imitar";
import { grimorio, sementesFujonas, sombraTeimosa } from "./licoes_travessas";
import { mudar } from "./mudar";
import { resistir } from "./resistir";
import { ritmo } from "./ritmo";
import { seguir } from "./seguir";
import { travessiaNoAr } from "./travessia";

/** pontos do desenho de cada casa onde a lição costuma caber (relativos ao centro) */
export const ANCORAS = {
  patio: { dx: -1, dy: 20, dz: -5 },
  estufa: { dx: -12, dy: 20, dz: -17 },
  sala: { dx: -17, dy: 20, dz: 27 },
  observatorio: { dx: 20, dy: 52, dz: 17 },
  claustro: { dx: 30, dy: 5, dz: 18 },
  nave: { dx: 0, dy: 5, dz: 8 },
  // pontos conferidos no desenho da Academia para as lições que pedem mais chão
  cupula: { dx: 19, dy: 52, dz: 18 },
  salao: { dx: 6, dy: 20, dz: 32 },
  galeria: { dx: 10, dy: 20, dz: 30 },
  nuvem: INICIO_NUVEM,
  ceu: { dx: 20, dy: 52, dz: 12 },
} as const;
/** pontos em que o desenho da lição tem lado certo */
const FRENTE: Partial<Record<keyof typeof ANCORAS, { x: number; z: number }>> = { ceu: { x: 0, z: 1 } };
export type Ancora = keyof typeof ANCORAS;
export const ONDE = new Map<string, Ancora[]>();

function aula(id: string, onde: Ancora[], nome: string, pede: string, fim: string, molde: Molde, emprestada = true) {
  registraMissao({ id, nome, pede, fim, molde, config: {}, magia: emprestada ? id : undefined });
  ONDE.set(id, onde);
}

// ---------------- Academia ----------------
// a travessia se registra no próprio arquivo; aqui só o lugar em que costuma caber
ONDE.set("trilha_gelo", ["patio", "estufa"]);
aula("lanca_gelo", ["patio", "estufa", "sala"], "Onde ele vai estar", "Não mire no alvo. Mire no futuro dele.", "Agora o gelo chega antes.",
  duelo({ modo: "moveis", texto: "Acerte os ecos que correm: atire onde eles vão estar.", alvos: 4, distancia: 8, largura: 3 }));
aula("teleporte", ["patio", "sala"], "O atrasado", "Aquele ali nunca usa a porta. Alcance-o do jeito dele.", "Chegou sem andar. É isso.",
  seguir({ texto: "Alcance o aprendiz usando o Passo Arcano. Andando ele não espera.", nome: "§dAprendiz atrasado", comMagia: true, chegada: 2.5, marcos: [{ d: 6, w: 0 }, { d: 10, w: 4 }, { d: 6, w: 8 }, { d: 2, w: 4 }, { d: 9, w: -4 }] }));
aula("explosao_arcana", ["cupula", "patio", "estufa"], "O cristal que zumbe", "Uma explosão por um eco é desperdício. Espere a companhia chegar.", "Muitos de uma vez, e o cristal inteiro.",
  guardar({ modo: "cristal", texto: "Proteja o cristal: cada explosão precisa pegar um grupo.", levas: [3, 4, 4, 5], distancia: 6, passo: 0.2, juntos: 2 }));
aula("flores_aco", ["patio", "sala"], "Pétala por pétala", "O corte vem de onde ele não olha. Repare nos lados.", "Floresceu.",
  imitar({ texto: "Veja o espadachim-aluno e golpeie dos mesmos lados, na ordem.", mestre: "§6Espadachim-aluno", rodadas: [["golpe_esquerda", "golpe_direita"], ["golpe_direita", "golpe_atras", "golpe_esquerda"], ["golpe_atras", "golpe", "golpe_esquerda", "golpe_atras", "golpe_direita"]] }), false);
aula("jato_dagua", ["estufa", "patio"], "A estufa em brasa", "Primeiro o que queima. Depois o que está parado.", "A roda voltou a cantar.",
  mudar({ modo: "pecas", texto: "Apague os três fogos; depois gire a roda, empurrando pela esquerda dela.", alcance: 9, graus: 14, itens: [
    ...[{ d: 5, w: -3 }, { d: 7, w: 1 }, { d: 5, w: 4 }].map((p) => ({ ...p, nome: "Fogo", bloco: "minecraft:campfire", depois: "minecraft:campfire", depoisEstados: { extinguished: true } })),
    { d: 9, w: -2, y: 1, nome: "Roda", bloco: "minecraft:grindstone", depois: "minecraft:grindstone", vezes: 3, apos: 3, lado: -1 },
  ] }));
const braseiro = (d: number, w: number, par: number) => ({ d, w, par, nome: "Braseiro", bloco: "minecraft:campfire", estados: { extinguished: true }, depois: "minecraft:campfire", depoisEstados: { extinguished: false } });
aula("labareda", ["patio", "sala"], "Um sopro, dois braseiros", "Um sopro para cada par. O segredo está nos seus pés.", "O salão não via essa luz há anos.",
  mudar({ modo: "pecas", texto: "Acenda os braseiros aos pares: um sopro tem de pegar os dois.", alcance: 7, graus: 32, itens: [braseiro(5, -1, 0), braseiro(5, 1, 0), braseiro(4, 4, 1), braseiro(7, 5, 1), braseiro(8, -6, 2), braseiro(8, -1, 2)] }));
aula("raio_saltador", ["patio", "estufa"], "O telhado canta", "Feche os olhos se quiser. A ordem está no tom.", "Ouviu antes de ver. Raro.",
  decifrar({ modo: "som", texto: "Lance nas hastes da voz mais grave para a mais aguda.", canto: 180, pecas: [{ d: 7, w: -5 }, { d: 9, w: -2 }, { d: 9, w: 2 }, { d: 7, w: 5 }] }));
aula("muralha_chamas", ["patio", "sala"], "A porta da biblioteca", "Não corra atrás deles. Ponha o fogo no caminho.", "Os livros agradecem.",
  guardar({ modo: "porta", texto: "Não deixe nenhum eco chegar à porta da biblioteca.", levas: [3, 4, 5], comprimento: 10, passo: 0.2 }));
aula("flutuar", ["patio", "estufa"], "A torre sem escada", "Pule e não caia. Segurando o salto, o ar segura você.", "Escada é para quem tem pressa.",
  travessiaNoAr({ modo: "degraus", texto: "Suba de degrau em degrau: flutue, pule e segure o salto para pairar.", degraus: [{ d: 5, w: 0, y: 2 }, { d: 9, w: 4, y: 3 }, { d: 5, w: 8, y: 4 }, { d: 1, w: 4, y: 5 }] }));
aula("ponte_mana", ["patio", "estufa"], "O vão", "O outro lado não vem até você. Faça o chão.", "Passou por onde não havia nada.",
  travessiaNoAr({ modo: "vao", texto: "Cruze o vão sobre a ponte de mana. Cair devolve à margem.", vao: 8 }));
aula("mao_mana", ["patio", "sala"], "Os três pesos", "Se suas mãos tocarem, não vale.", "O bibliotecário já pode descansar.",
  mudar({ modo: "levar", texto: "Leve cada peso ao prato da mesma cor com a mão de mana. Um prato fica no alto.", pesos: [
    { nome: "§cPeso vermelho", de: { d: 4, w: -4 }, prato: { d: 8, w: 3 }, tapete: "minecraft:red_carpet" },
    { nome: "§9Peso azul", de: { d: 4, w: 0 }, prato: { d: 8, w: -3 }, tapete: "minecraft:blue_carpet" },
    { nome: "§ePeso amarelo", de: { d: 4, w: 4 }, prato: { d: 7, w: 0, y: 2 }, tapete: "minecraft:yellow_carpet" },
  ] }));
aula("meteoro", ["salao", "observatorio", "patio"], "A prova final", "Três levas. Uma pedra para cada. Paciência é a matéria.", "Aprovado. Cuide de onde ela cai.",
  duelo({ modo: "juntar", texto: "Cada leva só cai inteira: acerte o meteoro quando os ecos se juntarem.", levas: [2, 3, 3], raio: 4, ciclo: 200, junto: 60 }));
aula("tempo_lento", ["observatorio", "patio"], "Entre as batidas", "O relógio não dá espaço. Faça o espaço.", "Há muito tempo entre um tique e outro.",
  ritmo({ modo: "entre", texto: "Engrosse o tempo e golpeie o pêndulo no silêncio entre as batidas.", vezes: 5, depressa: 8, devagar: 50, dura: 200 }));
aula("retroceder", ["observatorio", "patio"], "Três erros", "Desfaça como quem anda para trás: o fim primeiro.", "Nada quebrado. Desta vez.",
  decifrar({ modo: "vasos", texto: "Conserte do último ao primeiro: toque o vaso, afaste-se e retroceda até ele.", canto: 240, longe: 4, pecas: [{ d: 7, w: -4 }, { d: 9, w: 0 }, { d: 7, w: 4 }] }));
aula("apressar", ["galeria", "observatorio", "patio"], "As portas com pressa", "Elas abrem quando você corre por dentro. Não pare.", "Passou antes de elas pensarem.",
  travessiaNoAr({ modo: "portas", texto: "Apresse-se e atravesse as três grades antes que se fechem.", portas: [{ d: 4, w: -2 }, { d: 8, w: 2 }, { d: 12, w: -2 }], tempo: 45, intervalo: 30 }));

aula("nuvem_estimacao", ["nuvem"], "A nuvem emburrada", "Choveu dentro da biblioteca e só num aluno. Ache a culpada e faça amizade. Sem correr!", "Ela é sua. Guarde os livros num lugar alto.",
  nuvemFujona(), false);
aula("constelacao", ["ceu", "cupula"], "Estrelas soltas", "Caíram do mapa e não voltam sozinhas. Repare em como piscam.", "O teto está no lugar. Por hoje.",
  ceuSolto());

aula("livro_faminto", ["nuvem", "sala", "patio"], "O grimório fugido", "Um grimório pulou da estante e está com fome. Dê o que ele pede, do jeito que der, e devolva-o inteiro.", "Voltou para a prateleira, arrotando latim. Pode ficar com o gênio dele.",
  grimorio(), false);

// ---------------- Abadia ----------------
aula("julgamento", ["claustro", "nave"], "Quem pisa", "Julgue só um. Antes, olhe para o chão.", "Julgou sem pressa. Bem.",
  duelo({ modo: "julgar", texto: "Só um dos visitantes pisa o chão. O juízo é para ele.", rodadas: 4 }));
aula("martelo_juizo", ["claustro", "nave"], "O peso que desce", "O martelo começa no olhar, não no braço.", "Ele ouviu o sino.",
  imitar({ texto: "Veja o Mestre e repita os gestos na ordem.", mestre: "§6Mestre", rodadas: [["ceu", "golpe_ar"], ["abaixar", "ceu", "golpe_ar"], ["chao", "ceu", "golpe_ar", "abaixar", "golpe"]] }), false);
const janela = (d: number, w: number, y: number) => ({ d, w, y, nome: "Janela", bloco: "minecraft:dark_oak_planks", depois: "minecraft:ochre_froglight" });
aula("lanca_solar", ["claustro", "nave"], "A ordem do sol", "Três janelas. Quem manda na ordem acorda cedo.", "A luz entrou na hora certa.",
  mudar({ modo: "pecas", texto: "Abra as três janelas na ordem em que o sol as visita.", ordem: true, leste: true, alcance: 14, graus: 12, itens: [janela(8, 0, 1), janela(0, 0, 6), janela(-8, 0, 1)] }));
aula("espelho_luz", ["nave", "claustro"], "O caminho da rosácea", "A luz só vai para onde você olha quando a devolve.", "O fundo clareou.",
  mudar({ modo: "luz", texto: "Fique onde a luz para, olhe o próximo espelho e erga o seu.", espelhos: [{ d: 3, w: 0 }, { d: 8, w: 4 }, { d: 10, w: -3 }], fundo: { d: 15, w: 1 } }));
aula("bencao_forca", ["nave", "claustro"], "Os braços do sineiro", "Ele aguenta sozinho até certo ponto. Veja as mãos.", "O sino foi até o fim.",
  guardar({ modo: "sineiro", texto: "Abençoe o sineiro quando as mãos dele tremerem. Antes disso se perde.", vezes: 5, espera: 120, janela: 70, alcance: 6 }));
aula("bencao_amparo", ["claustro", "nave"], "A ponte alagada", "Amparo se põe do lado de onde vem a pancada.", "Ele chegou inteiro. Você também.",
  guardar({ modo: "peregrino", texto: "Quando a pedra estalar, fique desse lado do peregrino e ampare-o.", trechos: 4, espera: 100, janela: 80, alcance: 6 }));
aula("juramento_luz", ["nave", "claustro"], "De pé", "Juramento velho racha. Jure na hora. E não recue um passo.", "Ficou. É o que se pede.",
  resistir({ texto: "Fique no círculo e erga o juramento quando o golpe for avisado.", mestre: "§6Mestre", golpes: 6, aviso: 70, folga: 80, raio: 1.8 }));
aula("hino_guerra", ["nave", "claustro"], "Três folhas", "Cante. O que é do hino responde.", "A estrofe voltou ao púlpito.",
  achar({ texto: "Cante o hino e siga o eco. A primeira folha só quer ouvir de perto.", revela: 4, coisas: [
    { d: 10, w: -5, como: "perto", pista: "A primeira só quer ouvir o canto de perto." },
    { d: 4, w: 8, como: "abaixado", pista: "A segunda é humilde: cante abaixado, junto dela." },
    { d: -6, w: 3, y: 3, como: "alto", pista: "A terceira ficou no alto: cante olhando para cima." },
  ] }));
aula("combo_cem_maos", ["claustro", "nave"], "Conte as mãos", "Não é bater muito. É saber parar.", "Cem mãos começam com duas.",
  imitar({ texto: "De mãos vazias, repita as séries do Mestre, parando entre elas.", mestre: "§6Mestre", maoVazia: true, rodadas: [["dois_golpes", "tres_golpes"], ["tres_golpes", "abaixar", "dois_golpes"], ["dois_golpes", "saltar", "tres_golpes", "golpe_ar"]] }), false);
aula("punho_fe", ["claustro", "nave"], "Três posições", "Ajoelhe, olhe, só então o punho.", "Punho de quem reza.",
  imitar({ texto: "De mãos vazias, repita as posições do Mestre.", mestre: "§6Mestre", maoVazia: true, rodadas: [["abaixar", "ceu", "golpe"], ["chao", "golpe", "ceu", "abaixar"], ["ceu", "golpe", "abaixar", "golpe", "ceu"]] }), false);
aula("canto_abrigo", ["nave", "claustro"], "Com o sino", "Cantar é metade. A outra metade é calar.", "A água desceu um palmo de verdade.",
  ritmo({ modo: "canto", texto: "Cante enquanto o sino toca e cale na pausa: cada compasso baixa a água.", compassos: 4, verso: 100, pausa: 80 }));

/**
 * Começa a lição montando no primeiro ponto em que couber; sem casa (teste), onde a pessoa está.
 * Devolve o motivo quando não pode.
 */
export function comecaLicao(p: Player, id: string, casa?: { key: string; no: (a: { dx: number; dy: number; dz: number }) => Vector3 }, teste = false): string | undefined {
  const pontos: (Ancora | undefined)[] = casa ? [...(ONDE.get(id) ?? []), undefined] : [undefined];
  let nao: string | undefined;
  for (const a of pontos) {
    const canto = a && casa ? casa.no(ANCORAS[a]) : undefined;
    const origem = canto ? { x: canto.x + 0.5, y: canto.y, z: canto.z + 0.5 } : undefined;
    nao = iniciar(p, id, { lugar: casa ? `${casa.key}:${a ?? "aqui"}` : `teste:${id}`, origem, frente: a && casa ? FRENTE[a] : undefined, teste });
    // só vale procurar outro ponto quando o problema é o lugar
    if (nao !== SEM_LUGAR) return nao;
  }
  return nao;
}

/** para o /fendas:teste (ui/teste.ts): o que há para experimentar, sem os nomes do que é surpresa */
export const missoesDeTeste = (): { id: string; rotulo: string; destino: Destino; surpresa: boolean }[] =>
  [...MISSOES.values()].map((m) => ({ id: m.id, rotulo: FONTE[m.id]?.surpresa ? "Lição surpresa" : m.nome, destino: FONTE[m.id].destino, surpresa: !!FONTE[m.id]?.surpresa }));
/** começa em modo de teste, onde a pessoa está (vale com a chave desligada) */
export const testaMissao = (p: Player, id: string) => comecaLicao(p, id, undefined, true);
