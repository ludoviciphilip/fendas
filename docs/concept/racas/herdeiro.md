# Herdeiros do Chão — concept art (prioridade de construção #1)

> Lore completa: `docs/RACAS.md` §1. Humanos do Overworld, nunca cruzaram uma Fenda até agora. Teimosia,
> ferramentas, caravanas. Fala direta, desconfiada, humor seco.

## Cultura (resumo para o modelador)

Gente prática que construiu o que existia antes das Fendas reabrirem: pedra lavrada, madeira de carvalho,
ferro batido. Nada de magia — identidade visual = **trabalho manual**: avental de couro, remendos, ferramentas
penduradas, fumaça de forja. O vilarejo é a "base vanilla" do jogo (pilar 4 do DESIGN.md: "o Overworld é a
casa") — por isso deve parecer **o lugar mais acolhedor e reconhecível** de todos os 6, contraste proposital
com o resto, que é mais estranho/sombrio.

## Arquitetura da vila — "Vau de Pedra" (nome de exemplo, variável por seed)

**Footprint:** ~70×70 blocos, num vale ou clareira perto de rio/estrada (ver `estruturas.md` para o traçado
completo). Aqui vai só a paleta e linguagem visual; o layout detalhado está em `estruturas.md`.

- **Paleta de blocos:** `minecraft:cobblestone` + `minecraft:mossy_cobblestone` (fundações), `minecraft:oak_log`
  / `minecraft:oak_planks` / `minecraft:dark_oak_log` (estrutura e vigas), `minecraft:stone_bricks` +
  `minecraft:cracked_stone_bricks` (prédios mais antigos/forja), `minecraft:cobblestone_wall` (muretas),
  `minecraft:hay_block` (telhado de celeiro), `minecraft:spruce_stairs`/`minecraft:spruce_slab` (telhados em
  duas águas), `minecraft:iron_bars` (janelas), `minecraft:oak_fence` + `minecraft:lantern` (cercas e postes).
- **Landmark:** a **Forja-Moinho**, um prédio de 2 andares que combina ferraria (térreo, com
  `minecraft:blast_furnace`, `minecraft:anvil`, `minecraft:smoker`, chaminé de `minecraft:cobblestone` soltando
  partícula de fumaça) com um moinho de vento no telhado (pás de `minecraft:oak_fence`+`minecraft:oak_trapdoor`,
  giram por armature stand/estrutura animada ou só decorativas). Fica no centro da praça.
- **Iluminação:** quente — `minecraft:lantern` pendurados em arcos de `minecraft:oak_fence`, janelas com
  `minecraft:glowstone` atrás de `minecraft:stained_glass` laranja só nas casas habitadas à noite,
  `minecraft:campfire` na praça central (ponto de encontro/descanso, ecoa a "Fogueira" das expedições).
- **Partículas ambiente:** fumaça das chaminés (`minecraft:campfire_smoke_particle` reaproveitado), poeira de
  carvão perto da forja, folhas caindo se a vila nascer em bioma de floresta (ligado ao sistema de partículas
  de bioma do item 5 do roadmap 0.11).

## Roster de NPCs

### 1. Mercador — "Brom, o Forneiro" (veste do Mercador = base do Mercador do Santuário já existente)

- **Silhueta:** retângulo robusto com quebra de silhueta no chapéu de aba larga (alargamento horizontal no
  topo) e na mochila com panela (alargamento nas costas) — perfil reconhecível de qualquer ângulo.
- **Altura/proporção:** 1.0 (referência da raça), levemente mais largo nos ombros (mercador = fornido).
- **Camadas de roupa:** camisa de linho → avental de couro com bolso frontal → capa de lona curta nos ombros
  (não desce além da cintura, para não esconder o avental, que é a peça de identidade).
- **Acessórios:** chapéu de aba larga com fivela de latão, mochila de couro com panela de cobre amassada
  pendurada por corrente, lanterna acesa no cinto (emissivo só no vidro da lanterna), bolsa de moedas.
- **Paleta:** pele `#D7AA82`, linho `#C9BFA0`, couro do avental `#76523A` (sombra `#543A28`), capa `#6E5F42`,
  chapéu `#52381F`, acento saturado: fivela/latão `#C89A3C` (único toque de brilho metálico quente).
- **Rosto:** sobrancelhas grossas levemente franzidas (desconfiança), olhos castanhos `#5C3E28` com pupila
  `#201510`, sardas leves nas bochechas, boca fina quase reta (humor seco, não sorri fácil), barba rala por
  baixo do queixo.
- **Pose idle:** braços cruzados ou uma mão na cintura perto da bolsa de moedas, peso num pé só, olhando de
  lado para o visitante antes de encarar de frente — postura de "estou avaliando se vou te vender caro".
- **Box breakdown** (ref. 64 px altura): cabeça 14×14×14 · tronco 14×22×8 · braços 7×22×7 (×2) · pernas 8×24×8
  (×2) · chapéu-aba 24×2×24 sobre chapéu-topo 14×7×14 · mochila 10×16×6 nas costas · panela 7×2×5 pendurada ·
  avental 11×14×1 sobreposto ao tronco frontal · capa 15×18×2 nas costas, levemente solta (rotação leve no bone).
- **Notas de textura:** 64×64, ruído de linho horizontal fino, costuras visíveis no avental (linhas de 1 px a
  cada ~5 px), amassados na panela (manchas escuras irregulares simulando bater metal).

### 2. Mestre de Habilidades — "Ilda, a Cartógrafa" (ensina pergaminhos de escola Versátil/Físico)

- **Silhueta:** mais magra que o Mercador, quebra de silhueta pelo rolo de mapas enorme nas costas (cilindro
  de couro) e pelo cajado-bengala com bússola no topo.
- **Camadas:** blusa + colete acolchoado com muitos bolsos (itens de cartografia) + cachecol comprido que voa
  com o vento (2 bones, delay entre eles).
- **Acessórios:** óculos de latão (lentes como pequenos cubos translúcidos), tubo de mapas às costas, bússola
  de cobre na mão livre, tinta nos dedos (textura).
- **Paleta:** pele `#CB9B73`, colete `#4C5A48` (verde-oliva desbotado), cachecol `#9C3B2E` (único acento quente
  saturado — o "farol" visual dela em meio à vila marrom/verde), couro do tubo `#6B4A32`.
- **Rosto:** olhos atentos e levemente arregalados (curiosidade), ruga de concentração entre as sobrancelhas,
  cabelo preso para trás em rabo-de-cavalo bagunçado.
- **Pose idle:** segura o mapa aberto à frente do corpo, cabeça inclinada como quem lê; de vez em quando olha
  para o horizonte (gatilho de animação `look`).
- **Box breakdown:** cabeça 13×13×13 · tronco 13×21×7 · braços 6×21×6 · pernas 8×23×8 · tubo de mapas 5×16×5 nas
  costas em diagonal · cachecol 2 bones de 12×6×1 cada, sobrepostos, com pequena defasagem de fase na animação ·
  óculos 10×2×1 colado na face frontal da cabeça.
- **Notas de textura:** manchas de tinta (pixels isolados escuros) nas mãos e no colete; padrão xadrez sutil no
  cachecol.

### 3. Doador de Missões — "Joaquim, o Postigo" (porteiro/guia; entrega side-quests, ecoa o "placas/NPC guia" do 0.10)

- **Silhueta:** magro, corcunda leve de velhice, cajado alto que ultrapassa a cabeça em quase 1/3 da altura —
  quebra vertical de silhueta que o diferencia de todos os outros Herdeiros (eles são "largos", ele é "alto e
  fino").
- **Camadas:** manto comprido de viagem com capuz solto nas costas (não cobre a cabeça) + cinto cruzado com
  sino pequeno (toca som ambiente ocasional).
- **Acessórios:** cajado de carvalho com lanterna pendurada na ponta (farol do portão da vila à noite), prancheta
  de madeira presa ao cinto com a lista de recados.
- **Paleta:** pele `#C79B78` envelhecida (tom mais acinzentado), manto `#5B5244`, cinto `#3C3226`, acento:
  lanterna do cajado `#E8C878` emissivo (o único ponto de luz quente que se vê de longe, guiando o jogador até
  ele à noite).
- **Rosto:** rugas marcadas (3 linhas finas na testa), sobrancelhas brancas grossas, olhos semicerrados mas
  gentis, boca com leve sorriso torto.
- **Pose idle:** apoiado no cajado com as duas mãos, balanço lento de respiração, de vez em quando confere a
  prancheta.
- **Box breakdown:** cabeça 13×13×13 (levemente inclinada para frente, −8° fixo) · tronco 12×20×7 · braços
  6×20×6 · pernas 7×22×7 · cajado 2×34×2 (ultrapassa a cabeça) · lanterna-ponta 3×4×3 emissiva no topo do
  cajado · capuz-nas-costas 10×8×4 · prancheta 5×6×1 no cinto.
- **Notas de textura:** cabelo branco em mechas (ruído alto contraste), remendos visíveis no manto (retalhos de
  cor levemente diferente, 1–2 por lado, assimétricos).

### 4–5. Moradores (variações) — "Rosa, a Padeira" / "Bento, o Aprendiz de Ferreiro"

- **Rosa, a Padeira:** avental branco-farinha `#E8E0D0` sobre vestido `#8A6F4E`, mangas arregaçadas, farinha nas
  mãos e no rosto (pixels brancos espalhados sobre a pele `#D7AA82`), lenço na cabeça `#B23A3A` (acento). Pose
  idle: mexendo uma tigela imaginária, olhando para o forno. Box: igual ao Mercador mas sem mochila/chapéu;
  lenço 9×3×9 na cabeça; avental 11×12×1.
- **Bento, o Aprendiz:** mais jovem e magro, camisa suja de fuligem `#6B6358`, luva de couro só na mão
  dominante (assimetria), óculos de proteção erguidos na testa (acessório, não cobre os olhos). Pose idle:
  limpando as mãos num pano, olhando para a forja. Box: tronco 1 tamanho menor que adulto (0.9×), martelo
  pequeno preso ao cinto (4×6×2).

### 6. Guarda — "Capitã Aurélio" (nome existente em `defs.ts`)

- **Silhueta:** a mais "quadrada" da vila — ombreiras largas quebram a linha dos ombros, lança/alabarda vertical
  que ultrapassa a cabeça (eco do cajado do Postigo, mas mais grosso e com ponta metálica, não lanterna).
- **Camadas:** gibão de couro reforçado + peitoral de ferro simples (placa única, não armadura completa — a
  vila não é rica) + capa curta só no ombro dominante (assimetria clara: 1 ombro com capa, outro só a
  ombreira).
- **Acessórios:** escudo redondo de madeira com aro de ferro pendurado nas costas, elmo aberto (mostra o rosto),
  cinto com adaga.
- **Paleta:** couro `#5B4330`, peitoral `#9A9CA2` (ferro, sombra `#6B6D72`), capa `#5B2E2E` (acento vermelho
  apagado — cor da guarda da vila, reconhecível), pele `#C8946C`.
- **Rosto:** cicatriz fina sobre a sobrancelha esquerda, expressão neutra/alerta, olhos sempre voltados para o
  jogador quando ele entra na vila (prioridade alta no `behavior.look_at_player`).
- **Pose idle:** postura ereta, lança apoiada no chão junto ao pé, mão livre na cintura perto da adaga.
- **Box breakdown:** cabeça 14×14×14 + elmo aberto 15×8×15 (aro, sem cobrir o rosto) · tronco 15×22×9 · peitoral
  sobreposto 15×12×1 · braços 7×22×7, ombreira direita 9×5×9 maior que a esquerda 6×4×6 (assimetria) · pernas
  8×24×8 · lança 2×40×2 (ultrapassa a cabeça em ~12 px) · escudo 12×14×2 nas costas · capa só no ombro
  direito 8×10×1.
- **Notas de textura:** arranhões no peitoral de ferro (linhas claras finas), couro craquelado nas juntas.

## Animações compartilhadas (reaproveitar `npc.animation.json`)

`idle`, `walk`, `look`, `talk` já existem e servem; adicionar por NPC: `lantern_swing` (Postigo, Mercador),
`cloak_sway` (Guarda, Postigo) — já há suporte em `art_npcs.py` (`mantle_flutter`/`cloak_sway`/`lantern_swing`),
só falta usar nas poses certas.
