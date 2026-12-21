# Mudapeles — concept art

> Lore completa: `docs/RACAS.md` §3. Metamorfos da Selva-Que-Muda, cada um com uma "pele-mãe" (animal que o
> sonhou), vivem em bandos, acham os outros povos "duros demais". Fala rápida, sensorial, cheia de cheiros.

## Cultura (resumo para o modelador)

A única raça onde a roupa **é parte do corpo** — pelagem, chifres, máscaras de osso não são "vestidas", nasceram
ali. Linguagem visual: curvado para frente (postura animal, não ereta), assimetria orgânica (um chifre maior
que o outro, uma mancha de pelagem diferente), troféus de caça (dentes, ossos) em vez de joias.

## Arquitetura da vila — "Acampamento da Pele-Mãe"

**Footprint:** ~65×65 blocos, sempre dentro ou na borda de floresta densa/selva.

- **Paleta de blocos:** `minecraft:mangrove_roots` + `minecraft:jungle_log` (estruturas orgânicas, como se
  crescessem do chão), `minecraft:dirt_path` + `minecraft:mud` (chão batido do acampamento),
  `minecraft:bamboo_planks`/`minecraft:bamboo_mosaic` (totens e estruturas leves), `minecraft:bone_block`
  (totens de osso, âncora visual da raça), `minecraft:composter` + `minecraft:cauldron` (curtume — tingir
  couro), `minecraft:campfire` (central, cozinha comunitária), `minecraft:moss_block` +
  `minecraft:hanging_roots` (cobertura orgânica sobre as tendas).
- **Landmark:** o **Totem da Pele-Mãe**, uma coluna de `bone_block` + `jungle_log` de ~10 blocos, esculpida
  (construída) para lembrar o animal ancestral do bando local (varia por seed: raposa, lobo, urso, corvo —
  trocar o topo do totem por chifres/garras/penas conforme o tema sorteado), rodeado por peles penduradas secando.
- **Iluminação:** fogueiras baixas (`campfire`) espalhadas, sem lanternas/tochas penduradas — luz rasteira e
  quente, nunca em postes altos (eles não "erguem" luz, ficam perto do chão como os animais).
- **Partículas ambiente:** fumaça de curtume, penas/pelos soltos ao vento, vagalumes à noite (reforça bioma de
  floresta do item 5 do roadmap).

## Roster de NPCs

### 1. Mercador — "Rauk, Farejador-Chefe" (nome existente em `defs.ts`)

- **Silhueta:** corpo curvado para frente (rotação fixa de tronco +18° / cabeça −22°, já usada em
  `art_npcs.py`), chifres assimétricos (um maior, um menor) quebrando o topo da silhueta, cauda grossa visível
  por trás.
- **Camadas:** colete de couro cru sobre pelagem natural (não cobre tudo — pelagem aparece nos braços/pernas) +
  colar de dentes.
- **Acessórios:** chifres de veado (assimétricos), colar de dentes de animais caçados, braceletes de osso,
  bolsa de couro cru pendurada na cintura.
- **Paleta:** pelagem base `#705A3A` com mechas `#966A50`/`#44332A`, couro do colete `#5A4530`, acento: olhos
  âmbar `#D8A030` (quase felinos, brilho sutil — não emissivo forte, só um realce de pupila clara).
- **Rosto:** máscara óssea natural ao redor dos olhos (padrão `bone_mask` já em código), focinho curto, orelhas
  de animal nas laterais (não no topo), dentes levemente à mostra mesmo em repouso.
- **Pose idle:** farejando o ar (cabeça vira de leve para os lados em intervalos irregulares, não senoidal
  simples), peso nas 4 "patas" visuais mesmo sendo bípede (joelhos levemente flexionados).
- **Box breakdown:** cabeça 11×11×12 (focinho alongado) · chifre direito 2×7×2, chifre esquerdo 2×5×2
  (assimetria deliberada) · tronco curvado 13×16×8 · braços 6×16×7 · pernas 7×14×7 (curtas e grossas) · cauda 2
  segmentos 3×6×3 + 2×5×2 · orelhas 2×4×3 cada, angulada para fora · colar de dentes 9×2×1 no peito.
- **Notas de textura:** `fur_strokes` em toda a pelagem (traços claros/escuros simulando pelo), manchas
  irregulares (não um padrão repetitivo — pelagem real nunca é simétrica).

### 2. Mestre de Habilidades — "Kiva, Xamã de Ossos" (escola de Fé/Natureza)

- **Silhueta:** a mais "alta" do grupo (ainda curvada), cajado de osso com crânio pequeno de animal no topo —
  marco vertical reconhecível.
- **Camadas:** manto de penas e ossos sobre a pelagem (ritual, não utilitário como o Mercador).
- **Acessórios:** cajado-osso com crânio, colar de penas + presas, pintura ritual no rosto (riscos claros sobre
  a máscara óssea natural).
- **Paleta:** pelagem `#564430` mais escura que o Mercador, manto `#8C7040` com penas `#D8C8A0`, acento: pintura
  ritual `#4098C8` (azul — único toque de cor "não-natural" nela, marca de xamã).
- **Rosto:** olhos semicerrados num transe permanente, pintura azul em duas linhas verticais sob os olhos.
- **Pose idle:** balança o cajado ritmicamente junto ao corpo, cabeça baixa em "oração" constante.
- **Box breakdown:** cabeça 10×10×11 · tronco curvado 12×15×8 · braços 5×15×6 · pernas 6×13×6 · cajado 2×20×2
  com crânio 4×4×4 no topo · manto de penas 11×12×1 nas costas, borda irregular (`ragged_bottom`-like).

### 3. Doador de Missões — "Garrafunda, Contadora de Histórias"

- **Silhueta:** gestual — braços longos e muito expressivos (animação de `talk` exagerada), orelhas grandes de
  raposa que se movem (bone próprio animado, reagindo à "fala").
- **Camadas:** poucas roupas, muita pintura corporal contando histórias (símbolos na pele/pelagem).
- **Acessórios:** pulseiras de conchas que chacoalham, pena única grande presa no cabelo/pelagem da cabeça.
- **Paleta:** pelagem avermelhada `#8C5030` (tipo raposa), acento: símbolos de pintura `#E8D060` (ocre claro).
- **Pose idle:** gesticula constantemente (herda `talk` mas com amplitude 1.5× maior que o padrão), orelhas se
  movem independentemente dos gestos.
- **Box breakdown:** similar ao Mercador, orelhas maiores 3×6×4 com bone de animação própria (`ear_twitch`,
  rotação senoidal rápida e irregular).

### 4–5. Moradores — "Tsuli, Curtidora de Peles" / "Mohr, Rastreador do Bando"

- **Tsuli:** braços manchados de tinta de curtume (textura com respingos), avental curto de couro cru, pelagem
  cinza `#8C8C80`. Pose: esfregando uma pele imaginária entre as mãos.
- **Mohr:** o mais "feroz" visualmente — presas grandes à mostra, postura mais baixa/agachada que os outros,
  pelagem escura `#3C3228` com listras. Pose: agachado, cabeça baixa, sempre "rastreando" o chão.

### 6. Guarda — "Ossa, Guardiã da Garra"

- **Silhueta:** a mais ereta do grupo (ainda curvada, mas menos que os outros — ela "se impõe"), garras grandes
  nas mãos (extensão da pata, não luva) e chifres grandes e simétricos (única Mudapele com simetria nos
  chifres — ela "controla a forma" melhor que os outros, reforço de hierarquia).
- **Camadas:** placas de osso amarradas ao peito e ombros sobre a pelagem (armadura orgânica).
- **Acessórios:** garras ósseas nas mãos, chifres grandes, colar grosso de presas de predadores maiores.
- **Paleta:** pelagem `#302822` (quase preta), placas de osso `#D8D0B8`, acento: olhos vermelho-vivo `#D83030`
  emissivo fraco (ameaça).
- **Pose idle:** braços relaxados mas garras à mostra, cabeça erguida (diferente dos outros, que farejam para
  baixo) — ela vigia o horizonte, não o chão.
- **Box breakdown:** cabeça 11×11×12 + chifres grandes simétricos 3×9×3 cada · tronco 14×17×9 + placas de osso
  12×10×1 · braços 7×17×7 + garras 4×3×2 (3 pontas) · pernas 8×14×8 · colar 10×3×1.

## Animações extra

`tail_sway` (todos), `ear_twitch` (novo bone de orelha animado, rotação irregular curta), postura curvada fixa
já implementada (`body.rotation [18,0,0]` / `head.rotation [-22,0,0]`) — manter como marca registrada da raça
mesmo em poses de ataque/combate dos mobs relacionados.
