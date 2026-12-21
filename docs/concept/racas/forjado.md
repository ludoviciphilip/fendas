# Forjados — concept art

> Lore completa: `docs/RACAS.md` §6. Construtos de pedra/cobre/cristal feitos pelos Ventanos para guardar a
> prisão de Zéfira; ganharam alma por acidente quando ela acordou. Fala literal, curiosa, solene.

## Cultura (resumo para o modelador)

A raça mais "maciça e geométrica" das seis — propositalmente a que menos parece humana, reforçando que são
construtos. Linguagem visual: placas retas com costuras visíveis (não pele, não pano — **placas aparafusadas**),
núcleo de cristal como único ponto de vida/emoção visível, musgo crescendo nas juntas (tempo passando sobre um
corpo que não envelhece como carne).

## Arquitetura da vila — "Oficina de Cobre Viva"

**Footprint:** ~70×70 blocos, de preferência perto de montanha/caverna de minério (ecoa a Mina Flutuante/Forja
Desperta do Arquipélago).

- **Paleta de blocos:** `minecraft:copper_block` + `minecraft:exposed_copper` + `minecraft:weathered_copper` +
  `minecraft:oxidized_copper` (gradiente de oxidação = passagem do tempo, usar os 4 estágios lado a lado nos
  prédios para dar textura real sem precisar de mais blocos), `minecraft:cut_copper_stairs`/`_slab` (telhados
  engrenados), `minecraft:copper_bulb`/`minecraft:lit_copper_bulb` (iluminação temática — pisca como engrenagem
  "respirando"), `minecraft:deepslate` + `minecraft:polished_deepslate` (fundações pesadas),
  `minecraft:blast_furnace` + `minecraft:smoker` (oficina), `minecraft:moss_block` (nas juntas mais antigas).
- **Landmark:** o **Coração da Oficina**, uma fornalha central de `blast_furnace` rodeada por um anel de
  `copper_bulb` que "pulsa" (liga/desliga em ciclo lento, simulando o Coração de Brisa coletivo da vila),
  engrenagens decorativas gigantes (`cut_copper` com formato de roda, giram lentamente via estrutura animada).
- **Iluminação:** `copper_bulb`/`lit_copper_bulb` (verde-cobre quente) + `redstone_lamp` em pontos de trabalho —
  a única vila com luz que "pisca" ritmicamente em vez de constante, reforça "máquina viva".
- **Partículas ambiente:** faíscas de forja, vapor dos fornos, musgo brotando visível (partícula de crescimento
  lenta), zumbido grave de fundo (som, não partícula, mas vale registrar).

## Roster de NPCs

### 1. Mercador — "Unidade Brosk, Ferreiro de Cobre" (nome existente em `defs.ts`)

- **Silhueta:** a mais larga/maciça das seis (corpo 1.18 altura mas tronco 0.46 da altura — quase um cubo
  andante), cabeça pequena desproporcional ao corpo (reforça "construto", não humano).
- **Camadas:** sem "roupa" — placas de pedra com veios de cobre soldadas diretamente ao corpo; variação visual
  vem de quais placas têm cobre exposto vs. oxidado.
- **Acessórios:** avental de couro grosso por cima das placas (função, não decoração — ele é ferreiro),
  martelo enorme preso às costas, núcleo de cristal azul no peito (`crystal_core`, já em código).
- **Paleta:** pedra `#787A80`, cobre exposto `#9A7858` → oxidado `#4A8C70` (gradiente, mesma peça em 2 tons),
  acento único: núcleo `#6EC3FF` emissivo pulsante (o "coração" — ponto focal absoluto da silhueta, sempre no
  centro do peito).
- **Rosto:** olhos = fenda horizontal emissiva (`eyes_overlay`), boca = fenda reta sem movimento (ele "fala"
  sem expressão facial humana — a expressividade vem do pulso do núcleo, mais rápido quando "animado").
- **Pose idle:** parado quase imóvel (menor amplitude de idle entre todas as raças — ele não "respira"), só o
  núcleo pulsa; de vez em quando inclina a cabeça com um leve ranger (efeito sonoro) ao notar o jogador.
- **Box breakdown** (escala 1.18×, tronco bem largo): cabeça 11×11×11 (pequena) · tronco 16×20×9 · braços
  7×18×7 (grossos) · pernas 7×16×7 · núcleo 5×5×2 no centro do peito, emissivo · avental 11×12×1 ·
  martelo 4×14×4 nas costas · ombreiras extras 3×4×7 cada lado (placas adicionais, reforçam largura).
- **Notas de textura:** `plate_seams` (já em código) em todas as faces — costuras visíveis formando grade,
  `moss_patches` nos ombros (sinal de idade/tempo).

### 2. Mestre de Habilidades — "Vigília, Arquivista de Runas" (escola de Defesa/Fé)

- **Silhueta:** mais alto que o Mercador mas menos largo — "torre fina" entre os Forjados, cabeça com runas
  gravadas visíveis (ele "estuda", carrega conhecimento na própria superfície).
- **Camadas:** sem roupa, mas com placas decoradas por runas entalhadas (`rune_marks`) em vez de lisas.
- **Acessórios:** tábua de runas flutuante presa a um braço mecânico pequeno nas costas (um "livro" que ele
  consulta), núcleo menor e mais fraco (ele é mais "mente" que "força").
- **Paleta:** pedra `#6C6E74` mais escura/polida que o Mercador, runas `#C8E6FF` emissivas espalhadas por todo o
  corpo (não só o peito — ele é "coberto de conhecimento").
- **Rosto:** olhos = 2 pontos emissivos pequenos (mais "pensativo" que a fenda larga do Mercador).
- **Pose idle:** cabeça levemente inclinada como quem lê, braço mecânico das costas gesticula sutilmente (bone
  próprio com rotação lenta, como se virasse páginas).
- **Box breakdown:** cabeça 10×10×10 · tronco 13×19×8 · braços 6×17×6 · pernas 6×15×6 · tábua de runas 6×8×1
  flutuando a 2 px do braço mecânico 2×10×2 nas costas · núcleo 3×3×2 (menor, pulso mais lento).

### 3. Doador de Missões — "Crisol, Arauto da Forja" (passa recados/trabalhos da oficina)

- **Silhueta:** braços desproporcionalmente longos (alcançam quase o joelho) — ele "estica" para pegar
  ferramentas, visual de operário de linha de montagem.
- **Camadas:** sem roupa, placas simples, sem adornos — o mais "utilitário" visualmente do grupo.
- **Acessórios:** gancho articulado numa mão no lugar de dedos finos (funcional, não decorativo), lista de
  tarefas numa placa de cobre presa ao peito.
- **Paleta:** padrão, acento: núcleo levemente amarelado `#FFD27A` (único Forjado com núcleo quente em vez de
  azul-frio — ele "trabalha", calor em vez de contemplação).
- **Pose idle:** braços pendendo mais longos que o padrão, cabeça virando em compasso mecânico regular (não
  orgânico — movimento em "passos" discretos, não senoidal contínuo).
- **Box breakdown:** cabeça 10×10×10 · tronco 13×18×8 · braços 6×22×6 (mais longos que o padrão) com gancho
  3×4×3 na ponta de um deles · pernas 6×15×6 · placa de tarefas 5×6×1 no peito · núcleo 4×4×2 amarelo.

### 4–5. Moradores — "Ressoa, Minerador Ressonante" / "Bigorna, Estudante de Sentimentos"

- **Ressoa:** coberto de picareta/ferramentas de mineração soldadas ao corpo, musgo mais intenso (fica mais
  tempo em cavernas). Pose: sempre com a cabeça baixa, "escutando" o som da pedra (lore: Ressonância).
- **Bigorna:** o mais "curioso" visualmente — cabeça vira constantemente para objetos ao redor (amplitude de
  `look_at_player`/`random_look_around` maior), núcleo pulsa em padrão irregular (ele está "sentindo" algo
  novo a cada momento, reforço de lore "ainda descobrindo o que é querer coisas").

### 6. Guarda — "Guarda Orvan, Sentinela de Pedra" (nome existente em `defs.ts`; não confundir com o mob
  "Sentinela de Pedra" do Arquipélago — aqui é o Forjado-guarda da vila, reaproveitar linguagem visual similar
  por serem da mesma origem/fabricante)

- **Silhueta:** o mais alto e largo de todos os NPCs de todas as raças — propositalmente a "muralha" visual da
  0.11, ombros mais largos que a própria altura da cabeça somada 2×.
- **Camadas:** placas de pedra reforçadas (mais grossas, menos cobre exposto — "blindado"), escudo de pedra
  maciço embutido num braço (não empunhado — parte do corpo).
- **Acessórios:** escudo-braço, núcleo protegido por grade de cobre (menos visível que nos outros — ele "esconde
  o próprio coração", detalhe de lore: guardas mais antigos, mais desconfiados).
- **Paleta:** pedra escura `#585A60`, grade protetora `#3C3E42` sobre o núcleo (brilho `#6EC3FF` só visível em
  frestas finas da grade — acento quase escondido, precisa o jogador chegar perto para ver).
- **Pose idle:** completamente imóvel, braço-escudo sempre erguido na diagonal protetora, só vira a cabeça (sem
  mover o corpo) ao detectar o jogador.
- **Box breakdown:** cabeça 12×12×12 · tronco 18×22×10 · braço direito normal 8×20×8 · braço-escudo esquerdo
  12×18×4 (achatado, maciço) · pernas 8×17×8 · núcleo 4×4×2 atrás de grade 6×6×1 · placas extras nos ombros
  4×5×10 cada.

## Animações extra

`core_pulse` (já existe — variar velocidade/cor por NPC conforme personalidade: rápido=emocionado,
lento=sereno, irregular=confuso/curioso), movimento geral mais "mecânico" (menos amplitude senoidal orgânica,
mais passos discretos — ajustar curva de `idle`/`walk` para esta raça especificamente, diferente do humano
padrão usado pelas outras 5).
