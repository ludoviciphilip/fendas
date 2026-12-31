/**
 * v0.5 — sistema de animação client-driven do jogador ("combate visual").
 *
 * DIAGNÓSTICO (ver docs/DESIGN.md [v0.5] para a versão completa):
 *  `Entity.playAnimation()` funciona em mobs/NPCs comuns, mas na entidade
 *  `minecraft:player` ele não produz nenhum efeito visível: o player.json/
 *  player.entity.json vanilla só expõe UM ponto de entrada em
 *  `scripts.animate` ("root" → controller.animation.player.root), e esse
 *  controller nunca lê animações soltas tocadas por script — ele decide
 *  sozinho, a cada frame, o que tocar nos braços/pernas (idle, ataque
 *  vanilla, remar, atirar...). Uma chamada solta de playAnimation entra
 *  numa pilha que o próprio controller do jogador sobrescreve no frame
 *  seguinte. Resultado: nada muda (é um bug/limitação conhecida do
 *  Bedrock, não um erro de uso). Além disso o modelo em primeira pessoa
 *  usa bones e sub-controllers próprios (first_person_attack_controller),
 *  então mesmo se a chamada "pegasse" em 3ª pessoa o atacante não veria
 *  nada em 1ª pessoa.
 *
 * SOLUÇÃO: substituir o player.entity.json (RP) e o player.json (BP) pelos
 *  arquivos vanilla exatos (`ref/vanilla_rp`, `ref/vanilla_bp`) + duas
 *  entity properties client_sync (`fendas:act` int, `fendas:act_n` int de
 *  paridade p/ re-disparar a mesma ação duas vezes seguidas) + um NOVO
 *  animation controller (`controller.animation.fendas.player_acts`,
 *  RP/animation_controllers/fendas_player_acts.animation_controllers.json)
 *  adicionado a `scripts.animate` DEPOIS de "root", para que ele blende por
 *  cima nos bones que especificar (rightArm/leftArm/body/head/pernas) —
 *  o script só grava as duas properties com `Entity.setProperty`, o RP
 *  decide sozinho (via `query.property`) qual animação tocar.
 *  CAVEAT não verificável neste ambiente: não é possível confirmar em um
 *  cliente real que a engine não exige nenhum toggle de "Experimentos"
 *  para `client_sync` properties na entidade `minecraft:player`
 *  especificamente (outros add-ons que mexem em player.json, como "More
 *  Body Actions", pedem "Beta APIs" — mas por causa do uso de Script API
 *  deles, não necessariamente pela property em si). Testar com Luis no
 *  cliente antes de deploy; se o controller não disparar nada, o fallback
 *  documentado é usar apenas comandos `/playanimation` via scriptevent
 *  (mesmo princípio, sem properties) — ver docs/DESIGN.md.
 */
import { Entity, Player, system } from "@minecraft/server";
import { ANIM_TICKS } from "./blade_paths";
import { somemJunto, anim as rawAnim } from "../core/util";
import { CLIPES_SAIA, SAIAS_LONGAS } from "../realm/armaduras_dados";

// Mantido em sincronia com ACTS em scripts/gen_player_anims.py — a ordem
// É o índice usado na entity property `fendas:act` (int). "none" = 0.
export const ACTS = [
  "none",
  "s_c1", "s_c2", "s_c3", "s_fin", "s_heavy",
  "a_c1", "a_c2", "a_fin", "a_heavy",
  "m_c1", "m_fin", "m_heavy",
  "sp_c1", "sp_c2", "sp_c3", "sp_fin", "sp_heavy",
  "t_c1", "t_c2", "t_fin", "t_heavy",
  "f_c1", "f_c2", "f_c3", "f_fin", "f_heavy",
  "dodge", "dash", "slide", "mantle", "parry",
  "cast_forward", "cast_raise", "roar", "slam", "palm", "volley",
  "s_run", "s_dodge", "s_charge", "s_charged",
  "a_run", "a_dodge", "a_charge", "a_charged",
  "d_c1", "d_c2", "d_c3", "d_fin", "d_heavy", "d_run", "d_dodge", "d_charge", "d_charged",
  "h_c1", "h_c2", "h_fin", "h_heavy", "h_run", "h_dodge", "h_charge", "h_charged",
  "s_arte", "s_arte2", "a_arte", "sp_arte", "m_arte",
  "sp_run", "sp_dodge", "sp_charge", "sp_charged", "m_c2", "m_run", "m_dodge", "m_charge", "m_charged",
  "arte_giro", "arte_investida", "arte_pisao", "arte_execucao", "arte_vendaval", "arte_fenda", "arte_gancho", "arte_perfura", "arte_chuva",
  "arte_passo", "arte_grito", "arte_contra", "arte_revide", "arte_lunar", "arte_disco", "arte_furia", "arte_sombras", "arte_marca", "arte_lua", "arte_dragao", "arte_sino", "arte_mil", "arte_mare",
  "arte_jardim", "arte_valsa", "arte_racha", "arte_ciclone", "arte_colheita", "arte_punhais", "arte_veu", "arte_veneno", "arte_moinho", "arte_estande", "arte_ceifa", "arte_juizo", "arte_pele", "arte_abalo", "arte_relampago", "arte_andorinha", "arte_olhomar", "arte_arpao", "arte_tormenta", "arte_abraco", "arte_certeiro", "arte_ligeira", "arte_coronha", "arte_chumbo",
  "k_c1", "k_c2", "k_c3", "k_fin", "k_heavy", "k_run", "k_dodge", "k_charge", "k_charged",
  "arte_saque", "arte_flores", "arte_fluxo", "arte_rubra", "arte_embainha", "arte_desvia", "k_arte", "gs_c1", "gs_c2", "gs_fin", "gs_heavy", "gs_run", "gs_dodge", "gs_charge", "gs_charged", "arte_muralha", "arte_rebatida", "arte_enterro", "arte_teimosia", "arte_horizonte", "arte_ariete", "gs_tumulo", "gs_eclipse", "s_rosa", "a_bafo", "d_reflexo", "h_nevasca", "m_gigante", "sp_dragao", "t_abismo", "g_tocata",
  "ar_solta", "arte_estelar", "arte_recuo", "arte_olho", "g_tiro", "g_recarga", "p_tiro", "p_recarga", "ar_puxa", "b_tiro", "o_tiro",
  // 0.13.48: espada curta, machadinha, luvas, tridente
  "ss_c1", "ss_c2", "ss_c3", "ss_fin", "ss_heavy", "ss_run", "ss_dodge", "ss_charge", "ss_charged", "hx_c1", "hx_c2", "hx_c3", "hx_fin", "hx_heavy", "hx_run", "hx_dodge", "hx_charge", "hx_charged", "arte_pomo", "arte_vaivem", "arte_duelo", "arte_tesoura", "arte_legua", "arte_arremesso", "arte_lenha", "arte_rasteira", "arte_ricochete", "arte_crava", "gl_c1", "gl_c2", "gl_c3", "gl_fin", "gl_heavy", "gl_run", "gl_dodge", "gl_charge", "gl_charged", "arte_rajada", "arte_uppercut", "arte_tremor", "arte_agarra", "arte_ossos", "gl_pistao", "tr_c1", "tr_c2", "tr_c3", "tr_fin", "tr_heavy", "tr_run", "tr_dodge", "tr_charge", "tr_charged", "ss_partido", "hx_revoada",
  // instrumentos do Bardo (magia/bardo.ts); os clipes vêm da arte
  "toca_violino", "toca_tambores", "toca_sinos", "toca_harpa", "forte_violino", "forte_tambores", "forte_sinos", "forte_harpa",
  // Diário e Emblema em 3D (scripts/gen_andarilho.py): só sinal para o modelo na mão, sem clipe de corpo
  "di_abre", "di_fecha", "em_usa",
  // foice (0.16.2)
  "fc_c1", "fc_c2", "fc_fin", "fc_heavy", "fc_run", "fc_dodge", "fc_charge", "fc_charged", "fc_lanca", "fc_pega",
  // foices lendárias (0.16.4)
  "fc_colheita", "fc_badaladas",
  // Cinzas da foice (0.16.5)
  "fc_hora", "fc_finca", "fc_sulco", "fc_safra",
  // escudos (0.16.7): o clipe do corpo e o sinal para o escudo na mão; a postura em laço é `hold_esc` (playHold)
  "esc_ergue", "esc_segura", "esc_parry", "esc_quebra",
  // armas a vapor (0.16.9); vd_ar_volta é só sinal para o modelo na mão
  "vd_bs_tiro", "vd_bs_recarga", "vd_rv_tiro", "vd_rv_descarga", "vd_rv_recarga", "vd_ar_tiro", "vd_ar_volta", "vd_ar_recarga", "vd_mo_tiro", "vd_mo_recarga",
  // técnicas de tiro (0.16.13), no fim: tt_<arma>; duração em art/blockbench/build_player_tiro_<equipe>.py
  "tt_arco_curto", "tt_arco_longo", "tt_arco_roldanas", "tt_besta_manivela", "tt_mosquete", "tt_bacamarte", "tt_pistola", "tt_revolver_engrenagens", "tt_rifle_bobina", "tt_repetidor", "tt_arpao_vapor", "tt_morteiro_mao",
] as const;
export type ActName = (typeof ACTS)[number];
const ACT_INDEX: Record<string, number> = Object.fromEntries(ACTS.map((a, i) => [a, i]));

/** famílias de arma → prefixo usado nos ids de ação (ver combat.ts FAM) */
export const FAM_PREFIX: Record<string, string> = {
  sword: "s",
  axe: "a",
  dagger: "d",
  halberd: "h",
  mace: "m",
  katana: "k",
  greatsword: "gs",
  scythe: "fc",
  shortsword: "ss",
  hatchet: "hx",
  gauntlet: "gl",
  spear: "sp",
  trident: "tr",
  fists: "f",
};
/** id de ação de um passo de combo (1-based) para a família dada */
export function comboActId(familyId: string, step: number): ActName {
  const pfx = FAM_PREFIX[familyId] ?? "f";
  return `${pfx}_c${step}` as ActName;
}
export function finisherActId(familyId: string): ActName {
  const pfx = FAM_PREFIX[familyId] ?? "f";
  return `${pfx}_fin` as ActName;
}
export function heavyActId(familyId: string): ActName {
  const pfx = FAM_PREFIX[familyId] ?? "f";
  return `${pfx}_heavy` as ActName;
}

// --------------- liga/desliga (Diário → Opções), persistido no jogador ---------------
const ANIM_KEY = "fendas:animOff";
export function setAnimEnabled(p: Player, enabled: boolean) {
  try {
    p.setDynamicProperty(ANIM_KEY, enabled ? undefined : true);
  } catch {}
}
export function isAnimEnabled(p: Player): boolean {
  try {
    return p.getDynamicProperty(ANIM_KEY) !== true;
  } catch {
    return true;
  }
}

// --------------- disparo ---------------
// v0.5.3: o caminho por entity property + controller não aparece no cliente (teste do Luis:
// nada mexeu). O /playanimation, sim, funciona no jogador (D/E/F do /fendas:animteste).
// Todas as ações usam o MESMO controller ("fendas_act"): a nova substitui a anterior,
// então golpes não acumulam e a pose volta ao normal quando o clipe (não-loop) acaba.
export const lastAct = somemJunto(new Map<string, string>()); // para testes
/** ação em curso por jogador (para a postura não atropelar o golpe e a aura seguir a lâmina) */
export const actNow = new Map<string, { name: string; start: number; until: number }>();
/** com vestido longo, o golpe usa a versão de passo curto: as pernas ficam dentro do pano */
export function clipeDe(p: Player, name: string): string {
  try {
    if (CLIPES_SAIA.has(name) && SAIAS_LONGAS.has(p.getProperty("fendas:arm_calca") as number)) return `${name}_saia`;
  } catch {}
  return name;
}
export function playAct(e: Entity, name: ActName | string) {
  if (!(e instanceof Player)) {
    rawAnim(e, name);
    return;
  }
  if (!isAnimEnabled(e)) return;
  if (!name.endsWith("_hit")) lastAct.set(e.id, name);
  const t = system.currentTick;
  actNow.set(e.id, { name, start: t, until: t + (ANIM_TICKS[name] ?? 14) });
  try {
    e.runCommand(`playanimation @s animation.fendas.${clipeDe(e, name)} none 0.12 "query.any_animation_finished" fendas_act`);
  } catch {}
}
/**
 * Sinal para o modelo que está na mão (instrumentos do Bardo): `fendas:act` diz o gesto e a troca de `fendas:act_n` o recomeça.
 * Sem nome, desfaz o gesto em curso.
 */
export function sinalDoGesto(p: Player, name?: ActName) {
  try {
    p.setProperty("fendas:act", name ? ACT_INDEX[name] : 0);
    p.setProperty("fendas:act_n", Number(p.getProperty("fendas:act_n")) === 1 ? 0 : 1);
  } catch {}
}
/** quem está no ar pelo voo mágico: a postura da arma não toma o canal da de voo (weaponfx) */
export const noAr = new Set<string>();
/** postura em loop no mesmo canal (substituída por qualquer golpe; volta depois dele) */
export function playHold(p: Player, name: string) {
  if (!isAnimEnabled(p)) return;
  try {
    if (name === "none") p.runCommand(`playanimation @s animation.fendas.clear none 0.3 "query.any_animation_finished" fendas_act`);
    else p.runCommand(`playanimation @s animation.fendas.${clipeDe(p, name)} none 0.25 "query.is_sleeping || query.is_riding || query.is_swimming || query.is_gliding" fendas_act`);
  } catch {}
}
