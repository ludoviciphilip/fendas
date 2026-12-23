/** Câmera em mata fechada: varre posições e direções de verdade e confere se o ponto da câmera cai dentro de bloco.
 *  scriptevent fendas:simfolhas x y z */
import { GameMode, Player, Vector3, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { lugarDaTrava, pontoDoPreset, presetQueCabe, tapa } from "../combat/camera_acao";
import { log } from "../core/util";

async function run(c: Vector3) {
  const dim = world.getDimension("overworld");
  dim.runCommand(`tickingarea add circle ${c.x} ${c.y} ${c.z} 3 simfolhas`);
  const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
  await wait(80);
  const p = spawnSimulatedPlayer({ dimension: dim, x: c.x, y: c.y + 1, z: c.z }, "Andarilho" + (system.currentTick % 1000), GameMode.Creative) as unknown as Player;
  await wait(20);
  let n = 0, perto = 0, presa = 0, solta = 0;
  const tipos = new Map<string, number>();
  const exemplos: string[] = [];
  const dentro = (q: Vector3) => {
    const b = dim.getBlock(q);
    return b && tapa(dim, q.x, q.y, q.z) ? b.typeId : undefined;
  };
  const escolha = new Map<string, number>();
  for (let x = -12; x <= 12; x += 3)
    for (let z = -12; z <= 12; z += 3) {
      const col = { x: c.x + x + 0.5, z: c.z + z + 0.5 };
      let y = c.y + 4;
      while (y > c.y - 6 && !(dentro({ ...col, y: y - 1 }) && !dentro({ ...col, y }) && !dentro({ ...col, y: y + 1 }))) y--;
      if (y <= c.y - 6) continue;
      for (let a = 0; a < 360; a += 45) {
        p.teleport({ ...col, y }, { rotation: { x: a % 90 ? 15 : 0, y: a } });
        await wait(1);
        n++;
        const rad = (a * Math.PI) / 180;
        const q = lugarDaTrava(p, { recuo: 6.8, altura: 1.9, dir: { x: Math.sin(rad), z: -Math.cos(rad) }, lado: 0.9, ombro: 0.9, solto: 1, angulo: 0, anguloQuer: 0 }, true);
        perto += Math.hypot(q.x - p.location.x, q.z - p.location.z) < 1.2 ? 1 : 0;
        const t = dentro(q);
        if (t) {
          presa++;
          tipos.set(t, (tipos.get(t) ?? 0) + 1);
          const h = p.getHeadLocation();
          if (exemplos.length < 6) exemplos.push(`${t} jogador ${col.x},${y},${col.z} cabeça ${h.x.toFixed(1)},${h.y.toFixed(1)},${h.z.toFixed(1)} câmera ${q.x.toFixed(1)},${q.y.toFixed(1)},${q.z.toFixed(1)}`);
        }
        const id = presetQueCabe(p, "luta");
        escolha.set(id, (escolha.get(id) ?? 0) + 1);
        if (dentro(pontoDoPreset(p, id))) solta++;
      }
    }
  log("[simfolhas]", n, "casos | presa dentro de bloco:", presa, JSON.stringify([...tipos]), "coladas:", perto, "| solta:", solta, JSON.stringify([...escolha]));
  for (const e of exemplos) log("[simfolhas]", e);
  (p as unknown as { disconnect(): void }).disconnect();
  dim.runCommand("tickingarea remove simfolhas");
  log(`===== SIM (folhas) ${n > 50 && presa / n < 0.02 && solta / n < 0.05 ? "OK" : "FALHOU"} =====`);
}
system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id !== "fendas:simfolhas") return;
  const [x, y, z] = ev.message.split(" ").map(Number);
  run({ x: x || -808, y: y || 65, z: z || 231 }).catch((e) => log("ERRO [simfolhas]", String(e), "SIM (folhas) FALHOU"));
});
