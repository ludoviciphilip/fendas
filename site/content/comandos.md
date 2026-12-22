# Comandos

Extraído de `addon/src/main.ts` (`registerCommand`). "Admin/GameDirectors" funciona para operadores mesmo sem
`cheats` ligado no mundo; "Admin" puro exige permissão de operador máxima.

<div class="inline-row">
<div class="ic"><img src="assets/icons/diario.png" alt="Diário do Andarilho"><span>Diário</span></div>
<div class="ic"><img src="assets/icons/emblema.png" alt="Emblema"><span>Emblema</span></div>
<div class="ic"><img src="assets/icons/chave_expedicao.png" alt="Chave de Expedição"><span>Chave</span></div>
</div>

## Comandos de jogador

| Comando | Descrição |
|---|---|
| `/fendas:menu` | Abre o Diário do Andarilho (qualquer jogador). |
| `/fendas:vitrine [efeito]` | Mostra os efeitos visuais do Fendas (vitrine de VFX). |
| `/fendas:animteste` | Diagnóstico de animações: sequência A–F para calibrar a direção da lâmina na pose. |

## Comandos de administração / teste (GameDirectors, `cheatsRequired: false`)

| Comando | Descrição |
|---|---|
| `/fendas:arquipelago` | Viaja ao Arquipélago Celeste. |
| `/fendas:nivel <nível>` | Define seu nível do Fendas. |
| `/fendas:xp <quantidade>` | Dá XP do Fendas. |
| `/fendas:recarregar` | Zera recargas e enche stamina/mana. |
| `/fendas:classe` | Troca de classe/origem de graça (teste). |
| `/fendas:raca` | Troca de povo de graça (teste). |
| `/fendas:locais [tipo]` | Lista sítios de estruturas gerados e candidatos. |
| `/fendas:irpara <tipo>` | Teleporta para o sítio mais próximo do tipo (gera um candidato se precisar). |
| `/fendas:reconstruir` | Refaz o vilarejo em que você está com o visual atual. **Apaga** o que houver dentro dele. |
| `/fendas:invocar <inimigo>` | Invoca um dos inimigos do Mundo Vivo na sua frente. Também aceita `nomade`, `caravana`, `cerco` e `reencontro`. |

## Comandos de administrador (Admin)

| Comando | Descrição |
|---|---|
| `/fendas:reskin` | Reconverte blocos antigos do Arquipélago para o palete celeste atual (destrutivo: converte blocos por TIPO, inclusive em construções de jogador feitas com os mesmos blocos vanilla — peça backup antes de usar). |

## Dicas rápidas do Diário (em jogo)

- Trocar de Povo custa **1 Coração da Tempestade**, no Oráculo Ventana do Santuário.
- No Santuário: **Púlpito** = Quadro de Missões · **Magnetita** = Altar de Expedição · **Barril** = Mercador.
- Na Ilha do Trono: toque o sino para invocar **Zéfira** (reúna o grupo na arena antes).
