/** Testes de câmera/game-feel com jogador simulado: scriptevent fendas:simcam */
import { EasingType, EquipmentSlot, GameMode, ItemStack, Player, system, world } from "@minecraft/server";
import { lugarDaTrava } from "../combat/camera_acao";
import { getRT } from "../combat/state";
import { spawnSimulatedPlayer } from "@minecraft/server-gametest";
import { log } from "../core/util";
import { camAtual, vaiPara, getCameraMode, isCameraMode, reapplyCameraMode, setCameraMode, zefiraIntroCam, CameraMode } from "../core/camera";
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

const MODES: CameraMode[] = ["acao", "ombro", "ombro_esq", "batalha", "vanilla"];
const KINDS: HitKind[] = ["light", "combo", "finisher", "heavy", "crit", "parry", "perfectDodge", "hurtBig"];

async function testaAcao(p: Player) {
  const r = getRT(p);
  setCameraMode(p, "acao");
  const espera = async (nome: string, id: string, max = 30) => {
    let n = 0;
    while (camAtual.get(p.id) !== id && n < max) await wait((n++, 1));
    check(nome, camAtual.get(p.id) === id, `${camAtual.get(p.id)} em ${n} ticks`);
  };
  const some = () => p.dimension.getEntities({ location: p.location, maxDistance: 24, families: ["monster"] }).forEach((e) => e.remove());
  some();
  r.lastCombat = r.lastSwingTick = -9999;
  await espera("explorando", "fendas:acao_explora");
  check("transição aceita pelo jogo", vaiPara(p, "fendas:acao_luta", 0.6));
  await espera("sem luta, desfaz", "fendas:acao_explora");
  r.lastCombat = system.currentTick;
  await espera("lutando", "fendas:acao_luta");
  const l = p.location;
  const c = p.dimension.spawnEntity("fendas:rei_sitiado" as never, { x: l.x + 8, y: l.y, z: l.z });
  r.lastCombat = system.currentTick;
  await espera("chefe perto abre a câmera", "fendas:acao_chefe");
  noThrow("câmera presa no alvo", () => p.camera.setCamera("fendas:trava", { location: lugarDaTrava(p, c.location), facingLocation: c.location, easeOptions: { easeTime: 0.12, easeType: EasingType.Linear } }));
  const q = lugarDaTrava(p, c.location), hd = p.getHeadLocation();
  check("fica atrás do jogador", q.x < hd.x - 2, `${(q.x - hd.x).toFixed(1)}`);
  c.remove();
  some();
  await wait(70);
  r.lastCombat = system.currentTick;
  await espera("sem chefe, volta ao plano de luta", "fendas:acao_luta");
  p.getComponent("minecraft:equippable")!.setEquipment(EquipmentSlot.Mainhand, new ItemStack("minecraft:iron_sword", 1));
  p.isSneaking = true;
  r.lastCombat = system.currentTick;
  await espera("golpe carregando fecha a câmera", "fendas:acao_carga");
  p.isSneaking = false;
  r.lastCombat = system.currentTick;
  await espera("soltou, volta à luta", "fendas:acao_luta");
  r.lastCombat = r.lastSwingTick = -9999;
  await espera("fim da luta, volta a explorar", "fendas:acao_explora");
  setCameraMode(p, "vanilla");
  await wait(8);
  check("no modo padrão a câmera de ação não mexe", !camAtual.has(p.id));
}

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

    await testaAcao(p);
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
