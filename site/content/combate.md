# Combate

Combate de **stamina e mana**, estilo *soulslike*: cada ação custa um recurso, e gerenciar esse custo é a
diferença entre vencer e tomar uma surra.

<div class="inline-row">
<div class="ic"><img src="assets/icons/celeste_sword.png" alt="Celeste Sword"><span>Celeste Sword</span></div>
<div class="ic"><img src="assets/icons/dawn_mace.png" alt="Dawn Mace"><span>Dawn Mace</span></div>
<div class="ic"><img src="assets/icons/gale_spear.png" alt="Gale Spear"><span>Gale Spear</span></div>
<div class="ic"><img src="assets/icons/runic_axe.png" alt="Runic Axe"><span>Runic Axe</span></div>
</div>

## Golpes

- **Atacar** = golpe leve (12 stamina).
- **Agachar + Atacar** = golpe pesado (28 stamina, dano ×1,6, quebra postura do alvo).
- Golpes feitos no ritmo certo **encadeiam um combo**; o último golpe da cadeia é um finalizador em área.
- **Golpes pelas costas são críticos.**

<figure class="fig">
<img src="assets/renders/boss_capitao_bandido.webp" alt="Capitão Bandido — referência de postura de combate">
<figcaption>Referência visual: inimigos telegrafam o golpe antes de executar — leia a pose antes de decidir entre
bloquear, esquivar ou contra-atacar (ver convenção de telegrafia em <code>docs/concept/inimigos.md</code>).</figcaption>
</figure>

## Esquiva, dash e deslizar

- **Agachar + Pular** = esquiva com invencibilidade (25 stamina). Se acionada bem no início de um golpe
  inimigo, é uma **esquiva perfeita**.
- **Pular duas vezes** (também funciona no ar) = **dash/air-dash**.
- **Agachar correndo** = **deslizar**.

## Trava de mira (lock-on)

- **Agachar 2× rápido** = trava a mira no inimigo mais próximo (3× se a sua esquiva pessoal estiver configurada
  como "agachar duas vezes").
- Com o alvo travado, habilidades mirando usam a direção do alvo em vez da direção da câmera — essencial para
  acertar magias e golpes dirigidos durante o combate.

## Stamina, mana e exaustão

- **Stamina zerada** = 1,5s sem fôlego: golpes saem fracos e você não consegue esquivar.
- **Mana** alimenta feitiços e milagres; cada escola de magia tem seu próprio custo (ver [Builds](builds.html)).
- **Postura/stagger**: inimigos têm uma barra de postura (`postmax`); acumular dano/golpes pesados o suficiente
  quebra a postura e abre uma janela de vulnerabilidade — é por isso que golpes pesados valem o custo extra de
  stamina contra alvos resistentes.

## Como cada item luta

- Cada item lança as **suas próprias** habilidades: **cajado** = feitiços, **selo** = milagres (os dois juntos
  habilitam encantamentos), **arma** = técnicas dela, **Emblema** = habilidade do seu Povo.
- **Usar** = lança a habilidade selecionada daquele item · **Agachar + Usar** = troca de técnica (cada item
  lembra a sua própria seleção).
- **Espada, machado e maça**: use mirando o chão ou o inimigo. **Arco, lança e tridente**: agachar + usar.
- Um catalisador na **mão secundária** também lança magia, se a mão principal estiver vazia.
