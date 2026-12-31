// ======================= ESCALONAMENTO (v0.8, estilo souls) =======================
// Letras E..S (S+ só em lendárias). bônus = Σ coef(letra) × curva(atributo).
// Armas: família → letras (overrides por lore de lendária). Catalisadores (cajado/selo) escalam magias.
import { marcasDe } from "../core/marcas";
import { VARINHAS } from "../magia/varinhas_dados";
import { EquipmentSlot, ItemStack, Player } from "@minecraft/server";
import { AttrKey, getData } from "../core/data";
import { total } from "../combat/state";
import { curvaArma, curve } from "../combat/curva";

export type Letter = "E" | "D" | "C" | "B" | "A" | "S" | "S+";
export const COEF: Record<Letter, number> = { E: 0.3, D: 0.55, C: 0.8, B: 1.0, A: 1.25, S: 1.5, "S+": 1.75 };
export const LETTER_COLOR: Record<Letter, string> = { E: "§7", D: "§f", C: "§a", B: "§b", A: "§d", S: "§6", "S+": "§c" };
export type Scaling = Partial<Record<AttrKey, Letter>>;

export { curve, curvaArma };
export function scaleBonus(p: Player, sc: Scaling): number {
  const d = getData(p);
  let b = 0;
  for (const [k, L] of Object.entries(sc) as [AttrKey, Letter][]) b += COEF[L] * curve(total(d, k));
  return b;
}
export function bonusArma(p: Player, sc: Scaling): number {
  const d = getData(p);
  let b = 0;
  for (const [k, L] of Object.entries(sc) as [AttrKey, Letter][]) b += COEF[L] * curvaArma(total(d, k));
  return b;
}
export function fmtScaling(sc: Scaling): string {
  const NAMES: Record<string, string> = { vig: "VIG", fol: "FOL", men: "MEN", for: "FOR", des: "DES", int: "INT", fe: "FÉ", pre: "PRE" };
  const parts = (Object.entries(sc) as [AttrKey, Letter][]).map(([k, L]) => `${NAMES[k]} ${LETTER_COLOR[L]}${L}§r`);
  return parts.length ? parts.join("  ") : "§7—";
}

// ---------------- armas ----------------
export const WEAPON_SCALING: Record<string, { name: string; sc: Scaling }> = {
  sword: { name: "Espada", sc: { for: "C", des: "C" } },
  axe: { name: "Machado", sc: { for: "B", des: "E" } },
  dagger: { name: "Adaga", sc: { des: "A" } },
  katana: { name: "Katana", sc: { des: "A", for: "E" } },
  greatsword: { name: "Espadona", sc: { for: "A" } },
  shortsword: { name: "Espada curta", sc: { des: "B", for: "D" } },
  hatchet: { name: "Machadinha", sc: { for: "C", des: "C" } },
  gauntlet: { name: "Luvas", sc: { for: "C", des: "C" } },
  halberd: { name: "Alabarda", sc: { for: "B", des: "D" } },
  scythe: { name: "Foice", sc: { for: "B", des: "C" } },
  mace: { name: "Maça", sc: { for: "A" } },
  spear: { name: "Lança", sc: { des: "B", for: "D" } },
  trident: { name: "Tridente", sc: { des: "C", fe: "D" } },
  fists: { name: "Punhos", sc: { des: "B", for: "D" } },
  bow: { name: "Arco", sc: { des: "B" } },
  gun: { name: "Arma de fogo", sc: { des: "C" } },
};
const LORE_SCALING: [string, string, Scaling][] = [
  ["fendas:lamina", "Lâmina Tempestuosa", { des: "B", fe: "S+" }],
  ["fendas:arco", "Arco do Céu Partido", { des: "S" }],
];
// v0.9: armas próprias do Fendas
export const CUSTOM_WEAPONS: Record<string, { kind: string; name: string; sc: Scaling }> = {
  "fendas:celeste_sword": { kind: "sword", name: "Espada Celeste", sc: { for: "D", des: "B" } },
  "fendas:runic_axe": { kind: "axe", name: "Machado Rúnico", sc: { for: "A", int: "D" } },
  "fendas:gale_spear": { kind: "spear", name: "Lança dos Ventos", sc: { des: "A" } },
  "fendas:dawn_mace": { kind: "mace", name: "Maça da Aurora", sc: { for: "B", fe: "B" } },
  "fendas:noctambula": { kind: "katana", name: "Noctâmbula", sc: { int: "B", des: "C" } },
  "fendas:epitafio": { kind: "greatsword", name: "Epitáfio", sc: { for: "S" } },
  "fendas:sol_morto": { kind: "greatsword", name: "Sol Morto", sc: { for: "A", fe: "E" } },
  // 0.16.2: foices lendárias (em GUARDADAS até terem lugar no mundo)
  "fendas:colheita_estrelas": { kind: "scythe", name: "Colheita de Estrelas", sc: { des: "B", int: "C" } },
  "fendas:ultimo_sineiro": { kind: "scythe", name: "Foice do Sineiro", sc: { for: "B", fe: "C" } },
  // 0.13.34: arsenal
  // 0.13.48
  "fendas:rei_partido": { kind: "shortsword", name: "Rei Partido", sc: { des: "B", int: "C" } },
  "fendas:asa_corvo": { kind: "hatchet", name: "Asa do Corvo", sc: { des: "B", for: "C" } },
  "fendas:luvas_pistao": { kind: "gauntlet", name: "Pistão", sc: { for: "B", int: "C" } },
  "fendas:rosa_negra": { kind: "sword", name: "Rosa Negra", sc: { for: "C", fe: "B" } },
  "fendas:goela_fornalha": { kind: "axe", name: "Goela da Fornalha", sc: { for: "A", fe: "D" } },
  "fendas:estilhaco": { kind: "dagger", name: "Estilhaço do Espelho", sc: { des: "B", int: "C" } },
  "fendas:ceifa_inverno": { kind: "scythe", name: "Ceifadora do Inverno", sc: { for: "B", int: "C" } },
  "fendas:punho_colosso": { kind: "mace", name: "Punho do Colosso", sc: { for: "S" } },
  "fendas:espinha_dragao": { kind: "spear", name: "Espinha do Dragão", sc: { des: "B", for: "C" } },
  "fendas:coral_abissal": { kind: "trident", name: "Coral Abissal", sc: { des: "C", fe: "B" } },
  "fendas:asa_osso": { kind: "bow", name: "Asa e Osso", sc: { des: "A", fe: "D" } },
  "fendas:orgao": { kind: "gun", name: "Órgão da Catedral", sc: { fe: "B", des: "D" } },
  // 0.13.30: números em combat/tiro_dados.ts
  "fendas:arco_curto": { kind: "bow", name: "Arco Curto", sc: { des: "A" } },
  "fendas:arco_longo": { kind: "bow", name: "Arco Longo", sc: { des: "B", for: "D" } },
  "fendas:mosquete": { kind: "gun", name: "Mosquete", sc: { des: "C" } },
  "fendas:bacamarte": { kind: "gun", name: "Bacamarte", sc: { for: "D", des: "D" } },
  "fendas:pistola": { kind: "gun", name: "Pistola de Pederneira", sc: { des: "C" } },
  "fendas:rifle_bobina": { kind: "gun", name: "Rifle de Bobina", sc: { int: "B", des: "D" } },
  "fendas:repetidor": { kind: "gun", name: "Repetidor a Vapor", sc: { int: "D", des: "C" } },
  // 0.16.9
  "fendas:arco_roldanas": { kind: "bow", name: "Arco de Roldanas", sc: { des: "B", for: "D" } },
  "fendas:besta_manivela": { kind: "bow", name: "Besta de Manivela", sc: { des: "B" } },
  "fendas:revolver_engrenagens": { kind: "gun", name: "Revólver de Engrenagens", sc: { des: "C" } },
  "fendas:arpao_vapor": { kind: "gun", name: "Arpão a Vapor", sc: { for: "C", des: "D" } },
  "fendas:morteiro_mao": { kind: "gun", name: "Morteiro de Mão", sc: { int: "C", des: "D" } },
};
/** registradas, mas ainda sem lugar no mundo: nenhum baú, chefe ou loja as entrega (o Luis aprova onde) */
// a Foice do Sineiro espera a missão dela; a Colheita de Estrelas cai da Clériga Corrompida (world/dungeons.ts)
// os dois escudos especiais (0.16.7) também: sem receita, loja nem baú até terem lugar
export const GUARDADAS = new Set(["fendas:ultimo_sineiro", "fendas:escudo_portao", "fendas:escudo_lua", "fendas:arco_roldanas", "fendas:arpao_vapor", "fendas:morteiro_mao"]);
/** armas especiais ou únicas: nunca somem ao gastar (core/desgaste.ts) e aceitam conserto */
export const UNICAS = new Set(["ceifa_inverno", "gale_spear", "noctambula", "rosa_negra", "asa_osso", "runic_axe", "espinha_dragao", "punho_colosso", "sol_morto", "orgao", "coral_abissal", "dawn_mace", "asa_corvo", "colheita_estrelas", "celeste_sword", "estilhaco", "epitafio", "rei_partido", "goela_fornalha", "luvas_pistao", "arco_roldanas", "arpao_vapor", "morteiro_mao", "ultimo_sineiro"].map((n) => "fendas:" + n));
export function weaponKind(item: ItemStack | undefined): string {
  const id = item?.typeId ?? "";
  if (!item) return "fists";
  if (CUSTOM_WEAPONS[id]) return CUSTOM_WEAPONS[id].kind;
  if (id.startsWith("fendas:espada_curta_")) return "shortsword";
  if (id.startsWith("fendas:machadinha_")) return "hatchet";
  if (id.startsWith("fendas:luvas_")) return "gauntlet";
  if (id.startsWith("fendas:adaga_")) return "dagger";
  if (id.startsWith("fendas:katana_")) return "katana";
  if (id.startsWith("fendas:espadona_")) return "greatsword";
  if (id.startsWith("fendas:maca_")) return "mace";
  if (id.startsWith("fendas:alabarda_")) return "halberd";
  if (id.startsWith("fendas:foice_")) return "scythe";
  if (id.includes("_sword") || id.includes("fendas:lamina")) return "sword";
  if (id.endsWith("_axe")) return "axe";
  if (id === "minecraft:mace") return "mace";
  if (id.includes("_spear")) return "spear";
  if (id === "minecraft:trident") return "trident";
  if (id === "minecraft:bow" || id === "minecraft:crossbow") return "bow";
  return "";
}
export function weaponScaling(item: ItemStack | undefined): { name: string; sc: Scaling } | undefined {
  try {
    const lore = marcasDe(item);
    for (const [tag, name, sc] of LORE_SCALING) if (lore.includes(tag)) return { name, sc };
  } catch {}
  const cw = item ? CUSTOM_WEAPONS[item.typeId] : undefined;
  if (cw) return cw;
  const k = weaponKind(item);
  return k ? WEAPON_SCALING[k] : undefined;
}
/** multiplicador de dano da arma na mão (1 = sem bônus) */
export function weaponMult(p: Player, item?: ItemStack): number {
  const it = item ?? mainhand(p);
  const ws = weaponScaling(it);
  return 1 + (ws ? bonusArma(p, ws.sc) : 0);
}
export function mainhand(p: Player) {
  try {
    return p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Mainhand);
  } catch {
    return undefined;
  }
}
// ---------------- mão esquerda e armas de duas mãos (0.16.7) ----------------
/** espadona, foice, alabarda e arco (ou besta) usam as duas mãos; a maça continua de uma */
const DUAS_MAOS_ARMAS = new Set(["greatsword", "scythe", "halberd", "bow"]);
/** armas de fogo longas (0.16.9): vale por arma, porque pistola e revólver são de uma mão e combinam com escudo */
const DUAS_MAOS_ITENS = new Set(["fendas:mosquete", "fendas:bacamarte", "fendas:rifle_bobina", "fendas:repetidor", "fendas:orgao", "fendas:arpao_vapor", "fendas:morteiro_mao"]);
export const ocupaAsDuas = (item: ItemStack | undefined) => DUAS_MAOS_ARMAS.has(weaponKind(item)) || DUAS_MAOS_ITENS.has(item?.typeId ?? "");
/** o que as duas mãos desligam: escudo, artefato, cajado, selo, varinha e instrumento. Totem, mapa e tocha não */
export const ehDaMaoEsquerda = (id: string) => !!CATALYSTS[id] || id.startsWith("fendas:artefato_") || id.startsWith("fendas:escudo_") || id === "minecraft:shield";
/** o item que está lá, valendo ou não (identidade, inventário) */
export function maoEsquerdaReal(p: Player) {
  try {
    return p.getComponent("minecraft:equippable")?.getEquipment(EquipmentSlot.Offhand);
  } catch {
    return undefined;
  }
}
/** o que a mão esquerda FAZ agora: toda regra que usa o item de lá passa por aqui */
export function maoEsquerda(p: Player) {
  const it = maoEsquerdaReal(p);
  return it && ehDaMaoEsquerda(it.typeId) && ocupaAsDuas(mainhand(p)) ? undefined : it;
}

// ---------------- catalisadores ----------------
export type School = "tecnica" | "feitico" | "milagre" | "encantamento" | "cancao" | "racial" | "aprendiz";
export const SCHOOL_NAME: Record<School, string> = {
  tecnica: "§eTécnica",
  feitico: "§9Feitiço",
  milagre: "§6Milagre",
  encantamento: "§dEncantamento",
  cancao: "§bCanção",
  racial: "§aRacial",
  aprendiz: "§fMagia de Aprendiz",
};
export interface Catalyst {
  id: string;
  name: string;
  kind: "cajado" | "selo" | "varinha" | "instrumento";
  sc: Scaling;
  costMult?: number;
}
export const CATALYSTS: Record<string, Catalyst> = {
  "fendas:cajado_aprendiz": { id: "fendas:cajado_aprendiz", name: "Cajado do Aprendiz", kind: "cajado", sc: { int: "C", fe: "E" } },
  "fendas:selo_sagrado": { id: "fendas:selo_sagrado", name: "Selo Sagrado", kind: "selo", sc: { fe: "C", int: "E" } },
  "fendas:cajado_erudito": { id: "fendas:cajado_erudito", name: "Cajado do Erudito", kind: "cajado", sc: { int: "A" } },
  "fendas:cajado_tormenta": { id: "fendas:cajado_tormenta", name: "Cajado da Tormenta", kind: "cajado", sc: { int: "B", fe: "B" } },
  "fendas:selo_aurora": { id: "fendas:selo_aurora", name: "Selo da Aurora", kind: "selo", sc: { fe: "A" } },
  "fendas:selo_eclipse": { id: "fendas:selo_eclipse", name: "Selo do Eclipse", kind: "selo", sc: { fe: "B", int: "B" } },
  "fendas:cajado_ossos": { id: "fendas:cajado_ossos", name: "Cajado dos Ossos", kind: "cajado", sc: { int: "B", fe: "B" } },
  "fendas:cajado_familiares": { id: "fendas:cajado_familiares", name: "Cajado dos Companheiros", kind: "cajado", sc: { fe: "B", int: "D" } },
  "fendas:cajado_ventania": { id: "fendas:cajado_ventania", name: "Cajado da Ventania", kind: "cajado", sc: { int: "B", fe: "D" }, costMult: 0.85 },
  // instrumentos do Bardo (magia/bardo.ts): só tocam canções
  "fendas:violino_tempestade": { id: "fendas:violino_tempestade", name: "Violino da Tempestade", kind: "instrumento", sc: { fe: "C", des: "C" } },
  "fendas:tambores_tempestade": { id: "fendas:tambores_tempestade", name: "Tambores da Tempestade", kind: "instrumento", sc: { fe: "C", des: "C" } },
  "fendas:sinos_carrilhao": { id: "fendas:sinos_carrilhao", name: "Sinos do Carrilhão", kind: "instrumento", sc: { fe: "B", des: "D" } },
  "fendas:harpa_fiandeira": { id: "fendas:harpa_fiandeira", name: "Harpa da Fiandeira", kind: "instrumento", sc: { des: "B", fe: "D" } },
  // varinhas: catalisador próprio de uma mão (números em magia/varinhas_dados.ts)
  ...Object.fromEntries(VARINHAS.map((v): [string, Catalyst] => [v.id, { id: v.id, name: v.name, kind: "varinha", sc: v.sc }])),
};
/** feitiço → cajado; milagre → selo; encantamento → qualquer um; de aprendiz → qualquer um, instrumento também */
export function fits(c: Catalyst, school: School) {
  if (school === "aprendiz") return true;
  if (c.kind === "instrumento" || school === "cancao") return c.kind === "instrumento" && school === "cancao";
  if (school === "feitico") return c.kind !== "selo";
  if (school === "milagre") return c.kind === "selo";
  if (school === "encantamento") return true;
  return false;
}
/** instrumento nas mãos de quem não é Bardo */
export const NAO_BARDO = 0.75;
/** quanto o catalisador multiplica nas mãos de quem segura; o que separa varinha de cajado vai por magia (magia/varinhas.ts).
 *  `pressagio`: nas magias desse tema, Intelecto e Fé valem no mínimo o que o Presságio vale (nunca enfraquece) */
export function potenciaDe(p: Player, c: Catalyst, pressagio = false) {
  const d = getData(p);
  let b = 0;
  for (const [k, L] of Object.entries(c.sc) as [AttrKey, Letter][]) b += COEF[L] * curve(pressagio && (k === "int" || k === "fe") ? Math.max(total(d, k), total(d, "pre")) : total(d, k));
  return (1 + b) * (c.kind === "instrumento" && d.cls !== "bardo" ? NAO_BARDO : 1);
}
/** melhor catalisador nas mãos para a escola, com o multiplicador de potência */
export function catalystFor(p: Player, school: School, pressagio = false): { cat: Catalyst; mult: number } | undefined {
  let best: { cat: Catalyst; mult: number } | undefined;
  // varinha na mão principal é escolha de quem joga: ela lança, mesmo com algo mais forte na outra
  const na = mainhand(p);
  const v = na ? CATALYSTS[na.typeId] : undefined;
  if (v?.kind === "varinha" && fits(v, school)) return { cat: v, mult: potenciaDe(p, v, pressagio) };
  for (const it of [mainhand(p), maoEsquerda(p)]) {
    const c = it ? CATALYSTS[it.typeId] : undefined;
    if (!c || !fits(c, school)) continue;
    const m = potenciaDe(p, c, pressagio);
    if (!best || m > best.mult) best = { cat: c, mult: m };
  }
  return best;
}
