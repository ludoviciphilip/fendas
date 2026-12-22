/** Diário: monta todas as abas com tudo apagado e com tudo aceso, e confere o aprendizado em grupo. Disparo: scriptevent fendas:simdiario */
import { GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { getData } from "../core/data";
import { log } from "../core/util";
import { ouviuBoato } from "../quests/pistas";
import { Aba, abas, monta, paginas } from "../ui/diario";
import { TEST_ZONE_X, TEST_ZONE_Z } from "./testzone";

async function run() {
  let fails = 0;
  const check = (n: string, ok: boolean, x = "") => (ok || fails++, log(ok ? "OK  " : "FALHA", "[simdiario]", n, x));
  const dim = world.getDimension("overworld");
  const cria = (n: string, dx: number) => spawnSimulatedPlayer({ dimension: dim, x: TEST_ZONE_X + dx, y: 200, z: TEST_ZONE_Z }, n + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
  const [p, perto, longe] = [cria("Andarilho", 0), cria("Questeiro", 5), cria("Cacador", 60)];
  const eu: Aba = { nome: "Eu", estrelas: [{ nome: "Atributos", luz: "acesa", figura: "dcc2", texto: "ficha", abre: async () => {} }] };
  const confere = (nome: string) => {
    const maus: string[] = [];
    let n = 0;
    abas(p, eu).forEach((a, i, todas) => {
      if (!a.estrelas.length || a.estrelas.length > 7) maus.push(a.nome + " tamanho");
      a.estrelas.forEach((e, k) => {
        for (const sei of [false, true]) {
          const t = monta(todas, i, k, sei, 6 + k);
          n++;
          if (t.botoes.length !== 23 || /undefined|NaN|\[object/.test(JSON.stringify(t)) || !t.corpo || !/^fdia:[a-z0-9]{4}./.test(t.titulo) || e.nome.length > 26) maus.push(`${a.nome}/${e.nome}`);
        }
      });
    });
    check(nome, !maus.length, `${n} páginas ${maus.join(", ")}`);
  };
  const todo = abas(p, eu);
  check("texto longo vira páginas e nada se perde", (() => { const t = "Uma frase de teste, nem curta nem longa. ".repeat(20).trim(); const q = paginas(t); return q.length > 1 && q.join(" ") === t; })(), `${todo.length} abas`);
  try {
    await new Promise<void>((r) => system.runTimeout(() => r(), 40));
    for (const q of [p, perto, longe]) Object.assign(getData(q), { pistas: [], pistasNovas: [], discoveries: [] });
    confere("diário vazio");
    ouviuBoato(p, 2);
    check("quem está perto aprende junto", !!getData(perto).pistas?.includes("ceu:mapa") && !getData(longe).pistas?.length);
    const umLado = abas(p, eu)[2].estrelas[2].texto;
    ouviuBoato(p, 6);
    const doisLados = abas(p, eu)[2].estrelas[2].texto;
    check("versões contraditórias aparecem só depois de ouvir as duas", !umLado.includes("diferente") && doisLados.includes("diferente"));
    check("pista repetida não duplica", getData(p).pistas!.filter((q) => q === "ceu:mapa").length === 1);
    for (let i = 0; i < 8; i++) ouviuBoato(p, i);
    getData(p).discoveries = ["castelo_ruinas:1,1", "forte_bandidos:1,1", "torre_mago:1,1", "acampamento_bandidos:1,1", "dungeon_cripta_neve:1,1", "dungeon_templo_selva:1,1", "dungeon_mina_deserto:1,1"];
    check("tudo aceso", abas(p, eu)[2].estrelas.concat(abas(p, eu)[5].estrelas).every((e) => e.luz !== "apagada"));
    confere("diário cheio");
  } catch (e) {
    fails++;
    log("ERRO [simdiario]", String(e), (e as Error)?.stack ?? "");
  }
  for (const q of [p, perto, longe]) (q as unknown as { disconnect(): void }).disconnect();
  log(`===== SIM (diario) ${fails ? `FALHOU (${fails})` : "OK"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simdiario") void run();
});
