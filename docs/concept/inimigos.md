# Inimigos do Overworld — 0.11 "O Mundo Vivo"

> Complementa (não substitui) os mobs do Arquipélago (`addon/src/realm/mobs.ts`, `docs/DESIGN.md` §7.4). Estes
> são os inimigos que aparecem **fora** das Fendas: perto de vilarejos e estradas (bandidos), em ruínas/cultos
> (cultistas), em biomas específicos (bestas), guardando dungeons (mini-chefes) e no castelo em ruínas
> (chefe). Todos seguem a regra de telegrafia do §2.4 do DESIGN.md: **windup visível/sonoro → attack → recovery
> vulnerável**. Base vanilla sugerida entre parênteses, para reaproveitar hitbox/IA como já é feito em
> `art_mobs.py`/`mobs.ts`.

## Convenção de telegrafia (vale para todos os inimigos abaixo)

| Fase | Duração típica | O que mostra |
|---|---|---|
| **Windup** | 0,6–1,2 s | partícula de aviso no chão ou na arma + som de carga; cor da partícula = cor de acento do inimigo |
| **Attack** | 0,2–0,5 s | hitbox ativa, pico de velocidade de animação |
| **Recovery** | 0,4–1,0 s | pose "aberta" (sem guarda), inimigo 20–40% mais vulnerável a crítico/quebra de postura |

---

## Bandidos (perto de estradas, acampamentos, forte de bandidos)

### 1. Fação Bandido Raso (base: `minecraft:vindicator` reskin leve)
- **Papel:** combate corpo a corpo em grupo, fraco sozinho, perigoso em bando de 3–4.
- **Silhueta:** roupa esfarrapada em camadas (capa curta rasgada sobre colete de couro), lenço cobrindo o
  rosto, machadinha simples.
- **Paleta:** base `#5A4C3C`/`#3C342A`, acento: lenço `#8C2C2C` (identidade de facção — todo bandido raso usa a
  mesma cor de lenço, reconhecível à distância).
- **Box breakdown:** cabeça 13×13×13 · tronco 13×21×7 · braços 6×21×6 · pernas 7×23×7 · capa rasgada
  (`ragged_bottom`) 14×10×1 · machadinha 2×10×2 + lâmina 5×4×1.
- **Animações:** `idle` (postura desleixada, peso num pé), `walk`, `windup` (ergue o machado atrás da cabeça,
  partícula de poeira `#8C2C2C` no chão, 0,7s), `attack` (golpe diagonal, 0,25s), `hit` (recuo curto), `death`
  (cai de joelhos antes de tombar, 0,6s).

### 2. Bandido Arqueiro (base: `minecraft:pillager`)
- **Papel:** dano à distância, foge ao ser aproximado (kite).
- **Silhueta:** capuz baixo cobrindo os olhos, aljava grande nas costas, postura agachada ao mirar.
- **Paleta:** igual ao Raso + lenço `#8C2C2C`, arco em madeira escura `#4A3828`.
- **Box breakdown:** igual ao Raso, aljava 4×8×4 nas costas, capuz 14×6×14.
- **Animações:** `windup` = puxar a corda (0,8s, flecha visível tremendo na corda, som de tensão), `attack` =
  soltar (0,15s), `recovery` = recarregar próxima flecha (0,6s, vulnerável).

### 3. Capitão Bandido (mini-boss de forte — base: `minecraft:vindicator` reforçado)
- **Papel:** mini-chefe do Forte de Bandidos (ver `estruturas.md`), 2 fases simples.
- **Silhueta:** maior que os bandidos rasos, armadura remendada de peças roubadas de kits diferentes
  (deliberadamente "nada combina" — ele colecionou armadura de vítimas), capa vermelha mais longa e intacta
  (identidade de líder).
- **Paleta:** peças variadas `#6B6D72`/`#7A5C38`/`#3C3C40` (sugere saque misto), acento: capa `#A82C2C`
  saturada (maior e mais limpa que a dos subordinados — só ele tem direito a ela).
- **Box breakdown:** cabeça 14×14×14 · tronco 15×23×8 · braços 7×23×7 (braço direito com manopla maior,
  assimetria de "braço de guerra") · pernas 8×24×8 · capa longa 16×20×1 · espadão 3×20×3.
- **Telegrafia fase 1 (100–50%):** golpe giratório (windup: gira a espada sobre a cabeça 1s, partícula em
  círculo no chão no raio de alcance) · fase 2 (<50%): investida (windup: abaixa e trava postura 0,8s, dispara
  reto 6 blocos, atordoado 1s se acertar parede/errar = abertura grande de crítico).
- **Animações completas:** `idle`, `walk`, `windup_spin`, `attack_spin`, `windup_charge`, `attack_charge`,
  `hit`, `enrage` (transição de fase, 1 brado + flash de cor na capa), `death` (cai apoiado na espada, 1,2s).

---

## Cultistas (ruínas, criptas, torre de mago)

### 4. Cultista Iniciado (base: `minecraft:zombie_villager` ou `husk` reskin)
- **Papel:** dano mágico fraco em área, suporte (buffs em aliados próximos).
- **Silhueta:** túnica longa com capuz fundo (rosto quase invisível, só um brilho de olhos), símbolo bordado no
  peito (o mesmo símbolo do culto, repetido em todos os cultistas e na decoração da dungeon correspondente).
- **Paleta:** túnica `#3C2C44` (roxo escuro), símbolo `#B458D8` emissivo, pele cinzenta doentia `#8C8C90`.
- **Box breakdown:** cabeça 13×13×13 + capuz fundo 15×10×15 (cobre até o queixo) · tronco 14×22×7 · túnica
  longa até os pés (substitui pernas visíveis por 1 cone de tecido) 15×26×8 · símbolo 5×5×1 peito.
- **Animações:** `windup` = ergue os braços formando um círculo de runas no chão (1s, partículas roxas
  circulares), `attack` = pulso de dano em área (0,3s), `recovery` = cambaleia (0,5s).

### 5. Fanático com Adaga Ritual (base: `minecraft:vindicator`)
- **Papel:** dano corpo a corpo rápido, dash de aproximação.
- **Silhueta:** torso nu com símbolos cortados na pele (cicatrizes rituais, textura), adaga curva em cada mão.
- **Paleta:** pele pálida `#C8B8B0` com cortes `#8C2030`, calça escura `#2C2830`, acento: olhos injetados
  `#D83030` emissivo fraco.
- **Box breakdown:** cabeça 13×13×13 · tronco nu 13×21×7 (textura de cicatrizes) · braços 6×21×6 + 2 adagas
  2×8×1 · pernas 7×23×7.
- **Animações:** `windup` = dash-charge (abaixa, tremendo de ansiedade, 0,5s), `attack` = avanço rápido com
  duplo corte em X (0,3s), `recovery` = aberto de guarda por estar "extasiado" (0,8s, grande janela de punição).

### 6. Clériga Corrompida (mini-boss de cripta/templo — base: `minecraft:evoker`)
- **Papel:** mini-chefe de dungeon, invoca 2 Cultistas Iniciados, tem escudo de runas.
- **Silhueta:** véu comprido cobrindo o rosto todo, báculo com cristal negro flutuante na ponta, mantos em 3
  camadas (a mais exagerada dos inimigos — reforça "chefe menor").
- **Paleta:** manto `#2C2032` → `#1C1420`, acento: cristal do báculo `#D850FF` emissivo pulsante, runas no chão
  da arena da mesma cor.
- **Box breakdown:** cabeça+véu 14×18×14 (véu desce até o peito) · tronco 14×22×8 · mantos 3 bones (A 15×12×1,
  B 13×14×1, C 11×16×1, cada um com fase de animação diferente) · báculo 2×24×2 + cristal 4×4×4 flutuando 2px
  acima da ponta.
- **Telegrafia:** fase única com 3 ataques alternados — (a) **Chuva de Espinhos de Sombra** (windup: báculo
  brilha forte 1s, marca 3 círculos no chão, caem espinhos após 1,2s); (b) **Invocação** (windup: gira o báculo,
  2 Cultistas sobem do chão em 1,5s, ela fica com escudo/resistência enquanto eles vivem); (c) **Lança Sombria**
  (windup curto 0,5s, projétil rápido em linha reta, alto dano single-target).
- **Animações:** `idle`, `float_idle` (ela paira 3px acima do chão, como o Feérico, reforçando "não é mais
  totalmente humana"), `windup_spikes`, `attack_spikes`, `windup_summon`, `cast_summon`, `windup_lance`,
  `attack_lance`, `hit`, `death` (o véu se desfaz em partículas antes do corpo cair, 1,5s).

---

## Bestas por bioma

### 7. Alcateia de Sombra — floresta escura/bioma frio (base: `minecraft:wolf` corrompido)
- **Papel:** emboscada em grupo (2–3), cerca o jogador.
- **Silhueta:** pelagem rala mostrando costelas em pontos, olhos múltiplos pequenos emissivos (errado/inquietante
  de propósito), cauda quebrada/torta (assimetria de "amaldiçoado").
- **Paleta:** pelagem `#302C30`/`#1C1A1E`, acento: olhos `#8CFFD8` emissivos (verde-ciano, contra a tendência
  "vermelho = perigo" — aqui o estranho é o frio).
- **Box breakdown:** corpo quadrúpede baixo 14×8×22 · cabeça 8×8×10 · 4 patas 4×8×4 · cauda quebrada em 2
  segmentos com ângulo fixo torto.
- **Animações:** `idle`, `prowl` (rosnar, patas baixas), `windup` = abaixa e trava o olhar (0,5s, 1 só, os
  outros da alcateia sincronizam o ataque com ele), `attack` = salto mordida (0,25s), `recovery` = rola no chão
  se errar (0,6s, bem exposto).

### 8. Verme-das-Dunas — deserto (base: `minecraft:silverfish` escalado ou entidade customizada grande)
- **Papel:** emboscada por baixo da areia, dano em área ao emergir.
- **Silhueta:** segmentado (3–4 anéis de tamanho decrescente), boca circular com "dentes" ao redor (quebra de
  silhueta radial, única entre os inimigos — todo o resto é bípede/quadrúpede).
- **Paleta:** `#C8A868`/`#8C7040`, acento: interior da boca `#D83030` (só visível no ataque, reforça o susto).
- **Box breakdown:** 4 segmentos cilíndricos (octógonos de cubos) decrescendo de 10×10×10 até 4×4×4 · anel de
  dentes 1×2×1 ×8 ao redor da boca do segmento maior.
- **Animações:** `buried` (só uma saliência na areia + partícula de poeira), `windup` = emerge (0,8s, tremor de
  areia visível antes), `attack` = mordida em área ao redor (0,3s), `recovery` = enterra de novo (1s, vulnerável
  enquanto não se enterrou).

### 9. Urso-Musgo — pântano/floresta úmida (base: `minecraft:polar_bear`/`ravager` reskin)
- **Papel:** tanque de área, golpe que derruba.
- **Silhueta:** corpo coberto de musgo e cogumelos crescendo nas costas (ele "é parte do bioma"), garras
  enormes.
- **Paleta:** pelagem `#4C4034`, musgo `#5C8450`, acento: cogumelos nas costas `#D8905C` (pontos de cor quente
  espalhados, pequenos).
- **Box breakdown:** corpo quadrúpede grande 20×16×28 · cabeça 12×12×14 · garras 6×4×8 ×4 · cogumelos nas
  costas 2×3×2 ×5 espalhados.
- **Animações:** `windup` = ergue-se nas patas traseiras (1s, ruge, partícula de musgo caindo), `attack` =
  pancada dupla das garras no chão em área frontal (0,4s), `recovery` = cambaleia de volta às 4 patas (0,8s).

---

## Mini-chefes de dungeon (1 por tema de bioma — ver `estruturas.md`)

### 10. Guardião de Gelo — cripta de neve (já coberto em parte por "Clériga" como template de mini-boss;
aqui a variante de bioma gelado)
- **Papel:** controla área com gelo, quebra postura com investida.
- **Silhueta:** armadura de gelo rachado sobre corpo humanoide maciço, lança de gelo que se regenera.
- **Paleta:** gelo `#B8E0F0` (translúcido, alpha ~210), rachaduras `#5C90A8`, acento: núcleo interno
  `#2CC8FF` emissivo visível através das rachaduras.
- **Telegrafia:** windup = crava a lança no chão (1s, gelo se espalha em cone visível antes de ativar),
  attack = cone de dano + lentidão, recovery = lança presa no chão 1s (quebrável = postura).
- **Animações:** `idle`, `walk` (deixa rastro de gelo fino), `windup_cone`, `attack_cone`, `hit`, `death`
  (racha inteiro e desaba em blocos de gelo, 1,3s).

### 11. Devorador da Selva — templo da selva
- **Papel:** emboscada com lianas, puxa o jogador para perto.
- **Silhueta:** metade planta metade besta, boca-flor no lugar da cabeça (quebra radical de silhueta
  humanoide).
- **Paleta:** `#2C5030`/`#1C3420`, acento: interior da boca-flor `#D83050` saturado (só visível aberta).
- **Telegrafia:** windup = lança lianas (0,9s, partículas verdes rastreando o alvo), attack = puxão + mordida,
  recovery = boca-flor fica aberta e vulnerável 1s.

---

## Chefe de castelo (castelo em ruínas, item 6 do roadmap 0.11)

### 12. O Rei Sitiado — chefe do Castelo em Ruínas
- **Papel:** chefe de 3 fases (paralelo a Zéfira, mas tema "rei morto-vivo que não aceitou perder o trono").
- **Silhueta:** coroa torta (quebrada, pendendo para um lado — assimetria de lore: ele perdeu a cabeça
  metaforicamente), manto real em farrapos (múltiplas camadas rasgadas, a peça mais trabalhada de todo o
  roster), espada quebrada na metade (lore: usa o coto da lâmina, mais um gancho de ferro na outra mão).
- **Paleta:** manto `#5C1C2C` (vinho, realeza decadente) com dourado desbotado `#8C7838` (não brilha mais —
  contraste proposital com o ouro vivo dos Ventanos), acento: olhos `#D8D8E0` vazios/brancos emissivos fracos
  (morto-vivo, sem cor viva nenhuma — ele é "a ausência de Vibrant Visuals" no meio do roster, para parecer
  genuinamente morto).
- **Box breakdown:** cabeça 14×14×14 + coroa torta 12×5×12 (ângulo fixo −15° no bone) · tronco 16×24×9 · manto
  real 4 camadas (16×22×1, 14×20×1, 12×18×1, 10×14×1, cada uma com fase de animação própria e borda
  `ragged_bottom`) · braço direito com coto de espada 3×16×3 · braço esquerdo com gancho 2×6×2.
- **Fases e telegrafia:**
  - **Fase I — O Trono Lembrado (100–66%):** golpe de espada quebrada (windup 0,6s, brilho fraco na lâmina
    partida) + "Ordem ao Exército" (invoca 2 Bandidos Rasos, fica com Resistência até morrerem).
  - **Fase II — A Coroa Racha (66–33%):** + **Grito do Rei** (windup: ergue a cabeça, coroa cai de vez por 1
    tick visual, 1s de aviso sonoro grave) — atordoa quem estiver de frente dele num cone de 90°, cega quem
    acertado (poeira dourada da coroa quebrando).
  - **Fase III — O Castelo Cai (33–0%):** + **Investida do Trono** (windup 1s, corre em linha reta puxando
    destroços atrás de si — partícula de pedra se arrastando), e pilares da sala caem periodicamente (telegrafia:
    rachadura no teto 1,5s antes).
- **Animações completas:** `idle`, `walk`, `windup_slash`, `attack_slash`, `windup_summon`, `cast_summon`,
  `windup_shout`, `attack_shout` (recovery mais longo que os outros golpes: 1,4s, abertura grande para dano em
  grupo), `windup_charge`, `attack_charge`, `enrage_phase2`, `enrage_phase3`, `hit`, `death` (ajoelha, a coroa
  rola para longe antes do corpo desfazer em poeira de pedra, 2s — câmera/HUD pode segurar nesse frame como já
  acontece com bosses nativos).
