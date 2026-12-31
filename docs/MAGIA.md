# Sistema de magia (planejamento)

Aberto em 2026-12-23. Nada daqui está no jogo. **Pedido** = palavra do Luis; **Proposta** = sugestão ainda sem aprovação.

## Pedido
- Sistema completo, com muitas possibilidades e liberdade. Magias, feitiços e encantamentos novos.
- Cajados e selos novos, cada um com concept próprio, além de modelos novos para os atuais.
- **Elementais**, com subcategorias: fogo, elétrico, água etc.
- **Manipulação da realidade:** pontes translúcidas de mana sob o jogador (úteis no Arquipélago); envolver jogador, bloco ou mob em mana
  e movê-lo com o mouse.
- **Necromancia**, malvista por alguns povos. **Familiares** conquistados no mundo, com bônus para o grupo.
- **Maldições e bênçãos.**
- **Cineses:** umbracinese, fotocinese, biocinese, cronocinese etc.
- **Ilusão, transmutação e adivinhação** (esta ajuda na lore e guia nas missões).
- **Flutuação e voo**, muito estiloso e com animações.
- **Tecnologia:** combina com a raça dos Forjados e leva qualidade de vida, como o voo, às outras classes.
- **Povos com personalidade:** uns amigáveis, outros orgulhosos ou preconceituosos com certas raças. Isso muda a facilidade de se aproximar.
- **Ponte de mana:** o mago sustenta a ponte, e ela gasta mana por segundo conforme o tamanho. Quanto maior, mais cara.
- **Aprovado (23/12):** estados que reagem, elemento + forma, domínios, tecnologia com carga, preconceito que atrapalha mas não fecha a porta.
- **Magias prontas primeiro; criar a própria depois**, para magos e feiticeiros já muito poderosos.
- Habilidades das raças jogáveis: melhorar em outra atualização.

## Viabilidade (declarações da API estável conferidas; nada prototipado)
| Ideia | Caminho | Risco |
|---|---|---|
| Ponte de mana | bloco próprio translúcido que some sozinho | limpar os blocos se o servidor cair; não apagar construção |
| Mover mob ou jogador | direção do olhar + impulso a cada tick | atraso com amigos longe; na câmera presa o mouse troca de alvo |
| Mover bloco | trocar por entidade e recolocar | baús e blocos com dados: proibir; respeitar construções |
| Voo | impulso contínuo + clipes próprios | sem trava de gravidade na API; é o maior risco, protótipo primeiro |
| Tempo | lentidão e parada por criatura, recuo do próprio jogador | não dá para parar o mundo; mudar a hora afeta todos |
| Ilusão | cópias como entidades; IA do mod muda de alvo | mobs do Minecraft obedecem menos |
| Adivinhação | rastro de partículas só para quem lançou, visões curtas | nunca revelar o que está marcado para descobrir jogando |
| Necromancia e familiares | entidades próprias | limite por jogador, Switch 2 |

## Proposta: liberdade por combinação
- **Estados que reagem:** molhado + raio salta entre inimigos; molhado + gelo congela; óleo + fogo explode. As magias de amigos também combinam.
- **Formas:** o mesmo elemento sai como projétil, toque, área, muralha ou aura. Poucos elementos x poucas formas já rendem muitas magias.
- **Sem classe:** qualquer um aprende tudo; atributos, espaços de memória e catalisador limitam o que se leva por vez.
- **Uma cinese não é uma magia, é um domínio:** tem ataque, defesa e uso fora de luta.

## Proposta: tecnologia
- Usa Destreza + Inteligência e carga (bateria), não mana. Forjados têm vantagem; os outros usam com carga menor.
- Voo mágico é livre e gasta mana; voo tecnológico é mais rápido e gasta carga.

## Proposta: ordem
1. Base: estados, formas, domínios, catalisadores novos e protótipos de ponte, mover e voo.
2. Elementos, luz e sombra, bênçãos e maldições.
3. Realidade, voo, adivinhação.
4. Necromancia e familiares, com a reação dos povos.
5. Tempo, vida, ilusão, transmutação. 6. Tecnologia.

# Plano de trabalho da 0.15 (iniciada em 2026-12-24)
Autorizada pelo Luis no mesmo esquema da 0.14: fazer tudo, anotar as dúvidas e entregar no fim com a lista de testes. Ramo `v15`.
O que está abaixo e não está em "Pedido" é decisão de trabalho: pode mudar depois do teste dele. Tecnologia NÃO entra na 0.15.

## Regras de todas as magias
- Cada domínio tem ataque, defesa e uso fora de luta. Nenhuma magia é só uma cópia mais forte de outra.
- Um estado por elemento, e estados que reagem entre si, inclusive entre amigos. Chefe reage mais fraco, nunca é travado para sempre.
- Animação própria de conjuração, efeito em camadas (juntar, soltar, viajar, bater, sobrar) e dano só quando o efeito encosta.
- Sem círculos no chão, ou bem discretos. Efeito nunca esconde o inimigo; limite de efeitos ao mesmo tempo (cinco pessoas, Switch 2).
- Textos para jogador: sem ticks, fórmulas ou inglês. Cura sempre em porcentagem da vida.
- Nada que altere o mundo pode sobrar depois de queda do servidor, nem apagar construção, baú ou bloco com dados.
- Magias atuais continuam existindo, com os mesmos ids, e passam a usar a base nova.

## Domínios (atributo)
| Domínio | Magias novas previstas |
|---|---|
| Fogo (INT) | cone de labareda, muralha de chamas, brasa que ilumina e derrete |
| Água (INT) | jato que molha e empurra, bolha que protege e deixa respirar, chuva que apaga fogo e molha a área |
| Gelo e raio (INT) | trilha de gelo sobre a água, raio que salta entre molhados |
| Luz (FÉ) e sombra (INT+FÉ) | lança solar, espelho de luz, farol; garra, manto, poço de sombra |
| Bênçãos (FÉ) e maldições (INT+FÉ) | força, amparo, vigília; peso, silêncio, elo que divide o dano |
| Realidade (INT) | ponte de mana, mão de mana (mover bloco, criatura ou jogador), flutuar e voar |
| Adivinhação (INT+FÉ) | fio até o objetivo da missão, olho distante, ler o inimigo |
| Necromancia (INT+FÉ) | erguer ossos, osso que protege, último suspiro |
| Familiares (FÉ, um pouco de INT) | conquistados no mundo, um por vez, cada um com bônus para o grupo |
| Tempo (INT) | lentidão, voltar alguns segundos, apressar |
| Vida (FÉ) | raízes, dar a própria vida a um amigo, fazer crescer |
| Ilusão (INT) | cópias, sumir, medo |
| Transmutação (INT) | pele de pedra, trocar material, arma mudada por um tempo |

## Levas
1. Base (estados, formas, conjuração) com fogo, água, gelo e raio; realidade (ponte, mão, voo); poções e encantamentos.
2. Luz, sombra, bênçãos, maldições; necromancia, familiares e a reação dos povos; tempo, vida, ilusão, transmutação, adivinhação.
3. Cajados e selos novos (concept aprovado pelo Luis antes do modelo), animações por domínio, lojas e onde cada magia é encontrada, equilíbrio.

## Decisões do Luis (2026-12-24, à tarde)
- **Necromancia perto da vila de quem a detesta** custa respeito, sem fechar a porta: "acho que isso é o ideal".
- **Familiar caído volta, mas a algum custo**, "como gastar mana ou algo do tipo".
- **Voo:** gostou da animação (Mudapele); polir mais, "deixando o corpo inclinado e tals". Vale para o voo mágico também.
- **Cajados e selos:** preparar os desenhos e ESPERAR a escolha dele. "Alguns cajados e selos básicos vc pode fazer sozinho."
- **Ideias dele para guiar junto, NÃO implementar sem ele:** sistema de **catalisadores** além de cajados e selos; **orbes mágicos** que
  substituem o ataque básico das classes mágicas; "um combate todo para esse estilo de jogo". Até lá: base e o que já está decidido.

## Dúvidas para o Luis
1. Óleo: o estado e a explosão existem, mas nada aplica óleo. Um frasco para arremessar?
2. Água causa dano Arcano. Criar o tipo Água nas fraquezas?
3. A Chuva apaga fogo do mundo de vez (menos o que nunca apaga). Pode?
4. Ponte e voo continuam ao trocar para a espada; para desligar, usar de novo com o cajado. Bom assim?
5. A Mão de Mana pode mover blocos de construções, inclusive de vilas. Proteger algum lugar?
6. Voo: Inteligência 30 e 7 de mana por segundo. Cedo, tarde?
7. Poções: um intervalo de 20 s por tipo (cura, mana, fôlego), ou um só para todas?
8. Encantar para outra pessoa: quem recebe paga; só no Santuário. Bom?
9. Livros de nível alto achados no mundo continuam valendo na bigorna?
10. Encantador: Inteligência 14 (nível IV) e 20 (V) para si; 18 e 24 para outra pessoa.
11. Elo: o segundo alvo leva uma parte A MAIS (como está), ou o dano é dividido entre os dois?
12. Terceira bênção: troca a mais antiga (como está) ou é recusada?
13. Manto de Sombra não engana chefes com luta própria. Bom?
14. Povos: Feéricos, Ventanos e Herdeiros detestam necromancia; Mudapeles e Forjados toleram; Shadar-kai respeitam. Concorda?
15. Perder respeito com o PRÓPRIO povo pode travar por um tempo um poder de raça já ganho. Pode?
16. Familiar caído volta prendendo 15% da mana máxima (até 45%) até a pessoa dormir ou descansar. É o custo que você imaginou?
17. Chamar o familiar pela página do Diário, ou por uma habilidade?
18. Os quatro familiares e o servo de ossos têm modelo simples, feito sem concept: aprova ou quer concept próprio?
19. Voo: inclinação de uns 42 graus para a frente e quase deitado no rápido. O cajado fica para trás; prefere em pé?
20. Véu do Esquecido é invisibilidade. Serve, ou você imagina um disfarce visível?
21. Retroceder volta 5 segundos e devolve 60% da vida perdida. Boa medida?
22. Florescer (plantações): 70 de mana e 3 minutos de recarga; funciona em vila. Bom?
23. Apressar também acelera os poderes de raça, inclusive os longos. Pode?
24. Transmutar copia o bloco olhado numa pilha do mesmo grupo (barra primeiro). Terra grossa ficou de fora (daria lucro pela bancada). Bom?
25. Fio do Destino recusa segredos e a trilha principal; sem missão, leva a um lugar já conhecido. É isso?
26. Ler o Inimigo revela e registra todas as fraquezas. Pode, ou só as já sentidas em luta?
27. Miragem é um vulto lilás com o seu nome (a pele não dá para copiar). Quer modelo com concept?

## Limites conhecidos
- Criaturas do Minecraft obedecem menos: medo, véu e lentidão valem por inteiro só nos inimigos das Fendas.
- Mão esquerda em primeira pessoa (cajado e selo): posição estimada, precisa de print.
- Silêncio só atrasa mini-chefes; o Espelho devolve tiros das Fendas, não a flecha comum do jogo.

## Decisões do Luis (noite de 24/12)
- Desenhos escolhidos (docs/concept/catalisadores): Erudito 2 (livro de pedra), Tormenta 1 (forquilha com raio preso), Ventania 2 (cata-vento pássaro), Ossos 3 (mão com orbe), Familiares 2 (totens), Selo da Aurora 1 (meio sol), Selo do Eclipse 2 (dois crescentes).
- **Artefatos flutuantes** (ideia da namorada): flutuam em volta do personagem e canalizam magias; cada um representa um elemento ou tem uma história. Para a build de mago completo: o ataque básico é à distância, lançando magia; o artefato também pode assumir uma forma e atacar como arma, sem modelo de espada, "algo bem mágico". Foco em maestria de feitiços.
- Também: varinhas bem estilizadas, vassouras mágicas para voar, "coisas bem do universo de magia e bruxaria".
- **Maestria de feitiços:** as magias ficam cada vez mais fortes até o nível máximo.
- Artefato flutuante ocupa a MÃO SECUNDÁRIA, com cajado ou varinha na principal. Primeiros quatro: fogo, gelo, raio e sombra.
- Maestria: cinco níveis, com o uso contra inimigos de verdade; no nível 5 a pessoa ESCOLHE ENTRE DOIS CAMINHOS.
- Familiares: concepts novos e modelos refeitos a partir deles (autorizado sem aprovação prévia).
- Cajados e selos: efeito vivo próprio, luz e movimento em todos; olhos do pássaro no da Ventania. Cada um com um comportamento em repouso e outro ao conjurar (Erudito: livro que balança aberto e vira páginas ao ser usado). Ícones refeitos.

## Decisões do Luis (25/12, depois da 0.15.4)
- **Conjuração com peso:** toda magia tem animação de invocação e uma AURA envolvendo o mago; magias mais poderosas levam mais tempo. Tomar dano CANCELA a magia. Por isso existem magias de barreira e escudo, para segurar o dano enquanto se conjura.
- **Magias contínuas:** por exemplo uma rajada de fogo que sai enquanto houver mana, consumindo por segundo.
- Voo: mais mágico, com mais efeitos e uma aura.
- Selos têm poucos encantamentos: criar mais. As elementais são as mais fracas de todas: reforçar.
- Gostou MUITO de Realidade e Bênçãos; Tempo é legal, "apesar de ser básico". Cajados vivos aprovados.
- Defeitos: a bênção não mostra efeito em quem a recebe; o servo de ossos nasce enterrado; Transmutar não se deixa usar; o fogo da Arma Mudada anda atrasado em relação à espada.

### Regras adotadas (a confirmar com ele)
- Tempos: rápida 0,4 s; média 1 s; forte 1,8 s; suprema 3 s. Barreira sai em 0,25 s.
- Golpe que tira vida cancela. Dano parado (fogo no corpo, veneno, fome) não cancela, e golpe absorvido por barreira também não.
- Cancelada não gasta mana; espera 1 s para tentar de novo.
- Contínua de ataque também para com golpe; voo, ponte e flutuar não.
- **Florescer** cresce COMPLETAMENTE; a recarga cai (e cairá muito mais com a maestria). Recarga adotada por ora: 1 minuto.
- Familiares: nascem enterrados (0.15.4), a Gralha não pousa, e os inimigos precisam atacar o lobo de verdade.
- Aprovados no teste: ilusão, adivinhação, poções, olhos e marcas, espada e enxada em terceira pessoa.
- Pedido: um comando que agilize os testes que faltam (`/fendas:teste`).

### Como ficou na 0.15.5 (decisões de trabalho, a confirmar com o Luis)
- Lava não desfaz a magia; queda que fere desfaz; trocar o item da mão desfaz.
- A Bolha engole o golpe inteiro até estourar. Amparo e Osso Guardião só reduzem, e o golpe ainda desfaz.
- As barreiras absorvem antes de a Vigília decidir se salva.
- Aura da conjuração é camada no próprio jogador (sem atraso); em primeira pessoa fica só o sinal na mão.

## Armaduras mágicas (pedido do Luis, 25/12)
- Palavras dele: "Novas armaduras com temática mágica, assim como a combat update 1 teve as armaduras dos melee e rangeds, a combat update 2 terá armaduras mágicas para os magos, feiticeiros, bruxas e druidas".
- Mesmo caminho das outras: concept com três opções, aprovação (vestidos também com a namorada), turnaround, modelagem, versões feminina e masculina, habilidade só com as quatro peças, aparência livre, material de chefe + Ferreiro.
- As habilidades devem conversar com a conjuração com peso (tempo, barreira, golpe que cancela, contínuas, artefatos e maestria).

### Escolhas do Luis (25/12), nas folhas `docs/concept/folha_magia_*.jpg`
Sete conjuntos. Onde ele deu um número só, vale para o corte feminino e o masculino (confirmado por ele).
| Conjunto | Feminino | Masculino |
|---|---|---|
| Viúva da Lua | 1 | 3 |
| Rainha da Lua (sétimo conjunto) | 2 | 3 da folha feminina |
| Astrônomo Cego | 2 | 2 |
| Vidraça Partida | 2 e 3 | 2 e 3 |
| Bruxa do Pântano | 1, 2 e 3 | 1, 2 e 3 |
| Coração do Bosque | 2 | 2 |
| Pele das Estações | 1 | 1 |
- Mais de um número = visuais diferentes do mesmo conjunto (mesma proteção e habilidade).
- A namorada dele ainda vai ver a Viúva e a Rainha: se escolher outra, entra também.
- **Artefatos:** Fogo 1 (serpente), Gelo 1 (lua de gelo), Raio 2 (chicote), Sombra 1 (mão).

## Magia no mundo (ideia do Luis, 25/12)
- Palavras dele: "magia no mundo -> novas estruturas com a temática mágica: uma academia de magia (bem estilo hogwarts ou Raya Lucaria), casas de bruxas, covens, centros alquimicos etc; novos NPCs das classes mágicas espalhados pelo mundo tanto pacíficos quanto hostis. Alguns bosses novos, em algumas dessas estruturas."
- "Uma coisa também para pensarmos é um rework do sistema de alquimia no minecraft." Ainda é para PENSAR com ele: propor antes de fazer.
- Caminho: proposta, concepts, aprovação, construção. Hogwarts e Raya Lucaria são clima, não cópia.
- **Decidido (Luis, 25/12):** Academia pacífica com uma ala perigosa (não uma dungeon inteira). Concepts das cinco estruturas autorizados,
  depois dos das armaduras: Academia, casa de bruxa, coven, casa alquímica e círculo druida.
- **Chefes propostos, ainda sem resposta dele:** Reitor (troca de escola de magia por fase), Três Irmãs (coven) e um experimento que muda de elemento.

## Alquimia (ideia aprovada pelo Luis, 25/12: "adorei a ideia da Alquimia!")
- Caldeirão: ingredientes com propriedades, receitas descobertas misturando e guardadas no Diário; poções, óleos para armas e frascos de
  arremesso; maestria própria.
- O suporte de poções continua, mas ele acha "meio redundante". Solução dele: poções novas, "até para a classe das bruxas". O caldeirão
  precisa de poções que o suporte não faz.
- **Decidido (Luis, 25/12):** poções de bruxa abertas a todos, com vantagem para quem veste a Bruxa do Pântano. A alquimia sai da 0.15 e vira
  uma versão menor só dela, logo depois.
- **Proposta aprovada ("Adorei suas ideias!!"):** elixires (Sangue de Prata: a próxima magia não é cancelada por golpe; Olho de Coruja: revela
  inimigos e segredos), óleos de arma (fogo, gelo, sagrado), frascos de arremesso (névoa, ácido, gelo) e poções de bruxa (Troca-Pele, Beijo do
  Sapo, Filtro da Mentira, Lágrima da Lua). Poção forte cobra um preço; mistura errada também dá resultado; bruxas do mundo ensinam receitas
  em troca de favores. O suporte continua com as poções do Minecraft.

### Alquimia no jogo (0.15.54)
- **Caldeirão:** o do Minecraft, com água e fogo embaixo (fogueira acesa, fogo ou magma). Os das casas de bruxa, da casa alquímica e do
  coven servem como estão. Abre com a mão vazia ou segurando um ingrediente; agachado, ou com balde, garrafa, tinta ou couro, é o jogo de
  sempre. A água não se gasta.
- **Nada se perde:** nada fica guardado no bloco; os ingredientes saem da mochila no mesmo instante em que o preparo entra. Uma pessoa
  por caldeirão; fechar, sair ou quebrar o bloco solta a vez.
- **Regra:** três ingredientes diferentes, duas marcas cada; quente/frio, luz/sombra e vida/veneno se anulam; o conjunto das marcas que
  aparecem duas vezes ou mais decide. As propriedades só aparecem depois do primeiro uso. Sem receita sai Borra, às vezes com um
  acontecimento inofensivo; quase acerto dá dica.
- **Maestria:** 5 níveis (0, 40, 100, 190 e 300 pontos). Descobrir dá 20; repetir dá 3, só nas 8 primeiras repetições de cada receita.
  Força do item 1, 1, 2, 2, 3; render um a mais até 20%; poupar um ingrediente até 20%. O conjunto Bruxa do Pântano soma 5% às duas
  chances nos preparos de bruxa (`vantagemDeBruxa(p)`, em `magia/caldeirao_vantagem.ts`).
- **Receitas:** descobertas misturando, ensinadas por Zulmira, Vó Candeia, Taboa, Silvério e Aroeira (um favor cada, sem requisito) ou
  anotadas em baús. Os ingredientes e as receitas não entram neste documento: estão em `magia/alquimia_dados.ts`.
- **Diário:** "Ofícios e Alquimia". **Código:** `magia/caldeirao*.ts`, `quests/alquimia_favores.ts`, `ui/diario_alquimia.ts`.
  **Teste:** `fendas:simalquimia`; `/fendas:teste`, "Alquimia (caldeirão)".
- **Para quem faz os efeitos:** os preparos que recebem força precisam não empilhar, senão `FORCA_ITEM` não grava.

### Preparos: como funcionam (0.15.54; números a confirmar em jogo)
Regras em `addon/src/magia/preparos_efeitos.ts` (tabela `NUM`), lista em `preparos_dados.ts`, visuais `pr_` no `gen_vfx.py`,
ícones em `gen_preparos.py`, prova em `fendas:simpreparos`. Força 1, 2 ou 3 vem da propriedade do item (`FORCA_ITEM`); por
isso cada preparo ocupa **uma vaga** (o jogo só aceita propriedade em item que não empilha).

| preparo | o que faz | força 1 / 2 / 3 | preço | comparação |
|---|---|---|---|---|
| Sangue de Prata | a próxima magia que levaria um golpe não se desfaz (gasta ao salvar; segura até 6 s de magia contínua) | espera 60 / 90 / 120 s | — | o Véu absorve dano; a prata só guarda a conjuração |
| Olho de Coruja | marca inimigos até 24 blocos (atrás de parede ou invisíveis, na superfície) e baús a 10, só para quem bebeu | 12 / 16 / 20 s | — | Visão Noturna dura minutos, mas não atravessa nada |
| Óleo de Brasa | +fogo por golpe e acende | +1,5 / 2 / 2,5; 20/26/32 golpes ou 2 / 2,5 / 3 min | — | abaixo da poção de Força (+3 em todo golpe) |
| Óleo de Geada | +gelo e deixa gelado | +1 / 1,5 / 2; idem | — | menos dano que o fogo, compensa com lentidão |
| Óleo Sagrado | só em mortos-vivos e quem é fraco ao sagrado | +4 / 5 / 6; idem | — | por volta de Julgamento II |
| Frasco de Névoa | área de 4: comuns perdem o alvo e quem está dentro | 7 / 9 / 11 s | — | o Véu do Esquecido dura 45 s, mas só fora de luta |
| Frasco de Ácido | área de 3,5: dano por segundo, postura e +12% de dano recebido (fortes: metade e +6%) | 6 / 7 / 8 s, 1,5 / 2 / 2,5 por s | — | Dano Instantâneo II dá 12 de uma vez; o ácido dá ~9 em 6 s e prepara o grupo |
| Frasco de Gelo | área de 4: gelado e lento (molhado congela), sem pôr bloco | 5 / 6,5 / 8 s | — | Lentidão arremessável dura mais; aqui é área |
| Troca-Pele | o tipo do inimigo mais perto não o vê nem o fere até você bater | 40 / 45 / 50 s | 20% mais dano recebido por 60 s | Invisibilidade engana mais gente e não cobra |
| Beijo do Sapo | pulo III, sem dano de queda, lodo ao cair | 30 / 40 / 50 s | depois, Lentidão II por 12 s | Salto II dura 1,5 min, mas a queda ainda fere |
| Filtro da Mentira | cópia parada chama até 8 comuns em 12 blocos | 7 / 8 / 9 s | um quarto da vida atual | Miragens: 30 de mana, três cópias andando, até 3 cada |
| Lágrima da Lua | só à noite: mana −20%, força da magia +15%, mana volta +25% | 90 / 105 / 120 s | 45 s de cansaço: força −15%, mana volta pela metade, Lentidão I | a fase da lua dá só −10% de mana |
| Borra | um de seis efeitos bobos; na plantação, avança um passo em 35% das vezes | — | — | adubo bem mais fraco que farinha de osso |

- Um elixir e uma poção de bruxa por vez: o novo troca o anterior, mas **o preço já começado continua**. Morrer apaga
  tudo (efeito e preço); sair ou reiniciar não apaga. Óleo: um por arma, gravado no item e no mundo; não muda desgaste nem
  encantamento, e não acrescenta dano quando o encantamento do mesmo elemento está no máximo (no meio, acrescenta em parte).
- Chefes e elites não caem em névoa, disfarce nem cópia, e a tela avisa quando há chefe por perto. Entre jogadores valem
  as regras de PvP (óleo passa pela metade).
- Presságio mexe um quarto do que mexe nas maldições: dano do ácido e duração de névoa, ácido, disfarce e cópia.
- Conjunto da Bruxa do Pântano: poções de bruxa 20% mais longas, preço igual. O gancho é `bruxaGancho.tem`.
- Limite: criaturas do Minecraft continuam andando atrás de quem usou névoa ou disfarce (o jogo não deixa trocar o alvo);
  no disfarce, o golpe delas é anulado.
- De fora do Olho de Coruja, de propósito: figurantes e cenas de missão, marcas e bilhetes de história, moradores; com uma
  missão em curso, também os baús.

## Véu de Aprendiz (pedido do Luis, 27/12; versão 0.15.34)
A primeira barreira das origens mágicas. Mago, Feiticeiro, Bruxo, Druida e Bardo já começam com ela aprendida e memorizada;
o Paladino não. Quem já tinha um personagem dessas origens também recebe (se não houver vaga, fica só aprendida). As outras
origens compram no Mercador de Magia por 8 penas.

- Sai com cajado, varinha, selo ou instrumento, sem exigir atributo. Custa 10 de mana e dura até quebrar ou 20 segundos.
- Segura **golpes**: 1 no começo, 2 na maestria 3 e 3 na maestria 5. Um golpe fraco também gasta um.
- O véu inteiro aguenta **10 de dano** (12 na maestria 3, 14 na 5): cada golpe tira dele o que couber, e ele se rasga quando
  acabam os golpes ou essa reserva. O que passar fere. Vários golpes do mesmo atacante quase juntos gastam um golpe só.
- A recarga de 12 segundos só começa quando o véu cai.
- Não segura fogo no corpo, veneno, fome, afogamento nem a queda no vazio. Não reflete. Não se soma com a Barreira Arcana,
  o Juramento da Luz nem a Bolha. O que ele segura inteiro não desfaz a magia que você está conjurando.
- Catalisador, sobrecarga e caminho de maestria não fazem o véu segurar mais.
- No quinto nível: **Constância** (recarga menor) ou **Fio Longo** (dura o dobro e custa menos mana).

A reserva (10, 12 e 14) fica sempre abaixo da Barreira Arcana de quem tem a mesma maestria, mesmo com a varinha mais simples.

## Maestria (feita em 25/12, à espera de teste)
- Cinco níveis por magia, em `addon/src/magia/maestria.ts`. Máximo com uns 170 usos de uma magia média.
- **Luis:** "entre 140 usos e 200 parece bom, mas talvez precise de rebalanceamento no futuro porque eu estimo que esse mod será longo".
  Rever perto da 1.0, com o ritmo real do grupo.

## Ideias aprovadas (Luis, 25/12: "Todas as ideias entram!! Adorei, pode seguir na ordem que vc sugeriu")
**Na 0.15, porque mudam a luta:**
1. Magias combinadas entre amigos: dois conjuram juntos e sai uma terceira (fogo + vento, água + raio, luz + sombra).
2. Duelo de feixes: duas contínuas que se chocam travam no ar; vence quem tiver mais mana ou maestria. Também contra chefes magos.
3. Refletir magia: barreira erguida no último instante devolve o feitiço inimigo (o parry do mago).

**Com a Academia e os covens:**
4. Grimório: livro 3D com magias, combinações e receitas; páginas perdidas pelo mundo.
5. Fases da lua: cada fase fortalece um tipo de magia; covens com ritual em certas noites.
6. Lugares de poder: mana volta mais rápido e um elemento fica mais forte; disputados por magos hostis.

**Depois da alquimia:**
7. Magia proibida: cobra vida máxima até descansar e muda o trato dos povos.
8. Criar a própria magia. A que mais fascinou o Luis: "uma das coisas mais daoras em um mod de mine".


## Artefatos: mana, ritmo e movimento (pedido do Luis, 26/12)
| | antes | agora |
|---|---|---|
| golpe de longe | devolve 3 de mana por acerto | gasta 3 |
| golpe de perto | devolve 6 | gasta 5 |
| Centelha do Aprendiz | como os outros | gasta 2 |
| sem mana | não mudava nada | o golpe sai com metade do dano e sem o efeito do elemento |
| ataque forte | 20 de mana, 0,7 s de preparo, 3 s sem golpe nenhum | 35 de mana, 0,9 s de preparo, 5 s de descanso só do forte |

- A mana é gasta uma vez por golpe, acerte ou não. Interromper o preparo do forte não gasta nada e não conta descanso.
- Tentar o forte cedo mostra quantos segundos faltam.
- Cada artefato se mexe ao golpear: recua, avança soltando o ataque e volta. O braseiro cospe, a lágrima gira e estala, o coração bate, o olho
  se arregala e a centelha pulsa. No preparo do forte ele sobe, cresce e treme.
- Marca da trava: asas douradas com um rubi (opção 3 do Luis), acima da cabeça, só para quem travou.

## Modo de trabalho (Luis, 25/12, com a máquina livre)
"pode seguir desenvolvendo tranquilamente, fazendo os pontos do roadmap dando atenção aos detalhes em cada um dos pontos que serão implementados. E subindo um ponto e subversão por vez". Combat update 3 depois da alquimia e antes do Arquipélago Vivo: aprovado.

## Escolhas do Luis em 25/12 (varinhas, vassouras, estruturas e PvP)
- **Varinhas:** Aprendiz 1, Lua 1, Bruxa 1, Estrelas 1 (`docs/concept/folha_varinhas.jpg`). Conjuram mais rápido que o cajado, com magias um pouco
  mais fracas; também comandam os artefatos.
- **Vassouras:** Bruxa 3, Lua 3, Vento 2, Floresta 2 (`docs/concept/folha_vassouras.jpg`). Montaria que voa gastando mana aos poucos; golpe forte
  derruba; não entra em arena de chefe.
- **Academia:** a 1, com o anel partido flutuante da 2. A 3, alagada sob a lua, vira uma estrutura nova.
- **Onde se aprende cada magia (Luis, 25/12, noite):** "seria legal deixar só alguns com o mercador e colocar outros para aprender na academia
  de magia, fica mais consistente com a lore e o world building, além de ser mais legal e incentivar a exploração". Entra JUNTO com a Academia,
  nunca antes: tirar da loja sem ter onde aprender trava o jogo. Quem já aprendeu não perde nada.
  - **Aprovado pelo Luis** ("pode seguir com essa divisão sim, concordo com as supremas!"), sobre as 72 magias: **Mercador** 16 (exigência até 10, mais Barreira Arcana e Escudo de Fé) e, desde a 0.15.34, o Véu de Aprendiz;
    **Academia** 39 feitiços e encantamentos, sendo 10 fortes só lá; **milagres** 12 com os Mestres Feéricos e, depois, na Abadia;
    **supremas** 5 fora de qualquer loja: conquista (prova da Academia, ala em ruínas, chefes).
  - Os Mestres das vilas continuam ensinando as médias da escola do povo. Pergaminhos de baú continuam, sem as supremas e sem as 10 fortes exclusivas.
  - Aprender, não só comprar: aula com o Mestre de Feitiços (penas e uma pequena prova com a própria magia) e livros achados na biblioteca.
  - Supremas (escolha minha, avisar o Luis): Meteoro na prova final da Academia; Tempestade no fundo da ala em ruínas; Florescer na primeira
    vitória contra o Devorador da Selva; Bênção da Vigília, contra a Clériga Corrompida; Último Canto, contra o Rei Sitiado.
  - Guardas da ala em ruínas não renascem até existir o chefe de lá.
  - O Diário precisa dar direção e distância da Academia. Lojas, wiki, `simlojas` e `como_conseguir` mudam juntos.
- **Primeira pessoa primeiro (Luis, 25/12, depois do coop):** "De mago, eu notei que é muito melhor jogar em primeira pessoa. Acho que em ranged
  no geral, inclusive". Magia, catalisadores, artefatos, arcos e armas de fogo: o efeito e o gesto são desenhados e conferidos em 1ª pessoa
  antes da 3ª, sem cobrir a mira. Corpo a corpo continua pensado na câmera de ação.
- **Gestos ao conjurar:** varinhas (pedido dele) e depois cajados ("vai ficar mto daora"), mais pesados: erguer, girar, bater a ponta no chão.
- **Bruxo é a classe de dano ao longo do tempo (Luis, 25/12):** "uma classe meio DOT". Magias e equipamentos novos dela seguem isso.
- **Casa de bruxa:** as três casas do desenho, cada bruxa numa diferente. **Coven:** a 2 da folha, três pedras em volta do fogo verde.
- **Casa alquímica:** a 1 como lugar pacífico; a 2, com o tanque quebrado, é a arena do experimento que muda de elemento.
- **Círculo druida:** a 4 da folha, a árvore das quatro estações.
- **Duelo de feixes:** além de mana e maestria, conta "inteligência ou fé, dependendo da build do jogador": o maior dos dois.
- **PvP (palavras dele):** "travar mira passar a funcionar em players tb e o PvP vir ativado por padrão para magias, duelos de feixe etc darem dano
  em outros jogadores. Com a possibilidade de desligar com comando sem op."

## As Três Irmãs, chefes do coven (aprovadas pelo Luis em 25/12)
- Palavras dele: "adorei a ideia das Três Irmãs! E acho que elas podem variar o estilo, uma puxando mais para assustadora outra para triste e
  outra para majestosa".
- Cada uma com o próprio jeito de lutar. A favorita da namorada vira a irmã principal e a base para ajustar a Bruxa do Pântano Alto.
- As bruxas das casas são mais simples e variadas, para não competir com elas.
- Desenhos: `docs/concept/tres_irmas/`.
- **Irmã assustadora: a 5 da `folha_irma_hag.jpg`** (velhinha de xale, corpo alto demais). Escolha do Luis em 25/12: "Gostei da Hag sendo a 5,
  apesar do 6 ser bem legal tbb".
- Propostas, a confirmar: na segunda fase ela vira a 4 (criatura do brejo); a 6 (chapéu de cogumelos e velas) vira moradora de uma das casas de bruxa.
- **Triste 1 (véu e lanterna) e Majestosa 1 (coroa de galhada, chama verde):** aprovadas em 25/12 ("As irmãs eu gostei das suas sugestões!!").

## Retorno da namorada do Luis (25/12): regra para as próximas roupas mágicas
- **Chapéu pontudo só em tipos específicos** (a bruxa do pântano, por exemplo). "a rainha da Lua não precisa de um chápeu, porque é uma rainha".
  Dependendo do conjunto, a cabeça puxa para CRISTAIS (coroa, tiara, auréola), e não para o chapéu clássico.
- **Bruxa do Pântano Alto:** aprovada, "uma bruxa do pantano tem que ser daquele jeito mesmo".
- **Viúva da Lua:** a 1, vestido preto e véu (é a que está no jogo).
- **Rainha da Lua Cheia feminina:** REFAZER o concept. Mais majestosa, vestidão, com a Viúva 2 como referência da silhueta e cristais.
  O masculino (coroa de cristais) não foi comentado e fica.
- **Referência dela para bruxa do pântano:** Ethel, de Baldur's Gate 3, no arquétipo da Hag. Só o arquétipo, nunca o desenho: velha acolhedora
  demais por fora, criatura do brejo por dentro.

## Lua da Viúva, magia especial do conjunto (pedido do Luis, 25/12)
- Palavras dele: "Invova e canaliza uma lua a qual atribui um buff temporário de dano necrótico e resistência sagrada. A viúva enquanto estiver
  usufruindo desse buff durante um período de tempo, seus feitiços e habilidades do set causarão mais dano de sacrado e sombrio/necrótico."
- Necrótico = Trevas no mod. Só com as quatro peças. Números iniciais, a ajustar no jogo: +20% de Trevas e de Sagrado, 30% menos dano
  Sagrado recebido, 20 s de efeito, 60 s de descanso. A meia mana com pouca vida continua.

Feito na 0.15.15 (`magia/lua_viuva.ts`, `scripts/gen_lua.py`, `fendas:simluaviuva`): 70 de mana, canto de força suprema, 20 s, descanso de 60 s.
Nenhum golpe de inimigo carrega tipo de dano, então a resistência a Sagrado só vale hoje contra outros jogadores (PvP).

## Bardos (aprovados pelo Luis em 25/12; versão 0.15.15)
- Palavras dele: "Implementar magias e equipamentos para bardos também é muito legal! Eles causam mais dano de trovão porque é o equivalente ao
  som, a explosão e a contato. Com bastante controle de grupo e ataque em área".
- Trovão = Tempestade no mod.
- Decidido ("Pode seguir com todas as suas sugestões pro bardo"): classe Bardo, instrumentos usáveis por outros com menos força; Fé e Destreza;
  antes da Academia. Alaúde (acordes em cone), tambor de guerra (ondas em volta, empurra e derruba), flauta ou harpa (adormece, atrai, confunde);
  músicas sustentadas que gastam mana e fortalecem o grupo; tocar no ritmo fortalece o próximo acorde; chefe só perde postura.
- **Direção de arte da namorada:** "Exemplos de como bardas podem n ser básicas e sem sal ou caricatas". Ela mandou duas referências: uma dançarina
  de deserto e lua, com véus ao vento e harpa de cristal que flutua; e uma cantora do fundo do mar, com cabelo e tecido que viram água e lira dourada
  que flutua. Regra: cada bardo tem um MUNDO próprio, instrumento flutuando perto da mão, tecido em movimento, ouro trabalhado.
  Nunca: chapéu com pena, colete de trovador, roupa de bobo. Referência é clima, nunca cópia.
- **Ópera da Tempestade APROVADA** (3 e 6 da `folha_bardos.jpg`). Lua do Deserto e Mar Profundo RECUSADOS pelo Luis em 25/12: "o 1 e o 2 são bem
  cópias das referências, o terceiro ficou muito foda. Acho que é melhor substituir os dois primeiros por opções originais nossas". Saem junto a
  lira de água e o alaúde de lua. Lição: da referência se tira o princípio, nunca o tema, as cores nem o instrumento.
- **Mundos novos aprovados em 25/12** ("O modelo dos bardos, tá mto daora também!!!"): entram Carrilhão e Fiandeira com a Ópera; a Cigarra fica guardada.
  Desenhos em `docs/concept/bardos2/`: **Carrilhão** (torre de sinos), **Cigarra de Âmbar** (insetos) e
  **Fiandeira de Cordas** (tear).

### Regras feitas (`magia/bardo*.ts`, `fendas:simbardo`, `/fendas:teste` > Kit do Bardo)
- **Origem Bardo:** Fé 8 e Destreza 8 no começo (antes do povo), Mente 5, Vigor 3. Passiva Virtuose: nas outras origens o instrumento
  rende 25% menos. Começa com o violino, três poções, Estrondo e Marcha do Trovão. Sem Centelha: o instrumento já tem o golpe dele, e
  a Centelha só funciona com cajado, varinha ou selo.
- **Instrumentos** (mão principal; catalisador só de canções). Golpear toca; Agachar e golpear prepara o forte (0,9 s, 18 de mana, 5 s
  de descanso; esquivar, atordoamento ou troca de item desistem sem cobrar). Sem mana o acorde sai com metade do dano e sem controle.
- **Ritmo:** a janela abre quando soa o tique com a nota na tela (do aviso até 0,7 s depois, com 0,15 s de folga antes). No ritmo +20%
  de dano; fora dele nada acontece.

| Instrumento | Ciclo | Dano no começo (no ritmo) | Alvos | Mana por acorde | Controle | Onde |
|---|---|---|---|---|---|---|
| Violino | 0,75 s | 5,4 (6,5) | cone de 7 blocos | 2 | 3º no ritmo salta para 3 | Mercador 10, bancada |
| Tambores | 1,3 s | 7,7 (9,2) | volta, 4 blocos | 5 | empurra; no ritmo derruba 1 s | Mercador 25, bancada |
| Carrilhão | 1,5 s | 9,5 (11,4) | frente, 5 blocos | 5 | muita postura, atordoa | Mercador 40, nível 6 |
| Harpa | 1,1 s | 5,1 (6,1) | 4 ligados, 10 blocos | 4 | lentidão, 30% do dano repartido; no ritmo adormece 1 | Mercador 40, nível 6 |

Os quatro também são vendidos na Academia.

| Canção | Exige | Mana | Recarga | O que faz | Onde |
|---|---|---|---|---|---|
| Estrondo | Fé 8, Des 8 | 15 | 8 s | 10 de dano em área à frente, postura, empurra | Mercador |
| Marcha do Trovão | Fé 8 | 8 + 4/s | 3 s | 7 de fôlego por segundo e pressa ao grupo (12 blocos) | Mercador |
| Canto do Abrigo | Fé 14, Des 12 | 12 + 5/s | 5 s | grupo sofre 15% menos; não soma | Academia |
| Coro Hipnótico | Fé 12, Des 12 | 25 | 20 s | comuns andam até a voz por 5 s | Academia |
| Acalanto | Fé 14, Des 12 | 30 | 25 s | adormece comuns por 6 s; dano acorda | Academia |
| Grande Final | Fé 16, Des 16 | 50 | 30 s | três trovões, até 7 blocos, o último derruba | só Academia |

- Chefe e inimigo forte só perdem postura. Depois de atordoado (4 s), adormecido ou atraído (10 s) o mesmo comum fica imune.
- Sustentada: uma por vez; para com golpe de 15% da vida ou mais, morte, saída, troca de dimensão ou de item, ou sem mana. Usar outra
  canção ou tocar acordes não a interrompe.
- Conjuntos (quatro peças): Ópera da Tempestade +15% de dano do Bardo; Carrilhão +35% de postura; Fiandeira controle 30% mais longo e
  sustentadas 25% mais baratas.
- Com a divisão nova, onde se aprende passa a ser: Mercador 18, Academia 43 (11 só lá), milagres 12, supremas 5.

**Primeiros minutos, um alvo, 10 s (conta, não medida no jogo; sem povo, sem maestria):**

| Origem | Golpe básico | Dano em 10 s | Alvos do básico | Mana usada / máxima | Primeira habilidade |
|---|---|---|---|---|---|
| Mago | Centelha, 10,5 por segundo | 105, mais 9 por Orbe | 1 (pulso de perto em volta) | 33 + 20 por Orbe / 170 | Orbe |
| Bardo | violino no ritmo, 8,6 por segundo | 86, mais 10 por Estrondo (no máximo 2) | cone | 27 + 15 por Estrondo / 140 | Estrondo, em área |

Bruxo, Feiticeiro, Druida e Paladino não foram recalculados aqui.

Gestos para a arte (números em `combat/anim.ts`): 229 a 232 `toca_violino`, `toca_tambores`, `toca_sinos`, `toca_harpa` (o dano sai em
0,15 s); 233 a 236 `forte_violino`, `forte_tambores`, `forte_sinos`, `forte_harpa` (o dano sai em 0,9 s). Os efeitos `mg_acorde`,
`mg_onda_tambor`, `mg_sino`, `mg_corda`, `mg_pauta` passam a valer sozinhos quando existirem (`magia/bardo_efeitos.ts`).

## Rainha da Lua Cheia em dois modos (ideia do Luis e da namorada, 25/12; versão 0.15.14)
- Palavras dele: "ao completar o set, liberarem dois modos: bloodmoon e lua radiante. Mudando a gameplay entre elas, sendo a lua cheia mais voltada
  para dano de gelo e habilidades em área, a bloodmoon ela sugeriu conseguirmos invocar um golem de gelo, talvez algo buffando mais o combate
  próximo, pra uma classe meio híbrida de mago com guerreiro. Claro que temos que balancear tudo isso".
- Proposta de números, a ajustar no jogo. Um modo por vez; trocar exige as quatro peças e tem 15 s de descanso.
  - **Lua Radiante:** gelo +20%, magias em área 20% maiores; leva 10% mais dano de perto.
  - **Lua de Sangue:** arma de perto +15% e parte da Inteligência entra no dano dela; acertar de perto devolve mana; magias à distância −25%.
    Golem de gelo: um só, prende 25% da mana máxima enquanto vive, atrai inimigos comuns, chefe não é atraído nem travado; caído, 90 s de descanso.
  - Substituem o bônus atual (mana alta: magia +20%), para não somar.

Regras feitas (`magia/rainha_lua.ts`, `fendas:simrainha`, `/fendas:teste` > Rainha da Lua). Troca por Virar a Lua ou pelas Opções do Diário,
15 s de descanso. Números em `RAINHA`: estrelas com 1 s entre elas; feixe 0,6 x catalisador por segundo em cada alvo; Queda da Lua 10 + 4 x
catalisador, no meio da constelação, no máximo a cada 15 s; arco do cajado 1,5 x; Sangue +15% x até 10% pela Inteligência; golem 3 + 0,12 por
ponto de Inteligência a cada 1,5 s. "Magia de longe" = dano mágico em alvo a mais de 4,5 blocos. A área maior vale para o que passa por
`magia/formas.ts` e para o estilhaço da Lança de Gelo. O golem usa por enquanto o corpo do vigia (`TIPO_GOLEM`).

#### Lua cheia e lua vermelha no céu (pedido do Luis, 26/12)
- **Lua cheia** (noite, Overworld), números em `CHEIA`: Radiante com magias em área 35% maiores (era 20%) e estrelas por 18 s (eram 12);
  Sangue devolve 5 de mana por acerto (eram 3, mesmo intervalo) e o golem sofre 40% menos. Nenhum multiplica dano: o teto de 25% acima do
  melhor conjunto não muda. A área maior pega mais inimigos; a mana a mais (até 4 por segundo batendo sem parar) paga mais técnicas.
- **Lua vermelha** (`magia/lua_ceu.ts`, `scripts/gen_lua_ceu.py`): alguém vivo na Lua de Sangue no Overworld = todos ali veem, à noite, sem
  chuva, uma partícula própria sobre a lua do jogo (ângulo celeste, oposta ao sol). Some aos poucos em 1 s. Respeita a fase; na lua nova vira
  um disco escuro de borda acesa (não há disco para cobrir, e sumir uma noite em cada oito pareceria defeito).
- Ajuste no jogo: `/fendas:teste` > Lua vermelha e lua cheia; os números finais vão para `LUA_CEU`.
- Sem névoa vermelha: a neblina por jogador se empilha, e a vermelha taparia ou seria tapada pela das vilas e regiões.
- Limites: o tempo não é legível por script (guarda a última mudança); morro além de 64 blocos apaga a lua inteira, não só a parte coberta;
  nuvens não passam na frente dela.
- **Lua atrás da Rainha:** maior e mais alta que o leque; de costas, disco translúcido menor e mais baixo, com a mira livre; em noite de
  lua cheia o halo abre (lido no aparelho).

### Referência de combate da Lua Radiante (vídeo que a namorada mandou, 25/12)
"um exemplo de combate craitivo para maga de gelo/lua". Só o jeito de lutar; nomes, desenhos e efeitos são nossos. O que se vê no vídeo:
- O cajado de cristal também é lança: golpes em arco com rastro de luz, e não só projétil.
- Estrelas de quatro pontas ficam no ar e feixes de gelo as ligam umas às outras.
- Ao entrar no estado forte o cenário escurece, o vestido vira cristal translúcido e a coroa cresce.
- Final: uma lança enorme de cristal desce do céu e espinhos de gelo brotam em volta.
- Ela desliza com os pés fora do chão.

Proposta para o mod (a confirmar com o Luis):
- **Constelação:** cada magia de gelo que acerta deixa uma estrela no lugar, até cinco, por 12 s. Estrelas a até 8 blocos se ligam por feixes
  que ferem e esfriam quem cruza. Chefe leva o dano, mas nunca fica preso.
- **Queda da Lua:** com cinco estrelas, a próxima magia forte as consome: lança do céu no centro e espinhos em volta, com aviso antes de cair.
- **Cajado-lança:** o golpe comum com cajado vira arco de gelo curto na Radiante.
- Visual: vestido e coroa de cristal enquanto houver estrelas; planar é só animação, sem voo. Escurecer só a tela de quem lança, de leve.
- Limites: conta no teto de efeitos por jogador; estrela é uma só entidade leve, some ao morrer, sair ou trocar de modo.
- **Ajustes (25/12, noite):** cada estrela nova renova o tempo das outras. Feixe, queda e arco baixaram para a Radiante não passar de uns 25% acima do
  melhor conjunto de mago; o arco do cajado agora fere pouco e deixa o inimigo lento.
- **DECIDIDO (25/12):** "Lua de sangue e radiante no modelo A, com a Lua atrás, usando VFX, muito mais estiloso". Os dois modos seguem a A de
  `docs/concept/folha_rainha_modos.jpg` (`rainha_modos_a_1.jpg`); a lua atrás da cabeça é efeito animado, pálida ou vermelha conforme o modo.
- **Vestido (25/12):** o Luis ficou entre 4, 5 e 6 da `folha_rainha_cristal.jpg`. Proposta em desenho: base na 5 (geodo), leque de cristal da 6 e
  coroa de fases da lua da 4, em `docs/concept/rainha_modos/`. Falta a aprovação dele e da namorada.

## Abadia do Sino Baixo (milagres; chamada antes de Abadia Alagada)

- O **Mestre da Abadia** ensina os mesmos 12 milagres médios e fortes dos Mestres Feéricos (que continuam vendendo o pergaminho).
- É o sistema de aula da Academia: paga uma vez em Penas Celestes (mesmo preço do pergaminho), a magia é emprestada por 3 minutos e fica depois de praticada dentro da Abadia, com o selo na mão.
- Prática: os que protegem saem sem alvo; o Dom da Vida cura um peregrino ferido; os que ferem usam bonecos no claustro.
- O Mestre também vende Poção de Cura Menor e Poção de Cura (não há água benta no mod).
- Baú do fundo da capela: uma parte por jogador (2 pergaminhos, diamantes, Penas, poções, maçã dourada, esmeraldas).

## Casas de bruxa (versão 0.15.30)
Desenho aprovado: `docs/concept/magia_mundo/casa_bruxa_1_1.webp`, as três casas, uma moradora em cada. São mais comuns que a Academia e a
Abadia e nascem em pântano, floresta escura, floresta e taiga. Dentro é seguro; fora, o brejo segue normal. As moradoras não morrem nem saem do lugar.

| Casa | Moradora | Cobra | Vende | Pedido | Recompensa |
|---|---|---|---|---|---|
| Casa Torta | Zulmira (alta, ameixa e mostarda, corvo) | penas | pergaminhos de encantamento que o Mercador já vende (mesmo preço), Poção de Mana 3, três frascos 1 | 4 olhos de aranha | 8 penas, 1 Poção de Mana, 80 XP |
| Casa do Toco | Vó Candeia (figura 6 da folha, chapéu de cogumelos e velas) | um pouco de vida | mana (25%), fôlego (20%), frascos e cogumelos (10%), pepitas e pó luminoso (20%) da vida máxima | 6 linhas | 8 penas, 1 Poção de Fôlego, 80 XP |
| Palafita | Taboa (nova, ruiva, capa verde-água) | penas | Cura Menor 2, Fôlego 2, cogumelos, açúcar e maçãs 1 | vencer 3 aranhas ali perto | 6 penas, 2 Poções de Fôlego, 90 XP |

- **Preço em vida:** avisado na fala, na loja e no botão de compra; três trocas por dia com cada jogador; nunca deixa menos de dois corações; sem
  Poção de Cura (seria de graça). Não muda a vida máxima.
- O caldeirão é só cenário; receitas ficam para a versão de Alquimia. As Três Irmãs não aparecem aqui.
- Código: `art/vilas/casas_bruxa.py` (casas), `art/blockbench/build_bruxas.py` (moradoras), `world/casas_bruxa*.ts`, `quests/bruxas.ts`,
  `world/luz.ts` (luz por partícula, a mesma da Abadia), `scripts/gen_bruxas.py` e `scripts/gen_casas_luz.py`.

## Trinco, o familiar do ombro (0.15.53)
Desenho: `docs/concept/v1553/familiar_passaro_1.webp`, a ave do meio. Não se compra nem se acha no mundo: vem de um pedido de Zulmira na
Casa Torta (a solução fica no jogo). "Abre o que quer, e amarrou a chave na própria pata para ninguém mais abrir."

- **No ombro:** camada no próprio jogador (`scripts/passaro_camada.py`), como o Véu; sobe conforme o peitoral. Não aparece em 1ª pessoa.
  Nas formas que trocam o corpo ele voa ao lado.
- **Em luta:** voa e bica o alvo travado ou quem o dono fere (2 × a força dos familiares, a cada 2,5 s). A cada 12 s o inimigo comum erra por
  1,5 s; chefe só anda mais devagar por meio segundo, uma vez por minuto.
- **Fora de luta:** grasna na direção de inimigo sem linha de vista a até 14 blocos. Não aponta baú nem segredo.
- **Regras:** as dos outros familiares (um por vez, requisito, mana, queda no voo, mana presa).
- **Salvo no jogador:** bits 13 a 15 de `fendas:efeitos` (faixa agora 0..65535). Nenhuma propriedade nova.
- **Código:** `magia/passaro.ts`, `quests/passaro_missao.ts`, sims `fendas:simpassaro` e `fendas:simpassaromissao`.

## Coven das Três Pedras
- **Desenho:** `docs/concept/magia_mundo/coven_1_1.webp`. Gerador `art/vilas/coven.py`, regras `addon/src/world/coven*.ts`,
  fogo e luz `addon/scripts/gen_coven.py`.
- **Onde:** floresta escura, pântano, floresta e taiga. Mais raro que uma casa de bruxa, mais comum que a Academia.
  O Diário aponta o mais próximo em Povos; `/fendas:locais coven` e `/fendas:irpara coven`.
- **Lugar hostil:** sete cultistas (quatro iniciados e três fanáticos), que não voltam depois de mortos.
- **Baú** na base da pedra do fundo: não quebra, só abre com o coven limpo, uma parte por jogador.
- **Noite de ritual:** na lua cheia e na lua nova, de noite. O fogo cresce, a névoa engrossa e as velas das pedras acendem.
  Só visual e som; nada é gravado.
- **Chefes:** as Três Irmãs (0.15.42), em `docs/CHEFES.md`.
- **Pontos da arena:** `coven_dados.ts` guarda o centro, o ponto de cada irmã (um à frente de cada pedra, na ordem
  fundo, esquerda, direita), o alto de cada pedra e a arena livre de 31x31. O fogo não tem colisão nem causa dano.
- **Luz:** própria, por partículas (`world/luz.ts`): fogo, chão, face das três pedras e duas fontes âmbar.
  Um facho de luar sobre a pedra do centro em noite comum. No máximo 20 partículas vivas por jogador.
- **Poço:** um bloco abaixo do chão, com degrau na beira e um anel de pedras de um bloco, com cinco aberturas largas.
  É a única coisa dentro da arena de 31x31.

## Casa alquímica e círculo druida (versão 0.15.39)
Dois lugares pacíficos para aprender magia. Não são de povo nenhum e não pedem reputação.

| Lugar | Quem mora | Onde nasce | Raridade | Vende | Pedido |
|---|---|---|---|---|---|
| Casa alquímica | Silvério (fala pouco, entende mais de plantas que de gente) | floresta, bétulas, floresta escura, taiga, pântano e prado | como uma casa de bruxa | poções de cura e de mana, ingredientes e frascos | 8 canas-de-açúcar |
| Círculo druida | Aroeira, guardiã da árvore | floresta, bétulas, floresta escura, taiga, prado e planície | como o coven | poções de cura menor e de fôlego, mudas, farinha de osso, bagas e mel | 8 farinhas de osso |

- **Clima:** lugares frios ficam de fora, para a água não congelar e o verão da árvore não sumir debaixo de neve.
- **Terreno:** a obra é preenchida por baixo; em volta, só se corta ou ergue o que passaria de um degrau por bloco.
- **Lições:** Silvério usa o caldeirão da sala e a estufa; Aroeira, a clareira, a água do verão e o canteiro do inverno.
- **Ar:** fumaça rosa e verde do alambique e espuma da roda; pétalas, vaga-lumes (à noite), folhas e neve nas quatro copas.
  Poucos pontos fortes de luz. Tudo só perto e com limite por jogador.
- **Baús:** uma parte por jogador, não quebram. Sem receitas de alquimia: ficam para outra versão.
- **Como achar:** rumores em Povos; `/fendas:locais` e `/fendas:irpara casa_alquimica` ou `circulo_druida`;
  no `/fendas:teste`, "Ir ao alquimista mais próximo" e "Ir ao círculo druida mais próximo".
- **Modelo dos moradores (visual provisório):** quando existirem `art/blockbench/alquimista.bbmodel` e
  `guardiao_druida.bbmodel` (com o `.json` ao lado), o modelo entra no lugar do provisório. Alturas: ele 34 px, ela 31 px;
  clipes `idle`, `conversa` e `trabalha`. Detalhes no alto de `scripts/gen_alq_npcs.py`.
- Código: `world/alq*.ts`, `quests/alquimia.ts`, `scripts/gen_alq_luz.py`, `scripts/gen_alq_npcs.py`.

## Sapo do Brejo (0.15.36)
Pedido do Luis: "a mágia fogo-fátuos é uma das mais divertidas e criativas que usei até então, seria legal mais magias diferentes assim".
Aprovado: "um sapo enorme puxa um inimigo com a língua, engole e cospe em cima dos outros. Os grandes demais ele só lambe, e ficam lentos."

- Encantamento, Fé 12 e Inteligência 6, 35 de mana, recarga de 14 s. **Onde se aprende: na Academia** (23 penas). Como toda magia média
  de encantamento, os Mestres das vilas dessa escola também a ensinam e ela sai em pergaminho. A Taboa não a vende (a loja dela é só de
  poções e ingredientes). Não entra no kit inicial. Teste: `/fendas:magias brejo`.
- Academia passa a ensinar 44 (80 magias na divisão).
- Ciclo: olha, salta se precisar (até 4 blocos), língua (até 8), engole, incha, cospe. Duas abocanhadas (três a partir da maestria 3).
  Fica em campo de 10 a 15 s e mergulha. Um por jogador.
- Alvo: o travado primeiro, depois o monstro mais perto do sapo; não repete o mesmo se houver outro. Jogador, bicho e morador só se a
  mira estiver travada neles, e só levam lambida.
- **Só lambe** (dano leve e lentidão de 3 s): jogador, elite, "perigoso", lendário, chefe, Nomeado, ajudante de chefe, selo, montaria ou
  quem está montado, grandes do jogo e creeper (explodiria na boca).
- Dano (antes de atributos, catalisador e maestria): cuspido 7 na queda + 1,4 por segundo de lodo por 5 s; quem está a 3 blocos da queda,
  4,2 + 0,7 por segundo por 3 s; lambida 3,5.
- Maestria: **Gula** (mais uma abocanhada, engole 30% mais depressa) ou **Lodo** (lodo 60% mais forte e 2 s mais longo; poça de 2 blocos
  por 5 s onde o cuspido cai, sem mudar bloco).

| Por lançamento | Mana | Recarga | Um inimigo | Três juntos |
|---|---|---|---|---|
| Fogos-Fátuos | 24 | 3 s | 15 | 30 |
| Maldição Definhante (8 s, até 6 alvos) | 25 | 2,5 s | 24 | 72 (144 com seis) |
| Sapo, 2 abocanhadas | 35 | 14 s | 22 | 53 |
| Sapo, 3 (maestria 3) | 35 | 14 s | ~33 | 76 |
| Sapo, Gula / Lodo | 35 | 14 s | — | 99 / 117 |

A Maldição ainda dá 15% a mais de dano do grupo. O sapo é a magia média que se lança e deixa trabalhando; não substitui as duas rápidas.
Números do sapo medidos no ensaio sem servidor, sem atributos nem o bônus de força da maestria; fátuos e maldição são a conta do código.

### Como o engolir funciona
O inimigo nunca é apagado: é a mesma criatura, com a mesma vida e marcas. Ela é marcada (marca gravada nela, com o lugar de onde saiu e os
efeitos que já tinha), fica lenta e fraca ao máximo, é puxada até a boca, fica invisível e é levada ali. O golpe dela não fere ninguém.
Se um golpe fosse matá-la, sai primeiro e morre fora, por conta do dono do sapo (experiência e saque normais).
Devolvem a criatura visível e solta: fim do ciclo, sapo removido ou descarregado, dono morto, fora do jogo, em outra dimensão ou longe,
novo lançamento, erro, e uma varredura (ao carregar e a cada 5 s) depois de queda do servidor.

### Contrato com o modelo (não mudar)
- Entidade `fendas:sapo_brejo`, caixa de colisão 0,4 x 0,4 (para não parar golpes e flechas), corpo desenhado de cerca de 1,4 x 1,1 bloco, frente em -z. `addon/scripts/gen_sapo.py`.
- `fendas:estado` (0 a 7): 0 `idle` (laço), 1 `surge` 0,8 s, 2 `pulo` 0,6 s (o script move o corpo), 3 `lingua` 0,7 s (toca em 0,3 s),
  4 `engole` 0,6 s, 5 `cheio` (laço, boca inchada), 6 `cospe` 0,7 s (solta em 0,25 s), 7 `some` 0,8 s.
- `fendas:lingua` (0 a 9): comprimento da língua em blocos; a direção é a do corpo.
- Modelo e clipes: `art/blockbench/build_sapo.py`. A língua é do modelo: `gen_sapo.py` escala o osso `lingua` e leva `lingua_ponta`
  em molang conforme `fendas:lingua`.
- Gula encurta os tempos de língua, engole e cheio; os clipes podem ser cortados um pouco antes do fim.

## Nuvem de Estimação (0.15.38)
Aprovado: "uma nuvenzinha emburrada persegue um inimigo, chove nele e, já molhado, solta um raio. Se ele morrer, ela procura outro."

- Feitiço, Inteligência 12, 30 de mana, recarga de 12 s, fica 14 s. **Onde se aprende: na Academia**, na lição da nuvem fujona. Teste: `/fendas:magias ceu`.
- Demora um instante a obedecer, voa devagar até o alvo (o travado primeiro, depois o monstro mais perto) e para em cima dele.
  Sozinha só escolhe monstro; o resto, só com a mira travada. Sem ninguém por 3 s, vai embora.
- **Chuva:** fere de leve a cada segundo quem está embaixo, molha, deixa um pouco lento e apaga o fogo.
- **Raio:** depois de uns 2 s de chuva, e de novo a cada pouco mais de 2 s. Incha e reclama antes. Em quem já veio molhado de outra magia,
  vem antes. É efeito nosso: não põe fogo nem transforma bicho.
- **Cansada:** nos últimos 4 s a chuva afina e não começa raio novo.
- Lugar baixo: ela desce junto do teto, e nunca fica na frente dos olhos de quem joga.
- Maestria 5: **Temporal** (o raio salta para outro molhado a até 6 blocos) ou **Companhia** (fica 18 s; sem inimigo, segue o dono e apaga o
  fogo nele).
- Os molhados combinam com o resto: a Lança de Gelo congela quem está na chuva.

### Contrato com o modelo (não mudar)
- Entidade `fendas:nuvem_estimacao`, frente em -z, corpo de cerca de 1,2 x 0,8 bloco, caixa de colisão 0,2 x 0,2, sem gravidade.
- `fendas:estado` (0 a 5): 0 `idle` (laço), 1 `surge` 0,6 s, 2 `chove` (laço), 3 `incha` 0,6 s (aviso do raio), 4 `raio` 0,4 s, 5 `some` 0,8 s.
- `fendas:cansada` (verdadeiro nos últimos 4 s de vida): o modelo troca para uma cara pálida e cansada. Se o manifesto do modelo tiver a
  textura `cansada`, `gen_nuvem.py` já a troca sozinho.
- A chuva e o raio são partículas, não modelo. `addon/scripts/gen_nuvem.py` desenha um provisório enquanto não houver
  `art/blockbench/nuvem_estimacao.bbmodel`.

## Constelação (0.15.38)
Feitiço forte de preparação (`magia/constelacao.ts`, `fendas:simconstelacao`, `/fendas:magias ceu`). Cada lançamento curto prende uma estrela no
ponto mirado, a até 16 blocos e na altura do peito; 8 de mana cada. De 3 a 6 estrelas, mirar de novo na primeira (com folga) e lançar fecha o
desenho, sem custo: três ondas queimam quem está dentro, mais fortes a cada estrela. Área acima de 90 blocos quadrados divide o dano (nunca abaixo
de 60%). As estrelas apagam 12 s depois da última e devolvem metade da mana; levar dano não apaga, morrer sim. Figuras reconhecidas dão um bônus
pequeno e um nome na tela: a lista é surpresa, fica só no código. As ondas quase não empurram, e quem já levou uma continua valendo até um pouco além da linha (1,5 bloco); sair andando ou esquivando ainda escapa. Maestria 5: **Cadente** (as estrelas caem nos vértices, com um baque leve para o miolo) ou **Firmamento** (quem é
companheiro dentro do desenho recupera um pouco de mana). Descanso de 10 s depois de fechar.

## Livro Faminto, Sementes Travessas e Sombra Desobediente (0.15.40)
Para testar as três: `/fendas:magias travessas` (desfaz com `/fendas:magias volta`). As três têm golpes que não empurram, o dano conta
para quem lançou e somem quando o dono morre, sai, troca de dimensão ou o servidor reinicia. Nenhum bloco muda. Uma de cada por
jogador. Entre jogadores valem as regras de PvP.

### Livro Faminto
- Feitiço, Inteligência 14, 35 de mana, recarga de 14 s, fica uns 10 s. **Onde se aprende:** na Academia, na lição do grimório fugido.
- Voa até a vítima (a travada primeiro), morde e troca de vítima. Cada mordida o engorda. Fica a 2 blocos ou mais do dono, ao lado e
  abaixo da mira.
- Lançar de novo não gasta mana: ele se fecha, treme e estoura em tantas páginas quantas mordidas deu (até 8), repartidas entre quem
  estiver perto. A recarga conta do primeiro lançamento.
- As mordidas são fracas e as páginas pesam: todas contam, mesmo contra um inimigo só. Fechar cedo rende menos.
- Maestria 5, no servidor contra um alvo: Guloso 46, Bibliotecário 32. ⚖ conferir o Guloso em jogo.
- Maestria 5: **Guloso** (mastiga depressa, morde mais) ou **Bibliotecário** (as páginas voltam e cada acerto devolve um pouco de mana).
- Contrato com o modelo: entidade `fendas:livro_faminto`, `fendas:estado` 0 a 6 (idle, surge, voa, morde, fecha, estoura, some) e
  `fendas:gula` 0 a 8. `scripts/gen_livro.py` faz o BP e chama `livro_rp.gera_rp` quando o arquivo existe; sem ele, desenho provisório.

### Sementes Travessas
- Milagre, Fé 12, 28 de mana, recarga de 12 s. **Onde se aprende:** com a Aroeira, no círculo druida.
- Cinco sementes saem quicando, cada uma atrás de um inimigo diferente; sobem degraus e não se jogam em abismos. Quem é pego fica preso
  pelos pés uns 2,5 s, com dano leve. Fortes e chefes só ficam lentos. Cada inimigo só é pego uma vez por lançamento.
- As que não acham ninguém em uns 6 s viram flores por uns 10 s: cada flor cura um pouco quem passa por cima, uma vez cada, com um
  limite por pessoa (menos de um quinto da vida por lançamento). Servem fora de luta.
- Maestria 5: **Praga** (se quem está preso morrer, saem duas sementes novas) ou **Canteiro** (sete sementes; flores melhores e que
  duram mais).

### Sombra Desobediente
- Encantamento, Fé 14 e Inteligência 10, 45 de mana, recarga de 20 s, fica uns 12 s. **Onde se aprende:** com o Mestre Shadar-kai, a
  quem é Amigo da vila.
- Exige um inimigo na mira. A sombra nasce atrás dele e devolve um golpe parecido com cada golpe que ele dá (no máximo um por segundo).
  Se ele não golpeia, dá socos fracos. Cada golpe e o total têm limite; contra fortes e chefes o limite é menor, e contra jogador menor
  ainda. Não trava nem interrompe ninguém, e inimigo nenhum a ataca.
- No Difícil o inimigo bate mais forte, então ela copia golpes maiores, mas nunca passa do limite.
- Às vezes ela debocha, atrasa ou golpeia o vento. É só aparência: o golpe chega do mesmo jeito (o atrasado, meio segundo depois).
- A figura é um desenho nosso em preto, de olhos claros, com seis silhuetas (vulto, esqueleto, aranha, creeper, bicho de quatro patas e
  grandalhão), no tamanho do inimigo. Não é uma cópia do bicho: não dá saque nem experiência e não conta em missão.
- Maestria 5: **Rancor** (o último golpe vale pelo maior que o inimigo deu) ou **Contágio** (se o inimigo morrer, passa para outro).

### Comparação
Medida no ensaio sem servidor contra a Sentinela de Pedra (que tem couraça), sem maestria, com atributos em 20. Serve para comparar
entre si, não como número do jogo.

| Magia | Mana | Recarga | Dano num alvo | Dano em três | Alvos |
|---|---|---|---|---|---|
| Fogos-Fátuos | 24 | 3 s | 6 | 10 | até 3 |
| Sapo do Brejo | 35 | 14 s | 14 | 24 | um engolido e quem está perto |
| Nuvem de Estimação | 30 | 12 s | 16 | 16 | um por vez |
| Constelação (3 estrelas) | 8 por estrela | 10 s após fechar | 20 | 59 | quem estiver dentro |
| Corrente de Raios | 16 + por segundo | 2 s | 41 (35 de mana) | 75 | até 3 |
| Livro Faminto (medido no servidor) | 35 | 14 s | 26 | não medido; as páginas se repartem | até 8 páginas |
| Sementes Travessas | 28 | 12 s | 9 | 26 | até 5, e prende |
| Sombra Desobediente (inimigo golpeando sem parar) | 45 | 20 s | 32 | 32 | um |
| Sombra Desobediente (inimigo parado) | 45 | 20 s | 12 | 12 | um |

## Magos do mundo (0.15.41)

Pedido do Luis: magos soltos pelo mundo, uns pacíficos e outros hostis, cada um com cara de um domínio. Código:
`world/magos.ts` (hostis), `quests/andarilho.ts` (pacífico), `scripts/gen_magos.py` (entidades e visual provisório, que
cede quando houver `art/blockbench/<nome>.bbmodel`). Sims: `fendas:simmagos` e `fendas:simmagosluta`. No jogo:
`/fendas:teste` > "Magos do mundo" ou `/fendas:invocar mago_andarilho | mago_brasa | mago_geada`.

### Andarilho (pacífico)
Raro, em estradas, campos e bosques, de dia ou de noite, um por dia de jogo no mundo. Conversa, conta de lugares ainda não
achados (com rumo e distância), troca coisas pequenas por Penas (nunca magia), pede um favor curto (um por dia; vale
quando ele reaparecer) e não se fere: atacado por um jogador, protesta e some. Vai embora sozinho depois de uns minutos.

### Brasa e Geada (hostis)
Elite de meio de jogo (vida 130 e 150, couraça 4, sem acompanhar o nível). Mantêm distância, são frágeis de perto, dão um
passo curto (recarga longa) e têm barreira igual em regra à do jogador: engole o golpe, só a sobra passa. Sem barreira,
golpe que tira vida desfaz a conjuração. A barreira
vale 12% da vida (uns seis golpes de espada de ferro); cada golpe engolido soa, brilha e mostra quanto falta.
Ao morrer, o mago cai no clipe "morre" (prêmio na hora, sem levar mais golpes) e some depois. Barreira quebrada: 3 s tontos e sem couraça; ela volta depois de uns 16 s.
Fraquezas: Brasa ao gelo, Geada ao fogo. Nada de bloco: avisos, chão aceso, lanças e muro são partículas.

Dano antes da faixa de elite, da dificuldade e da armadura:

| Mago | Golpe | Aviso | Dano | Resposta |
|---|---|---|---|---|
| Brasa | leque de cinco bolas | cajado erguido 1,2 s | 6 (um por leque) | vãos, cobertura, esquiva, interromper |
| Brasa | bola pesada que estoura | cajado erguido 1,6 s | 8,5 | sair de lado, cobertura, interromper |
| Brasa | chão aceso sob até três alvos | cajado no chão, depois 1,2 s de brasa | 9 (um por vez) | sair da marca |
| Brasa | investida quando a barreira cai | rugido e brasas 0,9 s | 9 | sair de lado no fim do preparo |
| Geada | quatro lanças em sequência | cajado erguido 1 s, marca 0,9 s cada | 5 cada | não parar, teto em cima |
| Geada | sopro que deixa lento | cajado erguido 1,2 s, direção travada | até 3 de 2 | sair do cone, cobertura, interromper |
| Geada | muro curto de gelo | cajado no chão 0,8 s | 3 ao atravessar (até 3) | contornar; segura o que vem de longe |
| Geada | estouro em volta | cajado no chão 0,8 s | 8 | recuar, esquivar, interromper |

**Onde nascem:** Brasa em savana, deserto, ermos e pedregais; Geada no frio, na montanha e na taiga; dez vezes menos nas
outras terras. Em média um a cada 20 minutos de exploração na terra deles (mais à noite), no máximo um por região e dois
no mundo por dia de jogo, a 24 blocos ou mais de qualquer jogador, nunca a menos de 96 blocos de vila, casa de bruxa,
Academia, Abadia, coven, casa alquímica ou círculo druida. Às vezes os dois rivais aparecem juntos e brigam.
**Prêmio:** só se os jogadores fizeram boa parte da luta; cada um a até 32 blocos recebe Penas e ingredientes (com a regra
de conquistar ligada, pode vir mais, conforme o registro).

## Grimório, fases da lua e lugares de poder (0.15.47)
**Aprovado pelo Luis em 27/12:** "adorei os lugares de poder!", "Os lugares de poder estão mto fodas!!!", "gostei das luas!!", "grimório como item próprio".
- **Grimório: opção 3** (bronze e couro violeta, janela redonda com uma lua na capa, fitas soltas), `docs/concept/magia_mundo/grimorio_escolhido.webp`.
- **Lugares:** `lugar_fogo_gelo.webp` e `lugar_raio_sombra.webp`. No de fogo, a brasa em forma de olho vira uma rachadura irregular.
- Números a medir nos sims antes de publicar.

**Grimório** (livro que abre no ar)
- Item de todos, como o Diário, sem ocupar a mão na luta. Quatro partes: magias que você já sabe, onde ficam as pistas das outras,
  combinações entre amigos e, quando a Alquimia chegar, receitas.
- Uma combinação só aparece escrita depois de feita uma vez, ou depois de achar a página dela.
- **Páginas perdidas:** em baús de masmorra e lugares do mundo. Dão conhecimento (combinação, pista, história), nunca poder exclusivo
  por sorte. Cada jogador acha a sua; nada se perde ao morrer.
- Não repete o que o Diário já mostra: o Diário fica com missões, povos e lugares.

**Fases da lua** (só à noite, no mundo comum; ninguém fica mais fraco)
| Lua | Favorece |
|---|---|
| cheia | luz, milagres e canções |
| minguante | água, gelo e tempo |
| nova | sombra, necromancia e maldições |
| crescente | fogo, raio e vida |
- Reforço pequeno: 10% menos mana e efeito 10% mais longo ou mais largo. Sem dano direto, como já é na Rainha da Lua, e sem somar
  com o reforço de lua cheia dela.
- Aviso curto ao anoitecer, só para quem tem magia favorecida, e a fase escrita no Grimório.

**Lugares de poder** (quatro na primeira leva: fogo, gelo, raio e sombra)
- Um guardião guarda o lugar. Vencido, o lugar fica **ativo**, solta um feixe de luz para o céu e quem lutou leva a **bênção**
  do elemento no mundo todo, até o guardião voltar (0.15.50, pedido do Luis). Quem só olhou não ganha.
- Junto do lugar ativo a bênção é mais forte. Várias bênçãos de elementos diferentes convivem; a mesma só renova.
- Raros, com pista no Diário. Nada muda em construção de jogador.

### Números implementados (0.15.47; a confirmar em jogo)
- **Lua:** noite de 13000 a 23000, mundo comum. 10% menos mana; +10% de duração ou alcance/largura. Com o lugar de poder,
  o desconto soma até 25%. Na lua cheia, o alargamento da Rainha da Lua (35%) vale sozinho nas magias de forma.
  Tabela em `addon/src/magia/favores.ts` (`TABELA` e `SEM_LUA`).
- **Lugares (0.15.50):** vencido, fica ativo 48000 passos (dois dias do jogo, 40 minutos). Bênção em qualquer lugar e
  dimensão: magia do elemento (o do sinal de conjuração) 12% mais barata e mana voltando 15% mais depressa (não soma entre
  bênçãos); para quem a tem, a até 20 blocos de um lugar ativo do elemento, 20% e 50%. Com a lua o desconto para em 25%.
  Na de sombra, maldições e necromancia também contam. Dano não muda.
- **Quem lutou:** feriu o guardião (direto ou por criatura sua) ou lançou magia a até 24 blocos dele nos 10 s depois de um
  golpe nele. Itens do prêmio seguem para todos a até 32 blocos, como antes.
- **Feixe (`world/lugares_poder_feixe.ts`, desenho `lp_` no fim do `gen_vfx.py`):** 96 blocos de altura, uma entidade por
  lugar, sem bloco no mundo. O jogo só desenha entidade perto (depende da distância de simulação; não medido no aparelho),
  então além de 60 blocos cada jogador recebe uma partícula própria na direção do lugar, até 1000 blocos.
- **Guardiões:** fogo `mago_brasa`, gelo `mago_geada`, raio `espectro_vento` (vida x2,2, cerca de 130), sombra
  `desbotado_pranteadora` (vida x4,5, cerca de 140). Aparece com alguém a até 48; volta só sem ninguém a menos de 24 e sem
  luta; não passa de 14 blocos do posto.
- **Prêmio:** magos, o de sempre (`world/magos.ts`); raio e sombra, 3 a 5 Penas e 1 a 2 fragmentos de ametista ou pérolas
  do Ender por jogador a até 32 blocos.

## Começo e peso da magia (0.15.51, pedido do Luis em 28/12)

Contas feitas pelas funções do jogo (sem povo, sem medir em jogo).

**Barras.** Mana = base da faixa + 10 por ponto de Mente acima de 1: mágicas 40, Paladino 30, as outras 20 (antes: 100 para mágicas
e Paladino, 50 para as outras). Stamina: Mago, Druida, Bruxo, Feiticeiro e Bardo partem de 80 (antes 100); os demais, 100.
Poder de povo, habilidade de conjunto, golpe forte do artefato, familiar e magia emprestada em lição nunca pedem mais que a barra inteira.

**Recarga.** No nível 1 a recarga de base é multiplicada: 2x até 5 s de base, 1,4x nas longas (nunca menos que 10 s), 1,2x nas supremas,
1,5x no Véu. Florescer mantém a regra própria; a Constelação conta a espera depois de fechar o desenho; contínuas contam depois de soltar.

| Maestria | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Recarga (parte da do nível 1) | 100% | 87,5% | 75% | 62,5% | 50% |
| Mana | 100% | 94% | 88% | 82% | 75% |
| Força (magias com força) | 85% | 93% | 101% | 110% | 120% |
| Tempo de conjurar | 100% | 96% | 93% | 89% | 85% |

Os caminhos do quinto nível valem por cima. Pontos (0, 24, 80, 180, 340) não mudaram: cerca de 170 usos de uma magia média.

**Varinha e cajado** (selo e instrumento ficam no meio, sem fator):

| | Conjurar | Recarga | Mana | Força leve | Força média/forte | Força sustentada | Alcance médias/fortes |
|---|---|---|---|---|---|---|---|
| Varinha | 0,65x | 0,7x | 0,65x (0,8x sustentada) | 0,9x | 0,75x | 0,9x | 1x |
| Cajado | 1,15x | 1,15x | 1x | 1x | 1,25x | 1,15x | 1,25x |

Leve = barreiras e rápidas. Sustentada = as quatro contínuas, Coluna de Aurora e Maldição Definhante. Golpes do artefato: cajado igual;
varinha 0,8x no dano e no intervalo.

### Barras por origem — antes

| Origem | Nível | Mana | Stamina | Esquivas seguidas | 1ª magia | Custo | Cabem na barra | Lançamentos/min | Recarga |
|---|---|---|---|---|---|---|---|---|---|
| Guerreiro | 1 | 50 | 140 | 6 | Véu de Aprendiz | 10 | 5 | 5 | 12 s |
| Guerreiro | 20 | 50 | 140 | 7 | Véu de Aprendiz | 10 | 5 | 5 | 12 s |
| Mago | 1 | 170 | 116 | 5 | Orbe Arcana | 20 | 8 | 15 | 1,5 s |
| Mago | 20 | 250 | 116 | 5 | Orbe Arcana | 20 | 12 | 21 | 1,5 s |
| Paladino | 1 | 130 | 100 | 4 | Luz Restauradora | 30 | 4 | 4 | 15 s |
| Paladino | 20 | 190 | 100 | 4 | Luz Restauradora | 30 | 6 | 4 | 15 s |
| Arqueiro | 1 | 80 | 140 | 7 | Véu de Aprendiz | 10 | 8 | 5 | 12 s |
| Arqueiro | 20 | 80 | 188 | 13 | Véu de Aprendiz | 10 | 8 | 5 | 12 s |
| Assassino | 1 | 50 | 148 | 8 | Véu de Aprendiz | 10 | 5 | 5 | 12 s |
| Assassino | 20 | 50 | 196 | 14 | Véu de Aprendiz | 10 | 5 | 5 | 12 s |
| Druida | 1 | 160 | 124 | 5 | Bosque Vivo | 35 | 4 | 4 | 18 s |
| Druida | 20 | 240 | 124 | 5 | Bosque Vivo | 35 | 6 | 4 | 18 s |
| Monge | 1 | 50 | 164 | 8 | Véu de Aprendiz | 10 | 5 | 5 | 12 s |
| Monge | 20 | 50 | 228 | 16 | Véu de Aprendiz | 10 | 5 | 5 | 12 s |
| Bruxo | 1 | 150 | 100 | 4 | Maldição Definhante | 25 | 6 | 7 | 2,5 s |
| Bruxo | 20 | 230 | 100 | 4 | Maldição Definhante | 25 | 9 | 7 | 2,5 s |
| Feiticeiro | 1 | 160 | 124 | 5 | Lança de Raios | 25 | 6 | 10 | 2 s |
| Feiticeiro | 20 | 240 | 124 | 5 | Lança de Raios | 25 | 9 | 15 | 2 s |
| Bardo | 1 | 140 | 100 | 5 | Estrondo | 15 | 9 | 8 | 8 s |
| Bardo | 20 | 200 | 100 | 7 | Estrondo | 15 | 13 | 8 | 8 s |

### Barras por origem — depois

| Origem | Nível | Mana | Stamina | Esquivas seguidas | 1ª magia | Custo | Cabem na barra | Lançamentos/min | Recarga |
|---|---|---|---|---|---|---|---|---|---|
| Guerreiro | 1 | 20 | 140 | 6 | Véu de Aprendiz | 10 | 2 | 4 | 18 s |
| Guerreiro | 20 | 20 | 140 | 7 | Véu de Aprendiz | 10 | 2 | 4 | 18 s |
| Mago | 1 | 110 | 96 | 4 | Orbe Arcana | 20 | 5 | 12 | 3,5 s |
| Mago | 20 | 190 | 96 | 4 | Orbe Arcana | 20 | 9 | 15 | 3,5 s |
| Paladino | 1 | 60 | 100 | 4 | Luz Restauradora | 30 | 2 | 3 | 21 s |
| Paladino | 20 | 120 | 100 | 4 | Luz Restauradora | 30 | 4 | 3 | 21 s |
| Arqueiro | 1 | 50 | 140 | 7 | Véu de Aprendiz | 10 | 5 | 4 | 18 s |
| Arqueiro | 20 | 50 | 188 | 13 | Véu de Aprendiz | 10 | 5 | 4 | 18 s |
| Assassino | 1 | 20 | 148 | 8 | Véu de Aprendiz | 10 | 2 | 4 | 18 s |
| Assassino | 20 | 20 | 196 | 14 | Véu de Aprendiz | 10 | 2 | 4 | 18 s |
| Druida | 1 | 100 | 104 | 5 | Bosque Vivo | 35 | 2 | 3 | 25,2 s |
| Druida | 20 | 180 | 104 | 5 | Bosque Vivo | 35 | 5 | 3 | 25,2 s |
| Monge | 1 | 20 | 164 | 8 | Véu de Aprendiz | 10 | 2 | 4 | 18 s |
| Monge | 20 | 20 | 228 | 16 | Véu de Aprendiz | 10 | 2 | 4 | 18 s |
| Bruxo | 1 | 90 | 80 | 4 | Maldição Definhante | 20 | 4 | 7 | 3,5 s |
| Bruxo | 20 | 170 | 80 | 4 | Maldição Definhante | 20 | 8 | 7 | 3,5 s |
| Feiticeiro | 1 | 100 | 104 | 5 | Lança de Raios | 16,3 | 6 | 13 | 2,8 s |
| Feiticeiro | 20 | 180 | 104 | 5 | Lança de Raios | 16,3 | 11 | 17 | 2,8 s |
| Bardo | 1 | 80 | 80 | 4 | Estrondo | 15 | 5 | 6 | 11,2 s |
| Bardo | 20 | 140 | 80 | 5 | Estrondo | 15 | 9 | 6 | 11,2 s |

**0.16.15:** a maldição e os Fogos-Fátuos contam em trilha própria (`dealDamage` com trilha): não apagam nem são apagados pelos outros golpes
do mesmo jogador. A base da maldição segue em 1,8 e a dos Fogos-Fátuos foi de 5 para 4. Servidor, nível 1, um alvo, um minuto: Bruxo 298 → 366,
Mago 379, Feiticeiro 439. Subir a maldição para 3 sem a trilha piorava (250).

### Dano por minuto num alvo, nível 1 — antes (maestria 1 → 5)

| Magia | Cajado | Varinha | Recarga no cajado | Recarga na varinha | Mana (cajado) | Força (cajado) |
|---|---|---|---|---|---|---|
| Orbe Arcana | 142 → 199 | 120 → 169 | 1,5 → 1,3 s | 1,5 → 1,3 s | 20 → 17,6 | 1,2 → 1,5 |
| Maldição Definhante | 119 → 147 | 101 → 125 | 2,5 → 2,1 s | 2,5 → 2,1 s | 25 → 22 | 1,2 → 1,5 |
| Lança de Raios | 156 → 225 | 132 → 192 | 2 → 1,7 s | 2 → 1,7 s | 25 → 22 | 1,2 → 1,5 |
| Lança de Gelo | 215 → 304 | 183 → 259 | 2,5 → 2,1 s | 2,5 → 2,1 s | 22 → 19,4 | 1,2 → 1,5 |
| Meteoro | 71 → 132 | 60 → 112 | 30 → 25,2 s | 30 → 25,2 s | 60 → 52,8 | 1,2 → 1,5 |
| Jato d'Água | 160 → 222 | 136 → 189 | 2,5 → 2,1 s | 2,5 → 2,1 s | 18 → 15,8 | 1,2 → 1,5 |
| Cone de Labareda | 231 → 328 | 197 → 279 | 3 → 2,5 s | 3 → 2,5 s | 22 → 19,4 | 1,2 → 1,5 |
| Raio Saltador | 177 → 241 | 150 → 205 | 4 → 3,4 s | 4 → 3,4 s | 30 → 26,4 | 1,2 → 1,5 |
| Rajada de Fogo | 86 → 122 | 73 → 103 | 2 → 1,7 s | 2 → 1,7 s | 15 → 13,2 | 1,2 → 1,5 |
| Lança Solar | 112 → 158 | - | 5 → 4,2 s | - s | 35 → 30,8 | 1,1 → 1,4 |
| Garra de Sombra | 130 → 190 | 120 → 162 | 4,5 → 3,8 s | 4,5 → 3,8 s | 24 → 21,1 | 1,2 → 1,5 |
| Estrondo | 82 → 114 | - | 8 → 6,7 s | - s | 15 → 13,2 | 1,3 → 1,6 |

### Dano por minuto num alvo, nível 1 — depois (maestria 1 → 5)

| Magia | Cajado | Varinha | Recarga no cajado | Recarga na varinha | Mana (cajado) | Força (cajado) |
|---|---|---|---|---|---|---|
| Orbe Arcana | 96 → 181 | 137 → 265 | 3,5 → 1,8 s | 2,1 → 1,1 s | 20 → 15 | 1 → 1,4 |
| Maldição Definhante | 116 → 164 | 91 → 128 | 5,8 → 2,9 s | 3,5 → 1,8 s | 25 → 18,8 | 1,2 → 1,6 |
| Lança de Raios | 138 → 253 | 124 → 234 | 4,6 → 2,3 s | 2,8 → 1,4 s | 25 → 18,8 | 1,3 → 1,8 |
| Lança de Gelo | 147 → 345 | 137 → 318 | 5,8 → 2,9 s | 3,5 → 1,8 s | 22 → 16,5 | 1,3 → 1,8 |
| Meteoro | 75 → 159 | 68 → 159 | 41,4 → 20,7 s | 25,2 → 12,6 s | 60 → 45 | 1,3 → 1,8 |
| Jato d'Água | 80 → 204 | 116 → 285 | 5,8 → 2,9 s | 3,5 → 1,8 s | 18 → 13,5 | 1 → 1,4 |
| Cone de Labareda | 140 → 322 | 126 → 327 | 6,9 → 3,5 s | 4,2 → 2,1 s | 22 → 16,5 | 1,3 → 1,8 |
| Raio Saltador | 113 → 266 | 102 → 255 | 9,2 → 4,6 s | 5,6 → 2,8 s | 30 → 22,5 | 1,3 → 1,8 |
| Rajada de Fogo | 59 → 114 | 59 → 113 | 4,6 → 2,3 s | 2,8 → 1,4 s | 15 → 11,3 | 1,2 → 1,6 |
| Lança Solar | 68 → 153 | - | 10 → 5 s | - s | 35 → 26,3 | 1 → 1,4 |
| Garra de Sombra | 75 → 177 | 68 → 170 | 10,4 → 5,2 s | 6,3 → 3,2 s | 24 → 18 | 1,3 → 1,8 |
| Estrondo | 52 → 123 | - | 11,2 → 5,6 s | - s | 15 → 11,3 | 1,1 → 1,5 |

### Dano por minuto num alvo, nível 20 — antes (maestria 1 → 5)

| Magia | Cajado | Varinha | Recarga no cajado | Recarga na varinha | Mana (cajado) | Força (cajado) |
|---|---|---|---|---|---|---|
| Orbe Arcana | 259 → 367 | 220 → 312 | 1,5 → 1,3 s | 1,5 → 1,3 s | 20 → 17,6 | 1,5 → 1,9 |
| Maldição Definhante | 155 → 192 | 132 → 164 | 2,5 → 2,1 s | 2,5 → 2,1 s | 25 → 22 | 1,5 → 1,9 |
| Lança de Raios | 288 → 399 | 245 → 339 | 2 → 1,7 s | 2 → 1,7 s | 25 → 22 | 1,5 → 1,9 |
| Lança de Gelo | 340 → 472 | 306 → 443 | 2,5 → 2,1 s | 2,5 → 2,1 s | 22 → 19,4 | 1,5 → 1,9 |
| Meteoro | 92 → 172 | 79 → 146 | 30 → 25,2 s | 30 → 25,2 s | 60 → 52,8 | 1,5 → 1,9 |
| Jato d'Água | 246 → 351 | 220 → 312 | 2,5 → 2,1 s | 2,5 → 2,1 s | 18 → 15,8 | 1,5 → 1,9 |
| Cone de Labareda | 323 → 454 | 293 → 409 | 3 → 2,5 s | 3 → 2,5 s | 22 → 19,4 | 1,5 → 1,9 |
| Raio Saltador | 231 → 344 | 216 → 317 | 4 → 3,4 s | 4 → 3,4 s | 30 → 26,4 | 1,5 → 1,9 |
| Rajada de Fogo | 162 → 230 | 138 → 196 | 2 → 1,7 s | 2 → 1,7 s | 15 → 13,2 | 1,5 → 1,9 |
| Lança Solar | 192 → 264 | - | 5 → 4,2 s | - s | 35 → 30,8 | 1,5 → 1,9 |
| Garra de Sombra | 169 → 248 | 157 → 211 | 4,5 → 3,8 s | 4,5 → 3,8 s | 24 → 21,1 | 1,5 → 1,9 |
| Estrondo | 116 → 162 | - | 8 → 6,7 s | - s | 15 → 13,2 | 1,8 → 2,3 |

### Dano por minuto num alvo, nível 20 — depois (maestria 1 → 5)

| Magia | Cajado | Varinha | Recarga no cajado | Recarga na varinha | Mana (cajado) | Força (cajado) |
|---|---|---|---|---|---|---|
| Orbe Arcana | 157 → 355 | 236 → 492 | 3,5 → 1,8 s | 2,1 → 1,1 s | 20 → 15 | 1,3 → 1,8 |
| Maldição Definhante | 152 → 214 | 119 → 168 | 5,8 → 2,9 s | 3,5 → 1,8 s | 25 → 18,8 | 1,5 → 2,1 |
| Lança de Raios | 198 → 457 | 184 → 457 | 4,6 → 2,3 s | 2,8 → 1,4 s | 25 → 18,8 | 1,6 → 2,3 |
| Lança de Gelo | 191 → 450 | 179 → 450 | 5,8 → 2,9 s | 3,5 → 1,8 s | 22 → 16,5 | 1,6 → 2,3 |
| Meteoro | 98 → 208 | 88 → 208 | 41,4 → 20,7 s | 25,2 → 12,6 s | 60 → 45 | 1,6 → 2,3 |
| Jato d'Água | 105 → 266 | 151 → 399 | 5,8 → 2,9 s | 3,5 → 1,8 s | 18 → 13,5 | 1,3 → 1,8 |
| Cone de Labareda | 183 → 420 | 165 → 427 | 6,9 → 3,5 s | 4,2 → 2,1 s | 22 → 16,5 | 1,6 → 2,3 |
| Raio Saltador | 147 → 347 | 133 → 333 | 9,2 → 4,6 s | 5,6 → 2,8 s | 30 → 22,5 | 1,6 → 2,3 |
| Rajada de Fogo | 126 → 242 | 125 → 239 | 4,6 → 2,3 s | 2,8 → 1,4 s | 15 → 11,3 | 1,5 → 2,1 |
| Lança Solar | 90 → 230 | - | 10 → 5 s | - s | 35 → 26,3 | 1,3 → 1,8 |
| Garra de Sombra | 98 → 231 | 88 → 222 | 10,4 → 5,2 s | 6,3 → 3,2 s | 24 → 18 | 1,6 → 2,3 |
| Estrondo | 74 → 175 | - | 11,2 → 5,6 s | - s | 15 → 11,3 | 1,5 → 2,2 |

### Guerreiro com espada de ferro (referência, não mudou)

| Nível | Dano do combo | Dano por segundo batendo | Dano por minuto, contando o fôlego |
|---|---|---|---|
| 1 | 43,5 | 15 | 617 |
| 20 | 69,1 | 23,8 | 982 |

A conta das magias é de um alvo só: área, saltos e vários inimigos somam por cima. O golpe básico do artefato não entra.

## Elementais com ideia própria (0.15.52)

Cada magia de ataque direto faz uma coisa sozinha depois de lançada. Código em `magia/elementais.ts` (os números em `EL`),
efeitos `el_*` no fim de `gen_vfx.py`, sim `fendas:simelementais`. Nada põe bloco no mundo nem quebra construção.

| Magia | A ideia |
|---|---|
| Cone de Labareda | queima-roupa: até 3 blocos a chama sai branca, dobra o dano e joga para trás |
| Brasa Viva | gruda (ou espera no chão e pula); cada golpe forte a alimenta, no terceiro estoura; água apaga |
| Muralha de Chamas | ninguém passa: quem encosta é jogado de volta (chefes atravessam queimando) |
| Rajada de Fogo | fornalha: segurando, o sopro cresce e esquenta até o dobro |
| Jato d'Água | jogado contra a parede, o alvo leva um segundo baque |
| Lança de Gelo | fica cravada; o próximo golpe a parte em estilhaços |
| Prisão de Gelo | golpes fracos racham e somam no estouro; um golpe forte quebra na hora |
| Jato Glacial | congela e, insistindo, parte o gelo num golpe pesado |
| Trilha de Gelo | o frio prende o inimigo molhado perto |
| Lança de Raios | entorta até quem está molhado ou de metal e fere metade a mais |
| Corrente de Raios | junta carga; soltando de propósito, um trovão cai no alvo (levar golpe perde) |
| Maré | ao soltar, o que sobrou corre em onda, apagando fogo e derrubando |
| Meteoro | guiado pelo olhar enquanto cai; em cheio, o triplo |
| Tempestade | os raios procuram molhados e metal; o último, enorme, cai em quem mais apanhou |

Reações usadas: água apaga a brasa e chama o raio; golpe de qualquer magia parte a lança, alimenta a brasa e racha a prisão.

### Dano num alvo, antes → depois (nível 20, maestria 5, melhor foco)

Conta das fórmulas do jogo, não medida em luta. "Bem jogada" supõe a condição da magia cumprida (queima-roupa, três golpes
na brasa, parede, segunda lança, golpe forte na prisão, alvo molhado, meteoro em cheio, sustentadas seguradas). Feiticeiro com
sobrecarga soma por cima. No PvP cada golpe continua limitado a 45% da vida.

| Magia | Golpe base | Por conjuração bem jogada | Por minuto | % do Guerreiro |
|---|---|---|---|---|
| Cone de Labareda | 14 → 14 | 26 → 45 | 568 → 995 | 58% → 101% |
| Brasa Viva | 4 → 4 | 7 → 73 | 80 → 878 | 8% → 89% |
| Jato d'Água | 8 → 8 | 13 → 32 | 399 → 958 | 41% → 98% |
| Lança de Gelo | 13 → 13 | 42 → 66 | 631 → 991 | 64% → 101% |
| Prisão de Gelo | 14 → 14 | 19 → 50 | 136 → 353 | 14% → 36% |
| Lança de Raios | 11 → 12 | 36 → 58 | 640 → 1048 | 65% → 107% |
| Meteoro | 30 → 30 | 69 → 208 | 208 → 624 | 21% → 64% |
| Tempestade | 9 → 9 | 83 → 156 | 249 → 468 | 25% → 48% |
| Muralha de Chamas | 7 → 7 | 16 → 16 | 65 → 65 | 7% → 7% |
| Rajada de Fogo | 3 → 3 | 6 → 11 | 226 → 383 | 23% → 39% |
| Jato Glacial | 2.5 → 2.5 | 5 → 7 | 202 → 283 | 21% → 29% |
| Corrente de Raios | 2.8 → 2.8 | 6 → 11 | 197 → 354 | 20% → 36% |
| Maré | 2 → 2 | 4 → 9 | 190 → 379 | 19% → 39% |

Guerreiro nível 20 com espada de ferro: 982 por minuto.

## Papéis das origens mágicas (0.15.52, pedido do Luis em 28/12)

A passiva dá afinidade, não exclusividade: qualquer um aprende qualquer magia. Regras em `magia/passivas.ts` (`PASSIVAS`), prova em
`fendas:simpapeis`.

| Origem | Passiva | Teto | Começo |
|---|---|---|---|
| Mago | Orbe e Explosão Arcana ecoam num anel maior; 2+ alvos devolvem mana | até metade do custo | Orbe |
| Bruxo | maldições duram 40% mais e pulam quando o alvo morre | 2 pulos, só o tempo que faltava; 10 de mana por maldição | Definhante (agora com lentidão), Fogos-Fátuos |
| Feiticeiro | trocar de elemento ou esperar 8 s carrega x1,6 num alvo | um alvo por carga | Lança de Raios e **Brasa** (nova; salvos recebem) |
| Druida | cura e bênção sobram 8% + regeneração para o mais ferido | 1 vez por pessoa a cada 10 s | Bosque e **Sarça** (0.16.14: ataque fraco em linha curta; 70% da Lança de Raios por uso, 14 de mana, recarga de 5 s no nível 1) |
| Bardo | canções desafinam (inimigo fere 15% menos); com amigos, controle maior e menos mana | não soma; até 3 amigos | Marcha, Estrondo |

A Sobrecarga (Feiticeiro) e a Raízes (Druida) saíram.

**Cura e barreira.** Luz, Barreira Arcana, Juramento de Luz, Bolha e Último Canto partem de 100% de força (100, 105, 110, 115, 120%);
o dano segue em 85%. Recarga própria: Luz 12 s no nível 1 e 9 s no quinto (era 21 e 10,5); Bosque 14 e 10,8 s (era 25 e 12,6).

### Golpe básico do artefato
Ritmo de longe 12 → 18 ticks e de perto 26 → 30; fôlego 12 → 6 (longe) e 10 (perto); dano de longe 7 → 4,8 (Centelha 70% → 90% dele),
de perto 10,5 → 7,5, chicote 8 → 6, pulso da Centelha 6 → 7, forte 20 → 17. Mana por golpe não mudou.

Um minuto num inimigo sem couraça, Mago nível 1, medido no mundo de mentira em node (não no servidor), com fôlego e mana; entre
parênteses, a parte do Guerreiro com espada de ferro (617, conta da 0.15.51). Queimadura e golpe forte ficam fora.

| Foco e artefato | Antes, longe | Antes, perto | Depois, longe | Depois, perto |
|---|---|---|---|---|
| Cajado, Centelha | 410 (66%) | 355 (58%) | 373 (60%) | 361 (59%) |
| Cajado, Fogo | 586 (95%) | 634 (103%) | 414 (67%) | 392 (64%) |
| Varinha, Centelha | 348 (56%) | 315 (51%) | 316 (51%) | 361 (59%) |
| Varinha, Fogo | 498 (81%) | 559 (91%) | 351 (57%) | 396 (64%) |

No terceiro minuto, sem mana, o Fogo cai para 309 a 349.

## Artefatos de história (0.15.53, parte A)

Sete artefatos a partir dos desenhos de `docs/concept/v1553`. Qualquer origem usa qualquer um; a origem ao lado é só a
afinidade do desenho. Mão secundária, com cajado ou varinha. Nunca se vendem: cada pessoa ganha o seu uma vez.
Regras em `magia/artefatos_historia.ts` (números em `NUM`), modelos em `art/artefatos/`, efeitos `at_` no fim do `gen_vfx.py`.

| artefato (`n`) | afinidade | golpe (3 de mana longe, 5 perto) | forte (35 de mana) | onde se conquista |
|---|---|---|---|---|
| A Hora Que Faltou (6) | Mago | areia que atrasa; de perto o disco varre à frente | disco de areia de 4 blocos, deixa lento | Reitor |
| Boneco das Mágoas (7) | Bruxo | alfinete que fica (até 5, dói por 8 s) | aperta todos os alfinetes em 8 blocos | Três Irmãs |
| Caixinha da Última Valsa (8) | Bardo | três notas em leque | a bailarina dança 6 s: força, pressa e magia +10% nos aliados | 1ª missão do povo feérico |
| Botão da Primeira Manhã (9) | Druida | espinho de luz | a flor abre: prende inimigos e cura 12% (mesmo alvo só a cada 12 s) | baú do círculo druida |
| As Cinco Sinas (10) | Feiticeiro | carta sorteada; a cor diz o efeito | as cinco cartas, repartidas entre até 5 | baú da Torre do Mago |
| Lanterna da Alma Só (11) | qualquer | a alma vai e volta | o fantasma persegue sozinho por 6 s | baú do fundo da Cripta Afundada |
| Rosto do Último Ato (12) | qualquer | riso, choro e fúria, nesta ordem | as três juntas; manda a face que viria | vitória sobre O Último Ator, no anfiteatro |

- Cartas: vermelha queima, azul gela, dourada salta a outro, roxa pesa e atrasa, verde cura 2% (no máximo a cada 5 s).
  Carta forte em 12% das vezes, vezes a sorte do Presságio; o baralho na mão dá +5% de sorte (teto do Presságio).
- Máscara: riso atordoa, choro faz o inimigo ferir 25% menos por 5 s, fúria fere 30% mais. Parado 4 s, volta ao riso.
- Bailarina e fantasma: um por pessoa. Alfinetes e fantasma crescem com o Presságio.
- `fendas:artefato` agora é `n + 16 × movimento` (faixa 0 a 95).
- Diário, "Gente da estrada": a estrela "Coisas que flutuam" dá um boato para cada um que falta.

Dano por minuto num alvo comum, golpe básico com mana (ensaio em node; Guerreiro com espada = 617):

| | Braseiro (régua) | Hora | Boneco | Caixinha | Botão | Sinas | Lanterna | Rosto |
|---|---|---|---|---|---|---|---|---|
| longe | 67% | 62% | 58% | 56% | 56% | 57% | 67% | 68% |
| perto | 63% | 58% | 60% | 52% | 52% | 55% | 63% | 64% |
