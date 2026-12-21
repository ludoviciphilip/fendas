# Motor de Reino — arquitetura técnica (0.12 "Arquipélago Vivo")

> Documento de arquitetura do **Motor de Reino**: o gerador procedural reutilizável que transforma
> qualquer Reino (Arquipélago na 0.12, Segundo Reino na 0.13, ...) numa dimensão infinita explorável,
> construída inteiramente por script em cima de APIs **estáveis** do `@minecraft/server` 2.12.0
> (sem experiments, sem gerador de terreno/bioma nativo — o Bedrock estável não permite isso em
> add-ons). Baseado no código já em produção (`realm/arquipelago.ts`, `realm/islands_v2.ts`,
> `world/placement.ts`, `core/data.ts`) e nos limites reais encontrados nos typings
> (`addon/node_modules/@minecraft/server/index.d.ts`).

## 1. O que já existe e o que o Motor generaliza

Hoje (`realm/arquipelago.ts`) o Arquipélago é uma lista **fixa** de ilhas (`ISLANDS: Island[]`),
cada uma com um `column()` determinístico (SDF de disco + seno) e um `buildIsland()` que roda como
generator dentro de uma ticking area (`withArea`) via `system.runJob` (`awaitJob`). Isso prova o
padrão básico (coluna determinística + job + ticking area), mas:

- **Finito**: toda ilha existe numa lista hardcoded; não há "infinito ao explorar".
- **Sem grade de regiões**: não há conceito de "o que já foi gerado em volta de (x,z)".
- **Gatilho é só o load da dimensão inteira** (`ensureGenerated()` roda tudo de uma vez).
- **Bom reaproveitamento já disponível**: `withArea`/`awaitJob` (ticking area + job), o padrão
  `column()`/SDF, `worldGet/worldSet` chunked (`core/data.ts`), e o próprio
  `world/placement.ts` (grade de região determinística por hash, já usada no Overworld) — o Motor
  de Reino é, em essência, **generalizar `placement.ts` para 3D/aéreo + instanciar o padrão
  `buildIsland` por região em vez de por ilha fixa**.

## 2. Limites de API estáveis que moldam o design

Levantados em `addon/node_modules/@minecraft/server/index.d.ts` (2.12.0):

| API | Limite / comportamento | Implicação pro Motor |
|---|---|---|
| `TickingAreaManager.maxChunkCount` / `.chunkCount` | Teto fixo de chunks ticando **por pack**, compartilhado entre todas as áreas do add-on; `hasCapacity()` consulta antes de criar. | O orçamento de chunks carregados é um recurso global do add-on — o Motor precisa de um **orçamento central** (não cada sistema criando áreas à vontade: dungeons, covis, geração de região, placement.ts do Overworld e viagem de jogador competem pelo mesmo teto). |
| `hasCapacity()` | "Retorna falso também se o comprimento/largura excede o limite de 255 chunks" | Uma única ticking area nunca pode cobrir mais que ~255×255 chunks (4080×4080 blocos) — para "lotes" de geração, várias áreas pequenas e sequenciais, nunca uma mega-área. |
| `createTickingArea()` | Promise resolve quando os chunks **já estão carregados e ticando**; pode nunca resolver numa corrida (visto em produção: ver `withArea`). | Manter o padrão de `withArea` (timeout + retry) no Motor; nunca assumir que a Promise sempre resolve. |
| `system.runJob(generator)` | Orçamento de tempo por tick é interno/opaco (não documentado como número fixo); o generator deve ceder (`yield`) com frequência. Evitar o watchdog é uma questão de **ceder a cada dezenas de operações**, não de medir ms manualmente. | O benchmark (seção 10) mede empiricamente blocos/tick e ms/fatia para calibrar o `N` de operações entre yields, já que a API não expõe o orçamento. |
| `Dimension.fillBlocks(volume, block, options?: BlockFillOptions)` | Preenche um `BlockVolumeBase` inteiro numa chamada; pode lançar `UnloadedChunksError`. | Gerar por **coluna com fillBlocks** (como `buildIsland` já faz) é muito mais barato que `setBlockType` voxel a voxel — confirmado pelo benchmark (seção 10). |
| `Dimension.getBlocks(volume, options: BlockQueryOptions, allowUnloadedChunks?)` | Devolve um `ListBlockVolume` com todos os blocos que batem um filtro (`BlockFilter`), aceita `allowUnloadedChunks` pra não lançar em chunk parcialmente carregado. | Útil pra decoração seletiva (ex.: "ache todo bloco de topo de ilha num raio" sem varrer coluna a coluna manualmente) e para scans de QA/benchmark. |
| `StructureManager` (`createEmpty`, `createFromWorld`, `place`, `saveAs`, `get`) | Permite **salvar estruturas autoradas no mundo/editor e carimbar (`place()`) em runtime**, inclusive em chunks ainda não carregados (ficam na fila). `place()` lança se o destino sai dos limites da dimensão. | Essencial para dungeons/ruínas/templos: autorar uma vez no Blockbench/editor → `createFromWorld()` → `saveAs(id, StructureSaveMode.World)` → distribuir no pacote; o Motor só chama `structureManager.place(id, dim, loc, opts)` — muito mais barato que remontar a estrutura bloco a bloco toda vez. |
| `StructurePlaceOptions.animationMode` (`StructureAnimationMode`) | Permite animar a materialização (blocos aparecendo gradualmente) — efeito de "a ilha se formando" de graça. | Usar no reveal de dungeons/santuários de região (não para o corpo bruto da ilha, que é melhor gerado determinístico via noise pra variar infinitamente). |
| `world.getDynamicProperty` / `setDynamicProperty` | Limite de **32767 caracteres por string individual**; `getDynamicPropertyTotalByteCount()` existe em `World`/`Entity`/`ItemStack` pra monitorar o total ocupado (teto do mundo salvo, vale a pena logar periodicamente). | `core/data.ts` já contorna o limite por string fragmentando em `#0..N` (`worldGet/worldSet`); o Motor usa esse mecanismo, mas para o **registro de regiões geradas** usa bitset compacto (seção 7) em vez de JSON verboso, justamente para não estourar o teto total. |
| Eventos de chunk | **Não existe nenhum `afterEvents`/`beforeEvents` de "chunk carregado" nas APIs estáveis** (confirmado: `WorldAfterEvents` não lista nada parecido; só `playerSpawn`, eventos de bloco/entidade/container). | O único jeito estável de saber "este chunk está pronto" é **ticking area resolvida + `dim.isChunkLoaded()`** — não dá pra reagir a carregamento de chunk de jogador andando (o Motor decide gerar olhando a posição do jogador a cada tick, não por evento). |
| `Dimension.heightRange` | Lido em runtime (`NumberRange`); dimensão customizada define `min_y`/`height_range` no JSON (múltiplos de 16). O Arquipélago atual usa `min_y:0, height_range:320`. | O Motor deve ler `dim.heightRange` em vez de constantes fixas, pra funcionar em qualquer Reino futuro com range diferente (ex.: Segundo Reino "Abismo Submerso" pode querer mais profundidade). |

**Conclusão de limites:** não dá para ter um gerador de terreno nativo nem reagir a "chunk
carregando"; tudo é **pull-based** (poll de posição do jogador a cada N ticks) + **jobs de
geração em ticking areas pequenas e sequenciais** + **fillBlocks por coluna** + **`structureManager`
para prefabs autorados**.

## 3. Grade de região e seed determinístico

Generaliza `world/placement.ts` (`regionOf`, `candidateFor`, `getSalt()`) para o Reino aéreo:

```ts
// src/realm/engine/grid.ts
export interface RegionCoord { rx: number; rz: number; }
export const REGION_SIZE = 96; // blocos por lado (bem menor que os 1500 do Overworld —
                                // regiões aéreas são "bairros" de ilhas, não 1 estrutura rara)

export function regionOf(x: number, z: number, size = REGION_SIZE): RegionCoord {
  return { rx: Math.floor(x / size), rz: Math.floor(z / size) };
}
/** salt único por Reino, gerado 1x e guardado em world dynamic property — igual
 *  getSalt() de placement.ts, mas namespaced por dimensionId pra cada Reino ter o seu */
export function realmSalt(dimId: string): number;
/** hash estável região -> conteúdo: nunca recalculado "ao vivo" por posição do
 *  jogador, só por (salt, dimId, rx, rz) — determinístico entre restarts/clientes */
export function regionSeed(dimId: string, rx: number, rz: number): number;
```

Cada região tem, a partir do `regionSeed`, um **perfil determinístico** resolvido por RNG
(`rng(seed)`, mesmo gerador de `core/util.ts`):
- `biome: RegionBiome` (seção 6);
- `density: number` (0..1, quantas ilhas cabem);
- `altitudeBand: {yLo, yHi}` (varia por distância do centro do Reino — mais perigoso/raro
  quanto mais longe, como vilas raras no Overworld);
- `islandSeeds: number[]` — N sementes de ilha dentro da região, cada uma com seu próprio
  `(cx, cy, cz, r, shape)` resolvido preguiçosamente (só quando a região é de fato visitada).

Isso é **puramente matemático** (sem I/O) até o momento de gerar — qualquer cliente, em qualquer
ordem, calcula a mesma região para as mesmas coordenadas. Só o **registro de "já construído"**
(seção 7) precisa ser persistido.

## 4. Gatilhos de geração

```ts
// src/realm/engine/triggers.ts
export interface GenTrigger { rx: number; rz: number; reason: "proximity" | "lookahead"; priority: number; }

export function triggersFor(players: Player[], realm: RealmDef): GenTrigger[];
```

A cada tick de controle (ex. a cada 10 ticks, não todo tick — custo de iterar jogadores é baixo,
mas o resto do pipeline não), para cada jogador no Reino:

1. **Anel de proximidade**: regiões a até `PROXIMITY_RINGS` (ex. 1) de distância da região atual
   do jogador — garante que o chão sob os pés e ao redor sempre existe.
2. **Look-ahead na direção de viagem**: projeta a posição do jogador `LOOKAHEAD_SECONDS`
   (ex. 4s) à frente usando a velocidade atual (`getVelocity()`) ou, para quem usa correntes de
   vento/planador (0.12), a direção do boost; adiciona a região alvo com prioridade mais alta que
   o anel — é o que evita "pop-in" de ilha brotando debaixo do jogador que está voando rápido.
3. Prioriza e deduplica: um **buffer de prioridade** (fila) global do Reino, não por jogador —
   5 amigos espalhados geram até 5 frentes em paralelo, mas competem pelo mesmo orçamento de
   chunks/jobs (seção 5).

Regiões já marcadas `done` no registro (seção 7) nunca reentram na fila.

## 5. Scheduling e orçamento por tick

Dois orçamentos sobrepostos, pelos limites da seção 2:

- **Orçamento de chunks ticando** (`tickingAreaManager.maxChunkCount`): o Motor mantém **no
  máximo 1–2 ticking areas de geração ativas ao mesmo tempo**, cada uma pequena (≤ ~40×40 chunks,
  bem abaixo do teto de 255 e do teto global do pack), e as **remove assim que o lote termina**
  (replicando `withArea`). As áreas permanentes do Reino (pads/covis, como `LAIRS` hoje) ficam à
  parte, contadas no orçamento total na inicialização.
- **Orçamento de jobs por tick**: 1 job de geração de região por vez (fila serializada, não N
  jobs concorrentes) — `system.runJob` já serializa fatias entre si, mas rodar 2 ilhas em jobs
  paralelos competindo pelo mesmo orçamento de tempo some mais devagar que rodar 1 de cada vez com
  `yield` frequente. A fila do Motor processa **uma região por vez**, mas cada região gera **todas
  as suas ilhas em sequência dentro do mesmo job** (menos troca de ticking area).

```ts
// src/realm/engine/scheduler.ts
export interface JobBudget { yieldEvery: number; /* operações por yield, calibrado pelo benchmark */ }

export class RealmScheduler {
  enqueue(trigger: GenTrigger): void;
  tick(): void; // chamado a cada N ticks por startRealmEngine(); processa 1 item da fila por vez
}
```

Regra prática tirada do benchmark (seção 10): calibrar `yieldEvery` para que cada fatia fique
**abaixo de ~3–5 ms de relógio** (ver `bench_realm.ts`), e nunca disparar duas ticking areas de
geração no mesmo tick.

## 6. Ticking areas: estratégia

- **Transiente de geração**: 1 área por lote de região(ões) sendo construída agora, criada com
  `withArea` (timeout + retry já validado em produção) e **removida no `finally`** assim que o
  job termina — nunca deixada "pra depois".
- **Permanente**: áreas pequenas e fixas só para pontos que precisam ficar sempre simulando sem
  jogador por perto (ex. covis de mini-chefe, como já é feito com `ensureLairAreasRegistered`) —
  mantidas bem abaixo do teto (hoje: 3 áreas de 16×16×16 blocos).
- **Nunca** uma área cobrindo "o Reino inteiro": o limite de 255 chunks por lado e o teto global
  do pack tornam isso inviável a partir de poucas centenas de blocos de raio — a estratégia é
  sempre **várias áreas pequenas, sequenciais, descartáveis**.

## 7. Geração de terreno: noise/SDF + decoração

Mantém o padrão já provado (`column()`/`buildIsland()`), generalizado:

```ts
// src/realm/engine/shapes.ts
export interface IslandShape {
  /** true/false dentro/fora da ilha nesse (dx,dz) relativo ao centro, e a
   *  coluna (topo/fundo) quando dentro — mesma assinatura de column() hoje */
  column(dx: number, dz: number): { top: number; bottom: number } | undefined;
}
/** disco com borda irregular (3-6 harmônicos de seno) — forma padrão das ilhas
 *  pequenas/médias, como as hoje em arquipelago.ts */
export function discIsland(seed: number, r: number, depth: number): IslandShape;
/** SDF composta (union de discos/elipses deslocados) — picos, cadeias de ilhotas,
 *  pontes naturais (como NINHO/MINA/COLMEIAS em islands_v2.ts, mas parametrizado) */
export function composedIsland(seed: number, parts: ShapePart[]): IslandShape;
```

```ts
// src/realm/engine/build.ts
export function* buildIslandBody(dim: Dimension, center: Vector3, shape: IslandShape, palette: BiomePalette): Generator<void, void, void>;
export function* decorateIsland(dim: Dimension, center: Vector3, shape: IslandShape, region: RegionProfile): Generator<void, void, void>;
```

`buildIslandBody` é literalmente o `buildIsland()` atual generalizado: 2 `fillBlocks` por coluna
(corpo + camada superficial) + 1 `setBlockType` pro topo, cedendo a cada ~40 colunas. `decorateIsland`
cobre: plantas (placeFeature/setBlockType esparsos, como `decorateFlourish`), minérios (como
`buildIsland` já faz, amostragem aleatória com `rng`), e **estruturas via `structureManager.place`**
(ruínas/dungeons prefabricadas, ver seção 8).

### Estimativa de desempenho (ver benchmark real na seção 10)
- `fillBlocks` por coluna (2 chamadas de volume vertical + 1 `setBlockType`) é a forma usada em
  produção hoje e é a baseline do benchmark.
- `setBlockType` voxel a voxel (sem fillBlocks) é a comparação "pior caso" — útil só para blocos
  individuais esparsos (minérios, decoração), nunca para o corpo da ilha.
- Números concretos (blocos/s, ms por fatia de job) saem da execução do benchmark no servidor real
  (seção 10) — não fabricados aqui; esse documento declara o método, o benchmark declara os
  valores medidos.

## 8. Biome/região: paleta e identidade

```ts
// src/realm/engine/biomes.ts
export interface BiomePalette {
  id: string;            // "campos_de_pena" | "bosque_de_nuvem" | ...
  top: string; under: string; body: string;
  plants: string[]; trees: string[]; ores: [string, number][];
  mobs: [string, number][];
  ambientParticle?: string; ambientSound?: string;
}
export const REGION_BIOMES: BiomePalette[];
/** escolhido 1x por região a partir do regionSeed — nunca recalculado depois */
export function pickBiome(seed: number, distFromCenter: number): BiomePalette;
```

Como o `Dimension` inteiro só tem 1 bioma real (`minecraft:default_biome` no JSON — ver limite
já documentado no ROADMAP: "céu/neblina do Vibrant Visuals é por bioma real"), a identidade visual
de cada região **não vem do bioma nativo**, vem só de paleta de blocos + partículas ambiente
(`world/ambient.ts` já existe para o Overworld, o Motor generaliza pro Reino) + música/som por
região (checado por distância, como hoje `playersNear`).

## 9. Decoração: plantas, minérios, estruturas (`structureManager`)

- Plantas/minérios: mesma técnica de `buildIsland`/`decorateFlourish` — amostragem `rng`
  determinística sobre a superfície da ilha, operações baratas e esparsas (não precisa de
  benchmark dedicado, já são O(dezenas) por ilha).
- **Dungeons/ruínas/templos**: autorar uma vez no mundo de edição/Blockbench → salvar com
  `structureManager.createFromWorld(id, dim, from, to)` → `saveAs(id, StructureSaveMode.World)`
  (embutido no pacote de mundo ou distribuído via BP — mundo real é mais simples). Em runtime,
  o Motor só chama:
  ```ts
  dim.structureManager.place(structureId, dim, anchor, { animationMode: StructureAnimationMode.Blocks, animationSeconds: 2 });
  ```
  Vantagens sobre remontar bloco a bloco: 1 chamada versus milhares de `setBlockType`/`fillBlocks`,
  suporta posicionar em chunk ainda carregando (fica na fila), e dá a opção de animação de
  "materialização" de graça — ideal para o momento "uma dungeon se revela" quando o jogador chega
  perto. **Ressalva**: `place()` ainda lança se o destino sai dos limites verticais da dimensão —
  o Motor precisa checar `dim.heightRange` antes de ancorar perto do teto/chão.

## 10. Persistência: o que já foi gerado

Registrar **por região**, não por bloco. Como as regiões formam uma grade regular, um **bitset**
(1 bit por região, indexado por `(rx, rz)` normalizado para um range finito e explorado — o Reino
"infinito" na prática tem um raio de exploração prático de milhares de regiões, não literalmente
infinito) é muito mais compacto que o JSON de sítios do Overworld (`SiteRecord` tem campos
nomeados por sítio; aqui cada região só precisa de 1 bit: gerada ou não).

```ts
// src/realm/engine/persistence.ts
export interface RegionBitset { bits: string; /* base64 de um Uint8Array */ w: number; h: number; ox: number; oz: number; }
export function isRegionDone(dimId: string, rx: number, rz: number): boolean;
export function markRegionDone(dimId: string, rx: number, rz: number): void;
```

- Guardado via `worldGet/worldSet` (já fragmenta acima de 30000 chars — `core/data.ts`), mas como
  é binário compacto (1 bit/região) um Reino de 10 000 regiões exploradas usa ~1,25 KB antes do
  base64 (~1,7 KB depois) — ordens de grandeza abaixo do limite por propriedade, e monitorado
  globalmente com `world.getDynamicPropertyTotalByteCount()`.
- Cresce dinamicamente: começa pequeno (`w=h=64` regiões, ancorado perto do centro do Reino) e
  **realoca** (novo array maior, copia os bits antigos) quando um jogador se aproxima da borda —
  o mesmo padrão de "grow array" já usado implicitamente por `worldSet` para JSON, mas aqui com
  bits.
- **Idempotência**: `markRegionDone` só é chamado depois que `buildIslandBody`+`decorateIsland`
  de TODAS as ilhas da região terminam sem exceção (igual ao `isGenerated()`/`GEN_VERSION` atual,
  mas por região em vez de para o Reino inteiro). Uma falha no meio (exceção, restart) deixa a
  região como "não concluída" e ela é regerada do zero na próxima visita — como a geração é
  determinística por seed, regenerar não produz um resultado diferente, só reconstrói o que já
  teria sido construído (não duplica: cada operação sobrescreve os mesmos blocos).

## 11. Spawn de entidades por região

Generaliza `spawnTick()`/`countMobs()`/`inSafeZone()` de `arquipelago.ts`:
- Teto de mobs **por região visitada** (não por Reino inteiro), escalando com jogadores próximos
  (`2 + near.length`, já validado).
- `mobs: [string, number][]` vem da `BiomePalette` da região (seção 8), não mais de uma lista fixa
  por ilha nomeada.
- Zonas seguras (`inSafeZone`) continuam: Santuário do Reino + chegada de cada travessia (pad/
  corrente de vento) — nunca dependente de região, são pontos fixos globais do Reino.
- `world.afterEvents.entitySpawn` + sweep: mantém a limpeza por tag de mobs fora de zona segura
  (mesmo padrão de hoje).

## 12. Descarregamento e limpeza

- Ticking areas de geração já são descartáveis por construção (seção 6) — nada a limpar ali além
  do já existente (`finally { tam.removeTickingArea(id) }`).
- Regiões **não têm "unload" de bloco** (uma vez construídas, os blocos ficam salvos no mundo como
  qualquer outro chunk — o Motor não deleta terreno já gerado). O "cleanup" relevante é:
  - mobs sem jogador perto por tempo X (sweep, já existe o padrão com `sweepSafe`/`countMobs`);
  - entradas da fila de geração (`RealmScheduler`) para regiões que um jogador se afastou antes
    do trigger "lookahead" ser consumido — descarta triggers obsoletos (ver distância atual no
    momento de processar, não só no momento de enfileirar).
- **Nunca** reverter/deletar uma região já marcada `done` automaticamente — isso é destrutivo
  (regra geral do projeto: "nunca apaga o mundo"); só os comandos de admin explícitos (como
  `/fendas:reskin`) tocam blocos já gerados, e sempre com confirmação.

## 13. Multiplayer: 5 amigos espalhados

- A fila do `RealmScheduler` é **global ao Reino**, não por jogador — 5 jogadores em 5 direções
  diferentes geram até 5 "frentes" de regiões pendentes, mas processadas em série (1 job por vez,
  seção 5) por orçamento de chunks/tempo. Prioridade por proximidade real (quem está prestes a
  pisar em chão não gerado fura a fila de quem só está "olhando na direção").
- Cada jogador tem sua própria detecção de look-ahead (seção 4), então o motor não trata "o
  grupo" como um ponto único — em Reinos grandes isso significa 5 frentes de geração possivelmente
  simultâneas na fila, cada uma pequena (1 ticking area de cada vez, trocando rápido).
- Teto de ticking areas simultâneas (seção 6) é o fator limitante real num grupo espalhado: se
  5 jogadores pedem geração ao mesmo tempo em 5 cantos diferentes, a fila processa em ordem de
  prioridade (menor distância até ficar sem chão) — o pior caso visível é "chão atrasando alguns
  ticks para o jogador mais longe da frente", nunca falha, só latência de geração.

## 14. Migração/regeneração (mundos pré-1.0)

- Enquanto o projeto está pré-1.0 (regra já no ROADMAP: "mundo principal... pode ser regenerado
  do zero"), a estratégia mais simples e barata ao trocar a versão do Motor é **bump de versão**
  (como `GEN_VERSION` hoje) + apagar o registro de regiões concluídas (bitset) + deixar o Reino
  reconstruir sob demanda — os blocos antigos ficam fisicamente no mundo (void dimension não
  limpa sozinha), então uma mudança de versão do motor que muda a FORMA das ilhas produz
  "fantasmas" da geração antiga ao lado da nova, a menos que:
  - ou se aceite isso (ilhas antigas continuam existindo, só não recebem mais decoração nova —
    aceitável pré-1.0, documentar visivelmente), ou
  - se recrie o mundo (prática já adotada: "back up e recria o mundo" em vez de migração, quando
    embrionário).
- Pós-1.0 (regra do pilar 4 do design): qualquer mudança no Motor de Reino deve ser **aditiva**:
  novas regiões (ainda não visitadas) usam a nova geração; regiões já `done` nunca são regeradas
  automaticamente. Uma função de migração explícita (`migrarRegiao(rx,rz)`, análoga a `migrate()`
  de `core/data.ts`) pode existir para correções pontuais, sempre opt-in/admin.

## 15. Switch 2 / Realms: considerações de performance

- Switch 2 e Realms têm CPU/memória mais restritas que o PC de desenvolvimento — o orçamento de
  "1 região por vez, fatias curtas" (seção 5) é ainda mais importante lá: preferir **menos
  ilhas por região, mais regiões pequenas** a poucas ilhas gigantes, porque o custo por fatia de
  job escala com a área da coluna, não com o número de ilhas.
- Realms limita quantidade de jogadores simultâneos de qualquer forma (até 10), então o "5 amigos
  espalhados" do pilar de design já é o teto prático de frentes de geração concorrentes.
- Recomenda-se, para o 1.0, uma opção "geração reduzida" (como já existe para partículas/luzes no
  ROADMAP) que diminui o raio dos anéis de proximidade/look-ahead em hardware mais fraco —
  gerar menos à frente custa só em alcance de visão, nunca em corretude.
- `structureManager.place()` com prefabs prontos é mais barato para dungeons do que remontar
  centenas de blocos por script a cada visita — prioridade alta para Switch 2/Realms.

## 16. Modos de falha

| Falha | Sintoma | Mitigação |
|---|---|---|
| `createTickingArea` nunca resolve (corrida pós-remoção, já visto em produção) | Geração trava silenciosamente | `withArea`-style: timeout + 1 retry + log, nunca espera para sempre (já implementado, reaproveitar). |
| `hasCapacity()` falso (orçamento de chunks do pack esgotado) | Geração não dispara, log de aviso | Fila do scheduler espera 1 slot livre; nunca força a criação sem checar. |
| `fillBlocks`/`setBlockType` lança `UnloadedChunksError` em borda de ticking area | Coluna incompleta, buraco na ilha | Área de geração sempre com margem (R*1.2+ como hoje) além do raio real da forma; `try/catch` por coluna loga e segue (não aborta o job inteiro). |
| `structureManager.place()` lança (destino fora dos limites verticais) | Dungeon não aparece, exceção no job | Checar `dim.heightRange` e a bounding box da estrutura antes de chamar `place()`; log + skip, nunca crash do job. |
| Bitset de regiões cresce além do previsto (jogador foge MUITO longe do centro) | Realoc grande, possível estouro do teto de dynamic property total | Realocar em passos (dobrar, não "do tamanho exato pedido") e logar `getDynamicPropertyTotalByteCount()` periodicamente; se aproximar do teto, considerar comprimir/podar regiões muito antigas do registro mantendo os blocos (só o registro "sabe que já foi feito" pode ser esquecido com segurança, pior caso é regenerar — idempotente). |
| 2 jobs de geração disputando a mesma região (corrida, visto em produção nos covis) | Ilha duplicada/parcial, 2 entidades-chefe nascendo juntas | Set `generatingNow`/guarda de "último spawn há <N ticks" (já usado em `placement.ts`/`lairTick`) — reaproveitar literalmente o mesmo padrão no scheduler do Motor. |
| Watchdog por fatia de job muito longa (muitas operações entre `yield`) | Script trava/avisa, pior caso: kick | `yieldEvery` calibrado pelo benchmark (seção 10), nunca "chutado"; reduzir se o benchmark mostrar picos de ms/fatia perto do limite percebido do watchdog. |
| Look-ahead gera regiões na direção errada (jogador mudou de direção rápido) | Geração "desperdiçada" à frente, chão atrasado atrás | Baixo custo real (região já fica marcada `done`, nunca é regerada à toa); não é bug, é só eficiência sub-ótima — aceitável. |

## 17. Layout de módulos TS proposto

```
src/realm/engine/
  grid.ts         // regionOf, regionSeed, realmSalt — grade determinística (seção 3)
  triggers.ts     // GenTrigger, triggersFor — proximidade + look-ahead (seção 4)
  scheduler.ts     // RealmScheduler, JobBudget — fila serializada + orçamento (seção 5)
  shapes.ts       // IslandShape, discIsland, composedIsland — SDF/noise (seção 7)
  build.ts        // buildIslandBody, decorateIsland — generators com yield (seção 7)
  biomes.ts       // BiomePalette, REGION_BIOMES, pickBiome (seção 8)
  structures.ts   // wrappers finos sobre structureManager (criar/salvar/colocar prefabs, seção 9)
  persistence.ts  // RegionBitset, isRegionDone, markRegionDone (seção 10)
  spawns.ts       // spawnTick generalizado por região (seção 11)
  realm.ts        // RealmDef (agrega tudo acima por Reino), startRealmEngine(realm)
```

`RealmDef` é o ponto de entrada que cada Reino (Arquipélago 0.12, Segundo Reino 0.13, ...)
instancia:

```ts
export interface RealmDef {
  dimensionId: string;
  regionSize: number;
  center: Vector3;         // Santuário/hub do Reino, sempre pré-gerado (nunca entra na fila)
  biomes: BiomePalette[];
  lookaheadSeconds: number;
  proximityRings: number;
}
export function startRealmEngine(realm: RealmDef): void; // registra os runIntervals do Motor
```

`realm/arquipelago.ts` continua dono do Santuário/Trono/pads/covis (conteúdo nomeado, único por
Reino) e passa a **delegar** a geração das ilhas "genéricas" de cada região ao Motor — migração
incremental, não substituição de uma vez (mesmo espírito do ROADMAP: "0.13 já nasce com o Motor de
Reino", ou seja, a 0.12 pode co-existir com as ilhas nomeadas atuais enquanto introduz o motor para
o restante do espaço aéreo).

## 18. Plano de benchmark

Protótipo em `addon/src/test/bench_realm.ts` (scriptevent `fendas:benchrealm [N] [fill|voxel]`),
importado em `src/test-entry.ts` (só build de teste). Mede, numa área isolada e bem longe de
qualquer conteúdo real do Arquipélago:

1. Gera N "ilhas de ruído" (mesma forma SDF de disco usada em `arquipelago.ts`) numa grade
   espaçada, dentro de **uma única ticking area** (padrão `withArea`), via `system.runJob`.
2. Dois modos comparáveis:
   - `fill`: 2 `fillBlocks` por coluna + 1 `setBlockType` do topo (o padrão real de produção).
   - `voxel`: `setBlockType` bloco a bloco (comparação de custo, nunca usado em produção para o
     corpo da ilha).
3. Em cada `yield` do generator, registra `{ tick: system.currentTick, t: Date.now(), blocks }`.
4. No fim, agrega:
   - **blocos/s** (total de blocos / tempo de relógio total);
   - **blocos/tick** médio e pico (soma de blocos colocados agrupada por `system.currentTick`);
   - **ms/fatia** médio e pico (delta de `Date.now()` entre fatias consecutivas — limite superior
     do custo real de cada fatia, já que inclui o tempo até a tick seguinte ser processada).

### Como rodar
No servidor de teste (`fendas-teste`), com cheats/console:
```
scriptevent fendas:benchrealm 12 fill
scriptevent fendas:benchrealm 12 voxel
scriptevent fendas:benchrealm 40 fill
```
Os resultados aparecem no log (`[Fendas] [benchrealm] ...`, prefixo de `log()`): blocos totais,
ticks usados, blocos/s, blocos/tick (média/pico) e ms/fatia (média/pico), por modo e por N —
dados reais para calibrar `REGION_SIZE`, densidade de ilhas por região e `yieldEvery` do
`RealmScheduler` antes de generalizar o Motor para o resto do Arquipélago.

**Este benchmark não foi executado por este agente** (não há acesso ao servidor de teste nesta
tarefa — outro agente o possui). O protótipo compila limpo (`npx tsc --noEmit -p .`, verificado)
e está pronto para o agente dono do servidor rodar os comandos acima e colar os números de volta
neste documento (seção a preencher após a primeira execução real).
