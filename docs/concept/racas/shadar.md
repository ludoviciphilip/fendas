# Shadar-kai — concept art

> Lore completa: `docs/RACAS.md` §2. Elfos engolidos pela Sombra há mil anos; cores e emoções desbotam, por isso
> se marcam com tatuagens de prata, correntes, cicatrizes rituais. Fala pausada, poética, fatalista.

## Cultura (resumo para o modelador)

Beleza através da dor e da permanência: tudo neles é "âncora contra o esquecimento" — prata, correntes, tinta.
Visual-chave: **monocromático frio (cinza-ardósia / preto / prata) com um único ponto de cor viva: o brilho
violeta dos olhos.** É a raça mais "soulslike clássico" das seis — referência direta a cavaleiros amaldiçoados.

## Arquitetura da vila — "Enclave das Torres Baixas"

**Footprint:** ~75×75 blocos, de preferência em caverna/penhasco ou bioma escuro (floresta sombria/pântano).

- **Paleta de blocos:** `minecraft:blackstone` + `minecraft:polished_blackstone` + `minecraft:polished_blackstone_bricks`
  (torres e muros), `minecraft:deepslate_bricks` + `minecraft:cracked_deepslate_bricks` (fundações antigas),
  `minecraft:soul_soil` + `minecraft:soul_lantern` (iluminação fria azul-esverdeada, nunca laranja),
  `minecraft:chain` (correntes decorativas entre torres), `minecraft:amethyst_block` /
  `minecraft:budding_amethyst` (cristais nas grutas do mercado noturno), `minecraft:tinted_glass` (janelas que
  escurecem a luz — reforça "a Sombra engole cor"), `minecraft:crying_obsidian` (portais/altares).
- **Landmark:** a **Torre do Véu**, a mais alta do enclave (12+ blocos), com um brasil de `soul_lantern` no
  topo visível de longe à noite — funciona como farol da vila escura em meio ao bioma.
- **Iluminação:** só fria — `soul_lantern`, `amethyst_cluster` (luz 5), nunca tocha laranja. Mercado noturno =
  o único lugar da vila com vários pontos de luz simultâneos (o resto fica deliberadamente escuro).
- **Partículas ambiente:** névoa rasteira roxo-acinzentada, faíscas de ametista caindo das grutas, nenhuma
  partícula "quente" (fumaça, fogo) — reforço de identidade.

## Roster de NPCs

### 1. Mercador — "Vaelith, Tecelã de Véus" (nome existente em `defs.ts`)

- **Silhueta:** alta e esguia (1.12), manto que se alarga das costas para baixo como um véu arrastando —
  quebra de silhueta clara: tronco estreito, base do manto larga.
- **Camadas:** vestido ajustado de couro escuro + manto externo solto com correntes cruzadas no peito (2 bones:
  `mantle` externo com delay sobre `chains`).
- **Acessórios:** orelhas longas com argolas de prata, correntes finas unindo ombro a cintura, capuz solto nas
  costas (não cobre a cabeça — mostra o rosto, único jeito do jogador ver os olhos).
- **Paleta:** pele `#5F6270` (cinza-ardósia), cabelo `#E1E1EB` (branco-prata), manto `#201C28`, prata `#C3C3CD`,
  acento único: olhos `#9628DC` emissivos (pupila preta, esclera cinza-clara — nada mais no corpo brilha).
- **Rosto:** olhos inteiramente escuros com íris violeta brilhante, sem sobrancelhas marcadas (quase lisas),
  expressão serena e distante, boca fina sem emoção.
- **Pose idle:** mãos cruzadas à frente do corpo, cabeça baixa, só ergue para olhar o jogador quando ele se
  aproxima (ativa `look_at_player` com atraso de 1s, dando sensação de "notar" o visitante).
- **Box breakdown:** cabeça 13×15×13 (mais alongada que o humano padrão) · tronco 12×24×7 · braços 6×24×6 ·
  pernas 6×28×6 · manto externo 16×26×2 alargando para baixo (trapézio simulado com 2 cubos empilhados de
  largura crescente) · correntes 2 tiras de 1×12×1 · orelhas 2×6×2 cada, para trás e para cima.
- **Notas de textura:** 64×64, runas de prata (`rune_marks`) espalhadas no manto, brilho emissivo só nos olhos
  e nas runas (alpha baixo ~170, não um "neon" forte).

### 2. Mestre de Habilidades — "Ithrae, Caçador de Ecos" (escola de Sombra/Assassino)

- **Silhueta:** mais magro ainda, capuz **fechado** (único Shadar-kai de rosto semi-oculto — ele é o
  "misterioso" do grupo), duas adagas cruzadas nas costas formando um X reconhecível de longe.
- **Camadas:** roupa justa de couro negro em múltiplas tiras (efeito "faixas", não uma peça só) + capuz rígido.
- **Acessórios:** adagas gêmeas cruzadas, cinto com vários bolsos pequenos, tatuagens de linha brilhante nos
  antebraços (visíveis quando ele gesticula).
- **Paleta:** couro `#242024`, tiras `#38323C`, prata das adagas `#B8B8C0`, acento: tatuagens
  `#96D2FF` emissivas fracas.
- **Rosto:** sob o capuz só se vê o brilho dos olhos (mesma cor violeta), o resto em sombra total (textura
  escura sem detalhe de face — propositalmente menos "rosto" que os outros).
- **Pose idle:** completamente parado, peso distribuído, cabeça baixa — só os olhos brilham levemente mais
  forte a cada poucos segundos (pulso emissivo, igual ao `core_pulse` já existente, aplicado aos olhos).
- **Box breakdown:** cabeça 12×14×12 + capuz fechado 14×16×14 (cobre quase toda a cabeça, só abertura frontal
  estreita para o brilho dos olhos) · tronco 11×23×6 · braços 6×23×6 · pernas 6×27×6 · adagas cruzadas nas
  costas, 2×14×1 cada, anguladas a ±35°.
- **Notas de textura:** sem rosto pintado (só a fresta de olhos), tiras de couro com `stripes` verticais.

### 3. Doador de Missões — "Moriel, Arauto de Dívidas"

- **Silhueta:** carrega um sino-corrente nas costas (uma sineta pendurada numa corrente longa, balança e toca
  som ambiente) — identidade sonora + visual única.
- **Camadas:** manto comprido liso, sem muitos adornos (ele é "o mensageiro", mais austero que a Mercadora).
- **Acessórios:** pergaminhos de dívida presos ao cinto (vários rolinhos pequenos), sino de prata.
- **Paleta:** igual base Shadar-kai, acento: sino `#D8D8E0` (prata polida, reflete mais luz que o resto do
  metal da raça).
- **Pose idle:** gira lentamente o sino com a mão (balanço contínuo, não loop abrupto), olhar perdido no
  horizonte entre uma fala e outra.
- **Box breakdown:** igual ao Mercador em proporção, sem manto alargado — manto reto 10×24×1 · sino 3×4×3 numa
  corrente de 1×10×1 saindo do cinto.

### 4–5. Moradores — "Sereth, Tatuadora de Prata" / "Zyrrin, Cantora do Crepúsculo"

- **Sereth:** avental de couro com agulhas de prata presas (textura com pontos metálicos espalhados), mangas
  arregaçadas mostrando tatuagens nos braços. Pose: segura agulha e espelho imaginários.
- **Zyrrin:** a mais "decorada" visualmente além da Mercadora — véu facial leve (semi-transparente, cobre só a
  boca) e colar de contas de prata. Pose: cabeça levemente inclinada, boca entreaberta (canto silencioso,
  sincronizado com partícula de nota musical opcional).

### 6. Guarda — "Kaelan, Guardião do Enclave"

- **Silhueta:** o Shadar-kai mais largo (ainda esguio comparado às outras raças), ombreiras altas e pontudas
  que sobem acima da linha da cabeça — silhueta de "chifres de armadura" reconhecível à distância.
- **Camadas:** armadura de placas negras simples sobre roupa de couro, manto curto só num ombro (assimetria).
- **Acessórios:** alabarda longa com lâmina em meia-lua, correntes pendendo do cinto, elmo aberto.
- **Paleta:** placas `#2C2A30` com friso de prata `#9C9CA6`, acento: olhos violeta + 1 runa ativa no peito
  (emissiva, "ativa" visualmente quando ele entra em alerta — pode reaproveitar lógica de variant/trigger).
- **Rosto:** visível pelo elmo aberto, cicatriz vertical sobre o olho esquerdo, expressão de sentinela.
- **Pose idle:** alabarda apoiada verticalmente, postura rígida, olhos sempre semicerrados.
- **Box breakdown:** cabeça 13×15×13 + elmo 14×6×14 · tronco 13×24×8 · ombreiras assimétricas: direita 10×6×10,
  esquerda 8×5×8 · braços 6×24×6 · pernas 6×28×6 · alabarda 2×44×2 com lâmina 8×6×1 em meia-lua no topo · manto
  curto só no ombro direito 7×8×1.

## Animações extra

`cloak_sway` (Mercadora, Guardião), `mantle_flutter`, pulso emissivo nos olhos (`core_pulse` reaproveitado,
aplicado ao bone da cabeça/olho em vez do núcleo), balanço de corrente/sino (variação de `tail_sway`).
