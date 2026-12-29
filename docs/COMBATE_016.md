# 0.16: Combate

Início em 29/12, depois de a 0.15 fechar em conteúdo (0.15.62). Um ponto por subversão, cada um terminado antes do próximo.
A ordem é proposta; o Luis pode trocar.

| Versão | Ponto | Estado |
|---|---|---|
| 0.16.0 | Impacto, parte 1: clarão branco no alvo, corte no cenário, vulto na esquiva | em andamento |
| 0.16.1 | Impacto, parte 2: rastro largo no golpe final e nas técnicas, alvo que cede, número de dano (desligado por padrão) | |
| 0.16.2 | Foice como tipo próprio; arma lançada que gira no alvo e volta | desenho para aprovar |
| 0.16.3 | Escudos, parry e armas que ocupam as duas mãos | desenho para aprovar |
| 0.16.4 | Armas à distância e gancho de escalada | desenho para aprovar |
| 0.16.5 | Famílias de inimigos | desenho para aprovar |
| 0.16.6 | Chefe que muda de rosto na troca de fase; ajuste geral de chefes | |
| 0.16.7 | Propósito e equilíbrio de todas as origens (depois dos escudos) | |

**Fora da 0.16 (Luis, 29/12):** o portal do Arquipélago e os serviços do Santuário no Overworld vão para a versão do próprio
Arquipélago. "nem faz sentido mexermos no arquipélago agora, já que ele vai ganhar um update próprio".

## 0.16.0: contrato das três peças

Regras comuns
- Efeito não polui nem esconde inimigo. Golpe comum continua discreto: linha fina, poucas faíscas.
- Só visual: dano, custo, tempo, empurrão, janela de esquiva e postura ficam iguais.
- Nada altera bloco. Queda do servidor não deixa nada para trás.
- Vibrant Visuals é o alvo. Vale na 1ª e na 3ª pessoa, e para os amigos em volta.
- Cada peça tem módulo próprio e exporta um interruptor (`export const X = { ligado: true }`), para a comparação antes e depois.

### A. Clarão branco no alvo
- Alvo atingido por golpe de jogador pisca em branco por 0,08 a 0,12 s, e só então segue a cor de dano do jogo.
- Golpe comum: branco parcial. Golpe final, pesado, carregado e técnica: branco cheio.
- Inimigos do Fendas, chefes e os monstros comuns do Minecraft. Dano contínuo (veneno, brasa) não pisca.
- Módulo `src/combat/clarao.ts`.

### B. Corte no cenário
- Golpe final, pesado ou carregado cuja lâmina passa perto do chão ou de uma parede deixa ali um corte que some em 2 a 3 s.
- Segue o ângulo da lâmina e a face do bloco. Risco fino de pedra partida com borda clara que esfria; nada de mancha grande.
- Formato por família: lâmina risca, machado e espadona abrem fenda larga, martelo e maça racham em estrela, lança fura.
- No máximo 3 marcas por jogador; a mais velha sai antes. Golpe comum não marca.
- Módulo `src/combat/marcas.ts`.

### C. Vulto na esquiva
- A esquiva deixa no ponto de partida um vulto do jogador, parado na pose da esquiva, que se desfaz em quadradinhos em cerca de 0,4 s.
- Cor do povo. Semitransparente em xadrez de pixels cheios, sem mistura suave. Um vulto por esquiva; a investida deixa um só.
- Em 1ª pessoa quem esquiva não pode ter a tela coberta: o vulto nasce atrás ou não aparece para ele.
- Módulo `src/combat/vulto.ts`.
