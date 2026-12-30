# Famílias de inimigos (0.16.10): como ler os alvos

`escolhido_<nome>.png` manda; `vista_<nome>.jpg` ajuda com lado e costas. Se divergirem, vale o escolhido. Regras e tempos: `CONTRATO.md`.

- **desbotado_protetor (desbotado_manto):** capuz fundo com rosto vazio e dois olhos violeta; gola em camadas; braços abertos seguram o manto, que
  forma um muro de quase 2 blocos de largura; correntes enferrujadas em X no peito; barra rasgada; cubinhos cinza soltos na borda. Em repouso os
  braços ficam mais baixos e o manto semicerrado; na guarda ele abre inteiro. Tons do manto separados por uns 20% de valor, para ler à noite.
- **sem_volta_atirador (sem_volta_abutre):** a vista do meio é 3/4, não perfil. De lado: tronco inclinado uns 25 graus, crânio com bico de 10 px
  apontado para baixo, papo redondo escuro com veios vermelhos de uns 8 px à frente do peito, penas em camadas nas costas e nos braços, pernas finas de ave.
  O papo cresce uns 40% no preparo.
- **quebra_jura_protetor (quebra_jura_casulo):** pele lilás com veios, rosto triste, coroa de espinhos, túnica rasgada, duas rosas murchas. A meia-lua
  de pétalas sai das costas. As vistas mostram uma asa só: são DUAS, em par, uma de cada lado. Cada pétala tem osso próprio na base: na guarda elas
  fecham à frente e escondem o corpo; ao atacar abrem de uma vez. Rosto liso na vista de lado é erro do gerador.
- **carcereiro_atirador (carcereiro_besteiro):** a vista do meio é 3/4. Capacete de cobre rebitado com fenda, manto azul-escuro, corrente em
  diagonal, chaves e grilhões no cinto, braço direito com linhas azuis claras: traços simples, SEM parecer letra ou número. A besta está sempre nas
  mãos (frente e costas da vista a esqueceram) e tem um grilhão quadrado na ponta, que some depois do tiro e volta na recuperação.
- **oco_atirador (oco_catapulta):** autômato de cobre oxidado curvado para a frente, braços compridos quase no chão, musgo e cipós, buraco no peito com
  brasa, catapulta de madeira e cobre nas costas. O braço da catapulta tem osso próprio, com o bloco em brasa que some no lançamento.

## Procissão (neve)
Traço da família: lã verde-petróleo escura e branco-osso endurecida de gelo, pele cinza-azulada, gelo que escorre em dentes, fita vermelha apagada
como única cor quente. Tristes, não monstruosos.
- **neve_andarilho (procissao_andarilho):** careca coberto de gelo, magro, descalço, túnica rasgada, fita no braço ESQUERDO dele. Dois machados de
  gelo, um em cada mão, do tamanho do escolhido (as vistas os encolheram). Corpo sempre inclinado para a frente.
- **neve_lanterneiro (procissao_lanterneiro):** corcunda, capuz com gelo, manto branco-osso, cinto vermelho. Cajado de gancho na mão DIREITA dele e
  turíbulo com chama azul pendurado na esquerda. O turíbulo tem osso próprio e balança; no preparo sobe girando, e a luz sai dele.
- **neve_carregador (procissao_carregador):** enorme e curvado, porta de santuário nas COSTAS com duas cintas vermelhas e duas lanternas azuis
  pequenas, dois cajados. A porta tem osso próprio: em idle e move vai nas costas; em `guard_in` ele larga o peso à frente e a segura como muro, com os
  cajados presos ao corpo; em `guard_out` ela volta às costas. No ataque ele a gira por cima e bate com ela no chão à frente.
- **neve_lider (procissao_guia):** o mais alto, rosto coberto por pingentes de gelo, aro de madeira atrás da cabeça com pingentes, manto longo com
  estola, cauda de fita vermelha do lado esquerdo dele, barra de gelo no chão. Cajado com sino de gelo na mão DIREITA dele; o sino tem osso próprio e toca em `special_attack`.
  O caco azul solto no canto do recorte é da figura vizinha: ignorar.

## Tripulação da maré (costa)
Nesta família a COR DA PELE vem das vistas, não do escolhido: cinza-azulada pálida, com coral rosa e laranja em pontos pequenos e cracas brancas.
Não pode lembrar o Afogado do Minecraft (nada de verde-água na pele). O resto segue o escolhido e `familia_costa_1.jpg`, onde as quatro figuras
estão inteiras. Traço comum: azul-marinho e marrom de marinheiro apodrecido, corda, latão fosco, olhos amarelo-claros.
- **costa_marujo (mare_marujo):** gorro azul, corda cruzada no peito e na cintura, gancho enferrujado na mão DIREITA dele, manga ESQUERDA
  aberta em algas que balançam (ossos em cadeia). Corre inclinado, com o gancho puxado para trás.
- **costa_arpoador (mare_arpoador):** magro e curvado, colete marrom aberto, barril de arpões nas costas, arpão na diagonal com as duas mãos.
  O arpão some no tiro; na recuperação ele puxa outro do barril.
- **costa_casco (mare_casco):** o mais largo, gola de marinheiro, calça rasgada, descalço, pedaço de casco no braço ESQUERDO dele, da altura do
  ombro ao tornozelo, com cracas e algas. O casco tem osso próprio: na guarda vem à frente do corpo inteiro. Mão direita grande e fechada.
- **costa_capitao (mare_capitao):** cabelo de algas que cobre parte do rosto e balança, casaco longo azul com friso de latão gasto e dragonas,
  bota na perna direita dele e perna de PAU na esquerda (o passo manca). Âncora do lado DIREITO dele, corrente que passa pelo chão até a mão
  esquerda. Âncora e corrente em ossos próprios: arrastam no move, giram em `attack`, somem no lançamento (`special_attack`) e voltam em
  `special_recovery`.
