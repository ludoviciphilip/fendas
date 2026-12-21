// ======================= REPUTAÇÃO POR RAÇA — tiers (v0.11) =======================
// Régua de 5 níveis usada nos diálogos de NPC e na página "Povos" do Diário. Os
// limiares de desconto/itens exclusivos continuam vivendo em RACES[].shop (campo `rep`,
// hoje 25/50 para a maioria + um item exclusivo extra em 70 = Honrado); esta régua é só
// de APRESENTAÇÃO (nome do tier + barra), não muda a lógica de compra existente.
export const REP_TIER_NAMES = ["Desconhecido", "Conhecido", "Amigo", "Honrado", "Exaltado"] as const;
export const REP_TIER_THRESHOLDS = [0, 20, 40, 70, 100] as const;

/** índice do tier (0..4) para uma reputação 0..100 */
export function repTierIndex(rep: number): number {
  let idx = 0;
  for (let i = 0; i < REP_TIER_THRESHOLDS.length; i++) if (rep >= REP_TIER_THRESHOLDS[i]) idx = i;
  return idx;
}
export function repTierName(rep: number): string {
  return REP_TIER_NAMES[repTierIndex(rep)];
}
/** barra de reputação em texto, ex. "§e[||||||----] 40/100 §7(Amigo)" */
export function repBar(rep: number, segs = 10): string {
  const n = Math.max(0, Math.min(segs, Math.round((rep / 100) * segs)));
  return `§e[${"|".repeat(n)}§8${"-".repeat(segs - n)}§e] §f${rep}/100 §7(${repTierName(rep)})`;
}
