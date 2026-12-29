/**
 * Páginas perdidas do Grimório (magia/grimorio.ts): só o texto. Seis revelam uma combinação (magia/combinadas.ts), quatro
 * são dicas de domínio e quatro são histórias. Dão conhecimento, nunca poder. A ordem não importa; o id fica salvo: não renomear.
 */
export interface Pagina {
  id: string;
  titulo: string;
  /** nome da combinação em magia/combinadas.ts que esta página revela */
  combo?: string;
  texto: string;
}

export const PAGINAS: Pagina[] = [
  { id: "c_tornado", titulo: "O vento que aprendeu a arder", combo: "Tornado em Chamas", texto: "Ela soltou o fogo. Antes que a chama morresse, o irmão cravou o raio nela, e o ar não soube mais ficar parado.\n\nGirou pelo campo até de manhã. Ela nunca disse se chorava por causa da fumaça." },
  { id: "c_tempestade", titulo: "Carta escrita na chuva", combo: "Tempestade Viva", texto: "Se um de nós chamar a água e o outro responder com o raio, sem demorar, o céu desce e escolhe sozinho onde cair.\n\nGuarde isto. Eu não vou estar aí para começar a chuva." },
  { id: "c_eclipse", titulo: "O dia em que dois se deram as mãos", combo: "Eclipse", texto: "Luz e sombra, quase no mesmo fôlego. O sol se apagou por um instante e tudo o que estava perto foi puxado para o escuro.\n\nDepois a luz voltou inteira. Nós dois, não." },
  { id: "c_nevasca", titulo: "Inverno de bolso", combo: "Nevasca", texto: "Água primeiro, ou gelo primeiro: tanto faz, contanto que sejam duas vozes e quase juntas.\n\nA neve que nasce assim não cai do alto. Ela fica em volta de quem você apontou, até esquecerem o calor." },
  { id: "c_choque", titulo: "Vidro partido", combo: "Choque Térmico", texto: "O calor de um e o frio do outro, no mesmo lugar. A pedra estala, a couraça cede.\n\nFoi assim que perdemos a janela da cozinha. Rimos muito. Foi a última vez que rimos juntos." },
  { id: "c_geiser", titulo: "A fonte que grita", combo: "Gêiser", texto: "Jogue água, e peça a alguém que jogue fogo antes que ela assente.\n\nO chão devolve tudo para cima, e quem for pequeno o bastante vai junto." },
  { id: "d_agua", titulo: "Margem anotada: a água", texto: "Quem está molhado guarda o que vier depois. O gelo o prende no lugar. O raio salta dele para quem estiver perto.\n\nA água também apaga quem arde: pense antes de molhar o que já queima." },
  { id: "d_fogo", titulo: "Margem anotada: o fogo", texto: "O fogo desfaz o gelo que segura o inimigo, e há golpe nisso.\n\nSobre quem está coberto de óleo, uma faísca basta, e sobra para os vizinhos. Não fique entre eles." },
  { id: "d_luz", titulo: "Margem anotada: a luz", texto: "Os que rezam para o escuro e os que desbotaram não suportam ser vistos. A luz sagrada os fere mais fundo.\n\nSombra contra sombra é conversa longa: traga outra coisa." },
  { id: "d_maestria", titulo: "Margem anotada: a repetição", texto: "Uma magia só ensina quando há perigo de verdade. O mesmo inimigo, preso, para de ensinar depressa.\n\nQuem repete em muitos acaba escolhendo o caminho dela." },
  { id: "h_lanterna", titulo: "A que contava as luas", texto: "Havia uma moça que anotava a lua todas as noites, para saber quando ele voltaria.\n\nEncheu um livro. Na última folha há só um círculo, desenhado com força, e nenhuma data." },
  { id: "h_asas", titulo: "Penas no telhado", texto: "Ele desceu só para entregar um recado. Ficou para o jantar. Ficou para a colheita.\n\nQuando vieram chamá-lo, olhou para cima uma vez só, pediu mais sopa e não falou do assunto nunca mais." },
  { id: "h_sino", titulo: "O último toque", texto: "O sineiro sabia que ninguém mais vinha. Tocou mesmo assim, na hora certa, por quarenta invernos.\n\nUma noite o sino respondeu de muito alto. Ele sorriu como quem é esperado." },
  { id: "h_estrela", titulo: "Receita para guardar uma estrela", texto: "Um pote limpo. Silêncio. Nenhuma pressa.\n\nEla entra se quiser. Se entrar, não feche a tampa. Eu fechei. A cozinha ficou clara por três dias, e depois muito, muito escura." },
];

/** a etiqueta embaixo do título: diz do que a página trata, sem entregar o nome da combinação */
export const tipoDaPagina = (q: Pagina): string => (q.combo ? "Magia combinada" : q.id.startsWith("d_") ? "Anotação de magia" : "História");

export const PAGINA = new Map(PAGINAS.map((p) => [p.id, p]));
