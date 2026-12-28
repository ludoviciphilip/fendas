import { HudElement, HudVisibility, Player, world } from "@minecraft/server";
import { estadoHud } from "./estado_hud";
import { getData } from "../core/data";
import { ganhoXp, getRT, maxMp, maxSt, exhausted, xpToNext } from "../combat/state";
import { selectedFor } from "../classes/abilities";
import { now, hudTitleSuppressed, vidaEfetiva } from "../core/util";
import { lockTarget } from "../combat/lockon";

/**
 * HUD no canto superior esquerdo: medalhão do nível, barras de vida, mana e stamina, habilidade selecionada,
 * overcarga, Forma Bestial e alvo travado.
 *
 * Os dados viajam num título com a marca HUD_MARK e campos de largura fixa. RP/ui/hud_screen.json (gerado por
 * scripts/gen_ui_hud.py) corta os campos, desenha as barras e esconde o título central enquanto a marca estiver lá.
 * Títulos de verdade usam showTitle() de core/util.ts, que pausa a HUD.
 */

export const HUD_MARK = "fhud:";
export const HUD_CAMPOS = 95; // onde começa o texto livre; gen_ui_hud.py confere este número

// glifos de scripts/gen_hud.py (RP/font/glyph_E1.png)
const G = { ocFull: "\uE109", ocEmpty: "\uE10A", racial: "\uE10C", ready: "\uE10D", beast: "\uE10E" };

/** valor máximo a partir do qual a barra passa para o tamanho seguinte (a, b, c, d) */
const TAMANHO = { hp: [24, 32, 40], mp: [70, 110, 150], st: [116, 148, 180] };
const letra = (max: number, cortes: number[]) => "abcd"[cortes.filter((c) => max >= c).length];
/** 0 a 100 em duas letras (aa, ab...). Campo que começa com dígito vira número no cliente e some da tela */
const nivel = (v: number, max: number) => {
  const f = max > 0 ? Math.max(0, Math.min(1, v / max)) : 0;
  const n = f > 0 ? Math.max(1, Math.round(100 * f)) : 0;
  return String.fromCharCode(97 + Math.floor(n / 26), 97 + (n % 26));
};
const campo = (t: string, n: number) => t.slice(0, n).padEnd(n);

/** rastro da vida perdida: espera um instante e desce até a vida atual */
const rastro = new Map<string, { v: number; hp: number; ate: number }>();
function rastroDe(id: string, frac: number, t: number): number {
  const r = rastro.get(id) ?? { v: frac, hp: frac, ate: 0 };
  if (frac < r.hp - 0.001) r.ate = t + 12;
  r.hp = frac;
  if (frac >= r.v) r.v = frac;
  else if (t >= r.ate) r.v = Math.max(frac, r.v - 0.025);
  rastro.set(id, r);
  return r.v;
}
world.afterEvents.playerLeave.subscribe((ev) => rastro.delete(ev.playerId));

/** folga, em graus, além da metade de um oitavo antes de trocar de letra: na divisa a fita não treme */
const FOLGA_RUMO = 4;
/** 0 = norte, no sentido do relógio de 45 em 45 graus (2 = leste); `antes` segura a última */
export function rumoDaBussola(yaw: number, antes?: number): number {
  const graus = (((yaw + 180) % 360) + 360) % 360; // yaw 0 olha para o sul; -90, para o leste
  if (antes !== undefined && Math.abs(((graus - antes * 45 + 540) % 360) - 180) <= 22.5 + FOLGA_RUMO) return antes;
  return Math.round(graus / 45) % 8;
}
const rumos = new Map<string, number>();
world.afterEvents.playerLeave.subscribe((ev) => rumos.delete(ev.playerId));
/** a letra do campo da bússola: a..h pelo rumo, z = escondida */
function rumoDe(p: Player, ligada: boolean): string {
  if (!ligada) return "z";
  const i = rumoDaBussola(p.getRotation().y, rumos.get(p.id));
  rumos.set(p.id, i);
  return "abcdefgh"[i];
}

/** monta a string da HUD para um jogador */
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

  let resto = "";
  const a = selectedFor(p);
  if (a) {
    const ready = r.cd.get(a.id) ?? 0;
    resto += `${a.racial ? G.racial : G.ready} ${t < ready ? `§7${a.name} §c${Math.ceil((ready - t) / 20)}s` : `§f${a.name}`}  `;
  }
  if (d.cls === "feiticeiro" && r.overcharge > 0) {
    const n = Math.max(0, Math.min(5, r.overcharge));
    resto += G.ocFull.repeat(n) + G.ocEmpty.repeat(5 - n) + " ";
  }
  if (t < r.beastUntil) resto += `${G.beast}§2Fera `;
  for (const linha of estadoHud) resto += linha(p);
  const lt = lockTarget(p);
  if (lt)
    try {
      const v = vidaEfetiva(lt);
      resto += `§c◎ ${v ? v.atual + "♥" : ""} `;
    } catch {}

  // XP: o quanto falta e, por alguns segundos, o que acabou de entrar; números grandes em milhares para caber
  const g = ganhoXp.get(p.id);
  const falta = xpToNext(d.lvl);
  const mil = (n: number) => (falta < 10000 ? `${Math.floor(n)}` : `${(Math.floor(n / 100) / 10).toFixed(1).replace(".", ",")}k`);
  const ganho = g && t < g.ate ? ` +${g.soma >= 10000 ? `${Math.floor(g.soma / 1000)}k` : g.soma}` : "";
  const base = `XP ${mil(d.xp)}/${mil(falta)}`;
  const xp = (base + ganho).length <= 20 ? base + ganho : base;
  const nv = d.lvl > 9 && d.lvl < 100 ? `Nv ${d.lvl}` : `Nv${d.lvl}`; // comprimento ímpar centraliza no campo de 7
  return (
    HUD_MARK +
    nivel(hp, hpMax) +
    nivel(rastroDe(p.id, hpMax > 0 ? hp / hpMax : 0, t), 1) +
    nivel(r.mp, mpMax) +
    nivel(r.st, stMax) +
    letra(hpMax, TAMANHO.hp) +
    letra(mpMax, TAMANHO.mp) +
    letra(stMax, TAMANHO.st) +
    (exhausted(p) ? "x" : "n") +
    campo(`Vida ${Math.ceil(hp)}/${Math.round(hpMax)}`, 16) +
    campo(`Mana ${Math.round(r.mp)}/${Math.round(mpMax)}`, 16) +
    campo(`Stamina ${Math.round(r.st)}/${Math.round(stMax)}`, 16) +
    campo(nv.padStart(nv.length + ((7 - nv.length) >> 1)), 7) +
    nivel(d.xp, falta) +
    campo(xp, 20) +
    rumoDe(p, d.bussola !== false) +
    (resto || " ")
  );
}

/** corações e bonequinho do jogo só aparecem com a HUD do Fendas desligada; confere o estado real, que pode mudar ao reentrar */
function telaDoJogo(p: Player, esconder: boolean) {
  const tela = p.onScreenDisplay;
  for (const el of [HudElement.Health, HudElement.PaperDoll, HudElement.Armor])
    if (tela.isForcedHidden(el) !== esconder) tela.setHudVisibility(esconder ? HudVisibility.Hide : HudVisibility.Reset, [el]);
}

/** chamado pelo laço de tick de combat.ts (a cada ~2-4 ticks); respeita a opção d.hud */
export function hud(p: Player) {
  if (hudTitleSuppressed(p)) return; // um título real (classe/raça/Zéfira/expedição...) está na tela
  const text = buildHudString(p);
  try {
    telaDoJogo(p, text !== undefined);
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
