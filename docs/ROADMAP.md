# FENDAS — Roadmap

> Documento vivo (atualizado em 22/12/2026). Cada versão tem um **tema**, o que entra e o que fica de fora.
> Regras que valem para tudo: só APIs estáveis no mundo real; nada que apague o mundo; conteúdo testado no
> servidor de teste (`fendas-teste`, porta 19142) antes de ir para o mundo real.

## Polimento da magia (pedido do Luis em 28/12, antes da Alquimia)

Retorno do teste da 0.15.47. Um ponto por versão; a ordem pode mudar com as respostas dele.

1. **Defeitos:** véu e bolha ficam para trás quando o jogador anda; Grimório parado no ar; Guardião da Tormenta não ataca;
   Pranteadora sem animação de ataque e sem feitiço visível; casas de bruxa e coven não encontram terreno.
2. **Chefes e inimigos que usam magia:** efeitos quadro a quadro como os do jogador (guardiões, magos do mundo, Reitor,
   Irmãs, Experimento, Devorador, Zéfira, Clériga). Guardiões e Reitor mais difíceis: o Reitor caiu para um Feiticeiro
   nível 5, sem atributos, sem acertar nenhum golpe.
3. **Lugares de poder:** vencer o guardião ativa o lugar, que solta um feixe de luz para o céu; quem venceu leva o bônus
   no mundo todo até o próximo guardião aparecer. No de sombra, maldições e necromancia também contam (decidido).
4. **Começo e maestria:** classes mágicas com menos mana e menos stamina; as outras sem mana. Recarga maior no nível 1 e
   na maestria 1; a maestria máxima precisa fazer diferença. Varinha e cajado bem mais distantes entre si.
   Conferir a escala de dano do nível 1 ao 20, também contra as outras classes.
5. **Papéis:** Mago, golpes de mana, orbes e área; Bruxa, maldições, controle de grupo e dano por segundo; Feiticeiro,
   elemental e dano explosivo em um alvo; Druida e Bardo, suporte, vida, reforço dos aliados e enfraquecimento dos inimigos.
6. **Magias de ataque direto:** refazer as fracas, sobretudo as elementais. Referências dele: Raio Saltador, Fogo-fátuo,
   maldições e Realidade.
7. **Mais artefatos criativos** e **traje clássico de mago**, com chapéu pontudo azul ou roxo.

**Decidido pelo Luis em 28/12:**
- Mana inicial em três faixas: classes mágicas (menos que hoje), Paladino com pouca, e as outras com menos ainda, mas
  nunca zero. Mente continua aumentando a mana de todas. Substitui o "sem mana" do ponto 4.
- O bônus do lugar de poder vale para todos que lutaram contra o guardião, não só para quem deu o último golpe.

**Ordem proposta:** 0.15.48 defeitos e feitiços dos guardiões; 0.15.49 chefes que usam magia, Reitor primeiro; 0.15.50
lugares de poder e bússola; 0.15.51 mana, stamina, recarga, maestria, varinha e cajado; 0.15.52 papéis das classes e
magias elementais; 0.15.53 artefatos e traje de mago.

**Portal do Arquipélago (decidido em 28/12, abre a 0.16):** o Arquipélago passa a ser acessado mais à frente, por um portal
montado pelos jogadores. A chave se faz com pedaços de três chefes do Overworld, à escolha do grupo. Aceso, vale para o
grupo todo. Moldura com pedra luminosa e um bloco próprio; o Fragmento de Fenda acende o portal em vez de ser passagem.
Antes disso, os serviços do Santuário (ferreiro, encantador, mercador, troca de povo) precisam existir no Overworld.

**Nível (aprovado pelo Luis em 28/12, entra na 0.15.51):** sem limite de nível; cada atributo vai até 99. Ele não quer teto baixo, nem
99 de nível, por causa do fim de jogo. XP cai quando o inimigo está muito abaixo do jogador; repetir o mesmo lugar rende
cada vez menos; ninguém ganha XP parado. Zéfira libera conteúdo, não níveis; o 5º poder passa a exigir a vitória sobre ela.
A curva dos atributos depois de 40 precisa render mais, senão os níveis altos não servem para nada.
XP só para quem participou da luta (hoje quem está a 32 blocos leva 70% parado); gerador rende pouco; chefe repetido rende
menos; quem está bem abaixo do grupo ganha XP extra até se aproximar.

**Pós-Zéfira:** o que existe até ela é o começo do mod, quase um tutorial (palavras do Luis). Vencê-la muda o mundo:
inimigos novos por região, materiais e forja. Pede bem mais variedade de inimigos, cada um com nível de referência.

**Famílias de inimigos (aprovado em 28/12):** uma mesma origem e história com três ou quatro papéis: o que avança, o que
atira, o que protege e o líder. Antes da Zéfira, cada inimigo ensina uma ideia (esquivar, quebrar postura, interromper
magia, usar o elemento certo); depois dela, os grupos combinam e cobram essas ideias. Criaturas novas ocupam lugares já
conhecidos, em vez de só dar mais vida às antigas, e o mais perigoso fica em regiões marcadas, para quem entrar depois
ter onde começar. Desenhos para o Luis escolher perto da 0.16.

**Retorno da 0.15.48 (Luis, 28/12):** véu, bolha, efeitos dos guardiões e busca das casas aprovados. Na 0.15.49: vida real
no indicador da mira (mostrava 32 num guardião de 132), folha do Grimório que não vira, requisitos da lição fora da tela,
barreiras que ainda arrastam, Reitor e Três Irmãs com feitiços quadro a quadro e mais perseguição. Os outros chefes que
usam magia (Clériga, Experimento, Devorador, Zéfira) vêm em seguida.

**Vida e força dos chefes (Luis, 28/12):** sem limite de nível, cada chefe ganha um nível recomendado e números pensados
para ele, medidos com ferro e com diamante completos. Vai num ajuste geral, na 0.15.51 com a mudança dos níveis ou no
Combat Update 3, depois de decidir o que acontece com esses chefes no pós-Zéfira.

**Familiar novo (decidido em 28/12):** um pássaro no ombro, no estilo do que a bruxa da casa torta carrega. Vem de uma
missão dela, nunca da loja. Fica pousado no jogador e voa para bicar ou distrair o inimigo. Entra na 0.15.53, com os
artefatos; precisa de desenho para o Luis escolher.

**Desenhos escolhidos para a 0.15.53 (Luis, 28/12; folhas em `docs/concept/v1553`, opções da esquerda para a direita):**
Tempo 1 (ampulheta), Maldição 1 (boneco), Música 1 (caixinha), Vida 3 (flor na gaiola), Destino 1 (cartas), Almas 1 e 3
(lanterna e máscara, dois artefatos). Destino 2 (dados) e 3 (moeda) ficam guardados para artefatos futuros. Traje de mago:
os TRÊS, masculino e feminino. Pássaro 2 (azul-escuro, chapéu e chave).

**Presságio (aprovado pelo Luis em 28/12, entra na 0.15.51):** oitavo atributo e único novo. Força e duração de maldições,
venenos e outros efeitos ao longo do tempo; familiares e invocações; artefatos de sorte; um pouco mais de chance de item
raro. Tecnologia não ganha atributo próprio.

**Autarca (aprovado pelo Luis em 28/12):** origem de magia e tecnologia, inspirada na imponência do Dr. Destino, com nome,
visual e história próprios. Soberano de armadura e capa que conjura pelas manoplas. Intelecto e Força. Poderes-base: Manopla
(raio que cresce enquanto segura), Decreto (gravidade põe de joelhos; chefe só perde postura), Efígie (réplica recebe o golpe
forte e explode), Usurpar (copia o último feitiço que o acertou), Soberania (levita com as duas manoplas). Preço: a magia
aquece o núcleo; quente bate mais forte, passando do limite fica lento e exposto. Os poderes também se conquistam numa
fortaleza com chefe próprio. Os poderes-base podem crescer.

**Desenhos do Autarca escolhidos (Luis, 28/12; folhas em `docs/concept/autarca`, da esquerda para a direita):** trajes e
manoplas 1 (Trono) e 2 (Observatório), os dois. O 3 (Fornalha) vira o chefe da fortaleza: um rival que levou o núcleo longe
demais. A Efígie acompanha o traje usado e precisa ser quase idêntica a ele, com juntas à mostra e olhos vazios (no desenho
saiu com elmo de cavaleiro). Sugestão ainda sem resposta: juntar ao Trono o capuz da versão feminina.

**Trajes do Autarca (decidido em 28/12):** nenhuma origem começa com armadura, e o Autarca também não (Luis). Observatório se
conquista vencendo a Fornalha. Entre os dois muda só o visual: núcleo, manoplas, raio e Efígie acompanham o traje. Progressão
aprovada pelo Luis em 28/12: ele começa só com uma manopla gasta, no nível do primeiro catalisador das outras origens; o Trono se conquista
antes da Fornalha, por missão e forja; o calor do núcleo fica na manopla, para a origem funcionar sem a armadura. **Tecnologia (Luis, 28/12):** não precisa nem deve ser um Create; o escopo
se define com ele ao abrir o update.

**Cor da magia (Luis viu a amostra e aprovou em 28/12; fica para depois da 0.15):** quem usa magia escolhe a cor dominante das magias de mana pura (orbes e
afins). Fogo, gelo, raio, vida, maldição e outras com cor própria não mudam, porque a cor avisa o que vem. Caminho provável:
paletas prontas trocadas no gerador, com a textura escolhida por propriedade do efeito. Primeiro uma amostra de uma magia em
seis cores, junto da 0.15.52, para ele julgar o visual e nós o peso do pacote.

**Zéfira (Luis, 28/12):** fica fora da revisão de feitiços da 0.15.50, porque vai ser toda refeita no Arquipélago Vivo.

**Wiki no fim da 0.15 (Luis, 28/12):** depois da 0.15.54, atualizar a wiki inteira e criar páginas das últimas versões, como a
que existe para o Mundo Vivo: 0.12 Narrativa, 0.13 Combate e chefes, 0.14 Personagem e 0.15 Magia. Antes, consertar
`site/wiki_jogo.py`. Sem segredos, pistas, falas nem as habilidades SURPRESA; revisar cada página até o fim antes de publicar.

**Ordem nova (Luis, 28/12): a base do mod fica pronta antes dos reinos.** Combate à distância e Tecnologia vêm ANTES do
Arquipélago. Proposta de números: a 0.15 termina com a Alquimia, na 0.15.54; 0.16 Combat update 3 (escudos, armas à distância, gancho, ajuste
geral de chefes e origens); 0.17 Tecnologia, com o Autarca; 0.18 Arquipélago Vivo; 0.19 Segundo Reino; 0.20 Mundo que reage.
Os títulos e as menções antigas abaixo ainda usam a numeração anterior (Arquipélago 0.16, Segundo Reino 0.17, Mundo que
reage 0.18): vale esta ordem.

**Andamento (28/12, 04h):** o Luis deixou o PC ligado para seguir a fila da 0.15 sem ele. Uma versão por vez no servidor de
teste, só com testes aprovados e servidor vazio. O que depende de escolha dele (desenhos do pássaro, do traje de mago e
dos artefatos) espera a volta.

**Chefes do Arquipélago (Luis, 30/12):** o santo de três rostos e o campeão do elmo de prata, propostos para a 0.16.11, viram chefes
espalhados pelo Arquipélago Vivo. Desenhos em `docs/concept/chefe_rostos/`.

**Armas a vapor sem lugar (Luis, 01/01/2027):** Arco de Roldanas, Arpão a Vapor e Morteiro de Mão entram na versão da Tecnologia,
construídos com os itens novos que ela trouxer. Até lá seguem guardados, só por comando.

**0.16.18 (Luis, 01/01/2027):** raio das magias contínuas mais cheio em 1ª pessoa, braço mais alto em 3ª e efeitos próprios para as doze
técnicas de arcos e armas de fogo.

**0.16.19 (aprovada pelo Luis em 01/01/2027):** Foice do Sineiro, Portão do Carcereiro e Escudo da Meia-Lua ganham lugar no mundo.
Onde e como fica em segredo, para descobrir jogando.

**Portal (Luis, 29/12):** sai da 0.16 e vai junto do Arquipélago Vivo. Vale sobre o que está escrito acima.

**Povos refeitos (pedido do Luis, 29/12; 0.17 confirmada por ele, logo depois do Combate e antes da Tecnologia; as versões seguintes andam um número):** rever outros
povos além dos Ventanos, "especialmente nas habilidades, talvez parte nos modelos", porque o grupo joga sempre com os corpos do
Fendas. "o Feérico ficou meio sem graça", "eram só humanos com asa"; Ventano, "humanos com roupas diferentes". Mudapele e
Forjado "estão muito legais": são a régua, porque os poderes deles mudam o corpo (cinco formas no Mudapele, quatro no Forjado).
Feérico, Ventano, Shadar-kai e Herdeiro não têm nenhum poder que mude o corpo. O corpo novo do Ventano já foi escolhido
("Feitos de vento"). NPC e jogador do mesmo povo mudam juntos.
**Feérico (Luis, 29/12):** escolheu a opção do MEIO de `docs/concept/povos17/feerico_opcoes_1.jpg` e `feerico_costas_1.jpg`,
"Mariposa da noite": pele aveludada verde-prata, antenas de pluma, olhos enormes, gola de pelo, asas em manto com uma lua em cada.
A opção da ESQUERDA (povo de pétalas) "tb n é ruim, mas acho que seria outra raça": guardar como ideia de povo novo.
A resolver: deixa de ter penteado (compensar com antenas, cores e desenhos de asa); asa em manto contra capa de armadura; roupa e
armadura sobre a gola; tamanho de 0,88 a 0,96 mantido. Próximo passo, na 0.17: folha de todos os lados e os cinco poderes no corpo.

**Ideias do vídeo da foice de Voxelia (Luis, 28/12: aprovadas para a 0.16; número de dano desligado por padrão).** Só a ideia de movimento, sem
copiar arte (youtube.com/watch?v=utixoj1oMmc): alvo pisca em branco por um instante no impacto; no golpe final e na técnica, rastro
largo em degraus, do branco à cor da arma, que fica no ar e se desfaz (golpe comum segue com a linha fina que o Luis escolheu);
número de dano saltando do alvo, opcional; arma lançada que fica girando no alvo e volta, com o jogador livre para se mexer;
foice como tipo próprio (hoje só existe a Ceifadora do Inverno, entre as alabardas).

**Segundo vídeo do mesmo jogo (Voxelia é um jogo próprio, não um mod; youtube.com/watch?v=WbyhQS00frs; as quatro
aprovadas pelo Luis em 28/12 para a 0.16; começar pelo clarão branco, o corte no cenário e o vulto):** golpe forte que bate no chão ou na parede deixa um corte que some em poucos segundos (só efeito, nunca
muda bloco); alvo que cede no impacto (entorta e volta), mais nos grandes e no golpe final; esquiva que deixa um vulto pixelado na
cor do povo ou da classe; chefe que muda o rosto ao trocar de fase.

**Frascos em 3D (pedido do Luis, 28/12, depois de aprovar os artefatos em jogo):** os 18 frascos (5 poções, 12 preparos e a Borra)
são só ícone hoje. Modelo de caixas na mão, no arremesso e com gesto de beber, pincelar e lançar, mantendo a silhueta por família.
Estilo aprovado: mistura (desenhos em `docs/concept/v1555`). Boticário nas 5 poções, nos 3 óleos e nos 3 frascos de arremesso;
celestial nos 2 elixires; bruxaria nos 4 frascos de bruxa e na Borra. Sai na 0.15.55.

**Trailer e devlog (pedido do Luis, 28/12):** cenas gravadas no jogo, com câmera de cinema e sem HUD. As gravações de 27 e 28/12
são de teste (1ª pessoa, HUD, moldura da área de trabalho, sem som) e quase não servem.
Decidido: trailer de 60 a 90 s e devlog de 3 a 5 min, em português com legenda em inglês, horizontal e vertical; o devlog
é só texto e música, sem narração. Sem segredos da história nem surpresas.

**Ideias a encaixar:** bússola mínima na tela (norte, sul, leste, oeste); gancho de escalada para as classes corpo a
corpo; atualização de combate à distância junto dos escudos.

## Onde estamos

| Versão | Tema | Status |
|---|---|---|
| 0.1–0.4 | Base: classes, raças, Arquipélago, Zéfira, expedições, ofícios, HUD Souls | ✅ no ar |
| 0.5 | Combate: animações de golpe, combos, esquiva/dash, trava de alvo | ✅ no ar |
| 0.6 | Visual do combate: rastros na lâmina, auras de encantamento, reações dos inimigos, ritual das magias | ✅ no ar |
| 0.7 | Luz dinâmica, brilho dos mobs | ✅ no ar |
| 0.8 | Sem classes: origem, Memória, escolas, catalisadores, escalonamento E–S | ✅ no ar |
| 0.9 | 12 habilidades novas, Cinzas de Guerra, 4 armas e 4 catalisadores, pixel art dos itens | ✅ no ar |
| 0.9.1–0.9.3 | Habilidades acertam animais; NPCs no Santuário; **peças de raça no modelo (só teste)** | 🧪 teste |
| 0.11 | **O Mundo Vivo**: vilas, estruturas, dungeons, dissidentes, inimigos refeitos, nômades, missões e interfaces próprias | ✅ concluída (0.11.41), no servidor de teste |

---

## 0.9.x — fechamento do combate (curto)
- [ ] Validar a opção B das raças no servidor de teste. Se funcionar sem conflito → mundo real (atenção: substitui o
      modelo do jogador; conflita com o Actions & Stuff no Realms — decidir qual fica).
- [ ] Espada no ombro (calibração A–F do `/fendas:animteste`) e posturas de repouso.
- [ ] Investigar o dash que não anda no jogador simulado (teste automático).
- [ ] Balancear custos/dano das 21 habilidades jogando em grupo.

## 0.10 — "Polimento do Arquipélago" (Reino I)
**Objetivo:** deixar o primeiro Reino redondo antes de abrir o mundo. Feedback do grupo (21/12).
1. **Progressão clara:** trilha de missões principal do Reino ("Ato I") no Diário, com marcador do próximo passo,
   placas/NPC guia no Santuário e mensagens de onde conseguir cada item (Penas, Selos do Vento, Cristais).
2. **Teleportadores por interação:** pisar não teleporta mais. Ativa ao **agachar sobre ele** ou tocar no pedestal,
   com 1 s de canalização (cancelado ao tomar dano) e efeito visual de carga.
3. **Ilhas maiores e com personalidade** (equipe: arquiteto de estruturas):
   - Cada ilha com tema, relevo, ruínas, segredos, baús escondidos e pontos de vista.
   - Ex.: Ninho dos Gaivotos (penhascos e ninhos), Colmeias (cristais e cavernas), Mina Celeste (túneis),
     Ruínas do Guardião (templo), Jardim Flutuante (pontes entre ilhotas).
   - Spawn de mobs com teto por ilha e por jogador, longe do ponto de chegada, em ondas com pausa.
4. **Zéfira com rosto e mais presença** (equipe: modelador + pixel artist): rosto, expressões por fase,
   cabelo/asas animados, entrada cinematográfica e falas.
5. **NPCs do Santuário com modelo e skin de verdade** (Mercador, Oráculo e futuros mestres), com animações de idle e
   de "atendimento".
6. Corrigir `/fendas:raca` no servidor de teste (faltava o op lá — corrigido).

## 0.11 — "O Mundo Vivo" (world building)
**Objetivo:** sair do Overworld deixa de ser a única aventura; o próprio Overworld ganha povos, lugares e perigos.

1. **Vilarejos das 6 raças** (estruturas geradas por script perto de onde os jogadores exploram, uma vez por região):
   - Herdeiros: aldeia de pedra e madeira com forja e moinho.
   - Shadar: torres escuras, lanternas de alma, mercado noturno.
   - Mudapele: acampamento na floresta, totens, curtume.
   - Feéricos: clareira com cogumelos gigantes e luzes flutuantes.
   - Ventanos: postos em penhascos e montanhas, pontes e cata-ventos.
   - Forjados: oficina de cobre com engrenagens e fornalhas.
   - Cada um com 3–6 NPCs da raça: mercador (as lojas de raça, que já existem no código, finalmente ligadas),
     mestre de habilidades (pergaminhos da escola favorita da raça), quem dá missões e moradores.
2. **Side-quests por vilarejo:** cadeias curtas de 3–5 missões com história (resgatar, escoltar, caçar um Nomeado,
   recuperar relíquia numa dungeon), recompensas de reputação → descontos e itens exclusivos da raça.
3. **Dungeons procedurais no Overworld:** entradas espalhadas pelo mundo (ruínas, criptas, minas), montadas com o mesmo
   gerador das Expedições, mas com tema do bioma (cripta de neve, templo da selva, mina de deserto), chefe no fim.
4. **NPCs e inimigos modelados:** substituir os modelos atuais por arte final (com o pixel artist e um modelador):
   - Os 6 NPCs de raça com variações (roupas por profissão).
   - Inimigos novos do Overworld: bandidos, cultistas, bestas por bioma, mini-chefes das dungeons.
   - Animações próprias (andar, atacar, telegrafar golpes, morrer).
5. **Visual do Overworld:** partículas de ambiente por bioma (vagalumes à noite nas planícies, folhas caindo nas
   florestas, poeira no deserto, neve fina na tundra, esporos nos pântanos), luz dinâmica nos vilarejos, fumaça das
   chaminés, brilho nos santuários.
6. **Reinos, castelos e fortes** (estruturas grandes e raras): castelo em ruínas com chefe, forte de bandidos,
   torre de mago abandonada (feitiços raros).

**Status (21/12, branch `v0.11`):** feito e testado no servidor de teste — 6 vilarejos (Vau de Pedra, Clareira do Orvalho
Eterno, Enclave das Torres Baixas, Acampamento da Pele-Mãe, Postos do Alto Vento, Oficina de Cobre Viva), 36 NPCs (6 raças × 6
papéis), 12 inimigos com golpes telegrafados, acampamentos de bandidos, 4 dungeons por bioma, castelo/forte/torre do mago,
26 cadeias de missões com diálogo, reputação em 5 tiers, partículas de vila e de bioma. Falta: revisão visual do grupo no cliente.

**Bestiário do Arquipélago (pedido do grupo, 21/12):** cada Reino tem mobs próprios com a estética dele. O Arquipélago
troca os mobs vanilla com textura (Gaivoto=phantom, Sentinela=husk, Andarilho=vindicator, Arqueiro Partido=stray,
Enxame=cave_spider) por criaturas próprias do concept artist, modeladas com o padrão Zéfira, IA telegrafada do enemies.ts e um
elenco por ilha (Ninho, Mina, Colmeias). O Brisante é a referência de estética. Mesma regra para todo Reino futuro.

**NPCs (grupo, 21/12):** os modelos têm que ficar parecidos com os concepts da wiki (`ref_raw/<raça>_lineup_1.webp`, 6 figuras
por raça). Depois de aprovados, regenerar na wiki os renders de TODOS os personagens (NPCs, raças, mobs e chefes).

**Mobs v3 (grupo, 21/12):** liberado refazer qualquer mob pelo processo dos NPCs v3 (concept como alvo, corpo novo, 3 a 4 modelos
por equipe, revisão do diretor de arte). Ordem: depois dos NPCs, `verme_dunas` e `espectro_vento`; em seguida o diretor de arte
avalia os demais contra os concepts e monta a fila. Nomes e durações das animações não mudam.

**Decisões do grupo (21/12):** a 0.11 sai inteira de uma vez (sem fatias), com calma; vilarejos raros
(~1 a cada 1500 blocos, cada um é uma descoberta); ordem de construção: Herdeiros e Feéricos primeiro.

**Fora da 0.11:** segundo Reino (fica para 0.17), sistema de facções em guerra.

## Povos errantes e raças novas (pedido do grupo, 21/12)
**Decidido com o Luis (21/12):**
- Nômades prontos na 0.11.30 (12 histórias, resgates, até 3 encontros por pessoa). **0.11 concluída em 22/12/2026, na 0.11.41.** Telas de povo e origem revisadas (0.11.40) e conversas das vilas (0.11.41) ainda sem teste no jogo: o login da Microsoft estava fora do ar. Ajustes saem como correções 0.11.x.
- Raças novas ganham uma versão própria **antes do Arquipélago Vivo** (renumerar as versões seguintes ao fechar a 0.11).
- Primeiras três: **Círios, Uníssonos e Miríades**, jogáveis desde o início.
- **Lunares** são a próxima candidata: o Luis quer uma raça aquática.

**Nômades:** viajantes das raças andando pelo Overworld, sozinhos ou em caravana de 2 a 4, com nome, profissão, motivo da
viagem e missão montados por sorteio de peças (quem é × o que perdeu × onde está × reviravolta). Alvos sempre criados pela
própria missão. Reencontro: o nômade lembra do jogador e a história continua. Raros, longe de vilas, com teto por jogador.

**Dissidentes hostis (um grupo por raça, nunca "a raça má"):** Herdeiros já têm os bandidos; Desbotados (Shadar que perderam
o Véu); Sem-Volta (Mudapeles presos na forma de fera); Quebra-Juras (Feéricos que vivem de promessas rompidas); Carcereiros
(Ventanos que querem Zéfira acorrentada); Ocos (Forjados de núcleo apagado cumprindo ordens antigas). Concept próprio antes
de modelar; 2 tipos por grupo; golpes telegrafados; atacam nômades (evento de resgate).

**Raças novas (candidatas; conceito → concept art → aprovação → NPCs, vila e traços):**
- **Círios:** gente de cera com uma chama na cabeça. A chama é a vida: ferido, derrete e encurta. Ilumina em volta; chuva enfraquece.
- **Uníssonos:** um fungo com uma só mente em muitos corpos. O que se conta a um, todos sabem, em qualquer vila ou estrada.
- **Miríades:** milhares de mariposas vestindo manto e máscara. Desfazem-se em nuvem para atravessar inimigos.
- **Avessos:** para eles o teto é o chão. Vila pendurada de cabeça para baixo em cavernas.
- **Inacabados:** desenhados por um deus que parou no meio; partes do corpo são só contorno. Copiam o último golpe que viram.
- **Lunares:** corpo de água de maré; força e humor mudam com a fase da lua do jogo.

**Modelo do jogador por raça (pedido do grupo, 21/12; entra na versão das raças novas):** refazer as peças de raça no nível
dos NPCs v3 (hoje são poucos cubos em `gen_race_parts.py`, sobre a skin). Proposta: o jogador escolhe entre "Traços"
(a própria skin + orelhas, chifres, asas, pelos, placas) e "Corpo completo" (modelo inteiro da raça, esconde a skin).
Base pronta: geometria com os ossos do humanoide, visível por `fendas:race`. A provar num piloto (Mudapele): armaduras por cima
sem atravessar, todas as animações de combate, primeira pessoa, itens na mão e Switch 2. Conflita com o Actions & Stuff.

## 0.12 — Narrativa (concluída em 2026-12-22, `v0.12.13`)

A primeira história fica para jogar com o grupo; os testes que pedem mais pessoas estão em `docs/TESTES_PENDENTES.md`.
Diário em constelação, pistas no mundo, sonhos, votação do grupo e uma primeira história completa. Detalhes em "Interfaces e narrativa".

## 0.13 — Combate e chefes, segunda passada (pedido do Luis, 2026-12-22)
**Tipos de arma (decisão do Luis):** cada tipo tem golpes e animações próprios; uma arma nova só escolhe o tipo e já herda tudo.
Algumas armas especiais terão golpes exclusivos, mais adiante. Tipos citados: espada longa, espada curta, adaga, machado,
machadinha, alabarda, lança, luvas "etc". Hoje existem seis famílias em `combat.ts`: espada, machado, maça, lança, tridente e punhos.
Tipos aprovados (Luis, 2026-12-22): espada longa, espada curta, adaga, katana, machado, machadinha, alabarda, lança, maça, tridente, luvas.
- **Katana:** tipo separado da espada longa, com golpes próprios, e escala mais com Destreza do que ela.
- Golpes por tipo: sequência leve, pesado, ataque correndo, ataque depois da esquiva e golpe carregado.
- Testar já no piloto: alcance diferente por tipo (a alabarda depende disso). Depois da espada longa: adaga e alabarda.
Ordem: piloto com a espada (animações, variações e câmera), aprovação do Luis em jogo, outros tipos, magias e habilidades,
e uma luta de chefe modelo (proposta: Rei Sitiado).
- **Efeitos por raridade da arma (ideia do Luis, 2026-12-22):** arma comum tem efeito limpo; quanto mais rara, mais efeito,
  até as lendárias, no nível das armas de Elden Ring que ele mostrou. Usar as raridades do DESIGN (Comum, Raro, Épico, Lendário).
  Hoje o visual vem só do encantamento (`weaponStyle`); as quatro armas próprias não têm efeito delas.
- **Quantidade de efeitos no acerto: em avaliação.** O Felipe achou demais; o Luis não acha, e suspeita que ele jogou em primeira
  pessoa. A 0.13.11 reduziu clarão e faíscas. Decidir depois do teste, comparando as duas câmeras.
- **Modelos novos para todas as armas (pedido do Luis, 2026-12-22):** as do Minecraft e as do mod, num estilo só. Hoje todas são
  ícones 16x16 "esticados" pelo jogo. Caminho: `attachables` no pacote de recursos, com o id da própria arma (documentado e estável;
  é como o jogo faz o tridente e o arco). Sem protótipo ainda. O cabo e o tamanho passam a ser nossos, então `lamina.py`, rastro e
  animações usam a medida real. Conferir: primeira pessoa, brilho de encantamento, Switch 2, inimigos que seguram armas e o ícone
  do inventário (muda à parte). O Luis decidiu focar só no Fendas (22/12): o Actions & Stuff deixa de ser restrição. Fluxo: concept, aprovação, modelo.
  Piloto: espada de ferro e Espada Celeste, antes da adaga e da alabarda.
- **Cajados e selos com modelo próprio (Luis, 2026-12-23):** os quatro cajados e os três selos de magia entram nos modelos novos. Ideias dele:
  cajado de **necromancia**, com feitiços novos, e cajado de **familiares**, que ajudam o grupo com bônus. Ainda por planejar com ele:
  escola e atributos, lista de feitiços, limite de invocados, papel de cada familiar e onde os cajados são encontrados.
  Espada longa aprovada em 23/12 (modelo, descanso e guarda). Próximos: machado (modelo e animações), adaga, alabarda.
- **Sistema de magia completo (Luis, 2026-12-23):** visão, viabilidade e propostas em `docs/MAGIA.md`. Fica na 0.15. Necromancia malvista
  por alguns povos e familiares conquistados no mundo: decididos.
- **Divisão aprovada (Luis, 2026-12-23):** a 0.13 é o combate físico; a 0.15 é o mágico, com as animações de magias e os modelos de
  cajados e selos. Machado aprovado em jogo. Machado Rúnico: concept R2; a R3 fica guardada para uma arma de chefe.
- **Falta para fechar a 0.13:** efeitos por raridade (piloto na 0.13.18), os outros nove tipos de arma, ataque forte segurando o botão e a
  luta modelo do Rei Sitiado.
- **Técnica própria das armas especiais (Luis, 2026-12-23):** cada arma especial (Celeste, Rúnico, Lança dos Ventos, Maça da Aurora e as
  próximas) tem uma técnica só dela, que já vem na arma. A Cinza de Guerra continua podendo ser gravada, além dela.
- **Cinzas de Guerra e técnicas de arma ficam na 0.13**, com animação própria: são combate físico. Só as magias vão para a 0.15.
- **Dano das especiais (Luis, 2026-12-23):** o Rúnico bater bem mais forte está certo, por ser raro e de fim de aventura; a Celeste deve subir.
  As quatro saíram do Mercador na 0.13.20: agora só vêm de recompensa de dungeon.
- **Técnicas próprias feitas na 0.13.20:** Queda da Estrela, Despertar da Pedra, Passo do Vendaval e Primeira Luz. Falta dar animação própria
  às Cinzas de Guerra que já existiam e modelo 3D à Lança dos Ventos e à Maça da Aurora.
- **Lança e maça (Luis, 2026-12-23):** Lança dos Ventos L2; Maça da Aurora M1 com um sol pequeno no topo. As comuns seguem a família aprovada.
- **Efeitos em entidade (0.13.21):** malhas com textura desenhada quadro a quadro (`gen_vfx.py`, `core/vfx.ts`), pedido do Luis a partir de um
  vídeo de referência. Aprovado no Passo do Vendaval (Luis, 2026-12-23) e levado às outras três técnicas na 0.13.22. Cinzas de Guerra feitas na 0.13.24. Depois, magia da 0.15. Próximo tipo de arma: katana.
- **Efeitos nos ataques normais (Luis, 2026-12-23), feito na 0.13.23:** especiais usam cortes desenhados em todos os golpes, com o espetáculo nos
  fortes; comuns, só um fio de aço nos fortes.
- **Feitos na 0.13.23:** lança e maça, comuns e especiais. Tipos que faltam: espada curta, katana, machadinha, tridente e luvas.
- **Arco (pedido do Luis, 2026-12-23):** rework com modelos 3D novos, tipos novos de arco e flecha que vai no alvo quando a mira estiver presa.
- **Mais Cinzas de Guerra (pedido do Luis, 2026-12-23):** variedade para montar o próprio estilo, mantendo as que só servem em certos tipos de arma.
  Hoje: 3 servem em qualquer arma corpo a corpo, 1 só em espada, 1 só em maça, 1 só em lança e 1 só em arco. Machado, adaga, alabarda e
  tridente não têm nenhuma exclusiva. Lista aprovada pelo Luis em 2026-12-23. Uma Cinza gravada por vez; trocar devolve a antiga:
  - Qualquer arma: Passo Fantasma (atravessa o inimigo e corta pelas costas), Grito de Guerra (fortalece o grupo), Contra-Golpe (postura que devolve o ataque).
  - Machado: Machado Giratório (arremessa e volta), Fúria do Lenhador (mais dano a cada acerto seguido).
  - Adaga: Dança das Sombras (cortes de vários lados), Marca do Carrasco (marca que explode ao ser acertada pelas costas).
  - Alabarda: Lua Cheia (varredura enorme), Salto do Dragão (sobe e crava).
  - Espada: Corte Lunar (lâmina que voa). Maça: Sino Quebrado (onda que atordoa). Lança: Mil Estocadas. Tridente: Maré Alta.
  - Arco: Flecha Estelar (carregada, atravessa tudo), Leque de Flechas, Flecha-Âncora (prende no chão). O Luis quer mais opções que as outras
    armas, com a variedade dos arqueiros de Fate, para dar uma build de Arqueiro (não é origem nova). Definir as extras no rework do arco.
  - Katana: Cinzas próprias; incluir um caminho que escala com Inteligência, para o samurai mago (referência do Luis: Moonveil, de Elden Ring).
  - Ordem: Cinzas corpo a corpo, katana com as dela, arco com as dele.
- **Armaduras (pedido do Luis, 2026-12-23):** rework das atuais e várias novas, detalhadas e bonitas (fashion souls), algumas com habilidade única.
- **Atributos e dano (dúvida do Luis, 2026-12-23):** medido, o atributo aumenta o dano, mas pouco: espada de ferro 4,3 com Força 3, 4,9 com 10,
  5,7 com 20 e 6,5 com 40. O número na descrição do item é do Minecraft e não muda. Feito na 0.13.27: cada ponto até 20 vale 60% mais nas armas
  (espada 4,4 com Força 3 e 6,65 com 20) e a janela de atributos mostra o dano antes e depois do ponto. XP na HUD e no Diário.
- **Faixas de dificuldade dos inimigos (Luis, 2026-12-23):** alguns devem ficar banais, para o jogador se sentir mais forte; outros começam quase
  impossíveis e cedem conforme ele evolui. Hoje os comuns têm de 14 a 50 de vida, os minichefes de 80 a 150, e fora das Expedições nada depende
  da região ou do nível. Regra: inimigo não acompanha o nível do jogador. Aprovado e feito na 0.13.28
  (`addon/src/realm/faixas.ts`): comum, perigoso, elite e lendário, com couraça que desconta um valor fixo de cada golpe e some com a postura
  quebrada. Elites soltos no mundo desde o começo. Toda magia, Cinza, arma e inimigo novo é medido contra as quatro faixas (`fendas:simfaixas`).
- **Forças e fraquezas (pedido do Luis, 2026-12-23), feito na 0.13.28** (`addon/src/realm/afinidades.ts`): oito tipos de dano. Fraqueza soma 40% e
  fura metade da couraça; resistência tira 35% (física, 20%). O jogador descobre acertando, e a mira presa passa a mostrar.
- **Armas à distância (pedido do Luis, 2026-12-23):** além do arco, estilos diferentes, como mosquetes que combinem com o tema, até modelos mais
  avançados, ligados aos Forjados.
- **Lutas de chefe (pedido do Luis, 2026-12-23):** efeitos grandiosos no estilo das armas; cada fase muda algo na jogabilidade; luta dinâmica, com
  investidas rápidas em alguns momentos; desafiadora e grandiosa, à moda souls. A primeira refeita (Rei Sitiado) fecha a 0.13.
- **Feito em 2026-12-23, falta o Luis testar:** forças e fraquezas (0.13.28); treze Cinzas corpo a corpo e troca que devolve a antiga (0.13.29);
  arcos curto e longo, flecha que vai no alvo preso, mosquete, bacamarte, pistola, Rifle de Bobina, Repetidor a Vapor e sete Cinzas do arco (0.13.30);
  luta modelo do Rei Sitiado (0.13.31, plano dos outros em `docs/CHEFES.md`).
- **Cinzas por arma (pedido do Luis, 2026-12-23), feito na 0.13.32:** 25 novas. Toda arma tem pelo menos cinco técnicas só dela, para equilibrar com
  a quantidade de magias da 0.15. Meta para os tipos que faltam (katana, espada curta, machadinha, luvas): nascer já com cinco, sem repetir papel.
- **Katana e arsenal (pedido do Luis, 2026-12-23), feito na 0.13.33 e 0.13.34, falta o Luis testar:** katana nos sete materiais, seis Cinzas e a
  Noctâmbula (Inteligência); nove armas marcantes, uma por tipo, cada uma com efeito e técnica próprios (`addon/src/classes/arsenal.ts`). As 14
  especiais têm lugar próprio (`LAR_ESPECIAIS` em `world/dungeons.ts`): a primeira vitória garante uma, depois 35% de chance.
- **Espadona (pedido do Luis, 2026-12-23), feita na 0.13.35, falta o Luis testar:** a que mais bate, a mais lenta e a que mais gasta stamina; só Força.
  Todo golpe comum varre a frente. Seis Cinzas (`addon/src/classes/espadona.ts`) e duas especiais: Epitáfio (Castelo em Ruínas) e Sol Morto (Mina do Deserto).
- **Decisões do Luis (2026-12-23):** especiais garantidas na primeira vitória e 35% depois: fica. A explosão final do Rei pode matar de uma vez.
  Próxima etapa: armaduras. Feixe verde-azulado no portal da Cripta de Neve: feito (`FEIXES`). Sem backup diário nem início automático do servidor de
  teste, porque o mundo é descartável. `docs/CHEFES.md` lido e aprovado inteiro (2026-12-23); falta ele testar o Rei Sitiado.
- **Armaduras, aprovado pelo Luis (2026-12-23):** 16 conjuntos, alvos em `docs/concept/armaduras/escolhidas/`. Caçador do Crepúsculo = máscara da esquerda
  no corpo do centro. Habilidade só com as quatro peças; aparência livre (veste um conjunto, mostra outro). Chefe de área entrega um material próprio
  e o ferreiro faz as peças; as armas continuam caindo direto.
- **Armaduras, feitas na 0.13.36, falta o Luis testar:** 16 conjuntos (`art/armaduras/`, `scripts/gen_armaduras.py`), dez habilidades, aparência livre
  e ferreiro (`src/realm/armaduras.ts`). O desenho fica no jogador, não no item; por isso o brilho de encantamento não aparece nelas.
- **Corpo masculino e feminino (ideia do Luis e da namorada, 2026-12-23; aprovado):** escolha na criação do personagem, só visual.
  Muda a forma do corpo e o corte das armaduras. Pedido dela: vestidos, versões femininas marcantes; a Rosa Negra é a favorita.
  Piloto antes: a skin do próprio jogador no corpo novo, inclusive skins do Criador de Personagens. Só depois de o Luis validar a 0.13.36 no jogo.
  Tom: glamour sombrio. Dez especiais primeiro, comuns depois. Escolhas dela (folhas `docs/concept/folha_armaduras_f_{1,2,3}.jpg`, alvos em
  `docs/concept/armaduras_f/escolhidas/`): Rosa Negra centro, Samurai direita, Sol Morto esquerda, Penitente centro, Inverno esquerda, Dragão direita
  (figura de costas, com a asa de osso; frente tirada do centro), Caçadora esquerda, Pistoleira centro, Colosso centro. Rainha Sitiada em duas versões:
  esquerda como padrão e direita como segunda aparência do mesmo conjunto. Cabelo: fica o da skin (Luis, 2026-12-23); só a peça da cabeça é desenhada.
  Em aberto: frente do Dragão (padrão: caveira como meia máscara, tirada do centro).
- **Cabelos 3D (ideia do Luis, 2026-12-23; aprovado):** escolha na criação do personagem, só visual, para Herdeiro, Shadar-kai,
  Feérico e Ventano. Mudapele (pelagem) e Forjado (pedra) ficam sem. Sempre há a opção "da minha skin". Desenho no jogador, como as peças de raça e as armaduras.
  O cabelo 3D cobre o topo, os lados e a nuca da skin; franja e rosto continuam livres. Elmo fechado esconde o cabelo; coroa, tiara e véu deixam à vista.
  Oito cortes: longo solto, trança no ombro, rabo de cavalo alto, coque com mechas, curto bagunçado, chanel com franja, raspado dos lados, ondulado no ombro.
  Todas as cores, inclusive as de fantasia, livres para todos os povos. Concepts aprovados pelo Luis (2026-12-23): `docs/concept/folha_cabelos.jpg`. Mais cortes e mais personalização ficam para uma atualização futura (decisão do Luis: por ora, só o básico).
  Corte e cor separados. Fluxo: concept, escolha, modelagem. Entra depois dos vestidos, na mesma tela da escolha de corpo.
- **Criador de personagem (ideia do Luis, 2026-12-23; fica na 0.14, por decisão dele):** junto com o modelo do jogador por raça. Ao escolher o povo, ajustar cor, rosto,
  cabelo, tamanho e detalhes. Proposta, a confirmar: "usar a minha skin" (com cabelo e peças do povo por cima) ou "criar no Fendas" (corpo,
  pele, olhos, rosto e roupa de baixo nossos, no lugar da skin). Rosto por opções prontas, sem controles deslizantes. Tamanho só visual, faixa
  estreita: o `scale` do cliente pode ler uma propriedade; caixa de acerto, alcance e câmera não mudam (a escala é só leitura na API estável).
  Prévia: o próprio personagem, com a câmera de frente. Troca depois no Ferreiro. Decisões do Luis (2026-12-23): manter os dois caminhos,
  com "criar no Fendas" marcado como recomendado (mais controle de design, consistência e animações); tamanho só visual; piloto com o
  Shadar-kai e, em seguida, o Herdeiro, que é basicamente humano e reaproveita o mesmo corpo e rosto.
  Corpo (retorno do Luis na 0.13.41): hoje a escolha só muda o corte dos conjuntos especiais e parece não funcionar. "como os modelos vão ser
  próprios, pode brincar bastante nessa customização": no corpo do Fendas, diferença clara e visível também sem armadura (ombros, busto,
  cintura, quadril, braços e pernas), com variações de porte. As armaduras comuns precisam de corte para cada corpo.
- **Escopo final da 0.13 (Luis, 2026-12-23):** só combate. O criador de personagem inteiro (todos os povos, corpo, rosto, tamanho) e o corte das
  armaduras comuns por corpo saem para a 0.14. Cabelos, vestidos e escolha de corpo que já existem ficam. Falta na 0.13:
  1. Armas: espada curta, machadinha, luvas e golpes só do tridente (hoje usa os da lança), cada tipo com modelos, golpes e cinco técnicas.
     Concepts aprovados pelo Luis (2026-12-23): C2, H1, T2 comuns; EC1, EH1 especiais (`docs/concept/armas2/escolhidas/`). Luvas refeitas com dedos de verdade, a pedido dele: P4 e EP4 (`docs/concept/luvas/`).
     Punho que cerra (pergunta dele, 2026-12-23): dedos em ossos próprios (três fileiras de falanges + polegar por mão), relaxados parado e
     fechados no golpe, na defesa e na corrida. Conferir na 0.13.48 se os ossos extras animam no attachable e o custo.
  2. Ataque forte segurando o botão de ataque: investigar se a API permite. A API estável só informa pular e agachar; o evento de golpe avisa o
     começo do balanço, não o botão solto. MEDIDO no cliente do Luis (24/12, 0.13.48): segurar
     manda um evento só, igual a um clique, no vazio ou em inimigo, e nada ao soltar. Ataque forte segurando NÃO é possível; fica no agachar.
  3. Chefes (`docs/CHEFES.md`): teste do Rei Sitiado pelo Luis; depois Capitão Bandido, Clériga, Guardião de Gelo e Devorador.
  5. Efeitos dos encantamentos (pedido do Luis, 2026-12-23): refazer os dez estilos de `weaponfx.ts` (hoje só partículas soltas da primeira versão)
     com as malhas desenhadas de `gen_vfx.py`. Efeito próprio na lâmina, no corte e no impacto, mais forte por nível; nas especiais, só colore o efeito delas.
  4. Retoques do Último Dragão (boca) e da Malha (trama); teste em grupo de dificuldade, desempenho e quantidade de efeitos.
- **Ordem para fechar a 0.13 (Luis, 2026-12-23, depois de vencer o Rei):** 0.13.49 com coop dos chefes, retoques de armadura (boca do Último
  Dragão e trama da Malha) e Capitão Bandido; depois Clériga, Guardião de Gelo e Devorador, uma versão para cada. O teste em grupo não acontece
  por agora (ele testa sozinho) e não segura o fechamento; fica pendente para quando os amigos puderem.
- **Medida de dificuldade (Luis, 2026-12-23):** fases 1 e 2 do Rei "no ponto"; venceu com espadona e armadura de ferro. Pediu para não facilitar
  a fase 3: quando a luta é justa, consertar controle e câmera, não o chefe.
- **Coop dos chefes (aprovado pelo Luis, 2026-12-23):** por pessoa extra, +85% de vida e +100% de postura (era +60% até a 0.16.15; a recuperação
  da postura do chefe cresce junto, e o grupo quebra no ritmo de quem luta sozinho); golpes de longe também buscam quem não
  está perto; dano igual. Sozinho não muda nada. Números a conferir em grupo.
- **Ataque forte em outro botão:** investigar depois do teste da 0.13.11 (segurar o ataque). O botão direito fica para skills e magias.
- Animações de combate do jogador melhores e mais variações de golpe por arma.
- Animação própria para cada magia e habilidade.
- Câmera melhor.
- Lutas de chefe épicas, no espírito de Elden Ring: fases, partículas e espetáculo.

## 0.14 — "Personagem" (decidido com o Luis em 2026-12-23)
Versão só do criador de personagem, entre o combate e a magia: os seis povos com corpo, rosto e tamanho próprios, e o corte das armaduras comuns
para cada corpo. Vem antes da Magia para as animações dela já nascerem no corpo novo. Detalhes no item "Criador de personagem", na 0.13.

**Habilidades de raça (pedido do Luis, 2026-12-24):** "várias habilidades e que sejam criativas", para as seis raças, com a lore de cada uma como referência.
- Exemplo dele: o Mudapele se transforma em vários seres ou muda partes do modelo 3D (um par de asas que o deixa voar enquanto dura; uma fera
  com muito mais vida e dano).
- Não vêm todas de início: uma no começo, as outras conforme o jogador sobe de nível e progride na própria raça.
- Sugestão dele: ligar essa evolução às vilas das raças.
- **Decisões do Luis (2026-12-24, madrugada):**
  1. Evolução por nível E reputação com o próprio povo; a vila dá uma provação para cada habilidade, a última é a mais difícil.
  2. TODAS as habilidades liberadas ficam disponíveis no Emblema (não disputam espaço com técnicas nem magias). Sem limite de duas.
  3. Na forma de fera larga as armas: garras e golpes próprios, sem Cinzas.
  4. Voo de uns 15 s, recarga de média para longa, LIBERADO nas arenas de chefe. É ajuda inicial: fica obsoleto quando vierem magia e
     tecnologia de voo. Consequência: todo chefe precisa de resposta a quem voa, e a névoa tem de conter por cima.
  5. Trocar de raça = começar do início, para a escolha ter peso. A confirmar: zera habilidades e provações da raça; nível do personagem e
     reputação com os povos ficam.
  6. Quem usa a própria skin também se transforma.
- Esboço apresentado a ele (cinco por raça, uma no início): Mudapele fera, asas, forma pequena, couraça com chifres, pele-mãe; Shadar-kai Passo
  do Véu, virar sombra, duplo, costurar a sombra do inimigo; Feérico encanto, trocar de lugar, promessa que protege aliado, cogumelos de
  passagem; Ventano Lufada, planar, muralha contra flechas, prender no ar; Forjado sobrecarga, braço canhão ou martelo, fortaleza imóvel,
  remontar ao cair; Herdeiro Segundo Fôlego, armadilhas, estandarte, repetir golpe visto.
- Autorizado a fechar a 0.13 e seguir direto para a 0.14; dúvidas anotadas durante a produção e entregues no fim com a lista de testes.

## 0.15 — "Magia" (decidido com o Luis em 2026-12-23)
Versão só de magia, depois do combate e antes do Arquipélago, que já nasce pensado para pontes e voo. Plano em `docs/MAGIA.md`.
- **Poções de cura (ideia do Luis, 2026-12-23):** receita mais simples que a do Minecraft; cura em porcentagem da vida, para valer com Vigor alto.
- **Sistema de encantamentos (decidido com o Luis em 2026-12-23):** a mesa do Minecraft continua para os níveis baixos; os altos vêm de um
  Encantador, com material de chefe e requisito de Inteligência, e quem tem Inteligência pode encantar para o grupo. Os efeitos saem antes, na 0.13.
- **Armaduras mágicas (pedido do Luis, 2026-12-25):** conjuntos para magos, feiticeiros, bruxas e druidas, como a 0.13 teve os de corpo a
  corpo e de distância. Concepts primeiro; habilidades ligadas à conjuração. Detalhes em `docs/MAGIA.md`.
- **Ainda por fazer na 0.15:** artefatos flutuantes (fogo, gelo, raio, sombra), varinhas, vassouras, maestria de feitiços e estas armaduras.
- **Magia no mundo (ideia do Luis, 2026-12-25):** academia de magia, casas de bruxas, covens e centros alquímicos; NPCs mágicos pacíficos e
  hostis; chefes novos em algumas dessas estruturas. Detalhes em `docs/MAGIA.md`.

## Alquimia (subversão da 0.15, logo depois da 0.15.53; decidido com o Luis em 28/12)
Decidida com o Luis em 2026-12-25: caldeirão, receitas descobertas, elixires, óleos, frascos e poções de bruxa. Detalhes em `docs/MAGIA.md`.

## Fila da 0.15: um ponto por subversão (pedido do Luis em 2026-12-25)
| Versão | Ponto |
|---|---|
| 0.15.6 | Jatos presos ao corpo, avisos longos em linhas, maestria, parry de mago e magias combinadas |
| 0.15.7 | Sete armaduras de mago, com 20 visuais |
| 0.15.8 | Duelo de feixes |
| 0.15.9 | Artefatos flutuantes: Fogo, Gelo, Raio e Sombra |
| 0.15.10 | PvP de magias e técnicas, mira em jogadores, Inteligência ou Fé no duelo de feixes |
| 0.15.11 | Correções do teste de 25/12 à tarde: conjuração visível e com clímax, artefatos sem entrar na armadura, magia em aldeões e golems |
| 0.15.12 | Varinhas, e luvas visíveis em primeira pessoa |
| 0.15.13 | Duas câmeras com atalho (Agachar + Diário) e crafts de cajado, selo e varinha básicos |
| 0.15.14 | Vassouras |
| 0.15.15 | Lua da Viúva, a magia especial do conjunto Viúva da Lua |
| 0.15.16 | Kits iniciais novos e inventário sempre mantido ao morrer |
| 0.15.17 | Ataque forte dos artefatos: Agachar + golpe |
| 0.15.18 | Vassouras mais cedo: Remendada na bancada desde o nível 1, as outras no nível 8 |
| 0.15.19 | Centelha do Aprendiz: artefato de quem começa, no kit das origens de magia |
| 0.15.20 | Começo de jogo: Bruxo com Maldição em área e Fogos-Fátuos, penas no mundo comum, mira pelo olhar na câmera clássica |
| 0.15.21 | Academia de magia, e onde se aprende cada magia: poucas no Mercador, a maioria na Academia (divisão em MAGIA.md) |
| 0.15.22 | Academia com aulas e prova, divisão das magias, poções, varinhas com gesto ao conjurar, câmera pela arma |
| 0.15.23 | Artefatos com movimento e custo de mana, marca nova da trava, Rainha da Lua em dois modos, lua vermelha |
| 0.15.24 | Correções: armas em primeira pessoa, lua do céu firme no pulo, lua da Rainha sem fundo |
| 0.15.25 | Bardos (classe, instrumentos com gesto, canções, três roupas), golem de gelo com desenho próprio, cajados com gesto ao conjurar |
| 0.15.26 | Abadia Alagada: Mestre dos milagres, capela afundada com guardas e baú (o chefe vem depois) |
| 0.15.27 | Nome definitivo, Abadia do Sino Baixo, e baú que só abre com a capela limpa |
| 0.15.28 | Correções do teste: instrumentos limpos, golem gasta mana, Academia acha lugar, água da capela |
| 0.15.29 | Iluminação da Abadia: feixes da rosácea na nave, reflexo da flor no chão e na ponte, luz fraca no sino da torre |
| 0.15.30 | Casas de bruxa: três casas, uma moradora diferente em cada, já com iluminação própria |
| 0.15.31 | Coven: três pedras em volta do fogo verde, já com iluminação própria (as Três Irmãs vêm com os chefes) |
| 0.15.32 | Iluminação das outras estruturas, como na Abadia: a Academia primeiro e com mais cuidado (as demais ficaram para a 0.15.45) |
| 0.15.33 | Ajustes do teste do Luis: artefato em 1ª pessoa, vida inicial por origem (mágicas com 18), dourado da estufa |
| 0.15.34 | Barreira inicial das origens mágicas, com vida entre 14 e 18 (ver "Barreira inicial") |
| 0.15.35 | Clériga Corrompida: fases 1 e 2 mais difíceis; legendas de todos os chefes sem entregar a luta |
| 0.15.36 | Magia Sapo do Brejo |
| 0.15.37 | Conquistar em vez de comprar: magias, técnicas e canções vêm de missões, aulas, masmorras e chefes |
| 0.15.38 | Magias Nuvem de Estimação e Constelação |
| 0.15.39 | Casa alquímica e círculo druida (o laboratório em ruínas vai com o Experimento, na 0.15.43) |
| 0.15.40 | Magias Livro Faminto, Sombra Desobediente e Sementes Travessas |
| 0.15.41 | Magos do mundo, pacíficos e hostis |
| 0.15.42 | As Três Irmãs, chefes do coven |
| 0.15.43 | O Experimento e o laboratório em ruínas, a arena dele |
| 0.15.44 | O Reitor |
| 0.15.45 | Luz do castelo, do forte, das criptas, do acampamento e das vilas: um ou dois pontos fortes em cada; trocar a neve fina da Academia por tapete branco (derrete fora de bioma de neve). **Brilho das criaturas, armas e efeitos:** no material `entity_emissive_alpha` o pixel brilha quanto mais transparente (wiki do Bedrock e Microsoft), e 157 texturas de brilho e 1762 de 1987 quadros de efeito estão opacos, ou seja, sem brilho próprio fora do Vibrant Visuals. Testar primeiro em poucas peças, lado a lado, à noite, e só depois aplicar ao resto |
| 0.15.46 | Retorno da 0.15.45: armaduras e outras peças apagadas acendem no Vibrant Visuals; forjado e magia nova voltam ao brilho antigo; luz do forte e do castelo com antes e depois para comparar |
| 0.15.47 | Grimório, fases da lua e lugares de poder |

A ordem pode mudar se um ponto depender de aprovação de desenho.

## Barreira inicial (pedido do Luis em 2026-12-27; vai na 0.15.34)
"as classes mágicas começaram com entre 14-18 de vida, mas já começarem com uma barreira mágica simples, que tanka só um hit
antes de quebrar", com maestria "para irem tankando cada vez mais hits". A Barreira Arcana de hoje "é um bom teto ou muito perto".
Proposta, a equilibrar no teste:
- Mago, Feiticeiro, Bruxo, Druida e Bardo já começam com ela aprendida e preparada. O Paladino não: segue com a vida alta.
- Vida no nível 1: Feiticeiro 14, Mago e Bardo 16, Druida e Bruxo 18.
- Segura 1 golpe; na maestria 3, 2 golpes; na maestria 5, 3 golpes. Cada golpe segurado tem limite de dano, e o que passar fere.
- O total sempre fica abaixo da Barreira Arcana, e as duas não se somam.

## Conquistar em vez de comprar (pedido do Luis em 2026-12-27; vai na 0.15.37)
"queria muito que as skills, magias, canções etc fossem coisas que nós conseguissêmos, ao menos as mais legais ou a maioria, explorando o
mundo, matando bosses, como recompensas em dungeons, fazendo quests (como estudar na academia, com a bruxa, com o alquimista [...]) [...]
não simplesmente comprando de um NPC, especialmente o mercado da fenda que é meio sem-sal."
- **Mercador da Fenda:** só o básico de cada origem, para ninguém começar travado, além de itens, poções e ingredientes.
- **Academia, bruxas e alquimista:** missão ou aula própria para cada magia, sem pagar penas.
- **Requisitos das aulas (Luis):** "tanto de relacionamento com a raça quanto de atributos (por exemplo, para aprender magia X é preciso 12 de
  inteligência e 8 de fé, então para fazer a aula, vc também precisa disso)".
- **Resto:** baús de masmorra, chefes, lugares do mundo e as vilas. Vale também para técnicas e canções.
- Nada sai da loja antes de existir o novo lugar; quem já aprendeu não perde nada; cada uma precisa de pista no Diário.

## Vilarejos vivos e nomes dos povos (ideia do Luis em 2026-12-27; versão futura, sem número)
- Mais variações de NPC, movimentos e rotina, e talvez vilas maiores.
- **Nomes aprovados pelo Luis em 2026-12-27 ("Perfeito, adorei os nomes!"):** humanos viram **Lareiros** (o povo que mantém o fogo aceso),
  Shadar-kai viram **Umbrais** (vivem entre a luz e a sombra), Feéricos viram **Serenos** (o orvalho da noite; Corte do Orvalho).
  **Mudapele**, **Forjados** e **Ventanos** ficam. Trocar só o que se lê, nunca os ids salvos no mundo.
- **Ventanos precisam de corpo novo:** "o modelo deles é meio bunda, olhando são só humanos com outra roupa". Vale para NPC e jogador.
  **Escolhido pelo Luis: o 2 da `folha_ventanos_novos.jpg`, "Feitos de vento"** (mármore com veios azuis que se desfaz em nuvem nos antebraços e
  nas pernas, cabelo de vapor). A resolver: a nuvem tem de continuar visível com armadura e luvas.

## Magias com personalidade (pedido do Luis em 2026-12-27; aprovou as seis: "Curti todas, pode fazer as seis! Começa pelo Sapo")
"a mágia fogo-fátuos é uma das mais divertidas e criativas que usei até então kkkk, seria legal mais magias diferentes assim".
O que ela tem: age sozinha depois de lançada, tem trajeto próprio à vista, escolhe alvos e muda conforme a situação.
Propostas: 1 Nuvem de Estimação, 2 Sapo do Brejo, 3 Livro Faminto, 4 Sombra Desobediente, 5 Constelação, 6 Sementes Travessas.

**Clériga (Luis, 2026-12-27):** o dano fica como está; ela não é para o nível 1. "precisam dar uma grindada antes, minerar fazer ao menos um
full-iron, se preparar". **Chefes Reitor e Experimento:** aprovados.

**Desenhos escolhidos pelo Luis em 2026-12-27** (`folha_sapo.jpg` e `folha_magia_{npcs,chefes,vivas}.jpg`): Sapo 2; Alquimista 2; Magos do mundo
os três ("cada um parece de um domínio diferente"); Reitor 3; Experimento 3; Nuvem 1; Livro 1.

## Rebalanceamento das origens (depois dos escudos do Combat update 3)
Decisão do Luis em 2026-12-27: rever todas as origens de uma vez, "definindo bem o propósito inicial de cada uma".

**Aprovado pelo Luis em 2026-12-31 (0.16.14).** Vida, atributos e o que já foi aprendido não mudam. Números iniciais, a medir:

| Origem | Propósito | O que muda |
|---|---|---|
| Guerreiro | segura a frente e quebra a postura | mantém 10% a menos de dano; defender ou aparar deixa o próximo golpe pesado mais barato e com 30% mais postura |
| Paladino | protege os outros | começa com escudo, no lugar das três poções de mana; ao defender, a proteção dos aliados perto sobe de 8% para 16% por 3 s |
| Arqueiro | controla a distância | bônus de 10% a 10 blocos até 25% a 20, também com besta e armas de fogo |
| Assassino | mata um alvo e some | depois do Passo Sombrio ou de esquiva perfeita, o próximo golpe conta como pelas costas |
| Monge | veloz, quebra postura de perto | passiva e Palma Trovejante valem com luvas (hoje só de mão vazia); o peitoral de couro sai do kit |
| Druida | suporte | começa também com uma magia fraca de espinhos, para se defender na primeira noite |
| Mago, Feiticeiro, Bruxo, Bardo | papéis da 0.15.52 | passivas mantidas; entram na medição |

Antes de publicar: medir as dez lado a lado, sozinhas e em grupo, e mostrar a tabela ao Luis.

## Criação de magias e magia proibida (depois da Alquimia; número a definir)
Aprovadas pelo Luis em 2026-12-25; criar a própria magia é a ideia que mais o fascinou. Detalhes em `docs/MAGIA.md`.

## Combat update 3 (pedido do Luis em 2026-12-25; posição e número a definir)
"escudos, parry e mecânica de deixar as duas mãos ocupadas em determinadas armas". Escudos e parry foram esquecidos na combat update 1.

## 0.16 — "Arquipélago Vivo" (Reino I vira uma dimensão inteira)
**Meta de direção de arte (Luis, 2026-12-22):** chegar a uma região nova tem de tirar o fôlego, como em Elden Ring. As referências
dele ficam em `docs/privado/ref_arquipelago/` (fora do Git, imagens de terceiros). O que elas têm em comum:
- Um marco gigante visível de quase todo lugar, que orienta e dá vontade de ir.
- Camadas de profundidade: primeiro plano escuro, meio com ruínas e falésias, fundo apagado pela neblina.
- Cada região com poucas cores e um contraste forte (azul frio e ouro, âmbar e preto, noite azul com janelas acesas).
- Chegada composta: o caminho esconde a vista e a revela de um ponto alto.
**Também pedido:** céu, luz, sombra e neblina próprios por reino; mais exploração; progressão melhor; remodelagens.

**Visão (grupo, 21/12):** hoje o Arquipélago é um hub com ladrilhos. Ele vira um mundo próprio nos céus, no espírito do
Aether: infinito, explorável a pé/voando, com regiões, dungeons, mobs, minérios, plantas e chefes espalhados.
- **Motor de Reino (reutilizável por todos os Reinos):** geração procedural determinística por região, feita por script
  conforme os jogadores exploram (ilhas, cadeias de ilhotas, pontes naturais, cachoeiras para o vazio, nuvens sólidas),
  com densidade e altura variando por região. O Bedrock estável não deixa criar gerador de terreno/bioma próprio, então
  tudo é gerado por jobs de script em volta dos jogadores (como as ilhas atuais), com registro do que já foi gerado.
- **Regiões celestes** (os "biomas" do Reino): Campos de Pena, Bosque de Nuvem, Colmeias de Âmbar, Picos de Tempestade,
  Ruínas de Mármore, Mar de Nuvens. Cada uma com paleta de blocos, plantas, partículas, mobs e música/sons próprios.
  (Limite: céu/neblina do Vibrant Visuals é por bioma real; a dimensão inteira tem um só — a cor vem de partículas e luz.)
- **Recursos próprios:** minérios celestes (ex. Prata-de-Vento, Âmbar Vivo, Cristal de Tempestade), madeiras e plantas
  colhíveis, com ofícios e receitas ligados (armas, catalisadores e armaduras do Reino).
- **Dungeons e chefes espalhados:** templos flutuantes, colmeias-masmorra, minas no interior das ilhas, torres de
  tempestade; os 3 mini-chefes de hoje viram chefes de região e a Zéfira fica no coração do Reino.
- **Travessia:** correntes de vento que levam de ilha em ilha, planador/asas (impulso por script), montaria alada, e os
  ladrilhos viram uma rede de santuários descobertos (viagem rápida só para onde você já foi).
- **O Santuário continua o hub seguro** (NPCs, Mercador, Oráculo, Quadro, volta ao Overworld).
- **A testar no início da 0.16: subdimensões com céu próprio (ideia do grupo, 21/12).** A dimensão em JSON aceita um
  `minecraft:default_biome`, inclusive bioma customizado, que define cor de céu e neblina. Plano:
  - Regiões abertas ficam na mesma dimensão, para manter o voo e o horizonte contínuos. A neblina muda por jogador (`/fog push`).
  - Subdimensão só onde a passagem faz sentido: Picos de Tempestade, Mar de Nuvens, dungeons grandes e arenas de chefe.
  - Protótipo antes de decidir: 1 dimensão extra com bioma próprio + 1 neblina por região, sem Experimental. Medir tela de
    carregamento, grupo dividido entre dimensões, transição da neblina e resultado com e sem Vibrant Visuals.
- **Direção de arte (grupo, 21/12): épico e celestial, igual aos concepts da wiki** (`docs/concept/ref_raw/av_*`, `arq_*`).
  O concept de cada região é o alvo do construtor, e a região só fecha com comparação lado a lado (concept × print do jogo):
  - Escala: ilhas com falésias fundas por baixo, ruínas altas e sempre outra ilha grande visível no horizonte.
  - Mar de nuvens abaixo das ilhas, com pedaços de rocha soltos em volta das bordas.
  - Um marco por região, visível de longe (arco de mármore, catedral de âmbar, torre com raios, cogumelo gigante).
  - Paleta e luz próprias por região: dourado (Campos de Pena), branco (Ruínas), âmbar e roxo (Colmeias), azul-escuro com
    raios (Picos), verde-água (Mar de Nuvens), lilás (Bosque).
  - Começar por UMA região-piloto (Ruínas de Mármore) e só escalar para as outras depois da aprovação em jogo.
- Migrar o bestiário inteiro para o Blockbench junto.
- Mundo principal: como ainda é pré-1.0, o Arquipélago pode ser regenerado do zero nessa versão.

## 0.17 — "Segundo Reino" (já nasce com o Motor de Reino)
- Nova Fenda e novo Reino (tema a decidir com o grupo: Abismo Submerso, Deserto de Vidro, Floresta Invertida...).
- Boss do Reino com 3 fases, armas e catalisadores lendários próprios, Era III (nível máximo 50).
- 6–8 habilidades novas temáticas do Reino.

## 0.18 — "Mundo que reage" + RPG no Overworld
**Visão (grupo, 21/12):** o Overworld deixa de ser "só a casa" e vira um mundo de RPG de verdade, estilo Skyrim/Elden Ring.
- Eventos do mundo: invasões a vilarejos, tempestades de Fenda, caravanas, chefes errantes.
- Crônica do grupo (registro das conquistas) e integração opcional com Discord.
- Talentos por atributo (substituem as passivas de classe que ainda restam das origens).
- **Linha principal no Overworld:** um "Ato II" que acontece no mundo normal (rumores, povos em conflito, mistério das Fendas se abrindo), ligando vilarejos, masmorras e o Segundo Reino.
- **Quadros de missões nos vilarejos** e missões emergentes (caravana atacada, Nomeado do Overworld que persegue o grupo, recompensas por bandidos).
- **Facções e reputação com consequências** (preços, guardas hostis, quests exclusivas), e NPCs com rotina (dormir, trabalhar, feira).
- **Pontos de interesse menores** espalhados (ruínas com lore, altares, acampamentos, chefes errantes raros) para explorar a pé, com mapa/diário de descobertas.
- **Economia RPG leve:** moeda própria aceita nos vilarejos, sem mexer no vanilla.
- Regra: até a 1.0 o Overworld pode mudar bastante; depois da 1.0, só mudanças aditivas e seguras para mundos salvos.

## 1.0 — Realms
- Pacote final (`dist/Fendas.mcaddon`) no Realms, teste completo no Switch 2.
- Revisão de desempenho (partículas/luzes com teto por jogador) e opção "efeitos reduzidos".
- Guia do jogador dentro do jogo revisado.

---

### Backlog sem versão
- **"Mundo Vivo 2"** (ideia do Luis, 2026-12-24; antes da 1.0, a planejar com ele, número a definir). Depois da Magia (0.15) e do
  sistema de Tecnologia; NÃO na 0.16. Motivo dele: magia e tecnologia viram ferramentas para resolver as dungeons.
  - Dungeons maiores, com puzzle e exploração, na linha de Zelda, "especialmente Ocarina of Time". Ideias: atalhos de volta para a
    entrada, salas secretas, enigma próprio de cada tema, mecanismo que muda a dungeon, mais de um caminho até o chefe.
  - Mais estruturas, mobs novos no mundo, talvez animais e biomas novos.
  - Se possível: iluminação ajustada e mundo mais detalhado (árvores, grama, detalhes no chão). Testar cedo o peso no Switch 2.
  - Até a 1.0.0 não há construções do grupo a preservar: dá para refazer as estruturas do zero.
- **Tecnologia** (ideia do Luis, 2026-12-24): sistema próprio num update futuro, antes do Mundo Vivo 2. Escopo a conversar.
- Migrar todos os mobs (inimigos comuns, bestiário, NPCs) para o fluxo do Blockbench, depois dos chefes.
- Mais armas por família (adagas, katanas, arcos longos), escudos com aparo.
- Clima próprio do Arquipélago no Vibrant Visuals (depende de biomas próprios estáveis).
- Montarias do Arquipélago.
- Concept arts do grupo para mobs e NPCs.

## Logo depois da 0.11 (combinado com o Luis em 2026-12-21)
- **Segundo ataque para os 4 dissidentes fortes:** Pranteadora Desbotada, Enredadeira Quebra-Juras, Diretor da Prisão e Colosso Oco. Preparo com silhueta bem diferente do primeiro golpe. Os comuns ficam com um golpe só: a dificuldade deles é o bando.
- O Chifrudo Sem-Volta recebe investida e garras duplas ainda na 0.11.
- **Escopo da 0.11 fechado:** inimigos refeitos, wiki e nômades entregues na 0.11.30. Nada novo entra, só correções.

## Inimigos a refazer (comparação modelo x concept, 2026-12-22)
Os 23 anteriores aos dissidentes estão longe do concept. Padrão mínimo: Chifrudo Sem-Volta.
- **Overworld (12):** verme_dunas, urso_musgo, alcateia_sombra, bandido_raso, bandido_arqueiro, capitao_bandido, cultista_iniciado, fanatico_adaga, cleriga_corrompida, devorador_selva, guardiao_gelo, rei_sitiado.
- **Arquipélago (11), adiados para a versão Arquipélago Vivo (decisão do Luis, 2026-12-22):** espectro_vento, matriarca_ninho, rainha_mel_cristal, vagoneta_devoradora, atirador_quartzo, escavador_automato, gralha_tempestade, guardia_favo, harpia_penhasco, sentinela_marmore, zangao_celestial.

## Raça celestial (ideia do Luis, 2026-12-22; versão Arquipélago Vivo)
- Raça nova jogável, celestial, inspirada nos aasimar, com nome e lore próprios do Fendas. Combina com o reino celeste.
- Fluxo de sempre: proposta de lore e nome -> concept (povo e vilarejo) -> aprovação do Luis -> modelagem.
- Precisa se distinguir dos Ventanos (povo do vento) e dos Círios.

## Interfaces e narrativa (pedido do Luis, 2026-12-22; próximo update, depois da 0.11)
- **Interfaces:** visual próprio em todos os menus, com botões, molduras e ícones do Fendas em vez do padrão do Minecraft. Concept de tela aprovado antes de implementar; testar em PC, Switch 2 e com controle.
- **Narrativa:** a história deixa de ser contada por uma lista de tarefas ("vá até lá e faça isso"). Definir como ela chega ao jogador: diálogos, cenas, ruínas, diário, sonhos.
- **Direção visual aprovada (Luis, 2026-12-22):** celestial e cósmico (azul-noite, constelações, ouro rachado, algo de errado nas estrelas) com a sobriedade souls da wiki (preto, dourado gasto, muito espaço vazio).
- **Piloto:** tela de diálogo com NPC (retrato, nome, fala, respostas). O concept aprovado define o estilo de loja, diário, habilidades e HUD.
- **Concepts aprovados pelo Luis (2026-12-22):** diálogo na base da tela para conversas; janela central para lojas e mestres; diário em constelação; tela de votação. São o alvo de todas as interfaces (imagens fora do repositório, por spoiler).
- **Decisão (Luis, 2026-12-22): as interfaces entram no Mundo Vivo (0.11).** Prontas: diálogo dos nômades e HUD (aprovados em jogo). Em teste: janela central (menus, lojas e confirmações). Faltam: escolha de raça e origem (concept antes), moradores e missões das vilas no diálogo, Atributos e Opções.
- Tela de raça: layout da proposta 2 (lista, figura inteira, texto), porque os modelos de jogador por raça vão aparecer ali. Tela de origem: concept aprovado. Prontas na 0.11.39 e 0.11.40, em teste.
- Moradores, guardas e postos de Missões na tela de diálogo desde a 0.11.41: a missão é oferecida e pode ser recusada, cada conversa tem fala própria, algumas respostas ficam gravadas e o fim é contado no posto. Em teste.
- Ficam para o update da narrativa: diário em constelação e tela de votação.
- **Votação do grupo (decisão do Luis, 2026-12-22):** vota só quem estiver presente, com no mínimo 3 pessoas. O voto é secreto e no fim só o placar é revelado. Empate leva a uma segunda rodada; se empatar de novo, nada muda e a votação fica aberta para outro dia. As decisões são definitivas. Quem faltou lê no Diário o que foi decidido.
- **Primeira história (Luis, 2026-12-22):** começa por descoberta, sem aviso, com um boato de nômade como segunda chance.
- **Plano do update da narrativa (aprovado pelo Luis em 2026-12-22; começa pelos testes técnicos e pelo Diário):** diário em constelação, pistas no mundo, sonhos, votação e uma primeira história completa. A votação da Zéfira fica no Arquipélago Vivo.
- **Wiki:** página especial da 0.11 publicada em 22/12/2026 (`site/versao_011.py`; imagens congeladas em `site/assets/historia/v011`).
- Menus separados do visual: se o JSON UI quebrar numa atualização, a tela volta ao padrão do jogo e continua funcionando.
