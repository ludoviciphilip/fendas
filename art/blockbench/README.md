# Rei Sitiado — rebuild em Blockbench headless (prototipo, v0.11)

Prototipo de qualidade: `rei_sitiado.bbmodel` (formato bedrock) substitui o
modelo gerado por `addon/scripts/art_enemies.py::build_rei_sitiado()` por um
modelo com 82 cubos hand-placed, atlas quadrado 256x256 pintado a mao +
textura emissiva separada, e 6 animacoes com easing catmullrom/bezier.

Arquivos deste diretorio:
- `rei_sitiado.bbmodel` — o modelo fonte (edite com os tools headless ou
  Blockbench desktop, nunca os dois ao mesmo tempo no mesmo arquivo).
- `textures/rei_sitiado.png` (256x256, diffuse) e `textures/rei_sitiado_glow.png`
  (256x256, emissive — so pixels de brilho tem alpha) gerados por PIL
  (nao sao pintura manual pixel-a-pixel no Blockbench, sao proceduralmente
  "hand-authored" via Python seguindo as mesmas convencoes dos NPCs: 3 bandas
  de tom por face, outline, rust streak, dobras de pano).
- `previews/` — contact sheets e poses-chave renderizadas para revisao.

## Workflow usado

1. Li `addon/RP/models/entity/rei_sitiado.geo.json` para extrair os nomes de
   bone exatos exigidos pelo controller (`root, body, head, crown, mantoA..D,
   rightArm, sword, leftArm, hook, rightLeg, leftLeg`).
2. Gerei as 103 operacoes de geometria (21 grupos, 82 cubos) com um script
   Python (`gen_ops.py`) e apliquei tudo num unico `bbmodel_edit` (atomic —
   se uma op falha nenhuma e salva).
3. `bbmodel_validate` → 0 erros, so avisos de mirror/interpenetracao
   esperados (coroa torta, manto rasgado assimetrico por lore, armadura em
   camadas que se sobrepoe de proposito).
4. Pintei o atlas em Python/PIL usando os retangulos de UV REAIS que o
   Blockbench atribuiu a cada face (ver pitfall do box-UV abaixo), com
   categorias de material (aco, couro, ouro, osso, capa) e bandas de sombra
   por face (north/up mais claro, east/down mais escuro) para simular luz.
5. `bbmodel_add_texture` (base + glow com `render_mode:"emissive"`) e
   `assign_texture` para todos os 82 cubos.
6. `bbmodel_contact_sheet` (front/3-4/left/back) + `vision` em 3 passes:
   1a passagem revelou um bug critico de UV (ver pitfall 1); 2a passagem
   (depois do fix) confirmou aco/couro/ouro/osso corretos; 3a passagem nas
   poses-chave (windup/attack/death) confirmou leitura das poses e detectou
   que o swing do braço fica atrás do torso em camera 3/4 (documentado como
   limitação, não corrigido neste prototipo).
7. Animacoes: `idle` (respiracao + sway de capa com atraso por camada =
   secondary motion), `move` (caminhada pesada), `windup_slash` (0.7s,
   antecipacao grande: torso recua e gira, braco vai a -130°), `attack_slash`
   (0.5s: swing rapido com overshoot a 70°, impact hold ~0.1s via keyframe
   `step`, depois recovery), `hit` (stagger curto), `death` (2s: ajoelha,
   coroa se solta e rola, capas caem — mesmo beat do spec).
8. `bbmodel_validate_animations` → 0 erros; 3 avisos de `ground_sink`
   (pes afundam no chao durante crouch de impacto e no collapse da morte —
   reduzi os deslocamentos ate ficar em ~0.5 unidades no impacto e ~3 na
   morte, que e aceitavel pro beat de "ajoelhar e virar poeira").
9. Export: `bbmodel_export_bedrock_geometry` / `_export_bedrock_animation`
   (sem `output` — o tool recusa paths fora do `--root`; escrevi os JSONs
   retornados inline em `/home/luis/.hermes/cache/scratch/rei_bb/export/`).
10. Comparação: re-renderizei o geo.json ANTIGO com
    `addon/scripts/render_geo.py` (python3 do sistema — a venv do Hermes não
    tem numpy/PIL) e montei `compare.png` ao lado do contact sheet novo.

## Pitfalls do tool headless (importante para o proximo uso)

1. **Box-UV automatico NAO empacota globalmente.** Criar 82 cubos com
   `box_uv:true` e sem `uv_offset` fez cada cubo calcular seu proprio net a
   partir de (0,0) — ou seja, TODOS os cubos tentam ocupar o canto superior
   esquerdo do atlas e se sobrepoem maciçamente (textura saiu toda
   vinho/capa porque a capa foi pintada por ultimo e "venceu" a sobreposicao
   na maioria dos pixels). Isso NAO e um bug de timing (resolution setada
   antes ou depois de criar os cubos deu o mesmo resultado). Fix: ignore
   `box_uv` automatico para modelos com muitos cubos; calcule voce mesmo um
   retangulo por FACE com um shelf-packer simples (6 faces por cubo,
   `(w,h)`/`(d,h)`/`(w,d)` conforme a face) e grave com `faces: {face:
   {uv:[x1,y1,x2,y2]}}` explicito + `box_uv:false`. Reaplicar via
   `bbmodel_edit update_node` nao pegou de primeira (ver pitfall 2) — editar
   o `.bbmodel` (é so JSON) diretamente com Python e mais confiavel pra isso.
2. `bbmodel_edit update_node {box_uv:false, faces:{...}}` as vezes retorna
   sucesso mas o `.bbmodel` no disco continua com o box_uv antigo (confirmado
   comparando antes/depois); edite o JSON do `.bbmodel` direto quando isso
   acontecer (e so um array `elements[]`, campos `box_uv`/`faces` por cubo,
   `meta.box_uv` no nivel do projeto). Os outros tools (`validate`, `render`,
   `export_*`) so LEEM o arquivo, entao essa edicao manual e segura.
3. `bbmodel_add_texture` usa a chave `image` (nao `source`, que o `--list`
   sugere como "source"). `bbmodel_create` com `overwrite:true` apaga
   texturas e animacoes anteriores — reaplique tudo depois de recriar.
4. `bbmodel_export_bedrock_geometry`/`_animation` recusam `output` fora do
   `--root` do call.ts; para exportar pra fora do workspace (ex.: scratch),
   chame sem `output` e escreva o JSON retornado you mesmo.
5. `bbmodel_get_node` em lote (82 chamadas) funciona mas cada chamada
   reinicia o processo bun — orçe ~1-2s por chamada (~90s pra 82 cubos).
6. Camera `three-quarter`/`front` do `bbmodel_contact_sheet` escondem swings
   de braco que giram majoritariamente no eixo X (o braco gira "pra dentro"
   do torso do ponto de vista da camera); valide poses de ataque tambem pela
   view `right`/`left` antes de aprovar a leitura da animacao.
7. `loop` em `add_animation` espera a string `"once"|"loop"|"hold"`, nao
   booleano, apesar do nome do campo (`loop`).

## Como isso deve entrar no build (ainda nao fiz — so documentando)

`addon/scripts/art_enemies.py::build_rei_sitiado()` deve, no topo da funcao:

```python
BB_GEO = ROOT / "art/blockbench/rei_sitiado.bbmodel"
if BB_GEO.exists():
    # usa o modelo hand-built em vez de gerar geo/textura proceduralmente:
    # 1. exportar geo + anim do .bbmodel (rodando os headless tools, OU
    #    cachear um export já feito em art/blockbench/export/ e so copiar)
    # 2. copiar para addon/RP/models/entity/rei_sitiado.geo.json
    # 3. copiar textures/rei_sitiado.png -> RP/textures/entity/rei_sitiado.png
    #    e textures/rei_sitiado_glow.png -> RP/textures/entity/rei_sitiado_glow.png
    #    (o `_mer.png` e `texture_set.json` do VV continuam vindo do Atlas
    #    atual ou precisam ser recriados a mao — este prototipo nao gerou MER)
    # 4. copiar o animation.json exportado -> RP/animations/rei_sitiado.animation.json
    # 5. PULAR toda a geracao procedural de geo/atlas/animacao pra esse bicho
    #    (continuar escrevendo os componentes da entidade normalmente)
    return copy_blockbench_rei_sitiado(...)
```

**Nomes de animacao que o `rei_sitiado.ac.json` (controller
`controller.animation.rei_sitiado.acao`) exige, por `fendas:acao`:**
`idle` (default/sem acao), `move`,
`ac_1 -> animation.fendas.rei_sitiado.windup_slash`,
`ac_2 -> attack_slash`, `ac_3 -> windup_summon`, `ac_4 -> cast_summon`,
`ac_5 -> windup_shout`, `ac_6 -> attack_shout`, `ac_7 -> windup_charge`,
`ac_8 -> attack_charge`, `ac_9 -> hit`, mais `enrage_phase2`,
`enrage_phase3` e `death` fora do range 0-9 (chamados por outro caminho,
ver `write_entity_full`/`idle_move` em `art_enemies.py`).

Este prototipo cobre **idle, move, windup_slash, attack_slash, hit, death**
(os 6 que o brief pedia). **Faltam** `windup_summon`, `cast_summon`,
`windup_shout`, `attack_shout`, `windup_charge`, `attack_charge`,
`enrage_phase2`, `enrage_phase3` — sem eles, se esse export substituir o
.geo.json/.animation.json do addon hoje, o controller vai cair no estado
`default` (sem tocar animacao) pra `ac_3` a `ac_8`, o que e melhor que
travar mas pior que silencio. Antes de trocar pra valer, complete essas 8
animacoes no mesmo `.bbmodel` (os bones e a estrutura ja estao prontos,
e so repetir o padrao de `windup_slash`/`attack_slash` com os bones certos
pra cada golpe).

## Resultado

- Geometria: 82 cubos (21 grupos/bones), mesmos nomes de bone do modelo
  atual + sub-bones de detalhe (pauldron_r/l, gauntlet_r/l, greave_r/l,
  beard). `bbmodel_validate`: 0 erros.
- Textura: atlas 256x256 (`rei_sitiado.png`) + emissive 256x256
  (`rei_sitiado_glow.png`, olhos e gemas da coroa brilhando).
- Animacoes: idle, move, windup_slash, attack_slash, hit, death — todas com
  catmullrom/bezier, impact hold via `step`, secondary motion na capa (4
  camadas com atraso de fase). `bbmodel_validate_animations`: 0 erros, 3
  avisos de ground_sink menores (pes afundam ~0.5u no impacto, ~3u no
  collapse da morte — aceitavel pro beat de morte, no limite pro impact).
- Export Bedrock (NAO copiado pro addon): `/home/luis/.hermes/cache/scratch/rei_bb/export/`
  (`rei_sitiado.geo.json`, `rei_sitiado.animation.json`, `textures/`).
- Comparacao: `/home/luis/.hermes/cache/scratch/rei_bb/compare.png`.
