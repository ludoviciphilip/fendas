# Golpes como dados (proposta, v0.11)

> Documento de design/proposta. **Não implementa o lado TS** — só define o
> esquema JSON e mostra 3 exemplos preenchidos a partir de golpes já existentes
> (`addon/scripts/art_enemies.py`). A leitura (parser) e o uso em `world/enemies.ts`
> e em `classes/abilities.ts` ficam para uma tarefa futura.

## Problema

Hoje cada golpe de inimigo existe em DOIS lugares que precisam ficar
sincronizados manualmente:

1. **Visual** (`art_enemies.py`/`art_bestiario.py`): nomes de clipe
   (`windup_x`, `attack_x`, `recovery_x`), duração (`rise/hold/fall`), bones
   movidos.
2. **Gameplay** (`world/enemies.ts`): `ACAO` com durações **hardcoded** em
   ticks, quando a hitbox liga/desliga, dano, knockback, VFX/som/câmera —
   tudo escrito à mão por golpe, sem relação formal com o clipe de animação.

Isso já causou bugs reais (ver skill `bedrock-pitfalls.md`/`combat-visuals.md`):
durações de clipe e de ação dessincronizando, VFX disparando no frame errado.
A proposta: descrever cada golpe como UM objeto de dados (`Golpe`) que tanto o
gerador de animação quanto `enemies.ts`/`abilities.ts` possam ler, eliminando
evitando bater nos dois lugares na hora de ajustar duração/dano/hitbox.

## Unidade de tempo

Golpes são descritos em **frames a 20 TPS** (tick do Bedrock), igual ao que
`enemies.ts` já usa internamente para `moveIdx`/contadores. `animation_length`
(segundos) = `frames_totais / 20`. Isso casa com o `rise/hold/fall` (segundos)
já usado em `make_action_anim`: `frames = round(segundos * 20)`.

## Esquema (JSON Schema simplificado)

```jsonc
{
  "id": "capitao_bandido.attack_charge",      // <entidade>.<nome_do_clipe> (bate com animation.fendas.<id>)
  "kind": "melee" | "ranged" | "aoe" | "summon" | "shout",
  "phases": {                                  // frames absolutos no clipe (20 TPS)
    "windup":   { "frames": 11 },              // = rise*20 do clipe "windup_x" irmão (telegrafia)
    "active":   { "start": 0, "end": 3 },       // janela em que a hitbox/projétil pode acertar
    "recovery": { "frames": 4 }                 // frames pós-active até poder agir de novo (fall*20)
  },
  "hitbox": {
    "shape": "capsule" | "sphere" | "cone" | "box",
    "offset": [0, 1.0, 1.4],                   // relativo ao "root" do inimigo, metros (x=direita,y=cima,z=frente)
    "size":   [0.9, 1.8, 1.6],                 // capsule: [raio, altura, raio] | cone: [raio, altura, ângulo°] | box: [w,h,d]
    "forward_lunge": 1.2,                       // blocos que o corpo avança durante "active" (puxa o alvo pro golpe)
    "tracks_target": false                      // true = hitbox gira com o alvo (ex.: investidas teleguiadas leves)
  },
  "damage": {
    "amount": 14,
    "posture_damage": 22,                       // dano de "postura"/stance (quebra guarda — ver DESIGN.md Souls-like)
    "knockback": { "horizontal": 0.6, "vertical": 0.25 },
    "multipliers": { "perfect_dodge_punish": 1.0, "blocked": 0.2 }
  },
  "cues": [                                     // efeitos por FRAME (absoluto no clipe); tudo opcional por entrada
    { "frame": 0,  "vfx": "fendas:dust_burst",     "sound": "fendas.swing_heavy", "camera_shake": 0.0 },
    { "frame": 9,  "vfx": "fendas:telegraph_ring", "light": { "color": "#ff5050", "radius": 6, "ticks": 6 } },
    { "frame": 11, "sound": "fendas.impact_heavy", "camera_shake": 0.08, "vfx": "fendas:impact_flash" }
  ],
  "anim_ref": "animation.fendas.capitao_bandido.attack_charge"  // liga de volta ao clipe gerado por art_enemies.py
}
```

### Campos e convenções
- **`phases`**: frames são relativos ao INÍCIO do clipe de ataque propriamente
  dito (`attack_x`); `windup.frames` é informativo (duração do clipe irmão
  `windup_x`), pois no motor atual windup e attack são clipes/estados
  separados na animation controller (`fendas:acao`). `active.start/end` são os
  frames, dentro de `attack_x`, em que a hitbox real liga — tipicamente
  perto do pico do overshoot de `anim_lib.strike()`.
- **`hitbox.offset/size`** usam a MESMA convenção de eixos do projeto
  (x=direita, y=cima, z=frente, metros/blocos) para que o mesmo número sirva
  de referência visual (overlay de debug) e de parâmetro de `getEntities`.
- **`forward_lunge`**: hoje feito via `body.position` na animação
  (`attack_charge` move `body` até z=10px ≈ 0.6 blocos); o schema espera o
  valor em BLOCOS que o script deve de fato teleportar/impulsionar o inimigo,
  então o número aqui e o pico de posição do clipe devem ser compatíveis
  (idealmente gerados a partir do MESMO valor-fonte — ver "Próximos passos").
- **`damage.multipliers`**: chaves abertas: cada consumidor (abilities,
  parry, perfect dodge) lê a chave que lhe interessa com fallback 1.0.
- **`cues[].frame`**: frame absoluto dentro do clipe `attack_x` (0 = primeiro
  frame do attack, não do windup). Múltiplas cues no mesmo frame = múltiplos
  objetos com o mesmo `frame`.
- **`kind`**: só documental/agrupamento (filtra por categoria em ferramentas
  de debug); não muda a validação dos outros campos.

## 3 exemplos preenchidos

### 1. `bandido_raso.attack` (inimigo raso, golpe rápido de machado)
Clipe real: `rise=0.08 hold=0.05 fall=0.12` (ver `art_enemies.py:538-546`) →
`attack_charge`... na verdade este é o clipe `attack` do bandido raso.

```json
{
  "id": "bandido_raso.attack",
  "kind": "melee",
  "phases": {
    "windup":   { "frames": 9 },
    "active":   { "start": 1, "end": 2 },
    "recovery": { "frames": 2 }
  },
  "hitbox": {
    "shape": "capsule",
    "offset": [0, 1.1, 1.2],
    "size":   [0.6, 1.3, 0.6],
    "forward_lunge": 0.0,
    "tracks_target": false
  },
  "damage": {
    "amount": 6,
    "posture_damage": 8,
    "knockback": { "horizontal": 0.35, "vertical": 0.1 },
    "multipliers": { "perfect_dodge_punish": 1.0, "blocked": 0.25 }
  },
  "cues": [
    { "frame": 0, "sound": "fendas.swing_light" },
    { "frame": 2, "sound": "fendas.impact_light", "camera_shake": 0.03, "vfx": "fendas:impact_flash_small" }
  ],
  "anim_ref": "animation.fendas.bandido_raso.attack"
}
```

### 2. `capitao_bandido.attack_charge` (mini-chefe, investida com arma)
Clipe real: `rise=0.06 hold=0.1 fall=0.2`, `body.position.z` chega a 10px
(≈0.6 blocos) — ver `art_enemies.py` (ação 4 no `acao_map`).

```json
{
  "id": "capitao_bandido.attack_charge",
  "kind": "melee",
  "phases": {
    "windup":   { "frames": 11 },
    "active":   { "start": 1, "end": 3 },
    "recovery": { "frames": 4 }
  },
  "hitbox": {
    "shape": "cone",
    "offset": [0, 1.0, 0.8],
    "size":   [1.2, 2.0, 50],
    "forward_lunge": 0.6,
    "tracks_target": false
  },
  "damage": {
    "amount": 14,
    "posture_damage": 24,
    "knockback": { "horizontal": 0.7, "vertical": 0.2 },
    "multipliers": { "perfect_dodge_punish": 1.3, "blocked": 0.2 }
  },
  "cues": [
    { "frame": 0, "sound": "fendas.swing_heavy", "vfx": "fendas:dust_burst" },
    { "frame": 1, "camera_shake": 0.05 },
    { "frame": 3, "sound": "fendas.impact_heavy", "camera_shake": 0.09, "vfx": "fendas:impact_flash",
      "light": { "color": "#ffb060", "radius": 6, "ticks": 5 } }
  ],
  "anim_ref": "animation.fendas.capitao_bandido.attack_charge"
}
```

### 3. `guardiao_gelo.attack_cone` (mini-chefe, cone de gelo em área)
Clipe real: `rise=?? ver windup_cone/attack_cone` — ataque em área à frente,
sem avanço do corpo (ranged/AoE conjurado).

```json
{
  "id": "guardiao_gelo.attack_cone",
  "kind": "aoe",
  "phases": {
    "windup":   { "frames": 10 },
    "active":   { "start": 2, "end": 4 },
    "recovery": { "frames": 3 }
  },
  "hitbox": {
    "shape": "cone",
    "offset": [0, 1.2, 0],
    "size":   [4.0, 2.2, 35],
    "forward_lunge": 0.0,
    "tracks_target": true
  },
  "damage": {
    "amount": 10,
    "posture_damage": 14,
    "knockback": { "horizontal": 0.5, "vertical": 0.15 },
    "multipliers": { "perfect_dodge_punish": 1.0, "blocked": 0.4 }
  },
  "cues": [
    { "frame": 0, "vfx": "fendas:telegraph_ring", "sound": "fendas.cast_ice" },
    { "frame": 2, "vfx": "fendas:ice_cone", "sound": "fendas.ice_release",
      "light": { "color": "#60e0ff", "radius": 5, "ticks": 8 }, "camera_shake": 0.06 }
  ],
  "anim_ref": "animation.fendas.guardiao_gelo.attack_cone"
}
```

## Próximos passos (fora deste documento, TS não tocado)

1. Um arquivo `src/combat/golpes.ts` (ou `.json` + loader) com um objeto
   `GOLPES: Record<string, Golpe>` tipado a partir deste schema.
2. `world/enemies.ts` passaria a ler `GOLPES[id].phases/hitbox/damage` em vez
   de valores soltos no switch de `moveIdx` — a telegrafia (`windup`→`attack`)
   e a troca de `fendas:acao` continuam iguais, só os NÚMEROS saem do objeto.
3. `classes/abilities.ts` ganharia a opção de reaproveitar o mesmo formato
   para golpes do JOGADOR (unifica "ataque de inimigo" e "habilidade"
   debaixo do mesmo validador/visualizador de hitbox).
4. Gerar `forward_lunge`/`active.start-end` automaticamente a partir dos
   keyframes de `anim_lib` (o pico de `strike()` já sabe em que frame o
   "impacto" acontece) em vez de preencher à mão — reduziria a
   dessincronização para zero. Ideia: `art_enemies.py` exportar um
   `golpes.json` ao lado das animações, com `active` inferido do overshoot.
5. Uma ferramenta de debug no jogo (overlay de hitbox via partícula) lendo o
   mesmo JSON, para visualizar se o cone/capsula bate com o que o art mostra.
