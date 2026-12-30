// Diário em constelação (scripts/ui_diario.py). Cada aba tem até sete estrelas; a anotação aparece na página da direita.
// O texto é do personagem: o que viu, ouviu ou acha. A instrução direta fica a um clique, em "O que eu sei".
import { ARTEFATOS } from "../magia/artefatos_dados";
import { Player } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { abreForm } from "./abre";
import { getData } from "../core/data";
import { log } from "../core/util";
import { STEPS, currentStep } from "../quests/ato1";
import { rumo } from "../quests/chains";
import { encontrosDe } from "../quests/nomades";
import { notasAndarilho } from "../quests/andarilho";
import { NOME_PISTA, PISTA_DO_BOATO, leu, novidade, sabe } from "../quests/pistas";
import { PISTAS_MUNDO, idDiario } from "../quests/pistas_mundo";
import { decisoes } from "../quests/votacao";
import { paginaHistoria } from "../quests/historia1";
import { SONHOS, idSonho } from "../quests/sonhos";
import { nearbySites } from "../world/placement";
import { FOCO, clareia } from "./janela";

const T = "textures/ui/fendas/";
export const ESTRELAS = 7;

export interface Estrela {
  nome: string;
  /** apagada = ainda não sabe nada; nova = não leu */
  luz: "apagada" | "acesa" | "nova";
  figura: string;
  texto: string;
  /** resumo sem rodeios */
  sei?: () => string;
  /** abre um menu em vez de mostrar anotação */
  abre?: () => Promise<void>;
  /** troca a primeira aba por uma seção, na mesma tela; o ícone da aba volta */
  secao?: () => Aba;
  id?: string;
}
export interface Aba {
  nome: string;
  estrelas: Estrela[];
}

const ATO1: { nome: string; figura: string; antes: string; depois: string }[] = [
  { nome: "Quem eu sou", figura: "dca0", antes: "Acordei com um emblema na mão e nenhuma lembrança de quem me deu. Ele esquenta quando penso em casa. Qual casa?", depois: "O emblema parou de esquentar quando respondi. Acho que ele só queria ouvir da minha boca." },
  { nome: "A rachadura no ar", figura: "dca1", antes: "O caco que carrego zumbe perto do nada. Encostei o ouvido: tem vento lá dentro. Vento de algum lugar muito alto.", depois: "Do outro lado há um céu com chão. Alguém construiu um Santuário ali, e varre as escadas até hoje." },
  { nome: "Ilhas à deriva", figura: "dca2", antes: "Vistas do Santuário, as ilhas parecem cacos de um prato. As bordas combinam umas com as outras. Fiquei com vontade de conferir de perto.", depois: "Estive em todas. As bordas combinam mesmo. Isto aqui já foi uma coisa só." },
  { nome: "Mãos firmes", figura: "dcb0", antes: "Tem alguma coisa no alto, depois das ilhas, que faz o vento parar quando passa. Ainda tremo só de olhar. Preciso tremer menos.", depois: "Continuo com medo. Agora ele anda atrás de mim, e não na frente." },
  { nome: "O que o Mercador guarda", figura: "dcb1", antes: "O Mercador do Santuário olhou minhas mãos vazias e riu. Não foi por maldade. Disse que as penas que caem dos bichos daqui valem mais do que eu imagino.", depois: "Saí de lá com menos penas e mais ideias. Ele me desejou sorte como quem se despede." },
  { nome: "Três selos", figura: "dcb2", antes: "Algumas feras das ilhas têm nome. Alguém deu nome a elas. E carregam um selo do vento, como quem guarda uma carta que não sabe ler.", depois: "Três selos na mão. Juntos, eles pesam menos do que separados. Não gosto disso." },
  { nome: "A Rainha da Tempestade", figura: "dcc0", antes: "Todos dizem que ela precisa cair. Perguntei por quê a três pessoas e ouvi três respostas. Nenhuma olhou para cima enquanto falava.", depois: "Ela caiu. Eu esperava sentir alívio." },
];
const CEU: Record<string, { figura: string; texto: string; outra?: string }> = {
  estrela: { figura: "doa0", texto: "Uma pessoa na estrada jura que viu uma estrela piscar. Devagar. Passei a noite olhando para o céu. Contei as estrelas duas vezes e os números não bateram." },
  rachaduras: { figura: "doa1", texto: "Existe gente com rachaduras douradas na pele. Dizem que só dói quando alguém chama lá de cima. Quem chama? E por que só essa gente ouve?" },
  mapa: { figura: "doa2", texto: "Havia uma vila depois do morro. Quem mora perto não lembra de vila nenhuma.", outra: "Um mapa tem uma cidade a mais. O cartógrafo diz que não a desenhou, mas a letra é dele." },
  trovao: { figura: "dob0", texto: "Me disseram para prestar atenção no intervalo entre os trovões, porque parece alguém tomando fôlego. Agora não consigo mais ouvir de outro jeito." },
  desenho: { figura: "dob1", texto: "Uma criança desenhou o céu com todas as estrelas e uma linha curva no meio. Perguntaram o que era a linha. Ela disse: \"tá fechado\". Fechado como uma porta?" },
  sonhadores: { figura: "dob2", texto: "Três viajantes sonharam a mesma coisa na mesma noite. Nenhum quis contar o que era. Olhavam para cima. Eu também sonhei naquela semana, e não lembro com o quê." },
  passaros: { figura: "doc0", texto: "Os pássaros dão a volta em torno do Trono, todos na mesma distância. Bicho não respeita rei. Então, o que eles respeitam ali?" },
};
const LUGARES: { nome: string; tipos: string[]; figura: string; falta: string; texto: string }[] = [
  { nome: "Um castelo caído", tipos: ["castelo_ruinas"], figura: "dla0", falta: "Contam de um castelo que caiu sem que ninguém saiba quem o cercou.", texto: "Procurei marcas do cerco do lado de fora e não achei. Os portões foram trancados por dentro." },
  { nome: "O forte de estacas", tipos: ["forte_bandidos"], figura: "dla1", falta: "À noite, dá para ver uma luz onde não deveria haver ninguém.", texto: "Gente com fome construiu isto depressa. As estacas são novas. As panelas estão vazias." },
  { nome: "A torre torta", tipos: ["torre_mago"], figura: "dla2", falta: "Um mago morava longe de todos. As cartas dele pararam de chegar.", texto: "Há livros abertos na mesma página em três andares diferentes. Ele estava conferindo alguma coisa." },
  { nome: "Tendas na mata", tipos: ["acampamento_bandidos"], figura: "dlb0", falta: "Somem galinhas, carroças e, às vezes, quem ia na carroça.", texto: "Uma fogueira, três tendas, um espantalho com roupa boa demais. Alguém ali já teve uma fazenda." },
  { nome: "Criptas", tipos: ["dungeon_cripta_neve", "dungeon_cripta_afundada"], figura: "dlb1", falta: "Onde o chão guarda mortos antigos, a neve não derrete e a água não corre.", texto: "Os túmulos estão virados para baixo. Achei que era engano, até ver o segundo." },
  { nome: "O templo engolido", tipos: ["dungeon_templo_selva"], figura: "dlb2", falta: "A selva cresce mais depressa em volta de um certo lugar.", texto: "As raízes não derrubaram o templo. Elas o seguram." },
  { nome: "A mina sem dono", tipos: ["dungeon_mina_deserto"], figura: "dlc0", falta: "No deserto, uma mina foi abandonada em um único dia.", texto: "As ferramentas ficaram no chão, em fila. Não fugiram correndo. Foram embora em silêncio." },
];

function fenda(p: Player): Aba {
  const cur = currentStep(p);
  return {
    nome: "A Fenda",
    estrelas: ATO1.map((a, i): Estrela => {
      if (i > cur) return { nome: "...", luz: "apagada", figura: "nada", texto: "Há um espaço aqui, e ele tem o tamanho exato de alguma coisa que eu ainda não vivi." };
      const id = `ato1:${i}`;
      return { id, nome: a.nome, figura: a.figura, luz: i === cur ? "nova" : "acesa", texto: i < cur ? a.depois : a.antes, sei: () => (i < cur ? `§a${STEPS[i].title}: feito.` : `§f${STEPS[i].title}§r\n\n${STEPS[i].how}`) };
    }),
  };
}
function ceu(p: Player): Aba {
  return {
    nome: "O que dizem do céu",
    estrelas: Object.entries(CEU).map(([k, v]): Estrela => {
      const id = "ceu:" + k;
      if (!sabe(p, id)) return { nome: "...", luz: "apagada", figura: "nada", texto: "Sinto que alguém por aí sabe alguma coisa sobre isto. Gente que dorme ao relento repara mais no céu." };
      const ouvidos = PISTA_DO_BOATO.map((q, i) => (q === k ? i : -1)).filter((i) => i >= 0 && sabe(p, "boato:" + i));
      const texto = !v.outra ? v.texto : ouvidos.length > 1 ? `${v.texto}\n\n§7Outra pessoa conta diferente:§r\n${v.outra}\n\nSobra uma cidade ou falta uma?` : ouvidos[0] === PISTA_DO_BOATO.lastIndexOf(k) ? v.outra : v.texto;
      return { id, nome: NOME_PISTA[k], luz: novidade(p, id) ? "nova" : "acesa", figura: v.figura, texto };
    }),
  };
}
/** uma estrela só, com um boato por artefato de história que a pessoa ainda não tem */
const BOATOS_ARTEFATO: Record<string, string> = {
  reitor: "No observatório, um relógio perdeu uma hora e nunca achou.",
  tres_irmas: "Junto às três pedras, alguém costura de noite.",
  vila_feerico: "O povo da clareira guarda uma música para quem os ajuda.",
  circulo_druida: "Na árvore das quatro estações, um botão ainda não abriu.",
  torre: "Quem contava estrelas numa torre também lia a sorte.",
  cripta_afundada: "No fundo da água que reza, uma luz chora.",
  ator: "Num palco a céu aberto, no meio da mata, alguém ainda veste o rosto do último ato.",
};
function coisasQueFlutuam(p: Player): Estrela[] {
  const tem = getData(p).especiais ?? [];
  const faltam = ARTEFATOS.filter((a) => a.lugar && !tem.includes(a.id));
  if (!faltam.length) return [];
  return [{ nome: "Coisas que flutuam", luz: "acesa", figura: "doc2", texto: faltam.map((a) => BOATOS_ARTEFATO[a.lugar!]).join("\n\n") }];
}
function estrada(p: Player): Aba {
  const h = paginaHistoria(p);
  const flutua = coisasQueFlutuam(p);
  const e = [...notasAndarilho(p), ...encontrosDe(p)].slice(0, ESTRELAS - (h ? 1 : 0) - flutua.length);
  const hist: Estrela[] = h ? [{ id: h.id, nome: h.nome, luz: h.id ? "nova" : "acesa", figura: "dob1", texto: h.texto, sei: h.sei }] : [];
  return {
    nome: "Gente da estrada",
    estrelas: e.length || h
      ? hist.concat(flutua, e.map((n): Estrela => ({ nome: n.nome, luz: n.sei ? "nova" : "acesa", figura: "doc2", texto: n.texto, sei: n.sei ? () => n.sei! : undefined })))
      : [...flutua, { nome: "Páginas em branco", luz: "acesa", figura: "doc2", texto: "Dizem que a estrada, longe das vilas, tem mais gente do que parece. Gente com pressa, gente perdida e gente que perdeu alguma coisa." }],
  };
}
function sonhos(p: Player): Aba {
  const L = SONHOS.filter((s) => !s.fora && sabe(p, idSonho(s))).slice(0, ESTRELAS);
  const estrelas = L.map((s): Estrela => ({ id: idSonho(s), nome: s.nome, luz: novidade(p, idSonho(s)) ? "nova" : "acesa", figura: s.junto ? "dlc1" : "doc1", texto: s.nota }));
  if (estrelas.length < ESTRELAS)
    estrelas.push({ nome: "...", luz: "apagada", figura: L.length ? "nada" : "doc1", texto: L.length ? "Deixo a página seguinte em branco. Alguma noite ela se escreve." : "Acordo com a sensação de ter esquecido alguma coisa importante. Deixo esta página aberta ao lado da cama, para o caso de ela voltar." });
  return { nome: "Sonhos", estrelas };
}
function lugares(p: Player): Aba {
  const tipos = new Set((getData(p).discoveries ?? []).map((id) => id.split(":")[0]));
  return {
    nome: "Lugares",
    estrelas: LUGARES.map((l): Estrela => {
      // o nome em art/vilas é o começo do tipo (castelo_ruinas) ou o fim (dungeon_mina_deserto)
      const achei = PISTAS_MUNDO.filter((q) => l.tipos.some((t) => t.startsWith(q.arte) || t.endsWith(q.arte)) && sabe(p, idDiario(q)));
      const nova = achei.find((q) => novidade(p, idDiario(q)));
      const vi = achei.length > 0 || l.tipos.some((t) => tipos.has(t));
      return {
        id: nova && idDiario(nova),
        nome: vi ? l.nome : "...",
        luz: nova ? "nova" : vi ? "acesa" : "apagada",
        figura: vi ? l.figura : "nada",
        texto: vi ? [l.texto, ...achei.map((q) => `§6${q.nome}§r\n${q.texto}`)].join("\n\n") : l.falta,
        sei: () => {
          if (!p.dimension.id.endsWith("overworld")) return "Só consigo me orientar com os pés no mundo de baixo.";
          const s = l.tipos.flatMap((t) => nearbySites(p.location, { type: t, regions: 2 })).sort((a, b) => a.dist - b.dist)[0];
          return s ? `O mais próximo de que ouvi falar fica a uns ${Math.max(10, Math.round(s.dist / 50) * 50)} blocos ao ${rumo(s.cx - p.location.x, s.cz - p.location.z)}.` : "Não ouvi falar de nenhum por perto.";
        },
      };
    }),
  };
}

function decidimos(p: Player): Aba {
  const L = decisoes().slice(-ESTRELAS);
  return {
    nome: "O que decidimos",
    estrelas: L.length
      ? L.map((d): Estrela => ({
          nome: d.nome,
          luz: "acesa",
          figura: d.figura,
          texto: `§7${d.pergunta}§r\n\n${d.depois}\n\n${d.placar.map(([n, v]) => `${n}: §6${v}§r`).join("\n")}\n\n§7${d.presentes.includes(p.name) ? "Eu estava lá." : "Eu não estava lá."} Estavam: ${d.presentes.join(", ")}.`,
        }))
      : [{ nome: "Páginas em branco", luz: "acesa", figura: "dcc1", texto: "Deixei estas páginas para o que decidirmos juntos. Não escrevo a lápis: o que entrar aqui não sai mais." }],
  };
}

export const abas = (p: Player, eu: Aba): Aba[] => [eu, fenda(p), ceu(p), estrada(p), sonhos(p), lugares(p), decidimos(p)];

/** false = o texto rola com o analógico direito; true = páginas. Igual ao de scripts/ui_diario.py */
const PAGINAS = false;
// Páginas: o que não cabe na menor tela (427x240).
const LARGURA = 150;
const LINHAS = 6;
const LETRA: Record<string, number> = { i: 2, "!": 2, ".": 2, ",": 2, ":": 2, ";": 2, "'": 2, l: 3, í: 3, " ": 4, t: 4, I: 4, '"': 4, f: 5, k: 5, "(": 5, ")": 5 };
const larg = (t: string) => [...t.replace(/§./g, "")].reduce((n, c) => n + (LETRA[c] ?? 6), 0);
function linhas(t: string): number {
  return t.split("\n").reduce((n, l) => {
    let x = 0;
    let k = 1;
    for (const w of l.split(" ")) {
      const q = larg(w);
      if (x && x + 4 + q > LARGURA) k++, (x = q);
      else x += (x ? 4 : 0) + q;
    }
    return n + k;
  }, 0);
}
/** quebra entre parágrafos; só corta um parágrafo, entre frases, se ele não couber sozinho */
export function paginas(texto: string): string[] {
  const out: string[] = [];
  let cur = "";
  const poe = (t: string, sep: string) => {
    if (cur && linhas(cur + sep + t) > LINHAS) out.push(cur), (cur = t);
    else cur = cur ? cur + sep + t : t;
  };
  for (const par of texto.split("\n\n")) {
    if (linhas(par) <= LINHAS) {
      poe(par, "\n\n");
      continue;
    }
    let sep = "\n\n";
    let cor = "";
    for (const l of par.split("\n"))
      for (const [i, f] of l.split(/(?<=[.?!]"?) /).entries()) {
        poe(cor + f, i ? " " : sep);
        cor = f.match(/§./g)?.pop() ?? cor;
        if (cor === "§r") cor = "";
        sep = "\n";
      }
  }
  if (cur || !out.length) out.push(cur);
  return out;
}

/** monta os 23 botões na ordem que a tela espera; exportada para o teste */
export function monta(a: Aba[], aba: number, sel: number, sei: boolean, foco: number, pag = 0): { titulo: string; corpo: string; botoes: [string, string?][] } {
  const { estrelas } = a[aba];
  const e = estrelas[sel];
  const texto = sei && e.sei ? e.sei() : e.texto;
  const pags = paginas(texto);
  const menu = e.abre || e.secao;
  const cabeca = menu ? "" : `§7${a[aba].nome}§r\n`;
  if ((foco > 5 && foco < 13 && !estrelas[foco - 6]) || (foco === 15 && (!PAGINAS || pags.length < 2))) foco = 6 + sel;
  const icone = (i: number): [string, string] => ["", `${T}dia_aba${i}${i === aba ? "b" : "a"}`];
  const b: [string, string?][] = [0, 1, 2, 3, 4, 5].map(icone);
  for (let i = 0; i < ESTRELAS; i++) {
    const q = estrelas[i];
    b.push(q ? [(q.luz === "apagada" ? "§7" : "") + q.nome, `${T}dia_estrela_${i === sel && !q.abre && !q.secao ? "c" : q.luz === "apagada" ? "a" : q.luz === "nova" ? "d" : "b"}`] : ["-"]);
  }
  b.push([e.sei ? (sei ? "Voltar à anotação" : "O que eu sei") : "-"], ["Fechar"], [PAGINAS && pags.length > 1 ? `Página ${(pag % pags.length) + 1} de ${pags.length}` : "-"]);
  for (let i = 0; i < ESTRELAS - 1; i++) {
    const [x, y] = [estrelas[i], estrelas[i + 1]];
    b.push(x && y ? ["-", `${T}dia_fio${i}${x.luz !== "apagada" && y.luz !== "apagada" ? "b" : "a"}`] : ["-"]);
  }
  b.push(icone(6));
  b[foco] = [FOCO + "§r" + b[foco][0], b[foco][1]];
  return { titulo: "fdia:" + e.figura + (menu ? a[aba].nome : e.luz === "apagada" ? "Uma estrela apagada" : e.nome), corpo: clareia(cabeca + (PAGINAS ? pags[pag % pags.length] : texto)), botoes: b.map(([t, i]) => [clareia(t), i]) };
}

const onde = new Map<string, [aba: number, sel: number]>();
/** `eu` é a primeira aba: ficha do personagem e entrada dos menus */
export async function diario(p: Player, eu: () => Aba): Promise<void> {
  const pid = p.id;
  let [aba, sel] = onde.get(pid) ?? [0, 0];
  let foco = 6 + sel;
  let sei = false;
  let pag = 0;
  let secao: (() => Aba) | undefined;
  for (;;) {
    const a = abas(p, secao ? secao() : eu());
    sel = Math.min(sel, a[aba].estrelas.length - 1);
    onde.set(pid, [aba, sel]);
    const t = monta(a, aba, sel, sei, foco, pag);
    const f = new ActionFormData().title(t.titulo).body(t.corpo);
    for (const [txt, ic] of t.botoes) ic ? f.button(txt, ic) : f.button(txt);
    const id = a[aba].estrelas[sel].id;
    let r;
    try {
      r = await abreForm(p, f, "diário");
    } catch (e) {
      return log("diário interrompido", String(e));
    }
    if (!p.isValid) return;
    if (id) leu(p, id);
    const s = r.canceled ? undefined : r.selection;
    if (s === undefined || s === 14) return;
    if (s === 15) {
      pag++;
      foco = 15;
      continue;
    }
    pag = 0;
    if (s < 6 || s === 22) {
      aba = Math.min(s, 6);
      secao = undefined;
      sel = 0;
      sei = false;
      foco = s;
    } else if (s < 6 + ESTRELAS) {
      const e = a[aba].estrelas[s - 6];
      foco = s;
      if (!e) {
        foco = 6 + sel;
        continue;
      }
      sel = s - 6;
      sei = false;
      onde.set(pid, [aba, sel]);
      if (e.abre) return e.abre();
      if (e.secao) {
        secao = e.secao;
        sel = 0;
        foco = 6;
      }
    } else if (s === 13) {
      sei = !sei;
      foco = 13;
    } else foco = 6 + sel;
  }
}
