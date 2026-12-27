# Brilho noturno

O grupo joga com o **Vibrant Visuals** (VV). A 0.15.46 faz acender o que ficava apagado. **Nada dela foi confirmado no
jogo ainda.** O teste é `/fendas:teste` → Comparar brilho. Quem aplica é `addon/scripts/brilho.py`, último passo do `build.sh`.

## A regra em uso (inferida, sem outra prova)

Com duas camadas no mesmo lugar (base `entity_alphatest` e passe `entity_emissive_alpha`), **parece** valer o MER da
BASE. Explica as oito peças vistas em 27/12; não há documentação que diga isso, e o teste foi em manequim. Se uma peça
tratada continuar apagada, é a regra que precisa ser revista.

## O que mudou na 0.15.46

A base ganha `texture_set` com verde só onde o passe desenha. O `brilho.py` confere isso nos arquivos gravados e para o
build se falhar. Nenhuma cor muda.

| grupo | texturas | verde na base | passe e alpha |
|---|---|---|---|
| armaduras com passe (cortes e peles) | 33 | 100 | MER igual ao da base; alpha médio (só conta sem VV) |
| Experimento (já aprovado) | 7 | 100 | como na amostra |
| Aroeira (`guardiao_druida`) | 1 | 40 | MER 40; alpha, cor, metal e rugosidade como eram |
| Semente Travessa, Sombra Desobediente, vela do Reitor | 3 | 200, 100, 200 | MER igual; alpha do nível (na vela, só a chama) |
| artefatos flutuantes, Lua no jogador, formas, vassouras | 21 | artefato e lua 100; formas 200; vassouras 200 (a da lua 100) | não mudam |
| artes dos artefatos (`vfx/art_*` e `tiro_art_*`) | 10 | 255, o que o passe já pedia | não mudam |

**Voltaram ao original:** morador forjado, magia nova, Clériga, guardião de gelo, cajado erudito e magia raio. Nenhuma
outra magia teve o brilho mexido.

**Material das armaduras** (`MATERIAL_ARMADURA`): só vira metal o que é chapa, ouro, latão, bronze ou prata pela cor;
capa, saia, cauda e fitas nunca (vem da geometria), menos na Sol Morto, que fica igual à amostra aprovada. Pano, couro,
pedra, osso e folha ficam com o material de sempre (metal 0, rugosidade 255). Gelo e cristal ficam lisos, sem metal. O
pixel que brilha fica com rugosidade 40.

**No jogador de verdade:** a armadura é desenhada pela entidade do jogador (`fendas_armaduras.rc.json`, gerado por
`gen_armaduras.py`): base com `Material.default` e brilho com `arm_luz`, na mesma geometria. São os mesmos PNG do
manequim, e o `texture_set` fica ao lado do PNG, então o tratamento chega lá. Conferido no pacote gerado (33 de 33);
o efeito no jogador só o jogo confirma.

## Duvidosas (não mexidas)

- **Olhos e marcas dos povos no jogador** (`corpo/*_olho*_glow`, `corpo/*_luz*`): a camada acesa é uma cabeça um fio
  maior (0,06 px) que a opaca de baixo. Não é o mesmo lugar, e pela regra deve valer o MER dela. Se os olhos não
  acenderem no escuro, é este o caso.
- **Reitor com velas** (`reitor_glow_v1` a `v8`): olhos e chamas emitem (base 160); a luz quente fraca no rosto, na gola
  e no nicho não, porque ali a base tem verde 0. A base é uma só para qualquer número de velas, então não dá para dar
  verde a ela sem acender também com as velas apagadas.
- **Aroeira não estava zerada:** no pacote completo a base dela já tinha verde 26 nos 17 pixels do brilho (a lista
  antiga dizia o contrário). Foi a 40; a diferença pode ser pequena.
- Auréolas, camadas de luz do jogador, pontas de cajado, selo e varinha e a Rainha da Lua no céu têm geometria própria,
  sem base por baixo: não se encaixam.

## Níveis

| nível | verde do MER | alpha (sem VV) |
|---|---|---|
| médio | 100 | 109 |
| forte | 200 | 12 |

Pixel preto do passe fica com alpha 255 e verde 0. Textura usada também por passe opaco ou `entity_alphablend` não tem o
alpha mexido (o script recusa). Alpha intermediário feito de propósito fica como está.

## Chave da comparação

A = como era, B = nova (o que o build entrega), C = nova com verde 200, embaralhadas:
netherite A=nova B=mais forte C=como era. Astrônomo (corte feminino) A=como era B=nova C=mais forte.
Rainha da Lua (corte feminino) A=mais forte B=como era C=nova. Aroeira A=nova B=como era C=mais forte.

## Resultado no jogo (Luis, 27/12, Vibrant Visuals, à noite)

| peça | resposta dele | o que era | decisão |
|---|---|---|---|
| Armadura Sol Morto | A e B | só MER / MER e alpha; C, como era, apagada | fica o novo |
| Experimento | A e C iguais | MER e alpha / só MER; B, como era, diferente | fica o novo |
| Morador forjado | B | como era | volta |
| Magia nova | B | como era | volta |
| Clériga, guardião, cajado, raio | três iguais | - | nada a mudar no resto do tipo |

- **H1 confirmada na amostra:** só o alpha não muda nada no VV.
- **H2 falsa:** passe sem MER não apaga a base. As 129 texturas "passe sem MER, base emite" ficam como estão.
- **Regra que explica as oito peças (inferida, sem outra prova):** com duas camadas no mesmo lugar, vale o MER da BASE. Base sem
  `texture_set` fica apagada mesmo com o passe em 255. É o caso das armaduras e das que não emitem em lugar nenhum.
- Baixar o verde das magias não agradou: não aplicar às 4169 no máximo.

## Histórico: estado antes da amostra (0.15.45)

Gerado antes de qualquer correção; não descreve o pacote de hoje, e a linha da Aroeira está errada (ver acima).
`brilho.py --lista X.md`, sobre um addon gerado, escreve o estado atual. "G" é o verde médio nos pixels que o passe
desenha. "Base" é a textura de baixo, de mesmo desenho.

| textura (sob textures/entity/) | MER do passe | MER da base | diagnóstico VV | nível | cuidados |
|---|---|---|---|---|---|
| experimento_fogo_glow | sem texture_set | sem texture_set | A: passe sem MER e a base não emite: apagado no VV | amostra: medio | (b) 232 px pretos |
| experimento_gelo_glow | sem texture_set | sem texture_set | A: passe sem MER e a base não emite: apagado no VV | amostra: medio | (b) 232 px pretos |
| experimento_misto0_glow | sem texture_set | sem texture_set | A: passe sem MER e a base não emite: apagado no VV | amostra: medio | (b) 232 px pretos |
| experimento_misto1_glow | sem texture_set | sem texture_set | A: passe sem MER e a base não emite: apagado no VV | amostra: medio | (b) 232 px pretos |
| experimento_misto2_glow | sem texture_set | sem texture_set | A: passe sem MER e a base não emite: apagado no VV | amostra: medio | (b) 232 px pretos |
| experimento_raio_glow | sem texture_set | sem texture_set | A: passe sem MER e a base não emite: apagado no VV | amostra: medio | (b) 232 px pretos |
| guardiao_druida_glow | sem texture_set | sem texture_set | A: passe sem MER e a base não emite: apagado no VV | forte | - |
| reitor_vela | sem texture_set | - | A: passe sem MER e a base não emite: apagado no VV | forte | - |
| semente_travessa_glow | sem texture_set | sem texture_set | A: passe sem MER e a base não emite: apagado no VV | forte | - |
| sombra_desobediente_glow | sem texture_set | sem texture_set | A: passe sem MER e a base não emite: apagado no VV | médio | (b) 4 px pretos |
| alcateia_sombra_glow | sem texture_set | mapa G 255 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| alquimista_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| andarilho_glow | sem texture_set | mapa G 150 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | (g) 6 px com alpha intermediário |
| armas/asa_corvo_glow | sem texture_set | mapa G 180 em 100% | A: passe sem MER, base emite | médio | (g) 139 px com alpha intermediário |
| armas/asa_osso_glow | sem texture_set | mapa G 81 em 100% | A: passe sem MER, base emite | médio | (g) 95 px com alpha intermediário |
| armas/ceifa_inverno_glow | sem texture_set | mapa G 89 em 100% | A: passe sem MER, base emite | médio | (g) 1601 px com alpha intermediário |
| armas/coral_abissal_glow | sem texture_set | mapa G 117 em 100% | A: passe sem MER, base emite | médio | (g) 501 px com alpha intermediário |
| armas/epitafio_glow | sem texture_set | mapa G 121 em 100% | A: passe sem MER, base emite | médio | (g) 774 px com alpha intermediário |
| armas/espada_celeste_glow | sem texture_set | mapa G 64 em 100% | A: passe sem MER, base emite | médio | (g) 208 px com alpha intermediário |
| armas/espinha_dragao_glow | sem texture_set | mapa G 180 em 100% | A: passe sem MER, base emite | médio | (g) 69 px com alpha intermediário |
| armas/estilhaco_glow | sem texture_set | mapa G 105 em 100% | A: passe sem MER, base emite | médio | (g) 427 px com alpha intermediário |
| armas/goela_fornalha_glow | sem texture_set | mapa G 198 em 100% | A: passe sem MER, base emite | médio | (g) 95 px com alpha intermediário |
| armas/lanca_ventos_glow | sem texture_set | mapa G 235 em 100% | A: passe sem MER, base emite | médio | - |
| armas/maca_aurora_glow | sem texture_set | mapa G 235 em 100% | A: passe sem MER, base emite | médio | - |
| armas/machado_runico_glow | sem texture_set | mapa G 230 em 100% | A: passe sem MER, base emite | médio | - |
| armas/noctambula_glow | sem texture_set | mapa G 93 em 100% | A: passe sem MER, base emite | médio | (g) 1178 px com alpha intermediário |
| armas/punho_colosso_glow | sem texture_set | mapa G 229 em 100% | A: passe sem MER, base emite | médio | - |
| armas/rei_partido_glow | sem texture_set | mapa G 173 em 100% | A: passe sem MER, base emite | médio | (g) 278 px com alpha intermediário |
| armas/repetidor_glow | sem texture_set | mapa G 235 em 100% | A: passe sem MER, base emite | médio | - |
| armas/rifle_bobina_glow | sem texture_set | mapa G 235 em 100% | A: passe sem MER, base emite | médio | - |
| armas/rosa_negra_glow | sem texture_set | mapa G 145 em 100% | A: passe sem MER, base emite | médio | (g) 121 px com alpha intermediário |
| armas/sol_morto_glow | sem texture_set | mapa G 227 em 100% | A: passe sem MER, base emite | médio | (g) 12 px com alpha intermediário |
| atirador_quartzo_glow | sem texture_set | mapa G 163 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | (g) 237 px com alpha intermediário |
| brisante_glow | sem texture_set | mapa G 150 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | (g) 302 px com alpha intermediário |
| bruxa_candeia_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| bruxa_taboa_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| bruxa_zulmira_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| capitao_bandido_glow | sem texture_set | mapa G 160 em 100% | A: passe sem MER, base emite | forte | - |
| carcereiro_corrente_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| carcereiro_diretor_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| carcereiro_escudo_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| cleriga_corrompida_glow | sem texture_set | mapa G 160 em 100% | A: passe sem MER, base emite | amostra: forte | - |
| cultista_iniciado_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| desbotado_lamina_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| desbotado_lanceiro_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| desbotado_pranteadora_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| devorador_selva_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| escavador_automato_glow | sem texture_set | mapa G 209 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | (g) 130 px com alpha intermediário |
| espectro_vento_glow | sem texture_set | mapa G 134 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | (g) 184 px com alpha intermediário |
| experimento_glow | sem texture_set | mapa G 160 em 100% | A: passe sem MER, base emite | amostra: medio | (b) 232 px pretos |
| fam_gralha_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| fam_lobo_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| fam_lume_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| fam_vigia_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| fanatico_adaga_glow | sem texture_set | mapa G 160 em 100% | A: passe sem MER, base emite | forte | - |
| golem_lua_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | médio | - |
| gralha_tempestade_glow | sem texture_set | mapa G 90 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | (g) 18 px com alpha intermediário |
| guardia_favo_glow | sem texture_set | mapa G 168 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | (g) 52 px com alpha intermediário |
| guardiao_gelo_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | amostra: forte | - |
| guardiao_ruinas_glow | sem texture_set | mapa G 144 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | (g) 67 px com alpha intermediário |
| harpia_penhasco_glow | sem texture_set | mapa G 165 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | (g) 4 px com alpha intermediário |
| irma_hag_brejo_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| irma_hag_glow | sem texture_set | mapa G 160 em 100% | A: passe sem MER, base emite | forte | - |
| irma_majestosa_glow | sem texture_set | mapa G 160 em 100% | A: passe sem MER, base emite | forte | - |
| irma_triste_glow | sem texture_set | mapa G 160 em 100% | A: passe sem MER, base emite | forte | - |
| livro_faminto_glow | sem texture_set | mapa G 140 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | - |
| luvas/luvas_pistao_glow | sem texture_set | mapa G 230 em 100% | A: passe sem MER, base emite | médio | - |
| mago_andarilho_glow | sem texture_set | mapa G 160 em 100% | A: passe sem MER, base emite | forte | - |
| mago_brasa_glow | sem texture_set | mapa G 160 em 100% | A: passe sem MER, base emite | forte | - |
| mago_geada_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | médio | - |
| matriarca_ninho_glow | sem texture_set | mapa G 80 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | (g) 708 px com alpha intermediário |
| npc/feerico_r0_glow | sem texture_set | mapa G 137 em 100% | A: passe sem MER, base emite | forte | - |
| npc/feerico_r1_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/feerico_r2_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/feerico_r3_glow | sem texture_set | mapa G 255 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | - |
| npc/feerico_r4_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/feerico_r5_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/forjado_r0_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/forjado_r1_glow | sem texture_set | mapa G 232 em 100% | A: passe sem MER, base emite | amostra: medio | - |
| npc/forjado_r2_glow | sem texture_set | mapa G 253 em 100% | A: passe sem MER, base emite | forte | - |
| npc/forjado_r3_glow | sem texture_set | mapa G 253 em 100% | A: passe sem MER, base emite | forte | - |
| npc/forjado_r4_glow | sem texture_set | mapa G 253 em 100% | A: passe sem MER, base emite | médio | - |
| npc/forjado_r5_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/herdeiro_r0_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/herdeiro_r1_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/herdeiro_r2_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/herdeiro_r3_glow | sem texture_set | mapa G 255 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | - |
| npc/herdeiro_r4_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/herdeiro_r5_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/mudapele_r0_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/mudapele_r1_glow | sem texture_set | mapa G 255 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| npc/mudapele_r2_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/mudapele_r3_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/mudapele_r4_glow | sem texture_set | mapa G 255 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| npc/mudapele_r5_glow | sem texture_set | mapa G 255 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| npc/shadar_r0_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/shadar_r1_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/shadar_r2_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/shadar_r3_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/shadar_r4_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/shadar_r5_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/ventano_r0_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/ventano_r1_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/ventano_r2_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/ventano_r3_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/ventano_r4_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| npc/ventano_r5_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| nuvem_estimacao_furiosa_glow | sem texture_set | mapa G 230 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | - |
| nuvem_estimacao_glow | sem texture_set | mapa G 230 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | - |
| oco_colosso_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| oco_rastejante_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| oco_sentinela_glow | sem texture_set | mapa G 255 em 100% | A: passe sem MER, base emite | forte | - |
| quebra_jura_arqueiro_glow | sem texture_set | mapa G 255 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| quebra_jura_enredadeira_glow | sem texture_set | mapa G 255 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| quebra_jura_trapaceiro_glow | sem texture_set | mapa G 255 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| rainha_mel_cristal_glow | sem texture_set | mapa G 193 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | (g) 294 px com alpha intermediário |
| rei_sitiado_glow | sem texture_set | mapa G 160 em 100% | A: passe sem MER, base emite | forte | - |
| reitor_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | forte | (g) 208 px com alpha intermediário |
| reitor_glow_v1 | sem texture_set | mapa G 6 em 4%; metal uniforme | A: passe sem MER, base emite | médio | (g) 5474 px com alpha intermediário |
| reitor_glow_v2 | sem texture_set | mapa G 6 em 4%; metal uniforme | A: passe sem MER, base emite | médio | (g) 5474 px com alpha intermediário |
| reitor_glow_v3 | sem texture_set | mapa G 6 em 4%; metal uniforme | A: passe sem MER, base emite | médio | (g) 5474 px com alpha intermediário |
| reitor_glow_v4 | sem texture_set | mapa G 6 em 4%; metal uniforme | A: passe sem MER, base emite | médio | (g) 5474 px com alpha intermediário |
| reitor_glow_v5 | sem texture_set | mapa G 6 em 4%; metal uniforme | A: passe sem MER, base emite | médio | (g) 5474 px com alpha intermediário |
| reitor_glow_v6 | sem texture_set | mapa G 6 em 4%; metal uniforme | A: passe sem MER, base emite | médio | (g) 5474 px com alpha intermediário |
| reitor_glow_v7 | sem texture_set | mapa G 6 em 4%; metal uniforme | A: passe sem MER, base emite | médio | (g) 5474 px com alpha intermediário |
| reitor_glow_v8 | sem texture_set | mapa G 6 em 4%; metal uniforme | A: passe sem MER, base emite | médio | (g) 5474 px com alpha intermediário |
| sapo_brejo_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | médio | - |
| selo_ritual_glow | sem texture_set | mapa G 160 em 100% | A: passe sem MER, base emite | forte | - |
| sem_volta_chifrudo_glow | sem texture_set | mapa G 255 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| sem_volta_espreitador_glow | sem texture_set | mapa G 255 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| sem_volta_fera_glow | sem texture_set | mapa G 255 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| sentinela_glow | sem texture_set | mapa G 143 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | (g) 51 px com alpha intermediário |
| sentinela_marmore_glow | sem texture_set | mapa G 142 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | (g) 136 px com alpha intermediário |
| servo_ossos_glow | sem texture_set | mapa G 160 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| urso_musgo_glow | sem texture_set | mapa G 255 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| vagoneta_devoradora_glow | sem texture_set | mapa G 156 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | (g) 346 px com alpha intermediário |
| verme_dunas_glow | sem texture_set | mapa G 255 em 100%; metal uniforme | A: passe sem MER, base emite | forte | - |
| zangao_celestial_glow | sem texture_set | mapa G 97 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | (g) 162 px com alpha intermediário |
| zefira_glow | sem texture_set | mapa G 220 em 100%; metal e rugosidade uniforme | A: passe sem MER, base emite | forte | (g) 108 px com alpha intermediário |
| armaduras/astronomo_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/astronomo_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/bruxa_pantano_2_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/bruxa_pantano_2_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/bruxa_pantano_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/bruxa_pantano_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/catedral_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/catedral_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/colosso_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/colosso_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/coracao_bosque_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/coracao_bosque_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/dragao_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/dragao_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/inverno_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/netherite_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/netherite_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/opera_tempestade_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/opera_tempestade_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/pistoleiro_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/rainha_lua_cristal_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/rainha_lua_cristal_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/rainha_lua_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/rainha_lua_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/rainha_lua_sangue_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/rainha_lua_sangue_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/sol_morto_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | amostra: medio | - |
| armaduras/sol_morto_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | amostra: medio | - |
| armaduras/vidraca_2_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/vidraca_2_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/vidraca_f_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/vidraca_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armaduras/viuva_lua_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armas/cajado_aprendiz_fx | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armas/cajado_erudito_fx | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | amostra: medio | - |
| armas/cajado_familiares_fx | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armas/cajado_gesto | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armas/cajado_ossos_fx | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armas/cajado_tormenta_fx | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armas/cajado_ventania_fx | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armas/selo_aurora_fx | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armas/selo_eclipse_fx | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | (b) 625 px pretos |
| armas/selo_sagrado_fx | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armas/varinha_aprendiz_fx | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armas/varinha_bruxa_fx | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armas/varinha_estrelas_fx | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armas/varinha_lua_fx | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| armas/varinha_rastro | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| artefatos/arcano_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| artefatos/fogo_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| artefatos/gelo_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| artefatos/raio_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| artefatos/sombra_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| aureolas/catedral | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| aureolas/catedral_f | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| aureolas/sol_morto | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| aureolas/sol_morto_f | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| aureolas/vidraca_2 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| aureolas/vidraca_2_f | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/asas_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/aura_agua | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/aura_arcano | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/aura_fogo | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/aura_gelo | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/aura_raio | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/aura_sagrado | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/aura_sombra | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/aura_sorte | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/aura_veneno | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/aura_vento | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/bencao_amparo | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/bencao_forca | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/bencao_vigilia | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/conj_adivinhacao | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/conj_agua | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/conj_bencao | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/conj_fogo | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/conj_gelo | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/conj_ilusao | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/conj_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/conj_maldicao | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/conj_necromancia | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/conj_raio | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/conj_realidade | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/conj_sombra | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/conj_tempo | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/conj_transmutacao | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/conj_vida | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| camadas/lampejo_amparo | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/lampejo_forca | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/lampejo_vigilia | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/voo_circulo | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/voo_fita | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| camadas/voo_veu | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz0_0 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz0_1 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz0_2 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz0_3 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz0_4 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz1_0 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz1_1 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz1_2 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz1_3 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz1_4 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz2_0 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz2_1 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz2_2 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz2_3 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz2_4 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz3_0 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz3_1 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz3_2 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz3_3 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz3_4 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz4_0 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz4_1 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz4_2 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz4_3 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/forjado_luz4_4 | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/mudapele_olho0_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/mudapele_olho1_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/mudapele_olho2_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/mudapele_olho3_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/mudapele_olho4_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/shadar_olho0_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/shadar_olho1_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/shadar_olho2_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/shadar_olho3_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| corpo/shadar_olho4_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| formas/canhao_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| formas/desmontado_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| formas/fera_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| formas/fortaleza_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| formas/mae_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| formas/martelo_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| formas/miuda_glow | uniforme G 255 | sem texture_set | C: no máximo e uniforme (pode ofuscar) | forte | - |
| lua/lua_0_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| lua/lua_1_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| lua/lua_2_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| lua/lua_3_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| lua/lua_4_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| lua/lua_5_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| lua/rainha_r | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| lua/rainha_r_atras | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| lua/rainha_s | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| lua/rainha_s_atras | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| vassouras/vassoura_bruxa_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| vassouras/vassoura_lua_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vassouras/vassoura_vento_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | forte | - |
| vfx/art_arcano_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/art_fogo_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/art_gelo_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/art_raio_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/art_sombra_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/broca (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/broca_aco (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/broca_mar (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/broca_sangue (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/broca_trevas (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/brota (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/caco (13 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cap_areia (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cap_corte (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cap_estocada (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cap_poeira (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/chuva (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/cle_cai (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cle_corrente (5 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cle_espinhos (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cle_lanca (5 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cle_onda (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/cle_pilar (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/cle_varre (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cle_veu (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/corte (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_aco (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_brasa (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_ceu (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_coroa (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_espectro (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_espelho (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_flor (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_gelo (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_lua (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_mar (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_noite (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_ouro (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_raio (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_runa (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_sangue (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_trevas (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/corte_veneno (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cranio (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cristal (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cur_corvo (2 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cur_fantasma (14 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cur_fio_corvo (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cur_impacto (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cur_machado_cobre | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cur_machado_corvo | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cur_machado_diamante | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cur_machado_ferro | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cur_machado_madeira | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cur_machado_netherite | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cur_machado_ouro | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cur_machado_pedra | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cur_marca (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cur_xis (19 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/cutelo (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/dev_chicote (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/dev_cipo (5 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/dev_mordida (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/dev_onda (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/dev_racha (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/dev_raiz (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/disco (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_aura_agua (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_aura_arcano (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_aura_fogo (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_aura_gelo (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_aura_raio (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_aura_sagrado (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_aura_sombra (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_aura_sorte (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_aura_veneno (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_aura_vento (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_auram_agua (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_auram_arcano (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_auram_fogo (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_auram_gelo (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_auram_raio (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_auram_sagrado (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_auram_sombra (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_auram_sorte (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_auram_veneno (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_auram_vento (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/enc_brilho (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_corte_agua (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_corte_arcano (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_corte_fogo (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_corte_gelo (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_corte_raio (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_corte_sagrado (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_corte_sombra (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_corte_sorte (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_corte_veneno (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_corte_vento (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hit_agua (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hit_arcano (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hit_fogo (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hit_gelo (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hit_raio (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hit_sagrado (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hit_sombra (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hit_sorte (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hit_veneno (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hit_vento (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hitm_agua (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hitm_arcano (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hitm_fogo (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hitm_gelo (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hitm_raio (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hitm_sagrado (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hitm_sombra (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hitm_sorte (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hitm_veneno (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_hitm_vento (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_morte (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/enc_patas (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/espinhos (14 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/estandarte (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/estrela (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/estrela_sangue (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/explosao (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/fee_petalas (14 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fee_promessa (13 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fee_roda (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/feixe (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fenda (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fenda_terra (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fio_aco (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fio_brasa (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fio_ceu (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fio_coroa (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fio_espectro (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fio_espelho (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fio_gelo (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fio_mar (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fio_noite (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fio_ouro (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fio_runa (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fio_sangue (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/fio_vento (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/for_jato (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/for_onda (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/funil (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/funil_aco (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/funil_mar (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/gua_bloco (5 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/gua_cristal (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/gua_onda (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/gua_racha (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/gua_sopro (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/gua_varre (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/her_armadilha (4 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/her_estandarte (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/her_onda (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/jato (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/jato_gelo (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/lamina_lua (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/lamina_noite (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/lamina_sangue (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/lapide (14 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/lua_cheia (13 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/luv_argola (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/luv_argola_vapor (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/luv_ascende (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/luv_couraca (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/luv_crista (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/luv_engrenagem (13 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/luv_impacto (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/luv_impacto_vapor (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/luv_jato_vapor (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/luv_vapor (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/martelo (13 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_acorde (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_alerta (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_alma (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_alma_entra (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_amparo (16 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_arco_lua (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_asas (27 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_aura_desfaz (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_aura_solta_adivinhacao (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_aura_solta_agua (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_aura_solta_bencao (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_aura_solta_fogo (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_aura_solta_gelo (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_aura_solta_ilusao (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_aura_solta_luz (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_aura_solta_maldicao (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_aura_solta_necromancia (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_aura_solta_raio (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_aura_solta_realidade (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_aura_solta_sombra (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_aura_solta_tempo (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_aura_solta_transmutacao (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_aura_solta_vida (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_aurora (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_aurora_fim (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_aurora_nasce (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_barr_1 (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_barr_2 (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_barr_3 (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_barr_estoura (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_barr_golpe (4 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_bigorna (15 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_bolha (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_bolha_estoura (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_bosque (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_brasa (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_broto (15 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_canto_anjo (24 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_canto_graca (14 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_canto_pena (13 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_choque (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_chuva (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_clarao (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_corda (4 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_corrente (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_cova (17 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_cova_racha (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_cristais (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_cura (14 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_dreno (4 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_eco (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_egide (14 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_erupcao (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_espelho (23 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_espinho_lua (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_estala (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_estilhaca (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_estouro_mana (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_estrela_lua (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_farol (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_farol_fim (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_farol_nasce (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_fatuo (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_fatuo_estoura (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_feixe_lua (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_feixe_raio (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_feixe_raio_fim (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_feixe_raio_ini (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_fio_vida (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_floracao (15 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_forca (15 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_forja_fogo (15 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_forja_gelo (15 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_forja_tempestade (15 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_garra (17 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_garra_racha (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_gelo_prende (4 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_grilhao (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_halo (15 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_hino_canta (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_hino_coro (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_hino_fim (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_hino_sobe (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_jato_agua (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_jato_bate (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_jato_gelo (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_jato_gelo_fim (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_jato_gelo_ini (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_juizo (4 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_julgamento (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_jura_1 (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_jura_2 (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_jura_3 (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_jura_estoura (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_jura_golpe (4 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_labareda (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_lamento (16 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_lamento_onda (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_lamento_quebra (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_lanca (4 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_lanca_estoura (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_lanca_gelo (4 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_lanca_raio (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_leitura (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_lente (17 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_maldito (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_manto (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_manto_fim (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_mao (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_marca (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_mare (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_mare_fim (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_mare_ini (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_meteoro (4 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_miragem (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_muralha (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_nova (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | amostra: fraco | - |
| vfx/mg_nuvem_raio (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_olho (35 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_olho_fecha (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_onda_tambor (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_orbe (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_osso_quebra (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_ossos (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_pauta (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_pavor (17 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_pedra_quebra (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_pedrinhas (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_penas (19 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_placa (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_placa_quebra (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_placas (16 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_pluma (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_poco (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_portal (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_praga_elo (4 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_praga_peso (4 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_praga_silencio (4 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_pressa (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_punho (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_queda_lua (15 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_raio_liga (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | amostra: medio | - |
| vfx/mg_raiz (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_raiz_brota (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_raiz_seca (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_rajada (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_rajada_fim (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_rajada_ini (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_ramada (14 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_rebobina (15 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_reflexo (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_relogio (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_relogio_fim (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_revela (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_rompe (13 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_selo (17 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_selo_marca | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sent_cai (13 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sent_marca (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sent_voa (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sinal_adivinhacao (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sinal_agua (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sinal_bencao (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sinal_fogo (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sinal_gelo (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sinal_ilusao (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sinal_luz (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sinal_maldicao (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sinal_necromancia (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sinal_raio (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sinal_realidade (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sinal_sombra (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sinal_tempo (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sinal_transmutacao (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sinal_vida (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sino (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_solta_adivinhacao (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_solta_agua (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_solta_bencao (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_solta_fogo (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_solta_gelo (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_solta_ilusao (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_solta_luz (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_solta_maldicao (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_solta_necromancia (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_solta_raio (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_solta_realidade (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_solta_sombra (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_solta_tempo (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_solta_transmutacao (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_solta_vida (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_sudario (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sudario_cego (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_sudario_fim (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_suspiro (13 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_susto (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_troca (16 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_vapor (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_veu (14 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_veu_fim (14 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/mg_vidro (13 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_voo_anel (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_voo_po (13 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_voo_rastro (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/mg_voo_salto (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/moinho (13 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/muralha (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/nev_cortina (32 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/onda (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/onda_aco (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/onda_brasa (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/onda_ceu (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/onda_coroa (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/onda_espectro (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/onda_gelo (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/onda_lua (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/onda_mar (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/onda_noite (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/onda_ouro (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/onda_raio (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/onda_runa (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/onda_sangue (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/onda_terra (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/onda_trevas (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/onda_veneno (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/passaro (2 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/petalas (14 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/picos (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/picos_terra (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/pilar_ceu (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/pilar_coroa (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/pilar_espectro (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/pilar_mar (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/pilar_ouro (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/pilar_runa (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/pilar_sangue (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/pilar_trevas (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/punhal (9 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/punho_cai (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/punho_sobe (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/raios (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/relampago (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/risco_aco (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/risco_espelho (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/risco_flor (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/risco_noite (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/risco_sangue (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/rosa (13 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/sha_costura (8 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/sha_onda (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/sha_vulto (6 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/sino (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/sol (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/sol_negro (15 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | (b) 88 px pretos |
| vfx/tentaculo (15 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/tiro_art_arcano_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/tiro_art_fogo_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/tiro_art_gelo_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/tiro_art_raio_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/tiro_art_sombra_luz | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/tiro_bala (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/tiro_estilha (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/tiro_estrela (5 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/tiro_raio (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/tiro_virote (7 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/vaga (12 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/ven_coluna (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | médio | - |
| vfx/ven_muralha (11 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
| vfx/ven_onda (10 quadros) | uniforme G 255 | - | C: no máximo e uniforme (pode ofuscar) | fraco | - |
