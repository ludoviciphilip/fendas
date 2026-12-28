/**
 * Presságio (combat/pressagio.ts): maldição, veneno, familiar, invocação, catalisador e sorte. Maldição e familiar são os
 * de verdade, com jogador e inimigo de mentira: roda no servidor e no node. scriptevent fendas:simpressagio
 */
import { system } from "@minecraft/server";
import { SKILLS, missingReq } from "../build/memory";
import { CATALYSTS, potenciaDe } from "../build/scaling";
import { DE_PRESSAGIO, chanceRara, duracaoDeEfeito, forcaDeEfeito, sorteDe, sorteExtra } from "../combat/pressagio";
import { getData } from "../core/data";
import { log } from "../core/util";
import { esticaRuim } from "../magia/ajustes";
import { potenciaDe as forcaDoFamiliar } from "../magia/familiares";
import { jogador } from "./sim_nivel";

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simpressagio]", n, x));
  log("----- sim pressagio começou -----");
  try {
    const com = (fe: number, int: number, pre: number) => {
      const p = jogador();
      const d = getData(p);
      d.cls = "bruxo";
      Object.assign(d.attr, { fe, int, pre });
      return p;
    };
    const nada = com(20, 10, 1), muito = com(20, 10, 40), fim = com(1, 1, 99);
    check("com 1 ponto nada muda", forcaDeEfeito(nada) === 1 && duracaoDeEfeito(nada) === 1 && sorteDe(nada) === 1);
    check("força e duração crescem, com teto", forcaDeEfeito(muito) > 1.3 && forcaDeEfeito(fim) < 1.6 && duracaoDeEfeito(fim) <= 1.4, `${forcaDeEfeito(muito).toFixed(3)} ${forcaDeEfeito(fim).toFixed(3)} ${duracaoDeEfeito(fim)}`);
    // a maldição: o golpe de cada segundo e quanto dura, pelas mesmas contas do feitiço (classes/abilities.ts)
    const foco = CATALYSTS["fendas:varinha_aprendiz"];
    const golpe = (p: ReturnType<typeof com>) => SKILLS.maldicao.base * potenciaDe(p, foco, true) * forcaDeEfeito(p);
    check("maldição mais forte com Presságio", golpe(muito) > golpe(nada) * 1.5, `${golpe(nada).toFixed(2)} → ${golpe(muito).toFixed(2)}`);
    check("maldição dura mais", esticaRuim(muito, 160) > esticaRuim(nada, 160) && esticaRuim(nada, 160) === 160, `${esticaRuim(nada, 160)} → ${esticaRuim(muito, 160)}`);
    check("no catalisador, Presságio nunca enfraquece quem já tinha Fé e Intelecto", [[20, 20, 1], [40, 40, 5], [10, 60, 30]].every(([f, i, pr]) => potenciaDe(com(f, i, pr), foco, true) >= potenciaDe(com(f, i, pr), foco)));
    check("fora do tema o catalisador ignora o Presságio", potenciaDe(muito, foco) === potenciaDe(nada, foco) && !DE_PRESSAGIO.has("orbe"));
    // o familiar
    check("familiar mais forte com Presságio", forcaDoFamiliar(com(10, 5, 30)) > forcaDoFamiliar(com(10, 5, 1)), `${forcaDoFamiliar(com(10, 5, 1))} → ${forcaDoFamiliar(com(10, 5, 30))}`);
    check("familiar de quem já tinha Fé não muda", forcaDoFamiliar(com(30, 5, 1)) === 1.4 && forcaDoFamiliar(com(30, 5, 20)) === 1.4);
    // requisitos
    const novo = jogador();
    const d = getData(novo);
    d.cls = "bruxo";
    Object.assign(d.attr, { fe: 5, int: 2, pre: 6 });
    check("Bruxo novo usa as duas magias do começo", !missingReq(novo, "maldicao").length && !missingReq(novo, "fogo_fatuo").length, missingReq(novo, "maldicao").join());
    Object.assign(d.attr, { fe: 20, int: 20, pre: 1 });
    check("sem Presságio a maldição do elo não sai", missingReq(novo, "maldicao_elo").some((x) => x.startsWith("Presságio")), missingReq(novo, "maldicao_elo").join());
    d.preLivre = ["maldicao_elo"];
    check("quem já a sabia continua usando", !missingReq(novo, "maldicao_elo").length);
    // sorte: de cada um, com teto, nunca somada entre jogadores
    check("item raro um pouco mais provável", chanceRara(muito, 0.1) > 0.1 && chanceRara(muito, 0.1) < 0.12, chanceRara(muito, 0.1).toFixed(4));
    check("o que cai quase sempre não muda", chanceRara(fim, 0.8) === 0.8);
    check("o vizinho sem Presságio não ganha nada", chanceRara(nada, 0.1) === 0.1);
    sorteExtra.push(() => 5);
    check("artefato de sorte entra pelo gancho e respeita o teto", sorteDe(nada) === 1.25, String(sorteDe(nada)));
    sorteExtra.pop();
  } catch (e) {
    fails++;
    log("FALHA [simpressagio] erro", String(e), (e as Error).stack ?? "");
  }
  log(`===== SIM (pressagio) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simpressagio") void run();
});
