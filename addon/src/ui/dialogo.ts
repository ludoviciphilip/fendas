// Conversa com NPC: ponto único por onde passam as falas dos nômades.
// Tela própria (scripts/gen_ui.py → RP/ui/server_form.json): aparece quando o título começa com MARCA + retrato de 4 letras.
// Quem escolhe a janela padrão nas Opções recebe o formulário normal do jogo.
import { semPct } from "./janela";
import { Player } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { getData } from "../core/data";
import { log } from "../core/util";

const MARCA = "fdlg:"; // só ASCII: o binding do cliente compara este texto
/** cabe sem rolagem na menor tela (427 px virtuais de largura) */
const PAGINA = 290;

export const retratoNpc = (racaIdx: number, papel: number) => `r${racaIdx}p${papel}`;
export const SEM_ROSTO = "nada";

/** quebra a fala em páginas, de preferência entre parágrafos e frases */
export function paginas(t: string, max = PAGINA): string[] {
  const out: string[] = [];
  let resto = t.trim();
  while (resto.length > max) {
    const janela = resto.slice(0, max);
    const par = janela.lastIndexOf("\n\n");
    const frase = Math.max(janela.lastIndexOf(". "), janela.lastIndexOf("? "), janela.lastIndexOf("! "));
    const corte = par > max * 0.3 ? par : frase > max * 0.3 ? frase + 1 : Math.max(janela.lastIndexOf(" "), max >> 1);
    out.push(resto.slice(0, corte).trim());
    resto = resto.slice(corte).trim();
  }
  out.push(resto);
  return out;
}

async function mostra(p: Player, titulo: string, corpo: string, respostas: string[]): Promise<number> {
  const f = new ActionFormData().title(titulo).body(semPct(corpo));
  for (const r of respostas) f.button(semPct(r));
  try {
    const res = await f.show(p);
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
  const pags = paginas(fala.replace(/^§[0-9a-v]/, "")); // a fala usa a cor da tela; a cor do povo perde contraste no azul
  for (const pag of pags.slice(0, -1)) if ((await mostra(p, titulo, pag, ["Continuar"])) !== 0) return -1;
  return mostra(p, titulo, pags[pags.length - 1], respostas);
}
