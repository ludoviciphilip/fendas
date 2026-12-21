# Fendas 0.12 — "Arquipélago Vivo" — Bíblia de Mundo

> Documento de concept/world design para a versão 0.12 (ver `docs/ROADMAP.md`, seção "0.12 — Arquipélago Vivo").
> Parte do que já existe: `addon/src/realm/arquipelago.ts` (Santuário, pads, covis, resgate, reskin),
> `addon/src/realm/islands_v2.ts` (Ninho Partido, Mina Flutuante, Ilha das Colmeias, Trono/Zéfira),
> `addon/scripts/gen_blocks.py` (blocos celestes já pintados: `fendas:sky_marble[_bricks|_pillar]`,
> `fendas:cloudstone[_bricks]`, `fendas:rune_copper_bricks`, `fendas:gold_trim`, `fendas:storm_crystal`,
> `fendas:celestial_turf`, `fendas:cloud_block`, `fendas:starflower`, `fendas:feather_grass`),
> `addon/src/oficios/oficios.ts` (lenhador/minerador/agricultor/caçador) e `docs/concept/bestiario_arquipelago.md`
> (12 criaturas: Gralha-Tempestade, Harpia do Penhasco, Matriarca do Ninho, Sentinela de Mármore, Atirador de
> Quartzo, Escavador Autômato, Vagoneta Devoradora, Zangão Celestial, Guardiã do Favo, Rainha de Mel-Cristal,
> Brisante, Espectro-do-Vento). **Este documento é só concept/world design — nenhuma mudança de código.**

## Índice
1. [Estrutura do mundo](#1-estrutura-do-mundo)
2. [As 6 regiões](#2-as-6-regiões)
3. [Dungeons por região](#3-dungeons-por-região)
4. [Chefes de região e o lugar de Zéfira](#4-chefes-de-região-e-o-lugar-de-zéfira)
5. [Travessia](#5-travessia)
6. [Progressão](#6-progressão)
7. [Plano de implementação (marcos jogáveis)](#7-plano-de-implementação-marcos-jogáveis)
8. [Prompts do Google Flow](#8-prompts-do-google-flow) → `docs/concept/flow_prompts_arquipelago_vivo.json`

---

## 1. Estrutura do mundo

### 1.1 Princípio: anéis ao redor do Santuário, não um grid

O Santuário dos Ventos (`SANT`, `{x:0,y:100,z:0}`) continua fixo, pequeno e **sempre seguro** — nunca gera mob,
nunca regenera, é o ponto de origem de toda distância. Todo o resto do Arquipélago é organizado em **anéis
concêntricos de distância XZ** a partir do Santuário, e dentro de cada anel as regiões se distribuem por
**setor angular** (fatias de torta), do mesmo jeito que hoje `NINHO`/`MINA`/`COLMEIAS` já ocupam ângulos
diferentes ao redor do centro — só que agora cada setor é uma região inteira, não uma ilha só.

| Anel | Raio XZ (do Santuário) | Densidade de ilha | O que mora lá |
|---|---|---|---|
| Anel 0 — Santuário | 0–40 | N/A | Hub seguro, pads descobertos, Oráculo/Mercador/Quadro |
| Anel 1 — Litoral do Céu | 40–220 | alta (ilhas grandes, 60–110 de raio, poucos vãos) | Campos de Pena, Bosque de Nuvem — regiões de entrada, Era I–II |
| Anel 2 — Interior | 220–460 | média (ilhas médias + cadeias de ilhotas, pontes naturais) | Colmeias de Âmbar, Ruínas de Mármore — Era II, dungeons de templo/colmeia |
| Anel 3 — Extremos | 460–800+ | baixa (ilhas raras e grandes, muito vazio entre elas, viagem por vento obrigatória) | Picos de Tempestade — Era III, pré-chefe de região |
| Anel ∞ — Franja | 800+, gerado sob demanda, sem limite fixo | decrescente | ilhotas decorativas, Nomeados raros, "fim do mundo visível" sempre empurrado pra frente — é isto que faz o Arquipélago "infinito" como o Aether |
| Camada vertical — Mar de Nuvens | mesmo XZ de qualquer anel, mas **abaixo** de y≈70 | ilhas afundadas, raras, minério denso | região própria (ver §2.6), acessível por poços/cachoeiras-para-baixo em vez de distância XZ |
| Camada vertical — Trono/Zéfira | fixo, y≈176 (já existe) | 1 ilha | continua a arena do chefe final do Reino I, agora no topo físico do mundo, acima de tudo |

A regra geral: **distância do Santuário = dificuldade**, e dentro de cada anel a **altura Y** também separa
conteúdo — ilhas "baixas" do anel (y 90–110) são mais fáceis/calmas, ilhas "altas" do mesmo anel (y 140–170)
são mais hostis e ventosas. Os Picos de Tempestade são a única região que define sua identidade pela altura
(sempre y > 150) em vez da distância; o Mar de Nuvens é o oposto: definido por estar sempre abaixo de y≈70,
não importa a distância XZ — "desce" em vez de "se afasta".

### 1.2 Como o mundo é gerado (sem gerador de bioma nativo)

Bedrock estável não permite gerador de terreno/bioma customizado — então, como hoje, tudo é **script-driven
por job** (`system.runJob` + `tickingAreaManager`, ver `arquipelago.ts`). O "Motor de Reino" citado no roadmap
generaliza o que já existe:

1. **Região** = uma função determinística `(seed, anel, ângulo) → lista de Island` — cada região tem sua
   própria tabela de blocos/mobs/árvores, igual a como `NINHO`/`MINA`/`COLMEIAS` hoje têm `mobs`/`trees`/`ores`
   em `islands_v2.ts`. A região não é "um bioma", é **uma ilha-mãe temática que vai gerando ilhas-filhas da
   mesma família** conforme jogadores se aproximam da borda do que já foi gerado (mesma técnica de
   `withArea`/`awaitJob`, só que disparada por exploração em vez de no boot).
2. **Registro do que já foi gerado**: cada célula de região (setor angular × anel) grava em `worldGetSet` se já
   foi construída, igual a `worldGet("arq_gen", GEN_VERSION)` hoje — assim o "infinito" é, na prática,
   **determinístico e persistente**: a mesma coordenada sempre gera a mesma ilha, e cada trecho só é construído
   de verdade na primeira vez que alguém chega perto.
3. **Gatilho de geração**: um gancho de movimento (parecido com `startRealm`'s `system.runInterval`) checa se
   algum jogador está a menos de ~1.5× raio-de-ilha de uma célula ainda não gerada no anel em que está, e
   dispara a geração daquela célula sob uma ticking area própria — nunca gera o anel inteiro de uma vez.
4. **Verticalidade física**: toda região "alta" (Picos) desloca o centro de geração para y 150–190; toda região
   "baixa" (Mar de Nuvens) para y 40–75; regiões de Anel 1–2 ficam na faixa y 95–140 de hoje. Como o céu/neblina
   do Vibrant Visuals é só por bioma real e a dimensão inteira tem um único bioma, a sensação de "estar mais
   alto/mais fundo" é 100% feita por **partículas ambiente + névoa de blocos + som**, não por clima nativo (ver
   cada região em §2).

### 1.3 Densidade de marcos (landmarks)

Para não virar "ilha genérica atrás de ilha genérica" (o erro que a 0.10 já corrigiu dentro de uma única ilha,
dando tema/relevo/segredos a cada uma — ver `ROADMAP.md` 0.10 item 3), a régua por região é:

- **1 marco principal por ~3 ilhas** de recurso: uma estrutura visível de longe (torre, colmeia gigante, arco
  partido, naufrágio) que serve de referência de navegação a pé/voando, igual a como a Ilha do Trono já é
  visível de longe hoje.
- **1 dungeon por região em cada anel que ela ocupa** (ver §3) — nunca mais de uma dungeon por ilha-mãe.
- **1 chefe de região por região** (ver §4), sempre na maior/mais alta ilha daquela região.
- Ilhas "decor" (como as `d1`–`d8` de hoje) continuam existindo entre regiões, sem mob forte, só para dar
  pontos de pouso/vista durante o voo — a proporção alvo é ~1 ilha decor para cada 2 ilhas de conteúdo.

---

## 2. As 6 regiões

Convenção de cada região: **mood** → **forma de ilha** → **paleta de blocos** (existentes + vanilla + **NOVOS**,
estes com descrição pixel-a-pixel pro artista) → **plantas/árvores** → **partículas/som ambiente** → **elenco
de criaturas** (bestiário existente + 1–2 novas) → **recursos** → **pontos de interesse**.

### 2.1 Campos de Pena (Anel 1, y 95–120 — entrada, Era I)

- **Mood:** manhã eterna, pradaria nos céus — a região "tutorial" do Reino, calma e luminosa, continuação
  natural do Ninho Partido (penhascos/ninhos já existentes ficam na borda desta região, não são substituídos).
- **Forma de ilha:** pratos largos e baixos (relação raio:profundidade ~3:1), bordas em rampa suave (sem
  penhasco abrupto) cobertas de grama alta — pensadas para pouso fácil e correr livre, reforçando "aqui você
  aprende a voar".
- **Paleta de blocos:**
  - Existente: `fendas:celestial_turf` (topo), `fendas:cloudstone`/`cloudstone_bricks` (corpo/ruínas baixas).
  - Vanilla: `minecraft:grass_path` (trilhas), `minecraft:hay_block` (fardos decorativos), `minecraft:oak_fence`.
  - **NOVO — `fendas:featherbloom_turf`** (grama-de-pena, variante florida do turf): base igual ao
    `celestial_turf` atual (verde-pastel `#CFE8B0`/`#9FC27A`), mas com 15–20% dos pixels do topo substituídos
    por tufos de 2×2 px numa das 3 cores de `starflower` (branco, dourado-pálido, azul-claro) — "o próprio chão
    floresceu". Lado igual ao `cloudstone` atual.
  - **NOVO — `fendas:pena_block`** (bloco decorativo de penas empilhadas, para ninhos e cercas): textura em
    camadas horizontais de 3px alternando `#ECF3FA` (SKY_WHITE) e `#C6CDD6` (GULL_GREY), com 1 pena solta de
    contorno (silhueta de pena, não quadrado) destacando de cada camada a cada 4 blocos — pensado pro artista
    desenhar como "pilha de penas", textura só, 16×16.
- **Plantas/árvores (custom):** **Árvore-de-Pena** (feature nova: tronco fino em `cloudstone`, copa feita de
  blocos `pena_block` em leque assimétrico, 1 galho mais longo que os outros 3 — mesma regra de "quebra de
  silhueta" do `README.md` de concept 0.11); touceiras de `feather_grass`/`starflower` já existentes, mais
  densas que em qualquer outra região (esta é a região "jardim").
- **Partículas/sons ambiente:** penas brancas caindo devagar (reuso do efeito `fendas:feathers` já usado nos
  pads), som de vento fraco contínuo + canto de pássaro distante a cada 20–40s (novo som curto, 1–2 notas).
- **Elenco:** Gralha-Tempestade, Harpia do Penhasco (ambas do Ninho Partido — a região absorve o Ninho como
  sua ilha-marco principal), Brisante roaming. **Novas:** *Carneiro-de-Nuvem* (comum, passivo/defensivo — base
  `minecraft:sheep`, lã feita de cubos de `cloud_block`, foge em grupo, dropa Lã-de-Nuvem usada em crafts leves
  e é a "fauna pacífica" que faltava no roster — todo elenco atual é hostil); *Pastor de Ventos* (elite humanoide
  leve, ex-Ventano guardião de rebanho, cajado comprido que empurra com rajadas em vez de cortar — introduz
  "dano de empurrão defensivo" como identidade única da região mais fácil).
- **Recursos:** Pena Celeste (já existe, dropada pelas aves), **Prata-de-Vento** (minério novo, ver §2.7),
  Lã-de-Nuvem (dropada pelo Carneiro-de-Nuvem).
- **Pontos de interesse:** Ninho Partido (já existe, vira sub-área marco da região), campo de fardos de
  Lã-de-Nuvem com um Pastor de Ventos guardando, mirante natural (a ilha mais alta do anel 1, sem mob, só vista
  360° — recompensa de exploração pura).

### 2.2 Bosque de Nuvem (Anel 1, y 100–130 — entrada, Era I–II)

- **Mood:** floresta suspensa, penumbra verde-azulada sob copas densas — contraponto sombrio aos Campos de
  Pena no mesmo anel (mesma dificuldade, humor oposto).
- **Forma de ilha:** pilares estreitos e altos (relação raio:profundidade invertida, ~1:2) cobertos de árvores
  até a borda, pontes de galho natural ligando pilares vizinhos — a primeira região onde "cair" é um risco real
  de navegação, ensinando o jogador a respeitar o vazio antes dos Picos.
- **Paleta de blocos:**
  - Existente: `fendas:cloudstone`/`cloudstone_bricks` (corpo), `fendas:storm_crystal` (cravado nas raízes).
  - Vanilla: `minecraft:moss_block`, `minecraft:azalea_leaves`, `minecraft:hanging_roots`, `minecraft:vine`.
  - **NOVO — `fendas:mistwood_log`/`fendas:mistwood_leaves`**: madeira própria da região. Tronco: base cinza-azulada
    `#5C6B78` com veios verticais mais escuros `#3E4A54` (padrão de `pillar_tex`, já usado em `gen_blocks.py`,
    reaproveitando a função existente com essa paleta nova). Folhas: base verde-acinzentada translúcida `#7E9B8C`
    (alpha ~230) com 10% dos pixels em `#C77FE8` (cristal violeta, já usado nas Colmeias) para dar "folha que
    brilha fraco à noite" sem introduzir cor nova ao kit.
  - **NOVO — `fendas:mistwood_planks`**: derivado de `mistwood_log`, tábuas horizontais no tom base `#7E9B8C`
    desaturado, para pontes/estruturas da região (reaproveita padrão de prancha vanilla, só paleta nova).
- **Plantas/árvores (custom):** Árvore-de-Névoa (feature: `mistwood_log` + `mistwood_leaves` em copa alta e
  estreita, uma única "clareira" de folhas faltando de um lado — quebra de silhueta, canópia nunca perfeitamente
  redonda); cogumelos-de-névoa rasteiros (pequeno bloco plantável novo, 2 variantes de cor emprestando a paleta
  de `storm_crystal`).
- **Partículas/sons ambiente:** névoa baixa rente ao chão (partícula de neblina lenta, alpha baixo, cor
  `STORM_BLUE` bem diluída), pingos de orvalho caindo das folhas, grilos/som de floresta abafado (mais "oco" que
  o Overworld, reforçando "isso é um sonho de floresta, não uma floresta").
- **Elenco:** Espectro-do-Vento (já roaming, mas mais comum aqui que em qualquer outra região — a névoa é o
  habitat natural dele), Brisante roaming. **Novas:** *Coruja-de-Névoa* (comum, voadora furtiva — fica invisível
  parcial dentro da névoa até atacar, ataque de grito que aplica Cegueira curta); *Raiz-Ancestral* (elite
  estacionário — árvore animada, imóvel até o jogador chegar perto, golpe de raiz em área, só vulnerável quando
  "acorda" — ritmo de combate totalmente diferente do resto do roster, que é sempre móvel).
- **Recursos:** madeira Névoa-Bruma (as toras `mistwood_log`, uso em ofícios de carpintaria celeste), **Âmbar
  Vivo** parcial aqui (vide de cogumelo-de-névoa raro), Cristal de Brisa (já existe, dropado pelo Espectro).
- **Pontos de interesse:** clareira com um círculo de Raízes-Ancestrais adormecidas (mini-arena opcional),
  ponte de galho caída ligando ao Anel 2 (primeira travessia "a pé arriscada" antes do jogador ter planador).

### 2.3 Colmeias de Âmbar (Anel 2, y 110–145 — Era II)

- **Mood:** calor dourado, campina aberta sobre favos gigantes — já existe como Ilha das Colmeias; esta região
  **expande** a ilha atual num conjunto de ilhas-irmãs da mesma família em vez de substituí-la.
- **Forma de ilha:** cúpulas arredondadas (favo visível por fora, parte da geometria do terreno, não só
  decoração) com cavernas internas de cristal — mantém a identidade "campina em cima, caverna embaixo" que a
  Ilha das Colmeias já tem hoje.
- **Paleta de blocos:**
  - Existente: `fendas:storm_crystal` (cristal violeta), `fendas:celestial_turf`, `minecraft:*honey*`/`*beehive*`
    já citados no `arquipelago.ts` (`minecraft:oak_tree_with_beehive_feature`).
  - **NOVO — `fendas:amber_comb`** (favo de âmbar, bloco estrutural das cúpulas): hexágonos de 8px em `#E8A23C`
    (âmbar-mel) com borda 1px mais escura `#8C5A1E`, reaproveitando o padrão de `brick_tex` com período 8 e cor
    trocada — é literalmente "tijolo de favo" em vez de mármore.
  - **NOVO — `fendas:amber_comb_glow`**: igual ao anterior, mas 1 em cada 6 hexágonos tem o centro emissivo
    violeta `#C77FE8` (mesmo emissivo das Colmeias) — usado em paredes de dungeon pra guiar o jogador pela
    trilha certa (hexágonos acesos = caminho principal).
- **Plantas/árvores:** árvores de mel já citadas (`oak_tree_with_beehive_feature`), **NOVO** arbusto
  Flor-de-Âmbar (pequeno plantável, 3 pétalas em leque assimétrico na paleta âmbar/violeta, dropa pólen usado em
  poções/comida).
- **Partículas/sons ambiente:** poeira dourada flutuando (partícula lenta, cor GOLD), zumbido grave contínuo de
  fundo (textura sonora da colmeia viva), cheiro visual de calor (leve distorção/shimmer perto do chão em dias
  "quentes" — reaproveita padrão de partícula de calor do nether se existir, senão partícula simples translúcida).
- **Elenco:** Zangão Celestial, Guardiã do Favo (já existentes). **Novas:** *Operária-Tecelã* (comum, não-combate
  direto — foge e tece teias de mel endurecido no chão que viram armadilha de lentidão se o jogador pisar,
  ensina "ambiente hostil" em vez de "dano direto"); *Zangão-Rei* (elite raro, variante maior do Zangão com voo
  errático em espiral e investida que atravessa paredes de favo fino — ótimo candidato a `invocador`/`veloz`
  como Nomeado).
- **Recursos:** Favo de Mel (já existe), **Âmbar Vivo** (principal, ver §2.7), Cristal de Brisa.
- **Pontos de interesse:** a Ilha das Colmeias atual vira o "coração" da região (onde mora a Rainha de
  Mel-Cristal, ver §4), com 2–3 cúpulas-irmãs menores ao redor ligadas por pontes de favo.

### 2.4 Ruínas de Mármore (Anel 2, y 100–140 — Era II)

- **Mood:** civilização perdida, silêncio de museu — expande a identidade da Mina Flutuante (que vira a
  "entrada subterrânea" desta região) para a superfície: templos tombados, colunatas partidas, estátuas caídas.
- **Forma de ilha:** platôs retos com arquitetura visível na própria silhueta da ilha (colunas quebradas saindo
  da borda, não só no topo) — a única região onde a ilha "parece construída", nunca orgânica.
- **Paleta de blocos:**
  - Existente: `fendas:sky_marble`/`sky_marble_bricks`/`sky_marble_pillar`, `fendas:gold_trim`,
    `fendas:rune_copper_bricks`, `fendas:cloudstone_bricks` (base sob o mármore).
  - Vanilla: `minecraft:chiseled_stone_bricks`-like já convertido para `gold_trim` no reskin; `minecraft:cobweb`
    (ruínas abandonadas), `minecraft:crying_obsidian` (já usado no anel de retorno — aqui como "selo quebrado").
  - **NOVO — `fendas:marble_rubble`** (entulho de mármore, bloco de transição ruína↔natureza): mesma paleta do
    `sky_marble` (`#E2E6EE`/veios `#78A0D2`), mas textura irregular tipo cascalho (pixels em blocos de 2×2
    deslocados aleatoriamente, nunca um padrão de tijolo) — para bordas de ruína desabando, nunca uma transição
    reta de "prédio" para "chão".
  - **NOVO — `fendas:sky_marble_statue_base`**: bloco com entalhe de base de estátua (padrão de círculo
    concêntrico gravado em baixo-relevo, tom `MARBLE`/`MARBLE_VEIN` já definidos em `gen_blocks.py`) — usado sob
    estátuas decorativas quebradas para ancorar visualmente sem precisar de entidade.
- **Plantas/árvores:** quase nenhuma — musgo raro (`minecraft:moss_block` em manchas pequenas "a natureza
  reconquistando"), nenhuma árvore própria (reforça "lugar morto").
- **Partículas/sons ambiente:** poeira de mármore descendo em feixes de luz (partícula estática, rara), eco de
  vento em corredor (som grave e longo, diferente do vento agudo dos Campos de Pena), silêncio = a maior parte
  do tempo SEM som ambiente contínuo (contraste deliberado com as outras 5 regiões, todas "cheias de som").
- **Elenco:** Sentinela de Mármore, Atirador de Quartzo, Escavador Autômato, Vagoneta Devoradora (todos já
  existentes — a Mina vira a parte subterrânea desta região). **Novas:** *Arauto Partido* (comum humanoide de
  mármore, metade do corpo faltando — "estátua incompleta" literal, anda mancando, golpe lento mas de longo
  alcance com o próprio braço quebrado como maça); *Guardião de Pedestal* (elite estacionário, preso a um
  pedestal de verdade — não se move nunca, mas tem alcance grande e escudo frontal, obrigando o jogador a
  flanquear; ótimo ensino de "leia a arena" antes do chefe de região).
- **Recursos:** minério de ferro/cobre/ouro (já existem na Mina), **Cristal de Tempestade** parcial aqui (vide
  §2.7 — nasce em veios de mármore rachado), Pena Celeste (drop secundário dos mobs comuns).
- **Pontos de interesse:** a Mina Flutuante vira a entrada subterrânea oficial (ver dungeon em §3.4), mais 2–3
  platôs de ruína em superfície com estátuas partidas marcando lore (texto em placa/livro, sem NPC — "diário de
  pedra").

### 2.5 Picos de Tempestade (Anel 3, y 155–200+ — Era III, pré-chefe)

- **Mood:** fúria elemental, altitude extrema — a região mais hostil do Reino, raio de visão reduzido por
  tempestade constante, vento que empurra o jogador fisicamente mesmo fora de combate.
- **Forma de ilha:** agulhas verticais finas e altas (relação raio:profundidade ~1:4, as mais extremas do
  Reino), muitas vezes sem platô de pouso nenhum — o jogador É OBRIGADO a usar vento/planador aqui, nunca é
  andar tranquilo (ver §5).
- **Paleta de blocos:**
  - Existente: `fendas:storm_crystal`, `fendas:cloudstone_bricks` (núcleo rochoso das agulhas).
  - Vanilla: `minecraft:lightning_rod` (já citado na decoração do Trono), `minecraft:packed_ice`/`blue_ice`
    (gelo de altitude), `minecraft:deepslate` só nas raízes mais fundas das agulhas.
  - **NOVO — `fendas:stormpeak_rock`**: rocha escura de pico, base `#3A3F4A` quase preta com veios de relâmpago
    gravados em `CYAN_GLOW` `#78F0FF` que **piscam** via render controller emissivo (textura estática + glow
    separado, igual à convenção de glow do addon) — "a própria pedra guarda o raio".
  - **NOVO — `fendas:tempest_glass`**: bloco translúcido (tipo vidro tingido) azul-tempestade `STORM_BLUE`
    `#4A6C9E` com alpha ~200, usado em janelas da Torre de Tempestade (§3.4) e em painéis decorativos — primeira
    vez que o Arquipélago tem um bloco translúcido colorido próprio (todo o resto é opaco).
- **Plantas/árvores:** nenhuma árvore (altitude alta demais); líquens-de-raio rasteiros (pequeno plantável, cor
  `CYAN_GLOW`, emissivo fraco, cresce só em `stormpeak_rock`).
- **Partículas/sons ambiente:** relâmpagos distantes constantes (flash de luz sem dano, puramente ambiente, a
  cada 8–15s), vento forte audível sempre, névoa branca densa a certas alturas limitando visão (reforça "preciso
  confiar no som/HUD, não só na vista").
- **Elenco:** Brisante (mais denso aqui que em qualquer região — é o habitat "de origem" dele), Harpia do
  Penhasco roaming eventual (veterana que migrou pra cá). **Novas:** *Arauto do Raio* (elite voador, humanoide
  leve cavalgando um fragmento de nuvem carregada, ataque de descarga em linha que marca o chão antes de cair —
  telegrafia por marca no chão, não só por animação, pensando em visibilidade baixa de névoa); *Golem de Granizo*
  (elite terrestre pesado, só nas poucas agulhas com platô, corpo de gelo compactado que estilhaça em fragmentos
  cortantes ao bater — dano em área que aumenta conforme ele perde peso/vida, telegrafia por tamanho do corpo
  encolhendo).
- **Recursos:** **Cristal de Tempestade** (principal, ver §2.7), Prata-de-Vento (vide secundário), nenhuma
  madeira (não há árvore).
- **Pontos de interesse:** a Torre de Tempestade (dungeon, §3.4) na agulha mais alta visível de longe por todo o
  anel 2 (landmark de navegação), campo de líquens-de-raio raro num platô abrigado (ponto de colheita de risco
  alto/recompensa alta).

### 2.6 Mar de Nuvens (camada vertical profunda, y 40–75 — Era II–III, opcional/secreta)

- **Mood:** submerso invertido — "oceano" de nuvem sólida vista de baixo, luz filtrada de cima criando
  claro-escuro constante, sensação de pressão/profundidade sem ser debaixo d'água de verdade.
- **Forma de ilha:** cavernas invertidas dentro de massas de nuvem compactada — ilhas "ocas" vistas de fora como
  blocos de nuvem sólidos, com o conteúdo real entalhado por dentro (única região onde a geometria externa
  esconde a interna de propósito).
- **Acesso:** não por distância XZ, mas por **poços verticais** — cachoeiras para baixo (feature de queda de
  água/nuvem) nas bordas de ilhas de qualquer região do Anel 1–3, puxam o jogador para baixo em vez de o
  empurrarem para fora (reaproveita a física de queda já existente, com `slow_falling` aplicado automaticamente
  ao entrar no poço para não ser uma morte-surpresa).
- **Paleta de blocos:**
  - Existente: `fendas:cloud_block` (já existe como decoração solta sob ilhas — aqui vira bloco estrutural
    principal, não só decorativo).
  - **NOVO — `fendas:dense_cloud`**: variante sólida e opaca do `cloud_block` (mesmo padrão `cloud_tex` do
    gerador, mas `edge_alpha=255` e cor mais escura `#B8C4D6` em vez de branca) — "nuvem comprimida até virar
    pedra", textura de parede/chão caminhável desta região.
  - **NOVO — `fendas:nightglow_moss`**: musgo bioluminescente azul-esverdeado `#5CE8B0` emissivo fraco, única
    fonte de luz ambiente natural da região (sem sol/lua visível aqui embaixo) — cresce em manchas em
    `dense_cloud`.
- **Plantas/árvores:** nenhuma árvore; fungos-de-nuvem bioluminescentes (plantável, 2 variantes de cor emissiva
  leve, cogumelo gigante decorativo como marco de caverna).
- **Partículas/sons ambiente:** "bolhas" de ar subindo lentamente (partícula vertical lenta, translúcida),
  gotejamento abafado, silêncio quase total entre eventos (reforça isolamento/profundidade); névoa espessa que
  limita visão a poucos blocos nas áreas mais fundas.
- **Elenco:** Espectro-do-Vento (variante mais agressiva aqui — "os que caíram de verdade e nunca mais subiram").
  **Novas:** *Afogado-de-Névoa* (comum, cego mas guiado por som — ataca ao detectar passos/quebra de bloco perto,
  não por visão, ensinando o jogador a andar devagar); *Leviatã de Nuvem* (elite/mini-chefe de bolsão raro —
  criatura serpentina enorme que nada dentro da própria massa de nuvem, só expõe a cabeça para atacar, desaparece
  de novo na parede — primeira criatura do Reino que "nada" dentro do próprio terreno).
- **Recursos:** **Prata-de-Vento** em veios densos (a melhor fonte da região, ver §2.7), Cristal de Brisa raro,
  nenhuma madeira.
- **Pontos de interesse:** o Naufrágio de Nuvem (dungeon, §3.4) — destroços de uma expedição antiga afundados na
  massa de nuvem, a única estrutura feita por "gente", não pela própria região.

### 2.7 Minérios novos (resumo cross-região)

| Minério | Onde nasce (principal → secundário) | Uso |
|---|---|---|
| **Prata-de-Vento** (`fendas:prata_vento`) | Campos de Pena, Picos de Tempestade → Mar de Nuvens | leve, usado em armas rápidas e asas/planador (ver §6) |
| **Âmbar Vivo** (`fendas:ambar_vivo`) | Colmeias de Âmbar → Bosque de Nuvem (cogumelo raro) | orgânico, usado em catalisadores de cura/suporte |
| **Cristal de Tempestade** (`fendas:cristal_tempestade`) | Picos de Tempestade → Ruínas de Mármore (veio rachado) | pesado/elétrico, usado em armaduras e armas de impacto |

Bloco-minério novo sugerido para o pixel artist (3 variantes, mesmo padrão de `ore` do Bedrock: pedra-base +
pepita visível):
- `fendas:prata_vento_ore`: base igual à pedra-hospedeira da região (turf-rock `#CFE8B0` nos Campos,
  `stormpeak_rock` nos Picos) com pepitas em forma de "pena minúscula" prateada `#D7E0E8` com 1px de brilho.
- `fendas:ambar_vivo_ore`: base `amber_comb` com pepitas em gotas arredondadas `#F2B05C` levemente translúcidas,
  como mel cristalizado crescendo dentro do favo.
- `fendas:cristal_tempestade_ore`: base `stormpeak_rock`/`marble_rubble` com pepitas facetadas em `CYAN_GLOW`
  emissivo pulsante (reaproveita `crystal_tex` já existente em `gen_blocks.py`, só troca a base).

---

## 3. Dungeons por região

Convenção: **layout** → **puzzles/armadilhas** → **mini-chefe** → **loot**. Todas seguem a telegrafia padrão do
`DESIGN.md` §2.4/7.4 e podem reaproveitar a estrutura dos covis atuais (`LAIRS` em `arquipelago.ts`: ponto fixo,
spawna por aproximação, respawn por tempo) para o mini-chefe final de cada dungeon.

### 3.1 Templo Flutuante (Campos de Pena)
- **Layout:** anel externo aberto ao céu (sem teto, luz natural) descendo em espiral para uma câmara central
  fechada — a única dungeon "ao ar livre" na entrada, fechando conforme desce, ensinando "dungeon" sem assustar
  o jogador novo.
- **Puzzles/armadilhas:** 3 sinos de vento (blocos interativos) devem ser tocados na ordem certa (indicada por
  penas caindo em direções diferentes perto de cada um) para abrir o portão central; piso de nuvem fina
  (`cloud_block`, alpha baixo) que quebra sob peso parado — obriga movimento constante numa sala.
- **Mini-chefe:** *Pastor de Ventos* (elite da região) em versão "veterana" — mesmo kit, mais vida e uma 3ª
  fase de rajada em área ao perder metade da vida.
- **Loot:** Prata-de-Vento garantida (3–5), chance de receita de arma leve nova.

### 3.2 Colmeia-Masmorra (Colmeias de Âmbar)
- **Layout:** labirinto hexagonal dentro da cúpula de favo (reaproveita geometria de hexágono do bloco
  `amber_comb`) — corredores que se repetem visualmente, guiados pelos hexágonos `amber_comb_glow` acesos
  marcando o caminho principal (ver §2.3).
- **Puzzles/armadilhas:** poças de mel endurecido (lentidão) deixadas pela Operária-Tecelã bloqueando atalhos;
  sala de "alarme" onde quebrar o favo errado invoca 2–3 Zangões Celestiais extras — recompensa de ir com calma.
- **Mini-chefe:** *Zangão-Rei* em arena de favo circular com paredes que se fecham lentamente (pressão de
  tempo sem ser instakill — o jogador vence antes das paredes fecharem ou é empurrado para uma saída de
  emergência, nunca preso de verdade).
- **Loot:** Âmbar Vivo garantido (4–6), Favo de Mel em quantidade, chance de receita de catalisador de cura.

### 3.3 Mina Interior (Ruínas de Mármore — expande a Mina Flutuante atual)
- **Layout:** túneis reais escavados na rocha sob as Ruínas de Mármore, trilhos de vagoneta ligando salas
  (reaproveita a identidade de trilho já estabelecida pela Vagoneta Devoradora) — a dungeon mais "horizontal e
  labiríntica" do Reino, oposto da verticalidade do resto.
- **Puzzles/armadilhas:** alavancas de trilho que precisam ser puxadas na ordem certa pra abrir caminho pra
  vagoneta levar o jogador até a câmara funda; salas-armadilha com "minério falso" extra (mini-Vagonetas comuns
  reaproveitando o mesmo mimic, em menor escala) espalhadas para manter o jogador desconfiado mesmo fora do
  mini-chefe oficial.
- **Mini-chefe:** Vagoneta Devoradora (já existente) na câmara funda, agora com arena dedicada de trilhos em
  círculo (hoje ela tem só o ataque de trilho reto — a dungeon dá o cenário certo pra esse ataque brilhar).
- **Loot:** Cristal de Tempestade parcial (2–3), minério variado em quantidade, chance de receita de armadura
  pesada.

### 3.4 Torre de Tempestade (Picos de Tempestade)
- **Layout:** torre vertical pura subindo pela agulha mais alta — sem ramificação, só andares empilhados
  (reforça "escalar", não "explorar"), com o topo exposto ao vento real da região (sem teto na última sala).
- **Puzzles/armadilhas:** janelas de `tempest_glass` que precisam ser quebradas na ordem certa pra deixar o
  vento entrar e ativar plataformas de ar que sobem o jogador ao próximo andar (usa a mecânica de corrente de
  vento de §5 como puzzle, não só como transporte); relâmpagos ambiente que acertam pontos aleatórios do chão
  do andar — ficar parado é punido, forçando movimento constante, coerente com o mood da região.
- **Mini-chefe:** *Arauto do Raio* (elite da região) em versão de guardião da torre, arena no topo aberto ao
  céu, dano de queda real se o jogador for empurrado pra fora (única dungeon onde a arena do mini-chefe tem
  risco de vazio).
- **Loot:** Cristal de Tempestade garantido (4–6), Prata-de-Vento, chance de receita de asas/planador melhorado.

### 3.5 Cripta de Mármore (Ruínas de Mármore — segunda dungeon da região, mais funda/opcional)
- **Layout:** câmaras funerárias simétricas (estátuas de guardiões em fileira, igual ao Guardião de Pedestal
  do roster) — a dungeon mais "arquitetural e lenta" do Reino, pensada para quem já limpou a Mina Interior.
- **Puzzles/armadilhas:** estátuas de `Guardião de Pedestal` que só "acordam" se o jogador passar no campo de
  visão frontal delas — rota de furtividade lateral evita combate extra, recompensando observação.
- **Mini-chefe:** *Arauto Partido* em versão "completo" (lore: a estátua que finalmente achou o resto do
  próprio corpo em sala anterior) — único mini-chefe do Reino que muda de silhueta no meio da luta (ganha o
  braço que faltava ao chegar em 50% de vida, desbloqueando um 2º padrão de ataque).
- **Loot:** Cristal de Tempestade (1–2), ouro/ferro em quantidade, chance de receita de arma de alcance pesada.

### 3.6 Naufrágio de Nuvem (Mar de Nuvens)
- **Layout:** destroços de uma expedição antiga entalhados dentro da massa de nuvem — salas inclinadas (o
  "naufrágio" literalmente tombado), a única dungeon do Reino sem chão plano constante.
- **Puzzles/armadilhas:** Afogados-de-Névoa cegos reagem a som — correr ou quebrar bloco os atrai; rota segura
  exige andar devagar e usar o som deles (ouvir longe = seguro, ouvir perto = parar) como feedback de puzzle;
  salas alagadas de névoa densa que só clareiam ao acender tochas de `nightglow_moss` plantadas em sequência.
- **Mini-chefe:** *Leviatã de Nuvem* em arena aberta (o próprio casco do naufrágio), nada dentro das paredes de
  `dense_cloud` e expõe a cabeça em pontos imprevisíveis — primeiro mini-chefe do Reino sem posição fixa de
  arena, obrigando o jogador a girar constantemente.
- **Loot:** Prata-de-Vento densa (6–8), item decorativo/reliquiário único (log de expedição, lore), chance de
  receita de arma/armadura de água-nuvem (efeito de lentidão resistida).

---

## 4. Chefes de região e o lugar de Zéfira

Os 3 mini-chefes de hoje (Matriarca do Ninho, Vagoneta Devoradora, Rainha de Mel-Cristal) **sobem de categoria**:
viram os chefes oficiais das regiões que absorvem suas ilhas de origem, com arena expandida e 1 fase nova cada
(mantendo o roster e o lore existentes, só dando mais peso de "chefe de região" em vez de "mini-chefe de ilha").

| Região | Chefe | Mudança de 0.11 → 0.12 |
|---|---|---|
| Campos de Pena | **Matriarca do Ninho** (já existe) | arena expandida ao tamanho do Templo Flutuante vizinho; nova fase <20% vida: para de lutar sozinha e convoca a Harpia do Penhasco como aliada fixa (telegrafia: grito diferente, pena de cor diferente cai antes) |
| Ruínas de Mármore | **Vagoneta Devoradora** (já existe) | arena = câmara funda da Mina Interior; nova fase: ao perder o disfarce de vez (sem minério falso sobrando), ganha investida dupla nos trilhos em X |
| Colmeias de Âmbar | **Rainha de Mel-Cristal** (já existe) | arena = cúpula central da região; nova fase de enrage já existente (<40%) ganha 2º padrão: em vez de só convocar enxame, ela também "funde" com o próprio trono por 3s, imune mas carregando um ataque em área maior |
| Bosque de Nuvem | **Coraçao-Raiz** (novo) | árvore-matriarca das Raízes-Ancestrais, imóvel mas com alcance de raiz que cobre a clareira inteira; fase de enrage faz a névoa da região inteira escurecer (telegrafia ambiental, não só de boss) |
| Picos de Tempestade | **Senhor da Tempestade** (novo) | fusão humanoide com um fragmento de nuvem carregada (escala grande dos Arautos do Raio), arena no topo aberto da Torre de Tempestade com risco real de queda; 3 fases por intensidade de tempestade (vento cresce visivelmente a cada fase) |
| Mar de Nuvens | **Devoradora das Profundezas** (novo) | variante gigante do Leviatã de Nuvem, mas com corpo parcialmente visível por fora da `dense_cloud` (silhueta maior que qualquer coisa do roster); único chefe do Reino sem HUD de vida numérico visível até a fase final — telegrafia 100% por comportamento, reforçando "isso é grande demais pra medir" |

**O lugar de Zéfira:** continua o chefe final único do Reino I, na Ilha do Trono (y≈176, acima de tudo). Com a
0.12, a Ilha do Trono ganha **significado de progressão real**: os 3 Selos do Vento que hoje liberam a entrada
(`canEnterThrone`) passam a ser, narrativamente, "provas" — 1 por cada **par** de regiões vencidas (Campos+
Bosque, Colmeias+Ruínas, Picos+Mar de Nuvens), então o jogador precisa necessariamente visitar pelo menos uma
região de cada par antes de enfrentar Zéfira. Isso não muda a mecânica de drop (Selo do Vento continua caindo
de Nomeados), só dá ao requisito existente uma leitura de "você provou que sobrevive ao Reino inteiro" em vez de
"farmou 3 itens aleatórios".

---

## 5. Travessia

O Arquipélago vira "explorável a pé/voando" de verdade — hoje só existem pads de teleporte instantâneo. A 0.12
adiciona 3 camadas de movimento que se somam (nenhuma substitui as outras):

### 5.1 Correntes de vento
- Faixas visuais fixas no mapa (partícula de espiral ascendente/direcional ao longo de uma rota entre ilhas
  próximas, reaproveitando o efeito `fendas:spiral` já usado na carga dos pads) que, ao entrar nelas, aplicam
  um impulso contínuo na direção da corrente via **`applyImpulse`/`applyKnockback` em intervalo curto** (APIs
  estáveis já usadas em combate, aqui reaproveitadas para movimento) + `addEffect("slow_falling", ...)` enquanto
  dentro da faixa, pra garantir que o jogador não caia mesmo sem segurar nada.
- Correntes conectam regiões vizinhas do mesmo anel (gratuitas, sempre ativas) e, nas bordas de anel (1→2,
  2→3), existem só nos pontos onde uma dungeon/marco já foi descoberto — reforça "a corrente para o próximo
  anel se abre quando você já provou o anel atual", sem travar artificialmente com porta fechada.
- É a travessia "de graça": não precisa de item, só de encontrar a faixa (visível de longe pela partícula).

### 5.2 Planador/asas
- Item equipável (slot peito, mesmo padrão da "Asa de Zéfira" que já existe e hoje nunca desgasta dentro do
  Arquipélago — ver `startRealm`): ao segurar espaço no ar (ou double-tap de pulo, reaproveitando o gatilho já
  usado no air-dash de combate), aplica um `applyImpulse` para cima + reduz a velocidade de queda via
  `slow_falling` curto reaplicado a cada poucos ticks enquanto o jogador olha para frente/baixo — planeio
  simulado só com APIs estáveis, sem física de voo nativa.
- 3 tiers (madeira-de-pena → Prata-de-Vento → Cristal de Tempestade) aumentando alcance de planeio e reduzindo
  o tempo de "recarga" entre usos — ver tabela de progressão em §6.
- Fora de corrente de vento, o planador é a única forma de atravessar vazios grandes sem cair — essencial nos
  Picos de Tempestade (§2.5), onde a maioria das agulhas não tem platô de pouso.

### 5.3 Montaria alada
- Item de invocação (convoca uma montaria voadora própria — visual a definir no Blockbench, ligada ao bestiário
  do Reino, ex.: uma Gralha-Tempestade domada) que dá movimento vertical ativo (não só planeio passivo) via
  impulso contínuo controlado pelo input de movimento do jogador, com um teto de velocidade/altura para não
  trivializar a exploração.
- Desbloqueio tardio (pós-chefe de pelo menos 1 região do Anel 3), pensado como a recompensa de "agora você
  realmente voa, não só plana" — reduz fricção pra revisitar regiões já exploradas, não para pular conteúdo
  novo na primeira vez (os chefes de região continuam exigindo passar pela dungeon correspondente).

### 5.4 Rede de santuários (viagem rápida)
- Os pads de hoje (`PAD_LAYOUT`) viram **nós de uma rede que cresce**: cada dungeon/marco de região, ao ser
  descoberto pela primeira vez (mesmo gatilho de `lairDiscoveryTick` já existente), planta um novo pad de
  retorno ali — viagem rápida só para onde você **já esteve**, nunca para destino desconhecido.
- Mantém a regra de ativação atual (agachar + 1s de canalização cancelável, `onPad`/`padCharge`) — é a mesma
  mecânica, só com mais nós no grafo.

---

## 6. Progressão

### 6.1 Tiers de equipamento pelos 3 minérios novos

| Tier | Minério | Identidade de combate | Bônus de conjunto (armadura) |
|---|---|---|---|
| **Vento** | Prata-de-Vento | leve, rápido, crítico alto, baixa defesa | 2 peças: +velocidade de planeio; 4 peças: dash aéreo extra |
| **Vida** | Âmbar Vivo | catalisadores, cura/suporte, dano baixo mas sustentado | 2 peças: regeneração passiva fora de combate +50%; 4 peças: catalisadores custam 15% menos |
| **Tempestade** | Cristal de Tempestade | pesado, impacto, maior defesa, dano em área | 2 peças: +resistência a nocaute (menos stagger); 4 peças: acerto crítico libera descarga em área pequena |

- **Armas:** cada minério gera 1 arma nova por família já suportada (espada/cajado/adaga conforme o que já
  existe em `oficios.ts`/combate) — ex. Lâmina de Prata-de-Vento (rápida, combo extra), Cajado de Âmbar Vivo
  (catalisador de cura em área), Martelo de Cristal de Tempestade (lento, dano em área ao acertar).
- **Catalisadores:** Âmbar Vivo é o material-base de toda a linha de suporte/cura da 0.12 — fecha a lacuna de
  "o Reino I não tinha identidade de cura própria", só usando itens genéricos até aqui.
- **Receitas:** seguem o padrão já usado por `gen_blocks.py`/`oficios.ts` (craft em bancada, minério + madeira/
  componente existente) — cada dungeon de §3 dropa 1 receita nova específica, então "completar as 6 dungeons"
  = "desbloquear a linha completa de equipamento do Reino".
- **Progressão de planador (§5.2):** madeira-de-pena (craft básico, Campos de Pena) → Prata-de-Vento (+alcance)
  → Cristal de Tempestade (+alcance e resistente a vento contrário dos Picos) — o próprio planador é parte da
  árvore de progressão, não um item à parte.

### 6.2 Ligação com Era II/III e Ato I/Ato II

- **Era II** (nível): Campos de Pena, Bosque de Nuvem, Colmeias de Âmbar e Ruínas de Mármore são o conteúdo de
  Era II completo — equivalente em curva de dificuldade ao que hoje já existe no Reino I, só espalhado em mais
  espaço com mais variedade de recurso.
- **Era III** (nível máximo atual do Reino I): Picos de Tempestade e Mar de Nuvens são conteúdo de Era III —
  pensados como a ponte direta para a Era III que a 0.13 (Segundo Reino) vai usar como baseline de dificuldade.
- **Ato I** (trilha principal do Diário, já existente desde a 0.10): a 0.12 estende o Ato I com marcos novos —
  "descubra as 6 regiões", "vença os 3 chefes de região originais", "prove-se nos 3 pares de região" (ver §4,
  requisito de Zéfira) — sem inventar um sistema de quest novo, só novas entradas na trilha que já existe.
- **Ato II** (citado no roadmap 0.14, Overworld): a 0.12 não implementa Ato II, mas a lore das Ruínas de Mármore
  (civilização perdida que também escavou a Mina) é o gancho deliberado para esse Ato II futuro — mistério das
  Fendas se abrindo é compatível com "quem construiu isso aqui também mexeu em algo lá embaixo".

---

## 7. Plano de implementação (marcos jogáveis)

Cada marco entrega algo jogável sozinho — nenhum depende do marco seguinte para ser testável em co-op.

### Marco 1 — Motor de Reino mínimo + Campos de Pena
- Generalizar a geração por região (§1.2) a partir do código já existente em `islands_v2.ts`/`arquipelago.ts`,
  sem quebrar Ninho/Mina/Colmeias atuais.
- Implementar só a região Campos de Pena (mais simples: sem minério novo além de Prata-de-Vento, sem dungeon
  ainda) como prova de conceito do motor, absorvendo o Ninho Partido existente.
- **Jogável:** anel 1 com 2 ilhas de recurso (Ninho + Campos de Pena novo), Carneiro-de-Nuvem e Pastor de Ventos
  no bestiário, correntes de vento ligando as duas.

### Marco 2 — Bosque de Nuvem + planador tier 1
- Região Bosque de Nuvem completa (blocos `mistwood_*`, Coruja-de-Névoa, Raiz-Ancestral).
- Planador tier 1 (madeira-de-pena) com `applyImpulse`/`slow_falling` — primeira mecânica de travessia ativa.
- **Jogável:** Anel 1 completo (2 regiões), travessia a pé viável sem depender só de pad.

### Marco 3 — Templo Flutuante + Coração-Raiz (primeiras dungeon e chefe de região novos)
- Dungeon completa dos Campos de Pena com mini-chefe, chefe de região Coração-Raiz no Bosque de Nuvem.
- **Jogável:** Anel 1 com conteúdo "fim de região" de verdade — primeiro loop completo explorar → dungeon →
  chefe de região.

### Marco 4 — Ruínas de Mármore (expande a Mina) + Colmeias de Âmbar (expande as Colmeias)
- As duas regiões do Anel 2 reaproveitando ilhas já existentes como núcleo; minérios Âmbar Vivo e Cristal de
  Tempestade (parcial); Mina Interior e Colmeia-Masmorra como dungeons; Matriarca/Vagoneta/Rainha promovidas a
  chefes de região (§4).
- **Jogável:** Anel 2 completo, equipamento de tier Vida e primeiro equipamento de tier Tempestade liberados.

### Marco 5 — Cripta de Mármore + rede de santuários expandida
- Segunda dungeon das Ruínas de Mármore; cada dungeon descoberta planta pad de retorno (§5.4).
- **Jogável:** viagem rápida cobrindo todo o conteúdo liberado até aqui, sem precisar andar tudo de novo.

### Marco 6 — Picos de Tempestade + planador tier 2/3 + montaria alada
- Região mais hostil do Reino, Torre de Tempestade, Senhor da Tempestade, planador tiers 2 e 3, montaria alada.
- **Jogável:** Anel 3 completo, travessia vertical extrema viável, equipamento de tier Tempestade completo.

### Marco 7 — Mar de Nuvens + Naufrágio de Nuvem + Devoradora das Profundezas
- Camada vertical profunda, blocos `dense_cloud`/`nightglow_moss`, dungeon e chefe finais de região.
- **Jogável:** as 6 regiões completas, requisito de Zéfira (§4) ativo por pares de região.

### Marco 8 — Migração Blockbench do bestiário + polimento final
- Migrar o bestiário inteiro (12 criaturas + ~12 novas desta bíblia) para `.bbmodel`/Blockbench, conforme já
  previsto no roadmap ("Migrar o bestiário inteiro para o Blockbench junto").
- Passo de balanceamento e QA fim-a-fim (sims por região, igual ao ciclo de integração padrão do projeto).
- **Jogável:** 0.12 completa e pronta para fechar junto com a 0.13 (Segundo Reino) usando o mesmo Motor de
  Reino já validado.

---

## 8. Prompts do Google Flow

Arquivo: [`docs/concept/flow_prompts_arquipelago_vivo.json`](flow_prompts_arquipelago_vivo.json) — 13 prompts
(1 plano geral por região × 6, 4 interiores de dungeon, 3 chefes novos), usando exatamente o mesmo prefixo/
sufixo de estilo de `docs/concept/flow_prompts.json`:
- Cenários: `"Minecraft-style blocky voxel scene concept art, cubic box-shaped architecture, pixel-art
  textures, dark fantasy souls-like atmosphere, painterly lighting, establishing shot of ..."` + `"..., 16:9, no
  text, no letters, no watermark"`.
- Personagens/chefes: `"Minecraft-style blocky voxel character concept art, cubic box-shaped body parts,
  pixel-art textures, dark fantasy souls-like atmosphere, painterly lighting, ..."` + `"..., 16:9, no text, no
  letters, no watermark"`.
