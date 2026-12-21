# Bestiário do Arquipélago Celeste — concept art (21/12)

> Substitui os mobs vanilla-com-textura do Reino I (`gaivoto`=phantom, `sentinela`=husk, `andarilho`=vindicator,
> `arqueiro_partido`=stray, `enxame`=cave_spider — ver `addon/src/realm/mobs.ts`) por um elenco próprio, desenhado
> no mesmo padrão do **Brisante** e da **Zéfira** (`addon/scripts/art_mobs.py`): silhueta quebrada, 2+ camadas,
> 1 acento saturado por criatura, olhos/núcleo emissivos, rosto quando fizer sentido (§2.5 de `README.md`: "o
> brilho é reserva para 'isso não é humano' ou 'isso está prestes a te acertar'"). Segue a convenção de
> telegrafia do §2.4 do `DESIGN.md` e o formato de `inimigos.md`. Mantém compatibilidade de base/hitbox com
> `addon/src/realm/mobs.ts` — cada criatura nova aponta para a entidade vanilla que hoje ocupa aquele papel, só
> muda o visual (como já faz o Brisante custom sobre `minecraft:breeze`).
>
> **Paleta-mãe do Reino** (herdada de Zéfira/Brisante, ver `art_mobs.py`): branco-céu `#ECF3FA` (SKY_WHITE),
> tempestade `#3A5684`/`#22365C` (STORM_BLUE/STORM_BLUE_D), ciano-brilho `#78F0FF` (CYAN_GLOW), ouro `#F2D15C`
> (GOLD), mármore cinza `#8E949C`/`#60656E` (STONE/STONE_D), bronze `#A87E46`/`#78582F` (BRONZE/BRONZE_D),
> pena-cinza `#C6CDD6`/`#5A606C` (GULL_GREY/GULL_DARK). Cada ilha adiciona **um** acento próprio em cima dessa
> base: Ninho = branco-pena + relâmpago, Mina = mármore/cristal + rachadura dourada, Colmeias = âmbar-mel
> `#E8A23C`/`#8C5A1E` sobre cristal violeta `#C77FE8`.

## Convenção (igual a `inimigos.md`)
Windup (0,6–1,2 s, partícula/som de aviso na cor de acento) → attack (0,2–0,5 s, hitbox ativa) → recovery
(0,4–1,0 s, 20–40% mais vulnerável). Afixos de Nomeado disponíveis hoje: `veloz`, `blindado`, `vampírico`,
`explosivo`, `invocador` (ver `AFFIXES` em `mobs.ts`).

---

## Ilha: Ninho Partido (falésias, ninhos gigantes, penas)

### 1. Gralha-Tempestade — comum (substitui `gaivoto` / `minecraft:phantom`)
- **Lore:** gaivotas que nunca pousam desde que a tempestade de Zéfira prendeu o céu nesta ilha; voam em
  círculos cada vez mais apertados, como se estivessem presas numa corrente invisível.
- **Silhueta:** corpo de ave magro e comprido, pescoço torto para trás (quebra de silhueta: nunca alinhado com
  o corpo), 3 penas de cauda assimétricas (1 mais longa que as outras 2), garras abertas.
- **Escala:** 0,9× jogador (envergadura ~1,6 blocos).
- **Paleta:** base `#C6CDD6` (GULL_GREY) → sombra `#5A606C` (GULL_DARK), acento: olhos e pontas das penas
  primárias `#78F0FF` (CYAN_GLOW) emissivo fraco — "ela está presa no vento, por isso brilha".
- **Face/olhos:** sem rosto desenhado (ave), mas 2 pontos emissivos ciano no lugar dos olhos, visíveis mesmo de
  longe contra o céu — único ponto de luz da silhueta.
- **Box breakdown** (textura ref. 64 px): corpo 6×5×12 · pescoço torto 3×6×3 (ângulo fixo 25° pra trás) ·
  cabeça 4×4×5 · bico 2×1×3 · 2 asas 10×1×6 (plano, leque de 3 penas por asa, `feather_rows`) · cauda 3 penas
  assimétricas 2×1×5/4/3 · patas finas 1×3×1 ×2.
- **Combate:** mergulho em rasante (igual à tabela do `DESIGN.md` §7.4). **Windup** 0,7 s: grito agudo + sombra
  crescente no chão do alvo. **Attack** 0,25 s: investida reta, empurra. **Recovery** 0,6 s: sobe batendo asa
  desajeitada, exposta a flecha/crítico.
- **Animações:** `idle` (paira batendo asa devagar, pescoço se contorcendo), `glide`, `windup_dive` (prende as
  asas, pescoço se endireita por 1 tick — único momento "normal" dela), `attack_dive`, `recovery_climb`, `hit`,
  `death` (penas se soltam em espiral antes do corpo cair, 0,8 s).
- **Nomeado:** combina bem com `veloz` (mergulhos ainda mais rápidos) e `invocador` (chama mais Gralhas).
- **Drops:** Pena Celeste 45% (1–2); Nomeado: + Selo do Vento garantido, Cristal de Brisa 20%.

### 2. Harpia do Penhasco — elite (nova; ocupa o nicho de combate corpo-a-corpo aéreo do Ninho)
- **Lore:** o que sobrou dos Ventanos que tentaram escalar o Ninho antes da fundação do Santuário — a tempestade
  não os matou, torceu. Metade humanoide, metade ave-de-rapina, guarda os picos mais altos.
- **Silhueta:** torso humanoide ereto sobre pernas de ave invertidas (joelho pra trás — quebra radical,
  diferente de tudo no roster atual), 1 asa grande funcional nas costas + 1 braço humano com garra de pedra
  (assimetria de "metade transformação"), crista de penas na cabeça.
- **Escala:** 1,1× jogador.
- **Paleta:** pele/penas `#8E949C` (STONE) com manchas `#C6CDD6`, acento: crista e garra `#F2D15C` (GOLD)
  — "o ouro dos Ventanos que ela já foi" — único elemento quente na silhueta fria.
- **Face/olhos:** rosto quase humano, mas sem boca — só uma fenda; olhos `#78F0FF` emissivos sem pupila (não é
  mais gente). Rosto pintado de frente, igual à convenção de Zéfira (`face_paint`), só que sem blush/batom.
- **Box breakdown:** cabeça 6×6×6 + crista 2×4×1 ×3 (leque) · tronco 7×10×5 · asa funcional (3 bones: covertura
  5×7×1, secundária 6×8×1, primárias em leque 4 penas) só do lado esquerdo · braço direito humano 3×9×3 + garra
  de pedra 4×3×5 · braço esquerdo atrofiado sob a asa 2×6×2 · pernas de ave invertidas 3×10×3 ×2 + garras 5×2×6.
- **Combate:** golpes de garra em grupo de 2 + mergulho de garra única.
  - **Garra Dupla** (windup 0,6 s: ergue os 2 membros, brilho dourado na garra de pedra; attack 0,3 s: 2 cortes
    em X; recovery 0,5 s: aberta de guarda).
  - **Investida Aérea** (só se o alvo estiver a 6+ blocos: windup 0,9 s: sobe e trava mirando, grito; attack
    0,3 s: mergulho reto com a garra; recovery 1 s: presa no chão se errar, grande janela de crítico).
- **Animações:** `idle`, `perch_idle` (pousada numa borda, cabeça virando), `glide`, `windup_claw`,
  `attack_claw`, `windup_dive`, `attack_dive`, `hit`, `death` (a asa se abre uma última vez antes de dobrar,
  1 s).
- **Nomeado:** base ideal para `blindado` (garra de pedra já sugere isso) e `vampírico` (rasga para se curar).
- **Drops:** Pena Celeste 50% (1–3), Cristal de Brisa 15%; Nomeado: Selo do Vento garantido.

### 3. Matriarca do Ninho — mini-boss do Ninho Partido (nova)
- **Lore:** a maior das Gralhas-Tempestade nunca aprendeu a voar direito — cresceu grande demais, presa ao
  ninho mais alto da ilha, e ataca tudo que se aproxima dos ovos.
- **Silhueta:** corpo de ave gigante, mas **sem voar de verdade** (asas grandes demais para o próprio peso —
  ironia visual), pescoço grosso com golas de penas eriçadas, uma perna com garra quebrada (assimetria de
  lore: ficou presa tentando proteger o ninho uma vez).
- **Escala:** 2,2× jogador (tamanho de `ravager`).
- **Paleta:** base `#C6CDD6`/`#5A606C` igual à Gralha (identidade de família), acento: gola de penas eriçadas e
  olhos `#78F0FF` emissivo forte (pulsa mais rápido conforme perde vida — telegrafia de fase).
- **Face/olhos:** olhos grandes emissivos ciano, sem resto de rosto — a escala e a gola fazem o trabalho de
  intimidar.
- **Box breakdown:** corpo 14×12×22 · pescoço grosso 6×8×6 · gola de penas eriçadas 10×6×1 ×8 ao redor do
  pescoço (quebra de silhueta radial, única no roster aéreo) · cabeça 8×8×9 · bico 4×2×6 · 2 asas grandes
  16×2×12 (não funcionais em voo, só batem) · 2 pernas 6×14×6 (direita com garra quebrada em ângulo torto) +
  garras 8×3×10.
- **Telegrafia (fase única, 2 ataques alternados):**
  - **Investida de Bico** (windup 0,8 s: abaixa o pescoço, gola eriça e brilha; attack 0,35 s: bicada reta que
    atordoa; recovery 0,9 s: pescoço preso no chão, bem exposta).
  - **Tempestade de Penas** (windup 1 s: bate as asas gigantes no lugar, partículas brancas em círculo
    crescente; attack 0,4 s: dano em área 5 blocos + empurra para a borda da ilha — perigoso perto do vazio;
    recovery 1,2 s: ofegante, parada).
  - **Enrage (<40% vida):** olhos pulsam mais rápido, +20% velocidade de ataque, chama 2 Gralhas-Tempestade do
    ninho ao fundo.
- **Animações:** `idle` (protege o ninho, olha ao redor), `windup_peck`, `attack_peck`, `windup_wingstorm`,
  `attack_wingstorm`, `enrage` (brado + flash na gola), `hit`, `death` (desaba sobre o próprio ninho, ovos
  rolam, 1,5 s).
- **Nomeado:** não vira Nomeado comum (é mini-boss único da ilha, como a Clériga/Guardião em `inimigos.md`) —
  mas pode receber afixo fixo de evento (`blindado` em "Fúria da Matriarca").
- **Drops:** 3–5 Pena Celeste, 1–2 Cristal de Brisa, Selo do Vento garantido (100%), chance de **Ovo Celeste**
  (item decorativo/reliquiário — ver `estruturas.md` para o padrão de drop único de mini-boss).

---

## Ilha: Mina Flutuante (túneis, veios, trilhos, mármore e cristal)

### 4. Sentinela de Mármore — comum (substitui `sentinela` / `minecraft:husk`)
- **Lore:** estátuas de guarda da civilização que escavou a Mina antes do Arquipélago virar ilhas — ainda de
  pé, ainda "vigiando" minério que não tem mais dono.
- **Silhueta:** humanoide maciço e quadrado, rachaduras douradas no mármore (nunca simétricas: mais rachaduras
  de um lado, como se tivesse levado um golpe real há séculos), sem pescoço (cabeça direto no tronco — read
  "bloco de pedra", não "pessoa").
- **Escala:** 1,15× jogador.
- **Paleta:** mármore `#8E949C`/`#60656E` (STONE/STONE_D), acento: rachaduras e olhos `#F2D15C` (GOLD)
  emissivo — "o ouro é a energia que ainda a mantém de pé".
- **Face/olhos:** sem rosto — 2 fendas retangulares na cabeça com brilho dourado constante (não pisca; só pisca
  mais rápido no windup, telegrafia).
- **Box breakdown:** cabeça+tronco fundidos 13×16×11 · rachadura diagonal no peito (textura, não geometria) ·
  ombreira assimétrica esquerda maior 6×5×6 · braços 6×18×6 (direito com punho maior — "braço de quebrar
  pedra") · pernas curtas e grossas 7×14×7 ×2 · base de pedestal nos pés 9×2×9 (nunca "anda normal", arrasta).
- **Combate:** tanque lento de área (igual à tabela §7.4 do `DESIGN.md`).
  - **Esmagar** (windup 0,9 s: ergue os 2 braços, fendas dos olhos piscam rápido, pó dourado cai do teto da
    mina perto; attack 0,3 s: pancada dupla em área 3 blocos; recovery 0,8 s: braços presos no chão).
- **Animações:** `idle` (estática, só as fendas piscando devagar), `walk` (arrasta o pedestal da base),
  `windup_slam`, `attack_slam`, `hit`, `death` (racha ao meio e desaba em blocos de mármore, 1 s).
- **Nomeado:** ótima base para `blindado` (já é tanque) e `explosivo` (racha e estilhaça mármore ao morrer).
- **Drops:** Pena Celeste 35% (1–2), Ferro 30% (1–2) — mantém o drop de ferro atual (ela "guarda" minério).

### 5. Atirador de Quartzo — comum/ranged (substitui `arqueiro_partido` / `minecraft:stray`)
- **Lore:** fragmentos menores da mesma civilização, moldados em quartzo translúcido — disparam estilhaços de
  cristal em vez de flechas, e recuam para as sombras dos túneis entre um tiro e outro.
- **Silhueta:** mais esguio e anguloso que a Sentinela (irmã de material, não de proporção), um braço terminado
  em lâmina-arco de cristal em vez de mão (quebra de silhueta: não tem "arco" separado, o braço É o arco).
- **Escala:** 0,95× jogador.
- **Paleta:** quartzo translúcido `#D7E6F0` (alpha ~220) com veios `#8E949C`, acento: núcleo do peito e o
  "arco" de braço `#78F0FF` (CYAN_GLOW) emissivo pulsante — carrega e dispara.
- **Face/olhos:** rosto facetado simples (poucos planos, tipo gema lapidada), 1 olho central emissivo ciano
  (assimetria: só 1 olho, não 2 — "não precisa ver dos dois lados, só mirar").
- **Box breakdown:** cabeça facetada 6×7×6 · tronco translúcido 7×12×5 com núcleo visível 2×2×2 no peito · braço
  esquerdo normal 4×11×4 · braço direito = arco de cristal (3 segmentos articulados 2×6×2 formando curva) ·
  pernas finas 4×12×4 ×2.
- **Combate:** kite clássico (foge ao ser aproximado, igual ao Bandido Arqueiro de `inimigos.md`).
  - **windup** 0,8 s: puxa o "arco" de braço, núcleo do peito acende; **attack** 0,2 s: dispara estilhaço
    (projétil rápido, reto); **recovery** 0,6 s: recarrega (núcleo apaga, vulnerável).
- **Animações:** `idle`, `retreat` (anda de costas mantendo distância), `windup_charge`, `attack_shoot`,
  `recovery_reload`, `hit`, `death` (racha em estilhaços de quartzo que se dissolvem, 0,7 s).
- **Nomeado:** combina com `veloz` (kite mais eficaz) e `invocador` (poucos, mas reforçam com Zangões).
- **Drops:** Pena Celeste 30% (1), Cristal de Brisa 10%.

### 6. Escavador Autômato — elite (substitui `andarilho` / `minecraft:vindicator` na Mina)
- **Lore:** o maior dos guardas de mármore, equipado com uma picareta-lança que também é arma — ele não sabe
  que o que escavava já foi levado embora; continua "defendendo a jazida".
- **Silhueta:** mais alto e anguloso que a Sentinela, 1 ombro com placa de cobre oxidado colada (saque dos
  próprios túneis — assimetria de "equipamento improvisado"), picareta-lança comprida em vez de espada.
- **Escala:** 1,3× jogador.
- **Paleta:** mármore `#8E949C` + cobre oxidado `#5E8C78` na ombreira, acento: rachaduras e ponta da
  picareta-lança `#F2D15C` (GOLD) emissivo.
- **Face/olhos:** igual à Sentinela (fendas douradas), mas só 1 fenda ativa — a outra está "apagada"
  (quebrada), dando leitura de dano permanente/veterano.
- **Box breakdown:** cabeça+tronco 14×17×12 · ombreira de cobre assimétrica direita 7×6×7 · braços 7×19×7
  (direito maior, segura a arma) · picareta-lança 2×22×2 + ponta dupla 6×4×1 · pernas 8×15×8 ×2.
- **Combate:** combo de 2 golpes + investida (telegrafia igual ao Andarilho Partido de `DESIGN.md`/`mobs.ts`,
  mas com arma própria).
  - **Golpe Duplo** (windup 0,6 s: brilho na ponta da arma; attack 0,3 s + 0,25 s: 2 cortes; recovery 0,5 s).
  - **Investida de Picareta** (windup 0,8 s: crava a arma no chão, rachadura se espalha em linha; attack 0,3 s:
    avança cravando; recovery 1 s: arma presa, quebrável = postura, igual ao Guardião de Gelo).
- **Animações:** `idle`, `walk`, `windup_combo`, `attack_combo`, `windup_charge`, `attack_charge`, `hit`,
  `death` (a ombreira de cobre se solta antes do corpo desabar, 1 s).
- **Nomeado:** base atual (`andarilho` já está no pool de `createNemesis`); combina com `blindado` e
  `vampírico`.
- **Drops:** Pena Celeste 50% (1–3); Nomeado: Selo do Vento garantido, Cristal de Brisa 20%.

### 7. Vagoneta Devoradora — mini-boss da Mina (nova; "cart-mimic")
- **Lore:** parecia só mais uma vagoneta de minério largada no trilho — até morder. Vive fingindo ser carga
  entre os veios mais ricos, esperando um minerador distraído.
- **Silhueta:** metade vagoneta de mineração real (chassi de ferro, rodas, trilho embaixo), metade boca enorme
  de pedra escondida sob a "carga" de minério falso — quebra radical: só se revela no windup, é um "mimic"
  puro, único no roster do Arquipélago.
- **Escala:** 1,4× jogador (comprida, baixa).
- **Paleta:** chassi `#60656E` (STONE_D) + minério falso `#8E949C`/ouro `#F2D15C` por cima (disfarce), acento:
  interior da boca `#78F0FF` (CYAN_GLOW) — só visível aberta, reforça o susto (igual ao Verme-das-Dunas de
  `inimigos.md`).
- **Face/olhos:** nenhum rosto visível fechada (é o disfarce); aberta, fileira de dentes de pedra ao redor da
  boca (anel radial, como o Verme-das-Dunas) com o brilho ciano atrás.
- **Box breakdown:** chassi/vagoneta 10×8×14 · "minério" de disfarce no topo 8×4×10 (destacável visualmente:
  cubos soltos de minério falso) · boca escondida sob o disfarce, se abre revelando mandíbula 10×6×12 + anel de
  dentes 1×2×1 ×10 · 4 rodas de ferro 3×3×3 (giram ao se mover no trilho).
- **Telegrafia:**
  - **Disfarce** (estado padrão: parada, parece carga largada — só ataca se o jogador chegar a 3 blocos ou
    minerar perto).
  - **Mordida-Surpresa** (windup 0,5 s: treme e "abre" o disfarce, som de ferro rangendo; attack 0,3 s: mordida
    em área frontal + puxa o alvo 2 blocos pra dentro da boca; recovery 0,8 s: boca aberta, vulnerável).
  - **Investida nos Trilhos** (só se houver trilho por perto: windup 0,7 s: rodas giram no lugar acelerando;
    attack 0,5 s: dispara reto nos trilhos, atropela; recovery 1 s: descarrila, imóvel e exposta).
- **Animações:** `disguised_idle` (parada, leve chacoalhar de minério falso), `windup_reveal`,
  `attack_bite`, `windup_rail`, `attack_rail`, `hit`, `death` (o disfarce de minério se espalha pelo chão —
  vira loot de verdade, 1 s).
- **Nomeado:** não entra no pool comum (mini-boss único); tematicamente combinaria com `explosivo` num evento
  futuro ("Vagoneta instável").
- **Drops:** 2–4 minério variado (ferro/cobre/ouro — o "disfarce" vira loot real), 1–2 Cristal de Brisa, Selo do
  Vento garantido.

---

## Ilha: Ilha das Colmeias (campina, colmeias gigantes, mel, caverna de cristal)

### 8. Zangão Celestial — comum (substitui `enxame` / `minecraft:cave_spider`)
- **Lore:** insetos crescidos grandes demais nas colmeias gigantes da ilha — defendem o mel como se fosse
  tesouro, em enxame, nunca sozinhos.
- **Silhueta:** corpo de inseto baixo e alongado, 4 asas pequenas que batem rápido demais pra parecer sólidas,
  1 ferrão assimétrico maior que o outro (arma real vs. decorativo).
- **Escala:** 0,6× jogador (pequeno, mas vem em grupo — igual ao Enxame atual).
- **Paleta:** base âmbar-mel `#E8A23C`/sombra `#8C5A1E`, acento: olhos e veios das asas `#C77FE8` (cristal
  violeta da caverna — a identidade "cristal + mel" da ilha) emissivo fraco.
- **Face/olhos:** olhos compostos grandes em faceta, cor violeta emissiva — único ponto de luz, perto da
  cabeça, igual à regra do §2.7 do `README.md`.
- **Box breakdown:** corpo segmentado 2 partes (tórax 5×4×7, abdômen 4×4×6, levemente desalinhados — quebra
  orgânica) · cabeça 3×3×4 · 4 asas 4×0,5×3 (2 pares, ângulos levemente diferentes) · 6 patas finas 1×3×1 ·
  ferrão 1×1×3 (lado direito maior, 1×1×4).
- **Combate:** emboscada em grupo (igual à Alcateia de Sombra de `inimigos.md`, mas voadora e em enxame maior).
  - **windup** 0,5 s: zumbido sobe de tom, vibra no ar; **attack** 0,2 s: investida com ferrão; **recovery**
    0,4 s: recua zonzo, baixa guarda.
- **Animações:** `idle` (paira vibrando), `swarm_move` (grupo circula o alvo antes de atacar, sincronizado),
  `windup_sting`, `attack_sting`, `hit`, `death` (cai girando, asas param, 0,4 s).
- **Nomeado:** não entra no pool principal (é mob de enxame), mas pode ganhar `invocador` como "rainha de
  bolso" em eventos de vila/colmeia.
- **Drops:** Favo de Mel 25% (1) — mantém o drop atual.

### 9. Guardiã do Favo — elite (substitui `andarilho` / `minecraft:vindicator` nas Colmeias)
- **Lore:** zangões-soldado que cresceram ao tamanho de um humanoide, moldados por décadas de mel cristalizado
  nas juntas — mais lentos que os Zangões comuns, mas capazes de quebrar o chão com o próprio corpo.
- **Silhueta:** torso de inseto humanoide, 2 braços grossos terminados em "luvas" de mel endurecido (parecem
  maças), asas pequenas decorativas nas costas (não voa de verdade — diferente do Zangão), 1 antena quebrada
  (assimetria).
- **Escala:** 1,1× jogador.
- **Paleta:** carapaça âmbar escura `#8C5A1E`/`#5C3A10`, acento: juntas de mel cristalizado `#E8A23C` com
  núcleos de cristal violeta `#C77FE8` emissivo nas luvas — "ela brilha onde vai te acertar", igual à regra de
  telegrafia por brilho do `README.md`.
- **Face/olhos:** rosto de inseto estilizado, olhos compostos grandes `#C77FE8` emissivos, mandíbulas visíveis
  mas fechadas (ameaça contida, não mordida — o ataque real são as luvas).
- **Box breakdown:** cabeça 6×6×6 + antenas assimétricas (1 reta 1×4×1, 1 quebrada em ângulo 1×2×1) · tórax
  8×11×6 · asas decorativas pequenas 4×3×1 ×2 (quase imóveis) · braços grossos 6×12×6 + luvas de mel 7×5×7
  (núcleo violeta visível) · pernas 5×12×5 ×2.
- **Combate:**
  - **Pancada de Mel** (windup 0,7 s: ergue os 2 braços, luvas brilham violeta forte; attack 0,3 s: pancada
    dupla em área 3 blocos, aplica Lentidão — "gruda" o alvo no mel; recovery 0,7 s: braços presos no chão).
  - **Carga de Antena** (só <50% vida: windup 0,5 s curto, abaixa e avança; attack 0,25 s: investida reta;
    recovery 0,6 s).
- **Animações:** `idle`, `walk` (pesado, deixa pegadas de mel), `windup_slam`, `attack_slam`, `windup_charge`,
  `attack_charge`, `hit`, `death` (as luvas racham e o mel escorre antes do corpo cair, 1 s).
- **Nomeado:** combina com `blindado` (carapaça grossa) e `vampírico` (mel "absorve" vida).
- **Drops:** Favo de Mel 40% (1–2), Pena Celeste 25% (1); Nomeado: Selo do Vento garantido.

### 10. Rainha de Mel-Cristal — mini-boss das Colmeias (nova; "honey-crystal swarm queen")
- **Lore:** a colmeia mais antiga da ilha não parou de crescer — a rainha que vive lá dentro se fundiu ao
  próprio favo, metade inseto, metade cristal de caverna, e comanda todo enxame da ilha como extensões do
  próprio corpo.
- **Silhueta:** parte superior de rainha-inseto grande com coroa de favo cristalizado (em vez de tiara —
  referência direta à Zéfira, mas em âmbar/violeta), parte inferior fundida a um "trono" de favo que ela nunca
  deixa (não anda — se arrasta/flutua baixo), asas grandes decorativas mas rasgadas (não voa, só intimida).
- **Escala:** 1,8× jogador.
- **Paleta:** carapaça âmbar profunda `#8C5A1E`/`#5C3A10`, favo dourado `#E8A23C`, acento: coroa de cristal e
  olhos `#C77FE8` (violeta) emissivo pulsante — intensifica a cada fase, mesma linguagem do halo da Zéfira.
- **Face/olhos:** rosto de inseto-rainha estilizado com "rosto" pintado na carapaça frontal (igual à convenção
  `face_paint` de Zéfira — pupila violeta, sem blush/batom humano, pra manter "não é gente"), mandíbulas
  grandes decorativas ao redor do rosto como uma segunda coroa.
- **Box breakdown:** cabeça 9×9×9 + coroa de favo cristalizado 10×4×10 (4 pontas irregulares, nunca simétricas)
  · tórax 12×14×10 · asas rasgadas decorativas 10×8×1 ×2 (bordas `ragged_bottom`, referência às capas
  rasgadas de `inimigos.md`) · 4 braços-patas pequenos 4×8×4 (insectoide, nunca humano) · base/trono de favo
  fundido 14×10×14 (ela "é" o trono — sem pernas visíveis).
- **Telegrafia (fase única, 3 ataques alternados, igual ao template da Clériga Corrompida):**
  - **Lança-Mel** (windup 0,8 s: coroa brilha, 3 gotas de mel cristalizado marcam o chão; attack 0,3 s: gotas
    caem, criam poças de Lentidão por 4 s);
  - **Convocar Enxame** (windup 1,2 s: zumbido alto, 3 Zangões Celestiais emergem do favo ao redor; ela fica
    com Resistência enquanto 1+ estiver vivo);
  - **Fúria da Rainha** (<40% vida: windup 0,6 s, mandíbulas decorativas se abrem de verdade pela 1ª vez;
    attack 0,4 s: mordida em área curta, alto dano single-target; recovery 1 s, mandíbulas presas abertas).
- **Animações:** `idle` (flutua bem baixo sobre o trono, como o Feérico/Clériga), `windup_honey`,
  `attack_honey`, `windup_summon`, `cast_summon`, `windup_bite`, `attack_bite`, `enrage` (coroa pulsa mais
  rápido + brado), `hit`, `death` (a coroa racha e se desfaz em cristais e mel antes do corpo afundar no
  próprio trono, 1,5 s).
- **Nomeado:** mini-boss único da ilha (como a Matriarca do Ninho e a Vagoneta), não entra no pool comum.
- **Drops:** 4–6 Pena Celeste, 2–3 Cristal de Brisa, Selo do Vento garantido (100%), chance de **Cristal de
  Mel** (item decorativo/reliquiário único, mesma lógica do Ovo Celeste).

---

## Roaming (todas as ilhas de recurso)

### 11. Brisante — comum/elite roaming (já existe; referência de estética — mantido e refinado)
- **Lore (refinada):** fragmentos da própria tempestade que Zéfira prendeu, soltos pelas ilhas — não são bichos,
  são clima com vontade própria. Já tem modelo e textura finais em `art_mobs.py` (`build_brisante`), o padrão
  que todo o resto deste documento tenta igualar.
- **Silhueta:** núcleo de cristal flutuante + 3 anéis de lascas de pedra girando em velocidades/inclinações
  diferentes + rastro de cubos decrescentes abaixo — nenhuma leitura "humanoide", 100% elemental.
- **Escala:** 0,9× jogador (flutua a ~2 blocos do chão).
- **Paleta:** cristal `#AAE6F5`→`#50AADC` (gradiente já em `crystal_fn`), lascas em mármore-céu `#ECF3FA`
  (SKY_WHITE), acento: fenda/olho norte do núcleo `#78F0FF` (CYAN_GLOW) emissivo — único ponto de luz, no
  centro de massa, como pede o §2.7 do `README.md`.
- **Face/olhos:** sem rosto; 1 fenda emissiva (`eye_slit`) voltada para o alvo faz o papel de "olhar".
- **Box breakdown (já implementado):** núcleo 5×5×5 + núcleo interno 3×3×3 (rotações cruzadas) · fenda-olho
  4×1,4×1 · 3 anéis de 4–5 lascas cada (1,2×2,5×4,4), raios e inclinações diferentes · rastro de 6 cubos
  decrescentes abaixo.
- **Combate (mantido):** rajada que empurra pra fora da ilha — perigo real perto de borda.
  - **windup** 1 s: espiral de vento visível ao redor do núcleo (cor de acento); **attack** 0,3 s: rajada em
    cone, empurra forte; **recovery** 0,6 s: núcleo "descarregado", gira mais devagar, vulnerável.
- **Animações (já implementadas):** `idle`, `move`, `spin`, `look`, `attack`.
- **Nomeado:** já está no pool (`createNemesis`); combina com `veloz` e `explosivo`.
- **Drops:** Cristal de Brisa 55% (1–2), Pena Celeste 20% (1).

### 12. Espectro-do-Vento (Wind Wraith) — elite roaming (novo; mid-tier entre comum e mini-boss)
- **Lore:** vozes de quem caiu no vazio do Arquipélago e nunca chegou ao Santuário — o vento as devolveu como
  rasgos de nuvem com raiva. Aparecem sozinhas, longe do alcance de outros mobs, perto de bordas e pontes
  quebradas.
- **Silhueta:** capa longa e esfarrapada sem corpo sólido por baixo (nuvem com forma vagamente humanoide),
  braços que se alongam e encolhem (nunca o mesmo tamanho 2 vezes seguidas — única criatura do roster com
  proporção variável de propósito), sem pernas, termina em farrapos de nuvem.
- **Escala:** 1,0–1,3× jogador (varia; parte da identidade "instável").
- **Paleta:** corpo translúcido branco-nuvem `#ECF3FA` (alpha ~140) com sombra `#3A5684` (STORM_BLUE), acento:
  olhos e farrapos das mãos `#C6CDD6`→`#78F0FF` (gradiente GULL_GREY→CYAN_GLOW) emissivo — fica mais ciano
  quanto mais perto de atacar (telegrafia de cor, não só de partícula).
- **Face/olhos:** rosto quase apagado dentro do capuz da capa (só sombra + 2 pontos emissivos, nunca um rosto
  pintado completo — ela "perdeu o rosto" ao cair no vazio, reforça lore).
- **Box breakdown:** capuz+cabeça 6×6×6 (sem rosto sólido, só os 2 pontos de luz) · corpo-nuvem translúcido
  8×14×6 (alpha baixo, nunca opaco) · capa externa 10×16×1 + capa interna 8×13×1 (2 camadas, fase de animação
  diferente, igual à regra #4 do `README.md`) · braços alongáveis 3×(8 a 14)×3 (tamanho interpolado por
  animação, não fixo) · sem pernas — termina em 4 farrapos de nuvem 2×4×1 na base.
- **Combate:** teleporte curto + alcance de braço variável (identidade única: ataca de "longe" esticando o
  braço, não avançando).
  - **windup** 0,9 s: braço começa a esticar, farrapo da mão acende ciano; **attack** 0,3 s: golpe de alcance
    estendido (~4 blocos, mais que o normal — avisa à distância); **recovery** 0,8 s: braço preso esticado,
    encolhe devagar, vulnerável.
  - **Dissolver** (defensivo, 1x a cada 8 s: se atingida, 30% de chance de virar nuvem por 0,4 s e reaparecer 2
    blocos atrás — não é esquiva grátis, tem cooldown visível na opacidade do corpo).
- **Animações:** `idle` (corpo ondula como fumaça, capa das 2 camadas com delay), `drift` (desliza sem andar),
  `windup_reach`, `attack_reach`, `dissolve`, `reform`, `hit`, `death` (se desfaz em névoa antes de sumir,
  1 s — sem corpo pra lootar no chão, só o drop "flutua" até o jogador).
- **Nomeado:** candidata forte para entrar no pool de `createNemesis` (textualmente ainda não está — ver nota
  de implementação); combina com `veloz` (mais teleportes) e `invocador` (puxa mais Espectros do vazio).
- **Drops:** Cristal de Brisa 35% (1), Pena Celeste 25% (1); Nomeado: Selo do Vento garantido.

---

## Nota de implementação (para quando sair do concept)
- Todas as criaturas marcadas "(substitui X)" reusam a base/hitbox vanilla já registrada em `mobs.ts`
  (`MOBS[...]`) — só trocam modelo/textura/animação em `art_mobs.py`, igual ao Brisante hoje. Nenhuma mudança
  de IA/dano é necessária para isso funcionar.
- As 3 mini-boss novas (Matriarca do Ninho, Vagoneta Devoradora, Rainha de Mel-Cristal) e o Espectro-do-Vento
  ainda não têm entrada em `mobs.ts`/`islands_v2.ts` — ficam para a fase de implementação (fora do escopo deste
  documento, que é só concept art).
- Drops usam os 3 itens-alvo pedidos: **Pena Celeste** (`fendas:pena_celeste`, comuns), **Cristal de Brisa**
  (`fendas:cristal_brisa`, elites/roaming), **Selo do Vento** (`fendas:selo_vento`, garantido em elites-Nomeado
  e mini-bosses) — todos já existem em `addon/scripts/gen_assets.py`.
