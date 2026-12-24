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

## Próximos (aprovados pelo Luis em 2026-12-23: "Li e adorei TUDO!!!")
| Chefe | Ideia central | Fase que muda tudo |
|---|---|---|
| Capitão Bandido | Duelo sujo, rápido, com fintas | Joga areia e luta em dupla com um arqueiro que muda de telhado |
| Clériga Corrompida | Ritual que precisa ser interrompido | O altar cura; quebrar os selos em volta para voltar a feri-la |
| Guardião de Gelo | Lento e imenso, terreno escorregadio | O chão congela em anéis e só sobra um caminho seguro por vez |
| Devorador da Selva | Puxa e prende | Engole um jogador, e o grupo precisa quebrar a postura para soltá-lo |
| Zéfira | Refazer junto com o Arquipélago (0.16) | A definir com a história |
