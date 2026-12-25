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
import { camOcupada } from "../core/camera";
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

/** tremor curto de quando uma magia grande sai; quem desligou o tremor ou está numa cena da câmera não sente */
export function tremorMagia(p: Player, forca: string) {
  if ((camOcupada.get(p.id) ?? 0) > system.currentTick) return;
  if (forca === "forte") shake(p, 0.04, 0.06, 0.18);
  else if (forca === "suprema") shake(p, 0.1, 0.1, 0.3);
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
  // v0.13.11: só no acerto (peso.ts); o tremor continua curto para não esconder as animações
  light: { positional: 0.03, rotational: 0.02, dur: 0.08, sounds: [["game.player.attack.strong", 0.75, 0.85], ["item.trident.hit", 0.3, 0.8]] },
  combo: { positional: 0.05, rotational: 0.03, dur: 0.1, sounds: [["game.player.attack.strong", 0.9, 0.75], ["item.trident.hit", 0.45, 0.7]] },
  finisher: { positional: 0.09, rotational: 0.05, dur: 0.14, sounds: [["game.player.attack.strong", 1, 0.62], ["item.trident.hit", 0.6, 0.6], ["mace.smash_ground", 0.5, 0.95]] },
  heavy: { positional: 0.11, rotational: 0.06, dur: 0.16, sounds: [["game.player.attack.strong", 1, 0.55], ["item.trident.hit", 0.6, 0.5], ["mace.heavy_smash_ground", 0.55, 0.85]] },
  crit: { positional: 0.04, rotational: 0.04, dur: 0.08, sounds: [["item.trident.hit", 0.5, 1.2]] },
  parry: { positional: 0.03, rotational: 0.06, dur: 0.1, sounds: [["item.shield.block", 0.6, 1.1]] },
  perfectDodge: { positional: 0, rotational: 0, dur: 0, sounds: [] },
  hurtBig: { positional: 0.1, rotational: 0.05, dur: 0.15, sounds: [["game.player.hurt", 0.6, 0.85]] },
};

/**
 * Chamado pelo combat.ts nos pontos de impacto. `p` é quem sente a câmera
 * (o atacante em combo/finisher/heavy/crit/parry, a própria vítima em
 * hurtBig/perfectDodge). `selfAsTarget` (opcional) só é usado para o
 * micro hit-stop de hurtBig.
 */
export function hitFeel(p: Player, kind: HitKind, peso = 1) {
  const cfg = CFG[kind];
  if (!cfg) return;
  shake(p, cfg.positional * peso, cfg.rotational * peso, cfg.dur);
  for (const [id, vol, pitch] of cfg.sounds) sound(p.dimension, id, p.location, vol, pitch / Math.sqrt(peso));
  if (kind === "perfectDodge") flash(p);
  if (kind === "hurtBig") system.run(() => microHitStop(p));
}

/** esquiva: whoosh bem leve, não deve cansar em uso repetido */
export function dodgeFeel(_p: Player) {}

/** dash/investida: idem, levemente mais forte que a esquiva */
export function dashFeel(_p: Player) {}
