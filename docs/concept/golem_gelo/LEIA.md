# Golem de gelo da Lua de Sangue

Escolhido em 26/12 (o Luis deixou a escolha com o assistente): opção da direita de `golem_gelo_a_1.webp`, o guardião dos escudos.
Vistas: `golem_vistas_1.jpg` (frente, lado, costas).

## Alvo
- Corpo de gelo azul-escuro rachado, com veios vermelhos acesos; cabeça em bloco enterrada nos ombros, fendas vermelhas no lugar dos olhos.
- Dois escudos-torre de gelo presos aos antebraços, quase do ombro ao chão. São a parte mais larga da silhueta.
- Leque de cristais desiguais nas costas, vermelhos na base e azul-claros na ponta. Repete o leque da Rainha.
- Nas costas, só os cristais grandes: as pedrinhas soltas do meio e os dedos do desenho saem.

## Combinado com o código (`addon/src/magia/rainha_lua.ts`)
- Id `fendas:golem_lua`, propriedade `fendas:estado` de 0 a 3, como `fam_vigia`: 0 parado, 1 andando, 2 golpe, 3 queda.
- Clipes: `idle`, `move`, `act` (golpe com o escudo; impacto cedo, porque o dano sai no começo) e `queda` (parte-se em cacos).
- Altura do corpo por volta de 2,1 blocos, com o leque até uns 2,9. Colisão 0,9 x 2,0. Movido por script, sem física, como os familiares.
- `TIPO_GOLEM` passa a este id; entra em `alturas.ts`, nomes e som de dor. Não pode mudar nada do Pequeno Vigia.
