# 0.16: Combate

Início em 29/12, depois de a 0.15 fechar em conteúdo (0.15.62). Um ponto por subversão, cada um terminado antes do próximo.
A ordem é proposta; o Luis pode trocar.

| Versão | Ponto | Estado |
|---|---|---|
| 0.16.0 | Impacto, parte 1: clarão branco no alvo, corte no cenário, vulto na esquiva | no servidor de teste desde 29/12, 10:56 |
| 0.16.1 | Impacto, parte 2: rastro largo no golpe final e nas técnicas, alvo que cede, número de dano (desligado por padrão) | aprovada pelo Luis em 29/12 ("o knockback ficou ótimo!") |
| 0.16.2 | Foice como tipo próprio; arma lançada que gira no alvo e volta | no servidor de teste desde 29/12, 14:38 |
| 0.16.3 | Chuva de Flechas: duas flechas sempre no inimigo mirado, mesmo dano médio (pedido do Luis); conserto da foice piscando; foice mais lenta, com puxão maior | no servidor de teste desde 29/12, 17:27 |
| 0.16.4 | Técnicas das foices lendárias: Última Colheita e Três Badaladas | subiu junto com a 0.16.5 |
| 0.16.5 | Cinco Cinzas próprias da foice | no servidor de teste desde 29/12, 18:25 |
| 0.16.6 | Conserto: golpes de foice e luvas paravam no meio (fórmula de 1ª pessoa) | publicada no teste em 29/12 |
| 0.16.7 | Escudos, parry, armas que ocupam as duas mãos e postura rebalanceada | aprovada em 21/21 testes; no servidor de teste |
| 0.16.8 | Consertos: escudos na mão, Guardião da Tormenta de lado, marca da mira dobrada | no servidor de teste desde 30/12, 01:59 |
| 0.16.9 | Armas à distância, em estilo steampunk | no servidor de teste desde 30/12, 03:17 |
| 0.16.10 | Famílias de inimigos | no servidor de teste desde 30/12, 17:20 |
| 0.16.11 | Consertos do teste de 30/12: coice em 1ª pessoa, projéteis visíveis, arcos que saíam da tela, corda da besta, mira em alvo mais alto, Manto, Besteiro, efeito da porta do Carregador; bênçãos no Grimório | no servidor de teste desde 30/12, 22:33 |
| 0.16.12 | Chefe novo que muda de rosto a cada fase (o último ator, num teatro em ruínas); ajuste geral dos outros chefes | no servidor de teste desde 31/12, 05:06 |
| 0.16.13 | Técnicas próprias dos arcos e armas de fogo | no servidor de teste desde 31/12, 07:31 |
| 0.16.14 | Propósito e equilíbrio de todas as origens (tabela em `ROADMAP.md`, "Rebalanceamento das origens") | subiu dentro da 0.16.15 |
| 0.16.15 | Revisão geral pedida pelo Luis em 31/12: consertos de equilíbrio, arenas, progressão, animações e efeitos | no servidor de teste desde 31/12, 23:04 |
| 0.16.16 | Prêmio de chefe para todos que estão no mundo (pedido do Luis em 31/12); experiência só de quem lutou, mesmo caído ou longe | no servidor de teste desde 01/01/2027, 01:33 |
| 0.16.17 | O que o chefe carrega (penas, cristais, selo) também vai para todos; na 0.16.16 só ia para quem estava a 32 blocos | no servidor de teste desde 01/01/2027, 03:16 |
| 0.16.18 | Magias contínuas mais cheias em 1ª pessoa, braço mais alto em 3ª, efeitos próprios das doze técnicas; Recuo da Andorinha fere alvo distante | no servidor de teste desde 02/01/2027, 06:23 |
| 0.16.19 | Foice do Sineiro, Portão do Carcereiro e Escudo da Meia-Lua podem ser conquistados no mundo | no servidor de teste desde 02/01/2027, 07:14 |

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
**Retirado na 0.16.1.** Luis, 29/12: "achei que ficou estranho, acho que essa piscada não combina com o minecraft". Não propor de novo.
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

## 0.16.1: contrato das três peças

Valem as regras comuns da 0.16.0: só visual, discreto no golpe comum, interruptor por peça, nada escondendo inimigo.

### D. Rastro largo
- Só no golpe final, no carregado e nas técnicas de corte. Golpe comum e pesado comum seguem com a linha fina que o Luis escolheu.
- Uma faixa em degraus de pixels cheios que segue o caminho real da lâmina: branca na frente, passando para a cor da arma e
  escurecendo atrás. Fica parada no ar por um instante (0,15 a 0,25 s) e se desfaz em pedaços, de trás para a frente.
- Larga, mas vazada: dá para ver o inimigo através dela. Arma especial usa a cor dela; comum, aço claro.
- Substitui o corte grande que hoje sai nesses golpes; não soma dois desenhos.
- Módulo `src/combat/rastro_largo.ts`.

### E. Alvo que cede
- O corpo do inimigo entorta para longe do golpe e volta com peso. Pouco no golpe comum, muito no final, pesado e técnica.
- Segue o lado de onde veio o golpe: da esquerda, da direita, de frente ou de cima.
- Grande e chefe cedem no tronco e na cabeça, sem sair do lugar nem perder o ataque: só um solavanco, nunca atrasa o golpe deles.
- Módulo `src/combat/cede.ts`.

### F. Número de dano
- Opção "Número de dano" em Opções, DESLIGADA por padrão, por jogador. Só quem ligou vê, e só o dano que ele mesmo causou.
- Mostra o dano como a vida do inimigo o sente (com vida extra). Salta do alvo, sobe pouco, some em até 0,8 s.
- Branco no comum, dourado no crítico, maior no golpe forte. Dano contínuo junta em um número por vez, sem chuva de números.
- Módulo `src/combat/numeros.ts`.

## 0.16.2: foices, escolha do Luis (29/12): "2, 3, 2"
Opções contadas da esquerda para a direita em `docs/concept/foices/`.
- **Foice de ferro, opção 2:** lâmina larga, ponta curta atrás do colar, couro no cabo.
- **Colheita de Estrelas, opção 3:** lâmina grande à esquerda e uma menor espelhada à direita, em volta de um aro dourado vazio com uma
  estrela pálida dentro. Cuidado: não pode ler como machado duplo; a lâmina grande manda na silhueta. Fio claro o bastante para a noite.
- **Foice do Sineiro, opção 2:** a lâmina é um caco enorme de sino de bronze, com a borda grossa como fio e um badalo na corrente.
- **Luta, aprovada pelo Luis (29/12):** "sim para as três! Só acho que não precisa fazer elas errarem fácil quem está colado em você".

### Contrato da foice
**Nomes fixos** (as duas equipes usam estes, sem mudar)
- Família `scythe`, texto "Foice", prefixo de clipe `fc`.
- Comuns `fendas:foice_<material>`, nos mesmos sete materiais da espadona e com os mesmos sufixos dela.
- Lendárias `fendas:colheita_estrelas` ("Colheita de Estrelas") e `fendas:ultimo_sineiro` ("Foice do Sineiro").
- Técnica de arremesso `foice_lancada` ("Foice Lançada").

**Luta**
- Duas mãos. Golpes largos e lentos, que pegam vários inimigos. Acerta também quem está colado: NENHUMA zona morta perto do jogador.
- Puxa um pouco em vez de empurrar: o alvo comum vem até perto de 1 bloco na direção do jogador e nunca passa por ele nem para dentro
  dele. O golpe final joga para o lado do corte. Chefe não se move; mini-chefe, pouco. Dano contínuo nunca move.
- Dano por segundo entre a alabarda e a espadona contra um alvo; a vantagem é acertar vários. Fôlego de arma pesada.
- Alcance menor que o da alabarda, que segue sendo a arma de manter distância.
- Foice Lançada: sai da mão, para no alvo ou no fim do caminho, gira ali por cerca de 1 s ferindo em volta e volta para a mão, onde o
  jogador estiver. Enquanto isso ele está desarmado: não ataca nem usa técnica, mas anda e esquiva. Trocar de item, morrer, sair ou mudar
  de dimensão nunca perde nem duplica a arma. O item não sai do inventário: só some da mão, no visual.
- Ceifadora do Inverno (`fendas:ceifa_inverno`) passa de alabarda a foice, com a Última Nevasca igual e o mesmo escalonamento.

**Retorno do Luis (29/12, 0.16.2):** peso bom; Última Nevasca "ficou linda"; puxão "suave e talvez até demais, mal dá pra sentir", e exigia
estar perto; "bem quebrada contra grupos", pediu mais pesada, lenta e com mais gasto. Na 0.16.3: 17% mais lenta no combo, custo por golpe
acima do da espadona, puxão pelo dobro da distância e até 2 blocos além da lâmina, sem ferir. O dano por golpe não mudou.

### Lendárias: aprovado pelo Luis (29/12), "Gostei das duas!"
Fazer depois que a família da foice estiver junta e testada.
- **Colheita de Estrelas, "Última Colheita":** cada inimigo atingido fica com uma estrela presa nele; no fim o jogador puxa a foice e
  todas voltam de uma vez para o aro, ferindo quem estiver no caminho.
- **Foice do Sineiro, "Três Badaladas":** bate a foice no chão três vezes, cada badalada abre uma onda maior; a terceira desequilibra.
  Quem levar um golpe no meio perde o resto.
- **Onde achar:** a do Sineiro numa missão, a das Estrelas como prêmio de masmorra. Nenhuma à venda. Detalhes da missão não vão para
  mensagens, commits nem wiki: ele prefere descobrir jogando.

## 0.16.4 e 0.16.5: contrato das técnicas da foice

Regras comuns
- Dano, custo e recarga medidos contra as técnicas de peso parecido. A foice já domina grupos: técnica nova não pode aumentar isso.
- O jogo ignora golpe igual ou menor dentro de 10 ticks e aceita um só maior no meio: batidas seguidas se conferem uma a uma no servidor.
- Chefe nunca é arrastado, preso nem atraído. Nada altera bloco. Tudo o que fica no mundo some sozinho, ao sair, morrer ou reiniciar.
- Efeito legível de noite, sem esconder inimigo, e versão própria em 1ª pessoa com a mira livre.
- Texto simples, sem ticks, fórmulas nem inglês. Efeito bom vale para jogadores aliados; efeito ruim respeita a regra de PvP.

### Lendárias (0.16.4), aprovadas em 29/12
- **Última Colheita** (`ultima_colheita`, Colheita de Estrelas, dano arcano): ceifa larga; cada atingido fica com uma estrela presa nele. No
  fim o jogador puxa a foice e todas voltam de uma vez para o aro, ferindo quem estiver no caminho de cada uma.
- **Três Badaladas** (`tres_badaladas`, Foice do Sineiro, dano sagrado): bate o cabo no chão três vezes, cada badalada abre uma onda maior que
  a anterior; a terceira desequilibra. Levar um golpe no meio perde o resto. Som de sino grave, de verdade, um tom abaixo a cada vez.
- A Colheita entra entre as armas da Clériga Corrompida. A do Sineiro virá de uma missão própria, ainda por fazer: até lá segue guardada.

### Cinzas da foice (0.16.5), aprovadas em 29/12: "Pode seguir com as cinco sss! Adorei a Hora Marcada"
- **Lua Minguante** (`lua_minguante`): três cortes no mesmo inimigo, cada um mais fechado e mais forte; o último dói mais. Não acerta os outros.
- **Hora Marcada** (`hora_marcada`): marca um inimigo por 6 s. No fim, uma foice de sombra cai sobre ele e devolve parte de todo o dano que o
  GRUPO causou nele nesse tempo, com teto. É a preferida do Luis: merece o melhor efeito. A marca não pode esconder o rosto nem o aviso do chefe.
- **Espantalho** (`espantalho`): crava um espantalho que os inimigos comuns atacam por uns 5 s. Chefe e mini-chefe ignoram.
- **Sulco** (`sulco`): corre arrastando a lâmina; o rastro no chão fica aberto alguns segundos e fere quem pisar. Só visual, nenhum bloco muda.
- **Última Safra** (`ultima_safra`): por 12 s, cada inimigo que morre perto cura um pouco o jogador e os aliados, até um limite.
- Conquistadas explorando, sem venda. Os lugares NÃO vão para mensagens nem para a wiki: o Luis quer descobrir jogando.

## 0.16.7: escudos, parry, duas mãos e postura (regras aprovadas pelo Luis em 29/12)
- **Escudo:** mão esquerda, agachar levanta, protege só a frente. Cada golpe segurado gasta stamina; sem stamina, a guarda quebra.
  Broquel (defesa fraca, parry mais fácil), cavaleiro (equilíbrio), torre (quase tudo, até magia; sem parry, anda mais devagar).
- **Parry:** erguer logo antes do golpe. Errou o tempo, vira defesa comum. Comum fica aberto a um contra-ataque forte; chefe perde muita
  postura e só abre depois de vários. Golpe gigante, ataque no chão e explosão: só esquiva.
- **Golpe de resposta:** escudo erguido, atacar logo depois de defender solta um pesado mais rápido.
- **Duas mãos:** espadona, foice, alabarda e arco desligam o que está na mão esquerda (escudo, artefato, cajado, selo). O item não sai do
  lugar. As de corpo a corpo quebram mais postura. A maça continua de uma mão, para o Paladino.
- **Dois escudos especiais**, prêmios de exploração.
- **A medir antes de programar:** como o escudo do próprio jogo age antes do nosso evento de dano.

### Postura, como está hoje (lido no código em 29/12, falta medir em sim)
- Comuns do Fendas aguentam de 30 a 220, a maioria entre 50 e 80; monstro do jogo sem valor próprio, 100. Recupera 10 por segundo.
- Quebrou, volta a zero na hora e sem resistência: dá para quebrar de novo em seguida.
- Golpe pesado tira 35 mais 2 por ponto de Força: com 20 de Força são 75, e um só quebra a maioria dos comuns.
- Artefato tira 8 por tiro e 38 no ataque forte. As magias elementais do Feiticeiro quase não tiram postura direta.
- Todo acerto de 9 de dano ou mais toca o recuo forte (`react heavy`), que parece quebra de postura sem ser.
- **Proposta:** pesado cresce menos com a Força; artefato pela metade; cada quebra seguida exige mais, e volta ao normal depois de um tempo;
  recuo forte só em golpe pesado, técnica ou magia forte; parry e armas de duas mãos viram os melhores meios de quebrar.

**Aprovado pelo Luis em 29/12:** os quatro pontos da postura; "os inimigos, em particular os bosses precisam segurar mais antes de quebrar".
**Desenhos:** broquel 1, cavaleiro 2, torre 3, Portão do Carcereiro 2, Meia-Lua 3 (`docs/concept/escudos/`).
**Reitor:** a queda a cada Raio Saltador é a regra das velas (`boss/reitor.ts`, `REGRAS.forte` 0,015): um golpe de 1,5% da vida apaga uma
vela e o deixa 3 s caído, a cada 10 s. Precisa exigir bem mais, sem tirar das velas o papel na luta.

**Medido em 29/12:** o escudo do jogo, com o jogador agachado, anula todo golpe de frente antes do nosso evento e não informa o desgaste.
Por isso ele vira Broquel em qualquer das mãos, e o Guerreiro começa com o de Cavaleiro. Portão e Meia-Lua nunca somem: gastos, param de
defender até o conserto. Os dois ainda precisam de um lugar no mundo.

## 0.16.9: armas à distância (aprovado pelo Luis em 30/12)
"nada muito moderno, algo mais steampunk". O gancho de escalada saiu da 0.16 e vai para a versão do Arquipélago.
1. **Soltar no ponto:** soltar a flecha assim que a corda chega ao fim dá um tiro mais forte.
2. **Recarga com ritmo:** um segundo clique na hora certa recarrega mais rápido; errar atrasa um pouco.
3. **Tiro na cabeça:** mais dano e mais postura.
4. **Mãos:** arma de fogo longa ocupa as duas; a pistola e o revólver, uma só, e combinam com escudo.
5. **Flechas especiais:** fogo, gelo e fumaça, feitas na bancada.

| Arma | Como joga |
|---|---|
| Arco de Roldanas | demora a puxar, mas segura a mira sem cansar |
| Besta de Manivela | vários virotes seguidos, fracos e rápidos |
| Revólver de Engrenagens | seis tiros; agachado, descarrega todos de uma vez |
| Arpão a Vapor | puxa o inimigo leve, ou puxa o jogador até o pesado |
| Morteiro de Mão | granada em arco, lenta, para grupos |

As mais simples têm receita; as melhores vêm de exploração e chefes.
**Desenhos escolhidos (30/12):** arco 1, besta 1, revólver 1, arpão 1, morteiro 3 (`docs/concept/distancia/escolhido_*.png`); projéteis aprovados
(`projeteis_fogo_1.jpg`, `projeteis_flechas_1.jpg`), com a bala bem menor no jogo que na folha.

**Projéteis novos em todas as armas** (Luis: "hoje é bem sem graça"): bala, estilhaço, raio, virote, flecha, arpão e granada com modelo próprio.
**Aprovado pelo Luis em 30/12** ("fazem bastante sentido"):
- Arco Longo com dano base 12 (era 14) e Asa e Osso com 9 (era 11), porque o tiro no ponto e na cabeça somam por cima.
- Segurar a corda cheia gasta stamina nos arcos do mod, menos no de Roldanas.
- Arma de fogo longa ocupa as duas mãos e desliga artefato, catalisador e escudo. Pistola e revólver, não.

**Revólver:** agachado + atacar descarrega o tambor; agachado + usar segue sendo a Cinza, e o escudo continua erguendo.

## 0.16.13: técnicas das armas à distância (aprovado pelo Luis em 30/12)
"As armas estão aprovadas, ficaram bem legais!! A única coisa que acho que tá faltando são técnicas especiais para os arcos e armas". Lista aprovada: "Gostei
da lista! Pode seguir com a sua sugestão". Uma técnica própria por arma, agachar + usar, sem tirar a vaga da Cinza.

| Arma | Técnica |
|---|---|
| Arco Curto | salto para trás soltando três flechas no ar |
| Arco Longo | flecha muito carregada que prega o inimigo na parede atrás dele |
| Arco de Roldanas | a flecha ricocheteia entre até quatro inimigos |
| Besta de Manivela | crava a besta no chão, e ela atira sozinha por alguns segundos |
| Mosquete | baioneta: investida que termina com um tiro à queima-roupa |
| Bacamarte | tiro no chão que lança você para o alto e derruba quem está em volta |
| Pistola | tiro rápido que interrompe o golpe; em chefe, só tira postura |
| Revólver | marca até seis alvos e acerta todos em sequência |
| Rifle de Bobina | prende uma bobina no alvo; os próximos tiros soltam raios em volta |
| Repetidor a Vapor | superaquece: atira cada vez mais rápido e termina num jato de vapor |
| Arpão a Vapor | gira o cabo e arrasta vários inimigos; não arrasta chefe |
| Morteiro de Mão | três granadas em sequência, cada uma mais longe |

**Como se ganha:** nas armas de chefe e exploração, já vem pronta. Nas simples, de receita, a técnica se aprende no mundo, nunca comprada.
Primeira pessoa primeiro; efeito preso à arma (ver a Goela, 0.16.12); chefe não é arrastado, pregado nem interrompido.

## 0.16.10: famílias de inimigos (escolhas do Luis em 30/12)
Desenhos em `docs/concept/familias/escolhido_*.png`. Primeiro os cinco que completam os bandos, depois a neve, por fim a costa.
| Bando | Papel novo | Opção |
|---|---|---|
| Desbotados | protege: manto funerário aberto como muro | 2 |
| Sem-Volta | atira: abutre de bico de osso que cospe | 3 |
| Quebra-Juras | protege: pétalas murchas que fecham e abrem | 3 |
| Carcereiros | atira: besta pesada que lança grilhões | 1 |
| Ocos | atira: catapulta nas costas com brasa em arco | 2 |

**Neve** (aprovada): andarilho, lanterneiro, carregador da porta e líder do sino. **Costa** (aprovada, pele pálida e azulada, mais coral e
cracas, para não lembrar o Afogado do jogo): marujo, arpoador, casco e capitão.

**Corrigido junto:** os sete inimigos voadores levavam dano de queda ao pousar, e o golpe do jogador dado logo depois era ignorado pelo jogo.

**Pose parada somada ao golpe (medido em 30/12).** O jogo soma o idle por baixo do clipe de ação; clipe com a pose inteira dobra o ângulo. Corrigido no
Desbotado do Manto e no Carcereiro Besteiro e, na 0.16.12, no Desbotado Lanceiro (lança e estandarte), Oco Rastejante (cabos), Carcereiro
Diretor (antebraço direito e alabarda) e Carcereiro do Escudo (braço esquerdo). Outros oito ainda aparecem no medidor, com até 17 graus.
Medidor: `addon/scripts/mede_dobra.py <RP>`.

**Distância máxima do raio de bloco (medido no servidor em 30/12, `simsondamira`).** O `maxDistance` de `getBlockFromRay` conta blocos atravessados, não distância
reta: na diagonal ele para antes e responde "livre" com pedra na frente. Na 0.16.11 a mira travada e as flechas passam a usar `tapado()` de
`combat/lockon.ts`, que confere a distância. Na 0.16.12, todo raio de direção livre passa por `raioBloco()`
de `core/raio.ts` (bateria `fendas:simraios`); não chamar `getBlockFromRay` direto com direção oblíqua. Raios retos para cima ou para baixo estão certos.

**Vida dos chefes, 0.16.12 (Luis, 30/12: só a vida; dano, avisos e postura ficam).** Capitão 170 → 340, Clériga 170 → 280, Guardião de Gelo 210 → 360,
Devorador 200 → 360, Rei Sitiado 460 → 750, Três Irmãs 120/80/130 → 170/110/180. Ator, Reitor e Experimento não mudam. "o restante dos bosses eu sinto que os
danos estão bons, especialmente porque os níveis estão liberados agora". Não voltar a propor menos dano no Rei, avisos mais longos nem teto nos anéis.

## 0.16.15: revisão geral (31/12)
**Dano em time (`core/util.ts`).** O jogo descarta golpe a menos de meio segundo do anterior **no mesmo alvo**, venha de quem vier: jogadores apagavam
os golpes uns dos outros. A porta em `dealDamage` guarda a janela por jogador e, quando outro dono está na janela, aplica o golpe com `selfDestruct`
(entra inteiro, com autor). Sozinho nada muda; em jogador (PvP) também não. Quem lê a causa usa `causaDe(ev)`. Servidor, `fendas:simtime`:

| Arma | 2 antes | 2 agora | 3 antes | 3 agora |
|---|---|---|---|---|
| Espada, mesmo compasso | 1,01x | 2,01x | 1,12x | 3,01x |
| Espada, ritmo solto | 1,19x | 2,12x | 1,49x | 2,80x |
| Espadona, mesmo compasso | 1,03x | 1,99x | 1,15x | 2,99x |
| Espadona, ritmo solto | 1,10x | 2,00x | 1,84x | 2,92x |

Ainda dividem a janela com o dono: lobo familiar, ácido dos preparos, lodo do Sapo, pinos da boneca, elo do Bardo, sulco da foice, Chuva da Nuvem e
reações elementais. Flecha comum, fogo e veneno do jogo ficam fora da porta.

**Chefes em grupo:** vida +85% por pessoa (fica); postura +60% → +100%, com a recuperação junto (4/8/12/20 por segundo com 1/2/3/5).
**Verme das Dunas da sala:** vida 202 → 370, barra de postura 70 → 680, elite e mini-chefe (não é executado, puxado, pregado nem congelado inteiro).
O do deserto não muda.
**Prêmios:** sobra de saque em lugar não carregado espera na fila (`noChaoOuGuarda`), sem interromper o prêmio dos companheiros.
**Salões já construídos** não mudam com o conserto das arenas; só os que ainda vão nascer.
