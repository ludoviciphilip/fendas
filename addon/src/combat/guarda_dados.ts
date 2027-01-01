/**
 * Escudos (0.16.7): números, a marca dos golpes e o que os outros módulos precisam perguntar à guarda.
 * Não importa regra nenhuma (combat.ts, golpes.ts e os chefes importam daqui sem ciclo); combat/guarda.ts preenche os ganchos.
 */
import type { Entity, EntityHurtBeforeEvent, Player } from "@minecraft/server";
import { now } from "../core/util";
import type { Especial } from "./golpes";

export interface Escudo {
  nome: string;
  /** quanto do dano físico e da magia o escudo segura */
  fis: number;
  mag: number;
  /** stamina por ponto de dano segurado */
  custo: number;
  /** ticks depois de erguer em que o golpe é aparado; 0 = não apara */
  parry: number;
  /** lentidão enquanto erguido (amplificador + 1); 0 = nenhuma */
  peso: number;
  especial?: "portao" | "lua";
}
export const ESCUDOS: Record<string, Escudo> = {
  // 0.16.14: os simples, todos abaixo do de Cavaleiro
  "fendas:escudo_madeira": { nome: "Escudo de Madeira", fis: 0.45, mag: 0.1, custo: 2.1, parry: 7, peso: 0 },
  "fendas:escudo_ferrado": { nome: "Escudo Ferrado", fis: 0.55, mag: 0.15, custo: 2.0, parry: 7, peso: 0 },
  "fendas:escudo_ferro": { nome: "Escudo de Ferro", fis: 0.65, mag: 0.25, custo: 1.85, parry: 6, peso: 0 },
  "fendas:escudo_broquel": { nome: "Broquel", fis: 0.4, mag: 0.15, custo: 2.2, parry: 9, peso: 0 },
  "fendas:escudo_cavaleiro": { nome: "Escudo de Cavaleiro", fis: 0.75, mag: 0.35, custo: 1.7, parry: 6, peso: 0 },
  "fendas:escudo_torre": { nome: "Escudo de Torre", fis: 0.95, mag: 0.7, custo: 1.2, parry: 0, peso: 2 },
  "fendas:escudo_portao": { nome: "Portão do Carcereiro", fis: 0.85, mag: 0.5, custo: 1.5, parry: 6, peso: 0, especial: "portao" },
  "fendas:escudo_lua": { nome: "Escudo da Meia-Lua", fis: 0.6, mag: 0.6, custo: 1.8, parry: 8, peso: 0, especial: "lua" },
};

export const GUARDA = {
  /** cosseno do meio ângulo da frente: 60 graus para cada lado */
  frente: 0.5,
  custoMin: 4,
  custoParry: 6,
  /** guarda quebrada: exposto, sem erguer */
  quebrada: 24,
  /** abrir de novo antes disto, sem ter aparado, é erro: a janela do parry encolhe */
  reergue: 30,
  janelas: [1, 0.5, 0.25, 0],
  /** depois de defender, o ataque agachado sai como resposta */
  resposta: 14,
  /** golpe que só se esquiva: o bloqueio segura esta parte do normal e gasta esta vez mais */
  esquivaFrac: 0.5,
  esquivaCusto: 1.6,
  /** stamina que o jogador aparado perde (PvP) */
  aparadoPerde: 25,
};
/** contra-ataque depois do parry num inimigo comum; `teto` vale junto com o golpe pelas costas */
export const CONTRA = { dura: 40, mult: 2.2, teto: 2.6 };
/** Portão do Carcereiro: força por golpe defendido, solta no golpe de resposta */
export const PORTAO = { niveis: 3, some: 120, mult: 0.2, postura: 12, onda: 3, raio: 3, recarga: 160 };
/** Meia-Lua: no parry, vida (fração da máxima) e mana para quem está perto */
export const LUA = { vida: 0.08, mana: 8, raio: 8, recarga: 200 };

// ------------------------------------------------------------------ marca dos golpes
/**
 * Critério do que só se esquiva: golpe gigante (salto, corpo inteiro de chefe grande), ataque no chão (marcado no piso, raízes,
 * faixas, erupções), onda (anel, sopro, leque que varre) e explosão. Golpe de arma, investida de gente, projétil e bote curto
 * podem ser aparados. O que não está aqui é físico e pode ser aparado.
 */
export const GOLPES_MARCADOS: Record<string, { esquiva?: string[]; magia?: string[]; projetil?: string[]; nada?: string[] }> = {
  rei: { esquiva: ["onda", "salto", "coroa", "pedra"], magia: ["onda", "coroa"] },
  capitao: { projetil: ["punhal", "flecha"] },
  cleriga: {
    esquiva: ["espinhos", "requiem", "onda", "chuva"],
    magia: ["lancas", "espinhos", "requiem", "onda", "chuva", "correntes", "dupla", "pulso"],
    projetil: ["lancas", "correntes", "dupla", "pulso"],
  },
  guardiao: { esquiva: ["esmaga", "varre", "sopro", "aneis", "desliza", "pisao"], magia: ["sopro", "estilhaco", "aneis"], projetil: ["estilhaco"] },
  // cuspir e digerir pegam quem já foi engolido: não há escudo lá dentro
  devorador: { esquiva: ["chicote", "bote", "raizes"], nada: ["cospe", "digere"] },
  irmas: {
    esquiva: ["salto", "mergulho", "nevoa", "caldo", "garrafas", "pancada", "lamento", "fogo", "galhada", "galhos", "julgamento"],
    magia: ["caldo", "garrafas", "lamento", "luz", "fogo", "julgamento", "raio"],
    projetil: ["luz", "raio"],
  },
  // o Último Ator: o que é de magia no chão só se esquiva; as máscaras são projéteis
  ator: {
    esquiva: ["lagrimas", "poca", "mergulho", "grito"],
    magia: ["lagrimas", "poca", "grito", "arremesso", "arremesso_volta"],
    projetil: ["arremesso", "arremesso_volta"],
  },
  reitor: {
    esquiva: ["folheada", "ditado", "batida", "colunas", "pauta", "eco_volta", "vaievem", "vaievem_volta", "ponteiro", "lasca", "garra", "espinheiro", "investida", "coroa"],
    magia: ["folheada", "ditado", "licao", "colunas", "pauta", "eco_volta", "vaievem", "vaievem_volta", "suspensas", "ponteiro", "lasca", "garra", "espinheiro", "coroa", "lanterna"],
    projetil: ["licao", "suspensas", "lanterna"],
  },
  experimento: {
    esquiva: ["pisada", "mangueira", "jato", "avanco", "salto", "espinhos", "marcas", "investida"],
    magia: ["jato", "avanco", "lascas", "espinhos", "cadeia", "elo", "marcas"],
    projetil: ["lascas", "cadeia", "elo"],
  },
  // os raios dela são o raio do próprio jogo, sem autor: o escudo não entra
  zefira: { esquiva: ["rajada", "olho"], magia: ["rajada", "olho", "plumas"], projetil: ["plumas"] },
  /** guardiões dos lugares de poder (world/guardioes.ts) */
  vigia: { esquiva: ["raio", "avanco", "lamento", "maos"], magia: ["garra", "raio", "avanco", "lamento", "maos", "lanca"], projetil: ["lanca"] },
  mago: { esquiva: ["bola", "lancas", "chao", "estouro"], magia: ["leque", "bola", "lancas", "chao", "estouro"], projetil: ["leque"] },
  /** inimigos da tabela de world/enemies.ts: todo golpe em área é pancada no chão */
  // 0.16.10: a onda do sino, a brasa e a âncora em volta ("area") só se esquivam; grilhão, arpão e a âncora lançada são projéteis
  inimigo: { esquiva: ["area", "onda", "brasa"], magia: ["magia", "onda"], projetil: ["magia", "flecha", "grilhao", "arpao", "ancora"] },
};
/** o golpe em curso ("chefe:golpe"); vazio = golpe comum */
export const golpeAtual = { nome: "" };
/** aplica um golpe marcado: o dano sai dentro de `f`, e a guarda lê o nome no evento */
export function golpe<T>(nome: string, f: () => T): T {
  const antes = golpeAtual.nome;
  golpeAtual.nome = nome;
  try {
    return f();
  } finally {
    golpeAtual.nome = antes;
  }
}
export function marcaDoGolpe(nome: string) {
  const [quem, qual] = nome.split(":");
  const m = GOLPES_MARCADOS[quem];
  return { esquiva: !!m?.esquiva?.includes(qual), magia: !!m?.magia?.includes(qual), projetil: !!m?.projetil?.includes(qual), nada: !!m?.nada?.includes(qual) };
}

// ------------------------------------------------------------------ estado
export interface EstadoEscudo {
  erguido: boolean;
  /** estava agachado na última leitura, e desde quando */
  agachado: boolean;
  apertou: number;
  ergueuEm: number;
  /** ticks de parry desta vez que ergueu */
  janela: number;
  baixouEm: number;
  aparou: boolean;
  erros: number;
  quebradoAte: number;
  respostaAte: number;
  defendeuEm: number;
  contra?: { alvo: string; ate: number };
  forca: number;
  forcaAte: number;
  portaoLivre: number;
  luaLivre: number;
  /** desgaste lido do escudo do jogo, para saber se ele defendeu sem avisar */
  gasto: number;
  /** quantas vezes: bloqueios, parries e quebras (sims) */
  bloqueios: number;
  parries: number;
  quebras: number;
}
export const guardas = new Map<string, EstadoEscudo>();
export const guardaErguida = (p: Player) => !!guardas.get(p.id)?.erguido;
/** este golpe acabou de ser defendido: quem bateu não empurra nem prende */
export const defendeu = (p: Entity) => guardas.get(p.id)?.defendeuEm === now();
/** chamados a cada golpe segurado ou aparado */
export const aoDefender: ((p: Player, fonte: Entity | undefined) => void)[] = [];
/** o escudo mexeu no canal da postura da arma: combat/weaponfx.ts precisa tocar a dela de novo */
export const posturaPerdida = new Set<string>();

/** preenchidos por combat/guarda.ts */
export const guardaGancho: {
  defende?: (ev: EntityHurtBeforeEvent) => void;
  /** este golpe corpo a corpo é o contra-ataque? (consome) */
  contra?: (p: Player, alvo: Entity) => boolean;
  /** golpe de resposta, se a janela está aberta (consome) */
  resposta?: (p: Player, familia: string, custo: number, mult: number) => Especial | undefined;
  /** a resposta acertou: o que o Portão soma ao dano */
  soltou?: (p: Player, alvo: Entity) => number;
} = {};
