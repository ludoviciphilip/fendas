# Chifrudo Sem-Volta: investida de quatro

Modelo aprovado (geometria e textura não mudam). O medo vem da massa: um touro-gorila que abandona a postura de homem e vem de cabeça baixa em cima do jogador.

## Peso
- O peso mora nos ombros. Corcova e juba são o ponto mais alto; o quadril fica mais baixo que os ombros.
- Galope pesado em 0,6 s: mãos (R, depois L) batem, o peito afunda; o corpo se encolhe no ar; pés (R, depois L) batem e empurram; o corpo se estica com as mãos à frente. Contatos levemente desencontrados, nunca os quatro juntos.
- O corpo quica na vertical (mais baixo no apoio, mais alto na suspensão). Sem avanço de raiz: o jogo move a entidade.
- Juba, colar e tangas chegam atrasados.

## Silhueta de quatro
- De lado: rampa descendo da corcova para a garupa, braços longos como patas da frente, pernas curtas dobradas, cabeça projetada à frente da linha das mãos ou junto dela. Linha do dorso inclinada, nunca horizontal (senão vira mesa).
- De frente: cotovelos abertos, mãos separadas além da largura do peito, garras no chão apontando para a frente; juba como um monte escuro atrás do crânio.

## Vista do jogador (baixa, de frente)
- O crânio claro e os dois olhos vermelhos ficam sempre de frente para o jogador, com a cabeça quase parada enquanto o corpo galopa.
- Cabeça inclinada ~15 a 25° para baixo: chifres apontam para a frente e para cima, sem a testa esconder os olhos.
- As mãos não podem passar na frente do rosto no galope.

## Poses-chave (ângulos aproximados; + levanta a frente)
| Momento | Tronco | Cabeça (no mundo) | Braços e pernas |
|---|---|---|---|
| start 0,14 antecipação | -15° | -5° | joelhos cedem, braços recolhem |
| start 0,32 empina e ruge | +20° | +15°, boca 45° | braços abertos, garras altas e de lado, sem tapar o rosto |
| start 0,48 queda | -50° | -25° | mãos batem juntas, corpo afunda, tranco |
| charge apoio das mãos | -52° | -18° | braços quase retos, pés no ar atrás |
| charge encolhido | -55° | -20° | pés vêm para baixo do ventre, mãos recolhem |
| charge esticado | -40° | -16° | pés empurraram, mãos lançadas à frente |
| hit 0,13 carrega | -62° | -40° | mãos cravadas, chifres rentes ao chão |
| hit 0,25 chifrada (impacto) | -16°, arremetendo à frente | +6° (chifres varrem de baixo para cima; mais que isso joga os chifres para trás) | mãos saem do chão, abertas para os lados e para trás, sem tapar o rosto |
| hit 0,40 esmaga | como o fim do `attack` | | garras descem juntas |
| hit 0,60 | igual ao início de `recovery` | | |

## Evitar
- Homem engatinhando: joelhos no chão, braços curtos, quadril alto, passo alternado regular.
- Mesa: dorso horizontal e quatro apoios verticais em sincronia.
- Cabeça balançando junto com o tronco, ou afundada de modo que só se vê a juba.
- Mãos flutuando ou enterradas nos contatos; salto na emenda do loop.
