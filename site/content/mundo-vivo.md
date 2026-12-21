# O Mundo Vivo (v0.11)

Na versão 0.11, o **Overworld deixou de ser só a base** do grupo e passou a ter conteúdo próprio: vilarejos dos
6 Povos, bandidos e cultistas que patrulham por ali, feras de bioma, e estruturas que valem a pena visitar.

## Vilarejos

- Cada um dos 6 Povos jogáveis tem seu próprio vilarejo, com arquitetura e NPCs temáticos — nunca um reskin
  genérico. Ordem de construção planejada: **Herdeiros e Feéricos primeiro**, depois Shadar-kai, Mudapeles,
  Ventanos e Forjados.
- Vilarejos são **raros** (gerados por script perto de onde os jogadores exploram, ~1 a cada 1500 blocos),
  então encontrar um é um evento, não rotina.
- Todo vilarejo tem papéis de NPC fixos e visíveis: **Mercador**, **Mestre de Habilidades**, **Doador de
  Missões**, moradores soltos e um **Guarda** patrulhando — cada um com nome flutuante, nunca escondido atrás de
  um bloco sem graça.
- Veja a lista detalhada de prédios e layout em [Estruturas](estruturas.html).

## Reputação

- Cada Povo tem sua própria régua de reputação com o jogador. Reputação alta libera **descontos** e itens
  **exclusivos** na loja daquele Povo (ver a tabela de loja em cada [Povo](racas.html) — itens marcados
  "Honrado" exigem reputação alta).
- Faixas usuais: 25+ reputação já libera descontos/itens intermediários; 50+ libera itens de maior valor;
  70+ libera os itens "Honrado" exclusivos.

## Inimigos do Overworld

- Encontros são pensados para acontecer **naturalmente a cada 2–4 minutos** de exploração: patrulhas de
  bandidos de dia, cultistas à noite, feras de bioma — com mini-chefes (ex.: Capitão Bandido, Clériga
  Corrompida) sendo raros.
- Veja o roster completo, com imagens, em [Inimigos & Criaturas](inimigos.html).

## Dungeons e o castelo

- Dungeons do Mundo Vivo reaproveitam o montador de Expedições com um catálogo de salas temáticas por bioma —
  a mesma tecnologia usada nas Expedições do Arquipélago, mas ambientada no Overworld.
- Estruturas maiores (fortes de bandidos, castelos) funcionam como destino de missões de "gancho" — uma pista
  encontrada numa missão menor aponta para o local maior no mapa.

## Como explorar

- `/fendas:locais [tipo]` lista sítios já gerados e candidatos perto de você (comando de teste/admin).
- `/fendas:irpara <tipo>` teleporta para o sítio mais próximo daquele tipo, gerando um candidato se só existir
  um local possível.
