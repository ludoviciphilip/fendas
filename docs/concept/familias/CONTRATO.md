# 0.16.10: contrato das famílias (regras e modelos seguem isto; não mudar sem anotar no relatório)

Alvos: `docs/concept/familias/escolhido_*.png` (manda) e `familias1610/vistas/vista_*_1.jpg` (lado e costas).
Clipes de todos: `idle` (laço), `move` (laço), `windup`, `attack`, `recovery`, `hit` 0,35 s, `death` 1,2 s. Ações: 1 windup, 2 attack, 3 recovery, 4 hit, 5 death.
Segundo golpe: `swipe_windup` (9) e `swipe_attack` (10). Guarda: `guard_in` 0,4 s (11), `guard` laço (12), `guard_out` 0,4 s (13).
Golpe especial do líder: `special_windup` (14), `special_attack` (15), `special_recovery` (16). A propriedade `fendas:acao` dos novos vai de 0 a 16.
O dano sai no impacto marcado, em segundos depois do começo do clipe de ataque.

| id | nome | alvo | papel | vida | caixa (larg x alt) | windup / attack / recovery | impacto | regra |
|---|---|---|---|---|---|---|---|---|
| desbotado_manto | Desbotado do Manto | desbotado_protetor | protege | 48 | 0,9 x 1,9 | 0,8 / 0,3 / 0,8 | 0,15 | golpe com a borda pesada do manto, alcance 3, dano 7. Guarda: abre o manto; tiro e magia pela frente param nele, para ele e quem está atrás |
| sem_volta_abutre | Abutre Sem-Volta | sem_volta_atirador | atira | 22 | 0,8 x 1,9 | 1,0 / 0,3 / 0,7 | 0,1 | papo incha e cospe, alcance 16, dano 5; deixa poça pequena por 3 s |
| quebra_jura_casulo | Casulo Quebra-Juras | quebra_jura_protetor | protege | 44 | 0,9 x 1,9 | 0,8 / 0,35 / 0,9 | 0,15 | fechado (guarda) quase não sofre dano; abre para atacar em volta, alcance 3, raio 2,5, dano 8 |
| carcereiro_besteiro | Carcereiro Besteiro | carcereiro_atirador | atira | 28 | 0,8 x 1,9 | 1,1 / 0,2 / 1,0 | 0,05 | grilhão reto, alcance 18, dano 5; deixa lento por 1,5 s, nunca prende |
| oco_catapulta | Catapulta Oca | oco_atirador | atira | 34 | 1,1 x 1,9 | 1,3 / 0,4 / 1,1 | 0,2 | brasa em arco de 6 a 20 blocos, aviso no chão, raio 2,5, dano 9. De perto: segundo golpe 0,7 / 0,4, impacto 0,2, alcance 3, dano 6 |
| procissao_andarilho | Andarilho da Procissão | neve_andarilho | avança | 22 | 0,6 x 1,9 | 0,5 / 0,5 / 0,7 | 0,15 e 0,38 | dois cortes, alcance 3, dano 4 cada |
| procissao_lanterneiro | Lanterneiro da Procissão | neve_lanterneiro | atira | 24 | 0,7 x 1,9 | 1,0 / 0,3 / 0,7 | 0,1 | luz fria, alcance 15, dano 5, deixa lento por pouco tempo, nunca congela |
| procissao_carregador | Carregador da Procissão | neve_carregador | protege | 56 | 1,1 x 1,9 | 0,9 / 0,35 / 0,9 | 0,18 | bate com a porta, alcance 3,5, dano 8. Guarda: porta à frente, segura golpe e tiro de frente |
| procissao_guia | Guia da Procissão | neve_lider | líder | 85 | 0,9 x 1,9 | 0,9 / 0,35 / 0,8 | 0,18 | varre com o cajado, alcance 4, dano 9. Especial 1,4 / 0,4 / 1,1, impacto 0,1: toque do sino, onda no chão, raio 4,5, dano 10 |
| mare_marujo | Marujo da Maré | costa_marujo | avança | 24 | 0,6 x 1,9 | 0,5 / 0,25 / 0,6 | 0,12 | gancho, alcance 3, dano 6 |
| mare_arpoador | Arpoador da Maré | costa_arpoador | atira | 26 | 0,7 x 1,9 | 1,0 / 0,3 / 0,9 | 0,12 | arpão reto, alcance 17, dano 6 |
| mare_casco | Casco da Maré | costa_casco | protege | 60 | 1,1 x 1,9 | 0,9 / 0,35 / 0,9 | 0,18 | empurra com o casco, alcance 3,5, dano 8. Guarda igual à do Carregador |
| mare_capitao | Capitão da Maré | costa_capitao | líder | 90 | 0,9 x 1,9 | 1,0 / 0,45 / 0,9 | 0,22 | âncora em volta, alcance 4,5, raio 4, dano 10. Especial 1,2 / 0,5 / 1,1, impacto 0,2: lança a âncora em linha, 10 blocos, dano 7, e puxa |

Altura DESENHADA: líderes 2,5 blocos; carregador, casco e manto 2,3; catapulta 2,2 sem a brasa; os outros 1,9 a 2,1. A caixa fica em 1,9.
Costa: pele cinza-azulada pálida, NÃO verde, com coral e cracas (não pode lembrar o Afogado do jogo).
O capitão arrasta a âncora numa corrente; o recorte corta parte dela, ver `docs/concept/familias/familia_costa_1.jpg`.

## Acréscimo de 30/12, 03h40: segundo golpe dos líderes
Alcance 3, ações 9 e 10; ao terminar segue para `recovery`.
| id | swipe_windup / swipe_attack | impacto | dano | gesto |
|---|---|---|---|---|
| procissao_guia | 0,5 / 0,35 | 0,15 | 6 | estocada curta com a ponta do cajado |
| mare_capitao | 0,55 / 0,4 | 0,18 | 7 | soco com o punho enrolado na corrente |

Sem os clipes `guard_*` o protetor não ergue guarda; sem `special_*` e `swipe_*` o líder perde golpes. Todos são obrigatórios.
