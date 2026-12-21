# Revisão de arte: 8 NPCs v3

**Resultado: 1 aprovado (Forjado guarda), 7 devolvidos.** A aprovação final é do Luis, em jogo.

Método: folhas `npc_*_v3.png`, concepts `*_lineup_1.webp` e renders próprios sem clareamento (luz plana, fundo escuro), a partir de cópias dos modelos. Isso aproxima a leitura noturna, mas não é a luz do jogo. Folhas em `~/.hermes/cache/scratch/diretor/` (`sheet_*.png`, `compare_A/B/C.png`).

Medidas em px do Blockbench. Nomes de peça como no modelo.

## Notas (0 a 5)

| Modelo | Silhueta | Proporções | Paleta | Roupas e objetos | Rosto | Acabamento | Veredito |
|---|---|---|---|---|---|---|---|
| herdeiro_r0 (Mercador) | 4 | 4 | **3** | 4 | 5 | 4 | devolvido |
| ventano_r1 (Oráculo) | 4 | 4 | 4 | 4 | 4 | **3** | devolvido |
| shadar_r0 (mestre de cordas) | 4 | 4 | **3** | 4 | 4 | **3** | devolvido |
| shadar_r1 (capuz) | **3** | 4 | **3** | 4 | 4 | **3** | devolvido |
| shadar_r5 (guarda) | **3** | 4 | **3** | 4 | 4 | **3** | devolvido |
| forjado_r0 (mercador) | 4 | 4 | **3** | 4 | 4 | 4 | devolvido |
| forjado_r1 (mestre) | **3** | 4 | **3** | **3** | 4 | **3** | devolvido |
| forjado_r5 (guarda) | 4 | 4 | 4 | 4 | 4 | 4 | **aprovado** |

## Suspeitas do agente principal

| Suspeita | Resultado |
|---|---|
| X escuro no peito do Mercador | **Confirmada.** `gola_cordao` lê como erro de textura. O concept tem só um cordão fino. |
| Capuz do Shadar mestre termina em telhado | **Confirmada**, mas a peça é o `shadar_r1`. O `r0` não usa capuz. |
| Martelo do Forjado mercador esconde o avental | **Parcial.** O concept também sobrepõe. O problema é a cabeça grande (7 × 11 × 6) e quase em pé, que tapa o centro da saia. |
| Runas do Forjado mestre parecem "5" | **Confirmada**, sobretudo na tábua, nas pernas e na nuca. |
| Lateral do ombro é um bloco dourado liso | **Confirmada.** `pauldron_trim_o_*` (1,2 × 6 × 9) cobre a face externa inteira. |
| Espinhos do guarda Shadar minúsculos | **Parcial.** O comprimento é razoável, mas são finos (1,1 na ponta) e leem como pinos soltos. |
| Corpos finos de lado | **Rejeitada como defeito geral.** O tronco tem 5 a 6 de fundo contra 8 da cabeça, mais que no padrão vanilla (4 para 8). O que incomoda é a lateral lisa e sem degraus, principalmente nos Shadar. |

## Correções, em ordem de impacto

### Mercador (herdeiro_r0)
1. `gola_cordao`: repintar. Apagar o X quadriculado e o retângulo cinza. Usar camisa `#b89678`, abertura em V de 1 px `#8e6a57` e dois pontos cruzados de 1 px `#413028`.
2. Separar os marrons. Avental (`av_peito`, `av_saia`, `av_barra`) em couro médio `#7c5640` com luz `#9c6e50`. Mochila (`moc*`) em lona oliva `#80694f`. Calça em `#3f3a28`. Hoje avental, botas e mochila se fundem.
3. Avental: uma só peça contínua de couro. Tirar o contorno pontilhado de placa de `av_saia` e `av_barra`, manter só o bolso e a barra rasgada.
4. `cesto` e alças: aproximar cerca de 1,5 do corpo, para a alça encostar no antebraço ou no cinto. Hoje boia ao lado.

### Oráculo (ventano_r1)
1. Costas: `pena_costas0-3` leem como salsichas listradas de ferrugem. Pintar como penas, com base `#2f6466`, ponta creme `#cfc4a8`, haste de 1 px e ponta em degrau. Ferrugem só em uma pena de cada lado.
2. Capa (`capa_alta/meio/baixo/aba`): parece tábua em escada. Reduzir `capa_baixo` de 16,8 para cerca de 13 de largura, encostar `capa_aba` na borda, e pintar três dobras verticais `#1f4446`, `#2f6466`, `#3f7a78`.
3. `cajado` e `cristal`: não existem no concept desta figura. Remover, salvo exigência de jogo para o Oráculo; nesse caso, registrar a exceção.
4. Testa: acrescentar a tatuagem branca do concept, 2 ou 3 px `#d8e4dc`, acima dos óculos.

Os óculos sobre os olhos estão fiéis ao concept. Não contam como "olhos cobertos".

### Shadar mestre de cordas (shadar_r0)
1. Manto contra túnica: separar os valores. Manto e capuz caído (`cowl*`, `cloak*`) em `#2b2b31` com borda `#55575c`. Túnica (`chest`, `waist`, `tunicFront_*`) em `#3a3b40`. Cordão da cintura em `#6e6458`.
2. Orelhas: hoje leem como chifres (vão de x -9,9 a 9,9). Remover `earPoint_*`, encurtar `earTip_*` e terminar em cerca de ±8.
3. Lateral e costas: `cloakUpper`, `cloakLower` e `cloakPatch` formam três lajes. Dar barra rasgada em degraus (1 a 3 px) e duas dobras verticais, também em `cloakSide_*`.
4. Novelos (`ball*`): pintar como lã, com listras curvas `#77706a` e `#4a4540` e um fio solto. Hoje leem como pedra ou maça de armas.

### Shadar de capuz (shadar_r1)
1. Remover `hoodRoof_r/l`, `hoodGable` e `hoodPeak`. Fazer três degraus centrados e macios sobre `hoodTop`: 8,6 × 1,4, depois 6 × 1,2, depois 3 × 1,2, recuando para trás. Sem entalhe no meio.
2. Capuz descendo aos ombros: inclinar ou escalonar `hoodSide_*` para alargar embaixo, unindo com `mantleShoulder_*`, com barra rasgada.
3. Contraste: capuz e manto em `#35363c` com borda da abertura `#55575c`. Túnica em `#222227`. O vazio do rosto continua `#030404`.
4. Lateral: manto com 1 px a mais de saliência que o tronco e `coatSide_*` com barra rasgada e uma tira de couro `#4a362a`.

### Guarda Shadar (shadar_r5)
1. Espinhos: base 3 × 2,5 × 3 e ponta 1,8 × 2,5 × 1,8, embutidos 1 px na ombreira. Metal `#4e4e51`, só a ponta `#a8a8ac`. Máximo de três por ombro, abrindo para cima e para fora.
2. Liberar as orelhas: baixar `pauldron_*` e `pauldronCap_*` em 1,5 e afastar `spike1_*` da cabeça.
3. `chestChainA/B`: pintar elos alternados `#868687` e `#2c2c30`, com 1,6 de largura. Hoje são duas varetas claras.
4. Quebrar o cinza único: tiras e cinto em couro `#4a362a`, saia de pano `#17181c` rasgada sob as `tasset*`, placas com luz de borda `#6c6d72`.
5. `cloakShort` cobre só metade das costas (x 0,6 a 7,4). Alargar para cerca de 10, centrada e rasgada, ou remover.

### Forjado mercador (forjado_r0)
1. Cristal: não brilha, lê como placa cinza. Trazer `crystal_30` e `crystal_hi_31` à frente dos `notch_*`, cerca de 4 × 4, núcleo `#e4ffff`, corpo `#4fe0e8`, com emissivo.
2. Martelo: `h_head_87` para cerca de 5 × 7 × 4,5 e tampas 5,8 × 1,6 × 5. Inclinar 30 a 45 graus e deslocar 2 para o lado da mão que o segura.
3. Valor da pedra contra o couro: clarear faces superiores de peitoral e ombreiras para `#a1a49f`, deixar sombras em `#404541`. Avental em `#7c5037` com costura `#381e12`.

### Forjado mestre (forjado_r1)
1. Runas: desenhar glifos angulares em grade 5 × 5, de traços retos com ganchos e pontos. Fazer ao menos 4 diferentes e assimétricos, nenhum em forma de S, 5, 2 ou X. Cor `#7ff0ee` com halo `#3f8c8a`, emissivo.
2. Ombreiras: remover `pauldron_trim_o_*`, ou reduzir a um friso de 1,2 na borda inferior. A face externa fica em pedra `#908b7c` com uma runa. `trim_t` vira friso, não tampa inteira. Dourado envelhecido `#8a6e3e`.
3. Tábua (`tablet_67`): parece celular. Fazer pedra `#63736c`, cerca de 6 × 7,5 × 2, cantos chanfrados, duas runas pequenas empilhadas e brilho ciano, apoiada nas duas mãos.
4. Cabeça: trocar `cap_83` e `cap_top_84` (zigurate) por um topo de um só bloco, cerca de 7 × 2 × 7, com `band_71` mais fina (1).
5. Frisos do peito: aumentar o contraste das duas placas `pec_*` (pedra `#4e4e47` atrás das runas), para cada glifo ler separado.

### Forjado guarda (forjado_r5): aprovado
Opcional: duas barras horizontais de 0,8 na grade do peito (o concept tem grade, não só barras verticais) e cristal mais ciano atrás dela.

## Lições para os próximos NPCs
1. **Julgar sem clareamento.** A folha clareada esconde a fusão de tons. Peças vizinhas precisam de diferença clara de valor (por volta de 20%), principalmente em raças escuras ou monocromáticas.
2. **Texturas pequenas viram ruído.** Detalhe menor que 4 × 4 px em preto sobre claro lê como erro. Laços e costuras têm 1 px e contraste baixo.
3. **Símbolos não podem lembrar letras ou números.** Desenhar um jogo de glifos, variar entre as peças e conferir de frente e de costas.
4. **Friso é friso.** Acabamento metálico fica na borda, nunca cobre uma face inteira.
5. **Ponta e volume orgânico pedem degraus centrados.** Capuz, capa e pena não se fazem com duas águas nem com lajes; usar 3 degraus decrescentes e barra irregular.
6. **Peças salientes precisam de base grossa** (mínimo de 2,5 px) e encaixe no corpo. Abaixo disso viram pino ou fio solto.
7. **Objeto de mão não compete com a identidade.** Conferir de frente que cristal, avental e rosto continuam visíveis, e que o objeto toca a mão ou o cinto.
8. **Só o que está na figura.** Não acrescentar objeto ausente do concept (cajado do Oráculo) sem exigência de jogo registrada.
