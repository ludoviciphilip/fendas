/** Testes de câmera/game-feel com jogador simulado: scriptevent fendas:simcam */
import { GameMode, Player, system, world } from "@minecraft/server";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { log } from "../core/util";
import { getCameraMode, isCameraMode, reapplyCameraMode, setCameraMode, zefiraIntroCam, CameraMode } from "../core/camera";
import { dashFeel, dodgeFeel, feelEnabled, hitFeel, setFeelEnabled, HitKind } from "../combat/feel";

const wait = (t: number) => new Promise<void>((r) => system.runTimeout(() => r(), t));
let fails = 0;
function check(name: string, ok: boolean, extra = "") {
  if (!ok) fails++;
  log(`${ok ? "OK  " : "FALHA"} [câmera] ${name}${extra ? " — " + extra : ""}`);
}
/** chama fn e só falha se ela LANÇAR — nossas APIs engolem erro interno (ex.: setCamera em jogador simulado) e não devem derrubar o teste */
function noThrow(name: string, fn: () => void) {
  try {
    fn();
    check(name, true);
  } catch (e) {
    check(name, false, String(e));
  }
}

const MODES: CameraMode[] = ["ombro", "ombro_esq", "batalha", "vanilla"];
const KINDS: HitKind[] = ["light", "combo", "finisher", "heavy", "crit", "parry", "perfectDodge", "hurtBig"];

async function run() {
  fails = 0;
  log("===== SIM CÂMERA/FEEL =====");
  const ow = world.getDimension("overworld");
  const sp = world.getDefaultSpawnLocation();
  const p: Player = spawnSimulatedPlayer({ dimension: ow, x: sp.x + 0.5, y: 120, z: sp.z + 0.5 }, "Camera" + (system.currentTick % 1000), GameMode.Survival);
  await wait(20);
  try {
    check("isCameraMode valida só os 4 modos", isCameraMode("ombro") && !isCameraMode("qualquer_coisa"));

    for (const m of MODES) {
      noThrow(`setCameraMode(${m}) não lança`, () => setCameraMode(p, m));
    }
    noThrow("reapplyCameraMode não lança", () => reapplyCameraMode(p));
    check("getCameraMode lê o último modo salvo", getCameraMode(p) === "vanilla", getCameraMode(p));

    for (const k of KINDS) {
      noThrow(`hitFeel(${k}) não lança`, () => hitFeel(p, k));
    }
    noThrow("dodgeFeel não lança", () => dodgeFeel(p));
    noThrow("dashFeel não lança", () => dashFeel(p));

    noThrow("setFeelEnabled(false) não lança", () => setFeelEnabled(p, false));
    check("feelEnabled reflete o toggle", feelEnabled(p) === false);
    noThrow("hitFeel com feel desligado não lança", () => hitFeel(p, "heavy"));
    setFeelEnabled(p, true);

    noThrow("zefiraIntroCam não lança", () => zefiraIntroCam([p], { x: sp.x + 10, y: sp.y, z: sp.z + 10 }, { seconds: 1 }));
    await wait(30); // espera a restauração agendada rodar sem lançar em segundo plano
  } catch (e) {
    check("exceção não tratada no cenário", false, String(e));
  }
  try {
    (p as any).disconnect?.();
  } catch {}
  log(fails ? `===== SIM CÂMERA/FEEL: ${fails} FALHA(S) =====` : "===== SIM CÂMERA/FEEL OK =====");
}

system.afterEvents.scriptEventReceive.subscribe((ev) => {
  if (ev.id === "fendas:simcam") void run();
});
