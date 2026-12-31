import { AttrKey } from "../core/data";

export interface ClassDef {
  id: string;
  name: string;
  color: string;
  role: string;
  fantasy: string;
  magic: boolean;
  attrs: Partial<Record<AttrKey, number>>; // pontos extras sobre a base 1
  /** base da vida: com o Vigor da ficha, cada ponto além do 1º soma 2 (vidaDaOrigem). Sempre par */
  vida: number;
  passive: string;
  abilities: string[]; // ids, desbloqueio nos níveis 1, 5, 10, 15
}

export const UNLOCK_LEVELS = [1, 5, 10, 15];

export const CLASSES: ClassDef[] = [
  {
    id: "guerreiro",
    name: "Guerreiro",
    color: "§c",
    role: "Segura a frente e quebra a postura",
    fantasy: "A muralha que bate de volta.",
    magic: false,
    attrs: { vig: 6, fol: 5, for: 7, des: 2 },
    vida: 20,
    passive: "Couraça: Na frente da luta, leva 10% menos dano e cansa menos no golpe pesado. Defendeu? O próximo pesado sai pela metade e abala mais.",
    abilities: ["brado", "investida", "pisotao", "trincheira"],
  },
  {
    id: "mago",
    name: "Mago",
    color: "§9",
    role: "Magia de mana: orbes e área",
    fantasy: "Mana em estado puro, contra muitos de uma vez.",
    magic: true,
    attrs: { men: 7, int: 9, fol: 2, vig: 2 },
    vida: 12,
    passive: "Ressonância: Orbe e Explosão Arcana ecoam mais longe e, pegando dois ou mais, devolvem mana. Sua mana volta mais depressa.",
    abilities: ["orbe", "lanca_gelo", "teleporte", "meteoro"],
  },
  {
    id: "paladino",
    name: "Paladino",
    color: "§e",
    role: "Protege os outros",
    fantasy: "O escudo do grupo.",
    magic: true,
    attrs: { vig: 6, for: 5, fe: 6, men: 3 },
    vida: 20,
    passive: "Aura Sagrada: Junto dos amigos, eles levam 8% menos dano; 16% logo após você defender com o escudo. Fere mortos-vivos 50% mais.",
    abilities: ["luz", "julgamento", "escudo_fe", "ressurreicao"],
  },
  {
    id: "arqueiro",
    name: "Arqueiro",
    color: "§a",
    role: "Controla a distância",
    fantasy: "Quanto mais longe, mais certeiro.",
    magic: false,
    attrs: { des: 9, fol: 5, vig: 3, men: 3 },
    vida: 18,
    passive: "Olho de Falcão: Atire de longe: de 10 a 20 blocos, o tiro ganha de 10% a 25% de dano. Sua esquiva gasta 20% menos stamina.",
    abilities: ["saraivada", "flecha_marcadora", "salto_tras", "chuva_flechas"],
  },
  {
    id: "assassino",
    name: "Assassino",
    color: "§8",
    role: "Mata um alvo e some",
    fantasy: "Quem você não vê.",
    magic: false,
    attrs: { des: 8, for: 4, fol: 6, vig: 2 },
    vida: 20,
    passive: "Lâmina Oculta: Pelas costas, 2,2 vezes o dano. Vale também no golpe logo após o Passo Sombrio ou esquiva em cima da hora. Esquiva longa.",
    abilities: ["passo_sombrio", "veneno", "fumaca", "execucao"],
  },
  {
    id: "druida",
    name: "Druida",
    color: "§2",
    role: "Suporte: vida, reforço e cura",
    fantasy: "A natureza como remédio e amparo.",
    magic: true,
    attrs: { fe: 7, men: 6, vig: 4, fol: 3 },
    vida: 10,
    passive: "Seiva: Sua cura e suas bênçãos sobram para o mais ferido por perto, que se cura um pouco e se recupera por alguns segundos.",
    abilities: ["bosque", "matilha", "espinhos", "urso"],
  },
  {
    id: "monge",
    name: "Monge",
    color: "§6",
    role: "Veloz: quebra a postura de perto",
    fantasy: "O corpo é a arma.",
    magic: false,
    attrs: { des: 6, fol: 8, for: 4, vig: 2 },
    vida: 20,
    passive: "Disciplina: De perto, soco como espada; com luvas, 15% mais forte, e a Palma também sai. A cada 4 segundos, uma esquiva de graça.",
    abilities: ["palma", "rajada_golpes", "passo_vento", "iluminacao"],
  },
  {
    id: "bruxo",
    name: "Bruxo",
    color: "§5",
    role: "Maldições, controle e dano contínuo",
    fantasy: "Pactos e maldições.",
    magic: true,
    attrs: { fe: 4, pre: 5, men: 5, vig: 5, int: 1 },
    vida: 8,
    passive: "Pacto: Suas maldições duram mais e pulam para outro inimigo quando o amaldiçoado morre. Sem mana, você paga com vida.",
    abilities: ["maldicao", "dreno", "servo", "pacto_final"],
  },
  {
    id: "feiticeiro",
    name: "Feiticeiro",
    color: "§d",
    role: "Elementos: golpe forte num alvo só",
    fantasy: "Fogo, água, gelo e raio no mesmo sangue.",
    magic: true,
    attrs: { int: 8, men: 6, fol: 3, vig: 3 },
    vida: 8,
    passive: "Sangue Arcano: Troque de elemento, ou espere um pouco, e a próxima magia elemental bate muito mais forte num alvo só.",
    abilities: ["lanca_raios", "explosao_arcana", "pele_mana", "tempestade"],
  },
  {
    id: "bardo",
    name: "Bardo",
    color: "§b",
    role: "Suporte: canções que ajudam e atrapalham",
    fantasy: "A tempestade tem partitura.",
    magic: true,
    attrs: { fe: 7, des: 7, men: 4, vig: 2 },
    vida: 12,
    passive: "Virtuose: Suas canções enfraquecem os inimigos por perto e, com amigos ao lado, duram mais. O instrumento soa forte em você.",
    abilities: ["estrondo", "marcha_trovao", "acalanto", "grande_final"],
  },
];

export const CLASS_BY_ID = new Map(CLASSES.map((c) => [c.id, c]));

/** vida no nível 1, sem bônus de povo */
export const vidaDaOrigem = (c: ClassDef) => c.vida + 2 * (c.attrs.vig ?? 0);
