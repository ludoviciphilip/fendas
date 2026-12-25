# Habilidades de raça (0.14)

Pedido do Luis (2026-12-24): várias por raça, criativas, com a lore como referência (`docs/RACAS.md`). Decisões dele no ROADMAP, seção 0.14.

## Regras
- Cinco por raça, na ordem abaixo. A 1ª vem com a raça. Todas as liberadas aparecem no Emblema, sem limite de quantas usar.
- Para liberar: nível do personagem, reputação com o PRÓPRIO povo e a provação da vila. Níveis 5, 12, 20, 30; reputação 20, 40, 70, 100.
- Trocar de raça zera poderes e provações. Nível e reputação ficam (a confirmar com o Luis). Avisar antes de confirmar.
- Quem usa a própria skin também se transforma.
- Voo: 15 s, recarga de média para longa, liberado em arena de chefe. Chefe precisa de resposta a quem voa; a névoa contém por cima.
- Forma de fera: sem armas, sem Cinzas, sem magia; garras e golpes próprios. Sair da forma a qualquer momento usando o Emblema de novo.
- Toda transformação termina limpa em morte, saída do jogo, troca de dimensão, fim do tempo e erro. Nada de item perdido.
- Força: a 1ª no nível das atuais; a 5ª é o grande momento da raça, recarga de 3 a 5 minutos.
- Textos do jogo sem ticks nem fórmulas. Só APIs estáveis. Ninguém é ferido por amigo.

## As trinta (ids fixos)
| Raça | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| mudapele | `forma_bestial` (já existe, vira a Fera: mais vida e dano, garras) | `pele_rapina`: asas, voo de 15 s | `pele_miuda`: raposa pequena e veloz, inimigos perdem você de vista | `pele_couraca`: chifres e placas, investida que derruba | `pele_mae`: o animal que o sonhou, enorme, por 20 s |
| shadar | `passo_veu` (existe) | `duplo_desbotado`: deixa um duplo que atrai inimigos e estoura | `costurar_sombra`: prende o inimigo pela própria sombra | `virar_sombra`: 4 s intocável, atravessa inimigos, não ataca | `mil_anos`: cobra em volta todo o dano que você sofreu há pouco |
| feerico | `encanto_feerico` (existe) | `laco_espinhos` (existe) | `troca_justa`: troca de lugar com o alvo, amigo ou inimigo | `roda_cogumelos`: duas rodas que ligam dois pontos por 2 min | `promessa`: por 10 s, a morte de um aliado ou a sua não acontece |
| ventano | `lufada` (existe) | `corrente_ascendente`: coluna de ar que ergue o grupo e deixa planar | `muralha_vento`: devolve projéteis | `prender_no_ar`: suspende um inimigo e o derruba | `olho_tempestade`: o vento gira em volta de você e arrasta inimigos |
| forjado | `nucleo` (existe) | `braco_martelo`: o braço vira martelo, 3 golpes que quebram postura | `braco_canhao`: carrega e dispara o Coração de Brisa | `fortaleza`: imóvel, quase imune, atrai os inimigos e protege quem está atrás | `remontar`: ao cair, desmonta e se remonta uma vez |
| herdeiro | `segundo_folego` (existe) | `armadilha_estrada`: arma no chão que prende e fere | `estandarte_povo`: área que fortalece o grupo | `licao_aprendida`: repete o último golpe especial que você viu um inimigo ou amigo usar | `teimosia_povo`: por 12 s, quanto menos vida, mais forte; não cai abaixo de 1 |

## Código
`addon/src/races/poderes.ts` é a base comum:
```ts
export interface Poder extends Ability { raca: string; ordem: 1 | 2 | 3 | 4 | 5; provacao?: string }
export function poder(d: Poder): void;                       // registra em ABILITIES e na tabela da raça
export function poderesDe(raca: string): Poder[];            // em ordem
export function liberado(p: Player, id: string): boolean;
export function libera(p: Player, id: string): void;         // concluiu a provação
export function falta(p: Player, id: string): string | undefined; // o que falta, em texto de jogador
```
Cada raça em `addon/src/races/poderes_<raca>.ts`, teste em `addon/src/test/sim_poderes_<raca>.ts`.

## Provações
Uma por habilidade da 2ª à 5ª, dada pelo mestre da vila daquele povo, com a voz dele. Pedem que o jogador USE o que a raça é, e não matar N bichos.
A 5ª é a mais difícil. Escrita depois das habilidades prontas.

## Decisões do Luis (2026-12-24, depois do 1º teste da 0.14.0)
- O 5º poder (nível 30) só depois de vencer a Zéfira: ela é a chefe do primeiro reino, não a final do mod.
- Laço de Espinhos conquistado; escudo da Fera; Virar Sombra; rodas que somem com quem plantou; Remontar automático: ficam assim.
- O mestre RECUSA a provação sem o nível e a reputação.
- **Trocar de povo é começar do zero:** nível e reputação também zeram, "como se fosse outro personagem".
- Zéfira contra quem voa: só no Arquipélago.
- Fera marrom aprovada ("Gostei do design da fera!!"); chifres de touro; manto de penas no Ventano; cabelo prata sugerido no Shadar-kai;
  cauda do Mudapele continua com capa. Sem "sortear" na origem.
- Criador: "ACHEI MUITO FODA". A câmera girando no fim, também.

## Perguntar de novo
- Voando, armas e arco continuam liberados? (ele ainda não testou; perguntar depois das correções)
- Botão B do controle fecha o criador em vez de voltar: serve? (não respondeu)

## Limites conhecidos
- Atalho de teste: `/fendas:poderes tudo` e `/fendas:provacao <id|conclui|zera>`.
- Pele miúda e porte do corpo não mudam a caixa de acerto. Virar Sombra não desliga a colisão. O duplo é só efeito.
