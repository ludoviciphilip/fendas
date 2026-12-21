# Catálogo de Habilidades v2 — Design (dez/2026)

> Documento de design puro (não mexe em código). Complementa `docs/DESIGN.md` §4 e o sistema sem-classes de
> `build/memory.ts` + `build/scaling.ts`. Objetivo: ~47 habilidades novas, temáticas por arma/escola/raça, com
> ritual, animação e VFX em camadas no padrão Elden Ring que Luis pediu (saturado, em camadas, nunca partícula
> isolada opaca). Convenções usadas abaixo:
>
> - **Escala**: letras E–S (ver `COEF`/`curve` em `scaling.ts`); para técnicas é o multiplicador da ARMA
>   (`weaponMult`), para magias é o do CATALISADOR (`catalystFor`). Vou citar a letra "própria" da habilidade só
>   quando ela precisa de atributo além do mínimo da arma/catalisador (ex.: uma técnica de lança que também quer FOR).
> - **Custo/Recarga**: stamina (ST) ou mana (MP) + cd em segundos (ticks = s×20).
> - **VFX**: lista em camadas, de dentro para fora (núcleo → halo → borda), todas com partícula EXISTENTE do
>   `gen_particles.py` (`mote, burst, ring, circle, alert, column, spiral, runes, smoke, embers, feathers, leaves,
>   petals, shards, flakes, bolt, wisp, orb, slash, trail, streak, flame, glow, converge, sigil, twinkle, drift,
>   mist`) e cor do `COL` (`core/util.ts`), exceto onde eu peço uma partícula NOVA (tabela §0).
> - **Fonte**: como o jogador consegue a habilidade — `Pergaminho` (Mestre de vila, rep tier), `Cinza de Guerra`
>   (`art:true`, drop de boss/dungeon), ou `Kit de Origem` (só p/ origens — não usado aqui, é p/ as já existentes).
> - **Animação**: clipe existente (`anim.ts`/`ACTS`) ou descrição precisa de um clipe novo p/ `weapon_moves.py` /
>   `gen_particles.py` (ritual).
> - Toda magia (mp > 0) já ganha o ritual de 9 ticks automático (`castSelected`): channel (`channel`, círculo+runas+
>   espiral+converge na mão) → release (`sigil` + flash + `a.cast`). Só descrevo o que ela faz ALÉM disso.
> - Lock-on: `aimDir(p)`/`eyeRay` (nunca `getViewDirection` para mirar o alvo); movimento usa a visão (como Lufada).

---

## §0. Partículas novas necessárias

Todas seguem o padrão de `gen_particles.py` (`effect(ident, material, comps)`, 16px na mesma atlas 128², célula livre
seguinte, lidas via `variable.color/radius/count/speed/size/life` + `variable.dx/dy/dz` quando direcional).

| id | aparência | uso |
|---|---|---|
| `fendas:crack` (rachadura) | sprite de fissura em zigue-zague (4–5 linhas finas divergindo de um ponto, como um raio mas achatado no chão), `particles_add`, direção via `direction_custom` alinhada ao normal do chão (sempre "deitada", igual `circle`/`alert`), cor quente no centro esvaindo pra cor do efeito | impactos de maça/queda/terremoto (Pisotão 2, Fenda Terrestre, Núcleo de Forjado) |
| `fendas:beam` (feixe) | retângulo longo e fino (`billboard` tipo `lookat_direction` como `streak`, mas com UV esticado em vez de repetido — um único quad comprido por chamada, controlado por `variable.radius` = comprimento), núcleo branco + borda saturada | feixes contínuos sustentados (Fogo do Juízo, Chicote de Energia do Forjado) |
| `fendas:thorn` (espinho) | sprite triangular pequeno, sai rápido do chão/alvo e cai com gravidade leve (como `shards` mas silhueta de espinho, verde/marrom) | Espinhos do Druida, armadilha do Mudapele, Laço de Espinhos do Feérico |
| `fendas:web` (teia) | sprite de fios cruzados translúcido, quase sem gravidade, fica mais tempo no ar (`particles_blend`, vida longa ~1.5s) | armadilha de Rede do Arqueiro, Véu do Shadar-kai |
| `fendas:chain` (corrente) | elo metálico pequeno repetido ao longo de uma linha (como `trail` mas textura de elo, não de risco contínuo), cor cobre/prata | Lança-Gancho, puxão do Ventano |

---

## §1. Técnicas por arma (Cinzas de Guerra — `art:true`, presas à arma, não ocupam vaga)

### Espada (sword · escala arma FOR C / DES C)

**1. Corte Crescente** (`corte_crescente`)
- Req: FOR 9, DES 9 · ST 22, cd 10 s · Base 7× arma
- Mecânica: golpe diagonal ascendente que soma +1 "marca" a cada acerto (máx 3, 6 s); na 3ª marca o alvo fica
  **Exposto** (+15% dano recebido, 4 s). Pensado como o 4º hit opcional do combo leve de espada — mais rápido que
  Giro da Lâmina, menos dano em área.
- Animação: novo clipe `s_rising` (0,45 s) — braço sobe do quadril ao ombro oposto cruzando o corpo, perna de trás
  gira junto (como um "shoryuken" curto).
- VFX: `fendas:streak` branco (núcleo, `size 0.18`) + `fendas:streak` cor `COL.branco` com alpha 0.5 maior (halo) ao
  longo da lâmina; no acerto: `fendas:burst` branco (14, speed 4) + `fendas:twinkle` (3, se for a 3ª marca) marcando
  o alvo com um glifo (`fendas:runes` pequeno, radius 0.3, sobre a cabeça do alvo, 1 s).
- Som: `mob.player.attack.crit`-like vanilla; usar `random.anvil_land` com pitch 1.8 no 3º acerto (feedback),
  `item.trident.throw` no swing.
- Luz: nenhuma própria (segue a aura do encantamento normalmente).
- Telegraph: nenhum (ataque rápido de combo).
- Sinergias: a marca de Exposto soma com Flecha Marcadora/Maldição Definhante (debuffs de dano recebido não
  empilham no %, mas a duração mais longa vence — documentar na implementação).
- Fonte: Cinza de Guerra — drop do **Andarilho Partido elite** (Arquipélago) ou do guardião de dungeon "Cripta de
  Neve" (0.11).
- Balanço: dano por hit menor que `giro_lamina` (sem área), mas cria abertura de dano em grupo —椅complementa.

**2. Lâmina do Vendaval** (`lamina_vendaval`)
- Req: FOR 10, DES 14 · ST 32, cd 14 s · Base 7× arma
- Mecânica: 3 cortes rapidíssimos em arco alternado (esquerda-direita-esquerda) avançando 1 bloco cada, ignorando
  a janela normal do combo (não quebra o combo atual). Cada corte dá 0,6× dano da arma; o 3º quebra postura +10.
  Pensado como "Ashes of War" de pressão constante, estilo armas duplas.
- Animação: reaproveita `s_c1`→`s_c2`→`s_c3` tocados em sequência acelerada (0,22 s cada) via `playAct` 3x
  seguidas com `system.runTimeout` — nenhum clipe novo.
- VFX: a cada corte, `fendas:streak` (cor `COL.vento`, direção do corte) + `fendas:streak` branco fino por cima;
  rastro de `fendas:drift` (vento) ficando entre os 3 golpes; no 3º, `fendas:ring` pequeno (`COL.vento`, radius 1.6).
- Som: `mob.breeze.wind_burst` baixo (0.4) a cada corte, `item.trident.riptide_1` no avanço.
- Telegraph: nenhum. Sinergia: encadeia bem com Investida Brutal (quebra postura residual).
- Fonte: Pergaminho — Mestre de Técnicas de **Vau de Pedra** (Herdeiros), rep tier 2 ("Confiável").
- Balanço: DPS maior que o combo padrão mas custa stamina alta de uma vez — pune spam, recompensa timing.

**3. Fio da Execução** (`fio_execucao`)
- Req: FOR 14, DES 14 · ST 36, cd 16 s · Base 9× arma
- Mecânica: finalizador consome TODA a postura acumulada do alvo (se ele já estiver com +50% de postura marcada,
  dobra o dano). Se o alvo estiver abaixo de 25% de vida, é execução instantânea (kill garantido em mobs comuns,
  dano 2,5× em elites/bosses). Equivalente de espada à "Execução" do Assassino, mas sem exigir furtividade — exige
  controle de postura em grupo.
- Animação: `s_fin` com hold mais longo (adicionar 6 ticks de hold no impacto — já suportado por `blade_paths`).
- VFX: núcleo `fendas:glow` branco (size 1.2) no ponto de impacto + `fendas:burst` `COL.sangue` grande (30, speed 7)
  + `fendas:ring` vermelho duplo (1.6 e 3.2) + screen-adjacent `flash(dim, pos, 15, 4)`.
- Som: `random.explode` (0.3, pitch 2.0) + `mob.irongolem.hit`.
- Sinergias: combo perfeito com Pisotão/Palma Trovejante (quebram postura antes).
- Fonte: Cinza de Guerra — drop da **Zéfira** (chance baixa, item lendário de treino) ou guardião "Castelo em
  Ruínas" (0.11).
- Balanço: alto risco/alto retorno; sem quebra de postura prévia o dano é só 1×, então não é um "I win button".

### Machado (axe · escala FOR B / DES E)

**4. Fúria do Lenhador** (`furia_lenhador`)
- Req: FOR 12 · ST 30, cd 12 s · Base 8× arma
- Mecânica: 2 golpes largos em X; cada golpe acertado reduz a recarga em 1 s (máx 4 s) — recompensa acertar em
  grupo (vários inimigos = várias reduções). Dano em área 2,8 blocos.
- Animação: novo clipe `a_cross` (0,8 s): dois arcos diagonais cruzados, machado alto, passo largo entre eles.
- VFX: `fendas:streak` laranja-avermelhado (`COL.sangue` core + `COL.fogo` halo) formando um X visível; no 2º
  golpe, `fendas:shards` marrom/cinza (lascas de madeira/osso, 16, speed 5).
- Som: `random.anvil_land` (pitch 0.8) no 1º, `mob.ravager.roar` baixo no 2º.
- Sinergia: ideal contra grupos — Guerreiro/Forjado tank the crowd, Fúria limpa.
- Fonte: Pergaminho — Mestre de **Oficina de Cobre Viva** (Forjados), rep tier 1.

**5. Golpe Racha-Escudo** (`racha_escudo`)
- Req: FOR 16 · ST 34, cd 14 s · Base 10× arma
- Mecânica: golpe único e pesado que ignora 50% da "postura" do alvo de forma súbita (pulo direto pra stagger
  parcial) e quebra bloqueios/aparos vanilla do alvo (cancela `minecraft:shield` do oponente — só PvE/afixo).
  Pensado para Sentinelas e elites com escudo do Arquipélago/Overworld.
- Animação: `a_heavy` com windup estendido (+4 ticks antes do hit) — telegrafado de propósito.
- VFX: telegraph de 0,5 s (`fendas:alert` vermelho fraco sobre o machado erguido) + no impacto `fendas:crack`
  (NOVA) `COL.cobre`→branco saindo do ponto de impacto + `fendas:burst` branco.
- Som: aviso `random.anvil_land` (pitch 0.5, volume baixo) no windup; impacto `mace.heavy_smash_ground`.
- Telegraph: sim (ver acima) — é a única técnica de arma com telegraph, pensado pra ser "legível" em boss fights.
- Fonte: Cinza de Guerra — drop do **Sentinela de Pedra elite** (Arquipélago) ou mini-chefe "Forte de Bandidos".

**6. Giro Sangrento** (`giro_sangrento`)
- Req: FOR 14, VIG 10 · ST 30, cd 14 s · Base 7× arma
- Mecânica: como Giro da Lâmina mas aplica Sangramento (perde 1,5 dano/s por 4 s, empilha até 3×) em vez de
  empurrar; cura você em 10% do dano total causado pelo giro (sinergia com Vigor do machado como "arma de sustain").
- Animação: reaproveita `a_c1`→`a_c2` em loop de 360° (2 chamadas) — sem clipe novo.
- VFX: `fendas:streak` vermelho escuro ao redor + `fendas:shards` vermelhos pequenos "pingando" do arco.
- Som: `mob.wolf.growl` baixo contínuo + `random.anvil_land` leve a cada volta.
- Fonte: Pergaminho — Mestre de **Acampamento da Pele-Mãe** (Mudapele), rep tier 2.

### Maça (mace · escala FOR A)

**7. Fenda Terrestre** (`fenda_terrestre`)
- Req: FOR 18 · ST 40, cd 18 s · Base 9× arma
- Mecânica: upgrade temático do Pisotão: em vez de um anel, abre 3 fissuras retas que se espalham do jogador em
  direções aleatórias (ou na direção do alvo travado, se houver) até 6 blocos, cada uma causando dano e Lentidão
  II a quem pisar nela nos próximos 1,5 s (a fissura "fica" queimando o chão por um instante).
- Animação: `slam` (existente) com hold maior.
- VFX: 3× `line()` (helper existente) desenhando `fendas:crack` (NOVA) a cada 0,3 blocos ao longo de cada fissura,
  cor cobre→branco; no fim de cada fissura, `fendas:burst` cobre (16, speed 4); no impacto central,
  `fendas:ring` triplo (como Pisotão) + `fendas:shards` cinza.
- Som: `mace.heavy_smash_ground` + `random.explode` (pitch 0.6).
- Luz: `flash(dim, pos, 13, 4)` no impacto central.
- Sinergia: ótimo setup pra Giro da Lâmina/Investida (área lenta = alvo preso).
- Fonte: Cinza de Guerra — drop do mini-chefe do **"Mina de Deserto"** (dungeon 0.11, tema maça/terremoto).

**8. Martelo Celestial** (`martelo_celestial`)
- Req: FOR 20, FE 6 · ST 45, cd 22 s · Base 12× arma
- Mecânica: salto curto (0,6 s no ar, como um mini-dash vertical) seguido de impacto no chão com dano em área
  5 blocos + Atordoamento 1 s em quem estiver a até 3 blocos (atordoamento de verdade via `addPostureExt` +
  lentidão alta). O maior dano de área entre as técnicas de arma — contrapeso: windup visível e sem mobilidade.
- Animação: novo clipe `m_leap` (subida rápida, maça erguida sobre a cabeça) seguido de `slam`.
- VFX: no ar, `fendas:glow` dourado crescendo na maça; na queda, coluna `fendas:column` dourada do chão até o
  jogador + no impacto `fendas:ring` dourado triplo + `fendas:twinkle` espalhando + `fendas:crack` (NOVA) dourada.
- Som: `beacon.power` curto na subida, `random.explode` (pitch 0.5) + `mace.heavy_smash_ground` no impacto.
- Telegraph: a subida de 0,6s já é o telegraph (visível de longe).
- Fonte: Pergaminho — Mestre do **Santuário/Templo do Mago Abandonado** (torre rara, 0.11), rep alta.

### Lança (spear · escala DES B / FOR D)

**9. Investida Perfurante** (`investida_perfurante`)
- Req: DES 12, FOR 8 · ST 28, cd 12 s · Base 8× arma
- Mecânica: como Investida Brutal mas em linha mais longa (8 blocos) e estreita (1,2 de largura), perfurando (não
  para no 1º alvo — ótimo contra fileiras). Aplica Sangramento leve em vez de empurrar forte (lança não é arma de
  controle, é de alcance/pressão).
- Animação: reaproveita `dash` + novo clipe curto `sp_thrust` no fim (estocada final).
- VFX: `fendas:streak` ciano claro (`COL.vento` tint) alongado na trajetória + `fendas:mote` seguindo atrás (rastro
  fino, não denso) + no fim, `fendas:burst` branco.
- Som: `item.trident.riptide_1` no avanço.
- Fonte: Pergaminho — Mestre dos **Postos do Alto Vento** (Ventanos), rep tier 1.

**10. Lança-Gancho** (`lanca_gancho`)
- Req: DES 14 · ST 24, cd 14 s · Base 5× arma (dano baixo — é utilidade/mobilidade)
- Mecânica: arremessa a lança (visual) até o alvo travado (ou ponto mirado, até 10 blocos); se acertar um
  INIMIGO, puxa ele até você (ótimo pra tirar arqueiro/mago da distância seguros); se mirar um PONTO sólido
  (parede/teto), puxa VOCÊ até lá (grappling hook, útil nas ilhas do Arquipélago e dungeons verticais).
- Animação: `sp_c1` adaptado (arremesso) + `dash` curto na chegada.
- VFX: NOVA `fendas:chain` ao longo da trajetória (cobre/prata) entre jogador e alvo/ponto; no impacto,
  `fendas:burst` cobre + `fendas:glow` branco pequeno.
- Som: `item.trident.throw` no arremesso, `item.trident.return` + `random.anvil_land` leve na chegada.
- Sinergia: puxar um inimigo pra perto de um Guerreiro/Monge é combo de grupo claro.
- Fonte: Cinza de Guerra — drop do guardião da **"Ruínas do Guardião"** (Arquipélago, templo) — temático.
- Balanço: dano propositalmente baixo; o valor é posicionamento, não DPS.

**11. Dança das Pontas** (`danca_pontas`)
- Req: DES 18 · ST 30, cd 16 s · Base 6× arma (hits múltiplos)
- Mecânica: 5 estocadas curtíssimas em 1 s nos inimigos mais próximos em 3,5 blocos (até 3 alvos diferentes,
  prioriza quem está mais perto); cada estocada é 0,5× dano mas 5 delas em multi-alvo superam qualquer golpe único.
- Animação: `sp_c1`/`sp_c2`/`sp_c3` disparados em sequência rápida (0,18 s cada) sem precisar de clipe novo.
- VFX: a cada estocada, `fendas:streak` branco curto + `fendas:mote` ciano; acumula `fendas:twinkle` no alvo
  atingido 3×+ (marca visual de "alvo favorito").
- Som: `item.trident.riptide_1` rápido 5×, pitch subindo a cada acerto.
- Fonte: Pergaminho — Mestre de **Clareira do Orvalho Eterno** (Feéricos), rep tier 2.

### Arco/besta (bow · escala DES B)

**12. Flecha Perfurante** (`flecha_perfurante`)
- Req: DES 14 · ST 24, cd 10 s · Base 5× arma
- Mecânica: a próxima flecha atravessa todos os inimigos numa linha e cada um além do 1º recebe +20% de dano
  (recompensa alinhar vários alvos — contraste com Saraivada, que é leque largo de alvo único).
- Animação: reaproveita `volley` (puxada mais lenta e precisa, sem leque).
- VFX: `fendas:streak` dourado fino alongado (maior que o padrão de flecha normal) + `fendas:twinkle` em cada
  alvo atravessado.
- Som: `random.bow` (pitch 1.6, "disparo carregado").
- Fonte: Pergaminho — Mestre de **Enclave das Torres Baixas** (Shadar-kai), rep tier 1.

**13. Rede de Contenção** (`rede_contencao`)
- Req: DES 10 · ST 26, cd 16 s · Base 2× arma (quase sem dano — é controle)
- Mecânica: dispara um projétil que explode numa teia ao acertar o chão/alvo: área de 2,5 blocos com Lentidão III
  por 4 s e sem poder pular (emula "enraizar"). Ferramenta de controle de grupo pra arqueiro, equivalente a um CC
  que ele não tinha.
- Animação: `volley` padrão.
- VFX: no impacto, NOVA `fendas:web` espalhando (8–10 chamadas em círculo) `COL.vento`/cinza translúcido +
  `fendas:mist` leve por cima pra "encorpar".
- Som: `random.bow` no disparo, `block.cobweb.place`-like (`random.fizz`) no impacto.
- Fonte: Cinza de Guerra — drop da **Colmeia-Viva/Rainha de Mel Cristal** (Arquipélago, temática de teia/favo).

**14. Salva Ígnea** (`salva_ignea`)
- Req: DES 16, INT 4 · ST 38, cd 18 s · Base 4× arma por flecha (3 flechas)
- Mecânica: 3 flechas em sequência que incendeiam uma área (cada uma soma +1 s de fogo no alvo, até 4 s); upgrade
  temático de "Chama" nativo, pensado pro arqueiro que foi atrás de um pouco de INT (sinergia com Feiticeiro de
  grupo: queimar junto da Sobrecarga do Feiticeiro soma dano de fogo).
- Animação: `volley` 3× em sequência rápida.
- VFX: `fendas:flame` na ponta da flecha (viagem) + no impacto `fendas:embers` + `fendas:smoke` leve.
- Som: `mob.blaze.shoot` (0.5) no disparo, `fire.ignite` no impacto.
- Fonte: Pergaminho — Mestre do **"Templo da Selva"** (dungeon de bioma, 0.11).

### Punhos (fists · escala DES B / FOR D — ataque desarmado, só no Emblema)

**15. Punho Sísmico** (`punho_sismico`)
- Req: DES 12, FOR 10 · ST 28, cd 12 s · Base 7× arma
- Mecânica: soco no chão (não precisa de alvo direto) que cria uma onda curta (2,5 blocos) e dá um pequeno salto
  pra trás em você (abre espaço — útil pro Monge, que é frágil).
- Animação: `palm` adaptado (mais baixo, direcionado ao chão) — ou novo clipe `f_slam` curto (0,4 s).
- VFX: `fendas:ring` marrom/cinza + `fendas:dust`-like via `fendas:smoke` rasante + `fendas:shards` pequenos.
- Som: `mace.heavy_smash_ground` (pitch 1.3, mais agudo/leve que a versão de maça).
- Fonte: Pergaminho — Mestre de **Enclave das Torres Baixas** ou kit padrão do Monge em rota alternativa.

**16. Combo das Cem Mãos** (`combo_cem_maos`)
- Req: DES 16 · ST 10 por golpe (canal), cd 10 s após soltar · Base 0,8× arma por golpe (até 6 golpes = 4,8×)
- Mecânica: canaliza enquanto segura o botão (até 6 golpes automáticos rápidos, 0,15 s cada) — primeira habilidade
  do catálogo com input sustentado (reaproveitando o padrão de "segurar = repetir" do combo, não o `castSelected`
  de disparo único; implementação: ao ativar, agenda os 6 golpes com `system.runTimeout` cancelável se o jogador
  sofrer dano ou soltar agachar). Último golpe quebra postura.
- Animação: `f_c1`/`f_c2`/`f_c3` alternados em loop acelerado.
- VFX: a cada golpe, `fendas:streak` branco curtíssimo na direção do punho; no 6º, `fendas:burst` branco grande.
- Som: `mob.irongolem.hit` rápido, pitch alternando 1.0/1.3.
- Fonte: Cinza de Guerra — drop do mini-chefe **"Zangão Celestial"** (Arquipélago) ou do boss de dungeon "Templo".

**17. Palma do Vazio** (`palma_vazio`)
- Req: DES 18, FOL 14 · ST 32, cd 16 s · Base 9× arma
- Mecânica: variante da Palma Trovejante que, em vez de empurrar, **puxa** o alvo pra você e cancela o impulso de
  queda dele por 1 s — pensado pro Arquipélago (puxar um inimigo da beira de uma ilha pra dentro = matar o próprio
  risco de queda dele vira vantagem sua: ele fica preso no ar e "pousa" ao seu lado atordoado).
- Animação: `palm` com direção invertida.
- VFX: `fendas:orb` roxo-azulado (`COL.alma`) no ponto de impacto + `fendas:ring` invertido (partículas convergindo
  em vez de espalhando — usar `converge` em vez de `burst`) + `fendas:bolt` leve.
- Som: `mob.endermen.portal` curto + `mob.irongolem.hit`.
- Fonte: Pergaminho — Mestre de vila Feérico ou Ventano (puxão = tema de ambos), rep tier 2.

### Tridente (trident · escala DES C / FÉ D) — bônus, "nativeUse" (sneak+use)

**18. Maré Cortante** (`mare_cortante`)
- Req: DES 14, FE 6 · ST 30, cd 14 s · Base 7× arma
- Mecânica: giro com dano em área (como Giro da Lâmina) que também aplica uma mini-onda empurrando inimigos pra
  longe da água (ou pra cima, se em terra) — tridente é a única arma "anfíbia" do jogo, então o efeito muda:
  debaixo d'água dá Velocidade de natação II por 3 s a você.
- Animação: `t_c1`/`t_c2` em giro — sem clipe novo.
- VFX: `fendas:mote` azul-claro (`COL.alma`) + `fendas:mist` leve + `fendas:ring` ciano.
- Som: `item.trident.riptide_1`/`riptide_2`.
- Fonte: Pergaminho — Mestre de rota costeira (reaproveitar NPC Ventano/Herdeiro junto ao mar).

**19. Arpão de Caça** (`arpao_caca`)
- Req: DES 16 · ST 26, cd 12 s · Base 6× arma (hit) — função dupla com Lança-Gancho mas focada em dano e sem puxar
- Mecânica: arremesso perfurante que, ao acertar, cria uma "marca de sangue" no alvo: seu próximo golpe de tridente
  nesse alvo (até 4 s) causa +40% de dano (combo arremesso→ataque, estilo "harpoon then reel").
- Animação: `t_c1` adaptado pro arremesso.
- VFX: `fendas:streak` vermelho na trajetória + `fendas:wisp` vermelho no alvo marcado (persiste).
- Som: `item.trident.throw`, `item.trident.hit`.
- Fonte: Cinza de Guerra — drop de um mini-chefe de bioma aquático/costeiro (ex.: dungeon "Abismo" quando existir;
  por ora, drop raro do boss Zéfira pelo tema "tempestade do mar").

---

## §2. Feitiços (cajado · INT)

**20. Míssil Glacial Triplo** (`missil_glacial_triplo`)
- Req: INT 14 · MP 28, cd 8 s · Base 6× potência por projétil (3 projéteis)
- Mecânica: 3 projéteis de gelo pequenos e rápidos em leque estreito (reaproveita a geometria de leque da
  Saraivada, mas 3 em vez de 5 e mais estreito), cada um aplica Lentidão I curta. Pensado como o "spam spell"
  eficiente do Mago (baixo custo, baixo cd), equivalente em função à Orbe mas sem homing/explosão.
- Animação: `cast_forward`.
- VFX: por projétil, `fendas:streak` azul-gelo fino + `fendas:flakes` esparsas; no impacto `fendas:shards` gelo
  pequeno.
- Som: `mob.player.hurt_freeze` (0.3) por disparo.
- Fonte: Pergaminho — Mestre de **Torre de Mago Abandonada**, rep baixa (é o feitiço "básico" novo).

**21. Pele Arcana** (`pele_arcana`)
- Req: INT 16 · MP 20 (canal 4 s, drena enquanto ativo), cd 20 s · base 0
- Mecânica: escudo que converte 50% do dano recebido em consumo de mana em vez de vida (enquanto houver mana);
  versão "feitiço" da Pele de Mana do Feiticeiro mas disponível pra qualquer um com cajado, custo mais alto e sem
  o bônus de Sobrecarga.
- Animação: `channel` sustentado (aura visível em volta do corpo).
- VFX: `fendas:glow` roxo-claro (`COL.arcanoClaro`) envolvendo o corpo (camada fina, raio 1,1) + `fendas:twinkle`
  esparsas orbitando.
- Som: `beacon.power` (loop baixo enquanto ativo).
- Fonte: Pergaminho — Mestre de **Enclave das Torres Baixas** (Shadar-kai), rep tier 3.

**22. Lâminas Flutuantes** (`laminas_flutuantes`)
- Req: INT 18 · MP 35, cd 14 s · Base 5× potência por lâmina (3 lâminas, dano ao longo de 4 s)
- Mecânica: invoca 3 lâminas espectrais que orbitam você 4 s e disparam sozinhas contra o inimigo mais próximo do
  seu alvo travado (ataque automático leve, tipo "magic missile" clássico de RPG) — dá ao Mago algo pra fazer
  enquanto reposiciona.
- Animação: `cast_raise`.
- VFX: 3× `fendas:orb` roxo pequeno orbitando (ângulo dividido, como os orbes de Sobrecarga) + rastro `fendas:mote`;
  no disparo de cada uma, `fendas:streak` roxo fino + no impacto `fendas:burst` roxo pequeno.
- Som: `mob.evocation_illager.cast_spell` na invocação, `mob.vex.hurt` em cada impacto.
- Fonte: Cinza de Guerra (sim, feitiços também podem ter versão "gravável" num cajado-lendário no roadmap) OU
  Pergaminho — Mestre da Torre de Mago, rep alta.

**23. Prisão de Gelo** (`prisao_gelo`)
- Req: INT 20 · MP 30, cd 16 s · Base 0 (controle puro)
- Mecânica: congela um alvo único por 2,5 s (imóvel, não pode agir) — stun forte de alvo único, contrapeso: não
  funciona em elites/bosses (reduz pra Lentidão III + 30% dano recebido nesses casos, pra não quebrar fights).
- Animação: `cast_forward`.
- VFX: `fendas:mist` gelo denso ao redor do alvo + "casca" visual via `fendas:shards` estáticos (parados,
  reaproveitando vida curta repetida) + `fendas:glow` azul-claro cobrindo o alvo.
- Som: `random.glass` (pitch 0.6, "estalo de gelo").
- Sinergia: abertura perfeita pra golpes pesados/execuções do grupo.
- Fonte: Pergaminho — Mestre da Torre de Mago, rep máxima.

**24. Espelho Arcano** (`espelho_arcano`)
- Req: INT 22 · MP 25, cd 24 s · Base 0
- Mecânica: por 3 s, o próximo ataque mágico recebido é refletido de volta no atacante (50% do dano). Contador
  pensado pra duelos contra magos/arqueiros Nomeados e pra fases de boss com ataque mágico telegrafado.
- Animação: `cast_raise` curto.
- VFX: `fendas:glow` branco fino em anel na frente do corpo (como um "escudo de espelho") + `fendas:twinkle`
  cintilando na borda.
- Som: `item.shield.block` (pitch 1.4).
- Fonte: Pergaminho — Mestre da Torre de Mago, rep tier 2.

**25. Explosão Estelar** (`explosao_estelar`)
- Req: INT 26 · MP 55, cd 28 s · Base 16× potência
- Mecânica: puxa todos os inimigos num raio de 4 blocos pro centro por 0,8 s (como o Olho do Furacão da Zéfira,
  mas em escala de jogador) e então explode — agrupa e estoura, ótimo contra multidões de expedição.
- Animação: `cast_raise` com hold mais longo (1 s extra de canal visível).
- VFX: fase de puxão: `fendas:converge` roxo grande (radius 4) + `fendas:spiral`; explosão: `fendas:glow` branco
  grande seguido de `fendas:glow` roxo, `fendas:burst` 60 partículas, `fendas:ring` duplo, `fendas:runes` ao redor.
- Som: `mob.evocation_illager.cast_spell` + `random.explode` (pitch 0.9).
- Fonte: Cinza de Guerra — drop de um mini-chefe de dungeon "alta magia" (torre de mago).

**26. Clone Espectral** (`clone_espectral`)
- Req: INT 16, DES 8 · MP 24, cd 30 s · Base 0
- Mecânica: cria uma cópia ilusória sua no lugar onde você estava, que fica 4 s "atacando" (só efeito visual,
  distrai a IA dos mobs comuns — eles tentam atacar o clone) enquanto você pode se mover livremente. Ferramenta de
  escape/engano, não dano.
- Animação: `teleporte` (reaproveitado — o clone nasce onde o cajado aponta) + o próprio jogador fica brevemente
  semi-transparente (`addEffect("invisibility", ..., showParticles:false)` por 0,3 s = "flicker" de saída).
- VFX: `fendas:smoke` roxo leve na formação + `fendas:glow` roxo fraco no clone (pra diferenciar sutilmente) +
  `fendas:mote` espalhando quando o clone "estoura" no fim do efeito.
- Som: `mob.endermen.portal` suave.
- Fonte: Pergaminho — Mestre da Torre de Mago, rep tier 1.

**27. Orbe Gêmea** (`orbe_gemea`)
- Req: INT 18 · MP 34, cd 10 s · Base 6× potência por orbe (2 orbes)
- Mecânica: como a Orbe Arcana mas dispara 2 ao mesmo tempo em leque curto de 10°, cada uma teleguiada
  independentemente — mais DPS sustentado por mana gasta que a Orbe original, mas sem o bônus de 3+ alvos do Mago.
- Animação: `cast_forward`.
- VFX: idêntico à Orbe original (reaproveita a receita em camadas: `glow`+`orb`+`twinkle`+`mote`+`runes`), só
  duplicado nas duas trajetórias.
- Som: `mob.evocation_illager.cast_spell` ×2 rápido.
- Fonte: Pergaminho — Mestre da Torre de Mago, rep baixa (feitiço "econômico" de dano).

---

## §3. Milagres (selo · FÉ)

**28. Mão que Cura** (`mao_cura`)
- Req: FÉ 10 · MP 20, cd 10 s · Base 5× potência (cura single-target, sem remover debuff)
- Mecânica: cura de alvo único mais barata e rápida que Luz Restauradora (que é em área e mais cara) — Paladino/
  Druida ganham uma opção de "cura de emergência" barata pra 1 aliado crítico.
- Animação: `cast_raise` curto.
- VFX: `fendas:column` dourada fina no alvo + `fendas:mote` subindo.
- Som: `random.orb` (pitch 1.2).
- Fonte: Pergaminho — Mestre de vila com NPC Mestre (qualquer vila com tier de milagre), rep baixa.

**29. Punho da Fé** (`punho_fe`)
- Req: FÉ 14 · MP 24, cd 12 s · Base 8× potência
- Mecânica: soco sagrado corpo a corpo (equivalente da Palma Trovejante pra quem usa selo) que também cura você em
  30% do dano causado — dá ao Paladino/Bruxo uma opção de sustain corpo a corpo sem precisar de arma de sustain.
- Animação: `palm` com cor dourada.
- VFX: `fendas:orb` dourado no impacto + `fendas:ring` dourado + `fendas:twinkle` subindo do alvo pro jogador
  (sugerindo a cura voltando — rastro inverso curto).
- Som: `random.orb` + `mob.irongolem.hit`.
- Fonte: Pergaminho — Mestre de vila, rep tier 2.

**30. Círculo de Purificação** (`circulo_purificacao`)
- Req: FÉ 16 · MP 30, cd 18 s · Base 0
- Mecânica: área de 4 blocos por 6 s que remove TODOS os debuffs negativos dos aliados que entrarem (não só
  veneno/wither como a Luz) e aplica Resistência ao Fogo por 10 s — upgrade de utilidade de Bosque Vivo mas sem
  Regeneração (é anti-debuff, não cura contínua — escolha entre as duas no kit do suporte).
- Animação: `slam`.
- VFX: `fendas:circle` dourado + `fendas:runes` girando na borda + `fendas:twinkle` constante dentro da área.
- Som: `beacon.power` sustentado.
- Fonte: Pergaminho — Mestre de vila, rep tier 2.

**31. Fogo do Juízo** (`fogo_juizo`)
- Req: FÉ 20, INT 6 · MP 40, cd 16 s · Base 10× potência (feixe contínuo 1,5 s)
- Mecânica: feixe sustentado (canalizado, cancela se o jogador se mover) na linha do alvo travado, dano por tick
  por 1,5 s (~3 ticks de dano) — primeiro uso real da NOVA `fendas:beam`. Upgrade de Dreno de Alma mas sem roubar
  vida, com dano bruto maior e alcance menor (10 blocos).
- Animação: `channel` sustentado (braço estendido na direção do alvo, selo brilhando).
- VFX: NOVA `fendas:beam` dourado-branco contínuo do selo até o alvo + `fendas:embers` subindo ao longo do feixe +
  no alvo, `fendas:burst` dourado repetido a cada tick.
- Som: `ambient.weather.thunder` baixo contínuo + `beacon.activate` no início.
- Luz: `lightAt` ao longo do feixe (como a Lança de Raios).
- Fonte: Cinza de Guerra — drop do guardião de **"Castelo em Ruínas"** (0.11) — temático de juízo/realeza caída.

**32. Grito de Guerra Sagrado** (`grito_guerra_sagrado`)
- Req: FÉ 18 · MP 35, cd 22 s · Base 0
- Mecânica: versão de selo do Brado de Guerra, mas em vez de Força/Resistência dá Força II + Velocidade I aos
  aliados (6 s) e Cegueira (não Fraqueza) aos inimigos em 8 blocos — Paladino ganha um "buff de grupo" ofensivo de
  verdade, separado da cura.
- Animação: `roar`.
- VFX: `fendas:ring` dourado grande + `fendas:column` em cada aliado + `fendas:runes` ao redor dos inimigos
  cegados (indicando o debuff visualmente pros outros jogadores).
- Som: `beacon.power` + `mob.ravager.roar` (pitch mais agudo que o do Guerreiro, pra diferenciar).
- Fonte: Pergaminho — Mestre de vila, rep tier 3.

**33. Anjo Guardião** (`anjo_guardiao`)
- Req: FÉ 24 · MP 50, cd 40 s · Base 0
- Mecânica: marca um aliado (ou você) por 8 s: se ele cair pra 0 de vida nesse período, sobrevive com 1 de vida e
  Resistência II por 3 s uma única vez (não empilha com Totem da Imortalidade — se ambos existirem, o jogo usa o
  que acionar primeiro). Antecipação de "Ressurreição" do Paladino, mas preventivo em vez de reativo.
- Animação: `cast_raise`.
- VFX: `fendas:twinkle` orbitando o aliado marcado (asinha sutil, reaproveitando `feathers` brancas esparsas) por
  toda a duração; se acionar, `fendas:glow` branco grande + `fendas:ring` dourado + `flash(dim,pos,15,8)`.
- Som: no acionamento, `random.levelup`-like (`beacon.power` pitch 2.0).
- Fonte: Pergaminho — Mestre de vila, rep MÁXIMA (milagre "capstone").

**34. Correntes da Penitência** (`correntes_penitencia`)
- Req: FÉ 18, INT 4 · MP 28, cd 14 s · Base 7× potência
- Mecânica: prende um alvo no lugar por 2 s (não pode se mover, mas pode atacar/ser atacado — root, não stun) e
  causa dano ao longo da duração; usa a NOVA `fendas:chain`, tema "punição divina" prendendo o pecador.
- Animação: `cast_forward`.
- VFX: 2–3× `fendas:chain` dourada/cinza saindo do chão ao redor do alvo e prendendo seus pés (ponta fixa no chão,
  ponta no alvo) + `fendas:burst` dourado no momento da prisão.
- Som: `respawn_anchor.charge`-like (grave) no acionamento.
- Fonte: Pergaminho — Mestre de vila, rep tier 2.

**35. Santuário Móvel** (`santuario_movel`)
- Req: FÉ 22 · MP 45, cd 30 s · Base 0
- Mecânica: cria uma "fogueira" temporária (como as salas de Descanso das expedições) por 10 s: qualquer aliado
  que ficar parado nela por 2 s regenera stamina/mana ao dobro da taxa normal. Suporte de sustain pra runs longas
  de expedição/dungeon (não é pensado pra combate ativo).
- Animação: `slam`.
- VFX: `fendas:circle` dourado parado + `fendas:embers` subindo do centro (como uma fogueira) + `fendas:mote`
  dourado constante.
- Som: `block.fire.ambient`-like (crepitar, usar `fire.ignite` uma vez + loop silencioso).
- Fonte: Pergaminho — Mestre de vila, rep tier 3.

---

## §4. Encantamentos (cajado OU selo · INT+FÉ)

**36. Selo de Vínculo** (`selo_vinculo`)
- Req: INT 10, FÉ 10 · MP 30, cd 20 s · Base 0
- Mecânica: liga você a um aliado por 10 s: 20% da cura que você recebe também cura ele, e 20% do dano que ele
  sofre é compartilhado com você (split de dano real, não cosmético) — ferramenta de duo pensada pra 2 jogadores
  carregando o peso de um boss.
- Animação: `cast_raise`.
- VFX: `fendas:chain` (NOVA) fina e luminosa entre os dois jogadores, pulsando (`fendas:twinkle` percorrendo a
  linha a cada 1 s) — cor mistura `COL.sagrado`+`COL.arcano` (metade cada, dois "fios" paralelos).
- Som: `random.orb` suave.
- Fonte: Pergaminho — Mestre de vila (qualquer uma com NPC de encantamento), rep tier 3.

**37. Nova Arcana** (`nova_arcana`)
- Req: INT 16, FÉ 8 · MP 45, cd 24 s · Base 12× potência
- Mecânica: explosão em área (5 blocos) que causa metade do dano como mágico (INT) e metade como sagrado (FÉ) —
  bate em tudo mas principalmente mortos-vivos (bônus 50% igual Julgamento). Serve de "mata-tudo" híbrido pros
  dois tipos de catalisador.
- Animação: `roar` adaptado (ambas as mãos erguidas).
- VFX: duas camadas de explosão sobrepostas: `fendas:glow` arcano + `fendas:glow` sagrado, `fendas:burst` dupla
  cor, `fendas:ring` duplo (um de cada cor, raios diferentes).
- Som: `random.explode` + `beacon.power` sobrepostos.
- Fonte: Cinza de Guerra — drop de um boss híbrido (reservar pro boss do Reino II, 0.12) ou Pergaminho de Mestre
  raro (vila com NPC "Oráculo" avançado).

**38. Marca do Destino** (`marca_destino`)
- Req: INT 12, FÉ 12 · MP 22, cd 10 s · Base 0
- Mecânica: marca um alvo por 10 s: a PRÓXIMA habilidade (de qualquer escola, sua ou de aliado) que acertar esse
  alvo causa +25% de dano e consome a marca. Pensado pra times organizarem "quem solta o grande golpe" — sinergia
  de grupo pura, parecido com Flecha Marcadora/Maldição mas de qualquer classe/escola.
- Animação: `cast_forward`.
- VFX: `fendas:runes` girando lentamente sobre a cabeça do alvo (glifo visível, raio 0,4) — única habilidade com
  um indicador persistente simples e discreto o suficiente pra não poluir a tela em boss fights.
- Som: `random.orb` curto.
- Fonte: Pergaminho — Mestre de vila, rep tier 1 (barato de propósito — é pra ser usado toda luta).

**39. Rachadura Dimensional** (`rachadura_dimensional`)
- Req: INT 20, FÉ 14 · MP 60, cd 40 s · Base 0
- Mecânica: abre uma fenda instável por 2 s que teleporta você E até 2 aliados próximos (6 blocos) para o ponto
  mirado (até 20 blocos, ou até o alvo travado) — "flash" de grupo, extremamente situacional (fugir de uma arena,
  reposicionar num pilar da Zéfira a tempo).
- Animação: `cast_raise` com canal mais longo (a mágica mais cara do catálogo, justifica um ritual maior).
- VFX: `fendas:converge` roxo+dourado grande na origem, `fendas:sigil` dupla cor no destino, `fendas:smoke` leve
  na saída de cada jogador.
- Som: `mob.endermen.portal` grave, `beacon.power` sobreposto.
- Fonte: Cinza de Guerra — drop ÚNICO da Zéfira (item de assinatura, equivalente em raridade ao Cajado da
  Ventania).
- Balanço: cd de 40s e custo altíssimo de mana — é utilidade de boss fight, não repetível em combate comum.

**40. Véu Duplo** (`veu_duplo`)
- Req: INT 14, FÉ 10 · MP 26, cd 18 s · Base 0
- Mecânica: por 4 s, você fica Invisível (como Passo Sombrio) MAS continua podendo lançar magias sem quebrar a
  invisibilidade (ao contrário do normal, onde atacar cancela invisibilidade vanilla — via
  `addEffect(..., showParticles:false)` reaplicado a cada cast). Dá ao Bruxo/Mago uma janela de hit-and-run mágico.
- Animação: `cast_forward` com o jogador semitransparente.
- VFX: `fendas:smoke` roxo leve na ativação + `fendas:wisp` esparsos durante a duração (sutil, pra não estragar a
  própria invisibilidade do jogador).
- Som: `mob.endermen.portal` curto.
- Fonte: Pergaminho — Mestre de vila Shadar-kai (tema de sombra/encanto combinado), rep tier 2.

---

## §5. Habilidade racial extra (uma por raça, além da já existente)

Todas usam o item **Emblema** (igual as raciais atuais) e entram no handSet `emblema`.

**41. Herdeiro — Fôlego da Caravana** (`folego_caravana`)
- Racial · ST 0, MP 0 (grátis, cd 60 s) · Base 0
- Mecânica: por 5 s, você e os 2 aliados mais próximos ganham +20% de resistência a exaustão (gastam 20% menos
  stamina em qualquer ação) — reforça a fantasia "versátil, sobrevive em grupo" do Herdeiro sem pisar no papel de
  ninguém.
- Animação: `roar` curto e discreto (gesto de "força, pessoal!").
- VFX: `fendas:mote` marrom-dourado saindo do jogador em direção aos 2 aliados (linha curta, `line()` com
  `fendas:mote` espaçado) + `fendas:ring` pequeno em cada aliado marcado.
- Som: `mob.allay.item_given` (pitch 0.8, "palmada nas costas").
- Fonte: Kit racial — desbloqueada junto com a raça (não precisa pergaminho, é um "2º talento" de raça).

**42. Shadar-kai — Corte do Véu** (`corte_veu`)
- Racial · ST 22, cd 16 s · Base 6× potência própria (FOR/DES curva padrão)
- Mecânica: um corte curto que, se acertar, deixa uma "sombra gêmea" no lugar onde o alvo estava 0,5 s atrás — a
  sombra ataca de novo sozinha 0,4 s depois (eco de dano, tema "memória que desbota" do Shadar-kai).
- Animação: `s_c1` com cor trocada pra sombra (reaproveita clipe de espada mesmo sem arma — é uma lâmina de
  sombra conjurada, visual).
- VFX: `fendas:smoke` roxo no corte + eco: `fendas:wisp` roxo reaparecendo na posição antiga + `fendas:burst`
  roxo no 2º impacto.
- Som: `mob.endermen.portal` (pitch 1.5) no eco.
- Fonte: Kit racial.

**43. Mudapele — Fome da Matilha** (`fome_matilha`)
- Racial · ST 0 (passiva ativável, cd 30 s) · Base 0
- Mecânica: por 8 s, cada inimigo que você mata restaura 15% de stamina e 2 de vida instantaneamente (tema "caça
  em bando" — recompensa limpar mobs fracos em sequência, contraste com a Forma Bestial que é "modo ofensivo").
- Animação: `roar` curto (uivo).
- VFX: `fendas:drift` verde ao redor do jogador durante a duração + a cada kill, `fendas:leaves`+`fendas:mote`
  saindo do inimigo morto em direção ao jogador.
- Som: `mob.wolf.growl` curto.
- Fonte: Kit racial.

**44. Feérico — Laço de Espinhos** (`laco_espinhos`)
- Racial · MP 20, cd 20 s · Base 4× potência
- Mecânica: prende um inimigo com espinhos vivos por 3 s (root + 2 dano/s) — primeiro uso da NOVA `fendas:thorn`.
  Trade-off do Feérico: controle fofo/temático em vez de dano puro.
- Animação: `cast_forward` (gesto gracioso, como "apontar uma flor").
- VFX: NOVA `fendas:thorn` brotando do chão ao redor do alvo (6–8 chamadas em círculo) `COL.natureza`/rosa mesclado
  (`COL.feerico`) + `fendas:petals` esparsas.
- Som: `block.azalea_leaves.place` (pitch 1.3).
- Fonte: Kit racial.

**45. Ventano — Corrente Ascendente** (`corrente_ascendente`)
- Racial · ST 18, cd 18 s · Base 0
- Mecânica: cria uma coluna de vento ascendente fixa (3 s, raio 1,5) no ponto mirado: qualquer um (aliado) que
  entrar é erguido suavemente — ferramenta de verticalidade de grupo pro Arquipélago (subir ilhas sem elytra),
  tema "herdeiros da corrente que prendeu a tempestade, agora usam a própria corrente pra ajudar".
- Animação: `cast_raise` curto.
- VFX: NOVA `fendas:chain` espiralando pra cima dentro da coluna (em vez de reta — usar a mesma partícula mas com
  `variable.dx/dy/dz` ascendente) + `fendas:feathers` subindo junto + `fendas:spiral` branco.
- Som: `mob.breeze.wind_burst` sustentado baixo.
- Fonte: Kit racial.

**46. Forjado — Chicote de Energia** (`chicote_energia`)
- Racial · ST 26, cd 16 s · Base 7× potência
- Mecânica: um feixe curto (3 blocos) que se comporta como um chicote: atinge o 1º inimigo na frente e o puxa
  1 bloco na sua direção, quebrando um pouco de postura — usa a NOVA `fendas:beam` numa versão curta/rápida (não
  sustentada como Fogo do Juízo).
- Animação: `cast_forward` rápido (braço estica à frente, "disparo" do núcleo de cobre do peito).
- VFX: NOVA `fendas:beam` cobre/turquesa (`COL.cobre`) rápido (0,15 s) + `fendas:bolt` no impacto + `fendas:embers`
  leve saindo do "cabo" (o peito do Forjado).
- Som: `conduit.activate` curto (pitch 1.6).
- Fonte: Kit racial.

---

## §6. Tabela-resumo (ordenada por categoria)

| id | nome | escola | arma/cat | custo | cd (s) | fonte |
|---|---|---|---|---|---|---|
| corte_crescente | Corte Crescente | técnica | espada | 22 ST | 10 | Cinza — Andarilho Partido/Cripta de Neve |
| lamina_vendaval | Lâmina do Vendaval | técnica | espada | 32 ST | 14 | Pergaminho — Vau de Pedra |
| fio_execucao | Fio da Execução | técnica | espada | 36 ST | 16 | Cinza — Zéfira / Castelo em Ruínas |
| furia_lenhador | Fúria do Lenhador | técnica | machado | 30 ST | 12 | Pergaminho — Oficina de Cobre Viva |
| racha_escudo | Golpe Racha-Escudo | técnica | machado | 34 ST | 14 | Cinza — Sentinela de Pedra/Forte |
| giro_sangrento | Giro Sangrento | técnica | machado | 30 ST | 14 | Pergaminho — Acampamento Pele-Mãe |
| fenda_terrestre | Fenda Terrestre | técnica | maça | 40 ST | 18 | Cinza — mini-chefe Mina de Deserto |
| martelo_celestial | Martelo Celestial | técnica | maça | 45 ST | 22 | Pergaminho — Torre do Mago |
| investida_perfurante | Investida Perfurante | técnica | lança | 28 ST | 12 | Pergaminho — Postos do Alto Vento |
| lanca_gancho | Lança-Gancho | técnica | lança | 24 ST | 14 | Cinza — Ruínas do Guardião |
| danca_pontas | Dança das Pontas | técnica | lança | 30 ST | 16 | Pergaminho — Clareira do Orvalho |
| flecha_perfurante | Flecha Perfurante | técnica | arco | 24 ST | 10 | Pergaminho — Torres Baixas |
| rede_contencao | Rede de Contenção | técnica | arco | 26 ST | 16 | Cinza — Rainha de Mel Cristal |
| salva_ignea | Salva Ígnea | técnica | arco | 38 ST | 18 | Pergaminho — Templo da Selva |
| punho_sismico | Punho Sísmico | técnica | punhos | 28 ST | 12 | Pergaminho — Torres Baixas |
| combo_cem_maos | Combo das Cem Mãos | técnica | punhos | 10 ST/golpe | 10 | Cinza — Zangão Celestial |
| palma_vazio | Palma do Vazio | técnica | punhos | 32 ST | 16 | Pergaminho — Feérico/Ventano |
| mare_cortante | Maré Cortante | técnica | tridente | 30 ST | 14 | Pergaminho — rota costeira |
| arpao_caca | Arpão de Caça | técnica | tridente | 26 ST | 12 | Cinza — boss aquático (reservar) |
| missil_glacial_triplo | Míssil Glacial Triplo | feitiço | cajado | 28 MP | 8 | Pergaminho — Torre do Mago |
| pele_arcana | Pele Arcana | feitiço | cajado | 20 MP | 20 | Pergaminho — Torres Baixas |
| laminas_flutuantes | Lâminas Flutuantes | feitiço | cajado | 35 MP | 14 | Pergaminho — Torre do Mago |
| prisao_gelo | Prisão de Gelo | feitiço | cajado | 30 MP | 16 | Pergaminho — Torre do Mago |
| espelho_arcano | Espelho Arcano | feitiço | cajado | 25 MP | 24 | Pergaminho — Torre do Mago |
| explosao_estelar | Explosão Estelar | feitiço | cajado | 55 MP | 28 | Cinza — mini-chefe alta magia |
| clone_espectral | Clone Espectral | feitiço | cajado | 24 MP | 30 | Pergaminho — Torre do Mago |
| orbe_gemea | Orbe Gêmea | feitiço | cajado | 34 MP | 10 | Pergaminho — Torre do Mago |
| mao_cura | Mão que Cura | milagre | selo | 20 MP | 10 | Pergaminho — qualquer vila |
| punho_fe | Punho da Fé | milagre | selo | 24 MP | 12 | Pergaminho — qualquer vila |
| circulo_purificacao | Círculo de Purificação | milagre | selo | 30 MP | 18 | Pergaminho — qualquer vila |
| fogo_juizo | Fogo do Juízo | milagre | selo | 40 MP | 16 | Cinza — Castelo em Ruínas |
| grito_guerra_sagrado | Grito de Guerra Sagrado | milagre | selo | 35 MP | 22 | Pergaminho — qualquer vila |
| anjo_guardiao | Anjo Guardião | milagre | selo | 50 MP | 40 | Pergaminho — rep máxima |
| correntes_penitencia | Correntes da Penitência | milagre | selo | 28 MP | 14 | Pergaminho — qualquer vila |
| santuario_movel | Santuário Móvel | milagre | selo | 45 MP | 30 | Pergaminho — qualquer vila |
| selo_vinculo | Selo de Vínculo | encantamento | cajado/selo | 30 MP | 20 | Pergaminho — qualquer vila |
| nova_arcana | Nova Arcana | encantamento | cajado/selo | 45 MP | 24 | Cinza — boss Reino II / Oráculo |
| marca_destino | Marca do Destino | encantamento | cajado/selo | 22 MP | 10 | Pergaminho — qualquer vila |
| rachadura_dimensional | Rachadura Dimensional | encantamento | cajado/selo | 60 MP | 40 | Cinza — Zéfira (único) |
| veu_duplo | Véu Duplo | encantamento | cajado/selo | 26 MP | 18 | Pergaminho — vila Shadar-kai |
| folego_caravana | Fôlego da Caravana | racial | emblema | grátis | 60 | Kit racial (Herdeiro) |
| corte_veu | Corte do Véu | racial | emblema | 22 ST | 16 | Kit racial (Shadar-kai) |
| fome_matilha | Fome da Matilha | racial | emblema | grátis | 30 | Kit racial (Mudapele) |
| laco_espinhos | Laço de Espinhos | racial | emblema | 20 MP | 20 | Kit racial (Feérico) |
| corrente_ascendente | Corrente Ascendente | racial | emblema | 18 ST | 18 | Kit racial (Ventano) |
| chicote_energia | Chicote de Energia | racial | emblema | 26 ST | 16 | Kit racial (Forjado) |

Total: **46 habilidades** (19 técnicas, 8 feitiços, 8 milagres, 5 encantamentos, 6 raciais) — dentro da faixa pedida.

---

## §7. TOP-12 "primeira leva" (melhor impacto visual por esforço de implementação)

Critério: reaproveita VFX/clipes existentes ao máximo (sem partícula nova OU com só 1 partícula nova simples),
mecânica simples de implementar em cima do que já existe (`launch`, `enemiesNear`, `addPostureExt`, `telegraph`),
e alto "uau" visual/mecânico pra Luis e o grupo sentirem a diferença imediatamente.

1. **Fio da Execução** (espada) — paga a fantasia "finisher Elden Ring" sem partícula nova; reaproveita `s_fin`.
2. **Fenda Terrestre** (maça) — primeira usuária de `fendas:crack`; visual chamativo, mecânica simples (3 `line()`).
3. **Lâmina do Vendaval** (espada) — zero clipe novo, zero partícula nova, só reordena `s_c1/c2/c3` — baixíssimo
   custo de implementação, alto "feel" de combo rápido.
4. **Investida Perfurante** (lança) — variação direta de Investida Brutal já existente, quase cópia+ajuste.
5. **Lança-Gancho** (lança) — introduz `fendas:chain` (útil em 4 outras habilidades) e mobilidade nova e marcante.
6. **Flecha Perfurante** (arco) — reaproveita 100% o pipeline de `launch` com `pierce: true` já usado em
   Lança de Gelo; VFX mínimo.
7. **Prisão de Gelo** (feitiço) — stun de alvo único é raro no catálogo atual; completa o kit de controle do Mago.
8. **Fogo do Juízo** (milagre) — primeira usuária de `fendas:beam`; dá ao Paladino/Bruxo uma opção de dano
   sustentado que falta hoje.
9. **Marca do Destino** (encantamento) — mecânica de grupo barata e simples (um `Set`/flag por entidade + checagem
   em `dealDamage`), mas com grande efeito na cooperação (pede o pilar #2 do DESIGN.md: "cooperação obrigatória").
10. **Punho da Fé** (milagre) — variante simples da Palma Trovejante já existente, dá sustain novo ao selo.
11. **Combo das Cem Mãos** (punhos) — "uau" imediato pro Monge, mecânica de canal já tem precedente (ritual de
    magia usa `system.runTimeout` em sequência do mesmo jeito).
12. **Laço de Espinhos** (racial Feérico) — segunda usuária de `fendas:thorn`, fecha o kit temático de controle
    fofo/natureza do povo, e toda raça ganhar uma 2ª habilidade é o pedido explícito do Luis ("uma racial extra
    por raça").

Dessas 12: só 3 partículas novas são realmente necessárias para a primeira leva (`crack`, `chain`, `beam` — a
`thorn` do item 12 pode esperar a segunda leva se quiser cortar escopo pra 2 partículas novas só, usando
`fendas:shards` reaproveitado como espinho provisório). `fendas:web` só entra na segunda leva (Rede de Contenção).

---

## §8. Notas de balanceamento vs. habilidades existentes

- **Dano de técnica de arma**: todas ficam na faixa 5–12× multiplicador de arma, igual ao padrão já estabelecido
  por `giro_lamina (6)`, `investida (7)`, `pisotao (8)` — nenhuma ultrapassa muito pra não invalidar as atuais.
  Exceções conscientes: `Fio da Execução` (9, mas só dobra com postura cheia) e `Martelo Celestial` (12, mas com
  windup visível e sem mobilidade — trade-off claro).
- **Custo de mana**: feitiços/milagres de controle puro (Prisão de Gelo, Laço de Espinhos, Correntes da Penitência)
  ficam mais baratos que os de dano burst equivalente (Explosão Estelar, Nova Arcana) — controle não deveria custar
  o mesmo que dano, senão vira sempre a escolha óbvia.
- **Habilidades de grupo** (Selo de Vínculo, Marca do Destino, Santuário Móvel, Fôlego da Caravana) são
  propositalmente baratas/fracas sozinhas — só valem a pena com mais gente por perto, reforçando o pilar
  "cooperação obrigatória" sem forçar ninguém a tirar uma habilidade de dano da vaga.
- **Raciais extras** (41–46) foram desenhadas mais fracas em dano puro que as raciais originais (`segundo_folego`,
  `passo_veu`, etc.) — são complementos temáticos/utilidade, não substitutas; nenhuma delas deveria virar a
  escolha única óbvia da raça.
- **Itens lendários únicos** (`Rachadura Dimensional` via Zéfira, `Arpão de Caça`/boss aquático reservado) seguem
  o padrão de §8.5 do DESIGN.md: drop de boss = efeito único, não só "mais números".
- Nenhuma habilidade nova usa API instável; todo lock-on usa `aimDir`/`eyeRay` como as existentes; nenhuma rotaciona
  a câmera do cliente; toda luz usa `lightAt/lightNear/flash` já existentes (`core/light.ts`), respeitando o teto
  de ~220 luzes ativas.
