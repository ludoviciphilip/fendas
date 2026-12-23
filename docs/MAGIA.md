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
