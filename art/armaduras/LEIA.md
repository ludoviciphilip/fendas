# Armaduras: guia de quem modela

Um arquivo por conjunto, `art/armaduras/<id>.py`, com `def monta(A)`. Leia `kit.py` inteiro e use `ferro.py` como exemplo de estrutura e nível.
Prévia (1 s): `cd art/armaduras && ulimit -S -v 2500000 && /usr/bin/python3 kit.py <id> <saida.png>` (concept, 3/4, frente, lado, costas, 3/4 de costas).

**Alvo:** `docs/concept/armaduras/escolhidas/<id>.png` (frente; vale mais que tudo) e `docs/concept/turnaround/armaduras/<id>_1.*` (lado e costas).
Amostre a paleta nas imagens. A silhueta e os três traços mais marcantes têm de ser reconhecidos de longe.

- **Quatro peças que funcionam sozinhas:** elmo, peito (tronco, ombros, braços, capa), calca (cintura, abas, coxas), bota (joelho para baixo). O jogador pode
  misturar conjuntos, então nenhuma peça pode depender de outra para tapar um buraco. Cinto alto é do peito; saia e abas são da calca.
- **Calça cobre a perna até y .4** (forro liso a .3 do corpo), senão a roupa da skin aparece entre as botas.
- **Volume:** camadas sobrepostas com degraus de .4 a 1.5 px. 45 a 90 caixas por conjunto (Switch 2). Textura de até 256.
- **Nada na mesma altura:** duas faces no mesmo plano piscam. Deixe pelo menos .1 entre elas, e .3 entre a peça e o corpo.
- **Movimento:** saia e abas em `saia_r`/`saia_l`, capa em `capa` (o jogo balança). Nada longo e rígido preso ao `body` abaixo de y 11, ou as pernas atravessam.
  Caixas do braço ficam em x -10..-3.7; ombreira enorme pode subir, mas não entrar na cabeça (x além de -4.8 acima de y 25).
- **Primeira pessoa e visão:** elmo tapado de todos os lados, inclusive nuca e topo. Rosto na sombra = face preta, não furo.
- **Textura:** planos de luz limpos, 3 a 4 tons, linha escura nas bordas, poucas manchas. Nada de ruído por pixel. Desenhos importantes à mão com `desenho`.
- **Brilho:** a tinta devolve `(cor, True)`. Pouco e fino; precisa de moldura escura em volta.
- **Pena, chama, espinho, chifre:** caixas giradas, com a base encaixada. Franja rasgada com `rasgado`, não com caixas soltas.
- Três rodadas no mínimo: gere a folha, OLHE, liste as diferenças para o concept, corrija. Teste também andando:
  `kit.py <id> <saida> '{"rightLeg":[35,0,0],"leftLeg":[-35,0,0],"rightArm":[-35,0,0],"leftArm":[35,0,0]}'`.
- Não edite `kit.py` nem arquivos de outros conjuntos; ajudante novo fica no seu arquivo.
- **Prévia (corrigida):** agora mostra o que o jogo mostra. x negativo = direita do personagem = à esquerda de quem olha de frente, igual ao concept.
  A exportação converte giro e faces para a convenção do jogo; continue escrevendo como antes.
