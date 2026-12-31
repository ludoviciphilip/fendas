/**
 * Quanto cada magia de cajado e selo demora para sair. Esta tabela manda: o `tempo` passado a `defineConjuracao`
 * pelos módulos é ignorado. Magia fora daqui conta como média. Poderes de raça não entram (ritual antigo).
 */
export type Forca = "barreira" | "rapida" | "media" | "forte" | "suprema" | "raca";

/** ticks de conjuração de cada força */
export const TEMPOS: Record<Forca, number> = { barreira: 5, rapida: 8, media: 20, forte: 36, suprema: 60, raca: 9 };

const LISTAS: Record<Exclude<Forca, "raca" | "media">, string> = {
  barreira: "veu_aprendiz escudo_fe bolha osso_guardiao pele_pedra espelho_luz barreira_arcana juramento_luz",
  rapida: "sarca orbe teleporte brasa jato_dagua trilha_gelo retroceder ler_inimigo punho_fe flutuar mao_mana estrondo",
  forte: "sombra_desobediente constelacao muralha_chamas raio_saltador chuva_mansa prisao_gelo julgamento lanca_solar explosao_arcana poco_sombra tempo_lento apressar fogo_juizo erguer_ossos hino_guerra sentenca grande_final",
  suprema: "meteoro tempestade bencao_vigilia florescer ultimo_canto lua_viuva",
};
/** médias: listadas só para a tabela ficar completa */
const MEDIAS = "sementes_travessas livro_faminto labareda lanca_gelo lanca_raios luz maldicao fogo_fatuo sapo_brejo nuvem_estimacao bosque dreno marca_destino garra_sombra manto_sombra farol bencao_forca bencao_amparo maldicao_peso maldicao_silencio maldicao_elo ultimo_suspiro arma_mudada trocar_material fio_destino olho_distante raizes_vivas dom_vida miragens veu_esquecido pavor ponte_mana voar rajada_fogo jato_glacial corrente_raios mare coluna_aurora sudario_sombra lamento marcha_trovao canto_abrigo coro_hipnotico acalanto";

export const FORCA_DE: Record<string, Forca> = {};
for (const id of MEDIAS.split(" ")) FORCA_DE[id] = "media";
for (const [f, ids] of Object.entries(LISTAS)) for (const id of ids.split(" ")) FORCA_DE[id] = f as Forca;

export const forcaDe = (id: string): Forca => FORCA_DE[id] ?? "media";
/** fortes feitas de vários lançamentos curtos: o ritual de cada um é o de outra força */
const RITUAL: Record<string, Forca> = { constelacao: "rapida" };
export const ritualDe = (id: string): Forca => RITUAL[id] ?? forcaDe(id);
