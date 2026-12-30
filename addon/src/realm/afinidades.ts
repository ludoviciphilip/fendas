/**
 * Tipos de dano, forças e fraquezas (0.13.28). Fraqueza: +40% e o golpe fura metade da couraça. Resistência: -35% (física: -20%, porque
 * todo mundo carrega uma arma). Arma com dois tipos usa a média. O jogador aprende cada uma ao acertar e a vê ao travar a mira.
 */
import { Entity, EntityDamageCause, ItemStack, Player, system } from "@minecraft/server";
import { getData, markDirty } from "../core/data";
import { DISSIDENTES } from "../world/dissidentes_dados";
import { RGBA, fx, living, now, sound } from "../core/util";

export type Tipo = "fisico" | "distancia" | "sagrado" | "trevas" | "fogo" | "gelo" | "tempestade" | "arcano";
export const TIPO_NOME: Record<Tipo, string> = {
  fisico: "§fFísico", distancia: "§aÀ distância", sagrado: "§6Sagrado", trevas: "§5Trevas", fogo: "§cFogo", gelo: "§bGelo", tempestade: "§eTempestade", arcano: "§dArcano",
};
const COR: Record<Tipo, RGBA> = {
  fisico: [0.9, 0.92, 0.95, 1], distancia: [0.6, 1, 0.6, 1], sagrado: [1, 0.84, 0.36, 1], trevas: [0.55, 0.22, 0.9, 1],
  fogo: [1, 0.45, 0.15, 1], gelo: [0.6, 0.92, 1, 1], tempestade: [1, 0.95, 0.4, 1], arcano: [0.85, 0.45, 1, 1],
};
interface Afin { fraco: Tipo[]; forte: Tipo[] }
const a = (fraco: Tipo[], forte: Tipo[]): Afin => ({ fraco, forte });
export const AFINIDADES: Record<string, Afin> = {
  // gente de carne: poucas defesas
  bandido_raso: a(["fogo"], []),
  bandido_arqueiro: a(["fogo"], ["distancia"]),
  capitao_bandido: a(["fogo", "gelo"], ["fisico"]),
  cultista_iniciado: a(["sagrado"], ["trevas"]),
  fanatico_adaga: a(["sagrado"], ["trevas"]),
  cleriga_corrompida: a(["sagrado", "distancia"], ["trevas", "arcano"]),
  // feras
  alcateia_sombra: a(["sagrado", "fogo"], ["trevas"]),
  verme_dunas: a(["gelo"], ["fogo"]),
  urso_musgo: a(["fogo"], ["tempestade"]),
  devorador_selva: a(["fogo", "gelo"], ["tempestade", "fisico"]),
  guardiao_gelo: a(["fogo"], ["gelo", "distancia"]),
  // dissidentes
  desbotado_lamina: a(["sagrado"], ["trevas"]),
  desbotado_lanceiro: a(["sagrado"], ["trevas"]),
  desbotado_pranteadora: a(["sagrado", "distancia"], ["trevas"]),
  sem_volta_fera: a(["fogo"], ["gelo"]),
  sem_volta_espreitador: a(["fogo"], ["gelo"]),
  sem_volta_chifrudo: a(["fogo", "distancia"], ["gelo"]),
  quebra_jura_trapaceiro: a(["trevas"], ["arcano"]),
  quebra_jura_arqueiro: a(["trevas"], ["arcano"]),
  quebra_jura_enredadeira: a(["fogo", "trevas"], ["arcano"]),
  carcereiro_corrente: a(["distancia"], ["sagrado"]),
  carcereiro_escudo: a(["distancia", "trevas"], ["fisico", "sagrado"]),
  carcereiro_diretor: a(["distancia", "trevas"], ["fisico", "sagrado"]),
  oco_sentinela: a(["tempestade"], ["distancia"]),
  oco_rastejante: a(["tempestade"], ["fogo"]),
  oco_colosso: a(["tempestade", "arcano"], ["fisico", "distancia"]),
  // Arquipélago
  gralha_tempestade: a(["distancia"], ["tempestade"]),
  harpia_penhasco: a(["distancia"], ["tempestade"]),
  matriarca_ninho: a(["distancia", "gelo"], ["tempestade"]),
  sentinela_marmore: a(["trevas", "distancia"], ["fisico", "sagrado"]),
  atirador_quartzo: a(["arcano"], ["distancia"]),
  escavador_automato: a(["tempestade"], ["fogo"]),
  vagoneta_devoradora: a(["tempestade"], ["fogo", "distancia"]),
  zangao_celestial: a(["fogo"], ["sagrado"]),
  guardia_favo: a(["fogo", "gelo"], ["sagrado"]),
  rainha_mel_cristal: a(["fogo", "gelo"], ["sagrado", "arcano"]),
  espectro_vento: a(["arcano", "sagrado"], ["tempestade", "distancia"]),
  // magos do mundo
  mago_brasa: a(["gelo"], ["fogo"]),
  mago_geada: a(["fogo"], ["gelo"]),
  // as Três Irmãs
  irma_hag: a(["sagrado"], ["trevas"]),
  irma_hag_brejo: a(["sagrado"], ["trevas"]),
  irma_triste: a(["sagrado"], ["trevas"]),
  irma_majestosa: a(["sagrado"], ["trevas"]),
  // chefe que muda de elemento: a fraqueza muda junto (chaveDe)
  experimento_vazio: a([], []),
  experimento_fogo: a(["gelo"], ["fogo"]),
  experimento_gelo: a(["fogo"], ["gelo"]),
  experimento_raio: a(["arcano", "distancia"], ["tempestade"]),
  experimento_misto: a([], []),
  // o chefe troca de escola a cada fase, e a fraqueza vai junto (chaveDe)
  reitor: a(["trevas"], ["arcano", "sagrado"]),
  // uma por máscara: riso, choro (encharcado) e fúria (em brasa)
  ator: a(["trevas"], ["sagrado"]),
  ator_choro: a(["tempestade"], ["fogo"]),
  ator_furia: a(["gelo"], ["fogo"]),
  reitor_2: a(["fogo"], ["gelo"]),
  reitor_3: a(["sagrado"], ["trevas"]),
  // chefes
  rei_sitiado: a(["sagrado", "tempestade"], ["fisico", "trevas"]),
  zefira: a(["trevas", "distancia"], ["tempestade", "sagrado"]),
};
/** 0.16.10: as famílias seguem o povo de cada uma; só entram com o modelo */
const FAMILIAS_AFIN: Record<string, Afin> = {
  desbotado_manto: a(["sagrado"], ["trevas"]),
  sem_volta_abutre: a(["fogo"], ["gelo"]),
  quebra_jura_casulo: a(["fogo", "trevas"], ["arcano"]),
  carcereiro_besteiro: a(["distancia"], ["sagrado"]),
  oco_catapulta: a(["tempestade"], ["fogo"]),
  procissao_andarilho: a(["fogo"], ["gelo"]),
  procissao_lanterneiro: a(["fogo"], ["gelo"]),
  procissao_carregador: a(["fogo"], ["gelo", "fisico"]),
  procissao_guia: a(["fogo", "sagrado"], ["gelo"]),
  mare_marujo: a(["tempestade"], ["gelo"]),
  mare_arpoador: a(["tempestade"], ["gelo"]),
  mare_casco: a(["tempestade"], ["gelo", "fisico"]),
  mare_capitao: a(["tempestade", "sagrado"], ["gelo"]),
};
for (const [k, v] of Object.entries(FAMILIAS_AFIN)) if (k in DISSIDENTES) AFINIDADES[k] = v;
const MORTO_VIVO = a(["sagrado", "fogo"], ["trevas"]);
const NADA = a([], []);
export function chaveDe(e: Entity): string {
  const k = e.getDynamicProperty("fendas:kind");
  const chave = typeof k === "string" ? k : e.typeId.replace(/^\w+:/, "");
  if (chave === "reitor") {
    const fase = e.getProperty("fendas:fase") as number;
    return fase > 1 ? "reitor_" + fase : chave;
  }
  if (chave === "ator") return ["ator", "ator_choro", "ator_furia"][(e.getProperty("fendas:mascara") as number) ?? 0] ?? chave;
  if (chave !== "experimento") return chave;
  return "experimento_" + (["vazio", "fogo", "gelo", "raio", "misto"][e.getProperty("fendas:elemento") as number] ?? "vazio");
}
export function afinidadeDe(e: Entity): Afin {
  return AFINIDADES[chaveDe(e)] ?? (e.matches({ families: ["undead"] }) ? MORTO_VIVO : NADA);
}

/** segundo tipo das armas especiais */
export const TIPO_ARMA: Record<string, Tipo> = {
  "fendas:celeste_sword": "sagrado", "fendas:dawn_mace": "sagrado", "fendas:runic_axe": "arcano", "fendas:gale_spear": "tempestade", "fendas:noctambula": "arcano", "fendas:epitafio": "gelo", "fendas:sol_morto": "trevas", "fendas:rei_partido": "arcano", "fendas:asa_corvo": "trevas", "fendas:luvas_pistao": "fogo",
  "fendas:rosa_negra": "trevas", "fendas:goela_fornalha": "fogo", "fendas:estilhaco": "arcano", "fendas:ceifa_inverno": "gelo", "fendas:espinha_dragao": "fogo", "fendas:coral_abissal": "tempestade", "fendas:asa_osso": "fogo", "fendas:orgao": "sagrado",
};
export function tiposDaArma(item: ItemStack | undefined, base: Tipo = "fisico"): Tipo[] {
  const out: Tipo[] = [base];
  const proprio = item && TIPO_ARMA[item.typeId];
  if (proprio) out.push(proprio);
  try {
    const enc = item?.getComponent("minecraft:enchantable");
    if (enc?.hasEnchantment("fire_aspect") || enc?.hasEnchantment("flame")) out.push("fogo");
    if (enc?.hasEnchantment("smite")) out.push("sagrado");
  } catch {}
  return out;
}
export function tiposDoGolpe(item: ItemStack | undefined, causa: EntityDamageCause, dito?: Tipo): Tipo[] {
  if (dito) return [dito];
  return tiposDaArma(item, causa === EntityDamageCause.projectile ? "distancia" : "fisico");
}

export interface Efeito { mult: number; fraco?: Tipo; forte?: Tipo }
export function efeitoEm(e: Entity, tipos: Tipo[]): Efeito {
  const af = afinidadeDe(e);
  let soma = 0;
  const out: Efeito = { mult: 1 };
  for (const t of tipos) {
    if (af.fraco.includes(t)) (soma += 1.4), (out.fraco = t);
    else if (af.forte.includes(t)) (soma += t === "fisico" ? 0.8 : 0.65), (out.forte = t);
    else soma += 1;
  }
  out.mult = soma / tipos.length;
  return out;
}

const ultimo = new Map<string, number>();
/** lampejo da cor do tipo na fraqueza, baque surdo na resistência; o que o jogador descobre fica guardado */
export function sente(p: Player, e: Entity, ef: Efeito) {
  if (!ef.fraco && !ef.forte) return;
  const kind = chaveDe(e);
  system.run(() => {
    if (!p.isValid) return;
    const d = getData(p);
    const sabe = ((d.afin ??= {})[kind] ??= []);
    const novo = [ef.fraco && "+" + ef.fraco, ef.forte && "-" + ef.forte].filter((q): q is string => !!q && !sabe.includes(q));
    if (novo.length) {
      sabe.push(...novo);
      markDirty(p);
      const q = novo[0];
      try {
        p.onScreenDisplay.setActionBar(q[0] === "+" ? `§fFraqueza descoberta: ${TIPO_NOME[q.slice(1) as Tipo]}` : `§7Ele resiste a ${TIPO_NOME[q.slice(1) as Tipo]}`);
      } catch {}
    }
    const t = now();
    if (!living(e) || t < (ultimo.get(e.id) ?? 0)) return;
    if (ultimo.size > 200) ultimo.clear();
    ultimo.set(e.id, t + 6);
    const c = { ...e.location, y: e.location.y + 1.1 };
    if (ef.mult > 1 && ef.fraco) {
      fx(e.dimension, "fendas:burst", c, { color: COR[ef.fraco], count: 16, speed: 6, size: 0.11 });
      sound(e.dimension, "random.orb", c, 0.45, 0.7);
    } else if (ef.mult < 1) sound(e.dimension, "dig.stone", c, 0.6, 0.6);
  });
}
/** texto curto do que este jogador já sabe sobre o alvo */
export function sabido(p: Player, e: Entity): string {
  const sabe = getData(p).afin?.[chaveDe(e)] ?? [];
  const lista = (s: string) => sabe.filter((q) => q[0] === s).map((q) => TIPO_NOME[q.slice(1) as Tipo]).join("§7, ");
  const [f, r] = [lista("+"), lista("-")];
  return [f && `§7fraco: ${f}`, r && `§7resiste: ${r}`].filter(Boolean).join(" §8| ");
}
