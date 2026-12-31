/** scriptevent fendas:simsondaguarda (SÓ no mundo de teste): guardião que nasce com a troca de IA x o que a recebe depois */
import { Entity, Player, system } from "@minecraft/server";
import { GUARDIAO } from "../world/lugares_poder";
import { TAG_GUARDA, eventoDeGuarda, guardasTeste } from "../world/guardioes";
import { spawnMob } from "../realm/mobs";
import { palco, wait } from "./sim_poderes_shadar";
import { log } from "../core/util";

async function run() {
  await palco("sondaguarda", "herdeiro", 7300, async (T) => {
    const { check, p, dim, C } = T;
    p.addEffect("resistance", 20000, { amplifier: 4, showParticles: false });
    // o defeito é o corpo pulando de um lado para o outro a cada tick; a versão anterior desta sonda contava também
    // quem só atrasava um passo atrás de um jogador que passava colado. Aqui o jogador fica parado e conta-se o pulo.
    const dif = (a: number, b: number) => Math.abs(((((a - b + 180) % 360) + 360) % 360) - 180);
    const ONDAS = 24, N = 6;
    const mede = async (L: Entity[], ticks: number, espera: number) => {
      const pulos = new Map<string, number>(), ant = new Map<string, number>();
      for (let k = 0; k < ticks; k++) {
        p.teleport({ x: C.x, y: C.y, z: C.z });
        for (const e of L) {
          const s = guardasTeste.estados.get(e.id);
          if (s) (s.fase = "livre"), (s.prox = system.currentTick + 100000);
        }
        await wait(1);
        for (const e of L) {
          if (!e.isValid) continue;
          const y = e.getRotation().y, a = ant.get(e.id);
          ant.set(e.id, y);
          if (k > espera && a !== undefined && dif(y, a) > 25) pulos.set(e.id, (pulos.get(e.id) ?? 0) + 1);
        }
      }
      return pulos;
    };
    for (const dom of ["raio", "sombra"] as const) {
      const g = GUARDIAO[dom]!;
      const conta = { depois: [0, 0, 0], nasce: [0, 0, 0] };
      for (let v = 0; v < ONDAS * 2; v++) {
        const modo = v % 2 ? "nasce" : "depois"; // alternados: o que muda com o tempo pesa igual nos dois
        const L: Entity[] = [];
        for (let i = 0; i < N; i++) {
          const a = (i / N) * Math.PI * 2;
          const e = spawnMob(dim, g.kind, { x: C.x + Math.sin(a) * 9, y: C.y, z: C.z + Math.cos(a) * 9 }, { tag: TAG_GUARDA, evento: modo === "nasce" ? eventoDeGuarda(g.kind) : undefined });
          if (!e) continue;
          e.addTag("fendas_teste");
          L.push(e);
        }
        const pulos = await mede(L, 45, 12);
        const tortos = L.filter((e) => (pulos.get(e.id) ?? 0) >= 6);
        conta[modo][0] += tortos.length;
        conta[modo][1] += L.length;
        if (tortos.length) {
          const alvos = tortos.map((e) => (e as unknown as { target?: Entity }).target?.typeId ?? "sem alvo");
          for (const e of tortos) e.isValid && e.triggerEvent("fendas:vira_guarda");
          const de = await mede(tortos, 30, 8);
          const cura = tortos.filter((e) => (de.get(e.id) ?? 0) < 4).length;
          conta[modo][2] += cura;
          log("[simsondaguarda]", dom, modo, `onda ${v}: ${tortos.length} pulando (${tortos.map((e) => pulos.get(e.id)).join()} pulos), alvo ${alvos.join()}; pedir de novo curou ${cura}`);
        }
        for (const e of L) {
          guardasTeste.estados.delete(e.id);
          if (e.isValid) e.remove();
        }
        await wait(4);
      }
      log("[simsondaguarda]", dom, `troca depois de nascer: ${conta.depois[0]} de ${conta.depois[1]}, curados ${conta.depois[2]}`);
      check(`${dom}: nasce com a troca, nenhum pula`, conta.nasce[1] === ONDAS * N && !conta.nasce[0], `${conta.nasce[0]} de ${conta.nasce[1]}, curados ${conta.nasce[2]}`);
    }
  });
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simsondaguarda") void run();
});
