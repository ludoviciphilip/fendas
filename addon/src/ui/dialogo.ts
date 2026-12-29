// Conversa com NPC: ponto único por onde passam as falas dos nômades.
// Tela própria (scripts/gen_ui.py → RP/ui/server_form.json): aparece quando o título começa com MARCA + retrato de 4 letras.
// Quem escolhe a janela padrão nas Opções recebe o formulário normal do jogo.
import { semPct } from "./janela";
import { Player } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { abreForm } from "./abre";
import { getData } from "../core/data";
import { log } from "../core/util";

const MARCA = "fdlg:"; // só ASCII: o binding do cliente compara este texto
export const retratoNpc = (racaIdx: number, papel: number) => `r${racaIdx}p${papel}`;
export const SEM_ROSTO = "nada";
/** quem tem modelo próprio (EXTRAS em scripts/gen_retratos.py), pelo id da casa ou do lugar */
export const RETRATOS: Record<string, string> = { torta: "bzul", toco: "bcan", palafita: "btab", alquimista: "alqu", circulo_druida: "drui" };

/**
 * A caixa da fala (scripts/gen_ui.py, fdlg_painel) tem 118 px de altura nas telas pequenas: cabem 7 linhas de 11 px sob o nome.
 * A largura do texto na menor tela (427 px virtuais) é 278 px; a folga cobre letra que medimos a menos.
 */
export const CAIXA = { linhas: 7, largura: 270 };

/** avanço de cada letra na fonte do jogo, em px virtuais; o que não está aqui anda 6 */
const AVANCO: Record<string, number> = {};
for (const [px, letras] of [[2, "i!,.:;|'í"], [3, "l`ìÌ"], [4, " I[]tÍîï"], [5, "\"()*<>fk{}"], [7, "@~"]] as const)
  for (const c of letras) AVANCO[c] = px;

/** mede a partir de `i` até passar de `limite`: devolve onde parou, a largura e se o negrito segue ligado */
function mede(t: string, i: number, limite: number, negrito: boolean): [number, number, boolean] {
  let px = 0;
  while (i < t.length) {
    if (t[i] === "§") {
      const c = t[i + 1];
      if (c === "l") negrito = true;
      else if (c !== "k" && c !== "m" && c !== "n" && c !== "o") negrito = false; // cor nova ou §r
      i += 2;
      continue;
    }
    const l = (AVANCO[t[i]] ?? 6) + (negrito && t[i] !== " " ? 1 : 0);
    if (px + l > limite) break;
    px += l;
    i++;
  }
  return [Math.min(i, t.length), px, negrito];
}
/** largura de um trecho sem quebra de linha: códigos § não ocupam nada; negrito soma 1 px por letra */
export const larguraDe = (t: string): number => mede(t, 0, Infinity, false)[1];

/** as linhas que o cliente desenha: respeita \n e linhas vazias, quebra entre palavras e parte a que não cabe sozinha.
 *  Cada letra é medida uma vez só: o jogo derruba o script que demora */
export function linhasDe(t: string, largura = CAIXA.largura): string[] {
  const out: string[] = [];
  let negrito = false;
  for (const paragrafo of t.split("\n")) {
    let linha: string | undefined;
    let usado = 0;
    for (let palavra of paragrafo.split(" ")) {
      let [, px, depois] = mede(palavra, 0, Infinity, negrito);
      if (linha !== undefined && usado + 4 + px <= largura) {
        linha += " " + palavra;
        usado += 4 + px;
        negrito = depois;
        continue;
      }
      if (linha !== undefined) out.push(linha);
      while (px > largura) {
        const [n, , nb] = mede(palavra, 0, largura, negrito);
        const corte = Math.max(1, n);
        out.push(palavra.slice(0, corte));
        palavra = palavra.slice(corte);
        negrito = nb;
        [, px, depois] = mede(palavra, 0, Infinity, negrito);
      }
      linha = palavra;
      usado = px;
      negrito = depois;
    }
    out.push(linha ?? "");
  }
  return out;
}

/** a cor e o estilo que continuam valendo no fim do trecho */
function corNoFim(t: string): string {
  let cor = "";
  let estilo = "";
  for (const [, c] of t.matchAll(/§(.)/g)) {
    if (c === "r") cor = estilo = "";
    else if ("klmno".includes(c)) estilo += `§${c}`;
    else {
      cor = `§${c}`;
      estilo = "";
    }
  }
  return cor + estilo;
}

const apara = (t: string) => t.replace(/^[ \n]+|[ \n]+$/g, "");

/** quebra a fala em páginas que cabem na caixa, de preferência entre parágrafos e frases */
export function paginas(t: string, max = CAIXA.linhas, largura = CAIXA.largura): string[] {
  const conta = (x: string) => linhasDe(x, largura).length;
  const out: string[] = [];
  let resto = apara(t);
  let cor = "";
  while (conta(cor + resto) > max) {
    // o maior começo, terminado entre duas palavras, que ainda cabe
    // (busca ao meio: um começo maior nunca ocupa menos linhas)
    const maior = (n: number, corte: (k: number) => number) => {
      let de = 0, ate = n;
      while (de < ate) {
        const k = (de + ate + 1) >> 1;
        if (conta(cor + resto.slice(0, corte(k))) <= max) de = k;
        else ate = k - 1;
      }
      return de;
    };
    const vaos = [...resto.matchAll(/[ \n]+/g)].map((m) => m.index!);
    const v = maior(vaos.length, (k) => vaos[k - 1]);
    // palavra maior que a página inteira: corta no meio
    const fim = v ? vaos[v - 1] : Math.max(1, maior(resto.length, (k) => k));
    const cabe = resto.slice(0, fim);
    const par = cabe.lastIndexOf("\n\n");
    let frase = 0;
    for (const m of cabe.matchAll(/[.?!…]["”]?(?=[ \n]|$)/g)) frase = m.index! + m[0].length;
    const corte = par > 0 && conta(cor + cabe.slice(0, par)) >= 3 ? par : frase && conta(cor + cabe.slice(0, frase)) >= 4 ? frase : fim;
    const pagina = cor + apara(resto.slice(0, corte));
    out.push(pagina);
    cor = corNoFim(pagina);
    resto = apara(resto.slice(corte));
  }
  out.push(cor + resto);
  return out;
}

async function mostra(p: Player, titulo: string, corpo: string, respostas: string[]): Promise<number> {
  const f = new ActionFormData().title(titulo).body(semPct(corpo));
  for (const r of respostas) f.button(semPct(r));
  try {
    const res = await abreForm(p, f, "conversa");
    return res.canceled || res.selection === undefined ? -1 : res.selection;
  } catch (e) {
    log("conversa interrompida", String(e));
    return -1;
  }
}

/** mostra a fala e devolve o índice da resposta; -1 se fechou */
export async function conversa(p: Player, quem: string, fala: string, respostas: string[], retrato = SEM_ROSTO): Promise<number> {
  if (getData(p).uiPadrao) return mostra(p, quem, fala + "\n ", respostas);
  const titulo = MARCA + (retrato.length === 4 ? retrato : SEM_ROSTO) + quem;
  // mede o texto já com o "por cento" que a tela mostra
  const pags = paginas(semPct(fala.replace(/^§[0-9a-v]/, ""))); // a fala usa a cor da tela; a cor do povo perde contraste no azul
  for (const pag of pags.slice(0, -1)) if ((await mostra(p, titulo, pag, ["Continuar"])) !== 0) return -1;
  return mostra(p, titulo, pags[pags.length - 1], respostas);
}
