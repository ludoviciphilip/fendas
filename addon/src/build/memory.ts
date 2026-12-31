// ======================= MEMÓRIA (v0.8, sem classes) =======================
// Qualquer personagem aprende qualquer habilidade (pergaminhos, kits, chefes). Para EQUIPAR e USAR,
// precisa dos atributos pedidos e, nas magias, do catalisador certo na mão (cajado/selo).
// Vagas ativas: 3 + níveis 10/20/30/40 + Pedras da Memória (até 4). Trocar só em Santuário ou cama.
import { punhosValem } from "../combat/origens";
import { makeArtefato } from "../magia/artefatos_dados";
import { VEU } from "../magia/veu_dados";
import { ItemStack, Player, system } from "@minecraft/server";
import { ATTR_NAMES, AttrKey, PlayerData, getData, markDirty } from "../core/data";
import { DIM_ARQ, distXZ, msg } from "../core/util";
import { DE_PRESSAGIO } from "../combat/pressagio";
import { total } from "../combat/state";
import { CLASS_BY_ID } from "../classes/defs";
import { CATALYSTS, School, catalystFor, weaponKind, mainhand } from "./scaling";

export interface SkillMeta {
  school: School;
  req: Partial<Record<AttrKey, number>>;
  weapon?: string; // técnicas: família de arma exigida na mão (ex.: "bow", "fists")
  base: number; // potência base (dano/cura) antes do escalonamento
  art?: boolean; // v0.9: Cinza de Guerra (presa à arma)
}
/** técnica que já vem na arma especial: não se aprende, não se grava e não ocupa vaga (classes/proprias.ts) */
export const PROPRIAS: Record<string, { item: string; base: number }> = {
  queda_estrela: { item: "fendas:celeste_sword", base: 25 },
  despertar_pedra: { item: "fendas:runic_axe", base: 28 },
  passo_vendaval: { item: "fendas:gale_spear", base: 17 },
  veu_noite: { item: "fendas:noctambula", base: 22 },
  jardim_suplicante: { item: "fendas:rosa_negra", base: 27 },
  bafo_fornalha: { item: "fendas:goela_fornalha", base: 26 },
  mil_reflexos: { item: "fendas:estilhaco", base: 24 },
  ultima_nevasca: { item: "fendas:ceifa_inverno", base: 28 },
  ultima_colheita: { item: "fendas:colheita_estrelas", base: 27 },
  tres_badaladas: { item: "fendas:ultimo_sineiro", base: 27 },
  mao_gigante: { item: "fendas:punho_colosso", base: 29 },
  folego_dragao: { item: "fendas:espinha_dragao", base: 26 },
  abismo_sobe: { item: "fendas:coral_abissal", base: 26 },
  revoada: { item: "fendas:asa_osso", base: 27 },
  tocata: { item: "fendas:orgao", base: 25 },
  sete_palmos: { item: "fendas:epitafio", base: 34 },
  eclipse_total: { item: "fendas:sol_morto", base: 34 },
  coroa_inteira: { item: "fendas:rei_partido", base: 26 },
  corvo_volta: { item: "fendas:asa_corvo", base: 30 },
  soco_vapor: { item: "fendas:luvas_pistao", base: 31 },
  primeira_luz: { item: "fendas:dawn_mace", base: 22 },
};
export const propriaDe = (item: string | undefined) => Object.keys(PROPRIAS).find((id) => PROPRIAS[id].item === item);
// ⚖ req = atributo inicial da origem que começa com ela (cada origem consegue usar a sua)
export const SKILLS: Record<string, SkillMeta> = {
  brado: { school: "tecnica", req: { for: 8 }, base: 0 },
  orbe: { school: "feitico", req: { int: 10 }, base: 8 },
  luz: { school: "milagre", req: { fe: 7 }, base: 7 },
  saraivada: { school: "tecnica", req: { des: 10 }, weapon: "bow", base: 4 },
  passo_sombrio: { school: "tecnica", req: { des: 9 }, base: 0 },
  bosque: { school: "milagre", req: { fe: 8 }, base: 0 },
  palma: { school: "tecnica", req: { des: 7 }, weapon: "fists", base: 8 },
  sarca: { school: "milagre", req: { fe: 8 }, base: 9 },
  maldicao: { school: "encantamento", req: { fe: 5, pre: 6 }, base: 1.8 },
  fogo_fatuo: { school: "encantamento", req: { fe: 5, pre: 6 }, base: 5 },
  lanca_raios: { school: "encantamento", req: { int: 9 }, base: 12 },
  sapo_brejo: { school: "encantamento", req: { fe: 12, int: 6 }, base: 7 },
  nuvem_estimacao: { school: "feitico", req: { int: 12 }, base: 8 },
  constelacao: { school: "feitico", req: { int: 16 }, base: 9 },
  sombra_desobediente: { school: "encantamento", req: { fe: 14, int: 10 }, base: 8 },
  sementes_travessas: { school: "milagre", req: { fe: 12 }, base: 6 },
  livro_faminto: { school: "feitico", req: { int: 14 }, base: 8 },
  // v0.9 — técnicas vêm de Cinzas de Guerra (presas à arma, não ocupam vaga)
  giro_lamina: { school: "tecnica", req: { for: 10, des: 10 }, weapon: "melee", base: 6, art: true },
  investida: { school: "tecnica", req: { for: 12 }, weapon: "melee", base: 7, art: true },
  pisotao: { school: "tecnica", req: { for: 16 }, weapon: "melee", base: 8, art: true },
  chuva_flechas: { school: "tecnica", req: { des: 16 }, weapon: "bow", base: 3, art: true },
  lanca_gelo: { school: "feitico", req: { int: 14 }, base: 13 },
  teleporte: { school: "feitico", req: { int: 12 }, base: 0 },
  meteoro: { school: "feitico", req: { int: 24 }, base: 30 },
  julgamento: { school: "milagre", req: { fe: 14 }, base: 11 },
  escudo_fe: { school: "milagre", req: { fe: 12 }, base: 0 },
  dreno: { school: "encantamento", req: { int: 8, fe: 10 }, base: 2 },
  tempestade: { school: "encantamento", req: { int: 18, fe: 12 }, base: 9 },
  explosao_arcana: { school: "encantamento", req: { int: 16, fe: 8 }, base: 10 },
  // v0.11 — TOP-12 primeira leva do catálogo v2 (docs/concept/skills_v2.md §7)
  fio_execucao: { school: "tecnica", req: { for: 14, des: 14 }, weapon: "sword", base: 9, art: true },
  fenda_terrestre: { school: "tecnica", req: { for: 18 }, weapon: "mace", base: 9, art: true },
  lamina_vendaval: { school: "tecnica", req: { for: 10, des: 14 }, weapon: "sword", base: 7 },
  investida_perfurante: { school: "tecnica", req: { des: 12, for: 8 }, weapon: "spear", base: 8 },
  lanca_gancho: { school: "tecnica", req: { des: 14 }, weapon: "spear", base: 5, art: true },
  // v0.13.29 — Cinzas novas (classes/cinzas2.ts)
  passo_fantasma: { school: "tecnica", req: { des: 14 }, weapon: "melee", base: 8, art: true },
  grito_guerra: { school: "tecnica", req: { for: 10 }, weapon: "melee", base: 0, art: true },
  contra_golpe: { school: "tecnica", req: { for: 10, des: 12 }, weapon: "melee", base: 14, art: true },
  machado_giratorio: { school: "tecnica", req: { for: 14 }, weapon: "axe", base: 6, art: true },
  furia_lenhador: { school: "tecnica", req: { for: 16 }, weapon: "axe", base: 0, art: true },
  danca_sombras: { school: "tecnica", req: { des: 16 }, weapon: "dagger", base: 2.4, art: true },
  marca_carrasco: { school: "tecnica", req: { des: 14 }, weapon: "dagger", base: 4, art: true },
  lua_cheia: { school: "tecnica", req: { for: 16 }, weapon: "halberd", base: 10, art: true },
  salto_dragao: { school: "tecnica", req: { for: 14, des: 12 }, weapon: "halberd", base: 11, art: true },
  corte_lunar: { school: "tecnica", req: { for: 10, des: 14 }, weapon: "sword", base: 8, art: true },
  sino_quebrado: { school: "tecnica", req: { for: 16 }, weapon: "mace", base: 9, art: true },
  mil_estocadas: { school: "tecnica", req: { des: 16 }, weapon: "spear", base: 1.3, art: true },
  mare_alta: { school: "tecnica", req: { des: 14 }, weapon: "trident", base: 9, art: true },
  // v0.13.32 — cinco técnicas próprias por arma (classes/cinzas4.ts)
  jardim_laminas: { school: "tecnica", req: { for: 10, des: 16 }, weapon: "sword", base: 8, art: true },
  valsa_aco: { school: "tecnica", req: { for: 12, des: 12 }, weapon: "sword", base: 3.5, art: true },
  racha_couraca: { school: "tecnica", req: { for: 16 }, weapon: "axe", base: 9, art: true },
  ciclone_rubro: { school: "tecnica", req: { for: 14, des: 10 }, weapon: "axe", base: 2, art: true },
  colheita_vermelha: { school: "tecnica", req: { for: 14 }, weapon: "axe", base: 7, art: true },
  leque_punhais: { school: "tecnica", req: { des: 12 }, weapon: "dagger", base: 2.6, art: true },
  veu_fumaca: { school: "tecnica", req: { des: 14 }, weapon: "dagger", base: 0, art: true },
  veneno_antigo: { school: "tecnica", req: { des: 12 }, weapon: "dagger", base: 10, art: true },
  foice_lancada: { school: "tecnica", req: { for: 14, des: 10 }, weapon: "scythe", base: 6, art: true },
  // 0.16.5 — Cinzas da foice (classes/foice_cinzas.ts). Na Hora Marcada, `base` é o teto do golpe final
  lua_minguante: { school: "tecnica", req: { des: 14, for: 10 }, weapon: "scythe", base: 8, art: true },
  hora_marcada: { school: "tecnica", req: { for: 12, des: 12 }, weapon: "scythe", base: 30, art: true },
  espantalho: { school: "tecnica", req: { for: 12 }, weapon: "scythe", base: 0, art: true },
  sulco: { school: "tecnica", req: { des: 14 }, weapon: "scythe", base: 2.2, art: true },
  ultima_safra: { school: "tecnica", req: { for: 14 }, weapon: "scythe", base: 0, art: true },
  moinho_aco: { school: "tecnica", req: { for: 14 }, weapon: "halberd", base: 1.8, art: true },
  estandarte: { school: "tecnica", req: { for: 12 }, weapon: "halberd", base: 0, art: true },
  ceifa_reunida: { school: "tecnica", req: { for: 14, des: 10 }, weapon: "halberd", base: 10, art: true },
  martelo_juizo: { school: "tecnica", req: { for: 14, fe: 8 }, weapon: "mace", base: 16, art: true },
  pele_ferro: { school: "tecnica", req: { for: 12 }, weapon: "mace", base: 0, art: true },
  abalo: { school: "tecnica", req: { for: 18 }, weapon: "mace", base: 5, art: true },
  lanca_relampago: { school: "tecnica", req: { des: 16 }, weapon: "spear", base: 9, art: true },
  voo_andorinha: { school: "tecnica", req: { des: 14 }, weapon: "spear", base: 12, art: true },
  olho_mar: { school: "tecnica", req: { des: 14 }, weapon: "trident", base: 2.2, art: true },
  arpao: { school: "tecnica", req: { des: 12 }, weapon: "trident", base: 7, art: true },
  chamado_tormenta: { school: "tecnica", req: { des: 16 }, weapon: "trident", base: 6, art: true },
  abraco_mare: { school: "tecnica", req: { des: 10, fe: 8 }, weapon: "trident", base: 0, art: true },
  tiro_certeiro: { school: "tecnica", req: { des: 16 }, weapon: "gun", base: 22, art: true },
  bala_explosiva: { school: "tecnica", req: { des: 14 }, weapon: "gun", base: 13, art: true },
  mao_ligeira: { school: "tecnica", req: { des: 12 }, weapon: "gun", base: 0, art: true },
  coronhada: { school: "tecnica", req: { for: 10 }, weapon: "gun", base: 8, art: true },
  chuva_chumbo: { school: "tecnica", req: { des: 16 }, weapon: "gun", base: 3.2, art: true },
  // v0.13.35 — espadona (classes/espadona.ts)
  muralha: { school: "tecnica", req: { for: 12 }, weapon: "greatsword", base: 12, art: true },
  rebatida: { school: "tecnica", req: { for: 14 }, weapon: "greatsword", base: 16, art: true },
  enterro: { school: "tecnica", req: { for: 14 }, weapon: "greatsword", base: 17, art: true },
  teimosia: { school: "tecnica", req: { for: 12 }, weapon: "greatsword", base: 0, art: true },
  horizonte: { school: "tecnica", req: { for: 18 }, weapon: "greatsword", base: 30, art: true },
  quebra_guarda: { school: "tecnica", req: { des: 10, for: 8 }, weapon: "shortsword", base: 10, art: true },
  vaivem: { school: "tecnica", req: { des: 14 }, weapon: "shortsword", base: 12, art: true },
  duelo: { school: "tecnica", req: { des: 12 }, weapon: "shortsword", base: 0, art: true },
  tesoura: { school: "tecnica", req: { des: 14 }, weapon: "shortsword", base: 9, art: true },
  ultima_legua: { school: "tecnica", req: { des: 16 }, weapon: "shortsword", base: 18, art: true },
  arremesso_volta: { school: "tecnica", req: { for: 10, des: 10 }, weapon: "hatchet", base: 11, art: true },
  lenha_seca: { school: "tecnica", req: { for: 14 }, weapon: "hatchet", base: 6.6, art: true },
  rasteira: { school: "tecnica", req: { for: 10, des: 10 }, weapon: "hatchet", base: 9, art: true },
  ricochete: { school: "tecnica", req: { des: 14 }, weapon: "hatchet", base: 9, art: true },
  cravada: { school: "tecnica", req: { for: 14 }, weapon: "hatchet", base: 10, art: true },
  rajada: { school: "tecnica", req: { des: 14 }, weapon: "gauntlet", base: 4, art: true },
  gancho_ceu: { school: "tecnica", req: { for: 12 }, weapon: "gauntlet", base: 13, art: true },
  tremor: { school: "tecnica", req: { for: 14 }, weapon: "gauntlet", base: 13, art: true },
  agarrao: { school: "tecnica", req: { for: 16 }, weapon: "gauntlet", base: 18, art: true },
  ossos_ferro: { school: "tecnica", req: { for: 12 }, weapon: "gauntlet", base: 0, art: true },
  ariete: { school: "tecnica", req: { for: 16 }, weapon: "greatsword", base: 16, art: true },
  // v0.13.33 — katana (classes/cinzas5.ts)
  saque_relampago: { school: "tecnica", req: { des: 14 }, weapon: "katana", base: 14, art: true },
  flores_aco: { school: "tecnica", req: { des: 12, int: 10 }, weapon: "katana", base: 0.9, art: true },
  agua_corrente: { school: "tecnica", req: { des: 12 }, weapon: "katana", base: 0, art: true },
  pacto_rubro: { school: "tecnica", req: { des: 12, for: 10 }, weapon: "katana", base: 3.5, art: true },
  ultimo_clique: { school: "tecnica", req: { des: 16 }, weapon: "katana", base: 3, art: true },
  corta_flechas: { school: "tecnica", req: { des: 12 }, weapon: "katana", base: 7, art: true },
  // v0.13.30 — Cinzas do arco (classes/cinzas3.ts)
  flecha_estelar: { school: "tecnica", req: { des: 18 }, weapon: "bow", base: 16, art: true },
  leque_flechas: { school: "tecnica", req: { des: 12 }, weapon: "bow", base: 3.5, art: true },
  flecha_ancora: { school: "tecnica", req: { des: 14 }, weapon: "bow", base: 7, art: true },
  salto_falcao: { school: "tecnica", req: { des: 12 }, weapon: "bow", base: 3.5, art: true },
  olho_falcao: { school: "tecnica", req: { des: 14 }, weapon: "bow", base: 0, art: true },
  cao_caca: { school: "tecnica", req: { des: 16 }, weapon: "bow", base: 3.5, art: true },
  flecha_partida: { school: "tecnica", req: { des: 20 }, weapon: "bow", base: 15, art: true },
  flecha_perfurante: { school: "tecnica", req: { des: 14 }, weapon: "bow", base: 5 },
  prisao_gelo: { school: "feitico", req: { int: 20 }, base: 14 },
  // 0.15 — domínios Fogo, Água, Gelo e Raio (magia/elementos.ts)
  brasa: { school: "feitico", req: { int: 9 }, base: 4 },
  jato_dagua: { school: "feitico", req: { int: 11 }, base: 8 },
  labareda: { school: "feitico", req: { int: 12 }, base: 14 },
  trilha_gelo: { school: "feitico", req: { int: 12 }, base: 0 },
  bolha: { school: "feitico", req: { int: 14 }, base: 14 },
  raio_saltador: { school: "feitico", req: { int: 16 }, base: 15 },
  // contínuas (magia/continuas.ts): `base` é o dano de cada meio segundo
  rajada_fogo: { school: "feitico", req: { int: 16 }, base: 3 },
  jato_glacial: { school: "feitico", req: { int: 16 }, base: 2.5 },
  corrente_raios: { school: "feitico", req: { int: 20 }, base: 2.8 },
  mare: { school: "feitico", req: { int: 14 }, base: 2 },
  // 0.15 — Luz e Sombra (magia/luz_sombra.ts), Bênçãos e Maldições (magia/bencaos.ts)
  lanca_solar: { school: "milagre", req: { fe: 16 }, base: 14 },
  espelho_luz: { school: "milagre", req: { fe: 14 }, base: 8 },
  farol: { school: "milagre", req: { fe: 9 }, base: 0 },
  garra_sombra: { school: "encantamento", req: { int: 10, fe: 8 }, base: 10 },
  manto_sombra: { school: "encantamento", req: { int: 12, fe: 10 }, base: 0 },
  poco_sombra: { school: "encantamento", req: { int: 16, fe: 12 }, base: 3 },
  bencao_forca: { school: "milagre", req: { fe: 11 }, base: 0 },
  bencao_amparo: { school: "milagre", req: { fe: 13 }, base: 0 },
  bencao_vigilia: { school: "milagre", req: { fe: 20 }, base: 0 },
  maldicao_peso: { school: "encantamento", req: { int: 9, fe: 7 }, base: 0 },
  maldicao_silencio: { school: "encantamento", req: { int: 14, fe: 6, pre: 6 }, base: 0 },
  maldicao_elo: { school: "encantamento", req: { int: 14, fe: 8, pre: 6 }, base: 0 },
  // Barreiras (magia/barreiras_magias.ts: base = dano que seguram) e selos (magia/selos.ts)
  barreira_arcana: { school: "feitico", req: { int: 12 }, base: 12 },
  juramento_luz: { school: "milagre", req: { fe: 18 }, base: 20 },
  coluna_aurora: { school: "milagre", req: { fe: 22 }, base: 4 },
  sudario_sombra: { school: "encantamento", req: { int: 12, fe: 12 }, base: 3 },
  hino_guerra: { school: "milagre", req: { fe: 16 }, base: 0 },
  sentenca: { school: "encantamento", req: { int: 14, fe: 10, pre: 8 }, base: 10 },
  lamento: { school: "encantamento", req: { int: 12, fe: 14 }, base: 3 },
  ultimo_canto: { school: "milagre", req: { fe: 30 }, base: 22 },
  muralha_chamas: { school: "feitico", req: { int: 18 }, base: 7 },
  chuva_mansa: { school: "feitico", req: { int: 18 }, base: 0 },
  // [v0.11] Fogo do Juízo: doc pede Cinza de Guerra, mas art/engrave só sabe prender
  // técnicas a ARMAS (weaponArt); um milagre não tem arma própria pra gravar — vira
  // Pergaminho (vendido pelo Mestre Feérico, escola milagre) em vez de drop de chefe.
  fogo_juizo: { school: "milagre", req: { fe: 20, int: 6 }, base: 10 },
  marca_destino: { school: "encantamento", req: { int: 12, fe: 8, pre: 6 }, base: 0 },
  punho_fe: { school: "milagre", req: { fe: 14 }, base: 8 },
  // [v0.11] Combo das Cem Mãos: mesmo motivo — técnica de punho não tem item de arma
  // pra gravar a Cinza (Emblema não conta como "arma" pra weaponKind/weaponArt); vira
  // Pergaminho normal (escola técnica, peso punhos).
  combo_cem_maos: { school: "tecnica", req: { des: 16 }, weapon: "fists", base: 0.8 },
  // v0.15 — Tempo (magia/tempo.ts), Vida (magia/vida.ts) e Ilusão (magia/ilusao.ts)
  tempo_lento: { school: "feitico", req: { int: 14 }, base: 0 },
  retroceder: { school: "feitico", req: { int: 22 }, base: 0 },
  apressar: { school: "feitico", req: { int: 18 }, base: 0 },
  raizes_vivas: { school: "milagre", req: { fe: 12 }, base: 5 },
  dom_vida: { school: "milagre", req: { fe: 14 }, base: 0 },
  florescer: { school: "milagre", req: { fe: 18 }, base: 0 },
  miragens: { school: "feitico", req: { int: 14 }, base: 0 },
  veu_esquecido: { school: "feitico", req: { int: 12 }, base: 0 },
  pavor: { school: "feitico", req: { int: 18 }, base: 0 },
  // v0.15 — domínio Realidade (magia/realidade.ts)
  flutuar: { school: "feitico", req: { int: 12 }, base: 0 },
  ponte_mana: { school: "feitico", req: { int: 14 }, base: 0 },
  mao_mana: { school: "feitico", req: { int: 16 }, base: 8 },
  voar: { school: "feitico", req: { int: 30 }, base: 0 },
  // v0.15 — Transmutação (magia/transmutacao.ts) e Adivinhação (magia/adivinhacao.ts)
  trocar_material: { school: "feitico", req: { int: 11 }, base: 0 },
  pele_pedra: { school: "feitico", req: { int: 12 }, base: 0 },
  arma_mudada: { school: "feitico", req: { int: 18 }, base: 0 },
  fio_destino: { school: "encantamento", req: { int: 8, fe: 8 }, base: 0 },
  olho_distante: { school: "encantamento", req: { int: 10, fe: 10 }, base: 0 },
  ler_inimigo: { school: "encantamento", req: { int: 12, fe: 10 }, base: 0 },
  // v0.15 — Necromancia (magia/necromancia.ts)
  osso_guardiao: { school: "encantamento", req: { int: 9, fe: 10 }, base: 0 },
  erguer_ossos: { school: "encantamento", req: { int: 12, fe: 8, pre: 8 }, base: 3 },
  ultimo_suspiro: { school: "encantamento", req: { int: 14, fe: 14 }, base: 0 },
  // Véu de Aprendiz (magia/veu.ts): qualquer catalisador, sem atributo; não tem força que cresça, cresce em golpes
  veu_aprendiz: { school: "aprendiz", req: {}, base: 0 },
  // canções do Bardo (magia/bardo_cancoes.ts)
  estrondo: { school: "cancao", req: { fe: 8, des: 8 }, base: 8 },
  marcha_trovao: { school: "cancao", req: { fe: 8 }, base: 0 },
  canto_abrigo: { school: "cancao", req: { fe: 14, des: 12 }, base: 0 },
  coro_hipnotico: { school: "cancao", req: { fe: 12, des: 12 }, base: 0 },
  acalanto: { school: "cancao", req: { fe: 14, des: 12 }, base: 0 },
  grande_final: { school: "cancao", req: { fe: 16, des: 16 }, base: 9 },
};
export const ORIGIN_SKILL: Record<string, string> = {
  guerreiro: "brado",
  mago: "orbe",
  paladino: "luz",
  arqueiro: "saraivada",
  assassino: "passo_sombrio",
  druida: "bosque",
  monge: "palma",
  bruxo: "maldicao",
  feiticeiro: "lanca_raios",
  bardo: "estrondo",
};
/** o que a origem começa sabendo além da primeira: a segunda magia de quem precisa dela para lutar e o Véu das mágicas */
export const ORIGIN_EXTRA: Record<string, string[]> = {
  mago: [VEU.id],
  // um segundo elemento, para trocar entre os dois e carregar o golpe
  feiticeiro: ["brasa", VEU.id],
  // um ataque fraco para a primeira noite; o papel continua sendo o Bosque
  druida: ["sarca", VEU.id],
  bruxo: ["fogo_fatuo", VEU.id],
  bardo: ["marcha_trovao", VEU.id],
};
/** kit da origem (até 4, que é o que a tela mostra): arma ou catalisador, apoio e poções */
export const ORIGIN_KIT: Record<string, string[]> = {
  guerreiro: ["minecraft:iron_sword", "fendas:escudo_ferro", "fendas:pocao_cura_1", "fendas:pocao_folego"],
  mago: ["fendas:cajado_aprendiz", "fendas:artefato_arcano", "fendas:pocao_cura_1", "fendas:pocao_mana"],
  paladino: ["fendas:maca_ferro", "fendas:selo_sagrado", "fendas:escudo_ferrado", "fendas:pocao_cura_1"],
  arqueiro: ["fendas:arco_curto", "minecraft:arrow", "fendas:adaga_ferro", "fendas:pocao_cura_1"],
  assassino: ["fendas:adaga_ferro", "fendas:espada_curta_ferro", "fendas:pocao_cura_1", "fendas:pocao_folego"],
  druida: ["fendas:selo_sagrado", "fendas:artefato_arcano", "fendas:pocao_cura_1", "fendas:pocao_mana"],
  monge: ["fendas:luvas_ferro", "minecraft:bread", "fendas:pocao_cura_1", "fendas:pocao_folego"],
  bruxo: ["fendas:varinha_aprendiz", "fendas:artefato_arcano", "fendas:pocao_cura_1", "fendas:pocao_mana"],
  feiticeiro: ["fendas:varinha_aprendiz", "fendas:artefato_arcano", "fendas:pocao_cura_1", "fendas:pocao_mana"],
  bardo: ["fendas:violino_tempestade", "fendas:pocao_cura_1", "fendas:pocao_mana", "fendas:pocao_folego"],
};
/** quantos de cada; o que não está aqui vem um */
const KIT_QUANTOS: Record<string, number> = { "minecraft:arrow": 32, "minecraft:bread": 6, "fendas:pocao_cura_1": 3, "fendas:pocao_mana": 3, "fendas:pocao_folego": 2 };
export const WEAPON_NAMES: Record<string, string> = { shortsword: "espada curta", hatchet: "machadinha", gauntlet: "luvas", bow: "arco ou besta", gun: "arma de fogo", fists: "mãos vazias", melee: "arma corpo a corpo", sword: "espada", axe: "machado", dagger: "adaga", halberd: "alabarda", mace: "maça", katana: "katana", greatsword: "espadona", spear: "lança", trident: "tridente", scythe: "foice" };
const MELEE = ["sword", "axe", "dagger", "halberd", "mace", "katana", "greatsword", "spear", "trident", "shortsword", "hatchet", "gauntlet", "scythe"];
export const weaponOk = (need: string | undefined, kind: string) => !need || (need === "melee" ? MELEE.includes(kind) : need === kind);

export const MEM_LEVELS = [10, 20, 30, 40];
export const MAX_STONES = 4;
export function slots(d: PlayerData) {
  return 3 + MEM_LEVELS.filter((l) => d.lvl >= l).length + Math.min(MAX_STONES, d.memStones ?? 0);
}

/** v0.8: personagens antigos — aprende a habilidade da classe e equipa */
export function migrate(p: Player) {
  const d = getData(p);
  if (d.learned) {
    // quem já existia recebe o que a origem passou a ensinar: aprende, e memoriza se houver vaga
    for (const extra of ORIGIN_EXTRA[d.cls] ?? []) {
      if (d.learned.includes(extra)) continue;
      d.learned.push(extra);
      if ((d.equip ??= []).length < slots(d)) d.equip.push(extra);
      markDirty(p);
    }
    return false;
  }
  d.learned = [];
  d.equip = [];
  d.memStones = 0;
  const s = ORIGIN_SKILL[d.cls];
  if (s)
    for (const id of [s, ...(ORIGIN_EXTRA[d.cls] ?? [])]) {
      d.learned.push(id);
      d.equip.push(id);
    }
  // quem já jogava ganha o catalisador da origem (sem ele as magias não saem mais)
  if (d.cls && !d.originKit) {
    d.originKit = true;
    const cats = (ORIGIN_KIT[d.cls] ?? []).filter((id) => CATALYSTS[id]);
    system.runTimeout(() => {
      for (const id of cats)
        try {
          const left = p.getComponent("minecraft:inventory")?.container?.addItem(new ItemStack(id, 1));
          if (left) p.dimension.spawnItem(left, p.location);
        } catch {}
      msg(p, "§b§lFendas v0.8 — Sem Classes!§r §7Sua classe virou sua §fOrigem§7. Agora qualquer um aprende qualquer habilidade: veja §fDiário → Habilidades e Memória§7." + (cats.length ? " §7Você recebeu um §fcatalisador§7: magias exigem §9cajado§7 ou §6selo§7 na mão (vale a secundária)." : ""));
    }, 60);
  }
  markDirty(p);
  return true;
}

export function learn(p: Player, id: string): boolean {
  const d = getData(p);
  migrate(p);
  if (!SKILLS[id] || d.learned!.includes(id)) return false;
  d.learned!.push(id);
  // vaga livre? equipa direto
  if (d.equip!.length < slots(d)) d.equip!.push(id);
  markDirty(p);
  return true;
}

/** o que a magia pede deste personagem: quem já a sabia antes do Presságio não precisa dele */
export function reqDe(d: PlayerData, id: string): [AttrKey, number][] {
  return (Object.entries(SKILLS[id]?.req ?? {}) as [AttrKey, number][]).filter(([k]) => k !== "pre" || !d.preLivre?.includes(id));
}
export function missingReq(p: Player, id: string): string[] {
  const m = SKILLS[id];
  if (!m) return [];
  const d = getData(p);
  const out: string[] = [];
  for (const [k, v] of reqDe(d, id)) if (total(d, k) < v) out.push(`${ATTR_NAMES[k]} ${total(d, k)}/${v}`);
  return out;
}
/** modo de teste (/fendas:livre): quem está aqui usa técnicas e magias sem os atributos; some ao reiniciar */
export const semRequisito = new Set<string>();
/** motivo para não poder usar agora (ou "" se pode) e a potência do catalisador */
export function canUse(p: Player, id: string): { why: string; power: number } {
  const m = SKILLS[id];
  if (!m) return { why: "", power: 1 };
  const miss = semRequisito.has(p.id) ? [] : missingReq(p, id);
  if (miss.length) return { why: `§cRequisitos: ${miss.join(", ")}`, power: 1 };
  if (m.school === "tecnica") {
    const wk = mainhand(p)?.typeId === "fendas:emblema" ? "fists" : weaponKind(mainhand(p));
    // a Ceifadora do Inverno era alabarda: a Cinza gravada nela fica, só não sai
    if (wk === "scythe" && m.weapon === "halberd" && weaponArt(mainhand(p)) === id) return { why: "§7Essa Cinza é de alabarda, e esta arma agora é uma foice. Agache e use para trocar de técnica.", power: 1 };
    if (!(m.weapon === "fists" ? punhosValem(getData(p).cls, wk) : weaponOk(m.weapon, wk))) return { why: `§7Precisa de ${WEAPON_NAMES[m.weapon!] ?? m.weapon} na mão.`, power: 1 };
    return { why: "", power: 1 };
  }
  if (m.school === "racial") return { why: "", power: 1 };
  const c = catalystFor(p, m.school, DE_PRESSAGIO.has(id));
  if (!c) {
    const need = m.school === "aprendiz" ? "um §9cajado§7, §9varinha§7, §6selo§7 ou §binstrumento" : m.school === "cancao" ? "um §binstrumento" : m.school === "feitico" ? "um §9cajado§7 ou §9varinha" : m.school === "milagre" ? "um §6selo sagrado" : "um §9cajado§7, §9varinha§7 ou §6selo";
    return { why: `§7Precisa de ${need}§7 na mão${m.school === "cancao" ? " principal" : " (principal ou secundária)"}.`, power: 1 };
  }
  return { why: "", power: c.mult };
}

/** perto de uma cama ou no Santuário dos Ventos */
export function atRestPlace(p: Player): boolean {
  if (p.dimension.id === DIM_ARQ && distXZ(p.location, { x: 0.5, y: 101, z: 3.5 }) < 30) return true;
  const l = p.location;
  for (let dx = -3; dx <= 3; dx++)
    for (let dy = -1; dy <= 1; dy++)
      for (let dz = -3; dz <= 3; dz++) {
        try {
          const b = p.dimension.getBlock({ x: Math.floor(l.x) + dx, y: Math.floor(l.y) + dy, z: Math.floor(l.z) + dz });
          if (b?.typeId.endsWith("_bed") || b?.typeId === "minecraft:bed") return true;
        } catch {}
      }
  return false;
}

// ---------------- pergaminhos ----------------
export function makeScroll(id: string, name: string): ItemStack {
  const it = new ItemStack("fendas:pergaminho", 1);
  const m = SKILLS[id];
  it.nameTag = `§fPergaminho: §e${name}`;
  const req = m ? Object.entries(m.req).map(([k, v]) => `${ATTR_NAMES[k as AttrKey]} ${v}`).join(", ") : "";
  it.setLore([`§7Use para aprender.`, req ? `§8Requer ${req}` : "", `§0sk:${id}`].filter(Boolean));
  return it;
}
export function scrollSkill(it: ItemStack | undefined): string | undefined {
  if (!it || it.typeId !== "fendas:pergaminho") return undefined;
  const tag = it.getLore().find((l) => l.startsWith("§0sk:"));
  return tag?.slice(5);
}
const makeArtefatoDoKit = (id: string) => (id.startsWith("fendas:artefato_") ? makeArtefato(id) : undefined);
export function originKit(cls: string): ItemStack[] {
  const out: ItemStack[] = [];
  for (const id of ORIGIN_KIT[cls] ?? []) {
    try {
      out.push(makeArtefatoDoKit(id) ?? new ItemStack(id, KIT_QUANTOS[id] ?? 1));
    } catch {}
  }
  return out;
}
export const originName = (cls: string) => CLASS_BY_ID.get(cls)?.name ?? "";
void msg;

// ---------------- Cinzas de Guerra (v0.9) ----------------
export function makeAsh(id: string, name: string): ItemStack {
  const it = new ItemStack("fendas:cinza_guerra", 1);
  const m = SKILLS[id];
  it.nameTag = `§6Cinza de Guerra: §e${name}`;
  const req = m ? Object.entries(m.req).map(([k, v]) => `${ATTR_NAMES[k as AttrKey]} ${v}`).join(", ") : "";
  it.setLore([`§7Use para gravar numa arma (${WEAPON_NAMES[m?.weapon ?? ""] ?? m?.weapon}).`, "§7A técnica vem com a arma e não ocupa vaga.", req ? `§8Requer ${req}` : "", `§0ash:${id}`].filter(Boolean));
  return it;
}
export const ashSkill = (it: ItemStack | undefined) => (it?.typeId === "fendas:cinza_guerra" ? it.getLore().find((l) => l.startsWith("§0ash:"))?.slice(6) : undefined);
/** técnica gravada na arma (lore "§0art:<id>") */
export function weaponArt(it: ItemStack | undefined): string | undefined {
  try {
    return it?.getLore().find((l) => l.startsWith("§0art:"))?.slice(6);
  } catch {
    return undefined;
  }
}
export function engrave(it: ItemStack, id: string, name: string) {
  const lore = it.getLore().filter((l) => !l.startsWith("§0art:") && !l.startsWith("§6Cinza:"));
  lore.push(`§6Cinza: §e${name}`, `§0art:${id}`);
  it.setLore(lore);
}
