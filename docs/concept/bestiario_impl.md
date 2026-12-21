# Bestiário do Arquipélago — notas de implementação (gerador `art_bestiario.py`)

> Gerado por `addon/scripts/art_bestiario.py` (NÃO edita `art_mobs.py`/`art_enemies.py`,
> só importa helpers deles por carregamento direto de arquivo — mesmo padrão de
> `art_enemies.py` importando `art_mobs.py`). Respeita `FENDAS_ADDON_ROOT`: rodar sempre
> com a env var apontando para fora de `addon/RP|BP` reais ao revisar em sandbox:
> `FENDAS_ADDON_ROOT=/caminho/scratch/addon /usr/bin/python3 addon/scripts/art_bestiario.py`.
> Previews em `<ROOT>/art_previews/<nome>_<pose>.png` (render_geo.py, 4 ângulos ortográficos).

Técnica de telegrafia (igual `art_enemies.py`): propriedade de entidade `fendas:acao`
(int, `client_sync: true`) dirige uma `animation_controller` (`controller.animation.<nome>.acao`)
com 1 estado por valor inteiro; cada estado toca a clip de ação e volta a `default`
em `query.any_animation_finished`. Os valores de `fendas:acao` por criatura estão na
tabela "Properties" de cada entrada abaixo — o script de IA/combate (`enemies.ts`,
fora de escopo deste doc) é quem seta a property no momento certo.

Todas são `minecraft:type_family: ["monster", "fendas_inimigo", <id>, ...]`. Mini-bosses
(Matriarca, Vagoneta, Rainha) têm `is_spawnable: false` (spawn só via estrutura/evento,
igual ao padrão de `estruturas.md`) e `minecraft:boss` para barra de vida.

## Ilha: Ninho Partido

### 1. `fendas:gralha_tempestade` (comum, substitui `gaivoto`/`phantom`)
- Geometria: 30 cubos · bones `root>body>neck>head`, asas 3-camadas (`rightWing/Sec/Tip`), `tail`, pernas `rightLeg/leftLeg`.
- Voo: `minecraft:navigation.fly` + `minecraft:movement.fly` + `minecraft:can_fly` + `minecraft:flying_speed` (0.2) — todos componentes estáveis.
- Health 16, melee 5, sem armadura. `minecraft:behavior.circle_around_anchor` + `swoop_attack`.
- `fendas:acao`: 0 livre, 1 windup (0,7s), 2 attack (0,25s), 3 recovery (0,6s), 4 hit, 5 death (0,8s).
- MOBS.ts sugerido: reaproveita hitbox/base do `gaivoto` atual (troca só visual), `MOBS.gaivoto.entityId = "fendas:gralha_tempestade"`.

### 2. `fendas:harpia_penhasco` (elite, nova)
- 22 cubos · pernas de ave invertidas (`rightLeg/Knee/Foot`), 1 asa funcional direita, 1 braço+garra esquerdo, braço atrofiado como cubo fixo no corpo.
- Health 38, armor 2, melee 7. Voo (fly). 2 ataques: `windup/attack` (garra dupla) e `windup_dive/attack_dive` (investida aérea).
- `fendas:acao`: 1 windup, 2 attack, 3 recovery, 4 windup_dive, 5 attack_dive, 6 hit, 7 death.
- Nova entrada em `mobs.ts` (ver nota de implementação do concept doc) — ocupa o nicho de elite aérea do Ninho.

### 3. `fendas:matriarca_ninho` (mini-boss, novo)
- 32 cubos · gola de penas eriçadas radial (8 bones `collarF0..7`, `inflate 0.2`, leve glow), perna direita com rotação torta (garra quebrada), 2 asas grandes não-funcionais (`walk`, não `fly`).
- Health 120, armor 4, melee 12. `is_spawnable: false`, `minecraft:boss`.
- `fendas:acao`: 1 windup_peck, 2 attack_peck, 3 recovery, 4 windup_wingstorm, 5 attack_wingstorm, 6 enrage, 7 hit, 8 death.
- Enrage (<40% vida) fica a cargo do script (`environment_sensor` actor_health + `set_property fendas:acao=6`), igual ao padrão de bosses em `inimigos_impl.md`.

## Ilha: Mina Flutuante

### 4. `fendas:sentinela_marmore` (comum, substitui `sentinela`/`husk`)
- 15 cubos · pedestal (base que "arrasta"), ombreira esquerda maior, braço direito (punho maior), rachadura dourada via textura (`crack` overlay), olhos em fenda dourada constante.
- Health 46, armor 6, melee 9. Anda (`navigation.walk`).
- `fendas:acao`: 1 windup_slam (0,9s), 2 attack_slam (0,3s), 3 recovery, 4 hit, 5 death.

### 5. `fendas:atirador_quartzo` (comum/ranged, substitui `arqueiro_partido`/`stray`)
- 14 cubos · braço direito = "arco" de cristal (3 segmentos articulados), núcleo do peito emissivo ciano, 1 olho central.
- Health 18, sem melee. `minecraft:behavior.ranged_attack` + `minecraft:shooter` (placeholder `minecraft:arrow` — trocar por projétil `fendas:estilhaco_cristal` quando existir) + `avoid_target` (kite).
- `fendas:acao`: 1 windup_charge (0,8s), 2 attack_shoot (0,2s), 3 recovery_reload (0,6s), 4 hit, 5 death.

### 6. `fendas:escavador_automato` (elite, substitui `andarilho`/`vindicator` na Mina)
- 14 cubos · ombreira de cobre oxidado (`inflate 0.15`), picareta-lança (`weapon` bone filho de `rightArm`) com ponta emissiva dourada.
- Health 50, armor 5, melee 10. Anda.
- `fendas:acao`: 1 windup, 2 attack (combo), 3 windup_charge, 4 attack_charge (investida), 5 hit, 6 death.

### 7. `fendas:vagoneta_devoradora` (mini-boss "cart-mimic", novo)
- 17 cubos · chassi + "disguise" de minério falso (`inflate 0.1`, destacável visualmente), boca/mandíbula (`jaw`) com anel de 10 dentes (`tooth0..9`), 4 rodas que giram com `query.modified_distance_moved`.
- Health 90, armor 3, melee 14. `is_spawnable: false`, `minecraft:boss`, anda sobre trilho (`navigation.walk`, sem voar).
- `fendas:acao`: 1 windup_reveal, 2 attack_bite, 3 windup_rail, 4 attack_rail, 5 hit, 6 death.
- Estado "disfarçada" (parada, sem IA ativa até o jogador chegar a 3 blocos) fica a cargo do script (`enemies.ts`), não modelado como animação.

## Ilha das Colmeias

### 8. `fendas:zangao_celestial` (comum, substitui `enxame`/`cave_spider`)
- 15 cubos · tórax+abdômen levemente desalinhados (quebra orgânica), 4 asas rápidas, olhos compostos violeta, ferrão.
- Health 8, melee 3. Voo (fly, rápido: 0.3/0.26).
- `fendas:acao`: 1 windup_sting (0,5s), 2 attack_sting (0,2s), 3 hit, 4 death (0,4s, gira rápido).

### 9. `fendas:guardia_favo` (elite, substitui `andarilho`/`vindicator` nas Colmeias)
- 18 cubos · antenas assimétricas (1 reta, 1 quebrada), asas decorativas quase imóveis, luvas de mel com núcleo violeta emissivo.
- Health 40, armor 3, melee 8. Anda (lento).
- `fendas:acao`: 1 windup, 2 attack (pancada dupla + lentidão, via script), 3 recovery, 4 windup_charge, 5 attack_charge, 6 hit, 7 death.

### 10. `fendas:rainha_mel_cristal` (mini-boss, novo)
- 13 cubos (corpo denso, poucos bones) · trono de favo fundido (`throne`, sem pernas visíveis), coroa de cristal (`crown`, 4 pontas irregulares, glow pulsante via `query.life_time`), rosto pintado (`face_paint`, pupila violeta) na convenção da Zéfira, asas rasgadas decorativas (`ragged_bottom`), 4 "braços-patas" insectoides fixos.
- Health 150, armor 4, melee 14. `minecraft:movement.hover` baixo (quase não se move — "nunca deixa o trono"), `is_spawnable: false`, `minecraft:boss`.
- `fendas:acao`: 1 windup_honey, 2 attack_honey, 3 windup_summon, 4 cast_summon, 5 windup_bite, 6 attack_bite, 7 enrage, 8 hit, 9 death.
- `cast_summon` apenas dispara a clip; o spawn real de 3 `fendas:zangao_celestial` é scriptado (`enemies.ts`), igual ao padrão da Clériga Corrompida.

## Roaming

### 11. `fendas:brisante` — mantido, não regenerado
Já existe em `art_mobs.py` (`build_brisante`) e já é a referência de qualidade citada na
brief ("absurdamente bom"). `art_bestiario.py` **não** o reimplementa para não divergir de
um asset já aprovado pelo jogador — qualquer refino futuro deve editar `build_brisante`
diretamente em `art_mobs.py` (fora do escopo deste gerador), não duplicar aqui.

### 12. `fendas:espectro_vento` (elite roaming, novo)
- 13 cubos · sem pernas (4 farrapos de nuvem na base), 2 camadas de capa (`cloakOuter` com `inflate 0.2` + `cloakInner`), corpo translúcido (`cloud`, alpha baixo), capuz sem rosto sólido (só 2 pontos emissivos), braços com mão emissiva que "estica" na animação de ataque (`position` interpolado, não troca de cubo).
- Health 32, melee 8, sem armor (esquiva é a defesa). Voo lento (fly).
- `fendas:acao`: 1 windup_reach (0,9s), 2 attack_reach (0,3s, alcance maior — telegrafado pelo script, não pela hitbox do modelo), 3 dissolve, 4 reform, 5 hit, 6 death.
- "Dissolver" (30% chance a cada 8s ao ser atingida) é lógica de script; aqui só existem as 2 clips de transição visual.

## Resumo de contagem
11 criaturas novas geradas (203 cubos no total) + 1 mantida (Brisante, já existente).
Total do roster do documento de concept: 12.

## Pendências explícitas (fora de escopo deste gerador)
- Projéteis customizados (`fendas:estilhaco_cristal` para o Atirador de Quartzo) — hoje usa `minecraft:arrow` como placeholder.
- Lógica de dano/telegrafia real, drops (Pena Celeste/Cristal de Brisa/Selo do Vento/Ovo Celeste/Cristal de Mel) e entradas em `mobs.ts`/`islands_v2.ts` — ver nota de implementação original em `bestiario_arquipelago.md`.
- Refino do Brisante (se o jogador pedir ajustes) deve ser feito em `art_mobs.py`, não aqui.
