// Janela central do Fendas: mesmo uso do ActionFormData/MessageFormData, com o visual de scripts/gen_ui.py (RP/ui/server_form.json).
// Aparece quando o título começa com MARCA + retrato de 4 letras. Com "janelas padrão" nas Opções, sai o formulário normal do jogo.
import { Player } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { abreForm } from "./abre";
import { getData } from "../core/data";

const MARCA = "fjan:"; // só ASCII: o binding do cliente compara este texto
const MARCA_COMPACTA = "fcmp:"; // linhas baixas: sete cabem sem rolar até na menor tela
const MARCA_LATERAL = "fcri:"; // encostada à direita, sem escurecer a tela: o personagem aparece ao lado
export const FOCO = "~f~"; // começo do texto do botão que já abre selecionado
/** cores escuras do Minecraft somem no azul-noite: cada uma vira a versão clara */
const CLARA: Record<string, string> = { "0": "7", "1": "9", "2": "a", "3": "b", "4": "c", "5": "d", "8": "7" };
/** o cliente some com o "%" dos formulários (MCPE-238783): escrito por extenso, sempre aparece */
export const semPct = (t: string) => t.replace(/(\d)%/g, "$1 por cento");
export const clareia = (t: string) => semPct(t).replace(/§([0-58])/g, (_m, c: string) => "§" + CLARA[c]);
/** sem cor, e nunca começando com número: o cliente some com o título ao cortar a marca */
const semCor = (t: string) => t.replace(/§./g, "").replace(/^(?=\d)/, "§r");

export class Janela {
  private titulo = "";
  private corpo = "";
  private rosto = "nada";
  private marca = MARCA;
  private focado = -1;
  private botoes: [string, string | undefined][] = [];
  title(t: string) {
    this.titulo = t;
    return this;
  }
  body(t: string) {
    this.corpo = t;
    return this;
  }
  button(t: string, icone?: string) {
    this.botoes.push([t, icone]);
    return this;
  }
  button1(t: string) {
    return this.button(t);
  }
  button2(t: string) {
    return this.button(t);
  }
  compacta() {
    this.marca = MARCA_COMPACTA;
    return this;
  }
  lateral() {
    this.marca = MARCA_LATERAL;
    return this;
  }
  /** botão que abre selecionado: no controle, a janela reaberta continua onde estava */
  foco(i: number | undefined) {
    this.focado = i ?? -1;
    return this;
  }
  /** chave de retratoNpc() */
  retrato(chave: string) {
    if (chave.length === 4) this.rosto = chave;
    return this;
  }
  async show(p: Player): Promise<{ canceled: boolean; selection?: number; ocupado?: boolean }> {
    const padrao = !!getData(p).uiPadrao;
    const cor = padrao ? semPct : clareia;
    const f = new ActionFormData().title(padrao ? this.titulo : this.marca + this.rosto + semCor(this.titulo)).body(cor(this.corpo));
    this.botoes.forEach(([t, i], n) => {
      // o §r evita que o texto comece com número depois que o cliente tira a marca (ele sumiria da tela)
      const txt = (!padrao && n === this.focado ? FOCO + "§r" : "") + cor(t);
      i ? f.button(txt, i) : f.button(txt);
    });
    const r = await abreForm(p, f, semCor(this.titulo));
    return { canceled: r.canceled, selection: r.selection, ocupado: r.cancelationReason === "UserBusy" };
  }
}
