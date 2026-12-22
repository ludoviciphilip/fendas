/** Votação: mínimo, maioria, empate, segunda rodada, saída no meio, registro e definitivo. scriptevent fendas:simvotacao */
import { GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { worldGet, worldSet } from "../core/data";
import { log } from "../core/util";
import { ENSAIO, Resultado, Votacao, abreVotacao, contagem, decidida, decisoes, emVotacao, impedimento, montaTela, vota } from "../quests/votacao";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simvotacao]", n, x));
  const dim = world.getDimension("overworld");
  const antes = decisoes();
  const antesAd = worldGet<Record<string, string>>("votacoes_adiadas", {});
  let mudou: number[] = [];
  const V = (id: string): Votacao => ({ ...ENSAIO, id: "sim_" + id, ensaio: false, decide: (o) => mudou.push(o) });
  const ps = ["Andarilho", "Questeiro", "Cacador", "Andarilho"].map((n, i) => spawnSimulatedPlayer({ dimension: dim, x: TEST_ZONE_X + i * 2, y: 200, z: TEST_ZONE_Z }, n + ((system.currentTick + i * 7) % 1000), GameMode.Creative) as unknown as Player);
  const rodada = async (v: Votacao, votos: number[][], entre?: () => void): Promise<Resultado | undefined> => {
    let r: Resultado | undefined;
    const pr = abreVotacao(ps[0], v);
    if (!pr) return undefined;
    void pr.then((q) => (r = q));
    for (const lista of votos) {
      await wait(4);
      lista.forEach((o, i) => o >= 0 && vota(ps[i].id, o));
      entre?.();
      await wait(24);
    }
    return r;
  };
  try {
    // nascem no ar: caindo, passariam do limite de distância e sairiam da votação
    await wait(30);
    for (let i = 0, y = 999; i < 60; i++) {
      const agora = Math.min(...ps.map((p) => p.location.y));
      if (Math.abs(agora - y) < 0.01 && ps.every((p) => p.isOnGround)) break;
      y = agora;
      await wait(10);
    }
    check("bonecos no chão e juntos", ps.every((p) => p.isOnGround), ps.map((p) => Math.round(p.location.y)).join());
    check("contagem até a cédula voltar", contagem(200).includes("●●●●●●●●●●") && contagem(61).includes("§f4§7") && contagem(0).includes("○○○○○○○○○○"), contagem(61));
    check("mínimo de três", !!impedimento(V("a"), 2) && !impedimento(V("a"), 3) && !impedimento(ENSAIO, 1));
    for (const n of [2, 3]) {
      const t = montaTela("P", "c", ENSAIO.opcoes.slice(0, n), 0, "Votar", "Fechar");
      check(`tela com ${n} opções`, t.botoes.length === 8 && t.botoes.slice(0, 3).filter((b) => b[1]).length === n);
    }
    let r = await rodada(V("maioria"), [[0, 1, 1, 1]]);
    check("maioria decide", r?.tipo === "decidida" && r.opcao === 1 && r.placar.join() === "1,3,0" && mudou.join() === "1", JSON.stringify(r));
    const d = decidida("sim_maioria");
    check("registro tem placar e presentes, sem dizer quem votou em quê", !!d && d.presentes.length === 4 && d.placar.length === 3 && !ps.some((p) => JSON.stringify({ ...d, presentes: [] }).includes(p.name)));
    check("definitiva", abreVotacao(ps[0], V("maioria")) === undefined);

    mudou = [];
    r = await rodada(V("dois"), [[0, 0, 1, 1], [0, 0, 0, 1]]);
    check("empate, e a segunda rodada decide", r?.tipo === "decidida" && r.opcao === 0 && mudou.join() === "0", JSON.stringify(r));
    mudou = [];
    r = await rodada(V("fora"), [[0, 0, 1, 1], [2, 2, 2, 0]]);
    check("segunda rodada só aceita as empatadas", r === undefined && emVotacao());
    [0, 1, 2].forEach((i) => vota(ps[i].id, 1));
    await wait(24);
    check("e termina com voto válido", !emVotacao() && mudou.join() === "1", mudou.join());
    mudou = [];
    r = await rodada(V("empate"), [[0, 0, 1, 1], [0, 0, 1, 1]]);
    check("dois empates não mudam nada", r?.tipo === "empate" && !mudou.length && !decidida("sim_empate"));
    check("e só dá para tentar outro dia", !!impedimento(V("empate"), 4));

    r = await rodada(V("saida"), [[0, 0, -1, -1]], () => {
      ps[2].teleport({ x: TEST_ZONE_X + 200, y: 200, z: TEST_ZONE_Z });
      ps[3].teleport({ x: TEST_ZONE_X + 200, y: 200, z: TEST_ZONE_Z });
    });
    check("saiu gente demais: cancela sem mudar", r?.tipo === "cancelada" && !mudou.length && !emVotacao(), JSON.stringify(r));
  } catch (e) {
    fails++;
    log("ERRO [simvotacao]", String(e), (e as Error)?.stack ?? "");
  }
  worldSet("decisoes", antes);
  worldSet("votacoes_adiadas", antesAd);
  for (const p of ps) (p as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (votacao) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simvotacao") void run();
});
