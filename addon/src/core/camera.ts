/**
 * v0.5: câmeras custom (ombro/ombro_esq/batalha) + modo persistido por jogador.
 *
 * Presets em BP/cameras/presets/*.json (gerados por scripts/gen_cameras.py),
 * baseados em minecraft:follow_orbit — ESTÁVEL desde 1.21.40 (sem toggle
 * experimental; só minecraft:third_person_boom ainda exige o experimento
 * "Creator Cameras", por isso não é usado aqui).
 *
 * Player.camera.setCamera() reresseta ao entrar no mundo, respawnar ou
 * trocar de dimensão — por isso o modo escolhido é persistido numa
 * dynamic property e reaplicado nesses três eventos (startCameraSystem()).
 *
 * O menu que deixa o jogador escolher o modo é responsabilidade do agente
 * pai (ui/menu.ts); aqui só expomos setCameraMode/getCameraMode.
 */
import { Player, system, world, Vector3 } from "@minecraft/server";
import { EasingType } from "@minecraft/server";
import { log, norm, sub } from "./util";

export type CameraMode = "vanilla" | "ombro" | "ombro_esq" | "batalha";
const MODE_KEY = "fendas:camMode";
const DEFAULT_MODE: CameraMode = "vanilla";

/** presets custom registrados em BP/cameras/presets (null = câmera padrão do jogo, sem preset) */
const PRESET_ID: Record<CameraMode, string | null> = {
  vanilla: null,
  ombro: "fendas:ombro",
  ombro_esq: "fendas:ombro_esq",
  batalha: "fendas:batalha",
};

export function isCameraMode(v: unknown): v is CameraMode {
  return v === "vanilla" || v === "ombro" || v === "ombro_esq" || v === "batalha";
}

export function getCameraMode(p: Player): CameraMode {
  try {
    const v = p.getDynamicProperty(MODE_KEY);
    if (isCameraMode(v)) return v;
  } catch {}
  return DEFAULT_MODE;
}

/** aplica o preset sem alterar a preferência salva (usado no reapply e pela câmera de batalha) */
function applyPreset(p: Player, mode: CameraMode): boolean {
  try {
    const id = PRESET_ID[mode];
    if (!id) p.camera.clear();
    else p.camera.setCamera(id);
    return true;
  } catch (e) {
    log("câmera: setCamera falhou", mode, String(e));
    return false;
  }
}

/** reaplica a câmera salva do jogador (join/respawn/troca de dimensão) */
export function reapplyCameraMode(p: Player) {
  applyPreset(p, getCameraMode(p));
}

/**
 * Escolhe e persiste o modo de câmera do jogador. Retorna false se o
 * preset não existir ou o setCamera falhar (ex.: jogador simulado/câmera
 * inválida) — quem chama decide se avisa o jogador.
 */
export function setCameraMode(p: Player, mode: CameraMode): boolean {
  try {
    p.setDynamicProperty(MODE_KEY, mode);
  } catch (e) {
    log("câmera: setDynamicProperty falhou", String(e));
    return false;
  }
  return applyPreset(p, mode);
}

/** nome pt-BR para menu (o agente pai decide onde mostrar) */
export const CAMERA_LABEL: Record<CameraMode, string> = {
  vanilla: "Padrão",
  ombro: "Ombro (direita)",
  ombro_esq: "Ombro (esquerda)",
  batalha: "Batalha (larga)",
};

// --------------- reaplica automaticamente quando o jogo reseta a câmera ---------------
export function startCameraSystem() {
  world.afterEvents.playerSpawn.subscribe((ev) => {
    // pequeno atraso: o cliente ainda está carregando a câmera recém-spawnada
    system.runTimeout(() => {
      try {
        if (ev.player.isValid) reapplyCameraMode(ev.player);
      } catch {}
    }, 5);
  });
  world.afterEvents.playerDimensionChange.subscribe((ev) => {
    system.runTimeout(() => {
      try {
        if (ev.player.isValid) reapplyCameraMode(ev.player);
      } catch {}
    }, 5);
  });
}

// --------------- v0.5: câmera cinemática da Zéfira ---------------
/**
 * Move a câmera livre para enquadrar o boss por alguns segundos quando o
 * sino toca, depois restaura a câmera escolhida por cada jogador — mesmo
 * que ele morra ou desconecte no meio do movimento (guard isValid em cada
 * etapa; a restauração roda de qualquer forma no timeout agendado).
 */
export function zefiraIntroCam(players: Player[], bossLoc: Vector3, opts: { seconds?: number } = {}) {
  const totalSec = opts.seconds ?? 2;
  const wide: Map<string, Vector3> = new Map();
  for (const p of players) {
    try {
      if (!p.isValid) continue;
      const dir = norm(sub(bossLoc, p.location));
      const camPos: Vector3 = { x: bossLoc.x - dir.x * 9, y: bossLoc.y + 5.5, z: bossLoc.z - dir.z * 9 };
      wide.set(p.id, camPos);
      p.camera.setCamera("minecraft:free", { location: camPos, facingLocation: bossLoc });
    } catch (e) {
      log("câmera zéfira: setCamera inicial falhou", String(e));
    }
  }
  // depois de um instante, aproxima com ease — dá sensação de "movimento de câmera"
  system.runTimeout(() => {
    for (const p of players) {
      try {
        if (!p.isValid) continue;
        const start = wide.get(p.id);
        if (!start) continue;
        const dir = norm(sub(bossLoc, p.location));
        const closer: Vector3 = { x: bossLoc.x - dir.x * 4.5, y: bossLoc.y + 2.5, z: bossLoc.z - dir.z * 4.5 };
        p.camera.setCamera("minecraft:free", {
          location: closer,
          facingLocation: bossLoc,
          easeOptions: { easeTime: Math.max(0.3, totalSec - 0.5), easeType: EasingType.OutSine },
        });
      } catch (e) {
        log("câmera zéfira: ease falhou", String(e));
      }
    }
  }, 4);
  // restaura sempre, independente de morte/desconexão nesse meio-tempo
  system.runTimeout(() => {
    for (const p of players) {
      try {
        if (!p.isValid) continue;
        p.camera.clear();
        reapplyCameraMode(p);
      } catch {}
    }
  }, Math.round(totalSec * 20));
}
