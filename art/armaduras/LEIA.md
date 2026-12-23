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

# Cortes femininos (`<id>_f.py`)

Exemplo e nível: `rosa_negra_f.py` (leia inteiro). Alvo: `docs/concept/armaduras_f/escolhidas/<id>.png`; lado e costas em `docs/concept/turnaround/armaduras_f/<id>_1.jpg`,
com os erros conhecidos dessas vistas em `docs/concept/turnaround/armaduras_f/LEIA.md`. Tom: glamour sombrio, justo, com fenda e decote, ainda com cara de armadura.
Tudo o que está acima continua valendo, com estas diferenças:

- **Pele não se pinta**, porque cada skin tem a sua. Decote, ombros, braços nus e fenda são RENDA/tule escuro com poucos furos (`renda` do exemplo) ou couro/placa fina.
- **Cabelo não se modela:** fica o da skin. Coroa, chifre, véu e máscara ficam a pelo menos .75 da cabeça (a camada de cabelo da skin tem .5). O elmo pode deixar o rosto à vista.
- **Cintura fina é contraste:** o tronco da skin tem 8 px e não encolhe (mínimo x -4.4..4.4). Quem afina é o busto, o quadril (até 5.5) e a barra larga.
- **Saia longa:** anéis sobrepostos, metade em `saia_r` e metade em `saia_l`, com fenda; o degrau de baixo entra sob o de cima, sem vão. O que arrasta atrás vai em `cauda`
  (osso novo do tronco), sem passar de y .2 nem de z 9. Saia de baile: meia-largura até 10 na barra.
- **Passada curta:** quem usa vestido longo anda com 35% da passada. Teste andando com
  `'{"rightLeg":[12,0,0],"leftLeg":[-12,0,0],"rightArm":[-30,0,0],"leftArm":[30,0,0]}'`; saia curta ou calça usa a passada inteira (35).
- Desenho contínuo entre anéis: use a altura do anel para as dobras continuarem (`drapeado`).
- Até 120 caixas nos vestidos, 90 nos outros. Disco ou halo atrás da cabeça encosta na nuca ou tem haste.
