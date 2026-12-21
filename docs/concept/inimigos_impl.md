# Inimigos 0.11 — notas de implementação (`art_enemies.py`)

> Complementa `inimigos.md` (bíblia visual) com o que o script `addon/scripts/art_enemies.py`
> realmente gera e o que falta ligar no `main.js` (TypeScript) para a telegrafia funcionar
> no servidor. Gerador separado de `art_mobs.py`/`art_npcs.py` (reaproveita helpers de lá por
> import, nunca os edita). Respeita `FENDAS_ADDON_ROOT` para saída redirecionável.

## 1. Como rodar

```
FENDAS_ADDON_ROOT=/caminho/para/addon /usr/bin/python3 addon/scripts/art_enemies.py
```

Idempotente (seeds fixas por entidade). Escreve só em `RP/{models,textures,animations,
animation_controllers,entity,render_controllers}`, `BP/{entities,loot_tables}` e
`art_previews/` sob o ROOT. **Ainda não está no `build.sh`** — o pai decide a ordem (depois
de `art_mobs.py`/`art_npcs.py`, mesma posição na pipeline).

## 2. Roster gerado (12 entidades, identifiers `fendas:<id>`)

| # | id (`fendas:`) | papel | base vanilla de IA | família extra |
|---|---|---|---|---|
| 1 | `bandido_raso` | bandido comum, melee em grupo | vindicator (reskin leve) | `bandido_raso` |
| 2 | `bandido_arqueiro` | bandido à distância, kite | pillager (reskin leve) | `bandido_arqueiro` |
| 3 | `capitao_bandido` | mini-chefe de forte, 2 fases | vindicator reforçado | `capitao_bandido`, `fendas_miniboss` |
| 4 | `cultista_iniciado` | dano em área fraco | zombie_villager/husk reskin | `cultista_iniciado` |
| 5 | `fanatico_adaga` | melee rápido, dash | vindicator reskin | `fanatico_adaga` |
| 6 | `cleriga_corrompida` | mini-chefe de cripta, invoca | evoker reskin | `cleriga_corrompida`, `fendas_miniboss` |
| 7 | `alcateia_sombra` | emboscada em grupo (lobo corrompido) | wolf corrompido | `alcateia_sombra` |
| 8 | `verme_dunas` | emboscada no deserto | silverfish escalado/custom | `verme_dunas` |
| 9 | `urso_musgo` | tanque de área, derruba | polar_bear/ravager reskin | `urso_musgo` |
| 10 | `guardiao_gelo` | mini-chefe gelado, cone de dano | custom (humanoide pesado) | `guardiao_gelo`, `fendas_miniboss` |
| 11 | `devorador_selva` | mini-chefe da selva, puxão | custom (humanoide+planta) | `devorador_selva`, `fendas_miniboss` |
| 12 | `rei_sitiado` | chefe do Castelo em Ruínas, 3 fases | custom (humanoide morto-vivo) | `rei_sitiado`, `fendas_boss` |

Todos têm `family: ["monster", "fendas_inimigo", <id>, ...]`. Loot tables apontam para
`BP/loot_tables/empty.json` (placeholder — trocar por tabelas reais por inimigo quando o
arquiteto/sistema de loot 0.11 estiver definido; o nome do arquivo já é único por entidade
se quiser popular depois, só trocar o `"table"` no component `minecraft:loot`).

## 3. Telegrafia: como o script de combate deve dirigir a animação

Cada entidade tem uma propriedade de entidade **`fendas:acao`** (`int`, `client_sync: true`,
range documentado por entidade — ver tabela abaixo) e, nas entidades de múltiplas fases
(`capitao_bandido`, `cleriga_corrompida`, `rei_sitiado`), também **`fendas:fase`** (`int`).

- `fendas:acao == 0` → estado "default": toca `idle`+`move` (blend automático por
  `query.modified_move_speed`/`query.modified_distance_moved`, igual ao padrão de `art_mobs.py`).
- `fendas:acao == N` (N>0) → a animation controller `controller.animation.<id>.acao` troca
  para o estado daquela clip (não-looping) e volta sozinha para `default` quando
  `query.any_animation_finished` fica verdadeiro — **não é preciso zerar a propriedade
  manualmente no fim da clip**, só setar o próximo valor quando a fase seguinte começar.
- O servidor (TypeScript, ainda não implementado neste pass) deve, no laço de IA/combate do
  inimigo:
  1. Ao iniciar o windup: `entity.setProperty("fendas:acao", <valor_windup>)` e aplicar a
     partícula/som de aviso (cor = acento da entidade, ver `inimigos.md`).
  2. Após a duração do windup (mesma duração da clip, ver tabela de timings abaixo): ativar a
     hitbox real (ex.: `minecraft:area_attack`/dano manual via `entityHurt`) e
     `setProperty("fendas:acao", <valor_attack>)`.
  3. Após o attack: `setProperty("fendas:acao", <valor_recovery>)` (se existir) e marcar o
     inimigo com uma dynamic property tipo `fendas:vulneravel = true` por N ticks para o
     combate dar bônus de crítico/quebra de postura (mesmo padrão de postura já usado em
     `combat.ts`).
  4. Em dano recebido: `setProperty("fendas:acao", <valor_hit>)` só se não estiver numa clip
     de prioridade maior (attack/recovery não devem ser interrompidos pelo hit, só o estado
     "default").
  5. Em morte: `setProperty("fendas:acao", <valor_death>)` **antes** de `entity.remove()`
     atrasado (deixar a clip rodar — mesma ideia do `isValid` ~1s do pitfall doc).
- Bosses de fase múltipla: a troca de fase é automática no BP via
  `minecraft:environment_sensor` com filtro `actor_health <= 0.5/0.66/0.33` disparando um
  evento (`fendas:enrage`, `fendas:fase2`, `fendas:fase3`) que faz `set_property` em
  `fendas:fase`. O script só precisa LER `fendas:fase` (via `entity.getProperty`) para saber
  qual variante de windup/attack escolher ao setar `fendas:acao` (ex.: fase 0 do Rei só usa
  acao 1–2 e 7–8; fase 2+ também usa 3–6).

### Mapeamento de `fendas:acao` por entidade

| entidade | range | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|---|
| `bandido_raso` | 0-5 | windup | attack | recovery | hit | death | | | | |
| `bandido_arqueiro` | 0-5 | windup (puxar corda) | attack (soltar) | recovery (recarregar) | hit | death | | | | |
| `capitao_bandido` | 0-7 | windup_spin | attack_spin | windup_charge | attack_charge | hit | death | enrage | | |
| `cultista_iniciado` | 0-5 | windup | attack | recovery | hit | death | | | | |
| `fanatico_adaga` | 0-5 | windup (dash-charge) | attack (duplo corte) | recovery (extasiado) | hit | death | | | | |
| `cleriga_corrompida` | 0-8 | windup_spikes | attack_spikes | windup_summon | cast_summon | windup_lance | attack_lance | hit | death | |
| `alcateia_sombra` | 0-5 | windup | attack | recovery | hit | death | | | | |
| `verme_dunas` | 0-5 | windup (emerge) | attack (mordida) | recovery (enterra) | hit | death | | | | |
| `urso_musgo` | 0-5 | windup | attack | recovery | hit | death | | | | |
| `guardiao_gelo` | 0-4 | windup_cone | attack_cone | hit | death | | | | | |
| `devorador_selva` | 0-5 | windup (liana) | attack (puxão+mordida) | recovery (boca aberta) | hit | death | | | | |
| `rei_sitiado` | 0-9 | windup_slash | attack_slash | windup_summon | cast_summon | windup_shout | attack_shout | windup_charge | attack_charge | hit |

`rei_sitiado` death não tem valor de acao dedicado dentro do range 0-9 usado pela tabela de
ataques por limite de espaço na brief original — **pendência**: se quiser uma clip de morte
dedicada tocando via controller (em vez de via `entity.playAnimation` direto), ampliar o
range da propriedade para `[0,10]` e adicionar `10: "death"` ao `acao_map` de
`build_rei_sitiado()` (a clip `death` já existe em `action_clips`, só falta entrar no mapa).
Mesma observação vale para quem notar faltar algum valor: `make_action_anim`/`make_death_anim`
já geram a clip, o `acao_map` é que decide se a controller a expõe.

### Durações das clips (para o script calcular quando avançar de fase)

Todas as clips são trapezoidais (`rise` sobe, `hold` segura, `fall` desce) com duração total
= `rise+hold+fall` em segundos — ler o `animation_length` escrito em
`RP/animations/<id>.animation.json` em vez de hardcodar no TS, para nunca dessincronizar se o
Python mudar. Os valores seguem a convenção de `inimigos.md` (windup 0,6–1,2s / attack
0,2–0,5s / recovery 0,4–1,0s).

## 4. Sugestão de entradas em `addon/src/realm/mobs.ts` (`MOBS`)

Estes 12 inimigos são do **Overworld**, não do Arquipélago — então não necessariamente vivem
no mesmo `MOBS` table (que hoje serve `spawnMob`/Nemesis do realm celeste). Se o spawn do
Mundo Vivo reusar a mesma função `spawnMob(dim, kind, loc)`, as entradas sugeridas são:

```ts
bandido_raso:        { name: "Bandido Raso",        type: "fendas:bandido_raso",        hpmul: 1,   dmgmul: 1,   postmax: 60,  xp: 8  },
bandido_arqueiro:    { name: "Bandido Arqueiro",     type: "fendas:bandido_arqueiro",    hpmul: 1,   dmgmul: 0.9, postmax: 50,  xp: 8  },
capitao_bandido:     { name: "Capitão Bandido",      type: "fendas:capitao_bandido",     hpmul: 1,   dmgmul: 1.3, postmax: 300, xp: 60 },
cultista_iniciado:   { name: "Cultista Iniciado",    type: "fendas:cultista_iniciado",   hpmul: 1,   dmgmul: 0.8, postmax: 50,  xp: 8  },
fanatico_adaga:      { name: "Fanático Ritual",      type: "fendas:fanatico_adaga",      hpmul: 1,   dmgmul: 1.1, postmax: 60,  xp: 10 },
cleriga_corrompida:  { name: "Clériga Corrompida",   type: "fendas:cleriga_corrompida",  hpmul: 1,   dmgmul: 1.2, postmax: 320, xp: 70 },
alcateia_sombra:     { name: "Alcateia de Sombra",   type: "fendas:alcateia_sombra",     hpmul: 1,   dmgmul: 1,   postmax: 50,  xp: 9  },
verme_dunas:         { name: "Verme das Dunas",      type: "fendas:verme_dunas",         hpmul: 1,   dmgmul: 1.1, postmax: 70,  xp: 12 },
urso_musgo:          { name: "Urso-Musgo",           type: "fendas:urso_musgo",          hpmul: 1,   dmgmul: 1.2, postmax: 160, xp: 20 },
guardiao_gelo:       { name: "Guardião de Gelo",     type: "fendas:guardiao_gelo",       hpmul: 1,   dmgmul: 1.3, postmax: 340, xp: 75 },
devorador_selva:     { name: "Devorador da Selva",   type: "fendas:devorador_selva",     hpmul: 1,   dmgmul: 1.3, postmax: 320, xp: 75 },
rei_sitiado:         { name: "O Rei Sitiado",        type: "fendas:rei_sitiado",         hpmul: 1,   dmgmul: 1.4, postmax: 600, xp: 200 },
```

`hpmul`/`dmgmul` ficam em 1 porque o HP/dano real já está nos components `minecraft:health`/
`minecraft:attack` do BP (ver tabela abaixo) — ajustar os multiplicadores deste table só se
quiser variações por contexto (ex.: um "Bandido Raso" reforçado num Forte vs. na estrada). Os
3 mini-chefes e o chefe de castelo têm a flag implícita de `postmax` alto (resistência a
quebra de postura maior, coerente com `fendas_miniboss`/`fendas_boss`).

## 5. HP/dano/colisão por entidade (já no BP gerado)

| entidade | HP | dano melee base | collision (w×h) | velocidade |
|---|---|---|---|---|
| `bandido_raso` | 16 | 4 | 0.6×1.9 | 0.26 |
| `bandido_arqueiro` | 14 | (arco) | 0.6×1.85 | 0.27 |
| `capitao_bandido` | 80 | 9 | 0.7×2.1 | 0.25 |
| `cultista_iniciado` | 14 | (fireball) | 0.6×1.95 | 0.22 |
| `fanatico_adaga` | 16 | 6 | 0.55×1.85 | 0.32 |
| `cleriga_corrompida` | 90 | (fireball) | 0.7×2.3 | 0.2 (hover) |
| `alcateia_sombra` | 14 | 5 | 0.9×1.1 | 0.3 |
| `verme_dunas` | 24 | 7 | 1.2×1.3 | 0.18 |
| `urso_musgo` | 50 | 10 | 1.6×1.6 | 0.22 |
| `guardiao_gelo` | 100 | 10 | 1.1×2.4 | 0.2 |
| `devorador_selva` | 95 | 11 | 1.2×2.1 | 0.18 |
| `rei_sitiado` | 260 | 16 | 1.3×2.9 | 0.2 |

## 6. Limitações conhecidas desta passada (pendências para o time de combate/script)

- `minecraft:shooter`/`minecraft:behavior.ranged_attack` dos cultistas usam
  `minecraft:small_fireball` como placeholder de projétil mágico (não há projétil customizado
  "espinho de sombra"/"lança sombria" ainda — criar via `minecraft:projectile` custom entity
  quando o sistema de magia de inimigos existir).
- Ataques em área (cultista, clériga spikes, urso-musgo golpe duplo, rei grito) não têm
  component BP dedicado de hitbox em área (não usamos `minecraft:area_attack`): só IA vanilla
  básica + a propriedade `fendas:acao` para visual. O script deve implementar a hitbox/dano
  real (como já faz para outros mobs via `entityHurt`/dano manual) observando o estado de
  `fendas:acao`.
- `verme_dunas` "enterrado" (`buried`) e o burrow real (desaparecer na areia) não têm suporte
  vanilla de AI — a brief pede isso como comportamento visual/script, não como componente BP.
  Sugestão: o script alterna `minecraft:physics`/invisibilidade + partícula de poeira e só
  spawna o verme "emergido" quando o jogador se aproxima (como seria feito para uma emboscada
  qualquer), chamando aí sim `setProperty("fendas:acao", 1)` para o windup de emersão.
- `devorador_selva` "puxão" (pull do jogador) precisa de `player.applyImpulse`/teleport curto
  no script durante o `attack`; não existe componente vanilla de pull em mobs customizados.
  Isto fica como gancho de script (ligado ao MESMO tick em que `fendas:acao` vira o valor do
  attack).
- Invocação de ajudantes: no Rei Sitiado (fase II) é acionada pela "ponte" de fase do
  `minecraft:environment_sensor` (`actor_health`) — o script só precisa ler `fendas:fase` e
  spawnar ao notar a transição. Na Clériga Corrompida a invocação é só mais um dos 3 ataques
  alternados (fase única, doc §6.6) — cabe ao script escolher aleatoriamente entre
  spikes/summon/lance e setar `fendas:acao` direto, sem depender de `environment_sensor`.
  Em ambos os casos não há IA de invocação vanilla usada (`minecraft:behavior.summon_entity`
  exigiria uma entity_definition de evento mais elaborada do que o necessário aqui);
  o script deve ouvir o evento (via tag/dynamic property mudando, ou simplesmente checar
  `fendas:fase` a cada tick) e fazer `dimension.spawnEntity` dos ajudantes quando notar a
  transição de fase.
- Texturas desta leva são **cel-shaded sem ruído** (bandas planas 3–4 tons + contorno 1px),
  deliberadamente diferente do padrão com ruído de `art_mobs.py`/`art_npcs.py` — pedido
  explícito desta brief. Não copiar os pintores `solid/speckle/vgrad` de `art_mobs.py` para
  novos inimigos sem achatar o ruído primeiro.

## 7. Verificação feita nesta passada

- `FENDAS_ADDON_ROOT=.../enemies_v11/addon python3 addon/scripts/art_enemies.py` rodou sem
  erro, 12 entidades, cube counts entre 10 e 25.
- Todos os 79 arquivos JSON gerados (RP+BP) parseiam com `json.load` sem exceção.
- Renderizado front+3/4 (4 yaws) de idle + 1 pose de windup/ataque por entidade via
  `render_geo.py`, revisão em 2 passes de visão sobre sheets de contato
  (`enemies_v11_sheet1.png`/`sheet2.png`): silhuetas distintas entre si, cores batendo com a
  paleta de `inimigos.md`, sem bugs geométricos graves (checado especificamente
  `capitao_bandido`, `fanatico_adaga`, `verme_dunas` que pareciam suspeitos na miniatura e se
  confirmaram corretos em zoom).
