/**
 * As provações das vilas (docs/PODERES.md): uma por habilidade de povo, da 2ª à 5ª, dada por quem é Mestre na vila.
 * Cada uma é uma fila de etapas; o que se sente do mundo passa por `Sinais` (a cada segundo) e `Fato` (quando acontece),
 * e é só isso que o teste troca. O progresso fica no jogador e sobrevive a sair do jogo.
 *
 * Liga-se às conversas por `ganchos` (quests/vila_conversa.ts), sem que aquele arquivo importe este: um ciclo ali faria
 * os poderes registrarem antes de classes/abilities existir.
 * Teste: scriptevent fendas:simprovacoes
 */
import { CONQUISTA } from "../build/fontes";
import {
  CommandPermissionLevel,
  CustomCommandParamType,
  CustomCommandStatus,
  EquipmentSlot,
  GameMode,
  ItemStack,
  Player,
  Vector3,
  system,
  world,
} from "@minecraft/server";
import { weaponKind } from "../build/scaling";
import { ABILITIES } from "../classes/abilities";
import { hurtHooks } from "../combat/combat";
import { getRT } from "../combat/state";
import { getData, markDirty } from "../core/data";
import { distXZ, fx, health, isOverworld, living, log, msg, rand, showTitle, sound, up, vidaNoGolpe } from "../core/util";
import { groundSpot, rumo } from "../quests/chains";
import { QuemFala, ganchos } from "../quests/vila_conversa";
import { spawnMob } from "../realm/mobs";
import { conversa, retratoNpc } from "../ui/dialogo";
import { paginaPoderes } from "../ui/menu";
import { nearbySites, structureSites } from "../world/placement";
import { RACE_BY_ID } from "./defs";
import { encerraForma, formaDe, transforma } from "./formas";
import { requisitos, falta, libera, liberado, poderesDe } from "./poderes";
import { herdeiroTeste } from "./poderes_herdeiro";
import { desmontado } from "./poderes_forjado";
import { peleMae } from "./poderes_mudapele";
import { ganchos as doFio } from "../magia/ganchos_adivinha";

type Mostra = (fala: string, respostas: string[]) => Promise<number>;

// ======================= o que se sente =======================
export interface Sinais {
  pos: Vector3;
  noite: boolean;
  luz: number;
  /** typeId na mão principal */
  mao: string;
  arma: boolean;
  chama: boolean;
  agachado: boolean;
  noChao: boolean;
  naAgua: boolean;
  forma: string;
  dia: number;
  agora: number;
  folhasAcima: boolean;
  /** rumo do olhar, no plano */
  olhar: { x: number; z: number };
  /** animal manso mais perto, a até 4 blocos */
  animal: string;
  /** há gente de vila a até 4 blocos */
  gente: boolean;
  /** distância até o inimigo da provação mais perto */
  inimigo: number;
  /** piso lavrado 3×3 sob os pés */
  piso: boolean;
  /** flores em roda em volta: quantas e em quantas das oito direções */
  flores: { n: number; lados: number };
  bloco: (q: Vector3) => string;
  noBau: (q: Vector3, item: string) => number;
}

export type Fato =
  | { t: "usou"; id: string; perto: number; atravessou: number }
  | { t: "bateu"; inimigo: boolean; animal: boolean; costas: boolean; alvo: string }
  | { t: "ferido"; dano: number }
  | { t: "matou"; meu: boolean; porMim: boolean; alvo: string }
  | { t: "esquivou" }
  | { t: "queda"; altura: number; lufada: boolean }
  | { t: "colocou"; bloco: string; pos: Vector3 }
  | { t: "morreu" };

export interface Estado {
  raca: string;
  id: string;
  /** etapa */
  e: number;
  /** progresso da etapa */
  n: number;
  /** anotações: as que começam com _ somem na troca de etapa */
  m: Record<string, any>;
}

interface Ctx {
  p: Player;
  E: Estado;
  S: Sinais;
  /** quanto andou desde o segundo passado */
  andou: number;
  soma: (n?: number) => void;
  zera: (porque: string) => void;
  perde: (porque: string) => void;
  diz: (t: string) => void;
}

/** conversa que cumpre uma etapa: com quem é, o que se diz e o que se pode responder */
interface Conversa {
  com: "mestre" | "morador" | "guarda" | "missoes" | "gente" | "viajante";
  fala: (c: Ctx, q: Quem) => { fala: string; respostas: string[]; vale: (r: number) => string | undefined } | string | undefined;
}
interface Quem {
  tag: string;
  nome: string;
  papel: string;
}

interface Etapa {
  texto: string | ((E: Estado) => string);
  meta: number;
  un?: string;
  /** inimigos que a própria provação traz: quantos de cada vez */
  bando?: { tipo: string; vez: number; nome?: string };
  /** precisa da pessoa na estrada, a esta distância */
  viajante?: number;
  seguraQueda?: boolean;
  /** o golpe que derrubaria só desmonta */
  remonta?: boolean;
  entra?: (c: Ctx) => void;
  seg?: (c: Ctx) => void;
  ev?: (c: Ctx, f: Fato) => void;
  conversa?: Conversa;
}

export interface Provacao {
  id: string;
  nome: string;
  /** minutos, para o relatório e o teste */
  min: number;
  pede: string;
  fim: string;
  etapas: Etapa[];
}

// ======================= peças comuns =======================
const FLOR = /(dandelion|poppy|blue_orchid|allium|azure_bluet|_tulip|oxeye_daisy|cornflower|lily_of_the_valley|sunflower|lilac|rose_bush|peony|torchflower|wildflowers|pink_petals|_flower|eyeblossom|wither_rose)$/;
const CHAMA = /torch|lantern|glowstone|shroomlight|froglight|lava_bucket|end_rod|glow_berries|campfire|jack_o_lantern|candle/;
const ferro = (c: Ctx) => c.S.arma && /iron|ferro/.test(c.S.mao);
const longe = (a: Vector3, b: Vector3) => Math.hypot(a.x - b.x, a.z - b.z);
const ancora = (c: Ctx): Vector3 => c.E.m.a ?? c.S.pos;
const cheio = (e: Etapa, E: Estado) => E.n >= e.meta;

const inv = (p: Player) => p.getComponent("minecraft:inventory")!.container!;
function quantos(p: Player, serve: (id: string) => boolean): number {
  const box = inv(p);
  let n = 0;
  for (let i = 0; i < box.size; i++) {
    const it = box.getItem(i);
    if (it && serve(it.typeId)) n += it.amount;
  }
  return n;
}
function tira(p: Player, serve: (id: string) => boolean, n: number): boolean {
  if (quantos(p, serve) < n) return false;
  const box = inv(p);
  for (let i = 0; i < box.size && n > 0; i++) {
    const it = box.getItem(i);
    if (!it || !serve(it.typeId)) continue;
    const t = Math.min(n, it.amount);
    n -= t;
    if (t >= it.amount) box.setItem(i, undefined);
    else {
      it.amount -= t;
      box.setItem(i, it);
    }
  }
  return true;
}

/** segundos seguidos (ou somados) enquanto `ok` */
const tempo = (texto: string, seg: number, ok: (c: Ctx) => boolean, extra: Partial<Etapa> = {}): Etapa => ({
  texto,
  meta: seg,
  un: "s",
  seg: (c) => void (ok(c) && c.soma()),
  ...extra,
});
/** quieto por este tempo num lugar que sirva */
const quieto = (c: Ctx, seg: number): boolean => {
  if (!c.S.agachado || c.andou > 0.6) return void (c.E.m._q = 0), false;
  c.E.m._q = (c.E.m._q ?? 0) + 1;
  if (c.E.m._q < seg) return false;
  c.E.m._q = 0;
  return true;
};
/** derrubar inimigos da provação */
const caca = (texto: string, meta: number, tipo: string, vez: number, vale?: (c: Ctx, f: Extract<Fato, { t: "matou" }>) => string | true, extra: Partial<Etapa> = {}): Etapa => ({
  texto,
  meta,
  bando: { tipo, vez },
  ev: (c, f) => {
    if (f.t !== "matou" || !f.meu) return;
    const v = vale ? vale(c, f) : true;
    if (v === true) c.soma();
    else c.diz(v);
  },
  ...extra,
});
/** volta a quem pediu: a última palavra */
const volta = (texto = "Volte a quem ensina na vila.", fala = "Você voltou. Eu vi antes de você falar."): Etapa => ({
  texto,
  meta: 1,
  conversa: { com: "mestre", fala: (c) => ({ fala, respostas: ["Aqui estou", "§7Daqui a pouco"], vale: (r) => (r === 0 ? (c.soma(), undefined) : "") }) },
});
/** levar coisas a alguém */
const leva = (com: Conversa["com"], texto: string, item: (id: string) => boolean, n: number, pede: string, paga: string): Etapa => ({
  texto,
  meta: 1,
  conversa: {
    com,
    fala: (c, q) => {
      if (com === "gente" && (c.E.m.dados ?? []).includes(q.tag)) return undefined;
      const tem = quantos(c.p, item);
      if (tem < n) return `${pede}\n\n§7Você tem ${tem} de ${n}.`;
      return {
        fala: pede,
        respostas: ["Trouxe", "§7Ainda não"],
        vale: (r) => {
          if (r !== 0) return "";
          if (!tira(c.p, item, n)) return "Sumiu do caminho? Volte com tudo.";
          c.E.m.dados = [...(c.E.m.dados ?? []), q.tag];
          c.soma();
          return paga;
        },
      };
    },
  },
});
const id = (x: string) => (i: string) => i === "minecraft:" + x;

/** conversa de escolha com a resposta certa entre nomes */
function nomesPara(certo: string, outros: string[]): string[] {
  const L = [...new Set([certo, ...outros])].slice(0, 3);
  while (L.length < 3) {
    const n = rand.pick(RACE_BY_ID.get("feerico")!.names);
    if (!L.includes(n)) L.push(n);
  }
  return L.sort();
}

/** o poder por um instante: a prova da 5ª */
function experimenta(c: Ctx, poderId: string) {
  try {
    if (poderId === "pele_mae") {
      if (formaDe(c.p)?.def.id !== "pele_mae") {
        encerraForma(c.p, "troca");
        transforma(c.p, peleMae);
      }
      return;
    }
    ABILITIES.get(poderId)?.cast(c.p);
    // o descanso da promessa não se cobra de uma amostra
    if (poderId === "promessa") c.p.setDynamicProperty("fendas:promessa_ate", undefined);
    msg(c.p, `§eEmprestado por um instante: ${ABILITIES.get(poderId)?.name}.`);
  } catch (x) {
    log("provação: não dei a amostra", poderId, c.p.name, String(x));
  }
}

const ESCURO = 6;
const noEscuro = (c: Ctx) => c.S.luz <= ESCURO && !c.S.chama;
const escuroAndando = (meta: number): Etapa => ({
  texto: `Ande ${meta} blocos onde não há luz, sem chama na mão. Caverna serve; acender apaga o que você andou.`,
  meta,
  un: "blocos",
  seg: (c) => {
    if (c.S.chama) return void (c.E.n && c.zera("Você acendeu. A sombra esquece o caminho."));
    if (c.S.luz <= ESCURO) c.soma(c.andou);
  },
  ev: (c, f) => void (f.t === "colocou" && CHAMA.test(f.bloco) && c.zera("Você acendeu. A sombra esquece o caminho.")),
});
const garras = (texto: string, meta: number, forma: string): Etapa =>
  caca(texto, meta, "bandido_raso", 3, (c, f) => (f.porMim && c.S.forma === forma ? true : "§7Esse não conta: é com o que você é, não com o que carrega."));

// ======================= as vinte e quatro =======================
export const PROVACOES: Provacao[] = [
  // ------------------------------------------------------------------ Herdeiros
  {
    id: "armadilha_estrada",
    nome: "O que se deixa na estrada",
    min: 6,
    pede: "Estrada tem lei: quem passa deixa fogo e pão pra quem vem atrás. E tem rato de estrada que sabe disso. Vai lá fazer um pouso.",
    fim: "Fogo, pão e o rato espantado. Agora você sabe onde pisa quem quer o que é dos outros.",
    etapas: [
      {
        texto: "Acenda uma fogueira longe das casas, a uns 50 blocos de onde começou.",
        meta: 1,
        ev: (c, f) => {
          if (f.t !== "colocou" || !f.bloco.endsWith("campfire")) return;
          if (longe(f.pos, ancora(c)) < 48) return c.diz("§7Perto demais das casas. Pouso é na estrada.");
          c.E.m.fogo = f.pos;
          c.soma();
        },
      },
      {
        texto: "Ponha um baú ao lado da fogueira (até 5 blocos) com 3 pães dentro.",
        meta: 1,
        seg: (c) => void (c.E.m.bau && c.S.noBau(c.E.m.bau, "minecraft:bread") >= 3 && c.soma()),
        ev: (c, f) => {
          if (f.t === "colocou" && f.bloco === "minecraft:chest" && longe(f.pos, c.E.m.fogo) <= 5) c.E.m.bau = f.pos;
        },
      },
      caca("Vieram pelo pão. Ponha 4 pra correr sem largar o pouso (até 16 blocos da fogueira).", 4, "bandido_raso", 2, (c) => (longe(c.S.pos, c.E.m.fogo) <= 16 ? true : "§7Longe do pouso, o pão já era.")),
    ],
  },
  {
    id: "estandarte_povo",
    nome: "Ninguém come só",
    min: 9,
    pede: "Antes de pedir que alguém te siga, descubra do que cada um precisa. Começa pela gente daqui. Faz com a tua mão.",
    fim: "Quatro pessoas sabem que você lembrou delas. Isso aí é uma bandeira, o pano é só enfeite.",
    etapas: [
      leva("gente", "Alguém da vila quer 3 pães. Pergunte a moradores, guarda ou ao posto.", id("bread"), 3, "Faz dias que o forno não vê farinha. Três pães resolvem a semana.", "Cheira bem. Fico te devendo."),
      leva("gente", "Outra pessoa da vila quer 8 tochas.", id("torch"), 8, "A ronda da noite anda no escuro. Oito tochas e eu paro de tropeçar.", "Agora dá pra ver o buraco antes de cair nele."),
      leva("gente", "Outra pessoa da vila quer 6 escadas de mão.", id("ladder"), 6, "O telhado pinga e não tenho como subir. Seis escadas de mão.", "Hoje não chove na minha cama."),
      volta(undefined, "Falaram de você no poço. Falaram bem, o que é raro aqui."),
    ],
  },
  {
    id: "licao_aprendida",
    nome: "Olhar antes de repetir",
    min: 6,
    pede: "Teimosia sem olho é só cabeça dura. Tem um valentão rondando. Aprende o jeito dele antes de encostar um dedo.",
    fim: "Viu, desviou, só depois bateu. É assim que a gente aprende o que não nasceu sabendo.",
    etapas: [
      {
        ...tempo("Fique perto do valentão (até 10 blocos) por 30 segundos sem feri-lo.", 30, (c) => c.S.inimigo <= 10),
        bando: { tipo: "bandido_raso", vez: 1, nome: "Valentão da Estrada" },
        ev: (c, f) => void (f.t === "bateu" && f.inimigo && c.zera("Cedo demais. Olhe mais.")),
      },
      {
        texto: "Esquive dos golpes dele 4 vezes.",
        meta: 4,
        bando: { tipo: "bandido_raso", vez: 1, nome: "Valentão da Estrada" },
        ev: (c, f) => void (f.t === "esquivou" && c.S.inimigo <= 8 && c.soma()),
      },
      caca("Agora sim: derrube o valentão.", 1, "bandido_raso", 1),
    ],
  },
  {
    id: "teimosia_povo",
    nome: "Quem ficou na estrada",
    min: 15,
    pede: "Tem alguém que ficou pra trás. A caravana não voltou. A gente volta. É só isso que a gente tem, e é muito.",
    fim: "Você voltou. Todo mundo some, um dia; quem volta, fica na história.",
    etapas: [
      { texto: "Ache quem ficou na estrada.", meta: 1, viajante: 140, conversa: { com: "viajante", fala: (c) => ({ fala: "Achei que ninguém vinha. A roda quebrou, o resto seguiu... Você veio mesmo?", respostas: ["Vim te buscar", "§7Já volto"], vale: (r) => (r === 0 ? (c.soma(), undefined) : "") }) } },
      { ...leva("viajante", "Dê 5 pães a quem ficou.", id("bread"), 5, "Três dias só com raiz. Se tiver pão, cinco, eu aguento a volta.", "Pão. Nunca pensei que fosse chorar por pão."), viajante: 140 },
      {
        texto: "Acenda uma fogueira ao lado de quem ficou (até 6 blocos).",
        meta: 1,
        viajante: 140,
        ev: (c, f) => void (f.t === "colocou" && f.bloco.endsWith("campfire") && c.E.m.v && longe(f.pos, c.E.m.v) <= 6 && c.soma()),
      },
      caca("Bandidos viram a fumaça. Derrube 6 sem abandonar o fogo (até 24 blocos).", 6, "bandido_raso", 3, (c) => (c.E.m.v && longe(c.S.pos, c.E.m.v) <= 24 ? true : "§7Longe demais de quem precisa de você."), { viajante: 140 }),
      caca("O chefe da cobrança veio com os últimos. Não caia. Derrube 3.", 3, "bandido_raso", 3, undefined, {
        viajante: 140,
        entra: (c) => experimenta(c, "teimosia_povo"),
        ev: (c, f) => {
          if (f.t === "matou" && f.meu) return c.soma();
          // a teimosia emprestada volta se a coisa apertar de novo
          const h = health(c.p);
          if (f.t === "ferido" && h && h.currentValue < h.effectiveMax * 0.35 && !herdeiroTeste.teimosos.has(c.p.id)) experimenta(c, "teimosia_povo");
        },
      }),
      volta("Volte à vila com a notícia.", "Me contaram. Você foi buscar. Senta, tem café."),
    ],
  },
  // ------------------------------------------------------------------ Shadar-kai
  {
    id: "duplo_desbotado",
    nome: "Sem chama",
    min: 7,
    pede: "Quem acende uma tocha deixa a própria sombra falar por si. Ande onde não há luz. Não acenda. Escute o que fica.",
    fim: "Você ficou no escuro e não desbotou. Há um outro você aí. Agora ele pode sair.",
    etapas: [escuroAndando(120), tempo("No escuro, agache e não se mova por 60 segundos.", 60, (c) => quieto(c, 1) && noEscuro(c), { seg: (c) => (c.S.agachado && c.andou <= 0.6 && noEscuro(c) ? c.soma() : void (c.E.n && c.zera("Você se mexeu. O silêncio recomeça."))) })],
  },
  {
    id: "costurar_sombra",
    nome: "Ponto e agulha",
    min: 6,
    pede: "Costura se aprende passando a agulha. Atravesse as sombras pelo Passo do Véu. Atravesse, não fique.",
    fim: "Cinco pontos, nenhum nó. Sua sombra já sabe segurar a dos outros.",
    etapas: [
      {
        texto: "Atravesse uma sombra com o Passo do Véu 5 vezes. Cada golpe que você leva desfaz um ponto.",
        meta: 5,
        bando: { tipo: "alcateia_sombra", vez: 3 },
        ev: (c, f) => {
          if (f.t === "usou" && f.id === "passo_veu" && f.atravessou > 0) c.soma();
          if (f.t === "ferido") c.perde("Um ponto se desfez.");
        },
      },
      {
        texto: "Encerre 3 sombras golpeando pelas costas.",
        meta: 3,
        bando: { tipo: "alcateia_sombra", vez: 3 },
        ev: (c, f) => {
          if (f.t === "bateu" && f.inimigo) c.E.m[f.costas ? "_costas" : "_frente"] = f.alvo;
          if (f.t === "bateu" && f.costas) delete c.E.m._frente;
          if (f.t === "matou" && f.meu) f.alvo === c.E.m._costas && f.alvo !== c.E.m._frente ? c.soma() : c.diz("§7De frente qualquer um faz.");
        },
      },
    ],
  },
  {
    id: "virar_sombra",
    nome: "Passar sem tocar",
    min: 6,
    pede: "Há quem pense que ser sombra é ferir sem ser visto. Não. É estar no meio deles e não tocar em nada.",
    fim: "Eles bateram no ar. Você aprendeu a não estar. Volte quando quiser; a sombra lembra.",
    etapas: [
      {
        ...tempo("Fique entre os cultistas (até 10 blocos) por 90 segundos sem ferir ninguém.", 90, (c) => c.S.inimigo <= 10),
        bando: { tipo: "cultista_iniciado", vez: 3 },
        ev: (c, f) => {
          if (f.t === "bateu" && f.inimigo) c.zera("Você tocou. A sombra se recusa.");
          if (f.t === "morreu") c.zera("Cuide-se e tente de novo.");
        },
      },
      volta("Volte à vila sem levar nenhum deles com você.", "Suas mãos estão limpas. Poucos voltam assim."),
    ],
  },
  {
    id: "mil_anos",
    nome: "O que se deve",
    min: 15,
    pede: "Há mil anos guardamos dor na pele para não sumir. Ande no escuro. Depois, deixe que te devam. Só então cobre.",
    fim: "Você soube o peso antes de cobrar. Guarde a marca. Não guarde o ódio.",
    etapas: [
      escuroAndando(200),
      {
        texto: "Sofra sem revidar: aguente 40 de dano das sombras, sem ferir nenhuma. A vida você pode cuidar.",
        meta: 40,
        un: "de dano",
        bando: { tipo: "alcateia_sombra", vez: 3 },
        ev: (c, f) => {
          if (f.t === "bateu" && f.inimigo) c.zera("Você revidou. A conta recomeça.");
          if (f.t === "morreu") c.zera("A conta recomeça. Cuide-se melhor.");
          if (f.t === "ferido") {
            c.soma(f.dano);
            if (c.E.n >= 40) experimenta(c, "mil_anos");
          }
        },
      },
      caca("A cobrança foi feita. Encerre 6 sombras que sobraram.", 6, "alcateia_sombra", 3),
      volta(undefined, "Eu ouvi daqui. Mil anos cabem num só instante, não é?"),
    ],
  },
  // ------------------------------------------------------------------ Mudapeles
  {
    id: "pele_rapina",
    nome: "Noite de mãos vazias",
    min: 8,
    pede: "Ferro na pata esquece a pele! Uma noite, sem arma, sem bater em nada. Fareja, corre, escuta. Passarinho não carrega faca.",
    fim: "Cheiro de noite inteira em você! As costas coçam? Coçam. É pena nascendo.",
    etapas: [
      {
        texto: "Passe 6 minutos de noite, sem dormir, sem arma na mão e sem bater em nada. De dia o tempo só espera.",
        meta: 360,
        un: "s",
        seg: (c) => {
          if (c.S.arma) return void (c.E.n && c.zera("Você pegou ferro. A noite começa de novo."));
          if (c.S.noite) c.soma();
        },
        ev: (c, f) => {
          if (f.t === "bateu") c.zera("Você bateu. A noite começa de novo.");
        },
      },
      volta(undefined, "Voltou! E sem cheiro de ferro. A noite gostou de você."),
    ],
  },
  {
    id: "pele_miuda",
    nome: "Chegar perto",
    min: 6,
    pede: "Raposa não assusta, raposa chega. Agachado, focinho baixo, até o bicho te achar parte do mato. Depois, some.",
    fim: "Nem a sombra te farejou. Pequeno assim cabe em qualquer fresta.",
    etapas: [
      {
        texto: "Agache bem perto de 4 bichos mansos diferentes, 5 segundos com cada um.",
        meta: 4,
        seg: (c) => {
          const a = c.S.animal;
          const vistos: string[] = (c.E.m._v ??= []);
          if (!a || !c.S.agachado || vistos.includes(a)) return void (c.E.m._t = 0);
          c.E.m._t = c.E.m._de === a ? (c.E.m._t ?? 0) + 1 : 1;
          c.E.m._de = a;
          if (c.E.m._t >= 5) (vistos.push(a), c.soma());
        },
        ev: (c, f) => {
          if (f.t === "bateu" && f.animal) (delete c.E.m._v, c.zera("O mato inteiro sentiu. De novo."));
        },
      },
      {
        texto: "Os lobos de sombra te acharam. Fuja para 60 blocos dali sem levar golpe e sem bater.",
        meta: 60,
        un: "blocos",
        bando: { tipo: "alcateia_sombra", vez: 3 },
        entra: (c) => void (c.E.m._de = c.S.pos),
        seg: (c) => {
          c.E.m._de ??= c.S.pos;
          c.E.n = Math.min(60, Math.floor(longe(c.S.pos, c.E.m._de)));
        },
        ev: (c, f) => {
          if (f.t !== "ferido" && f.t !== "morreu" && !(f.t === "bateu" && f.inimigo)) return;
          c.E.m._de = c.S.pos;
          c.zera("Te pegaram. A fuga começa daqui.");
        },
      },
    ],
  },
  {
    id: "pele_couraca",
    nome: "O bando não cede",
    min: 7,
    pede: "Carapaça não nasce em quem foge. Luta com o que é teu, garra e dente. Depois finca a pata e não sai.",
    fim: "Aguentou! Teu osso ficou grosso, dá pra ouvir.",
    etapas: [
      garras("Na Forma Bestial, derrube 6 com as garras.", 6, "forma_bestial"),
      {
        texto: "Segure o chão: 90 segundos sem sair de 5 blocos do lugar, com eles em cima.",
        meta: 90,
        un: "s",
        bando: { tipo: "bandido_raso", vez: 3 },
        seg: (c) => {
          c.E.m._c ??= c.S.pos;
          if (longe(c.S.pos, c.E.m._c) <= 5) return void (c.S.inimigo <= 12 && c.soma());
          delete c.E.m._c;
          if (c.E.n) c.zera("Você cedeu o chão. Finque de novo.");
        },
        ev: (c, f) => {
          if (f.t === "morreu") (delete c.E.m._c, c.zera("De pé de novo, e finque."));
        },
      },
    ],
  },
  {
    id: "pele_mae",
    nome: "A história que se dança",
    min: 15,
    pede: "A pele-mãe não atende por nome. Atende por cheiro. Vai juntar os quatro: água, altura, mato e escuro. Depois dança.",
    fim: "Ela abriu os olhos, olhou pra você e dormiu de novo, contente. E você voltou gente. Essa era a prova.",
    etapas: [
      {
        texto: (E) => `Quatro cheiros: agache sem se mexer em cada um, dentro d'água, num alto, sob folhas, no escuro.${(E.m.cheiros ?? []).length ? ` Já tem: ${E.m.cheiros.join(", ")}.` : ""}`,
        meta: 4,
        seg: (c) => {
          const tem: string[] = (c.E.m.cheiros ??= []);
          const aqui = c.S.naAgua ? "água" : c.S.pos.y >= ancora(c).y + 15 ? "altura" : c.S.folhasAcima ? "mato" : c.S.luz <= ESCURO ? "escuro" : "";
          if (!aqui || tem.includes(aqui)) return void (c.E.m._q = 0);
          if (quieto(c, 8)) (tem.push(aqui), c.soma(), c.diz(`§2Cheiro de ${aqui}.`));
        },
      },
      garras("Dance o começo: na Forma Bestial, derrube 6.", 6, "forma_bestial"),
      {
        ...garras("A pele-mãe te empresta o corpo. Derrube 4 com ele.", 4, "pele_mae"),
        entra: (c) => experimenta(c, "pele_mae"),
        seg: (c) => {
          // a forma acabou antes da dança: ela volta depois de um respiro
          c.E.m._sem = c.S.forma === "pele_mae" ? 0 : (c.E.m._sem ?? 0) + 1;
          if (c.E.m._sem >= 8) (experimenta(c, "pele_mae"), (c.E.m._sem = 0));
        },
      },
      {
        ...tempo("Agora volte a ser gente: 30 segundos sem forma nenhuma e sem bater.", 30, (c) => !c.S.forma),
        ev: (c, f) => void (f.t === "bateu" && c.zera("A fera ainda está aí. Respire.")),
      },
      volta(undefined, "*fareja* Água, pedra alta, folha, breu. E gente. Gente ainda."),
    ],
  },
  // ------------------------------------------------------------------ Feéricos
  {
    id: "laco_espinhos",
    nome: "Três nomes guardados",
    min: 6,
    pede: "Um nome é um fio, meu bem. Colha três por aqui. Guarde-os. E longe de mim esse ferro frio enquanto escuta.",
    fim: "Você guardou o que lhe deram. Fios assim prendem com gentileza, ou sem ela.",
    etapas: [
      {
        texto: "Ouça o nome de 3 pessoas da vila (moradores, guarda ou posto), sem arma de ferro na mão.",
        meta: 3,
        conversa: {
          com: "gente",
          fala: (c, q) => {
            const L: { tag: string; nome: string }[] = (c.E.m.nomes ??= []);
            if (L.some((x) => x.tag === q.tag)) return undefined;
            if (ferro(c)) return "Esse ferro... guarde-o, e então eu digo meu nome.";
            return { fala: `Sou ${q.nome}. Repita uma vez, por dentro. Não me perca.`, respostas: ["Vou guardar"], vale: (r) => (r === 0 ? (L.push({ tag: q.tag, nome: q.nome }), c.soma(), undefined) : "") };
          },
        },
      },
      {
        texto: (E) => `Leve uma flor a ${E.m.nomes?.[1]?.nome ?? "quem deu o segundo nome"}.`,
        meta: 1,
        conversa: {
          com: "gente",
          fala: (c, q) => {
            if (q.tag !== c.E.m.nomes?.[1]?.tag) return undefined;
            if (!quantos(c.p, (i) => FLOR.test(i))) return "Você lembrou o meu rosto. E a flor?";
            return { fala: "Você lembrou de mim. Isso é flor para mim?", respostas: ["É sua", "§7Ainda não"], vale: (r) => (r === 0 && tira(c.p, (i) => FLOR.test(i), 1) ? (c.soma(), "Ficará comigo até murchar. Talvez depois.") : "") };
          },
        },
      },
      {
        texto: "Volte a quem ensina e diga o nome que ouviu primeiro.",
        meta: 1,
        conversa: {
          com: "mestre",
          fala: (c) => {
            const certo: string = c.E.m.nomes?.[0]?.nome ?? "Pervinca";
            const op = nomesPara(certo, (c.E.m.nomes ?? []).slice(1).map((x: any) => x.nome));
            return { fala: "O primeiro fio. Qual nome você ouviu primeiro?", respostas: op, vale: (r) => (op[r] === certo ? (c.soma(), undefined) : "Não foi esse o primeiro. Pense, e volte.") };
          },
        },
      },
    ],
  },
  {
    id: "troca_justa",
    nome: "Favor prometido",
    min: 6,
    pede: "Trocar é fácil. Difícil é a troca que espera. Prometa algo a alguém da vila, e cumpra nem antes nem nunca.",
    fim: "Prometido, esperado, entregue. Agora o lugar de um vale o lugar do outro.",
    etapas: [
      {
        texto: "Faça uma promessa a alguém da vila.",
        meta: 1,
        conversa: {
          com: "gente",
          fala: (c, q) => ({
            fala: "Cinco flores. Mas não agora: só depois de duas alvoradas. Promete?",
            respostas: ["Prometo", "§7Não posso"],
            vale: (r) => (r === 0 ? (Object.assign(c.E.m, { quem: q.tag, nomeQ: q.nome, dia: c.S.dia, ms: c.S.agora }), c.soma(), "Guardei sua palavra.") : ""),
          }),
        },
      },
      {
        texto: (E) => `Depois de duas alvoradas (dormir conta), leve 5 flores a ${E.m.nomeQ}.`,
        meta: 1,
        conversa: {
          com: "gente",
          fala: (c, q) => {
            if (q.tag !== c.E.m.quem) return undefined;
            // mundo sem ciclo do dia: 40 minutos de relógio valem as duas alvoradas
            if (c.S.dia < c.E.m.dia + 2 && c.S.agora < c.E.m.ms + 40 * 60_000) return "Ainda não é o dia. Promessa adiantada é só pressa.";
            if (quantos(c.p, (i) => FLOR.test(i)) < 5) return "É o dia. Cinco flores, como você disse.";
            return { fala: "É o dia. Você trouxe?", respostas: ["Como prometi", "§7Ainda não"], vale: (r) => (r === 0 && tira(c.p, (i) => FLOR.test(i), 5) ? (c.soma(), "Uma palavra inteira. Raro, raro.") : "") };
          },
        },
      },
      volta(undefined, "Soube pelo orvalho. Uma dívida paga brilha de longe."),
    ],
  },
  {
    id: "roda_cogumelos",
    nome: "Duas rodas",
    min: 8,
    pede: "Uma roda é um lugar. Duas rodas são um caminho. Plante flores em volta de um vazio, duas vezes, e cante nas duas.",
    fim: "As rodas se ouviram. Da próxima vez elas respondem.",
    etapas: [
      {
        texto: "Faça uma roda de flores (8 ou mais, em volta, a 2 ou 4 blocos) e fique no meio 5 segundos.",
        meta: 5,
        un: "s",
        seg: (c) => {
          if (c.S.flores.n < 8 || c.S.flores.lados < 6) return void (c.E.n = 0);
          if (c.E.n >= 4) c.E.m.r1 = c.S.pos;
          c.soma();
        },
      },
      {
        texto: "Faça a segunda roda, entre 20 e 40 blocos da primeira, e fique no meio 5 segundos.",
        meta: 5,
        un: "s",
        seg: (c) => {
          const d = longe(c.S.pos, c.E.m.r1);
          if (c.S.flores.n < 8 || c.S.flores.lados < 6 || d < 20 || d > 40) return void (c.E.n = 0);
          if (c.E.n >= 4) c.E.m.r2 = c.S.pos;
          c.soma();
        },
      },
      {
        texto: "Use o Encanto Feérico de dentro de cada uma das duas rodas.",
        meta: 2,
        ev: (c, f) => {
          if (f.t !== "usou" || f.id !== "encanto_feerico") return;
          const qual = ["r1", "r2"].find((k) => longe(c.S.pos, c.E.m[k]) <= 2.5);
          if (!qual || c.E.m.cantou === qual) return c.diz("§7Cante do meio da outra roda.");
          c.E.m.cantou = qual;
          c.soma();
        },
      },
    ],
  },
  {
    id: "promessa",
    nome: "Um nome que não se apaga",
    min: 14,
    pede: "Há um nome ficando fraco, lá fora. Ninguém mais o diz. Vá, escute, prometa. E não o deixe virar névoa.",
    fim: "Um nome que ia sumir ainda é dito. Isso é a coisa mais forte que existe.",
    etapas: [
      {
        texto: "Ache quem está sendo esquecido e escute.",
        meta: 1,
        viajante: 120,
        conversa: {
          com: "viajante",
          fala: (c) => {
            c.E.m.nomeV ??= rand.pick(["Lírio-de-Ontem", "Cinzazul", "Meia-Lua", "Trevo-Manso", "Garoa"]);
            return { fala: `Ninguém diz há muito tempo... Sou ${c.E.m.nomeV}. Fica comigo? Eles vêm quando ninguém lembra.`, respostas: ["Prometo que você não some", "§7Ainda não"], vale: (r) => (r === 0 ? (c.soma(), undefined) : "") };
          },
        },
      },
      caca("Cumpra: derrube 6 que vêm apagar o nome, a até 24 blocos, sem ferro na mão.", 6, "cultista_iniciado", 3, (c) => (ferro(c) ? "§7O ferro frio quebra a palavra: esse não contou." : c.E.m.v && longe(c.S.pos, c.E.m.v) <= 24 ? true : "§7Você prometeu ficar perto."), { viajante: 120 }),
      caca("A promessa te responde. Derrube os últimos 4.", 4, "cultista_iniciado", 4, undefined, { viajante: 120, entra: (c) => (experimenta(c, "promessa"), void (c.E.m.dia = c.S.dia), void (c.E.m.ms = c.S.agora)) }),
      {
        texto: "Depois da próxima alvorada (dormir conta), volte e diga o nome.",
        meta: 1,
        viajante: 120,
        conversa: {
          com: "viajante",
          fala: (c) => {
            if (c.S.dia <= c.E.m.dia && c.S.agora < c.E.m.ms + 20 * 60_000) return "Ainda é o mesmo dia. Volte depois da alvorada: é então que eu saberei.";
            const op = nomesPara(c.E.m.nomeV, ["Nuvem-Rasa", "Cardo"]);
            return { fala: "Amanheceu e eu... como era mesmo? Diga para mim.", respostas: op, vale: (r) => (op[r] === c.E.m.nomeV ? (c.soma(), "Sim. Sou eu. Ainda sou eu.") : "Não... esse não sou eu. Tente lembrar.") };
          },
        },
      },
      volta(undefined, "Ouvi o nome de novo, lá na Corte. Foi você."),
    ],
  },
  // ------------------------------------------------------------------ Ventanos
  {
    id: "corrente_ascendente",
    nome: "Confiar na queda",
    min: 5,
    pede: "O vento segura quem não se agarra. Suba alto e caia, sem Lufada, sem pedir nada. Enquanto for prova, ele não deixa você se ferir.",
    fim: "Três vezes você soltou o peso. Agora o vento sabe que pode devolver você para cima.",
    etapas: [
      {
        texto: "Caia de 14 blocos ou mais, 3 vezes, sem usar a Lufada. A queda não fere durante esta prova.",
        meta: 3,
        seguraQueda: true,
        ev: (c, f) => {
          if (f.t !== "queda" || f.altura < 14) return;
          f.lufada ? c.diz("§7Você se agarrou na Lufada. Solte.") : c.soma();
        },
      },
      volta(undefined, "O vento contou antes de você. Ele gostou."),
    ],
  },
  {
    id: "muralha_vento",
    nome: "Devolver sem ferro",
    min: 5,
    pede: "O que se manda ao vento volta. Antes de erguer muro, aprenda a afastar sem ferir. Deixe o aço na bainha.",
    fim: "Nada atravessou você e nada foi quebrado. É assim que um muro de ar pensa.",
    etapas: [
      {
        texto: "Afaste os arqueiros com a Lufada, de perto, 5 vezes. Cada golpe seu desfaz um sopro.",
        meta: 5,
        bando: { tipo: "bandido_arqueiro", vez: 2 },
        ev: (c, f) => {
          if (f.t === "usou" && f.id === "lufada" && f.perto > 0) c.soma();
          if (f.t === "bateu" && f.inimigo) c.perde("Ferro não sopra.");
        },
      },
      {
        ...tempo("Fique no alcance deles (até 24 blocos) por 45 segundos sem ser atingido e sem ferir.", 45, (c) => c.S.inimigo <= 24),
        bando: { tipo: "bandido_arqueiro", vez: 3 },
        ev: (c, f) => {
          if (f.t === "ferido") c.zera("Uma flecha achou você. Mova-se como o vento.");
          if (f.t === "bateu" && f.inimigo) c.zera("Sem ferir. De novo.");
        },
      },
    ],
  },
  {
    id: "prender_no_ar",
    nome: "Uma pena para cada nome",
    min: 10,
    pede: "Levamos no cabelo os nomes dos que caíram. Leve uma pena a três alturas. Depois caia, e volte antes do chão.",
    fim: "Três nomes ao alto e você de volta. Segurar no ar é isso: cuidar, não prender para sempre.",
    etapas: [
      {
        texto: "Em 3 lugares altos (12 blocos acima de onde começou) e afastados, agache com uma pena na mão. A pena fica lá.",
        meta: 3,
        seg: (c) => {
          const L: Vector3[] = (c.E.m.penas ??= []);
          const serve = c.S.mao === "minecraft:feather" && c.S.pos.y >= ancora(c).y + 12 && c.S.noChao && L.every((q) => longe(q, c.S.pos) >= 24);
          if (!serve) return void (c.E.m._q = 0);
          if (!quieto(c, 5) || !tira(c.p, id("feather"), 1)) return;
          L.push(c.S.pos);
          c.soma();
          fx(c.p.dimension, "fendas:feathers", up(c.S.pos, 1.5), { color: [0.97, 0.99, 1, 1], count: 14, speed: 1.5 });
        },
      },
      {
        texto: "Caia de 14 blocos ou mais e use a Lufada antes de tocar o chão.",
        meta: 1,
        seguraQueda: true,
        ev: (c, f) => void (f.t === "queda" && f.altura >= 14 && (f.lufada ? c.soma() : c.diz("§7Desta vez, peça ao vento antes do chão."))),
      },
      volta(undefined, "Três penas no alto. O vento leu cada uma."),
    ],
  },
  {
    id: "olho_tempestade",
    nome: "Perguntar antes de prender",
    min: 15,
    pede: "Nossos avós não perguntaram. Você vai perguntar. Escute os quatro lados, caia, aguente o que vier. E saiba soltar.",
    fim: "Você podia acabar com o último e deixou ir. O olho é o lugar calmo, e agora ele é seu.",
    etapas: [
      {
        texto: (E) => `Escute os quatro lados: agache sem arma, a 40 blocos ou mais do começo, ao norte, sul, leste e oeste.${(E.m.lados ?? []).length ? ` Já ouviu: ${E.m.lados.join(", ")}.` : ""}`,
        meta: 4,
        seg: (c) => {
          const o = ancora(c);
          const dx = c.S.pos.x - o.x,
            dz = c.S.pos.z - o.z;
          const lado = Math.abs(dx) > Math.abs(dz) ? (dx > 0 ? "leste" : "oeste") : dz > 0 ? "sul" : "norte";
          const L: string[] = (c.E.m.lados ??= []);
          if (Math.hypot(dx, dz) < 40 || c.S.arma || L.includes(lado)) return void (c.E.m._q = 0);
          if (quieto(c, 8)) (L.push(lado), c.soma(), c.diz(`§bO vento do ${lado} respondeu.`));
        },
      },
      {
        texto: "Caia de 20 blocos ou mais sem Lufada.",
        meta: 1,
        seguraQueda: true,
        ev: (c, f) => void (f.t === "queda" && f.altura >= 20 && !f.lufada && c.soma()),
      },
      caca("A tempestade responde. No olho dela, derrube 8.", 8, "bandido_raso", 4, undefined, { entra: (c) => experimenta(c, "olho_tempestade") }),
      {
        texto: "Sobraram alguns. Solte: afaste-se 40 blocos sem ferir ninguém.",
        meta: 40,
        un: "blocos",
        bando: { tipo: "bandido_raso", vez: 2 },
        entra: (c) => void (c.E.m._de = c.S.pos),
        seg: (c) => {
          c.E.m._de ??= c.S.pos;
          c.E.n = Math.min(40, Math.floor(longe(c.S.pos, c.E.m._de)));
        },
        ev: (c, f) => {
          if (f.t !== "bateu" || !f.inimigo) return;
          c.E.m._de = c.S.pos;
          c.zera("Soltar é não bater. Recomece daqui.");
        },
      },
      volta(undefined, "O vento voltou calmo. Há muito tempo não voltava assim."),
    ],
  },
  // ------------------------------------------------------------------ Forjados
  {
    id: "braco_martelo",
    nome: "Chão que responde",
    min: 6,
    pede: "Instrução: fazer um chão que ressoe. Nove blocos lapidados, de cobre ou de ferro. Ficar sobre ele. Depois, pulsar.",
    fim: "Registro: o chão respondeu e o braço escutou. Peso útil adquirido.",
    etapas: [
      tempo("Faça um piso de 3 por 3 de pedra lapidada, cobre ou ferro e fique sobre o meio dele por 45 segundos.", 45, (c) => c.S.piso),
      {
        texto: "Pulse o Núcleo com 2 ou mais inimigos por perto, 2 vezes.",
        meta: 2,
        bando: { tipo: "bandido_raso", vez: 3 },
        ev: (c, f) => void (f.t === "usou" && f.id === "nucleo" && (f.perto >= 2 ? c.soma() : c.diz("§7Pulso em pouca gente. Espere chegarem."))),
      },
    ],
  },
  {
    id: "braco_canhao",
    nome: "O que é longe",
    min: 6,
    pede: "Pergunta: o que é 'saudade'? Método proposto: afaste-se 120 blocos, pare, olhe para cá. Relate o resultado.",
    fim: "Registrado. Algo no seu Coração apontou para um lugar. Agora ele sabe mirar.",
    etapas: [
      {
        texto: "Afaste-se 120 blocos de onde começou.",
        meta: 120,
        un: "blocos",
        seg: (c) => void (c.E.n = Math.min(120, Math.floor(longe(c.S.pos, ancora(c))))),
      },
      tempo("Lá longe, pare e olhe na direção de casa por 40 segundos.", 40, (c) => {
        const o = ancora(c);
        const dx = o.x - c.S.pos.x,
          dz = o.z - c.S.pos.z;
        const d = Math.hypot(dx, dz);
        return d >= 100 && c.andou < 0.6 && (dx * c.S.olhar.x + dz * c.S.olhar.z) / d > 0.9;
      }),
      {
        texto: "Volte e relate.",
        meta: 1,
        conversa: {
          com: "mestre",
          fala: (c) => ({
            fala: "Relatório. Enquanto olhava para cá, o que houve?",
            respostas: ["Quis voltar", "Quis ir mais longe", "Não sei dizer"],
            vale: (r) => (r >= 0 ? (c.soma(), ["Então era saudade.", "Então era outra coisa, também boa.", "Resposta honesta. A minha há quarenta anos."][r]) : ""),
          }),
        },
      },
    ],
  },
  {
    id: "fortaleza",
    nome: "O que guardar",
    min: 6,
    pede: "Fomos feitos para guardar o que outros escolheram. Desta vez: escolha você. Ponha no chão. Não deixe.",
    fim: "Você guardou porque quis. Diferença registrada. Diferença enorme.",
    etapas: [
      {
        texto: "Escolha uma coisa (flor, bloco, o que quiser) e ponha no chão. É o que você vai guardar.",
        meta: 1,
        ev: (c, f) => void (f.t === "colocou" && ((c.E.m.g = f.pos), (c.E.m.gt = f.bloco), c.soma())),
      },
      {
        ...caca("Derrube 8 sem se afastar mais de 8 blocos do que escolheu.", 8, "bandido_raso", 3, (c) => (longe(c.S.pos, c.E.m.g) <= 8 ? true : "§7Longe do que você guarda.")),
        seg: (c) => {
          const b = c.S.bloco(c.E.m.g);
          if (b && b !== c.E.m.gt) return c.E.n ? c.zera("Onde está o que você guardava? Ponha de volta.") : undefined;
          if (longe(c.S.pos, c.E.m.g) > 14 && c.E.n) c.zera("Você abandonou o posto. Recomece.");
        },
        ev: (c, f) => {
          if (f.t === "colocou" && f.bloco === c.E.m.gt && longe(f.pos, c.E.m.g) <= 2) c.E.m.g = f.pos;
          if (f.t !== "matou" || !f.meu) return;
          if (longe(c.S.pos, c.E.m.g) <= 8 && c.S.bloco(c.E.m.g) === c.E.m.gt) c.soma();
          else c.diz("§7Só conta junto do que você guarda, com ele no lugar.");
        },
      },
    ],
  },
  {
    id: "remontar",
    nome: "Querer",
    min: 12,
    pede: "Última instrução: não há instrução. Diga o que você quer. Depois vá buscar.",
    fim: "Você caiu, se juntou e ainda queria. Arquivo: isto é uma alma.",
    etapas: [
      {
        texto: "Volte a quem ensina e diga o que você quer.",
        meta: 1,
        conversa: {
          com: "mestre",
          fala: (c) => ({
            fala: "Pergunta: o que você quer? Não há resposta errada. Isso me assusta um pouco.",
            respostas: ["Ver de muito alto", "Sentir a água", "Ter companhia"],
            vale: (r) => (r >= 0 ? ((c.E.m.quer = r), c.soma(), "Querer registrado. Vá.") : ""),
          }),
        },
      },
      {
        texto: (E) => ["Você quer ver de muito alto: fique 40 segundos 30 blocos acima de onde começou.", "Você quer sentir a água: fique 60 segundos dentro dela.", "Você quer companhia: fique 90 segundos perto da gente da vila."][E.m.quer ?? 0],
        meta: 90,
        un: "s",
        seg: (c) => {
          const q = c.E.m.quer;
          const ok = q === 0 ? c.S.pos.y >= ancora(c).y + 30 : q === 1 ? c.S.naAgua : c.S.gente;
          if (ok) c.soma(q === 0 ? 2.25 : q === 1 ? 1.5 : 1);
        },
      },
      caca("Agora tentam tirar isso de você. Derrube 10. Cair não encerra.", 10, "bandido_raso", 4, undefined, {
        remonta: true,
        entra: (c) => msg(c.p, "§3Se um golpe for o último, deixe: nesta prova você só se desmonta."),
      }),
      {
        texto: "Volte e responda: você ainda quer?",
        meta: 1,
        // quem não caiu também sente o que é se juntar
        entra: (c) => void (c.E.m.caiu || (transforma(c.p, desmontado), msg(c.p, "§3Você não caiu. Mesmo assim, sinta: as peças se soltam e voltam."))),
        conversa: {
          com: "mestre",
          fala: (c) => ({
            fala: "Você passou por aquilo. Ainda quer alguma coisa?",
            respostas: ["Quero continuar", "Quero outra coisa agora"],
            vale: (r) => (r >= 0 ? (c.soma(), undefined) : ""),
          }),
        },
      },
    ],
  },
];

export const PROVA_POR_ID = (poderId: string) => PROVACOES.find((q) => q.id === poderId);
const povoDe = (poderId: string) => [...RACE_BY_ID.keys()].find((r) => poderesDe(r).some((q) => q.id === poderId));
const ordemDe = (poderId: string) => poderesDe(povoDe(poderId) ?? "").find((q) => q.id === poderId)?.ordem ?? 0;

// ======================= progresso =======================
const CHAVE = "fendas:prova";
const cache = new Map<string, Estado | undefined>();
const gravado = new Map<string, string>();

export function estadoDe(p: Player): Estado | undefined {
  if (!cache.has(p.id)) {
    let E: Estado | undefined;
    const bruto = p.getDynamicProperty(CHAVE);
    if (typeof bruto === "string") {
      try {
        E = JSON.parse(bruto) as Estado;
        gravado.set(p.id, bruto);
      } catch (e) {
        log("provação: progresso ilegível", p.name, bruto, String(e));
      }
    }
    cache.set(p.id, E);
  }
  const E = cache.get(p.id);
  if (!E) return undefined;
  const d = getData(p);
  // trocou de povo, ou a prova já foi dada por outro caminho: não há o que continuar
  const def = PROVA_POR_ID(E.id);
  if (E.raca !== d.race || d.provas?.includes(E.id) || !def || !def.etapas[E.e]) {
    cache.set(p.id, undefined);
    // pode ter sido chamado de um evento que não deixa mexer no mundo; se até lá outra começou, ela fica
    system.run(() => p.isValid && !cache.get(p.id) && larga(p));
    return undefined;
  }
  return E;
}
/** o progresso cru, para o comando de teste guardar e devolver junto do personagem */
export const provacaoGuardada = (p: Player): string | undefined => (estadoDe(p), p.getDynamicProperty(CHAVE) as string | undefined);
export function devolveProvacao(p: Player, bruto: string | undefined) {
  larga(p);
  p.setDynamicProperty(CHAVE, bruto);
  cache.delete(p.id);
  gravado.delete(p.id);
}
function grava(p: Player) {
  const E = cache.get(p.id);
  const s = E ? JSON.stringify(E) : undefined;
  if (s === gravado.get(p.id)) return;
  p.setDynamicProperty(CHAVE, s);
  s === undefined ? gravado.delete(p.id) : gravado.set(p.id, s);
}
function larga(p: Player) {
  cache.set(p.id, undefined);
  grava(p);
  limpaCena(p.id);
}

/** tira da cena os inimigos e a pessoa que a provação trouxe */
function limpaCena(dono: string) {
  try {
    const dim = world.getDimension("overworld");
    for (const tag of ["fendas_prova:", "fendas_prova_npc:"]) for (const e of dim.getEntities({ tags: [tag + dono] })) e.remove();
  } catch (e) {
    log("provação: não limpei a cena", dono, String(e));
  }
}

/** a próxima que falta a quem é deste povo */
export function proxima(p: Player): Provacao | undefined {
  const d = getData(p);
  const q = poderesDe(d.race).find((x) => x.ordem > 1 && !d.provas?.includes(x.id));
  return q && PROVA_POR_ID(q.id);
}

/** começa a provação; devolve o motivo quando não pode. `forcado` é o comando de teste: pula a ordem */
export function iniciar(p: Player, poderId: string, onde: Vector3 = p.location, forcado = false): string | undefined {
  const d = getData(p);
  const def = PROVA_POR_ID(poderId);
  if (!def) return "Essa provação não existe.";
  const povo = povoDe(poderId)!;
  if (d.race !== povo) return `Essa provação é dos ${RACE_BY_ID.get(povo)!.plural}. ${d.race ? "Seu povo tem as próprias." : "Escolha um povo primeiro (use o Emblema)."}`;
  if (d.provas?.includes(poderId)) return "Essa provação já está cumprida.";
  const ordem = ordemDe(poderId);
  const antes = poderesDe(povo).find((x) => x.ordem > 1 && x.ordem < ordem && !d.provas?.includes(x.id));
  if (antes && !forcado) return `Antes desta, cumpra a provação "${PROVA_POR_ID(antes.id)?.nome}" (${antes.name}).`;
  if (estadoDe(p)?.id === poderId) return "Essa provação já está em curso. Veja o Diário.";
  const falta = forcado ? [] : requisitos(p, poderId);
  if (falta.length) return `Ainda não é a hora. Falta ${falta.join("; ")}.`;
  larga(p);
  cache.set(p.id, { raca: povo, id: poderId, e: 0, n: 0, m: { a: { x: onde.x, y: onde.y, z: onde.z } } });
  gravado.delete(p.id);
  grava(p);
  msg(p, `§6Provação: §f${def.nome}`);
  msg(p, `§7${textoDe(def.etapas[0], estadoDe(p)!)}`);
  return undefined;
}

const textoDe = (e: Etapa, E: Estado) => (typeof e.texto === "string" ? e.texto : e.texto(E));

function ctx(p: Player, E: Estado, S: Sinais, andou = 0): Ctx {
  const e = PROVA_POR_ID(E.id)!.etapas[E.e];
  const diz = (t: string) => {
    ultimoAviso.set(p.id, t);
    try {
      p.onScreenDisplay.setActionBar(t);
    } catch (x) {
      log("provação: aviso não mostrado", String(x));
    }
  };
  return {
    p,
    E,
    S,
    andou,
    diz,
    soma: (n = 1) => void (E.n = Math.min(e.meta, E.n + n)),
    zera: (porque) => {
      E.n = 0;
      diz("§e" + porque);
    },
    perde: (porque) => {
      E.n = Math.max(0, E.n - 1);
      diz("§e" + porque);
    },
  };
}
export const ultimoAviso = new Map<string, string>();
const segura = new Map<string, number>();

/** depois de qualquer mexida: avança de etapa, conclui, mostra e grava */
function assenta(c: Ctx, antes: number) {
  const { p, E } = c;
  if (cache.get(p.id) !== E) return;
  const def = PROVA_POR_ID(E.id)!;
  const e = def.etapas[E.e];
  if (cheio(e, E)) {
    limpaBando(p.id);
    E.e++;
    E.n = 0;
    for (const k of Object.keys(E.m)) if (k.startsWith("_")) delete E.m[k];
    const prox = def.etapas[E.e];
    if (!prox) return conclui(p, E.id);
    if (!prox.viajante) limpaViajante(p.id);
    grava(p);
    msg(p, `§a✔ §7${textoDe(prox, E)}`);
    sound(p.dimension, "random.orb", p.location, 0.8, 0.8);
    prox.entra?.(ctx(p, E, c.S));
  } else if (Math.floor(E.n) !== Math.floor(antes) && E.n > 0) {
    const passo = e.un === "s" ? 10 : e.un === "blocos" ? 10 : 1;
    if (Math.floor(E.n / passo) !== Math.floor(antes / passo)) c.diz(`§6${def.nome} §f${progresso(e, E)}`);
  }
  grava(p);
}
const progresso = (e: Etapa, E: Estado) => `${Math.floor(E.n)}/${e.meta}${e.un ? " " + e.un : ""}`;

/** um segundo da provação (o teste chama com os próprios sinais) */
function passo(p: Player, S: Sinais, andou: number) {
  const E = estadoDe(p);
  if (!E) return;
  const e = PROVA_POR_ID(E.id)!.etapas[E.e];
  const c = ctx(p, E, S, andou);
  const antes = E.n;
  e.seg?.(c);
  assenta(c, antes);
}
function fato(p: Player, f: Fato, S: Sinais = sinais(p)) {
  const E = estadoDe(p);
  if (!E) return;
  const e = PROVA_POR_ID(E.id)!.etapas[E.e];
  // o dano da última queda pode chegar depois de ela já ter encerrado a etapa
  if (f.t === "queda" && e.seguraQueda) segura.set(p.id, system.currentTick + 20);
  if (!e.ev) return;
  const c = ctx(p, E, S);
  const antes = E.n;
  e.ev(c, f);
  assenta(c, antes);
}

export function conclui(p: Player, poderId = estadoDe(p)?.id ?? proxima(p)?.id ?? ""): boolean {
  const def = PROVA_POR_ID(poderId);
  const d = getData(p);
  if (!def || d.race !== povoDe(poderId)) return false;
  larga(p);
  libera(p, poderId);
  markDirty(p);
  const nome = ABILITIES.get(poderId)?.name ?? poderId;
  const povo = RACE_BY_ID.get(d.race)!;
  try {
    showTitle(p, `${povo.color}${nome}`, { subtitle: "§7provação cumprida", fadeInDuration: 5, stayDuration: 70, fadeOutDuration: 20 });
  } catch (x) {
    log("provação: título não mostrado", String(x));
  }
  sound(p.dimension, "random.levelup", p.location, 1, 0.7);
  sound(p.dimension, "block.bell.hit", p.location, 1, 1.3);
  fx(p.dimension, "fendas:column", p.location, { color: [1, 0.9, 0.6, 1], radius: 0.7, count: 50, speed: 4 });
  fx(p.dimension, "fendas:spiral", p.location, { color: [1, 1, 1, 1], radius: 1.2, count: 40, speed: 3 });
  msg(p, `§o${povo.color}"${def.fim}"`);
  msg(p, liberado(p, poderId) ? `§a${nome} já está no Emblema.` : `§eProvação cumprida. Para usar ${nome}: ${falta(p, poderId)}`);
  return true;
}

export function zera(p: Player) {
  larga(p);
  const d = getData(p);
  delete d.provas;
  markDirty(p);
}

// ======================= o que o Diário mostra =======================
/** onde achar o povo quando não há vila por perto: uma pista, na voz do lugar */
function pista(p: Player, raca: string): string {
  const conta: Record<string, string> = {
    herdeiro: "Os teimosos fincam casa em campo aberto, onde a vista alcança.",
    shadar: "Os do Véu preferem mata fechada, brejo ou pinheiro velho, onde o sol pede licença.",
    mudapele: "O bando mora onde o mato muda de cheiro: selva, bambu, floresta funda.",
    feerico: "A Corte gosta de flor e de sombra de árvore: florestas e cerejais.",
    ventano: "Quem conversa com o vento mora onde ele passa primeiro: montanha e penhasco.",
    forjado: "Os despertos ficam perto de pedra: terra vermelha, serra, chão duro.",
  };
  if (!isOverworld(p.dimension)) return `${conta[raca]} Procure no mundo de baixo.`;
  const tipo = "vila_" + raca;
  const feita = structureSites()
    .filter((s) => s.type === tipo && s.status === "done" && s.center)
    .map((s) => s.center!);
  const L = feita.length ? feita : nearbySites(p.location, { group: "vila", regions: 4 }).filter((s) => s.type === tipo).map((s) => ({ x: s.cx, y: 0, z: s.cz }));
  const q = L.sort((a, b) => distXZ(a, p.location) - distXZ(b, p.location))[0];
  if (!q) return `${conta[raca]} Os nômades da estrada costumam saber mais.`;
  const d = distXZ(q, p.location);
  if (d < 80) return "A vila do seu povo está aqui. Procure quem tem Mestre no nome.";
  return `${conta[raca]} ${feita.length ? "Há uma vila deles" : "Contam que há sinal deles"} para o ${rumo(q.x - p.location.x, q.z - p.location.z)}, a uns ${Math.round(d / 100) * 100 || 100} blocos.`;
}

export function diarioProvacao(p: Player): string {
  const d = getData(p);
  if (!d.race) return "";
  const E = estadoDe(p);
  if (!E) {
    const q = proxima(p);
    return q ? `§6Provação: §f${q.nome}§r\n§7Quem é Mestre na vila do seu povo tem o que pedir. ${pista(p, d.race)}` : "§aTodas as provações cumpridas.";
  }
  const def = PROVA_POR_ID(E.id)!;
  const linhas = [`§6Provação: §f${def.nome}§r`, `§o§7"${def.pede}"§r`];
  def.etapas.slice(0, E.e + 1).forEach((e, i) => {
    if (i < E.e) return linhas.push(`§a✔ §8${textoDe(e, E)}`);
    linhas.push(`§e• §f${textoDe(e, E)}${e.meta > 1 ? ` §e(${progresso(e, E)})` : ""}`);
    if (e.viajante && E.m.v) linhas.push(`§7A pessoa está ${Math.round(longe(E.m.v, p.location))} blocos ao ${rumo(E.m.v.x - p.location.x, E.m.v.z - p.location.z)}.`);
    if (e.conversa && !e.viajante && distXZ(E.m.a, p.location) > 60) linhas.push(`§7A vila ficou ${Math.round(distXZ(E.m.a, p.location))} blocos ao ${rumo(E.m.a.x - p.location.x, E.m.a.z - p.location.z)}.`);
  });
  return linhas.join("\n");
}

// o fio só repete o que o Diário já diz: onde está quem espera e onde ficou quem pediu
doFio.prova = (p) => {
  const E = estadoDe(p);
  if (!E) return undefined;
  const e = PROVA_POR_ID(E.id)!.etapas[E.e];
  if (e.viajante) return E.m.v ?? "sem_lugar";
  return e.conversa && E.m.a ? E.m.a : "sem_lugar";
};

// ======================= conversas =======================
const retrato = (raca: string, papel: number) => retratoNpc(RACE_BY_ID.get(raca)!.idx, papel);

/** a etapa atual é conversar com este alguém? true = a conversa foi da provação */
async function assunto(p: Player, q: Quem, raca: string, mostra: Mostra, S: () => Sinais): Promise<boolean> {
  const E = estadoDe(p);
  if (!E || E.raca !== raca) return false;
  const conv = PROVA_POR_ID(E.id)!.etapas[E.e].conversa;
  const serve = conv && (conv.com === q.papel || (conv.com === "gente" && ["morador", "guarda", "missoes"].includes(q.papel)));
  if (!serve) return false;
  const c = ctx(p, E, S());
  const antes = E.n;
  const t = conv.fala(c, q);
  if (t === undefined) return false;
  // quem é da vila continua tendo as outras conversas
  const outro = q.papel === "mestre" || q.papel === "viajante" ? [] : ["§7Outro assunto"];
  if (typeof t === "string") {
    grava(p);
    return (await mostra(t, ["Entendi", ...outro])) !== 1;
  }
  const r = await mostra(t.fala, [...t.respostas, ...outro]);
  if (outro.length && r === t.respostas.length) return false;
  // a tela fica aberta o quanto quiser: nesse meio-tempo a provação pode ter mudado
  if (r < 0 || !p.isValid || estadoDe(p) !== E) return true;
  const etapa = E.e;
  const volta = t.vale(r);
  const passou = cheio(PROVA_POR_ID(E.id)!.etapas[etapa], E);
  assenta(c, antes);
  if (volta && p.isValid) await mostra(volta, [passou ? "Até mais" : "Entendi"]);
  return true;
}

/** morador, guarda e posto: chamado antes da conversa comum (quests/vila_conversa.ts) */
export const provaNaVila = (p: Player, q: QuemFala, mostra: Mostra, S: () => Sinais = () => sinais(p)): Promise<boolean> =>
  assunto(p, { tag: q.tag, nome: q.name, papel: q.role }, q.raceId, mostra, S);

const verOficio = () => (CONQUISTA.ligada ? "Falar de lições" : "Ver pergaminhos");

/** quem é Mestre na vila. true = seguir para os pergaminhos */
export async function mestreDaVila(p: Player, q: QuemFala, mostra?: Mostra, S: () => Sinais = () => sinais(p)): Promise<boolean> {
  const d = getData(p);
  if (d.race !== q.raceId) return true;
  const m: Mostra = mostra ?? ((fala, resp) => conversa(p, `${q.name}, Mestre`, fala, resp, retrato(q.raceId, 1)));
  if (await assunto(p, { tag: q.tag, nome: q.name, papel: "mestre" }, q.raceId, m, S)) return false;
  const E = estadoDe(p);
  if (E) {
    const def = PROVA_POR_ID(E.id)!;
    const r = await m(`"${def.pede}"\n\n${textoDe(def.etapas[E.e], E)}`, ["Sigo nela", verOficio()]);
    return r === 1;
  }
  const def = proxima(p);
  if (!def) return true;
  const cedo = requisitos(p, def.id);
  if (cedo.length) return (await m(`"Ainda não. Quem chega cedo demais volta quebrado, ou não volta."\n\n§7Antes da próxima provação: ${cedo.join("; ")}.`, ["Vou me preparar", verOficio()])) === 1;
  const r = await m(`"${def.pede}"`, ["Aceito a provação", verOficio(), "§7Agora não"]);
  if (r !== 0 || !p.isValid) return r === 1;
  const nao = iniciar(p, def.id, p.location);
  await m(nao ?? `${textoDe(def.etapas[0], estadoDe(p)!)}\n\n§7O Diário guarda o caminho, na página dos poderes do povo.`, ["Combinado"]);
  return false;
}

/** a pessoa na estrada */
export async function falaViajante(p: Player, mostra?: Mostra, S: () => Sinais = () => sinais(p)): Promise<boolean> {
  const E = estadoDe(p);
  if (!E) return false;
  const nome = E.m.nomeV ?? "Quem ficou";
  const m: Mostra = mostra ?? ((fala, resp) => conversa(p, `${nome}, na estrada`, fala, resp, retrato(E.raca, 3)));
  const foi = await assunto(p, { tag: "viajante", nome, papel: "viajante" }, E.raca, m, S);
  if (!foi) await m("Estou aqui. Não demore, que anoitece.", ["Já volto"]);
  return foi;
}

// ======================= cena: inimigos e a pessoa =======================
export const provaTeste = {
  /** quem o relógio não toca (o teste dá os passos) */
  parado: new Set<string>(),
  semCena: false,
  passo,
  fato,
  /** esquece o que está na memória, como um reinício do servidor */
  esquece: (p: Player) => {
    cache.delete(p.id);
    gravado.delete(p.id);
  },
};

function limpaBando(dono: string) {
  try {
    for (const e of world.getDimension("overworld").getEntities({ tags: ["fendas_prova:" + dono] })) e.remove();
  } catch (x) {
    log("provação: não recolhi os inimigos", String(x));
  }
}
function limpaViajante(dono: string) {
  try {
    for (const e of world.getDimension("overworld").getEntities({ tags: ["fendas_prova_npc:" + dono] })) e.remove();
  } catch (x) {
    log("provação: não recolhi a pessoa", String(x));
  }
}

const proximoBando = new Map<string, number>();
function chegamInimigos(p: Player, E: Estado, e: Etapa) {
  const b = e.bando!;
  const dim = p.dimension;
  const vivos = dim.getEntities({ tags: ["fendas_prova:" + p.id] }).filter(living);
  for (const v of vivos) if (distXZ(v.location, p.location) > 56) v.remove();
  const quer = Math.min(b.vez, e.un ? b.vez : Math.max(0, Math.ceil(e.meta - E.n)) || b.vez);
  if (vivos.length >= quer || system.currentTick < (proximoBando.get(p.id) ?? 0)) return;
  proximoBando.set(p.id, system.currentTick + 100);
  let onde: Vector3 | undefined;
  for (let i = 0; i < 16 && !onde; i++) {
    const a = rand.next() * Math.PI * 2,
      r = 10 + rand.next() * 6;
    const s = groundSpot(dim, Math.floor(p.location.x + Math.cos(a) * r), Math.floor(p.location.z + Math.sin(a) * r));
    if (s && Math.abs(s.y - p.location.y) <= 6) onde = s;
  }
  // debaixo da terra não há "topo": procura ar com chão na altura de quem está na prova
  for (let i = 0; i < 40 && !onde; i++) {
    const q = { x: Math.floor(p.location.x) + rand.int(-8, 8), y: Math.floor(p.location.y), z: Math.floor(p.location.z) + rand.int(-8, 8) };
    const bl = dim.getBlock(q);
    if (bl?.isAir && bl.above(1)?.isAir && !bl.below(1)?.isAir && !bl.below(1)?.isLiquid && distXZ(q, p.location) >= 4) onde = { x: q.x + 0.5, y: q.y, z: q.z + 0.5 };
  }
  if (!onde) return log("provação: sem chão para os inimigos perto de", p.name);
  for (let i = vivos.length; i < quer; i++) spawnMob(dim, b.tipo, onde, { tag: "fendas_prova:" + p.id, dmgmul: 0.7, name: b.nome && "§c" + b.nome })?.addTag("fendas_prova");
}

function mantemViajante(p: Player, E: Estado, dist: number) {
  const dim = world.getDimension("overworld");
  if (!E.m.v) {
    const a = rand.next() * Math.PI * 2;
    E.m.v = { x: Math.floor(E.m.a.x + Math.cos(a) * dist), z: Math.floor(E.m.a.z + Math.sin(a) * dist) };
    msg(p, `§7Alguém foi visto a ${Math.round(longe(E.m.v, p.location))} blocos ao §f${rumo(E.m.v.x - p.location.x, E.m.v.z - p.location.z)}§7.`);
    grava(p);
  }
  if (longe(E.m.v, p.location) > 48 || dim.getEntities({ tags: ["fendas_prova_npc:" + p.id] }).length) return;
  const at = groundSpot(dim, Math.floor(E.m.v.x), Math.floor(E.m.v.z));
  if (!at) {
    // água ou penhasco: anda o lugar um pouco e tenta de novo no próximo segundo
    E.m.v = { x: E.m.v.x + rand.int(-12, 12), z: E.m.v.z + rand.int(-12, 12) };
    return grava(p);
  }
  const n = dim.spawnEntity("fendas:npc" as never, at);
  n.addTag("fendas_prova_npc");
  n.addTag("fendas_prova_npc:" + p.id);
  n.addTag("fendas_papel");
  n.triggerEvent(`fendas:set_raca_${RACE_BY_ID.get(E.raca)!.idx}`);
  n.triggerEvent("fendas:set_papel_3");
  n.triggerEvent("fendas:fixar");
  n.nameTag = "§7Quem ficou na estrada";
  E.m.v = { x: at.x, y: at.y, z: at.z };
  grava(p);
}

// ======================= sensores do mundo =======================
const PISO = /copper|iron_block|smooth_stone|stone_bricks|polished|cut_|chiseled/;
export function sinais(p: Player): Sinais {
  const dim = p.dimension;
  const pos = { ...p.location };
  const tenta = <T>(oque: string, f: () => T, vazio: T): T => {
    try {
      return f();
    } catch (x) {
      log("provação: não li", oque, p.name, String(x));
      return vazio;
    }
  };
  const bloco = (q: Vector3) => tenta("o bloco", () => dim.getBlock(q)?.typeId ?? "", "");
  const item = () => tenta("a mão", () => p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand), undefined as ItemStack | undefined);
  const hora = world.getTimeOfDay();
  return {
    pos,
    noite: hora >= 13000 && hora < 23000,
    get luz() {
      return tenta("a luz", () => dim.getLightLevel({ x: pos.x, y: pos.y + 1.2, z: pos.z }) as number, 15);
    },
    get mao() {
      return item()?.typeId ?? "";
    },
    get arma() {
      const i = item();
      if (!i) return false;
      const k = weaponKind(i);
      return (!!k && k !== "fists") || /cajado|selo_|pistola|mosquete|bacamarte|rifle_bobina|repetidor/.test(i.typeId);
    },
    get chama() {
      const off = tenta("a outra mão", () => p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Offhand)?.typeId ?? "", "");
      return CHAMA.test(item()?.typeId ?? "") || CHAMA.test(off);
    },
    agachado: p.isSneaking,
    noChao: p.isOnGround,
    naAgua: p.isInWater,
    forma: formaDe(p)?.def.id ?? "",
    dia: world.getDay(),
    agora: Date.now(),
    get folhasAcima() {
      return tenta("as folhas", () => {
        for (let k = 2; k <= 12; k++) if (/leaves/.test(dim.getBlock({ x: pos.x, y: pos.y + k, z: pos.z })?.typeId ?? "")) return true;
        return false;
      }, false);
    },
    get olhar() {
      const v = p.getViewDirection();
      const l = Math.hypot(v.x, v.z) || 1;
      return { x: v.x / l, z: v.z / l };
    },
    get animal() {
      return tenta("os bichos", () => dim.getEntities({ location: pos, maxDistance: 4, families: ["mob"], excludeFamilies: ["monster", "player", "villager", "npc"] }).find((e) => !e.typeId.startsWith("fendas:") && living(e))?.id ?? "", "");
    },
    get gente() {
      return tenta("a gente", () => dim.getEntities({ location: pos, maxDistance: 4, tags: ["fendas_vila"] }).length > 0, false);
    },
    get inimigo() {
      return tenta("os inimigos", () => Math.min(999, ...dim.getEntities({ tags: ["fendas_prova:" + p.id] }).filter(living).map((e) => Math.hypot(e.location.x - pos.x, e.location.y - pos.y, e.location.z - pos.z))), 999);
    },
    get piso() {
      for (let x = -1; x <= 1; x++) for (let z = -1; z <= 1; z++) if (!PISO.test(bloco({ x: pos.x + x, y: pos.y - 0.5, z: pos.z + z }))) return false;
      return true;
    },
    get flores() {
      let n = 0;
      const lados = new Set<number>();
      for (let x = -4; x <= 4; x++)
        for (let z = -4; z <= 4; z++) {
          const r = Math.hypot(x, z);
          if (r < 1.8 || r > 4.5) continue;
          if (![0, 1, -1].some((y) => FLOR.test(bloco({ x: Math.floor(pos.x) + x, y: Math.floor(pos.y + 0.1) + y, z: Math.floor(pos.z) + z })))) continue;
          n++;
          lados.add(Math.round((Math.atan2(z, x) / Math.PI) * 4 + 8) % 8);
        }
      return { n, lados: lados.size };
    },
    bloco,
    noBau: (q, qual) =>
      tenta("o baú", () => {
        const box = dim.getBlock(q)?.getComponent("minecraft:inventory")?.container;
        let n = 0;
        for (let i = 0; box && i < box.size; i++) if (box.getItem(i)?.typeId === qual) n += box.getItem(i)!.amount;
        return n;
      }, 0),
  };
}

// ======================= relógio e eventos =======================
interface Olho {
  pos: Vector3;
  seg: Vector3;
  cd: number;
  esquiva: number;
  topo?: number;
  lufada: boolean;
}
const olhos = new Map<string, Olho>();
const ativos = () => world.getAllPlayers().filter((p) => !provaTeste.parado.has(p.id) && estadoDe(p));
const primeira = (raca: string) => poderesDe(raca).find((q) => q.ordem === 1)?.id ?? "";

// olhar fino: quedas, o uso da habilidade e as esquivas passam rápido demais para o passo de um segundo
system.runInterval(() => {
  for (const p of ativos()) {
    try {
      const E = estadoDe(p)!;
      const r = getRT(p);
      const hab = primeira(E.raca);
      const cd = r.cd.get(hab) ?? 0;
      const o = olhos.get(p.id);
      const pos = { ...p.location };
      if (!o) {
        olhos.set(p.id, { pos, seg: pos, cd, esquiva: r.dodgeUntil, lufada: false });
        continue;
      }
      const usou = cd > o.cd;
      const esquivou = r.dodgeUntil > o.esquiva;
      o.cd = cd;
      o.esquiva = r.dodgeUntil;
      const de = o.pos;
      o.pos = pos;
      if (usou) {
        if (hab === "lufada") o.lufada = true;
        const meus = p.dimension.getEntities({ tags: ["fendas_prova:" + p.id] }).filter(living);
        const ab = { x: pos.x - de.x, z: pos.z - de.z };
        const l2 = ab.x * ab.x + ab.z * ab.z || 1;
        const atravessou = meus.filter((e) => {
          const t = Math.max(0, Math.min(1, ((e.location.x - de.x) * ab.x + (e.location.z - de.z) * ab.z) / l2));
          return Math.hypot(e.location.x - de.x - ab.x * t, e.location.z - de.z - ab.z * t) <= 2;
        }).length;
        fato(p, { t: "usou", id: hab, perto: meus.filter((e) => distXZ(e.location, pos) <= 5.5).length, atravessou });
      }
      if (esquivou) fato(p, { t: "esquivou" });
      // descer escada de mão ou planar não é cair
      if (p.isClimbing || p.isGliding || p.isFlying) o.topo = undefined;
      else if (p.isOnGround || p.isInWater) {
        if (o.topo !== undefined && o.topo - pos.y >= 3) fato(p, { t: "queda", altura: o.topo - pos.y, lufada: o.lufada });
        o.topo = undefined;
        o.lufada = false;
      } else o.topo = Math.max(o.topo ?? pos.y, pos.y);
    } catch (e) {
      log("provação: olhar falhou", p.name, String(e));
    }
  }
}, 2);

system.runInterval(() => {
  for (const p of ativos()) {
    try {
      if (!living(p) || p.getGameMode() === GameMode.Spectator) continue;
      const o = olhos.get(p.id);
      const pos = { ...p.location };
      const d = o ? longe(o.seg, pos) : 0;
      if (o) o.seg = pos;
      passo(p, sinais(p), d > 20 ? 0 : Math.min(12, d)); // salto grande é teleporte, não caminhada
      const E = estadoDe(p);
      if (!E || provaTeste.semCena) continue;
      const e = PROVA_POR_ID(E.id)!.etapas[E.e];
      if (e.viajante) mantemViajante(p, E, e.viajante);
      if (e.bando && isOverworld(p.dimension)) chegamInimigos(p, E, e);
    } catch (x) {
      log("provação: passo falhou", p.name, String(x));
    }
  }
}, 20);

// sobras de quem saiu ou de um reinício
system.runInterval(() => {
  try {
    const vivos = new Map(world.getAllPlayers().map((p) => [p.id, p]));
    for (const e of world.getDimension("overworld").getEntities({ tags: ["fendas_prova"] })) {
      const dono = e.getTags().find((t) => t.startsWith("fendas_prova:"))?.slice("fendas_prova:".length);
      const p = dono ? vivos.get(dono) : undefined;
      const E = p && estadoDe(p);
      if (!E || !PROVA_POR_ID(E.id)!.etapas[E.e].bando) e.remove();
    }
    for (const e of world.getDimension("overworld").getEntities({ tags: ["fendas_prova_npc"] })) {
      const dono = e.getTags().find((t) => t.startsWith("fendas_prova_npc:"))?.slice("fendas_prova_npc:".length);
      const p = dono ? vivos.get(dono) : undefined;
      const E = p && estadoDe(p);
      if (!E || !PROVA_POR_ID(E.id)!.etapas[E.e].viajante) e.remove();
    }
  } catch (x) {
    log("provação: varredura falhou", String(x));
  }
}, 100);

function deFato(p: Player, f: Fato) {
  if (provaTeste.parado.has(p.id) || !estadoDe(p)) return;
  try {
    fato(p, f);
  } catch (x) {
    log("provação: fato não contado", p.name, f.t, String(x));
  }
}

world.afterEvents.entityHurt.subscribe((ev) => {
  const alvo = ev.hurtEntity;
  const quem = ev.damageSource.damagingEntity;
  if (ev.damage <= 0 || !alvo.isValid) return;
  if (alvo.typeId === "minecraft:player") {
    if (quem && quem.typeId !== "minecraft:player") deFato(alvo as Player, { t: "ferido", dano: ev.damage });
    return;
  }
  if (quem?.typeId !== "minecraft:player") return;
  const p = quem as Player;
  const inimigo = alvo.matches({ families: ["monster"] }) || alvo.hasTag("fendas_mob");
  const v = alvo.getViewDirection();
  const costas = v.x * (p.location.x - alvo.location.x) + v.z * (p.location.z - alvo.location.z) < 0;
  deFato(p, { t: "bateu", inimigo, animal: !inimigo && alvo.matches({ families: ["mob"] }), costas, alvo: alvo.id });
});
world.afterEvents.entityDie.subscribe((ev) => {
  const morto = ev.deadEntity;
  if (!morto?.isValid) return; // já sumiu do mundo: não há o que ler
  let dono: string | undefined;
  try {
    if (morto.typeId === "minecraft:player") return deFato(morto as Player, { t: "morreu" });
    dono = morto.getTags().find((t) => t.startsWith("fendas_prova:"))?.slice("fendas_prova:".length);
  } catch (x) {
    log("provação: não li quem morreu", String(x));
  }
  if (!dono) return;
  const p = world.getAllPlayers().find((x) => x.id === dono);
  if (p) deFato(p, { t: "matou", meu: true, porMim: ev.damageSource.damagingEntity?.id === dono, alvo: morto.id });
});
world.afterEvents.playerPlaceBlock.subscribe((ev) => deFato(ev.player, { t: "colocou", bloco: ev.block.typeId, pos: { ...ev.block.location } }));
world.beforeEvents.playerInteractWithEntity.subscribe((ev) => {
  const tags = ev.target.getTags();
  if (!tags.includes("fendas_prova_npc")) return;
  ev.cancel = true;
  const p = ev.player;
  const meu = tags.includes("fendas_prova_npc:" + p.id);
  system.run(() => {
    if (!meu) return msg(p, "§7Essa pessoa espera por outra.");
    falaViajante(p).catch((x) => log("provação: conversa interrompida", String(x)));
  });
});
world.afterEvents.playerLeave.subscribe((ev) => {
  cache.delete(ev.playerId);
  gravado.delete(ev.playerId);
  olhos.delete(ev.playerId);
  ultimoAviso.delete(ev.playerId);
});

// combat.ts pode ainda não existir quando este módulo roda (ciclo): registra depois
system.run(() =>
  hurtHooks.push((ev) => {
    if (ev.damageSource.cause !== "fall" || ev.hurtEntity.typeId !== "minecraft:player") return;
    const E = estadoDe(ev.hurtEntity as Player);
    if ((E && PROVA_POR_ID(E.id)!.etapas[E.e].seguraQueda) || system.currentTick < (segura.get(ev.hurtEntity.id) ?? 0)) ev.cancel = true;
  }),
);
// por último entre os ganchos: só aqui o dano já passou por todas as reduções
system.runTimeout(() => {
  hurtHooks.push((ev) => {
    if (ev.hurtEntity.typeId !== "minecraft:player") return;
    const p = ev.hurtEntity as Player;
    const E = estadoDe(p);
    if (!E || !PROVA_POR_ID(E.id)!.etapas[E.e].remonta || ev.damage < vidaNoGolpe(p) || formaDe(p)?.def.id === "desmontado") return;
    ev.cancel = true;
    E.m.caiu = true;
    system.run(() => {
      try {
        health(p)?.setCurrentValue(1);
        if (!transforma(p, desmontado)) health(p)?.setCurrentValue((health(p)?.effectiveMax ?? 20) * 0.4);
        msg(p, "§3Desmontado, não derrotado.");
      } catch (x) {
        log("provação: não desmontei", p.name, String(x));
      }
    });
  });
}, 14);

ganchos.vila = provaNaVila;
ganchos.mestre = mestreDaVila;
paginaPoderes.provacao = diarioProvacao;

// ======================= comando =======================
/** /fendas:provacao [id|conclui|zera] */
export function comandoProvacao(p: Player, arg = "") {
  const a = arg.toLowerCase().trim();
  if (a === "conclui") return void (conclui(p) || msg(p, "§7Não há provação para concluir."));
  if (a === "zera") return zera(p), msg(p, "§eProvações zeradas: o progresso e as já cumpridas.");
  if (a) {
    const nao = iniciar(p, a, p.location, true);
    if (nao) msg(p, `§c${nao}`);
    return;
  }
  msg(p, diarioProvacao(p) || "§7Escolha um povo primeiro (Emblema).");
  msg(p, `§8ids: ${poderesDe(getData(p).race).filter((q) => q.ordem > 1).map((q) => q.id).join(", ")}`);
}

system.beforeEvents.startup.subscribe((ev) => {
  ev.customCommandRegistry.registerCommand(
    {
      name: "fendas:provacao",
      description: "Começa (id), conclui ou zera as provações do povo (admin, teste)",
      permissionLevel: CommandPermissionLevel.GameDirectors,
      cheatsRequired: false,
      optionalParameters: [{ name: "opcao", type: CustomCommandParamType.String }],
    },
    (origin, arg?: string) => {
      const p = origin.sourceEntity;
      if (p?.typeId !== "minecraft:player") return { status: CustomCommandStatus.Failure, message: "Use dentro do jogo." };
      system.run(() => comandoProvacao(p as Player, arg));
      return { status: CustomCommandStatus.Success };
    },
  );
});
