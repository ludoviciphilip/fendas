import { Player } from "@minecraft/server";
import { getData } from "../core/data";
import { getRT, maxMp, maxSt, exhausted } from "../combat/state";
import { unlockedAbilities } from "../classes/abilities";
import { now, hudTitleSuppressed } from "../core/util";
import { lockTarget } from "../combat/lockon";

/**
 * HUD "Souls" no canto superior esquerdo: barras de Vida/Mana/Stamina +
 * selo de nível, slot da habilidade selecionada, pips de overcarga
 * (feiticeiro) e estado de Forma Bestial.
 *
 * Técnica: a string é enviada via onScreenDisplay.setTitle() prefixada com
 * um glifo privado (MARK, célula nunca usada do spritesheet
 * RP/font/glyph_E1.png, gerado por scripts/gen_hud.py). RP/ui/hud_screen.json
 * detecta esse marcador (substring check em #hud_title_text_string) para:
 *   1) esconder o título grande central de verdade (vanilla "title"/"title_background")
 *   2) mostrar um painel customizado no canto superior esquerdo com o texto
 *      (sem o marcador), que inclui os glifos das barras.
 * Quando o título não tem o marcador (títulos reais: troca de classe, Zéfira,
 * expedições...), o painel customizado fica invisível e o título central
 * aparece normalmente. Esse código NUNCA chama onScreenDisplay.setTitle()
 * diretamente nos outros lugares do add-on; use showTitle() de core/util.ts,
 * que marca uma janela de supressão lida por hudTitleSuppressed() abaixo
 * para esta função não brigar com o título real a cada poucos ticks.
 *
 * Mensagens transitórias (troca de habilidade, mana/stamina insuficiente,
 * cooldown) continuam no actionbar (classes/abilities.ts) — canal diferente,
 * não colidem mais com as barras.
 */

// marcador privado: nunca aparece em texto normal (glifo em branco na célula 0xFF de glyph_E1.png)
export const HUD_MARK = "fhud:"; // precisa bater com RP/ui/hud_screen.json

// glifos de scripts/gen_hud.py (RP/font/glyph_E1.png, U+E100..U+E1FF)
const G = {
  capL: "\uE100",
  capR: "\uE101",
  hpFull: "\uE102",
  hpEmpty: "\uE103",
  mpFull: "\uE104",
  mpEmpty: "\uE105",
  stFull: "\uE106",
  stEmpty: "\uE107",
  stFlash: "\uE108",
  ocFull: "\uE109",
  ocEmpty: "\uE10A",
  lvl: "\uE10B",
  racial: "\uE10C",
  ready: "\uE10D",
  beast: "\uE10E",
};

// knobs: quanto uma barra "cresce" (em segmentos) com o valor máximo do atributo,
// ao estilo Elden Ring (vida/mana/stamina maiores = barra mais comprida, até um teto).
const BAR_CFG = {
  hp: { minSegs: 10, maxSegs: 20, scaleMax: 40 },
  mp: { minSegs: 8, maxSegs: 16, scaleMax: 150 },
  st: { minSegs: 10, maxSegs: 18, scaleMax: 180 },
};

function segsFor(max: number, cfg: { minSegs: number; maxSegs: number; scaleMax: number }) {
  const t = Math.max(0, Math.min(1, max / cfg.scaleMax));
  return Math.round(cfg.minSegs + (cfg.maxSegs - cfg.minSegs) * t);
}

function segBar(frac: number, segs: number, full: string, empty: string) {
  const n = Math.max(0, Math.min(segs, Math.round(frac * segs)));
  return G.capL + full.repeat(n) + empty.repeat(segs - n) + G.capR;
}

/** monta a string da HUD para um jogador (exportado só para o mock de preview em gen_hud.py/testes manuais) */
export function buildHudString(p: Player): string | undefined {
  const d = getData(p);
  if (!d.hud) return undefined;
  const r = getRT(p);
  const t = now();

  const hpc = p.getComponent("minecraft:health");
  const hp = hpc ? Math.max(0, hpc.currentValue) : 0;
  const hpMax = hpc ? hpc.effectiveMax : 20;
  const mpMax = maxMp(d);
  const stMax = maxSt(d);

  const hpBar = segBar(hpMax > 0 ? hp / hpMax : 0, segsFor(hpMax, BAR_CFG.hp), G.hpFull, G.hpEmpty);
  const mpBar = segBar(mpMax > 0 ? r.mp / mpMax : 0, segsFor(mpMax, BAR_CFG.mp), G.mpFull, G.mpEmpty);
  const exh = exhausted(p);
  const stBar = segBar(stMax > 0 ? r.st / stMax : 0, segsFor(stMax, BAR_CFG.st), exh ? G.stFlash : G.stFull, G.stEmpty);

  let line4 = `${G.lvl}§fNv${d.lvl} `;
  const list = unlockedAbilities(p);
  if (list.length) {
    const a = list[Math.min(d.abil, list.length - 1)];
    const ready = r.cd.get(a.id) ?? 0;
    const mark = a.racial ? G.racial : G.ready;
    line4 += t < ready ? `${mark}§c${Math.ceil((ready - t) / 20)}s ` : `${mark}§a${a.name.slice(0, 12)} `;
  }
  if (d.cls === "feiticeiro" && r.overcharge > 0) {
    const n = Math.max(0, Math.min(5, r.overcharge));
    line4 += G.ocFull.repeat(n) + G.ocEmpty.repeat(5 - n) + " ";
  }
  if (t < r.beastUntil) line4 += `${G.beast}§2Fera `;
  const lt = lockTarget(p);
  if (lt)
    try {
      const h = lt.getComponent("minecraft:health");
      line4 += `§c◎ ${h ? Math.ceil(h.currentValue) + "♥" : ""} `;
    } catch {}

  return (
    `${HUD_MARK}${hpBar}§f ${Math.ceil(hp)}/${Math.round(hpMax)}\n` +
    `${mpBar}§f ${Math.round(r.mp)}/${Math.round(mpMax)}\n` +
    `${stBar}§f ${Math.round(r.st)}/${Math.round(stMax)}\n` +
    line4
  );
}

/** chamado pelo laço de tick de combat.ts (a cada ~2-4 ticks); respeita a opção d.hud */
export function hud(p: Player) {
  if (hudTitleSuppressed(p)) return; // um título real (classe/raça/Zéfira/expedição...) está na tela
  const text = buildHudString(p);
  try {
    // fadeIn/fadeOut 0 e stay longo: sem flicker entre atualizações seguidas, some rápido se d.hud for desligado e a HUD parar de ser chamada
    p.onScreenDisplay.setTitle(text ?? "", { fadeInDuration: 0, stayDuration: 100, fadeOutDuration: 0 });
  } catch {}
}

/**
 * Reservado para uso futuro caso a HUD precise rodar fora do laço de tick de
 * combat.ts (hoje `hud(p)` já é chamado de lá a cada tick par; não chame as
 * duas formas ao mesmo tempo, senão a HUD atualiza em dobro).
 */
export function startHud() {}
