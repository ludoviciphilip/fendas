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
    role: "Tanque / corpo a corpo",
    fantasy: "A muralha que bate de volta.",
    magic: false,
    attrs: { vig: 6, fol: 5, for: 7, des: 2 },
    vida: 20,
    passive: "Couraça: Você recebe 10% menos dano, e seus golpes pesados gastam 20% menos stamina.",
    abilities: ["brado", "investida", "pisotao", "trincheira"],
  },
  {
    id: "mago",
    name: "Mago",
    color: "§9",
    role: "Dano mágico em área / controle",
    fantasy: "Controle e área, com eficiência.",
    magic: true,
    attrs: { men: 7, int: 9, fol: 2, vig: 2 },
    vida: 12,
    passive: "Erudição: Sua mana volta 25% mais rápido. Magias que acertam 3 alvos ou mais devolvem 10% do custo.",
    abilities: ["orbe", "lanca_gelo", "teleporte", "meteoro"],
  },
  {
    id: "paladino",
    name: "Paladino",
    color: "§e",
    role: "Tanque / suporte",
    fantasy: "O escudo do grupo.",
    magic: true,
    attrs: { vig: 6, for: 5, fe: 6, men: 3 },
    vida: 20,
    passive: "Aura Sagrada: Aliados a até 6 blocos recebem 8% menos dano. Você causa 50% mais dano em mortos-vivos.",
    abilities: ["luz", "julgamento", "escudo_fe", "ressurreicao"],
  },
  {
    id: "arqueiro",
    name: "Arqueiro",
    color: "§a",
    role: "Dano à distância",
    fantasy: "Precisão à distância.",
    magic: false,
    attrs: { des: 9, fol: 5, vig: 3, men: 3 },
    vida: 18,
    passive: "Olho de Falcão: Flechas em alvos a 20 blocos ou mais causam 25% mais dano. Sua esquiva gasta 20% menos stamina.",
    abilities: ["saraivada", "flecha_marcadora", "salto_tras", "chuva_flechas"],
  },
  {
    id: "assassino",
    name: "Assassino",
    color: "§8",
    role: "Dano explosivo em alvo único",
    fantasy: "Quem você não vê.",
    magic: false,
    attrs: { des: 8, for: 4, fol: 6, vig: 2 },
    vida: 20,
    passive: "Lâmina Oculta: Críticos pelas costas multiplicam o dano por 2,2. Sua esquiva deixa você intocável por 50% mais tempo.",
    abilities: ["passo_sombrio", "veneno", "fumaca", "execucao"],
  },
  {
    id: "druida",
    name: "Druida",
    color: "§2",
    role: "Suporte / cura em área",
    fantasy: "A natureza como arma e remédio.",
    magic: true,
    attrs: { fe: 7, men: 6, vig: 4, fol: 3 },
    vida: 10,
    passive: "Raízes: Você regenera vida enquanto pisa em grama ou folhas.",
    abilities: ["bosque", "matilha", "espinhos", "urso"],
  },
  {
    id: "monge",
    name: "Monge",
    color: "§6",
    role: "Corpo a corpo veloz / mobilidade",
    fantasy: "O corpo é a arma.",
    magic: false,
    attrs: { des: 6, fol: 8, for: 4, vig: 2 },
    vida: 20,
    passive: "Disciplina: Seus socos ferem como uma espada e crescem com Destreza. A cada 4 segundos, uma esquiva sai de graça.",
    abilities: ["palma", "rajada_golpes", "passo_vento", "iluminacao"],
  },
  {
    id: "bruxo",
    name: "Bruxo",
    color: "§5",
    role: "Dano ao longo do tempo / maldições",
    fantasy: "Pactos e maldições.",
    magic: true,
    attrs: { fe: 4, pre: 5, men: 5, vig: 5, int: 1 },
    vida: 8,
    passive: "Pacto: Sem mana, você paga as magias com vida: 2 de vida valem 10 de mana. Cada amaldiçoado que morre devolve 5 de mana.",
    abilities: ["maldicao", "dreno", "servo", "pacto_final"],
  },
  {
    id: "feiticeiro",
    name: "Feiticeiro",
    color: "§d",
    role: "Dano mágico explosivo / alto risco",
    fantasy: "Poder bruto, risco bruto.",
    magic: true,
    attrs: { int: 8, men: 6, fol: 3, vig: 3 },
    vida: 8,
    passive: "Sangue Arcano: Cada magia acumula Sobrecarga, até 5 pontos, e cada ponto dá 12% mais dano. No quinto, a magia sai crítica e queima você.",
    abilities: ["lanca_raios", "explosao_arcana", "pele_mana", "tempestade"],
  },
  {
    id: "bardo",
    name: "Bardo",
    color: "§b",
    role: "Área, controle de grupo e apoio",
    fantasy: "A tempestade tem partitura.",
    magic: true,
    attrs: { fe: 7, des: 7, men: 4, vig: 2 },
    vida: 12,
    passive: "Virtuose: Os instrumentos soam com toda a força nas suas mãos; nas de outra origem, mais fracos.",
    abilities: ["estrondo", "marcha_trovao", "acalanto", "grande_final"],
  },
];

export const CLASS_BY_ID = new Map(CLASSES.map((c) => [c.id, c]));

/** vida no nível 1, sem bônus de povo */
export const vidaDaOrigem = (c: ClassDef) => c.vida + 2 * (c.attrs.vig ?? 0);
