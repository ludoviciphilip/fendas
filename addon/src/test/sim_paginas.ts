/**
 * Páginas da conversa: toda lição, com toda voz, e toda fala passada têm de caber na caixa (ui/dialogo.ts).
 * Não usa mundo nem boneco. Disparo: scriptevent fendas:simpaginas
 */
import { Player, system } from "@minecraft/server";
import { FONTE } from "../build/fontes";
import { log } from "../core/util";
import { MORADORES } from "../quests/alquimia";
import { VOZES } from "../quests/bruxas";
import { Licao, Voz, oferece } from "../quests/ensino";
import { MISSOES } from "../quests/etapas";
import "../quests/moldes/licoes";
import "../quests/moldes/licoes_casas";
import { pedidosDaAula } from "../quests/requisitos";
import { ABILITIES } from "../classes/abilities";
import { CAIXA, linhasDe, paginas } from "../ui/dialogo";
import { VOZ_COVEN } from "../world/coven_licoes";
import { MESTRES, VOZ_GUARDA } from "../world/vila_ensino";

const palavras = (t: string) => t.replace(/§./g, "").split(/\s+/).join("");

/** o que há de errado nas páginas desta fala; vazio = tudo certo */
export function problemas(fala: string): string[] {
  const pags = paginas(fala);
  const out: string[] = [];
  for (const [i, pg] of pags.entries()) if (linhasDe(pg).length > CAIXA.linhas) out.push(`página ${i + 1} com ${linhasDe(pg).length} linhas`);
  if (palavras(pags.join(" ")) !== palavras(fala)) out.push("texto perdido ou trocado");
  return out;
}

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simpaginas]", n, x));
  log("----- sim paginas começou -----");

  const vozes: [string, Voz][] = [
    ...Object.entries(VOZES),
    ...Object.entries(MORADORES).map(([k, m]) => [k, m.voz] as [string, Voz]),
    ...Object.entries(MESTRES).map(([k, m]) => [k, m.voz] as [string, Voz]),
    ["guarda", VOZ_GUARDA],
    ["coven", VOZ_COVEN],
  ];
  const trabalho = { fala: "§7Ajude a vila e a conversa muda.", botao: "Que trabalho a vila tem?", abre: async () => {} };
  const eu = { isValid: true } as unknown as Player;
  const maus: string[] = [];
  let licoes = 0;
  let telas = 0;
  let piorFalta = 0;
  for (const id of MISSOES.keys()) {
    const f = FONTE[id];
    if (!f) continue;
    licoes++;
    // o pior caso: todo requisito faltando de uma vez, e a confiança do povo
    const falta = [...pedidosDaAula(id).filter((x) => !x.startsWith("ser ")), "ser Respeitado dos Herdeiros de Aurora (reputação 0/300)"];
    const rotulo = f.surpresa ? f.pista : (ABILITIES.get(id)?.name ?? id);
    for (const [nome, voz] of vozes)
      for (const l of [{ id, rotulo, surpresa: !!f.surpresa, falta }, { id, rotulo, surpresa: !!f.surpresa, falta: [] }] as Licao[]) {
        let fala = "";
        await oferece(eu, async (t) => ((fala = t), -1), l, voz, { key: "sim" }, trabalho);
        const texto = fala.replace(/^§[0-9a-v]/, "");
        const ruim = problemas(texto);
        const primeira = paginas(texto)[0];
        if (l.falta.length) {
          const exigido = `Falta: ${falta.join(", ")}.`;
          if (!palavras(primeira).includes(palavras(exigido))) ruim.push("o que falta não está inteiro na 1ª página");
          if (!palavras(primeira).includes(palavras(rotulo))) ruim.push("o nome não está na 1ª página");
          piorFalta = Math.max(piorFalta, linhasDe(texto.slice(0, texto.indexOf("Falta:") + exigido.length)).length);
        }
        telas += paginas(texto).length;
        if (ruim.length) maus.push(`${id}/${nome}: ${ruim.join(", ")}`);
      }
  }
  check(`todas as lições cabem (${licoes} lições, ${vozes.length} vozes, ${telas} telas)`, licoes > 20 && !maus.length, maus.slice(0, 6).join(" | "));
  check("o que falta termina dentro da primeira tela", piorFalta <= CAIXA.linhas, `${piorFalta} linhas`);

  const longa = "§dUma fala comprida de propósito, com cor, que passa de uma tela. ".repeat(8) + "\n\n§6Título§r\n\n§7" + "palavra ".repeat(120) + "x".repeat(400);
  const pags = paginas(longa);
  check("texto enorme, com palavra sem espaço, cabe e não perde nada", !problemas(longa).length, problemas(longa).join(", "));
  check("a cor corrente segue para a página seguinte", pags.slice(1).every((pg) => pg.startsWith("§")), pags.map((pg) => pg.slice(0, 2)).join(""));
  check("linha vazia conta", linhasDe("a\n\nb").length === 3);
  check("código de cor não tem largura", linhasDe("§6§labc").length === 1 && paginas("§6abc").length === 1);

  log(`===== SIM (paginas) FIM: ${fails ? `${fails} FALHA(S)` : "tudo OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simpaginas") run().catch((e) => log("FALHA [simpaginas] erro:", String(e), (e as Error).stack ?? ""));
});
