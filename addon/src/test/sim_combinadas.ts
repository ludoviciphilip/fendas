/** Magias combinadas entre dois jogadores. scriptevent fendas:simcombinadas (SÓ no mundo de teste) */
import { system } from "@minecraft/server";
import { health, log } from "../core/util";
import { soltou } from "../magia/ajustes";
import { COMBINADAS, DESCANSO, JUNTOS, PERTO, combina, combinadasTeste } from "../magia/combinadas";
import { paraEfeitos } from "../magia/formas";
import { palco, wait } from "./sim_poderes_shadar";

const MAGIA: Record<string, string> = { fogo: "labareda", agua: "jato_dagua", gelo: "lanca_gelo", raio: "lanca_raios", luz: "lanca_solar", sombra: "garra_sombra" };

async function run() {
  await palco("combinadas", "herdeiro", 8700, async (T) => {
    const { check, p, amigo, C } = T;
    const q = amigo.p;
    const zera = async (longe = 3) => {
      paraEfeitos();
      T.limpa();
      combinadasTeste.soltas.clear();
      combinadasTeste.descansa.clear();
      await T.poe(T.eu, 0, 0);
      await T.poe(amigo, longe, 0);
      await wait(12);
    };
    check("não há par repetido", new Set(COMBINADAS.map((c) => [...c.de].sort().join("+"))).size === COMBINADAS.length);
    for (const c of COMBINADAS) {
      await zera();
      const e = await T.alvo(0, 8);
      await T.olha(e);
      const v = health(e)!.currentValue, a0 = health(q)!.currentValue;
      soltou(q, MAGIA[c.de[0]]);
      await wait(10);
      soltou(p, MAGIA[c.de[1]]);
      check(`${c.nome}: nasce, em qualquer ordem`, combinadasTeste.descansa.has(p.id) && combinadasTeste.descansa.has(q.id) && combina(c.de[1], c.de[0]) === c);
      await wait(70);
      const depois = e.isValid ? (health(e)?.currentValue ?? 0) : 0;
      check(`${c.nome}: fere o inimigo e poupa o amigo`, depois < v && health(q)!.currentValue >= a0, `${v} -> ${depois.toFixed(1)}`);
    }
    await zera();
    soltou(q, MAGIA.fogo);
    await wait(JUNTOS + 5);
    soltou(p, MAGIA.raio);
    check("fora do tempo não combina", !combinadasTeste.descansa.size);
    await zera(PERTO + 4);
    soltou(q, MAGIA.fogo);
    soltou(p, MAGIA.raio);
    check("longe demais não combina", !combinadasTeste.descansa.size);
    await zera();
    soltou(p, MAGIA.fogo);
    soltou(p, MAGIA.raio);
    check("sozinho não combina", !combinadasTeste.descansa.size);
    soltou(q, MAGIA.fogo);
    check("a segunda pessoa completa", combinadasTeste.descansa.size === 2);
    combinadasTeste.soltas.clear();
    const ate = combinadasTeste.descansa.get(p.id);
    soltou(q, MAGIA.agua);
    soltou(p, MAGIA.raio);
    check("há um descanso entre elas", combinadasTeste.descansa.get(p.id) === ate && DESCANSO > JUNTOS);
    paraEfeitos();
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcombinadas") void run().catch((e) => log("ERRO [simcombinadas]", String(e), (e as Error).stack ?? ""));
});
