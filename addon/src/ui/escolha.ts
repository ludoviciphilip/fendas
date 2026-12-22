// Telas de escolha de povo e origem (scripts/ui_escolha.py). A janela reabre a cada clique, no mesmo lugar, até confirmar ou voltar.
// Os botões têm lugar fixo pelo índice; os que vêm depois de "voltar" só levam texto e ícone para a tela.
import { Player } from "@minecraft/server";
import { ActionFormData } from "@minecraft/server-ui";
import { FOCO, clareia } from "./janela";

export type Linha = [texto: string, icone?: string];
export interface Tela {
  /** 4 letras: textura fig_<chave> */
  figura: string;
  nome: string;
  corpo: string;
  linhas: Linha[];
  confirmar: string;
  voltar: string;
  dados: Linha[];
}

/** devolve o índice escolhido, ou -1 se voltou ou fechou */
export async function escolhe(p: Player, tipo: "povo" | "origem", inicial: number, monta: (i: number) => Tela): Promise<number> {
  const marca = tipo === "povo" ? "frac:" : "forg:";
  let i = inicial;
  for (;;) {
    const t = monta(i);
    const f = new ActionFormData().title(marca + t.figura + t.nome).body(clareia(t.corpo));
    const poe = ([txt, ic]: Linha, foco = false) => {
      const s = (foco ? FOCO + "§r" : "") + clareia(txt);
      ic ? f.button(s, ic) : f.button(s);
    };
    t.linhas.forEach((l, n) => poe(l, n === i));
    poe([t.confirmar]);
    poe([t.voltar]);
    t.dados.forEach((l) => poe(l));
    const r = await f.show(p);
    if (!p.isValid || r.canceled || r.selection === undefined || r.selection > t.linhas.length) return -1;
    if (r.selection === t.linhas.length) return i;
    i = r.selection;
  }
}
