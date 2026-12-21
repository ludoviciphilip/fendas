# Estruturas — Vilarejos, Dungeons e Grandes Estruturas (0.11)

> Geração: "estruturas geradas por script perto de onde os jogadores exploram, uma vez por região" (roadmap
> §0.11.1), raridade ~1 vilarejo a cada 1500 blocos (decisão do grupo, 21/12). Ordem de construção: **Herdeiros
> e Feéricos primeiro**, depois Shadar, Mudapele, Ventanos, Forjados. Dungeons reaproveitam o montador de
> Expedições (`addon/src/dungeon/`, catálogo de salas do DESIGN.md §9.2) com tema de bioma.

> **Regra (Luis, 21/12): o concept é o alvo.** Todo vilarejo e toda estrutura nova seguem a sua concept art, tanto
> nas construções quanto na composição (disposição, caminhos, chão, vegetação, luz). Quando texto e imagem
> divergem, vale a imagem. Sem concept: gerar um, aprovar com o Luis e só então construir com
> `addon/scripts/vila_kit.py`. Imagens das vilas: `docs/concept/ref_raw/<raça>_village_1.webp`.

## 1. Vilarejo dos Herdeiros — "Vau de Pedra" (detalhado)

**Bioma:** planície/floresta temperada, perto de rio se possível. **Footprint:** 80×80 (margem de 10 blocos de
"borda não construída" ao redor, footprint útil ~60×60).

```
                    [Celeiro]        [Casa 3 — Rosa]
                        |                  |
[Casa 1 — Bento] — [Praça: Forja-Moinho + Campfire + Quadro] — [Casa 2 — guarda]
                        |                  |
                 [Portão Norte]     [Estábulo + cercado]
                        |
                  (estrada que sai da vila, com placas, eco do item "progressão clara" 0.10)
```

- **Prédios:** Forja-Moinho (landmark, 2 andares, ver `racas/herdeiro.md`), 3 casas de morador (madeira+pedra,
  telhado de duas águas `spruce_stairs`), celeiro (`hay_block` + `oak_log`), estábulo com 1–2 cavalos vanilla,
  poço central de `cobblestone_wall` com `water` (fonte de hidratação visual, não funcional).
- **Postos de NPC:** Mercador na Forja-Moinho (térreo), Mestre de Habilidades na casa 1 (mesa com mapas à
  mostra), Doador de Missões no Portão Norte (placa + quadro de avisos ao lado dele, ecoa pedido do roadmap
  0.10 de "placas/NPC guia"), moradores soltos nas casas 2/3, Guarda patrulhando entre o portão e a praça
  (`behavior.random_stroll` restrito à praça+portão).
- **Caminhos:** `minecraft:dirt_path` ligando todos os pontos, cercas `oak_fence` delimitando quintais.
- **Decoração:** carroças paradas (eco das caravanas do Overworld), lenha empilhada perto da forja, roupa
  no varal, barris (`barrel`) espalhados perto do celeiro.

## 2. Vilarejo dos Feéricos — "Clareira do Orvalho Eterno" (detalhado)

**Bioma:** clareira de floresta ou pântano. **Footprint:** 60×60 (a menor, condizente com a escala pequena).

```
        [Cabana-Cogumelo: Sálvia]      [Cabana-Cogumelo: Fiandeira]
                      \                    /
                 [Cogumelo-Trono — landmark + quadro de favores]
                      /                    \
        [Jardim de orvalho: Cardo]   [Posto de Tremoço, o Guarda]
                      \                    /
                   (trilha de cogumelos pequenos guiando a entrada,
                    luz de shroomlight acendendo conforme o jogador se aproxima)
```

- **Prédios:** cada "casa" é um `mushroom_block` grande (diâmetro 6–9) escavado por dentro em criativo, portas
  baixas (altura 1.5 blocos — reforça a escala pequena dos moradores), interior com `moss_carpet` e
  `shroomlight` embutido.
- **Postos de NPC:** Mercador (Pervinca) no Cogumelo-Trono, Mestre de Habilidades (Sálvia) na cabana maior,
  Doadora de Missões (Fiandeira) perto do Trono (ela "registra" ali mesmo), Cardo e Musgoso no jardim de
  orvalho (área com poças de `dripstone`+`lily_pad`), Guarda (Tremoço) na entrada da trilha.
- **Caminhos:** sem terra exposta — tudo `moss_block`/`moss_carpet`, pontes de `mangrove_roots` sobre poças.
- **Decoração:** luzes flutuantes (motes dourados subindo, partícula contínua), flores gigantes decorativas
  (`flowering_azalea` moldado em formato de touceira), teias de orvalho entre troncos (`cobweb` tingido/raro
  uso, ou tripwire decorativo).

## 3. Briefs curtos — demais 4 vilarejos

| Vilarejo | Bioma | Footprint | Landmark | Nota de construção |
|---|---|---|---|---|
| **Shadar — Enclave das Torres Baixas** | caverna/floresta sombria | 75×75 | Torre do Véu (farol `soul_lantern`) | Construir com luz deliberadamente escassa; mercado noturno é o único cluster de luz — jogador deve "procurar" o enclave pela torre antes de ver o resto. |
| **Mudapele — Acampamento da Pele-Mãe** | selva/floresta densa | 65×65 | Totem da Pele-Mãe (`bone_block`+`jungle_log`) | Sem muros/cercas retas — tudo orgânico, tendas de `scaffolding`+peles (lã tingida), "espalhado" em vez de simétrico. |
| **Ventano — Postos do Alto Vento** | montanha/penhasco | 80×80, vertical | Observatório de Correntes | Construir em múltiplos níveis de altura ligados por pontes de `scaffolding`/`chain`; vista do vilarejo deve ser de baixo para cima. |
| **Forjado — Oficina de Cobre Viva** | montanha/caverna de minério | 70×70 | Coração da Oficina (`blast_furnace`+anel `copper_bulb`) | Prédios com gradiente real dos 4 estágios de oxidação do cobre lado a lado — não usar só um tom, a "idade" da vila é a identidade. |

Cada um recebe depois seu próprio arquivo detalhado no mesmo formato do Vau de Pedra/Clareira quando entrar em
produção (ordem definida no roadmap).

## 4. Dungeons procedurais no Overworld (reaproveitam o montador de Expedições)

Mesmo grafo de 8–14 salas do DESIGN.md §9.2, trocando só o **catálogo de paleta/decoração** por tema de bioma.
Entrada sempre visível no mundo (não teleporte escondido): uma estrutura de superfície (poço, porta de pedra,
chaminé de gelo) que desce para o grafo gerado.

| Tema | Bioma de entrada | Paleta-chave | Mini-chefe (ver `inimigos.md`) | Decoração assinatura |
|---|---|---|---|---|
| **Cripta de Neve** | tundra/montanha nevada | `packed_ice`, `blue_ice`, `snow_block`, `prismarine` | Guardião de Gelo | estalactites de gelo caindo, vento uivando (som), pegadas que desaparecem |
| **Templo da Selva** | selva | `mossy_cobblestone`, `jungle_log`, `vine`, `sculk` leve (ruína antiga) | Devorador da Selva | estátuas cobertas de vinha, armadilhas de dardo clássicas (vanilla) reskinadas |
| **Mina do Deserto** | deserto | `sandstone`, `smooth_sandstone`, `chiseled_sandstone`, `suspicious_sand` | Verme-das-Dunas (adaptado para sala de guardião) | areia escorrendo de buracos no teto, hieróglifos em `cut_sandstone` |
| **Cripta Afundada** (pântano) | pântano | `mud_bricks`, `packed_mud`, `mangrove_roots`, água rasa | Clériga Corrompida | água parada com partícula de bolha de metano, lanternas de alma meio submersas |

- Fase 1 (igual às Expedições): salas construídas por código/paletas; Fase 2: salas feitas pelo grupo em
  criativo, salvas como `.mcstructure`.
- Cada dungeon sempre termina na **sala do Guardião** (mini-chefe do tema) e tem 1 **sala de Descanso**
  (fogueira) antes dele, igual à regra das Expedições.

## 5. Reinos, castelos e fortes (estruturas grandes e raras)

### 5.1 Castelo em Ruínas (chefe: O Rei Sitiado)
- **Escala:** grande, 100×100+, visível de muito longe (torres quebradas acima da linha de árvores).
- **Paleta:** `stone_bricks`+`cracked_stone_bricks`+`mossy_stone_bricks` (idade), `deepslate_tiles` na sala do
  trono, bandeiras rasgadas (`banner` com padrão customizado do brasão do Rei), `cobweb` nos cantos.
  Iluminação: só o que ainda "funciona" — poucas tochas, o resto escuro/luar entrando por brechas no teto.
- **Layout:** muralha externa quebrada (ponto de entrada óbvio num buraco) → pátio com destroços e 1–2 Bandidos
  Rasos de patrulha → salão principal (arena de meio-chefe opcional) → sala do trono (arena do Rei Sitiado,
  circular, pilares que caem na fase III — ver `inimigos.md` §12).

### 5.2 Forte de Bandidos (mini-chefe: Capitão Bandido)
- **Escala:** média, 40×40, paliçada de madeira com torres de vigia.
- **Paleta:** `oak_log` cru, `cobblestone` improvisado, tendas de lã suja, fogueiras espalhadas (sem
  organização — "cada bandido fez seu canto").
- **Layout:** paliçada externa com 2–3 Bandidos Rasos/Arqueiros de patrulha → pátio com jaulas de prisioneiros
  (gancho de side-quest de resgate) → tenda do Capitão (arena final, espaço aberto para o golpe giratório).

### 5.3 Torre de Mago Abandonada (feitiços raros)
- **Escala:** pequena área, torre vertical alta (15–20 blocos), puzzle de subida em vez de combate denso.
- **Paleta:** `quartz_block`/`purpur_block` (arcano), `amethyst_block`, livros (`bookshelf`,
  `lectern`), `end_rod` como iluminação mágica, `glass` colorido (`stained_glass` roxo/azul).
- **Layout:** espiral de salas pequenas subindo (1 sala de puzzle de alavancas por andar, reaproveitando o tipo
  "Puzzle" do catálogo de Expedições), topo = biblioteca com baú de feitiço raro e 1–2 Cultistas Iniciados
  guardando (reaproveitamento direto do roster de `inimigos.md`, reforça que o culto também cobiça a torre).
