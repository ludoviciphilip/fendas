# Lutas de chefe

Pedido do Luis (2026-12-23): efeitos grandiosos no estilo das armas, cada fase muda a gameplay, investidas rápidas, luta difícil e grandiosa.
Modelo: Rei Sitiado (`addon/src/boss/rei_sitiado.ts`, teste `fendas:simrei`).

## Regras de toda luta
1. **Cada fase muda o que o jogador faz**, não só a força do chefe. A pergunta da fase tem de caber numa frase.
2. **Todo golpe tem saída clara**: esquivar, pular, sair de perto, andar ou escolher outro alvo. O teste prova as duas metades: parado apanha, com a saída certa não.
3. **O aviso é a pose e o som.** Sem círculo no chão; no máximo poeira ou brasa discreta.
4. **A direção trava antes do golpe** (4 a 6 ticks). Quem esquiva no fim do preparo escapa.
5. **Todo golpe grande abre uma brecha**: o chefe para e sofre 25% a mais.
6. **Sempre há um avanço rápido**, para ninguém descansar de longe, e um golpe contra quem foge.
7. **Escudo ou ajudante tem prazo** e some com o chefe. Sem ninguém de pé por 10 s, a luta recomeça do início.
8. Postura quebrada cancela o golpe em andamento.
9. Efeito grande só em golpe grande. Quem esquiva não é empurrado.
10. A legenda de fase é de clima, curta e sombria: não diz o que fazer nem o que vem.

## Porta de névoa (ideia do Luis, 2026-12-24)
Como nos Souls: isolar a arena para inimigos de fora não entrarem no meio da luta.
- Começa quando a luta começa e some quando ela termina ou se desfaz. Vale para masmorras, castelo e forte.
- Inimigo de fora não atravessa; o que já estava dentro e não é da luta se desfaz em névoa. Nada nasce ali dentro durante a luta.
- Ajudantes do próprio chefe (`fendas_boss_add`), bichos domados e familiares passam.
- Masmorra: cortina na entrada do salão. Castelo e forte, abertos: faixa de névoa na borda, visível só de perto.
- **Trancada, como nos Souls (decisão do Luis, 2026-12-24):** quem entrou só sai vencendo ou morrendo. Amigos podem entrar a qualquer momento.
- Condição dele: arena grande o bastante para a batalha toda, especialmente no coop. Medir castelo e forte antes de trancar.
- Medido em 24/12 (planta pelas peças do mapa): salão do Rei redondo, uns 24 blocos de diâmetro, livre até o raio 11, saída larga a leste;
  forte com pátio murado de uns 32 x 32 e um portão ao norte: a arena do Capitão é o pátio inteiro, não o raio 7 do registro.
  Salões das masmorras: 25 x 25 (21 no mínimo).
- Válvulas de segurança: a névoa abre se o chefe sumir, ficar preso ou passar tempo demais sem poder ser alcançado, e quem ficar do lado de
  dentro sem luta nunca fica preso. Golpe ou empurrão que jogue alguém para fora devolve a pessoa para dentro, sem dano.

## Rei Sitiado (feito na 0.13.31)
| Fase | Pergunta | Golpes |
|---|---|---|
| 1, até 66% | Você sabe ler e esquivar? | Cortes em sequência, investida, corrente que puxa |
| 2, até 33% | Você luta sem parar no lugar? | Pedras do cerco, onda que se pula, salto, investida dupla |
| 3 | Quem você ataca primeiro? | Guardas que cortam o dano pela metade, investida tripla, três cortes, explosão final |

## Clériga Corrompida (fases 1 e 2 refeitas na 0.15.35)
Vida 170. Ritual que precisa ser interrompido. Tempos em ticks (20 = 1 s), contados do começo do golpe. Dano antes dos
multiplicadores: lança, pulso, anel, chuva e corrente 8; espinhos, varrida e lança dupla 12; onda do prazo 14.

**Fase 1 (até 60%): você lê o ritmo, ou só anda de lado?**
| Golpe | Como é | Saída | Brecha |
|---|---|---|---|
| Lanças | Três, a 0,9 bloco por tick. A 2ª ou a 3ª é segurada por 10 a 16 ticks. Estalo e brilho 5 ticks antes de cada uma, com a mira já travada. A última mira onde você vai estar | Mudar de rumo ou parar no estalo; esquivar | 20 |
| Espinhos | Leque de três linhas (0 e 40 graus); a poeira do cajado mostra as três antes | O vão entre as linhas; esquivar | 26 |
| Varrida | Um corte no tick 13. Metade das vezes volta: estalo no 23 e segundo corte no 29 | Recuar, costas, esquivar | 14 (24 com a volta) |
| Véu | Some e surge; às vezes só surge, às vezes já varre (14 ticks depois de aparecer) ou solta uma lança | Recuar da varrida, lado da lança, esquivar | 14 (16 com ataque) |

Três vezes em dez, lanças, espinhos ou varrida emendam em outro golpe: não há brecha no meio, e a do segundo ganha 10 ticks.

**Fase 2 (60% a 30%): o que você quebra, e como volta à luta?**
- Ritual: os selos atiram em duas vozes alternadas, uma a cada 20 ticks: a lança de sombra (lenta) e o grilhão dourado
  (mais rápido, não prende). Dois golpes quebram um selo; com selo de pé ela quase não se fere; prazo de 25 s.
- Depois do ritual, os golpes da fase 1 e mais dois:

| Golpe | Como é | Saída | Brecha |
|---|---|---|---|
| Correntes | Corrente rasteira no tick 15, prende 1 s. Se prender, às vezes emenda outro golpe 22 ticks depois, que só acerta com você já solto | Andar de lado, esquivar | 18 |
| Réquiem | Dois anéis de sombra (ticks 24 e 46), raio 8, cada um com carga e estalo | Pular, esquivar, sair do alcance | 34 |

**Fase 3 (até 30%): você aguenta a chuva?** Como antes: segundo ritual (um pulso por vez), chuva de lanças (brecha 40),
correntes (30), lança dupla (40), lanças lentas em ritmo fixo (30), espinhos em linha (40), varrida (30) e véu (30).

## As Três Irmãs, coven (0.15.42; `fendas:simirmas`, `simirmasgolpes`, `simirmasordens`)
Carminda (a assustadora), Dalvina (a triste) e Belmira (a majestosa). Código: `boss/irmas.ts` (luta), `boss/irmas_golpes.ts`
(golpes), `boss/irmas_pontas.ts` (de onde cada efeito sai, medido nos modelos; o alcance do corpo a corpo vem daí),
`boss/irmas_falas.ts`; efeitos quadro a quadro `ir_*` no fim de `scripts/gen_vfx.py`; modelos em `art/blockbench/irma_*`, por cima do provisório de `scripts/gen_irmas.py`.

**Começo:** sem cultista de pé, agachar 3 s junto ao fogo verde. Vale na noite de ritual (lua cheia ou nova) ou com uma maçã
dourada ou uma Brasa das Três na mão. Paga a oferenda, o fogo fica acordado até a vitória: tentar de novo não custa nada.
Arena 31 x 31 trancada pela névoa. Sem ninguém de pé por 10 s, ou 3 min sem ninguém se ferir, elas somem e a próxima
tentativa é com vida cheia. Depois de um reinício o que sobrou é varrido.

**Dano:** o piso de cada fase (metade da vida da Carminda, o ritual, a queda) usa a vida lida fora do evento de dano: dentro
do `beforeEvents` o motor a entrega já com o dano bruto descontado.

**Saída sempre:** sozinho há no máximo um efeito na arena (anel, luz, chuva ou poça) por vez; em grupo, até 3 poças, 6
luzes e 2 chuvas.

**Ritmo:** com três vivas, uma principal ataca, outra apoia e a terceira observa na pedra (sofre 60% menos ali); trocam a
cada 18 s (a troca só espera uma investida em curso). Golpes de irmãs diferentes nunca caem a menos de 1,5 s um do outro
sozinho (0,8 s em grupo), e nunca há três agindo juntas. O apoio rodeia o alvo de longe.

**Investidas (0.15.49):** só a que lidera (principal ou a última), quando o alvo está a mais de 3,5 blocos; nunca duas ao
mesmo tempo, no mínimo 3 s entre uma e outra, 7,5 s de recarga para cada, e nenhum golpe marcado de outra irmã a menos de
2,2 s do impacto (o mesmo vale entre dois golpes de 12 ou mais). Depois de cada uma ela fica 1 s parada (brecha). Quem lidera anda a 3,0 a 3,4 blocos/s (o jogador anda a
4,3): quem alcança é a investida.

**Aviso no chão:** ao contrário da regra 3, os feitiços e as investidas marcam a área real (pedido do Luis: efeitos como os
das magias do jogador). Os golpes de braço continuam avisando só com pose e som.

**Vida (uma pessoa):** Carminda 120 (a mesma barra nas duas formas), Dalvina 80, Belmira 130, com a couraça de elite. Cada
pessoa a mais soma 70% de vida e 50% de postura (2: x1,7; 3: x2,4; 5: x3,8; 6: x4,5). A última de pé entra com no máximo 60%
da vida.

Dano antes dos multiplicadores (faixa elite). Com ferro completo no Difícil, a conta dá uns 0,8 do número da tabela
(estimativa, não medida no jogo).

| Quem | Golpe | Aviso | Dano | Saída |
|---|---|---|---|---|
| Carminda | Braçada larga | 0,9 s | 10 | Recuar, costas, esquivar |
| Carminda | Golpe torto, segurado no alto | 1,7 s | 12 | Sair da linha, esquivar |
| Carminda | Caldo do brejo, deixa poça | 1,3 s | 6, depois 2 por segundo | Sair do lugar |
| Do brejo | Patada | 0,9 s | 12 | Recuar, costas, esquivar |
| Do brejo | Pancada no chão, depois cansa | 1,2 s | 14 | Pular, sair de 4,5 blocos |
| Do brejo | Três garrafas | 0,9 s cada | 7 e poça | Continuar andando |
| Dalvina | Golpe de lanterna (perto) | 0,9 s | 7 | Recuar, esquivar |
| Dalvina | Lamento em anel | 1,1 s até sair | 8 | Pular ou esquivar quando chega |
| Dalvina | Luzes perdidas, lentas | 1,1 s | 7 | Andar, ou esquivar através |
| Dalvina | Chuva que apaga | 1,5 s | fraqueza, lentidão e 1 por segundo | Sair da chuva |
| Dalvina | Véu: as outras sofrem metade por 8 s | 1,4 s | | Acertá-la desfaz |
| Belmira | Fogo em cruz, depois na diagonal | 1,6 s e 1,3 s | 12 | Ficar entre as linhas |
| Belmira | Galhada sob os pés, três vezes | 1,2 s cada | 7 | Não parar |
| Belmira | Julgamento | 1,5 s | 14 | Sair da marca |
| Belmira | Golpe de cetro | 0,9 s | 10 | Recuar, esquivar |
| Carminda | **Salto** e braçada no aro | 1,8 s | 10 | Sair do aro, esquivar |
| Do brejo | **Mergulho** na lama e emerge | 2,1 s | 12 | Sair do aro, esquivar |
| Dalvina | **Névoa**: atravessa e varre | 1,8 s | 7 | Sair do aro, esquivar |
| Belmira | **Galhada** em avanço pela faixa | 1,3 s | 10 | Passo de lado, esquivar |
| Qualquer | Raio contra quem voa | 1,4 s | 10 | Mudar de rumo, esquivar |

Quando uma cai, as outras ganham o golpe marcante dela (Carminda: braçada; Dalvina: lamento; Belmira: galhada). A ordem das
duas primeiras quedas e quem fica decidem as falas do fim (seis finais). A última, aos 25%, tenta um ritual no fogo: de duas
a quatro velas em volta (dois golpes cada). Quebrando todas em 20 s ela cansa por 6 s; senão vem uma onda do fogo (14, pular
ou esquivar) e ela recupera 12%.

**Nível recomendado (proposta, 0.15.49): 18 com ferro completo; 15 com diamante completo.** É a faixa elite ("justo no
nível 20"). Nível 5 sem armadura, como no relato de 28/12, morre em dois golpes de 10.

Golpes até morrer, por vida máxima (16: mago sem Vigor; 30: Guerreiro novo; 44: Vigor 13, por volta do nível 15 a 18).
Ferro: curva medida no servidor com outros chefes elite no Difícil, guerreiro. Diamante: **estimativa** por fórmula, sem
medida. Nada disso foi medido nesta luta.

| Dano de tabela (golpes) | Ferro, por golpe | 16 / 30 / 44 | Diamante, por golpe | 16 / 30 / 44 |
|---|---|---|---|---|
| 6 (caldo) | 6 | 3 / 5 / 8 | 2,9 | 6 / 11 / 16 |
| 7 (lanterna, névoa, luz, garrafa, galhada brotando) | 7,3 | 3 / 5 / 7 | 3,6 | 5 / 9 / 13 |
| 8 (lamento) | 8,7 | 2 / 4 / 6 | 4,4 | 4 / 7 / 10 |
| 10 (braçada, salto, cetro, avanço, raio) | 11,9 | 2 / 3 / 4 | 6,1 | 3 / 5 / 8 |
| 12 (golpe torto, patada, mergulho, fogo) | 15,5 | 2 / 2 / 3 | 8,1 | 2 / 4 / 6 |
| 14 (pancada, julgamento, onda do ritual) | 19,5 | 1 / 2 / 3 | 10,3 | 2 / 3 / 5 |

**Tempo de luta:** 460 de vida somada desde a 0.16.12 (a estimativa abaixo é de quando eram 330) (a última entra com no máximo 60%), couraça 4, quem observa sofre 40%. Estimativa,
não medida: 2 a 4 minutos sozinho no nível recomendado.

**Prêmio, por pessoa e por vitória:** uma Brasa das Três, Penas, diamantes, esmeraldas, experiência e, na primeira vez, o que o
registro (`build/fontes.ts`) reserva a elas.

## O Experimento (0.15.43; `fendas:simexperimento`, `simexpgolpes`, `simexpluta`, `simlaboratorio`, `simlabnasce`)
Código: `boss/experimento.ts` (luta), `boss/experimento_golpes.ts` (golpes), `boss/experimento_pontas.ts` (pontas, quadro do
impacto e alcance do corpo a corpo, medidos no modelo), `world/laboratorio.ts` (a obra no mundo),
`world/laboratorio_dados.ts` (**gerado** por `scripts/gen_laboratorio.py` do `art/vilas/laboratorio_marcos.json`),
`scripts/gen_experimento.py` e `experimento_rp.py` (entidade). Sem a arte do laboratório o tipo de obra não é registrado.

**Laboratório:** raro como o coven, em morro, floresta escura, taiga ou savana de altitude, nunca na neve; em encosta, rocha
desce sob a base e o terreno diante da obra vira rampa, sem tocar na trilha que liga as duas escadas. Rumor no Diário, `/fendas:locais` e `/fendas:irpara laboratorio`. Dois baús, uma parte por pessoa.

**Começo:** a alavanca perto do tanque (no teste, o botão puxa). O tanque grande quebra, ele se ergue por 2,4 s e vem andando
até o piso, sem levar golpe no caminho. Depois de vencido, a alavanca do mundo só volta a responder em 10 min.
Arena 31 x 31 trancada pela névoa. Sem ninguém de pé por 10 s, ou 3 min sem ninguém se ferir, a luta se desfaz e a próxima
tentativa é na hora, com vida cheia. Depois de um reinício o que sobrou é varrido. Nenhum bloco muda.

**Elementos:** acorda no fogo; a primeira volta é fogo, gelo, raio; depois sorteia, sem repetir o atual. Cada um dura 35 s
ou até perder 18% da vida. **Troca:** manca até a poça e bebe 5 s. Cada golpe atrasa um pouco; tirar 7% da vida nesse tempo
(por trás, nas mangueiras, vale o triplo) ou quebrar a postura estraga a troca: cansa 4 s e tenta de novo 15 s depois.

| Estado | Sofre mais com (+40%) | Resiste a | Cenário (quem só tem arma) |
|---|---|---|---|
| Fogo | gelo | fogo | levá-lo ao cristal de gelo |
| Gelo | fogo (também gasta a casca depressa) | gelo | levá-lo ao cristal de fogo |
| Raio | arcano e flechas | tempestade | levá-lo ao cristal de raio |
| Mistura | | | |

O cristal tira 6% da vida, cansa por 4 s e recarrega em 30 s.

**Fases:** aos 60% um vidro racha (nenhum golpe pula o limite); daí em diante a figura às vezes trava o corpo antes de um
golpe (brecha) e às vezes o corpo emenda outro sem descanso. Aos 25% tudo se mistura: golpes dos três, quase sem pausa,
sofre 20% a mais, gasta a própria vida (até 8%) e trava a cada três golpes.

**Vida:** 340 para uma pessoa, couraça de elite; cada pessoa a mais soma 70% de vida e 50% de postura (2: 578; 3: 816;
4: 1054; 5: 1292; 6: 1530).

Dano da tabela antes da faixa elite. A vida tirada **não é proporcional** a ele (elite x1,35, Difícil x1,5 e Vigor entram
antes da armadura, que protege menos quanto maior o golpe). Com ferro completo, um guerreiro perde perto de: pisada 9,8,
mangueiras 11,9, jato 8,7, avanço 10,6, salto 11,6, lascas 10,3, espinhos 10,6, descarga 11,9, marca 7,3, investida 9,8.
Quem tem pouco Vigor e não é guerreiro perde mais (o salto chega a uns 14,6).

| Elemento | Golpe | Aviso | Dano | Saída |
|---|---|---|---|---|
| Todos menos raio e mistura | Mangueiras em arco | 1,2 s | 10 | Costas, recuar, esquivar |
| Todos | Pisada | 1,0 s | 8,7 | Sair de perto |
| Fogo | Jato do tanque inclinado, deixa chão aceso | 1,2 s | 8, depois 2 por segundo | Lado, cobertura, esquivar |
| Fogo | Avanço com rastro | 1,2 s | 9,2 | Lado, esquivar |
| Fogo | Salto na marca | 1,5 s | 9,8 | Sair da marca |
| Gelo | Cinco lascas em leque, deixam lento | 1,4 s | 9 | O vão entre elas, cobertura |
| Gelo | Espinhos em linha, ficam e atrasam | 1,4 s | 9,2 | Lado, esquivar |
| Gelo | Casca: sofre um quarto até gastar 7% da vida ou derreter em 12 s | 1,5 s | | Bater até quebrar; fogo ajuda |
| Raio | Descarga, salta entre quem está a 4 blocos (e alcança quem voa) | 1,3 s | 10 | Sair do ponto, separar, esquivar |
| Raio | Três marcas em ritmo, uma a cada 0,8 s | 1,4 s | 7 cada | Andar no ritmo |
| Raio | Investida | 1,0 s | 8,7 | Lado, esquivar |

Ninguém leva o mesmo par de golpes em seguida; no gelo, depois de dois golpes de longe ele vem até o jogador e usa a pisada
ou as mangueiras, e a casca volta a cada 21 s. Sozinho há um só efeito no chão por vez; em grupo, até três. A pisada pega 1,4 bloco em volta do pé e as mangueiras, 2,9 a
partir dele. Quem voa ou fica na beira, fora do piso, é alcançado pela descarga.

**Prêmio, por pessoa e por vitória:** um Caco que Muda de Cor (material, ainda sem uso), Penas, diamantes, esmeraldas,
experiência e o que o registro (`build/fontes.ts`) reserva a ele.

## O Reitor, ala em ruínas da Academia (0.15.44; `fendas:simreitor`, `simreitorgolpes`, `simreitorluta`)
Código: `boss/reitor.ts` (luta), `boss/reitor_golpes.ts` (golpes), `boss/reitor_pontas.ts` (impactos e de onde sai cada
efeito); `scripts/gen_reitor.py` (entidades e material; o visual é `art/blockbench/reitor.bbmodel` + `scripts/reitor_rp.py`).
Os passos estão em `REGRAS`. Colisão 1,6 x 1,9 (trono de 1,5 de largura).

**Começo:** ele está sentado no salão do fundo, imóvel e intocável, com uma vela acesa diante do trono. Tocar na vela começa
a luta. A névoa fecha as duas passagens; os guardas da ala ficam fora do salão. Sem ninguém de pé por 10 s, ou 3 min sem
ninguém se ferir, ele volta a sentar com vida cheia. Vencido, o trono fica vazio por 10 min. Nada é gravado.

**Vida:** 900 sozinho (era 400), +70% por pessoa a mais (até 6), postura +50%. Elite (couraça 4). Uma escola por fase, e a
fraqueza muda junto: trevas, depois fogo, depois sagrado.

**Velas:** 8 na fase 1, 4 na fase 2, nenhuma na 3. Golpe forte (carregado, técnica, ou 1,5% da vida de uma vez: 13,5 sozinho) ou postura
quebrada apaga uma (no mínimo 5 na fase 1, 1 na fase 2; uma a cada 10 s) e abre 3 s de brecha. Cada vela apagada na fase
o faz sofrer 6% a mais. Ele canta 5 s para reacender uma e recuperar 3%; tirar 2% da vida no canto, ou quebrar a
postura, o interrompe.

**Pergunta:** de tempos em tempos aponta para uma pessoa (título só para ela, sinal em giz sobre a cabeça, 2 s para
responder): "Parado.", "Para fora." (do círculo) ou "Abaixe-se.". Certo: 4 s de brecha. Errado: dano mágico que nunca mata.

**Como ele luta (0.15.49):**
- **Persegue.** Perto anda (1,4 a 2 blocos/s); a mais de 6 blocos corre (3,4 a 4,8; o jogador anda a 4,3 e corre a 5,6).
  Continua vindo enquanto conjura as páginas, as colunas e o ditado.
- **Alcança.** `folheada` some em páginas e reaparece junto, batendo num círculo; `ditado` marca o chão três vezes em quem
  fica longe (a primeira e a última onde a pessoa vai estar, a do meio onde está).
- **Mira adiantada** (pela velocidade medida): 2ª e 3ª páginas, 2ª leva de colunas, ditado, folheada, lâmina, estilhaços,
  mãos, raízes em linha e investida. Saída: mudar de rumo, parar ou esquivar depois que o aviso trava.
- **Sequências** de 2 ou 3 golpes (45% das vezes na fase 1, 55% na 2, 70% na 3). No fim de uma, e depois de trono que bate,
  pauta, relógio e raízes em volta, ele para com estrelas sobre a cabeça e sofre 25% a mais (1,3 a 1,8 s).
- **Tempos falsos:** `falsa` (ergue o dedo, segura, estala e só então bate, 12 passos depois) e os estilhaços parados
  (partem 8 passos depois do estalo, em tempo que muda).
- **Castigo:** curar 4 ou mais de uma vez a menos de 16 blocos, ou ficar 7 s na mesma distância (ou sempre longe), chama um
  golpe de aproximação ou o ditado (no máximo um a cada 13 s).

**Aviso no chão:** aqui há desenho no chão do tamanho real da área (pedido do Luis em 0.15.49; exceção à regra 3).

**O que cada fase pede:** 1, ler o compasso e não correr em linha reta; 2, esperar o estalo e a terceira batida antes de
voltar; 3, emendar saídas sem respiro.

Tempos em ticks (20 = 1 s). Dano de tabela / com ferro completo (curva medida no mundo falso).

| Fase | Golpe | Aviso | Dano / ferro | Saída |
|---|---|---|---|---|
| todas | Folheada (reaparece e bate, raio 3) | 30 | 7,5 / 8,4 | sair do círculo, esquivar |
| todas | Ditado (3 marcas, raio 1,7; acerta uma vez) | 22 cada | 8,5 / 10 | mudar de rumo |
| 1, até 66% | Raiz em arco | 22 | 9,2 / 11,2 | recuar ou ir para as costas |
| | Tempo falso (mesmo arco) | 40 a 54 | 9,2 / 11,2 | esperar o estalo |
| | Trono que bate | 28 | 9,7 / 12 | sair do círculo |
| | Três páginas em compasso | 22, a cada 16 | 4,8 / 4,6 cada (13,8) | um passo de lado a cada uma |
| | Colunas de luz, duas levas | 30 | 6,8 / 7,3 cada (14,6) | sair e mudar de rumo |
| | Pauta, duas levas | 30 e 26 | 7 / 7,6 (uma só acerta) | ir para o vão e voltar |
| 2, até 30% | Arco que repete atrasado | 22 e 52 | 7 e 6,5 (14,5) | não voltar antes da terceira batida |
| | Lâmina que vai e volta | 24 | 6,5 / 6,9 por passada (13,8) | sair da linha |
| | Estilhaços parados | 36 a 52 | 9 / 10,8 | o vão entre as réguas |
| | Relógio (e duas lascas) | 40, uma volta em 130 | 9,7 / 12 e 4 / 3,8 | a distância do vão |
| 3 | Arco rápido / tempo falso | 16 / 40 a 54 | 9 / 10,8 | recuar / esperar o estalo |
| | Três mãos (acerta uma vez) | 24 | 8 / 9,2, prende pouco | continuar saindo |
| | Raízes em linha | 24 | 9,2 / 11,2 | andar de lado |
| | Investida do trono | 20 | 9,7 / 12 | andar de lado |
| | Raízes em volta | 28 | 9,5 / 11,7 | sair de perto |
| Voando | Luz que sobe | 24 | 8 / 9,2 | mudar de rumo ou esquivar |

Parado do começo ao fim de qualquer sequência, o ferro completo perde de 19 a 28,4 de 32 (`fendas:simreitorgolpes`).

**Nível recomendado: 18 (de 15 a 20), ferro completo.** Golpes até cair, com 32 de vida:

| Golpe recebido | Ferro | Diamante (estimativa: 60% do ferro) |
|---|---|---|
| Mais forte (trono, investida, ponteiro: 12) | 3 | 5 |
| Comum (arco, coroa, raízes: 11) | 3 | 5 |
| Aproximação (folheada: 8,4) | 4 | 7 |
| Leve (página: 4,6) | 7 | 12 |
| Sequências inteiras paradas (19 a 28) | 2 | 2 a 3 |

**Tempo de luta (conta, não medido no jogo).** Mago de nível 15 a 20: tiro de cajado 7 x 1,54 = 10,8, couraça tira 2 (magia
fura metade) = 8,8 a cada 0,6 s = 14,7 por segundo com mana, uns 10 depois que ela acaba. Atirando metade do tempo: 6 a 8
por segundo com velas e brechas. Com 400 de vida a luta durava 50 a 65 s (abaixo de 2 min); com 900, **de 1min50 a
2min30**. Guerreiro de ferro (6,5 por golpe a cada 0,5 s, 40% do tempo): uns 3 min. O diamante do nível 15+ encurta.

## O Último Ator, anfiteatro na floresta (0.16.11; `fendas:simator`, `simatorgolpes`, `simatorluta`)
Código: `boss/ator.ts` (luta), `boss/ator_golpes.ts` (golpes), `boss/ator_pontas.ts` (impactos e de onde sai cada efeito),
`boss/ator_arena.ts` (arena); `scripts/gen_ator.py` (entidade e material; o visual é `art/blockbench/ator.bbmodel` +
`scripts/ator_rp.py`). Os passos estão em `REGRAS`. Colisão 0,9 x 1,9. Três máscaras: riso, choro e fúria.

**Começo:** ele espera sentado na beira do palco, junto ao muro, imóvel e intocável. Pisar na arena começa a luta: levanta e
faz a reverência. A névoa fecha a entrada. Sem ninguém de pé por 10 s, ou 3 min sem ninguém se ferir, ele volta a sentar com
vida cheia. Vencido, o lugar fica vazio por 10 min. Só o descanso é gravado.

**Vida:** 750 sozinho, +85% por pessoa a mais (até 6), postura 340, +100% por pessoa (a recuperação cresce junto). Elite. A fase muda aos 66% e aos 33%,
com a troca de máscara em cena (protegido); a máscara de pedra correspondente acende.

**Como ele luta:**
- **Persegue:** 2,2 blocos/s no riso, 1,4 no choro, 3,2 na fúria.
- **Alcança:** quem se afasta leva a estocada ou o arremesso de máscaras (no máximo um castigo a cada 13 s); quem voa, o
  arremesso.
- **Reverência:** observe antes de atacar.
- **Aviso no chão:** só para magia (lágrimas, poça, mergulho, grito), no tamanho real. Golpe de arma avisa com pose e som.

**O que cada fase pede:** riso, esperar o golpe de verdade; choro, olhar onde pisa; fúria, emendar saídas sem respiro.

**Prêmio:** XP, penas celestes, diamantes, esmeraldas e um Retalho do Último Ato por pessoa. Na primeira vitória de cada um,
o artefato Rosto do Último Ato (antes no Castelo em Ruínas; quem já tinha continua com ele). Quem venceu abre o baú
atrás do palco.

Tempos em ticks (20 = 1 s). Dano de tabela / com ferro completo (ferro é estimativa pela curva medida em outro chefe).

| Fase | Golpe | Aviso | Dano / ferro | Saída |
|---|---|---|---|---|
| 1, até 66% | Corte duplo | 15 e 25 | 7 / 7,4 cada | recuar, ir para as costas, esquivar |
| | Finta | segura 0,3 a 0,9 s; estalo 6 antes | 8,8 / 10 | esperar o estalo e recuar |
| 1 e 3 | Estocada (dupla na 3) | 17 | 8,5 / 9,5 | passo de lado |
| 1 | Reverência | observe antes de atacar | 8 / 8,7 | |
| 2, até 33% | Arrasto | 19 | 8,5 / 9,5 | pular ou esquivar |
| | Lágrimas (no máximo 2 acertos por pessoa) | 20 | 6 / 6 | sair da marca, seguir andando |
| | Poça (duas faixas, 5 s; deixa lento, não prende) | 22 | 1,5 por segundo | ir para a faixa seca |
| 2 e 3 | Máscaras atiradas (voltam à mão; ele anda enquanto voam) | 16 | 7 e 6 na volta | sair da linha, andando |
| 3 | Três golpes | 16, 26, 38 | 6, 6 e 7 | recuar |
| | Mergulho | 29 | 8,8 / 10 | sair do círculo |
| | Grito (leque de 70°) | 30 | 8 / 8,7 | dar a volta |

Nenhum golpe isolado passa de 13 com ferro completo. **Nível recomendado: 16 (de 15 a 17), ferro completo.** Com 16 de vida
(mago), a sequência de três golpes e a estocada dupla paradas derrubam. Meta de 2 a 3 min sozinho (conta, não medido no jogo).

## Clériga, Experimento e Devorador: feitiços com efeito e nível recomendado (0.15.50)

Efeitos quadro a quadro em `scripts/gen_vfx.py` (`cl_`, `ex_`, `dv_`), postos por `boss/chefe_vfx.ts`: clarão ao conjurar,
corpo, rastro, impacto e aviso no chão do tamanho da área que fere (exceção à regra 3, como nas Irmãs e no Reitor:
feitiços e investidas). Golpe físico continua avisando só com pose e som (varrida da Clériga; pisada e mangueiras do
Experimento; mordida, chicote e engolida do Devorador). Dano, tempos, alcance e comportamento não mudaram.

**Teto de desenhos vivos por luta** (o aviso usa o teto todo; o enfeite para antes): Clériga 40, Experimento 44,
Devorador 28. Pior caso medido no mundo falso com seis bonecos: 31, 28 e 20. Saem todos quando o chefe morre, reinicia
ou a luta se desfaz.

**Zéfira** fica para a atualização do Arquipélago, onde será refeita.

### Nível recomendado (proposta)

| Chefe | Ferro completo | Diamante completo | Tempo sozinho (estimativa) |
|---|---|---|---|
| Clériga Corrompida (vida 170) | 15 | 12 | 1,5 a 2,5 min, com os dois rituais |
| Devorador da Selva (vida 200) | 18 | 15 | 1 a 2 min |
| O Experimento (vida 340) | 16 | 14 | 2 a 3 min, com as trocas de elemento |

Golpes até morrer por vida máxima (16: mago sem Vigor; 30: Guerreiro novo; 44: Vigor 13, por volta do nível 15 a 18).
**Tudo abaixo é estimativa:** dano de tabela x multiplicador do bicho (Clériga 1,2; Devorador 1,3; Experimento 1) x elite
1,35 x Difícil 1,5, menos 75% da fórmula de armadura do jogo (os 75% ajustam os pontos medidos com ferro no Experimento,
com erro de até 0,8). Diamante nunca foi medido. Grupo não muda o dano.

| Chefe | Golpe (tabela) | Ferro, por golpe | 16 / 30 / 44 | Diamante, por golpe | 16 / 30 / 44 |
|---|---|---|---|---|---|
| Clériga | lança, pulso, réquiem, chuva, corrente (8) | 11,5 | 2 / 3 / 4 | 5,8 | 3 / 6 / 8 |
| Clériga | espinhos, varrida, lança dupla (12) | 19,2 | 1 / 2 / 3 | 10,8 | 2 / 3 / 5 |
| Clériga | onda do prazo (14) | 22,5 | 1 / 2 / 2 | 13,8 | 2 / 3 / 4 |
| Devorador | puxão, chicote, raízes (8) | 13 | 2 / 3 / 4 | 6,5 | 3 / 5 / 7 |
| Devorador | mordida, bote, cuspe (12) | 20,8 | 1 / 2 / 3 | 12,2 | 2 / 3 / 4 |
| Experimento | marcas (7) | 7,3 | 3 / 5 / 7 | 3,6 | 5 / 9 / 13 |
| Experimento | jato, pisada, investida (8 a 8,7) | 8,8 a 9,9 | 2 / 4 / 5 | 4,4 a 5 | 4 / 7 / 9 |
| Experimento | avanço, espinhos, lascas, salto, mangueiras, descarga (9 a 10) | 10,4 a 12,2 | 2 / 3 / 4 | 5,2 a 6,1 | 3 / 5 / 8 |

Tempo de luta: conta com 5 a 7 de dano por segundo de um personagem do nível indicado (couraça 4 já descontada), mais o
que cada luta obriga a esperar. Não foi medido no jogo.

## Próximos (aprovados pelo Luis em 2026-12-23: "Li e adorei TUDO!!!")
| Chefe | Ideia central | Fase que muda tudo |
|---|---|---|
| Capitão Bandido | Duelo sujo, rápido, com fintas | Joga areia e luta em dupla com um arqueiro que muda de telhado |
| Clériga Corrompida | Ritual que precisa ser interrompido | O altar cura; quebrar os selos em volta para voltar a feri-la |
| Guardião de Gelo | Lento e imenso, terreno escorregadio | O chão congela em anéis e só sobra um caminho seguro por vez |
| Devorador da Selva | Puxa e prende | Engole um jogador, e o grupo precisa quebrar a postura para soltá-lo |
| Zéfira | Refazer junto com o Arquipélago (0.16) | A definir com a história |
