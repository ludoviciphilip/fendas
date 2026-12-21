/**
 * v0.5: "game feel" de combate — shake de câmera, som em camadas e um
 * hit-stop bem curto, chamados pelo combat.ts do agente pai nos pontos de
 * impacto (hitFeel/dodgeFeel/dashFeel). Tudo é opcional e best-effort:
 * nunca lança para quem chama (try/catch em cada chamada de API, igual ao
 * resto do projeto) e respeita um toggle por jogador para quem enjoa ou
 * joga no Switch (performance/enjoo de movimento).
 *
 * Shake usa Player.camera.addShake (API de script ESTÁVEL em 2.12 — não
 * precisa do comando /camerashake nem de cheats). FOV "punch" foi
 * propositalmente deixado de fora: Camera.setFov não tem um jeito de ler o
 * FOV atual do jogador para restaurar com segurança (só existe setFov, sem
 * getFov), então "voltar ao normal" arriscaria sobrescrever um FOV custom
 * que o jogador já tinha nas configurações. Documentado como item pulado.
 */
import { CameraShakeType, Entity, Player, system } from "@minecraft/server";
import { clamp, log, sound } from "../core/util";

export type HitKind = "light" | "combo" | "finisher" | "heavy" | "crit" | "parry" | "perfectDodge" | "hurtBig";

const FEEL_KEY = "fendas:feelShake";

export function feelEnabled(p: Player): boolean {
  try {
    const v = p.getDynamicProperty(FEEL_KEY);
    return v !== false; // padrão: ligado
  } catch {
    return true;
  }
}
export function setFeelEnabled(p: Player, enabled: boolean) {
  try {
    p.setDynamicProperty(FEEL_KEY, enabled);
  } catch (e) {
    log("feel: setDynamicProperty falhou", String(e));
  }
}

function shake(p: Player, positional: number, rotational: number, durationSec: number) {
  if (!feelEnabled(p)) return;
  try {
    if (positional > 0) p.camera.addShake({ intensity: clamp(positional, 0, 4), duration: durationSec, type: CameraShakeType.Positional });
    if (rotational > 0) p.camera.addShake({ intensity: clamp(rotational, 0, 4), duration: durationSec, type: CameraShakeType.Rotational });
  } catch (e) {
    // jogadores simulados / câmera inválida: ignora silenciosamente
  }
}

/** flash branco bem curto e de baixa opacidade — só para a esquiva perfeita, sutil de propósito */
function flash(p: Player) {
  if (!feelEnabled(p)) return;
  try {
    p.camera.fade({ fadeColor: { red: 1, green: 1, blue: 1 }, fadeTime: { fadeInTime: 0.02, holdTime: 0.03, fadeOutTime: 0.14 } });
  } catch {}
}

/**
 * Hit-stop "de mentirinha": só no `hurtBig` (quando o PRÓPRIO jogador leva
 * um golpe grande) aplicamos uma lentidão de 2 ticks (0.1s) nele mesmo —
 * curto o bastante para não atrapalhar o controle, só dar um "soco" de
 * leitura ao impacto. NÃO aplicamos no atacante: travar o jogador que
 * acabou de acertar o finalizador atrapalharia o combo/input dele.
 * Pulamos de propósito o hit-stop "de verdade" (congelar os dois lados por
 * alguns ticks), pois a API estável só mexe em efeitos de status, não em
 * pausar o tempo local — testar em jogo se vale a pena manter.
 */
function microHitStop(target: Entity) {
  try {
    target.addEffect("slowness", 2, { amplifier: 3, showParticles: false });
  } catch {}
}

interface FeelCfg {
  positional: number;
  rotational: number;
  dur: number;
  sounds: [string, number, number][]; // id, volume, pitch
}
const CFG: Record<HitKind, FeelCfg> = {
  light: { positional: 0, rotational: 0, dur: 0, sounds: [] }, // golpe leve já tem o slash; shake aqui seria ruído a cada clique
  combo: { positional: 0.25, rotational: 0.3, dur: 0.08, sounds: [["hit", 0.3, 1.1]] },
  finisher: { positional: 0.6, rotational: 0.4, dur: 0.15, sounds: [["mace.smash_ground", 0.5, 1]] },
  heavy: { positional: 0.9, rotational: 0.5, dur: 0.2, sounds: [["mace.heavy_smash_ground", 0.6, 0.9]] },
  crit: { positional: 0.4, rotational: 0.55, dur: 0.12, sounds: [["item.trident.hit", 0.5, 1.2]] },
  parry: { positional: 0.3, rotational: 0.7, dur: 0.12, sounds: [["item.shield.block", 0.6, 1.1]] },
  perfectDodge: { positional: 0.25, rotational: 0.15, dur: 0.1, sounds: [] }, // já tem random.orb no combat.ts; só o flash extra
  hurtBig: { positional: 1.1, rotational: 0.6, dur: 0.25, sounds: [["game.player.hurt", 0.6, 0.85]] },
};

/**
 * Chamado pelo combat.ts nos pontos de impacto. `p` é quem sente a câmera
 * (o atacante em combo/finisher/heavy/crit/parry, a própria vítima em
 * hurtBig/perfectDodge). `selfAsTarget` (opcional) só é usado para o
 * micro hit-stop de hurtBig.
 */
export function hitFeel(p: Player, kind: HitKind) {
  const cfg = CFG[kind];
  if (!cfg) return;
  shake(p, cfg.positional, cfg.rotational, cfg.dur);
  for (const [id, vol, pitch] of cfg.sounds) sound(p.dimension, id, p.location, vol, pitch);
  if (kind === "perfectDodge") flash(p);
  if (kind === "hurtBig") system.run(() => microHitStop(p));
}

/** esquiva: whoosh bem leve, não deve cansar em uso repetido */
export function dodgeFeel(p: Player) {
  shake(p, 0.15, 0.1, 0.08);
}

/** dash/investida: idem, levemente mais forte que a esquiva */
export function dashFeel(p: Player) {
  shake(p, 0.2, 0.12, 0.08);
}
