# Feéricos da Corte do Orvalho — concept art (prioridade de construção #2)

> Lore completa: `docs/RACAS.md` §4. Fadas pequenas (2/3 da altura humana), vivem enquanto alguém lembrar seu
> nome, colecionam favores e dívidas, ferro frio queima a pele, nunca mentem. Fala musical, enigmática.

## Cultura (resumo para o modelador)

Tudo na Corte do Orvalho é **troca e teatro**: cada Feérico se veste como quem quer ser lembrado, com exagero
controlado — coroas de cogumelo, asas que nunca param de se mexer, joias de orvalho que "brilham mas não
iluminam". Visualmente é o oposto dos Herdeiros: onde eles são retos e marrons, os Feéricos são curvos,
pequenos e com 1 cor-joia por personagem (nunca a mesma entre dois Feéricos — reforça "cada um quer ser
lembrado por algo único").

## Arquitetura da vila — "Clareira do Orvalho Eterno"

**Footprint:** ~60×60 blocos (a menor das seis — condiz com a escala pequena dos próprios NPCs), numa clareira
de floresta ou pântano.

- **Paleta de blocos:** `minecraft:mushroom_stem` + `minecraft:red_mushroom_block` / `minecraft:brown_mushroom_block`
  (as casas são cogumelos gigantes ocos — usar `minecraft:barrel`-less interiores escavados em criativo),
  `minecraft:moss_block` + `minecraft:moss_carpet` (chão), `minecraft:mangrove_roots` /
  `minecraft:pale_hanging_moss` (arcos pendentes), `minecraft:azalea_leaves` / `minecraft:flowering_azalea_leaves`
  (copas), `minecraft:lily_pad` + `minecraft:dripstone_block`/`minecraft:pointed_dripstone` (poças e grutas de
  orvalho), `minecraft:glow_lichen` + `minecraft:shroomlight` (luz orgânica), `minecraft:spore_blossom`
  (partícula de esporo nativa), flores: `minecraft:allium`, `minecraft:cornflower`, `minecraft:pink_petals`.
- **Landmark:** o **Cogumelo-Trono**, o maior `brown_mushroom_block` da vila (escala ~12 blocos de diâmetro),
  oco por dentro, mesa de negociação de favores no centro (o "quadro de missões" da vila fica aqui), topo
  iluminado por anel de `shroomlight` e `sea_pickle` — vista de longe parece um farol verde-amarelo pulsante.
- **Iluminação:** fria e orgânica — nunca tocha/fogo; tudo `shroomlight`, `sea_pickle`, `glow_lichen`,
  `glowstone` escondido dentro de blocos de cogumelo (luz indireta, nunca a fonte exposta).
- **Partículas ambiente:** luzes flutuantes (motes dourados subindo lentamente, como o `fendas:mote` já usado em
  loot), esporos de `spore_blossom`, neblina rasteira de orvalho ao amanhecer/anoitecer.

## Roster de NPCs

### 1. Mercador — "Pervinca, Guardiã de Promessas" (nome existente em `defs.ts`)

- **Silhueta:** pequena (0.62 da altura Herdeiro) mas com asas que dobram a largura da silhueta — de longe
  parece maior do que é, até ela pousar e as asas se recolherem.
- **Camadas:** vestido de pétalas em 2 camadas (saiote interno curto + pétalas externas maiores, levemente
  destacadas = "tecido rasgado em camadas" do pilar 2 do README) + coleira de folhas.
- **Acessórios:** coroa de cogumelo vermelho-com-pintas-brancas, asas de libélula grandes (4 pares de
  membrana, como já existe em `art_npcs.py`), bolsa de sementes/favores pendurada no quadril.
- **Paleta:** pele `#B694CE` (lilás), pétalas `#5C8C5A`/`#378C5A` (folha, base), acento saturado único: coroa
  `#C83C3C` com pintas `#F5F5F0` (a única cor "quente" em toda a silhueta fria).
- **Rosto:** olhos grandes violeta `#3C2358` com pupila fina vertical (não-humana), sorriso sempre presente
  (nunca neutro — Feéricos "escolhem bem as verdades", sempre parecem satisfeitos), orelhas pontudas longas.
- **Pose idle:** flutua 2–3 px acima do chão (offset de animação, sem física real), asas batendo devagar,
  cabeça levemente inclinada como quem avalia uma troca.
- **Box breakdown** (ref. 64 px = Herdeiro cheio; Feérico real ≈ 0.62× disso): cabeça 9×9×9 · tronco 8×12×5 ·
  braços 4×12×4 · pernas 4×11×4 · coroa 4×2×4 + chapéu 3×2×3 · asas 2 pares, par grande 13×1×8 e par pequeno
  10×1×6, pivot nas costas, rotação oposta entre pares · saiote 10×3×6.
- **Notas de textura:** padrão de nervura de folha (linhas finas claras sobre o verde escuro), pétalas com
  gradiente rosa-para-verde na borda.

### 2. Mestre de Habilidades — "Sálvia-que-Ri" (ensina escola de Fé/Encantamento)

- **Silhueta:** a mais "alta" entre os Feéricos (ainda pequena) por usar um chapéu-cogumelo cônico comprido que
  quase dobra a altura da cabeça — identidade única dela no grupo.
- **Camadas:** manto de teia de aranha-orvalho (textura semitransparente, mesmo truque de `wing_membrane`) sobre
  vestido de musgo.
- **Acessórios:** cajado-caule com gota de orvalho presa na ponta (emissivo fraco, pulsa), colar de sementes
  brilhantes.
- **Paleta:** pele `#A888C2`, manto translúcido `#C8E8E0` com alpha ~210, musgo `#4A7050`, acento: gota de
  orvalho `#8CE0F0` emissiva (única fonte de brilho do corpo).
- **Rosto:** olhar semicerrado e risonho, sempre com as sobrancelhas erguidas (ironia), boca grande aberta num
  sorriso de dentes pequenos e pontudos.
- **Pose idle:** gira lentamente o cajado entre os dedos, risada silenciosa (ombros sobem e descem em
  intervalos, não em loop senoidal simples — dar um "soluço" de riso a cada ~4 s).
- **Box breakdown:** cabeça 8×8×8 · chapéu-cone 6×10×6 (2 segmentos empilhados, o de cima mais estreito) ·
  tronco 7×11×5 · braços 4×11×4 · pernas 4×10×4 · manto 9×10×1 nas costas, alpha baixo · cajado 2×16×2 com gota
  3×3×3 emissiva na ponta.
- **Notas de textura:** pintas no chapéu (padrão `stripes`), manto com padrão de teia (linhas diagonais finas
  cruzadas, alpha variável pixel a pixel).

### 3. Doadora de Missões — "Fiandeira" (contadora de dívidas — ela registra o que o jogador deve/é devido)

- **Silhueta:** carrega um tear-fuso enorme nas costas (mais alto que ela), quebra vertical marcante; fios
  coloridos presos ao fuso balançam com o vento.
- **Camadas:** avental de teia sobre vestido de pétala dupla.
- **Acessórios:** fuso de madeira com fios pendentes (cada fio = uma cor, representando dívidas pendentes —
  detalhe de lore visível), agulha de osso no cabelo.
- **Paleta:** pele `#C0A0D8`, vestido `#D88CB0` (acento — rosa saturado, único Feérico com esse tom), fios do
  fuso multicoloridos mas pequenos (não competem com a silhueta geral).
- **Rosto:** olhar fixo e calculista, sobrancelha única erguida, boca fechada em linha reta (ela é a "contadora
  de contas" — mais séria que as outras).
- **Pose idle:** gira o fuso devagar entre os dedos, cabeça acompanhando o giro.
- **Box breakdown:** cabeça 9×9×9 · tronco 8×12×5 · braços 4×12×4 · pernas 4×11×4 · fuso 2×20×2 nas costas
  (ultrapassa a cabeça) · fios pendentes 5–6 tiras de 1×6×1 cada, cores variadas, animação `tail_sway`-like.
- **Notas de textura:** padrão de tecelagem (xadrez fino) no avental.

### 4–5. Moradores — "Cardo, Colhedor de Orvalho" / "Musgoso, Jardineiro de Cogumelos"

- **Cardo:** magro, cesto de orvalho nas costas (gotas = pequenos cubos translúcidos azul-claros
  `#A8E0E8` presos em pontos do cesto), chapéu de folha simples, pele verde-clara `#A8C890`. Pose: sempre
  olhando para baixo, como quem procura gotas no chão.
- **Musgoso:** o mais "largo" dos Feéricos (ainda pequeno, mas atarracado), coberto de musgo real crescendo
  na roupa (`moss_patches`), carrega regador de casca de noz, pele acinzentada-verde `#8CA088`. Pose: curvado
  cuidando de uma planta imaginária.

### 6. Guarda — "Tremoço, Guarda de Espinhos"

- **Silhueta:** o único Feérico com uma "arma" visível de longe — vara de espinhos tão alta quanto ele mesmo,
  com pontas que se abrem como um leque no topo (quebra de silhueta única, assustadora para um povo "fofo").
- **Camadas:** armadura leve de casca de castanha (placas pequenas sobre o peito, não cobre tudo — ainda é
  "fada", não "soldado").
- **Acessórios:** elmo de capuz de bolota, vara de espinhos, pequeno escudo de folha enrolada.
- **Paleta:** pele `#9C84B8`, casca `#6B4A32`, espinhos `#2C2418` (quase preto — contraste forte, única raça
  Feérica com acento escuro em vez de colorido, para destacá-lo como "ameaça").
- **Rosto:** olhar sério, sem o sorriso padrão dos outros Feéricos (quebra de expectativa — ele é o único sério).
- **Pose idle:** segura a vara de espinhos na vertical junto ao corpo, pronto, olhando o entorno (prioridade
  alta de `look_at_player`).
- **Box breakdown:** cabeça 9×9×9 + capuz-bolota 10×6×10 · tronco 8×12×5 + placas de casca 9×8×1 (frontal) ·
  braços 4×12×4 · pernas 4×11×4 · vara 2×18×2 com leque de espinhos 8×4×1 no topo (4–5 pontas finas
  divergentes).
- **Notas de textura:** casca com veios (linhas marrom-escuras irregulares), espinhos com ponta mais clara
  (highlight de 1 px, sugere afiação).

## Animações extra sugeridas

Reaproveitar `wing_flutter` (todas as 6+1 entradas do roster têm asas ou algo que baila) e `tail_sway` para fios
do fuso. Adicionar `float_idle` (offset senoidal vertical de 2–3 px, amplitude maior que o idle padrão humano)
para reforçar "eles quase não tocam o chão".
