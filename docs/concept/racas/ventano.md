# Ventanos — concept art

> Lore completa: `docs/RACAS.md` §5. Aeromantes do Arquipélago, descendentes de quem acorrentou Zéfira,
> carregam culpa e penas no cabelo. Fala calma, ritualística, trata o vento como pessoa.

## Cultura (resumo para o modelador)

A raça "sacerdotal" — cerimonial, vertical, leve. Tudo neles sobe: penas, mantos em camadas como asas, tecidos
que parecem sempre em movimento mesmo parados. É a raça com a postura mais ereta e a única com manto-em-camadas
como peça central de identidade (não acessório).

## Arquitetura da vila — "Postos do Alto Vento"

**Footprint:** ~80×80 blocos (a maior, espalhada verticalmente), em penhascos/montanhas, ligada por pontes.

- **Paleta de blocos:** `minecraft:calcite` + `minecraft:tuff_bricks` (torres claras, contraste com o Shadar
  escuro), `minecraft:scaffolding` (andaimes/pontes permanentes, tema aeronáutico), `minecraft:copper_block` +
  `minecraft:oxidized_copper` + `minecraft:lightning_rod` (cata-ventos e para-raios decorativos),
  `minecraft:white_concrete`/`minecraft:quartz_bricks` (santuários), `minecraft:chain` (pontes suspensas),
  `minecraft:bell` (sineiros, ecoa o NPC "sineiro" do roster).
- **Landmark:** o **Observatório de Correntes**, torre mais alta do posto com um anel giratório de
  `lightning_rod` + `copper` no topo (cata-vento cerimonial) — ponto de referência visível a longa distância,
  reforça "os que mais querem e mais temem o fim de Zéfira" (observam o céu constantemente).
- **Iluminação:** `sea_lantern` e `end_rod` (luz branco-azulada fria porém "celestial", diferente do azul triste
  dos Shadar-kai), bandeirolas de pano leve que tremulam.
- **Partículas ambiente:** penas caindo lentamente, rajadas visíveis (linhas de partícula de vento), sinos
  tocando ao vento.

## Roster de NPCs

### 1. Mercador / NPC já existente — "Oráculo Ventana" (fixa no Santuário — aqui a variação de vila)
### Mercador da vila — "Aerin, Leitor de Correntes"

- **Silhueta:** ereto, manto em 2 camadas que se abrem como asas nas costas (já implementado parcialmente em
  `art_npcs.py` como `mantle`) — reforçar a 2ª camada maior e mais solta, com pena-cauda central.
- **Camadas:** túnica justa + manto externo bipartido (camada A curta e rígida, camada B longa e leve, delay de
  animação entre as duas).
- **Acessórios:** cabelo trançado com penas reais presas (quantidade = status, Mercador tem 3–4), pulseiras de
  cobre, tatuagens de linha de vento azul-clara no rosto/braços.
- **Paleta:** pele bronze `#BE8C5F`, manto `#386878` (azul-petróleo, base fria), acento: tatuagens
  `#96D2FF` emissivas fracas + pena de destaque `#C85046` (único toque quente, "a pena que carrega culpa").
- **Rosto:** tatuagem de linha fina sob o olho, expressão serena quase triste, olhos castanho-claros.
- **Pose idle:** mãos unidas à frente como em oração, manto ondulando devagar, cabeça inclinada para o céu de
  vez em quando (ritual de "ouvir o vento").
- **Box breakdown:** cabeça 14×14×14 · tronco 14×24×8 · braços 7×24×7 · pernas 7×24×7 · manto A 15×16×1 ·
  manto B 13×14×1 (mais solto, pivot com rotação adicional) · trança com penas 2×10×2 + penas 3×6×1 (×3) ·
  pulseiras de cobre 5×2×5.
- **Notas de textura:** `feather_rows` no manto (já em código), tatuagens com `tattoo_lines` emissivas.

### 2. Mestre de Habilidades — "Ciro, Piloto de Rajadas" (escola de mobilidade/vento)

- **Silhueta:** o mais "dinâmico" — capa curta presa só nos ombros que esvoaça para trás constantemente (mesmo
  parado, animação dá a sensação de vento próprio), botas com pequenas "velas" de pano nas canelas.
- **Camadas:** roupa justa de voo + capa curta de penas rígidas (parece armadura leve).
- **Acessórios:** óculos de latão para vento, pena única grande atravessada no cabelo (em vez de trança cheia).
- **Paleta:** roupa `#4A7888`, capa de penas `#788878`/`#A0A890`, acento: óculos com lente
  `#D8C868` (âmbar — único toque quente).
- **Pose idle:** balanço constante como se estivesse prestes a saltar, peso na ponta dos pés.
- **Box breakdown:** cabeça 13×13×13 · tronco 13×22×7 · braços 6×22×6 · pernas 7×23×7 + "velas" na canela
  3×5×1 · capa curta 14×10×1 nos ombros (animação de esvoaçar contínuo, amplitude maior que o manto do
  Mercador).

### 3. Doador de Missões — "Halina, Sineira"

- **Silhueta:** carrega um sino grande preso às costas por uma armação de cobre (quebra de silhueta igual/
  paralela ao sino-corrente do Shadar, mas em cobre dourado e muito maior — identidade por contraste de
  material, mesmo "objeto de função" entre as duas raças).
- **Camadas:** túnica simples, sem manto duplo (ela é mais "operária" que o Mercador).
- **Acessórios:** sino grande de cobre nas costas, martelo pequeno para tocá-lo, lenço na cabeça.
- **Paleta:** túnica `#8C7858`, cobre do sino `#B4703C` oxidando para `#5CA088` nas bordas (gradiente de
  patina, reforça o material Bedrock real).
- **Pose idle:** mantém a mão perto do martelinho, cabeça virada como quem escuta algo ao longe.
- **Box breakdown:** cabeça 13×13×13 · tronco 13×22×7 · braços 6×22×6 · pernas 7×23×7 · sino 8×10×6 nas costas
  numa armação de cobre 10×12×2 · martelo 2×6×2 na mão.

### 4–5. Moradores — "Soraya, Tecelã de Penas" / "Zaqueu, Guardião de Ponte"

- **Soraya:** rodeada visualmente por penas penduradas no cinto e nos punhos (textura com várias tiras curtas
  penduradas, animação leve de vento). Pele `#C89868`, roupa clara `#D8D0B8`.
- **Zaqueu:** o mais "robusto" dos Ventanos (ainda esguio), fica sempre perto de uma ponte/corrente — cajado
  comprido com gancho na ponta (ferramenta de reparo de pontes, não arma). Pele `#A87850`, roupa escura
  `#405060`.

### 6. Guarda — "Isaura, Vigia do Alto"

- **Silhueta:** asas-manto muito mais largas que o padrão Ventano (ela "veste o vento" mais que qualquer um),
  lança comprida com pena na base (não na ponta — detalhe de identidade).
- **Camadas:** armadura leve de placas de cobre sobre o manto duplo padrão da raça.
- **Acessórios:** elmo aberto com crista de penas, lança com pena presa, pulseiras de cobre nos dois braços
  (simétrico, ao contrário da assimetria de outras raças — Ventanos cerimoniais tendem à simetria ritual).
- **Paleta:** cobre `#B4703C`, manto `#2C4858`, acento: pena da lança `#E8E8E0` quase branca (contraste
  máximo contra o manto escuro).
- **Pose idle:** lança na vertical, postura de sentinela, olhar sempre para o horizonte/céu (nunca para baixo).
- **Box breakdown:** cabeça 14×14×14 + elmo+crista 15×8×15 · tronco 14×24×8 + placas de cobre 15×10×1 · braços
  7×24×7 · pernas 7×24×7 · manto duplo (A+B) como no Mercador, mas 20% maior · lança 2×42×2 + pena 4×6×1 na
  base da lâmina.

## Animações extra

`mantle_flutter` (todos, variando amplitude por "status" do NPC), `lantern_swing`→adaptar para `bell_ring`
(Sineira), balanço de pena única (`tail_sway` reaproveitado no bone da pena do Piloto de Rajadas).
