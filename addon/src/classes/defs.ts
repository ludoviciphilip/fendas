import { AttrKey } from "../core/data";

export interface ClassDef {
  id: string;
  name: string;
  color: string;
  role: string;
  fantasy: string;
  magic: boolean;
  attrs: Partial<Record<AttrKey, number>>; // pontos extras sobre a base 1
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
    passive: "Couraça: -10% de dano recebido; golpes pesados custam 20% menos stamina.",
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
    passive: "Erudição: +25% de regeneração de mana; magias que acertam 3+ alvos devolvem 10% do custo.",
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
    passive: "Aura Sagrada: aliados a 6 blocos recebem -8% de dano; dano x1,5 contra mortos-vivos.",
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
    passive: "Olho de Falcão: flechas a 20+ blocos causam +25%; esquiva custa 20% menos.",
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
    passive: "Lâmina Oculta: crítico pelas costas x2,2; i-frames da esquiva +50%.",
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
    passive: "Raízes: regenera vida pisando em grama ou folhas.",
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
    passive: "Disciplina: socos causam dano de espada (escala com Destreza); 1 esquiva grátis a cada 4 s.",
    abilities: ["palma", "rajada_golpes", "passo_vento", "iluminacao"],
  },
  {
    id: "bruxo",
    name: "Bruxo",
    color: "§5",
    role: "Dano ao longo do tempo / maldições",
    fantasy: "Pactos e maldições.",
    magic: true,
    attrs: { fe: 7, men: 5, vig: 5, int: 3 },
    passive: "Pacto: sem mana, magias consomem vida (2 de vida = 10 de mana). Amaldiçoados que morrem devolvem 5 de mana.",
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
    passive: "Sangue Arcano: cada magia gera Sobrecarga (+12% de dano por ponto, máx. 5). Em 5, a magia é crítica e te queima.",
    abilities: ["lanca_raios", "explosao_arcana", "pele_mana", "tempestade"],
  },
];

export const CLASS_BY_ID = new Map(CLASSES.map((c) => [c.id, c]));
