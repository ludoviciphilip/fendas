# Blockbench assets — `art/blockbench/` (v0.11)

Pipeline hibrido (ver skill `fendas-minecraft-rpg`): bosses/criaturas podem ser
modelados a mao em Blockbench headless em vez de gerados proceduralmente por
`addon/scripts/art_*.py`. Quando um `.bbmodel` + manifest existem para um id,
**Blockbench e dono daquele asset**: os geradores Python param de escrever a
geometria/textura/animacao dele (continuam escrevendo o resto: BP entity, RP
entity.json, animation/render controllers) e `addon/scripts/bb_import.py`
(rodado logo depois dos geradores em `scripts/build.sh`) exporta o `.bbmodel`
para dentro do RP usando os MESMOS nomes/identificadores que o gerador teria
usado, para que entity.json/controllers continuem batendo.

## Regra "Blockbench e dono deste asset"

Um id passa a ser dono do Blockbench quando existem os dois arquivos:
- `art/blockbench/<id>.bbmodel` — o modelo fonte.
- `art/blockbench/<id>.json` — o manifest sidecar (formato abaixo).

`anim_lib.bb_manifest(id)` (usado por `write_entity_full` em
`art_enemies.py`, compartilhado por `art_bestiario.py` que importa a mesma
funcao) retorna `None` se QUALQUER um dos dois faltar — um `.bbmodel` sem
manifest (ainda em edicao) e tratado como "nao pronto", o gerador procedural
continua no comando normalmente. So' quando os dois existem o gerador:
1. ainda CONSTROI o geo/atlas em memoria (o `build_<id>()` nao muda), so' nao
   escreve esses arquivos no RP;
2. escreve animation_controllers (`<id>.ac.json`), render_controllers
   (`<id>.rc.json`, se o manifest declarar textura `glow`) e `<id>.entity.json`
   referenciando os nomes de animacao/geometria do MANIFEST (nao os que o
   atlas/geo em memoria teriam gerado);
3. continua escrevendo o BP entity (`write_bp`) normalmente — isso nunca muda.

`bb_import.py` roda depois (mesmo `scripts/build.sh`) e escreve os arquivos
que faltaram: `RP/models/entity/<id>.geo.json`, `RP/animations/<id>.animation.json`,
`RP/textures/entity/<id>.png[_glow][_mer].png` + `.texture_set.json`.
A ordem relativa dos dois passos no `build.sh` nao importa pro resultado final
(so' importa que ambos rodem no mesmo build) porque cada um escreve um
conjunto de arquivos disjunto.

### Formato do manifest (`art/blockbench/<id>.json`)

```json
{
  "entity": "rei_sitiado",
  "generator": "art_enemies",
  "geometry_identifier": "geometry.fendas.rei_sitiado",
  "animations": ["idle", "move", "windup_slash", "..."],
  "textures": {
    "color": "rei_sitiado",
    "glow": "rei_sitiado_glow",
    "mer": "rei_sitiado_mer"
  }
}
```
- `entity`: id da entidade (igual ao nome do `.bbmodel`; opcional, default =
  nome do arquivo).
- `generator`: qual gerador Python e' dono do resto da entidade (so'
  documentacao/auditoria, nao e' lido por codigo).
- `geometry_identifier`: identificador Bedrock que o `.bbmodel` deve exportar
  (setar via `bbmodel_edit {op:"set_model_properties", model_identifier:...}`
  — um `.bbmodel` novo tem `model_identifier` vazio e exporta
  `"geometry."`, o que NAO bate com o que o RP entity.json espera. `bb_import.py`
  avisa em stderr se nao bater).
- `animations`: lista EXATA dos nomes curtos que o `.bbmodel` deve ter — tem
  que cobrir tudo que o `<id>.ac.json` referencia (ver `acao_map` do
  `build_<id>()`), senao o controller cai em `default` silenciosamente pros
  estados sem clipe.
- `textures.color/glow/mer`: nomes finais (sem `.png`) que vao parar em
  `RP/textures/entity/`. `bb_import.py` procura o PNG fonte em
  `art/blockbench/textures/<bbmodel_stem>[_glow][_mer].png` primeiro, com
  fallback pro nome declarado direto. `glow` ausente/null = sem camada
  emissiva (so' 1 render controller, sem MER/texture_set).

## `matriarca_ninho` / `vagoneta_devoradora` / `rainha_mel_cristal` — status (v0.11)

3 mini-chefes do Arquipélago, construídos via `art/blockbench/build_bb_bosses.py`
(ferramenta local, não roda no build.sh): reusa `art_mobs.Geo/Atlas` (mesmo
shelf-packer/pintura dos geradores) + `art_enemies.make_action_anim/
make_death_anim` (catmullrom com antecipação/overshoot) via `bbgen.py`, que
converte o resultado num `.bbmodel` real (`bbgen.geo_to_bbmodel`).
`matriarca_ninho`: 76 cubos (porte do gerador + cauda em leque nova + asas
dobradas no repouso, que antes ficavam "avião de papel" horizontal — fix
aplicado depois da 1ª revisão visual). `vagoneta_devoradora`: 90 cubos
(chassi em 3 segmentos tapered + crosta de minério em calombos irregulares +
22 dentes + rodas com raios + correntes, bem acima dos 17 cubos do gerador).
`rainha_mel_cristal`: 75 cubos (trono de favo hexagonal + abdômen afunilado
em 4 segmentos + 6 pernas articuladas + coroa de 8 pontas de cristal + asas
em 2 camadas — tinha um bug de sinal que escondia as asas dentro do corpo,
corrigido na 2ª revisão). `bbmodel_validate`: 0 erros nos 3 (56–222 avisos,
interpenetração esperada em penas/favo/espinhos). `bbmodel_validate_animations`:
0 erros, só `ground_sink` nos beats de impacto conhecidos. Teste de integração
completo (`art_bestiario.py` + `bb_import.py` com `FENDAS_ADDON_ROOT` em
scratch): `anims missing=[]` e `tex={color,glow,mer}=True` nos 3.
`previews/<id>_contact.png` (6 vistas), `_keypose_*.png` (pose de ataque),
`<id>_OLD.png` vs `_NEW.png` (comparação direta com o `.geo.json` que o
gerador produzia antes do Blockbench assumir o asset).

## Arquipélago — 9 criaturas COMUNS + brisante — status (v0.11)

`gralha_tempestade`, `harpia_penhasco`, `sentinela_marmore`, `atirador_quartzo`,
`escavador_automato`, `zangao_celestial`, `guardia_favo`, `espectro_vento`,
`brisante`: construídos via `art/blockbench/build_bb_arquipelago_comuns.py`
(ferramenta local, igual `build_bb_bosses.py`): reusa a MESMA geometria/pintura
que `addon/scripts/art_bestiario.py` já define pra essas 8 (`art_mobs.py` pro
brisante) + reforço de detalhe (camadas outer com `inflate`, cubos pequenos de
acabamento — fivelas, rebites, friso, lascas de cristal) pra sair da faixa
13–38 cubos do gerador puro e entrar em 35–90 (final: 35–40 cada). `bbgen.py`
converte pro `.bbmodel`; `idle`/`move` (e `spin` do brisante) viraram keyframes
catmullrom reais com movimento secundário por atraso de fase
(`bbgen.sine_bone_track(phase=...)`): ponta de asa atrasada em relação à asa
(gralha/harpia), cauda atrasada em relação ao corpo (gralha), antenas/crista
atrasadas (guardia_favo/gralha), farrapos do manto em 3 camadas com fases
diferentes + fiapos de vento orbitando (espectro_vento), asas de inseto em
ciclo de vibração curto de 0.18s (zangao_celestial), fragmentos/satélites
cristalinos com fase crescente (brisante). Windup/attack/recovery/hit/death
continuam EXATAMENTE os mesmos nomes/durações que `art_bestiario.py` define
(contrato com `enemies.ts`) — só idle/move/spin passaram a ser propriedade do
Blockbench.

`harpia_penhasco` mantém as DUAS asas (pedido do jogador, já fixado no
gerador — não reintroduzir asa única). `brisante`: `art_mobs.py::build_brisante()`
foi ajustado pra honrar `anim_lib.bb_manifest("brisante")` igual
`build_zefira()` — quando o `.bbmodel`+manifest existem, Blockbench é dono de
`idle`/`move`/`spin` (keyframes); `look`/`attack` (dependem de
`query.target_x/y_rotation`/`variable.attack_time`, avaliados pelo motor a
cada frame) continuam escritos à mão, só que num arquivo separado
(`brisante_procedural.animation.json`, convenção de arquivos disjuntos).

Validação (`bbmodel_validate` / `bbmodel_validate_animations`, todas as 9): 0
ERROS em todas — avisos (5–42, interpenetração esperada em penas/armadura
sobreposta/manto). Revisão visual (≥2 passes de vision por modelo): sheet
comparativo OLD-vs-NEW combinado (`previews/arquipelago_comuns_compare_sheet.png`)
+ 3 colagens de contact sheet 6-vistas por criatura
(`previews/collage_0.png` a `collage_2.png`, 3 criaturas cada) + sheets
individuais `previews/<id>_contact.png` e `previews/<id>_compare.png` — sem
geometria quebrada/partes flutuantes; silhuetas mais orgânicas e em camadas
que o gerador puro.

Teste de integração completo (`art_bestiario.py` + `art_mobs.py` + `bb_import.py`
com `FENDAS_ADDON_ROOT` em scratch, rodado com `env -i` pra garantir isolamento
real de ambiente — ver pitfall abaixo): todas as 9 com `anims missing=[]` e
`tex={color:True, glow:True, mer:True}`; sweep `json.load` em `RP/**`+`BP/**`:
0 erros; `git status --porcelain -- addon/RP addon/BP` vazio antes/depois (nada
vazou pro addon real).

**Pitfall confirmado nesta rodada** (já suspeitado na skill, agora reproduzido
e isolado): rodar os geradores com `export FENDAS_ADDON_ROOT=... && cd ... &&
python3 ...` numa única chamada de shell encadeada escreveu nos 3 passos
normalmente no scratch, MAS o teste de integração anterior (mesma sessão,
chamada separada) tinha deixado o addon real sujo (confirmado por
`git status --porcelain` + diff idêntico byte-a-byte com o scratch) mesmo com
a env var aparentemente correta. Revertido com `git checkout -- addon/RP
addon/BP && git clean -fd addon/RP addon/BP` (seguro: nenhum outro child
buildava no momento) e o build foi refeito com `env -i PATH="$PATH"
HOME="$HOME" FENDAS_ADDON_ROOT=... python3 ...` (ambiente limpo, sem
herança de shell) nos 3 passos, cada um verificado com `git status
--porcelain` vazio imediatamente depois — rodar SEMPRE dessa forma (isolada)
e SEMPRE conferir o diff logo após cada passo, não só no final.

## `zefira` — status (v0.11)

Boss-mãe do Arquipélago (`build_zefira()` em `addon/scripts/art_mobs.py`) —
Luis ama o modelo atual ("absurdamente bom"): **não redesenhado**, só trazido
pro Blockbench e refinado. 51 cubos (os 47 originais + bainha dourada fina no
corpete, sombra sutil sob a franja, gema ciano central na tiara, trim na
bainha do manto — nenhum muda a silhueta/paleta aprovadas, ver
`previews/zefira_before_after.png`).

Particularidade desta entidade (diferente de todos os outros bosses
convertidos): Zéfira usa só 4 animações, todas MOLANG procedural
(`query.life_time`, `query.modified_move_speed`, `query.target_x/y_rotation`,
`variable.attack_time`), sem `animation_controller`/`fendas:acao` — não há
estados discretos de ataque/fase que a IA (`src/boss/zefira.ts`) dispare (ela
só usa o ataque corpo-a-corpo vanilla + partículas pros feitiços "olho"/
"raios"). Isso significa:
- `idle`/`move`: SÃO reproduzíveis como keyframes catmullrom reais (amostrando
  as mesmas curvas senoidais que o molang usava) — Blockbench é dono delas.
  Movimento secundário: ponta da asa com atraso de fase em relação à
  secundária/coberteira (`phase=` em `bbgen.sine_bone_track`, adicionado nesta
  rodada), cabelo com atraso crescente por elo, halo com bob vertical +
  rotação, tiara com sway leve, manto em 2 camadas de fase.
- `look`/`attack`: dependem de valores avaliados pelo motor a cada frame
  (rastreio de cabeça, tempo de ataque vanilla) — um clipe de keyframes fixos
  NÃO reproduz isso, então continuam escritos à mão em
  `art_mobs.py::build_zefira()`, só que num arquivo separado
  (`zefira_procedural.animation.json`) pra não colidir com o que
  `bb_import.py` escreve em `zefira.animation.json` (convenção de arquivos
  disjuntos).
- Showcase extra no `.bbmodel`/manifest (`windup_attack`, `attack_impact`,
  `recovery`, `cast_summon`, `enrage_phase2`, `enrage_phase3`, `hover_idle`):
  golpes com antecipação + overshoot de impacto + hold (`anim_lib.
  weighted_action_bones`, movimento secundário cabelo/manto via `secondary=`),
  poses de invocação/fúria mais dramáticas (asas bem abertas, halo subindo/
  girando mais rápido, braços erguidos) e um hover idle mais flutuante/gracioso
  alternativo. **Ficam disponíveis no RP (`/playanimation`, dev) mas NÃO são
  disparadas automaticamente**: a IA atual não tem nenhum hook de controller/
  property pra isso — reportado honestamente a Luis em vez de inventar um
  hook que não existe; se ele quiser essas fases/poses ativas em jogo, precisa
  de uma integração pequena em `zefira.ts` (ex.: `fendas:acao` property +
  `.ac.json`) fora do escopo deste trabalho de arte.

Arquivos: `zefira.bbmodel` (`model_identifier` = `geometry.fendas.zefira`,
28 bones incl. os novos `hairBack1-3`/`tiara`/`halo`/`halo_s0-9`/`cloudSwirl`
já existentes antes, iguais aos esperados por `art_mobs.py`/sem mudança de
nomes), `zefira.json` (manifest, `generator: art_mobs`), `textures/zefira*.png`
(686×18 — mesmo shelf-packer em tira do gerador original, não um atlas
quadrado, porque é a textura já aprovada por Luis), `previews/zefira_*`
(contact sheet novo vs. render antigo, GIFs/sheets de `idle`/`move`/
`windup_attack`/`attack_impact`/`cast_summon`/`enrage_phase2`/`enrage_phase3`/
`hover_idle` em 3 câmeras — three-quarter esconde rotações em X dos braços,
confirmado em `front`/`right`, ver pitfall 9 do `rei_sitiado` acima).

`addon/scripts/art_mobs.py::build_zefira()` ajustado: quando
`anim_lib.bb_manifest("zefira")` existe, pula geo/textura/`idle`/`move` (viram
responsabilidade de `bb_import.py`) mas continua escrevendo `look`/`attack`
(arquivo separado), `RP/entity/zefira.entity.json`,
`RP/render_controllers/zefira.rc.json` — SEM BP próprio (BP/entities/
zefira.json é escrito por `gen_assets.py`, inalterado). `bbgen.sine_bone_track`
ganhou parâmetro `phase` (atraso de fase em loops, pra wing-tip-lag/cabelo).

Validação: `bbmodel_validate` 0 erros/26 avisos (interpenetração esperada em
penas/camadas). `bbmodel_validate_animations` 0 erros/2 avisos (`ground_sink`
na ponta da asa em `idle`/`hover_idle`, aceitável — boss voadora, "chão" é
irrelevante). Teste de integração completo em
`/home/luis/.hermes/cache/scratch/zefira_bbint/addon`: `art_mobs.py` (+ os
outros 7 bosses já convertidos) → `bb_import.py` →
`zefira: geo=['geometry.fendas.zefira'] anims=9 missing=[] tex={color:True,
glow:True, mer:True}`; sweep `json.load` em todo `RP/**` + `BP/**`: 0 erros;
`git status --porcelain -- addon/RP addon/BP` vazio (nada vazou pro addon
real).

## `rei_sitiado` — status (completo, v0.11)

Cobre as 14 animacoes que `rei_sitiado.ac.json` (controller
`controller.animation.rei_sitiado.acao`, por `fendas:acao`) + os caminhos de
`enrage_phase2/3`/`death` fora do range 0-9 exigem: `idle`, `move`,
`windup_slash`, `attack_slash`, `windup_summon`, `cast_summon`,
`windup_shout`, `attack_shout`, `windup_charge`, `attack_charge`,
`enrage_phase2`, `enrage_phase3`, `hit`, `death`.

Duracoes batem EXATAMENTE com `art_enemies.py::build_rei_sitiado()` (que por
sua vez `enemies.ts` copia em `T(...)` hardcoded — nao mudar um lado sem o
outro): `windup_slash=0.6s`, `attack_slash=0.3s`, `windup_summon=1.0s`,
`cast_summon=0.6s`, `windup_shout=1.0s`, `attack_shout=1.4s`,
`windup_charge=1.0s`, `attack_charge=0.5s`, `enrage_phase2=1.0s`,
`enrage_phase3=1.0s`, `hit=0.25s`, `death=2.0s` (`idle=2.6s`/`move=1.1s`
loop, livres).

Arquivos:
- `rei_sitiado.bbmodel` — fonte (83 cubos: os 82 originais + `head_back`,
  uma placa atras do craneo pra nao ler como caixa careca de qualquer
  angulo). `model_identifier` setado para `geometry.fendas.rei_sitiado`.
- `rei_sitiado.json` — manifest (ver formato acima).
- `textures/rei_sitiado.png` (256x256) — paleta metalica clareada (~640px
  regraved: cinzas de baixa saturacao com valor 0.25-0.75 subiram ~28% de
  brilho, mantendo matiz/saturacao pra nao lavar ouro/osso/manto) + placa
  traseira da cabeca pintada; `rei_sitiado_glow.png` (olhos/gemas da coroa);
  `rei_sitiado_mer.png` (novo: metalness alto nas regioes cinzas/aco,
  roughness menor no metal, emissive = alpha do glow) + `.texture_set.json`.
- `previews/` — `contact_rest.png` (6 vistas em repouso), `key_poses_final.png`
  (12 poses de acao), `sword_arc_fixed.png` (fix do swing, ver abaixo).

### Fix do swing da espada (pedido explicito da brief)

O braco direito so' com rotacao X/Z nao aparece: o manto (`mantoA..D`,
16->10 unidades de largura) cobre toda a silhueta lateral do torso (braco
fica em x=±5, manto cobre x=-8..8) em QUALQUER camera testada
(front/three-quarter/right/left) — nao e' so' um angulo de camera ruim, e'
geometria (capa larga na frente do corpo). Fix aplicado: alem de aumentar a
rotacao Z (arco lateral) no `windup_slash`/`attack_slash`, o braco ganhou
keyframes de `position` empurrando-o pra fora (+x) e pra frente da capa (+z)
durante o swing, o suficiente pra espada/antebraco ficarem visiveis na frente
do manto em vez de atras dele (ver `previews/sword_arc_fixed.png`: espada e
gauntlet visiveis na lateral direita, olhos brilhando). Limitacao conhecida
que sobra: o arco ainda e' mais "espada na cintura" que um swing dramatico —
alargar mais a `position` deixaria o braco visualmente desconectado do
ombro; nao fiz isso.

### Pitfall extra encontrado nesta rodada (alem dos ja documentados abaixo)

8. Os `animators` de uma animacao sao indexados pela chave do dict ser o
   **UUID do GRUPO/bone** (nao um UUID aleatorio novo) — o campo `name`
   dentro do animator e' so' um label de exibicao, NAO e' usado por
   `bbmodel_validate_animations`/export pra resolver qual bone e' animado.
   Criar uma animacao nova com `{uuid4(): {"name": "rightArm", ...}}` passa
   no append do JSON mas falha a validacao com "animates X, which is not a
   group in this model" (22 erros na primeira tentativa). Pegue o uuid real
   em `bbmodel.groups` (lista `{uuid,name,...}`) e use ELE como chave.
9. Camera `three-quarter` do `bbmodel_render` reproduz pose por pose (`time`/
   `animation`) mas em varias poses testadas (charge/shout/summon/enrage) a
   silhueta renderizada saiu visualmente IDENTICA a` rest apesar de
   `bbmodel_sample_pose` confirmar que a rotacao mudou numericamente —
   suspeita de que o angulo isometrico dessa camera, combinado com rotacoes
   majoritariamente no eixo X de bones proximos do centro do corpo, nao
   desloca pixels o suficiente pra humanos notarem na miniatura. Sempre
   confirme poses de acao tambem com `front`/`right`/`left`, nunca so'
   `three-quarter` (reforca o pitfall 6 abaixo).
10. `bbmodel_edit {op:"set_model_properties", model_identifier:...}` e'
    obrigatorio num `.bbmodel` novo — o default e' string vazia, que exporta
    como identificador Bedrock `"geometry."` (sem namespace), quebrando
    silenciosamente o RP entity.json (`geometry.default` nao bate com nada).

## Validacao desta rodada

- `bbmodel_validate`: 0 erros, 38 avisos (mirror/interpenetracao esperados
  por design: coroa torta, manto rasgado assimetrico, armaduras em camada).
- `bbmodel_validate_animations`: 0 erros, 4 avisos `ground_sink` (pes afundam
  um pouco durante o agachamento do `windup_charge`/`attack_charge` e nos
  beats ja conhecidos de `hit`/`death` — aceitavel pros beats de impacto).
- Build-chain real testado em `/home/luis/.hermes/cache/scratch/bbint/addon`:
  `art_enemies.py` (gera BP+controllers+entity.json referenciando o
  manifest, PULA geo/textura/animation.json) -> `bb_import.py` (exporta e
  escreve os arquivos que faltaram). Verificado por script:
  - `geo.json` identifier == RP entity.json `geometry.default` ==
    `geometry_identifier` do manifest: `geometry.fendas.rei_sitiado` nos 3.
  - as 14 animacoes que `rei_sitiado.ac.json` referencia (mais `enrage_*`/
    `death`) existem tanto no `entity.json` quanto no `animation.json`
    exportado: 0 faltando.
  - as 4 texturas (`color`/`glow`/`mer`/`texture_set.json`) existem em
    `RP/textures/entity/`.
  - sweep de `json.load` em todo `RP/**/*.json` + `BP/**/*.json`: 0 erros de
    parse.
  - `render_geo.py` no `.geo.json` EXPORTADO (nao o `.bbmodel`) confirma
    visualmente que o modelo que vai pro jogo e' o mesmo revisado no
    Blockbench.

## Pitfalls do tool headless (gerais, de uso continuo)

1. **Box-UV automatico NAO empacota globalmente.** Criar muitos cubos com
   `box_uv:true` e sem `uv_offset` faz cada cubo calcular seu proprio net a
   partir de (0,0) — todos se sobrepoem no canto superior esquerdo. Fix:
   calcule voce mesmo um retangulo por FACE com um shelf-packer simples e
   grave com `faces: {face: {uv:[x1,y1,x2,y2]}}` explicito + `box_uv:false`.
2. `bbmodel_edit update_node {box_uv:false, faces:{...}}` as vezes retorna
   sucesso mas o `.bbmodel` no disco continua com o box_uv antigo; editar o
   JSON do `.bbmodel` direto (so' um array `elements[]`) e' mais confiavel.
   Os outros tools (`validate`, `render`, `export_*`) so' LEEM o arquivo,
   entao essa edicao manual e' segura — so' use o uuid REAL do bone (ver
   pitfall 8 acima) quando adicionar `animators` manualmente.
3. `bbmodel_add_texture` usa a chave `image` (nao `source`). `bbmodel_create`
   com `overwrite:true` apaga texturas e animacoes anteriores.
4. `bbmodel_export_bedrock_geometry`/`_animation` recusam `output` fora do
   `--root` do call.ts; pra escrever fora do workspace, chame sem `output` e
   escreva o JSON retornado voce mesmo (e' isso que `bb_import.py` faz).
5. `bbmodel_get_node` em lote funciona mas cada chamada reinicia o processo
   bun — orce ~1-2s por chamada.
6. Camera `three-quarter`/`front` do `bbmodel_contact_sheet`/`bbmodel_render`
   escondem swings de braco que giram majoritariamente no eixo X; valide
   poses de ataque tambem pela view `right`/`left` (e veja pitfall 9).
7. `loop` em `add_animation` espera a string `"once"|"loop"|"hold"`, nao
   booleano.
8-10. ver secao acima (animators por uuid de grupo, camera three-quarter
   as vezes nao mostra diferenca de pose, `model_identifier` vazio).

## NPCs do Santuário (`npc_herdeiro_r0`, `npc_ventano_r1`)

Fonte: `build_npc_santuario.py` (grava `.bbmodel` + texturas; rodar com `/usr/bin/python3`). Seguem as
figuras dos `*_lineup_1.webp`, que valem mais que o texto de `docs/concept/racas/`. Sheet com o
concept ao lado: `previews/npc_santuario_v3.png` (renders com +40% de exposição).

<<<<<<< HEAD
## NPCs Herdeiro r1/r2/r5 (`build_npc_herdeiro.py`)

Mestre, missões e guarda, seguindo as figuras 2, 3 e 6 de `herdeiro_lineup_1.webp` (mesmo estilo do
Mercador; rodar com `/usr/bin/python3`). Sheet: `previews/npc_herdeiro_v3.png` (renders com +25% de
exposição). Atenção: na vista `front` do Blockbench, -X aparece à DIREITA de quem olha.
=======
## NPCs Ventano (`npc_ventano_r0/r2/r5`)

Fonte: `build_npc_ventano.py` (mercador, missões, guarda; mesma escala/pintura do Oráculo). Sheet:
`previews/npc_ventano_v3.png` (renders com +35% de exposição). Bones extras: `mantle`, `core`
(astrolábio), `lantern` (sino), `tail` (flâmula). +X do Blockbench é o lado esquerdo de quem olha de
frente: `rightArm` fica em +X.
>>>>>>> art/ventano
