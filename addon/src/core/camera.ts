/**
 * Duas câmeras: a clássica do Minecraft e a de ação. Modo guardado por jogador; troca rápida em alternaCamera().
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

export type CameraMode = "vanilla" | "acao";
const MODE_KEY = "fendas:camMode";
const DEFAULT_MODE: CameraMode = "vanilla";

/** presets custom registrados em BP/cameras/presets (null = câmera padrão do jogo, sem preset) */
const PRESET_ID: Record<CameraMode, string | null> = {
  vanilla: null,
  acao: "fendas:acao_explora",
};

export function isCameraMode(v: unknown): v is CameraMode {
  return v === "vanilla" || v === "acao";
}

/**
 * Escolha da câmera pela arma na mão (combat/camera_arma.ts); vale por cima da salva, sem apagá-la.
 * "primeira" conta como clássica para quem pergunta o modo: os efeitos já tratam a clássica como possível primeira pessoa.
 */
export const forcada = new Map<string, "primeira" | "acao">();
export const emPrimeira = (p: Player) => forcada.get(p.id) === "primeira";

export function getCameraMode(p: Player): CameraMode {
  const f = forcada.get(p.id);
  if (f) return f === "acao" ? "acao" : "vanilla";
  try {
    const v = p.getDynamicProperty(MODE_KEY);
    if (isCameraMode(v)) return v;
    if (typeof v === "string") return "acao"; // quem usava ombro ou batalha (saíram na 0.15.13)
  } catch {}
  return DEFAULT_MODE;
}

/** preset em uso na câmera de ação (vazio = o jogo resetou, reaplicar) */
export const camAtual = new Map<string, string>();
/** tick até o qual uma cena controla a câmera */
export const camOcupada = new Map<string, number>();

/** troca de preset com transição suave; sem suporte, troca seca */
export function vaiPara(p: Player, id: string, seg: number): boolean {
  try {
    if (seg > 0 && p.runCommand(`camera @s set ${id} ease ${seg} in_out_sine`).successCount < 1) p.camera.setCamera(id);
    else if (seg <= 0) p.camera.setCamera(id);
    camAtual.set(p.id, id);
    return true;
  } catch (e) {
    log("câmera: transição falhou", id, String(e));
    try {
      p.camera.setCamera(id);
      camAtual.set(p.id, id);
    } catch {}
    return false;
  }
}

/** aplica o preset sem alterar a preferência salva (usado no reapply e pela câmera de batalha) */
function applyPreset(p: Player, mode: CameraMode): boolean {
  try {
    const id = mode === "vanilla" && emPrimeira(p) ? "minecraft:first_person" : PRESET_ID[mode];
    camAtual.delete(p.id);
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
  forcada.delete(p.id); // escolha feita à mão vale até trocar de tipo de arma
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
  vanilla: "Clássica",
  acao: "Ação",
};

/** troca entre a clássica e a de ação (Agachar + usar o Diário, ou /fendas:camera). Durante uma cena só guarda a escolha */
export function alternaCamera(p: Player): CameraMode {
  const novo: CameraMode = getCameraMode(p) === "acao" ? "vanilla" : "acao";
  if ((camOcupada.get(p.id) ?? 0) > system.currentTick) (forcada.delete(p.id), p.setDynamicProperty(MODE_KEY, novo));
  else setCameraMode(p, novo);
  p.onScreenDisplay.setActionBar(`§7Câmera: §e${CAMERA_LABEL[novo]}`);
  return novo;
}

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
      camOcupada.set(p.id, system.currentTick + Math.round(totalSec * 20) + 2);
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
