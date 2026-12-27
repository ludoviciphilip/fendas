# Missões e conquistas: contrato das frentes

Habilidade se conquista jogando. Esta é a base comum; com a chave desligada, lojas, aulas e baús seguem a regra antiga.

## Registro (`addon/src/build/fontes.ts`)

Uma entrada em `FONTE` por habilidade que se aprende: `destino`, `molde`, `tarefa` e `pista` (texto de jogador), `sorteio`, `preco` (só no Mercador), `tema` (masmorra), `surpresa`, `provisorio` e `destinoFinal`. `LUGARES` dá o nome e o rumor de cada lugar. Importa só `build/memory.ts`.

- Consultas: `porDestino(d)`, `porMolde(m)`, `sorteaveis("cinza" | "pergaminho")`, `vendidas()`.
- Entrada com `surpresa`: fora da wiki, das mensagens, dos commits e das listas de teste (a tarefa e a pista também).
- `destino` é onde funciona hoje; `destinoFinal`, o planejado.
- **Chave única:** `CONQUISTA.ligada`. `ondeAprende`, `saiEmPergaminho` e `precoDaMagia` (`magia/onde_aprende.ts`) passam por ela. Ligada, `ondeAprende` responde `"missao"` para o que não é loja nem aula, e sorteio nunca dá forte, suprema nem prêmio de chefe.
- A chave só é ligada no mesmo commit em que os novos lugares funcionam. A loja é montada ao carregar o jogo, então ligar é mudar o código, não um comando.
- Quem sorteia Cinza (`world/dungeons.ts`, `boss/zefira.ts`) ainda sorteia todas: passar a usar `saiEmPergaminho`/`sorteaveis("cinza")`.

## Conquista (`addon/src/quests/concede.ts`)

- `conquista(p, id)`: uma vez por jogador; aprende a magia ou dá a Cinza, avisa e salva. Cinza sem vaga na mochila espera em `data.entregas` e chega sozinha.
- `temConquista(p, id)`; `primeiraVez(p, chave)` para "1º baú de cada lugar" e "1ª vitória" (chave curta, por jogador); `premioEmPergaminho(p, id)` é o que as supremas usam.
- Campos em `core/data.ts`: `conquistas`, `premios`, `entregas`, `missao`. Todos zeram no `recomeca`.

## Motor (`addon/src/quests/etapas.ts`)

- `registraMissao({ id, nome, pede, fim, molde, config, magia? })`: `id` é o da habilidade; uma missão por habilidade.
- `iniciar(p, id, { lugar, origem?, frente?, teste? })` devolve o motivo quando não pode. `desistir(p)`, `missaoDe(p)`, `diarioMissao(p)`.
- Mesmo `lugar`: a mesma missão entra junto (até `vagas`); o resto ouve que está ocupado. Quem está junto no fim ganha.
- Morte, saída, troca de dimensão, afastamento (`raio`), tempo (`dura`), reinício ou erro encerram só a tentativa.

### O que uma aula pede (`addon/src/quests/requisitos.ts`)

Pedido do Luis (2026-12-27): "elas podem ter requisitos, tanto de relacionamento com a raça quanto de atributos".

- **Atributos:** os mesmos da habilidade, sempre (magia e golpe). O motor recusa e diz o que falta.
- **Reputação:** só com quem é de um povo. Guarda pede Conhecido (20), ou Amigo (40) nos golpes mais exigentes; Mestre de vila pede Amigo (40).
  Academia, Abadia, casas de bruxa e coven não são de povo nenhum e não pedem.
- `faltaParaAula(p, id, raca?)`: o que falta. O guarda passa o povo dele em `raca`, também em `iniciar(..., { raca })`.
- `pedidosDaAula(id)`: o que pede, para a ficha e o Diário.
- Quem recusa por reputação oferece trabalho da vila na mesma conversa: nunca é beco sem saída. Baú, masmorra e chefe não pedem nada.

### Escrever um molde (`quests/moldes/<nome>.ts`; exemplo: `travessia.ts`)

`Molde`: `id`, `vagas`, `dura`, `raio`, `prepara(t)` (monta; devolve o motivo se não couber), `chega(t, q)`, `sai?(t, q)`, `limpa(t)` (aguenta cena pela metade) e `etapas`, cada uma com `texto`, `meta`, `entra?(t)`, `passo?(t, q, sinais)` (a cada 4 ticks, por pessoa) e `sinal?(t, q, fato)`.

- Fatos: `usou`, `ferido`, `bateu`, `matou` (só alvo marcado), `colocou`.
- Avanço: `soma(t)`; aviso: `diz(t, texto, q?)`; alvo: `marca(t, entidade)`. Estado da cena em `t.m`, da pessoa em `q.m`.
- Blocos: `poeCenario`/`tiraCenario` (`magia/temporarios.ts`), nunca `setType` solto. A magia age por cima do cenário e ele volta mesmo assim.
- Magia emprestada: o motor empresta e recolhe; quem tenta precisa dos atributos dela.
- Alvo que é monstro em zona pacífica (Academia, Abadia): a varredura do lugar precisa poupar quem tem a marca `fendas_missao`.
- Importe o arquivo do molde no `main.ts`, depois de `quests/etapas`.

## Moldes e lições (Academia e Abadia)

Cada molde é uma função em `quests/moldes/<nome>.ts` que recebe a configuração e devolve o `Molde`. As lições (configuração, falas e onde montar) ficam em `quests/moldes/licoes.ts`; o que os moldes dividem, em `comum.ts`.

| Molde | Chamada e configuração | Lições |
|---|---|---|
| mudar | `mudar({ modo: "pecas", itens, ordem?, leste?, alcance, graus })` (item: `d,w,y`, bloco antes/depois, `par`, `vezes`, `apos`, `lado`); `{ modo: "levar", pesos: [{ nome, de, prato, tapete }] }`; `{ modo: "luz", espelhos, fundo }` | 5 |
| duelo | `duelo({ modo: "moveis", alvos, distancia, largura })`, `{ modo: "juntar", levas, raio, ciclo, junto }`, `{ modo: "julgar", rodadas }` | 3 |
| guardar | `guardar({ modo: "cristal", levas, distancia, passo, juntos })`, `{ modo: "porta", levas, comprimento, passo }`, `{ modo: "sineiro", vezes, espera, janela, alcance }`, `{ modo: "peregrino", trechos, espera, janela, alcance }` | 4 |
| decifrar | `decifrar({ modo: "som", pecas, canto })`, `{ modo: "vasos", pecas, canto, longe }` | 2 |
| seguir | `seguir({ nome, marcos, chegada, comMagia? })` | 1 |
| imitar | `imitar({ mestre, rodadas: Gesto[][], maoVazia? })` | 4 |
| achar | `achar({ coisas: [{ d, w, y?, como: "perto" \| "abaixado" \| "alto", pista }], revela })` | 1 |
| resistir | `resistir({ mestre, golpes, aviso, folga, raio })` | 1 |
| ritmo | `ritmo({ modo: "entre", vezes, depressa, devagar, dura })`, `{ modo: "canto", compassos, verso, pausa }` | 2 |
| travessia | `TRAVESSIA` (água; `largura, comprimento`); `travessiaNoAr({ modo: "vao", vao })`, `{ modo: "degraus", degraus }`, `{ modo: "portas", portas, tempo, intervalo }` | 4 |

Tempos em passos do jogo (20 por segundo); `d` = à frente, `w` = à direita.

- Começar: `comecaLicao(p, id, casa?, teste?)`. Para o `/fendas:teste`: `missoesDeTeste()` lista e `testaMissao(p, id)` inicia (todas em `quests/moldes/licoes.ts`).
- Lugar: o molde só usa células de ar (`acha` em `comum.ts`), então nada construído é trocado; a lição tenta os pontos de `ANCORAS` e depois onde a pessoa está.
- Bonecos (`boneco`): marcados `fendas_missao`, parados, nunca levam dano e nunca ferem; o golpe recebido chega ao molde por `golpes(t, q)`.
- Conversa com os Mestres: `janelaLicoes`, `licoesDe`, `pedeLicao`, `devolvePenas` (`world/academia_ensino.ts`).
- Testes: `fendas:simmoldes1`, `simmoldes2`, `simmoldes3`; a chave ligada é conferida no fim de `simensino` e `simabadia`.

## Lições das casas, do coven, das vilas e dos guardas

Nos dois lugares novos a lição monta nos pontos da obra (estufa, caldeirão da sala, água do verão e canteiro, clareira); se alguém construiu ali, procura espaço em volta. Quem ainda procurar uma delas na Casa do Toco ou na Palafita ouve para que lado fica a nova casa.

Configuração e falas em `quests/moldes/licoes_casas.ts`; quem oferece, em `quests/ensino.ts` (lista curta), `quests/bruxas.ts` (moradoras), `quests/alquimia.ts` (Silvério e Aroeira, com as lições montadas no lugar de verdade), `world/coven_licoes.ts` (Voz das Pedras) e `world/vila_ensino.ts` (Mestre e guarda). Tudo atrás de `CONQUISTA.ligada`.

| Onde | Quem oferece | Lições |
|---|---|---|
| Casa Torta | Zulmira, "Me ensina alguma coisa?" | 3 |
| Casa do Toco | Vó Candeia | 3 |
| Palafita | Taboa | 4 |
| Casa alquímica | Silvério, "Pode me ensinar?" | 5 |
| Círculo druida | Aroeira, "Me ensina o que a árvore sabe?" | 3 |
| Coven | Voz das Pedras, com os cultistas caídos e fora do ritual | 4 |
| Vilas Shadar, Feérica e Ventana | o Mestre, a quem é Amigo | 4 |
| Guarda de qualquer vila | "Me mostra um golpe", conforme a arma na mão | 13 |

- Moldes e modos novos: `colher`, `preco`; `decifrar.ts` (`ninhos`, `mentiroso`, `mestres`), `duelo.ts` (`elo`), `guardar.ts` (`ferido`, `cozinha`, apoiados com falas próprias), `ritmo.ts` (`regencia`, `resposta`, `ninar`), `travessia.ts` (`boias`, `vigia`), `imitar` (quem mostra o movimento, arma exigida, disparo e magia como gesto), `resistir` (falas e puxão), `seguir` (figura, fio, voz).
- `config.tablado`: sem chão livre, a lição monta um assoalho no ar livre por cima e o desfaz no fim.
- A vela (`preco`) nunca deixa menos de 2 corações e devolve o que levou em qualquer saída.
- Mestre de vila não vende pergaminho com a chave ligada; o dos outros povos manda ao guarda.
- Quatro habilidades que já vêm de baú passaram a molde `nenhum`.
- Testes: `fendas:simlicoes1` a `simlicoes6`; no jogo, `/fendas:teste`, "Lições (conquistar)".
- Para ligar a chave: mudar `CONQUISTA.ligada` em `build/fontes.ts`, depois que lojas, baús e chefes das outras frentes estiverem conferidos no servidor.

## Nuvem fujona e estrelas soltas (Academia)

- `moldes/nuvem_fujona.ts` (molde `seguir`): cinco paradas, cada uma com um jeito de chegar; correr volta uma. Na Academia o percurso é fixo (`PERNAS`, conferido nas peças, sem porta), a partir do ponto `nuvem`; fora dela, um campo aberto.
- `moldes/ceu_solto.ts` (molde `decifrar`): três, quatro e cinco estrelas em partículas; `semDesenho` (`magia/constelacao.ts`) faz o lançamento só escolher a estrela.
- Sims: `fendas:simlicoes7` (as duas) e `fendas:simensino` (montam no lugar marcado do prédio).

## Grimório, sementes e sombra (0.15.40)

`moldes/licoes_travessas.ts`, sem magia emprestada. De 2 a 6 minutos, sozinho ou em grupo (o progresso é de todos; quem está junto no
fim ganha).

| Lição | Onde | O que se faz |
|---|---|---|
| O grimório fugido | Academia (biblioteca, sala de aula ou pátio) | Servir ao livro a comida que ele pede, uma vez às escondidas, e atraí-lo de volta à estante. |
| As fujonas do canteiro | Aroeira, na clareira do círculo | Pegar cinco sementes, cada uma com a sua manha. |
| A sombra que diz não | Mestre Shadar-kai | Convencer a própria sombra a imitar você. |

Sim: `fendas:simlicoes8`.

## Arquivos de cada frente

| Frente | Arquivos |
|---|---|
| A: lojas, Diário, ficha, wiki | `ui/menu.ts`, `ui/ficha.ts`, `ui/diario.ts`, `ui/teste.ts`, `build/pergaminho.ts`, `site/build_wiki.py`, `test/sim_lojas.ts`, `test/sim_pergaminho.ts`, `test/sim_veu.ts` |
| B: aulas e missões | `quests/moldes/*.ts`, `quests/bruxas.ts`, `world/academia_ensino.ts`, `world/abadia_ensino.ts`, `world/casas_bruxa.ts`, `world/villages.ts` (Mestre e guarda), `test/sim_ensino.ts`, `sim_abadia.ts`, `sim_casas.ts`, `sim_mundo_vivo*.ts` |
| C: chefes e estruturas | `world/dungeons.ts`, `world/castles.ts`, `world/academia.ts`, `world/abadia.ts`, `world/coven.ts`, `magia/supremas.ts`, `boss/zefira.ts`, `test/sim_dungeons.ts`, `sim_coven.ts`, `sim_masmorras.ts` |

`build/fontes.ts`, `quests/concede.ts`, `quests/etapas.ts`, `core/data.ts`, `quests/vila_conversa.ts` e `races/provacoes.ts` são da base: as frentes usam.

Na troca das aulas (frente B): quem pagou e não terminou (`data.ensino.pagas`) recebe as Penas de volta uma vez e a aula sai de graça.

## Testes

`fendas:simfontes` (registro e chave) e `fendas:simmissao` (motor, travessia e conquista). No jogo: `/fendas:teste`, "Missão de exemplo: travessia".
