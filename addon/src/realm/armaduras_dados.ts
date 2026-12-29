// Gerado por scripts/gen_armaduras.py. Não editar.
export type Peca = "elmo" | "peito" | "calca" | "bota";
export const CONJUNTOS: Record<string, { n: number; nome: string; mc?: string; material?: string; prot?: number[]; dureza?: number; roupa?: boolean; fem?: number[]; masc?: number[] }> = {
  "couro": {
    "n": 1,
    "nome": "Couro",
    "mc": "leather",
    "fem": [
      29
    ]
  },
  "malha": {
    "n": 2,
    "nome": "Malha",
    "mc": "chainmail",
    "fem": [
      30
    ]
  },
  "ferro": {
    "n": 3,
    "nome": "Ferro",
    "mc": "iron",
    "fem": [
      31
    ]
  },
  "ouro": {
    "n": 4,
    "nome": "Ouro",
    "mc": "golden",
    "fem": [
      32
    ]
  },
  "diamante": {
    "n": 5,
    "nome": "Diamante",
    "mc": "diamond",
    "fem": [
      33
    ]
  },
  "netherite": {
    "n": 6,
    "nome": "Netherite",
    "mc": "netherite",
    "fem": [
      34
    ]
  },
  "cobre": {
    "n": 28,
    "nome": "Cobre",
    "mc": "copper",
    "fem": [
      35
    ]
  },
  "rei_sitiado": {
    "n": 7,
    "nome": "Rei Sitiado",
    "material": "fendas:ferro_coroado",
    "prot": [
      3,
      8,
      6,
      3
    ],
    "dureza": 3,
    "fem": [
      26,
      27
    ]
  },
  "samurai_lua": {
    "n": 8,
    "nome": "Samurai da Lua",
    "material": "fendas:coracao_geada",
    "prot": [
      3,
      8,
      6,
      2
    ],
    "dureza": 2,
    "fem": [
      18
    ]
  },
  "rosa_negra": {
    "n": 9,
    "nome": "Rosa Negra",
    "material": "fendas:espinho_ancestral",
    "prot": [
      3,
      8,
      6,
      2
    ],
    "dureza": 2,
    "fem": [
      17
    ]
  },
  "sol_morto": {
    "n": 10,
    "nome": "Sol Morto",
    "material": "fendas:relicario_profanado",
    "prot": [
      3,
      8,
      6,
      3
    ],
    "dureza": 3,
    "fem": [
      19
    ]
  },
  "cacador": {
    "n": 11,
    "nome": "Caçador do Crepúsculo",
    "material": "fendas:espinho_ancestral",
    "prot": [
      3,
      7,
      5,
      2
    ],
    "dureza": 2,
    "fem": [
      23
    ]
  },
  "catedral": {
    "n": 12,
    "nome": "Penitente da Catedral",
    "material": "fendas:relicario_profanado",
    "prot": [
      3,
      8,
      6,
      2
    ],
    "dureza": 2,
    "fem": [
      20
    ]
  },
  "inverno": {
    "n": 13,
    "nome": "Guardião do Inverno",
    "material": "fendas:coracao_geada",
    "prot": [
      3,
      8,
      6,
      3
    ],
    "dureza": 3,
    "fem": [
      21
    ]
  },
  "colosso": {
    "n": 14,
    "nome": "Colosso",
    "material": "fendas:carapaca_verme",
    "prot": [
      3,
      8,
      6,
      3
    ],
    "dureza": 3,
    "fem": [
      25
    ]
  },
  "dragao": {
    "n": 15,
    "nome": "Último Dragão",
    "material": "fendas:carapaca_verme",
    "prot": [
      3,
      8,
      6,
      2
    ],
    "dureza": 2,
    "fem": [
      22
    ]
  },
  "pistoleiro": {
    "n": 16,
    "nome": "Pistoleiro Mecânico",
    "material": "fendas:engrenagem_roubada",
    "prot": [
      3,
      7,
      5,
      2
    ],
    "dureza": 2,
    "fem": [
      24
    ]
  },
  "viuva_lua": {
    "n": 36,
    "nome": "Viúva da Lua",
    "material": "fendas:relicario_profanado",
    "prot": [
      3,
      7,
      5,
      2
    ],
    "dureza": 2,
    "fem": [
      43
    ]
  },
  "rainha_lua": {
    "n": 37,
    "nome": "Rainha da Lua",
    "material": "fendas:coracao_geada",
    "prot": [
      3,
      8,
      6,
      2
    ],
    "dureza": 2,
    "fem": [
      44
    ]
  },
  "astronomo": {
    "n": 38,
    "nome": "Astrônomo Cego",
    "material": "fendas:engrenagem_roubada",
    "prot": [
      3,
      7,
      5,
      2
    ],
    "dureza": 2,
    "fem": [
      45
    ]
  },
  "vidraca": {
    "n": 39,
    "nome": "Vidraça Partida",
    "material": "fendas:ferro_coroado",
    "prot": [
      3,
      8,
      6,
      2
    ],
    "dureza": 2,
    "fem": [
      46,
      50
    ],
    "masc": [
      53
    ]
  },
  "bruxa_pantano": {
    "n": 40,
    "nome": "Bruxa do Pântano",
    "material": "fendas:espinho_ancestral",
    "prot": [
      3,
      7,
      5,
      2
    ],
    "dureza": 2,
    "fem": [
      47,
      51,
      52
    ],
    "masc": [
      54,
      55
    ]
  },
  "coracao_bosque": {
    "n": 41,
    "nome": "Coração do Bosque",
    "material": "fendas:espinho_ancestral",
    "prot": [
      3,
      8,
      6,
      2
    ],
    "dureza": 2,
    "fem": [
      48
    ]
  },
  "pele_estacoes": {
    "n": 42,
    "nome": "Pele das Estações",
    "material": "fendas:carapaca_verme",
    "prot": [
      3,
      7,
      5,
      2
    ],
    "dureza": 2,
    "fem": [
      49
    ]
  },
  "opera_tempestade": {
    "n": 56,
    "nome": "Ópera da Tempestade",
    "material": "fendas:coracao_geada",
    "prot": [
      3,
      7,
      5,
      2
    ],
    "dureza": 2,
    "fem": [
      59
    ]
  },
  "carrilhao": {
    "n": 57,
    "nome": "Carrilhão",
    "material": "fendas:ferro_coroado",
    "prot": [
      3,
      8,
      6,
      2
    ],
    "dureza": 2,
    "fem": [
      60
    ]
  },
  "fiandeira": {
    "n": 58,
    "nome": "Fiandeira de Cordas",
    "material": "fendas:espinho_ancestral",
    "prot": [
      3,
      7,
      5,
      2
    ],
    "dureza": 2,
    "fem": [
      61
    ]
  },
  "mago_astronomo": {
    "n": 62,
    "nome": "Cartógrafo da Meia-Noite",
    "prot": [
      2,
      4,
      3,
      1
    ],
    "dureza": 0,
    "roupa": true,
    "fem": [
      65
    ]
  },
  "mago_viajante": {
    "n": 63,
    "nome": "Mago Viajante",
    "prot": [
      2,
      4,
      3,
      1
    ],
    "dureza": 0,
    "roupa": true,
    "fem": [
      66
    ]
  },
  "mago_arquimago": {
    "n": 64,
    "nome": "Arquimago da Corte",
    "prot": [
      2,
      4,
      3,
      1
    ],
    "dureza": 0,
    "roupa": true,
    "fem": [
      67
    ]
  }
};
/** números de fendas:arm_calca com saia até o chão, e os clipes que têm versão de passo curto (<nome>_saia) */
export const SAIAS_LONGAS = new Set<number>([36, 62, 63, 64, 17, 18, 19, 20, 21, 22, 24, 25, 26, 27, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 59, 60, 61, 65, 66, 67, 53, 54]);
export const CLIPES_SAIA = new Set<string>(["s_c1", "s_c2", "s_c3", "s_fin", "s_heavy", "a_c1", "a_c2", "a_fin", "a_heavy", "m_c1", "m_fin", "m_heavy", "sp_c1", "sp_c2", "sp_c3", "sp_fin", "sp_heavy", "t_c1", "t_c2", "t_fin", "t_heavy", "f_c1", "f_c2", "f_c3", "f_fin", "f_heavy", "dodge", "dash", "slide", "s_run", "s_dodge", "s_charged", "a_run", "a_dodge", "a_charged", "d_c1", "d_c2", "d_c3", "d_fin", "d_heavy", "d_run", "d_dodge", "d_charged", "h_c1", "h_c2", "h_fin", "h_heavy", "h_run", "h_dodge", "h_charged", "s_arte", "s_arte2", "a_arte", "sp_arte", "m_arte", "sp_run", "sp_dodge", "sp_charged", "m_c2", "m_run", "m_dodge", "m_charged", "arte_giro", "arte_investida", "arte_pisao", "arte_execucao", "arte_vendaval", "arte_fenda", "arte_gancho", "arte_perfura", "arte_chuva", "arte_passo", "arte_grito", "arte_contra", "arte_revide", "arte_lunar", "arte_disco", "arte_furia", "arte_sombras", "arte_marca", "arte_lua", "arte_dragao", "arte_sino", "arte_mil", "arte_mare", "arte_jardim", "arte_valsa", "arte_racha", "arte_ciclone", "arte_colheita", "arte_punhais", "arte_veu", "arte_veneno", "arte_moinho", "arte_estande", "arte_ceifa", "arte_juizo", "arte_pele", "arte_abalo", "arte_relampago", "arte_andorinha", "arte_olhomar", "arte_arpao", "arte_tormenta", "arte_abraco", "arte_certeiro", "arte_ligeira", "arte_coronha", "arte_chumbo", "k_c1", "k_c2", "k_c3", "k_fin", "k_heavy", "k_run", "k_dodge", "k_charged", "arte_saque", "arte_flores", "arte_fluxo", "arte_rubra", "arte_embainha", "arte_desvia", "k_arte", "gs_c1", "gs_c2", "gs_fin", "gs_heavy", "gs_run", "gs_dodge", "gs_charged", "arte_muralha", "arte_rebatida", "arte_enterro", "arte_teimosia", "arte_horizonte", "arte_ariete", "gs_tumulo", "gs_eclipse", "s_rosa", "a_bafo", "d_reflexo", "h_nevasca", "m_gigante", "sp_dragao", "t_abismo", "g_tocata", "ar_solta", "arte_estelar", "arte_recuo", "arte_olho", "g_tiro", "g_recarga", "p_tiro", "p_recarga", "ar_puxa", "b_tiro", "o_tiro", "ss_c1", "ss_c2", "ss_c3", "ss_fin", "ss_heavy", "ss_run", "ss_dodge", "ss_charged", "hx_c1", "hx_c2", "hx_c3", "hx_fin", "hx_heavy", "hx_run", "hx_dodge", "hx_charged", "arte_pomo", "arte_vaivem", "arte_duelo", "arte_tesoura", "arte_legua", "arte_arremesso", "arte_lenha", "arte_rasteira", "arte_ricochete", "arte_crava", "gl_c1", "gl_c2", "gl_c3", "gl_fin", "gl_heavy", "gl_run", "gl_dodge", "gl_charged", "arte_rajada", "arte_uppercut", "arte_tremor", "arte_agarra", "arte_ossos", "gl_pistao", "tr_c1", "tr_c2", "tr_c3", "tr_fin", "tr_heavy", "tr_run", "tr_dodge", "tr_charged", "ss_partido", "hx_revoada", "s_charge", "a_charge", "d_charge", "h_charge", "sp_charge", "m_charge", "k_charge", "gs_charge", "ss_charge", "hx_charge", "gl_charge", "tr_charge", "s_c1_hit", "s_c2_hit", "s_c3_hit", "s_fin_hit", "s_heavy_hit", "s_run_hit", "s_dodge_hit", "s_charged_hit", "a_c1_hit", "a_c2_hit", "a_fin_hit", "a_heavy_hit", "a_run_hit", "a_dodge_hit", "a_charged_hit", "d_c1_hit", "d_c2_hit", "d_c3_hit", "d_fin_hit", "d_heavy_hit", "d_run_hit", "d_dodge_hit", "d_charged_hit", "h_c1_hit", "h_c2_hit", "h_fin_hit", "h_heavy_hit", "h_run_hit", "h_dodge_hit", "h_charged_hit", "sp_c1_hit", "sp_c2_hit", "sp_c3_hit", "sp_fin_hit", "sp_heavy_hit", "sp_run_hit", "sp_dodge_hit", "sp_charged_hit", "k_c1_hit", "k_c2_hit", "k_c3_hit", "k_fin_hit", "k_heavy_hit", "k_run_hit", "k_dodge_hit", "k_charged_hit", "gs_c1_hit", "gs_c2_hit", "gs_fin_hit", "gs_heavy_hit", "gs_run_hit", "gs_dodge_hit", "gs_charged_hit", "ss_c1_hit", "ss_c2_hit", "ss_c3_hit", "ss_fin_hit", "ss_heavy_hit", "ss_run_hit", "ss_dodge_hit", "ss_charged_hit", "hx_c1_hit", "hx_c2_hit", "hx_c3_hit", "hx_fin_hit", "hx_heavy_hit", "hx_run_hit", "hx_dodge_hit", "hx_charged_hit", "gl_c1_hit", "gl_c2_hit", "gl_c3_hit", "gl_fin_hit", "gl_heavy_hit", "gl_run_hit", "gl_dodge_hit", "gl_charged_hit", "tr_c1_hit", "tr_c2_hit", "tr_c3_hit", "tr_fin_hit", "tr_heavy_hit", "tr_run_hit", "tr_dodge_hit", "tr_charged_hit", "m_c1_hit", "m_c2_hit", "m_fin_hit", "m_heavy_hit", "m_run_hit", "m_dodge_hit", "m_charged_hit", "folego", "cast_forward", "cast_raise", "roar", "slam", "palm", "volley", "conj_barreira", "conj_rapida", "conj_media", "conj_forte", "conj_suprema", "solta_barreira", "solta_rapida", "solta_media", "solta_forte", "solta_suprema", "conj_sopro", "conj_feixe", "conj_arco", "conj_onda", "conj_desfeita", "voo_paira", "voo_frente", "voo_rapido", "voo_para", "fc_c1", "fc_c2", "fc_fin", "fc_heavy", "fc_run", "fc_dodge", "fc_charged", "fc_lanca", "fc_pega", "fc_charge", "fc_c1_hit", "fc_c2_hit", "fc_fin_hit", "fc_heavy_hit", "fc_run_hit", "fc_dodge_hit", "fc_charged_hit", "fc_hora", "fc_finca", "fc_sulco", "fc_safra"]);
export const MATERIAIS_CHEFE: Record<string, { nome: string; chefe: string }> = {
  "fendas:coracao_geada": {
    "nome": "Coração de Geada",
    "chefe": "guardiao_gelo"
  },
  "fendas:espinho_ancestral": {
    "nome": "Espinho Ancestral",
    "chefe": "devorador_selva"
  },
  "fendas:carapaca_verme": {
    "nome": "Carapaça do Verme",
    "chefe": "verme_dunas"
  },
  "fendas:relicario_profanado": {
    "nome": "Relicário Profanado",
    "chefe": "cleriga_corrompida"
  },
  "fendas:ferro_coroado": {
    "nome": "Ferro Coroado",
    "chefe": "rei_sitiado"
  },
  "fendas:engrenagem_roubada": {
    "nome": "Engrenagem Roubada",
    "chefe": "capitao_bandido"
  }
};
