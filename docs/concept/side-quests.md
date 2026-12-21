# Side-quests por vilarejo — 0.11

> Formato: Herdeiros e Feéricos **completos** (diálogo em pt-BR). Shadar, Mudapele, Ventano, Forjado como
> **outlines** (gancho + estrutura, sem diálogo linha a linha — escrever quando entrarem em produção, na mesma
> ordem do roadmap). Recompensas sempre em Penas Celestes + reputação da raça + 1 item temático; reputação
> segue a régua já existente (`docs/RACAS.md` "NPCs": 25+ desconto, 50+ exclusivos).

---

## Vau de Pedra (Herdeiros) — 4 cadeias

### Cadeia 1 — "A Carroça Tombada" (3 missões)

**Gancho inicial** — Joaquim, o Postigo, no portão:
> "Ei, andarilho. Vi fumaça estranha na estrada do norte ontem à noite. Carroça de caravana, acho. Ninguém foi
> ver. Vai lá?"

1. **Exploração** — "Encontre a carroça tombada na estrada do norte." Ao chegar: carroça virada, rastros de
   luta, 1 Bandido Raso de guarda perto dela (combate opcional de limpeza).
2. **Caça** — Brom, o Mercador, ao ver o item recuperado (uma caixa de ferramentas):
   > "Essa caixa é do Tomé! Ele some faz dois dias. Se foi bandido, tem mais por perto. Limpa esse ninho pra
   > mim, sim? Não cobro imposto de quem limpa estrada."
   "Elimine 6 Bandidos Rasos perto da estrada do norte."
3. **Nomeado (gancho 25%)** — se o gancho ativar: um dos bandidos carregava um mapa do Forte de Bandidos.
   Joaquim:
   > "Um mapa... Então não eram só uns perdidos. Tem um ninho maior. Isso é trabalho pra levar um grupo, não
   > pra ir sozinho se exibir."
   → gera missão de Expedição/Estrutura: "Visite o Forte de Bandidos marcado no mapa."

**Recompensas:** 40 Penas, +15 reputação Herdeiro, item: **Caixa de Ferramentas do Tomé** (cosmético/lore,
desbloqueia fala extra do Mercador).

### Cadeia 2 — "Fome Não Espera" (3 missões, Rosa a Padeira)

> Rosa: "O moinho não tá moendo direito, o grão tá empedrando. Se não resolver isso, a vila come pão duro o
> inverno inteiro. E pão duro deixa todo mundo mal-humorado, inclusive eu."

1. **Coleta** — "Traga 10 Trigo e 4 Lingotes de Ferro" (conserto da engrenagem do moinho).
2. **Exploração** — Bento, o Aprendiz, entrega a peça nova:
   > "Falei pro Brom que sabia consertar. Só falta testar sem explodir nada. Leva isso lá em cima e encaixa?"
   "Leve a Engrenagem Nova até o topo do Moinho." (gatilho de scriptevent, sem combate)
3. **Entrega** — Rosa, satisfeita:
   > "Moendo que é uma beleza! Toma, provador oficial. Se passar mal, finge que gostou."

**Recompensas:** 25 Penas, +10 reputação, 1 **Pão Dourado** exclusivo (buff leve de regeneração fora de combate).

### Cadeia 3 — "O Elfo que Olhou Demais" (3 missões — ponte de lore com Shadar-kai)

> Joaquim: "Um Shadar-kai passou pela vila ontem. Não comprou nada, não falou nada, só olhou pra forja um
> tempão e foi embora. Isso me incomoda mais do que devia."

1. **Exploração** — "Siga os rastros do Shadar-kai até onde ele parou." (leva a um ponto de vista da vila de
   longe, nada hostil — twist: ele só estava "guardando a imagem na memória", lore do Véu).
2. **Diálogo opcional com reputação Shadar 25+:** se o jogador já tiver reputação suficiente com os Shadar-kai,
   pode "confirmar" a Joaquim que o elfo não era ameaça — resolve a cadeia sem combate.
   Sem a reputação: vira **Caça** — "Afaste os lobos-sombra que seguiram o rastro até a vila" (3 Alcateia de
   Sombra, ver `inimigos.md`).
3. **Conclusão:**
   > Joaquim: "Tá certo. Talvez nem todo olhar estranho seja ameaça. Mas fico de olho mesmo assim."

**Recompensas:** 30 Penas, +10 reputação Herdeiro **e** +5 reputação Shadar-kai (cadeia cruzada de raças).

### Cadeia 4 — "Segundo Fôlego" (2 missões, reforça o traço racial Herdeiro)

> Capitã Aurélio: "Testando sua resistência, forasteiro. Topa um desafio de verdade, sem magia, só fôlego?"

1. **Desafio** — "Sobreviva 3 ondas de Bandidos Rasos na arena de treino sem usar habilidade de classe."
2. **Entrega:**
   > "Teimoso que só. Gostei. Isso aqui é meu, mas acho que serve mais pra você."

**Recompensas:** 50 Penas, +20 reputação, **Capa de Caravaneiro** (cosmético, afixo leve "Teimoso": +5% XP de
missões de Herdeiro).

---

## Clareira do Orvalho Eterno (Feéricos) — 4 cadeias

### Cadeia 1 — "Um Favor por um Favor" (3 missões, Pervinca — introduz a mecânica de dívidas da raça)

> Pervinca: "Ora, ora. Um nome novo na Clareira! Vou te fazer um favor — e você vai me fazer um, depois. É
> justo, não é? Sempre é, até você descobrir o preço."

1. **Coleta** — "Traga 8 Bagas Brilhantes para o chá de boas-vindas da Corte."
2. **Entrega:**
   > "Delicioso. Agora, o preço: alguém andou roubando orvalho dos meus cogumelos à noite. Descubra quem."
3. **Exploração/Caça leve** — descobre-se que é um Mudapele faminto (não hostil se abordado com calma —
   escolha de diálogo: "Expulsar" vira Caça; "Alimentar com item do inventário" resolve sem combate e **soma
   reputação com os dois povos**).
   > Pervinca, ao fim: "Interessante. Você escolheu bem a verdade. Isso te faz... memorável."

**Recompensas:** 35 Penas, +15 reputação Feérico (+10 extra se resolveu sem combate), item: **Frasco de Orvalho
Verdadeiro** (lore/cosmético).

### Cadeia 2 — "O Nome Esquecido" (3 missões, Fiandeira — tema central da raça: existir é ser lembrado)

> Fiandeira: "Há um fio no meu fuso que não tem cor. Pertencia a um Feérico cujo nome ninguém mais lembra. Ele
> está prestes a virar névoa. Você se importaria... de aprender o nome dele de volta?"

1. **Exploração** — "Procure runas antigas na borda da Clareira que ainda guardam o nome perdido."
   (estrutura pequena, ruína de pedra coberta de musgo — pista ambiental, sem combate).
2. **Puzzle/Entrega** — decifrar 3 símbolos na ordem certa (reaproveita a mecânica de "alavancas na ordem
   certa" do catálogo de salas) revela o nome: **Orvalhim**.
3. **Conclusão** — Fiandeira tece o fio de volta ao tear:
   > "Orvalhim. Eu disse seu nome. Você existe de novo, ainda que só na minha memória. É pouco. Mas é alguma
   > coisa." (momento sem recompensa de combate — puramente narrativo, reforça o tom da raça)

**Recompensas:** 45 Penas, +20 reputação, **Fio de Orvalhim** (item de quest-lore, pode ser usado como gatilho
de diálogo extra em NPCs Feéricos no futuro).

### Cadeia 3 — "Ferro Frio" (3 missões — explora a fraqueza racial como obstáculo de jogo)

> Tremoço, o Guarda: "Um bando de bandidos acampou perto demais da Clareira. Eles usam ferro. Nós... não
> podemos chegar perto sem sofrer. Precisamos de alguém que não se importe com ferro frio."

1. **Caça** — "Afaste os Bandidos Rasos acampados na borda da floresta" (3–4 unidades).
2. **Escolta leve** — "Acompanhe Tremoço até o acampamento abandonado para ele confirmar que estão todos
   longe." (ele anda mais devagar, fica vulnerável se o jogador se afastar demais — tensão sem ser difícil).
3. **Conclusão:**
   > Tremoço: "Você não hesitou com o ferro deles. Isso... diz algo sobre você. Bom, eu acho."

**Recompensas:** 40 Penas, +15 reputação, **Pulseira de Musgo** (cosmético; lore: "presente de quem não teme
o frio do ferro").

### Cadeia 4 — "A Dívida da Corte" (2 missões, cadeia final — reputação alta, 50+)

> Pervinca (requer reputação 50+): "Chegou a hora de uma verdade cara. A Corte deve um favor a um Ventano de
> muito tempo atrás — um Selo do Vento emprestado que nunca foi devolvido. Leve isso a ele. Diga que a dívida
> está paga."

1. **Entrega cruzada** — "Leve o Selo do Vento emprestado até um NPC Ventano." (cadeia cruzada de raças, igual
   à Cadeia 3 dos Herdeiros).
2. **Conclusão (no vilarejo Ventano, falado pelo NPC de lá):**
   > "Uma dívida da Corte do Orvalho, paga depois de gerações. Isso é... raro. Avise a Pervinca que o vento
   > lembra dela com carinho."

**Recompensas:** 60 Penas, +25 reputação Feérico e +10 reputação Ventano, **Totem Feérico** (item exclusivo
50+, já citado na loja de `defs.ts`, aqui ganha contexto de lore).

---

## Outlines — demais 4 vilarejos (escrever diálogo completo quando entrarem em produção)

### Enclave das Torres Baixas (Shadar-kai)
1. **"O Véu Rasgado"** (Caça+Exploração+Nomeado) — um Véu de um Shadar-kai foi roubado por um Cultista;
   recuperar antes que ele "comece a desbotar de verdade".
2. **"Tatuagem de Prata"** (Coleta+Entrega) — reunir fragmentos de ametista para a tatuadora renovar uma âncora
   de memória de um Shadar-kai mais velho.
3. **"O Nome Que Não Pode Esquecer"** (cruzada com Feéricos) — ponte narrativa direta com "O Nome Esquecido".
4. **"Mercado Sob a Lua Nova"** (Escolta/Defesa) — proteger o mercado noturno de uma incursão de Verme-das-Dunas
   que migrou para perto do enclave.

### Acampamento da Pele-Mãe (Mudapele)
1. **"Faro de Sangue Velho"** (Caça de Nomeado) — um Nomeado "cheira a raiva antiga", o bando quer que ele seja
   abatido antes que ataque filhotes.
2. **"Curtume Justo"** (Coleta+moralidade leve) — escolher entre caçar mais ou negociar peles com Herdeiros
   (afeta reputação dupla, igual à Cadeia 1 dos Feéricos).
3. **"A Pele que Não Volta"** (Exploração) — procurar um Mudapele que ficou preso na Forma Bestial por tempo
   demais.

### Postos do Alto Vento (Ventano)
1. **"Pena Número Doze"** (Exploração/lore) — ajudar um Ventano a encontrar quem caiu no vazio recentemente,
   para adicionar mais uma pena de luto ao cabelo dele.
2. **"Reparo de Corrente"** (Coleta+Entrega) — material para consertar uma ponte suspensa danificada por
   Brisantes selvagens.
3. **"Culpa Compartilhada"** (cadeia de 4, tema pesado) — confrontar um Ventano que defende manter Zéfira presa
   "para sempre, por segurança" — primeira ponte narrativa para o futuro pós-Era I.

### Oficina de Cobre Viva (Forjado)
1. **"Pergunta Sem Resposta"** (Exploração) — ajudar um Forjado jovem a entender uma emoção nova (vergonha,
   ciúme, etc.) observando os jogadores.
2. **"Musgo na Junta"** (Coleta) — trazer cobre puro para substituir uma placa tão oxidada que o Forjado dono
   dela está perdendo mobilidade.
3. **"O Construtor Original"** (Exploração/lore, cadeia final) — rastro de quem fabricou os Forjados, ponte
   direta para a lore dos Ventanos e para o 0.12.
