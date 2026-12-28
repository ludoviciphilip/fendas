# FENDAS — Documento de Design (v0.1)

> RPG cooperativo para Minecraft Bedrock (26.70+), para 5 jogadores, PC + Nintendo Switch 2.
> Nome provisório. Este documento é vivo: números marcados com **⚖** são chutes iniciais a calibrar jogando.
>
> **Status (20/12/2026): v0.1 implementada e rodando no BDS do Luis.** Diferenças da implementação em relação ao
> plano original estão marcadas com **[v0.1]**.

---

## 0. Visão em uma frase

**O Minecraft continua sendo o lar — mas o céu se partiu.** Fendas se abrem para Reinos com regras próprias; o grupo
evolui personagens com classes e combate de stamina estilo soulslike, enfrenta bosses com fases e mergulha em
expedições procedurais infinitas.

### Pilares (toda decisão passa por aqui)
1. **Combate com intenção.** Cada golpe, esquiva e magia custa algo. Spam perde para timing.
2. **Cooperação obrigatória, não opcional.** Classes se completam; bosses têm mecânicas de grupo.
3. **Progresso sempre visível, nunca grind.** Toda sessão de 1h deve render pelo menos uma coisa nova (nível, item, ilha, missão).
4. **O Overworld é o mundo vivo.** Base e construção continuam do grupo, mas o Overworld também é palco do RPG: povos, vilarejos, missões, masmorras, chefes errantes — um Skyrim/Elden Ring dentro do Minecraft. As Fendas levam aos Reinos; o Overworld é onde a história do grupo acontece. Como o mundo é eterno, mudanças pesadas no Overworld só até a 1.0; depois dela, tudo que toca o Overworld passa por cuidado redobrado (nada que apague construções ou quebre mundos salvos).
5. **Mundo eterno.** Nada de toggles experimentais; dados versionados; conteúdo adicionado sem apagar o mundo.

---

## 1. Escopo da Fatia Vertical (Ato I)

O que entra agora — e só isso:

| Sistema | Fatia vertical |
|---|---|
| Combate | Stamina, mana, golpe leve/pesado, esquiva com i-frames, exaustão |
| Atributos & níveis | 8 atributos até 99, nível sem limite **[v0.15.51]** |
| Classes | As 9 classes escolhíveis, **1 habilidade assinatura cada** (as demais no roadmap) |
| Reino | **Arquipélago Celeste** — ilha-santuário, ilhas de recurso, ilha do boss |
| Boss | **Zéfira, a Rainha da Tempestade** — 3 fases |
| Expedições | Montador procedural com catálogo de salas + chaves com nível e modificadores |
| Side-quests | Quadro com 5 tipos de missão gerados + mobs "Nomeados" |
| VFX | Auras de arma por encantamento |
| Servidor | BDS no PC do Luis, backups automáticos |

Fora da fatia (roadmap, §16): ofícios, talentos, Eras, segundo Reino, crônica/Discord, JSON UI customizada, modelos finais.

---

## 2. Combate

### 2.1 Recursos

| Recurso | Base | Cresce com | Regenera | Observação |
|---|---|---|---|---|
| **Vida** | Pela origem **[v0.15.33]** (tabela abaixo) | Vigor (+2 por ponto) | Vanilla | Mantemos o sistema de fome vanilla |
| **Stamina** | 100 | Fôlego (+8/ponto) | 22/s após **0,8 s** sem gastar ⚖ | Bloqueia ações quando zera |
| **Mana** | 50 | Mente (+10/ponto) | 3/s fora de combate, 1,5/s em combate ⚖ **[v0.1]** | Classes de magia têm +50 base |

### 2.2 Ações e custos ⚖

| Ação | Como (PC / Switch) | Custo | Efeito |
|---|---|---|---|
| Golpe leve | Atacar | 12 stamina | Dano normal |
| **Golpe pesado** | Agachar + Atacar | 28 stamina | Dano ×1,6, +empurrão, quebra postura |
| **Esquiva** | Agachar + Pular (na direção do movimento; parado = recuo) | 25 stamina | Impulso + **i-frames de 0,4 s** (8 ticks) |
| Correr | Sprint vanilla | 0 (fome vanilla) | — |
| Habilidade | Usar o **Emblema** | Mana ou stamina (varia) | Ver classes |
| Trocar habilidade | Agachar + Usar o Emblema | 0 | Cicla entre habilidades desbloqueadas |

**Exaustão:** stamina em 0 → 1,5 s de "sem fôlego": golpes causam **30%** do dano, sem esquiva, Lentidão I.
Isso é o coração do "Elden Ring feel": quem gasta tudo apanha.

**Atenção Switch:** agachar no Switch é clique do analógico direito. Precisamos testar se "agachar + pular"
é confortável. Alternativa já prevista na configuração: **duplo-toque de agachar = esquiva**.

### 2.2b Combate dinâmico e movimentação responsiva [v0.4]

Pedido do grupo: um combate "mais Elden Ring" mas com o ritmo de ataques consecutivos e rápidos de mods de
combate da versão Java, e uma esquiva mais responsiva. Implementado em `addon/src/combat/combat.ts`
(`combat/state.ts` guarda o estado em tempo real; tudo configurável no bloco ⚖ no topo do arquivo):

- **Combo de golpes leves.** Cada família de arma (espada, machado, maça, lança, tridente, punhos — ataque
  desarmado do Monge) tem sua própria sequência (2–4 golpes + finalizador), janela de ritmo e sensação:
  acertar o próximo golpe dentro da janela avança a sequência (dano e postura crescentes); perder a janela
  reinicia; golpes **mais rápidos que o intervalo mínimo da arma não avançam** (Bedrock não tem cooldown de
  ataque, então o "spam" é punido com stamina extra em vez de recompensado). O finalizador dá uma pequena
  investida na direção do alvo e, em armas com alcance de área (espada/machado/maça/tridente/punhos), um
  golpe leve em área nos inimigos próximos. Cada passo toca uma animação (`combo1/2/3`, `finisher`) e um
  leque de partículas `fendas:slash` na direção do golpe. O golpe pesado (agachar + atacar) continua
  existindo como antes e **quebra** a sequência leve ao ser usado (ele já funciona como opção "carregada").
  `comboState(p)` exporta o passo atual para a HUD.
- **Esquiva mais responsiva.** Mesmo gatilho (agachar+pular / duplo-agachar), mas: `clearVelocity()` antes do
  impulso (a esquiva fica consistente mesmo correndo), impulso mais forte, rastro de partículas na
  trajetória, e **esquiva perfeita**: anular um golpe nos primeiros 4 ticks da esquiva devolve stamina e dá
  bônus de dano (×1,2) no próximo golpe.
- **Movimentação nova**, todas custam Fôlego e respeitam exaustão/montaria/elytra/voo criativo:
  - **Investida** (chão): duplo toque de Pular sem agachar.
  - **Investida aérea**: Pular no ar (sem agachar); uma por salto.
  - **Deslize**: agachar enquanto em sprint.
  - **Escalada de saliência** (mantle): detectada automaticamente ao pular contra uma parede de 1–2 blocos
    com espaço livre acima — dá um impulso para cima (não é um gatilho de botão).
  - Pulo de parede (wall-jump) **não entrou**: exigiria rastrear contato lateral contínuo com paredes e
    testamos que o risco de atrapalhar natação/elytra/montaria não valia a robustez ganha nesta versão.
- **Terceiro gatilho de esquiva:** a API estável não permite registrar uma tecla própria (`InputButton` é um
  enum fixo), então não há como dar ao jogador uma terceira opção dedicada. Mantivemos `sj`/`dd` e aproveitamos
  o duplo-toque de Pular (já seria um gatilho "livre" quando o jogador não está agachado) para a investida.

### 2.3 Dano

```
dano_final = dano_vanilla_da_arma × (1 + bônus_atributo) × multiplicadores (pesado, crítico, exaustão)
bônus_atributo:
  corpo a corpo  = 0,03 × Força  + 0,02 × Destreza
  projétil       = 0,04 × Destreza
  magia          = calculada pela habilidade (Intelecto / Fé)
```
- **Crítico pelas costas:** golpe vindo de trás do alvo (ângulo < 60°) = ×1,5 (Assassino: ×2,2).
- **Defesa do jogador:** armadura vanilla + Vigor reduz 1% de dano por ponto (máx. 25%) ⚖.
- Inimigos do Arquipélago têm **postura**: golpes pesados acumulam; ao quebrar, o alvo fica atordoado 2 s (dano ×1,3).

### 2.4 Inimigos telegrafam
Todo ataque forte de mob customizado avisa: **partícula/círculo no chão + som 0,6–1,2 s antes**. Regra de design: se o
jogador morreu, ele deveria saber *por quê* e *o que fazer diferente*.

---

## 3. Atributos e Níveis

| Atributo | Abreviação | Efeito |
|---|---|---|
| **Vigor** | VIG | +2 vida máx. a cada ponto, −1% dano recebido (máx 25%) |
| **Fôlego** | FOL | +8 stamina máx., +3% regen de stamina |
| **Mente** | MEN | +10 mana máx., +4% regen de mana |
| **Força** | FOR | +3% dano corpo a corpo, +postura |
| **Destreza** | DES | +2% corpo a corpo, +4% projéteis, −2% custo de esquiva |
| **Intelecto** | INT | Potência de magia arcana/elemental (Mago, Feiticeiro) |
| **Fé** | FE | Potência de milagres/natureza/maldições (Paladino, Druida, Bruxo) |
| **Presságio** **[v0.15.51]** | PRE | Maldições, venenos e outros efeitos ao longo do tempo (força e duração), familiares e invocações, sorte |

**Vida inicial por origem [v0.15.33]** (nível 1, sem bônus de povo; o povo com Vigor soma por cima):

| Origem | Vida |
|---|---|
| Mago, Feiticeiro, Bardo, Druida, Bruxo | 18 |
| Arqueiro, Assassino, Monge | 24 |
| Guerreiro, Paladino | 32 |

- Sem origem escolhida: 20.
- Conta: `ClassDef.vida` (base) + 2 × (Vigor − 1). Só a base muda entre origens; os atributos não foram mexidos. Bases sempre pares.
- No jogo: o corpo do jogador (`component_groups` `fendas:vida_14` a `fendas:vida_22`) dá o número base e o Health Boost soma de 4
  em 4. Serve para qualquer número par a partir de 14.
- Trocar o bônus não cura, não mata e não corta a vida atual; renascer volta cheio (`applyVigor`, sim `fendas:simvida`).
- Planejado para a 0.15.34: origens mágicas começam entre 14 e 18, junto com uma barreira simples.

- Cada nível dá **2 pontos de atributo** ⚖. Cada classe começa com uma distribuição própria (§4).
- **Curva de XP:** `xp_para_proximo(n) = 60 + 40·n + 6·n²` ⚖ (nível 1→2: 106; 10→11: 1.060; 19→20: 2.986).
  Total até 20 ≈ 22 mil XP. Um mob comum dá 6–15, elite 60, Nomeado 150, boss 1.500 por jogador.
- **XP só para quem lutou [v0.15.51]** (`combat/xp.ts`): feriu o inimigo (ou criatura sua feriu), ou lançou magia a até 24
  blocos de uma luta em andamento, nos últimos 20 s (60 s em chefe). Golpe final: 100%; os outros participantes: 70%.
- **Nível do inimigo:** tabela para chefes e fortes (Reitor, Irmãs, Devorador 18; Clériga 15; Experimento 16); os demais saem
  da vida, do dano e da região. Até 5 níveis acima do inimigo não há perda; 10 acima, metade; 20 acima, um décimo; mínimo 3%.
- **Alcance:** quem está 5 níveis ou mais abaixo do maior participante ganha mais, até o dobro.
- **Freios:** nascido de gerador vale 15%; depois de 30 mortes no mesmo ponto (24 blocos; uma é esquecida a cada 15 s) rende cada
  vez menos, até 10%, com um aviso só; o mesmo chefe vale 100, 70, 40, 25% (recupera em 20 min). Expedições não têm freio de
  ponto. Tudo em memória, com limite, apagado ao sair.
- **XP de descanso:** a cada hora offline, acumula 50 XP de bônus (máx 1.500) que dobra o XP ganho até acabar.
- **Sem limite de nível [v0.15.51]**; cada atributo vai até 99. A curva de XP continua a mesma (até 150 ≈ 6,7 milhões).
  Vencer a Zéfira não muda o nível: libera a Era II e o quinto poder do povo.
- **Curva do atributo nas armas e catalisadores:** igual à antiga até 40; de 40 a 99 rende 1% por ponto (antes 0,4%),
  antes do coeficiente da letra. Soco do monge e garra do Mudapele crescem mais devagar acima de 40 e do nível 35.
- **Presságio [v0.15.51]** (`combat/pressagio.ts`): dano de efeito e de invocação +0,8% por ponto até 40 e +0,4% depois;
  duração de estados ruins +0,5% por ponto (máx 40%); item raro +0,25% relativo por ponto (máx 25%), de cada jogador, sem
  somar no grupo; artefatos de sorte entram por `sorteExtra`. Nas maldições, necromancia e Fogos-Fátuos, o Intelecto e a
  Fé do catalisador valem no mínimo o Presságio. Familiar aceita Presságio no lugar de Fé ou Intelecto.
  Ficha antiga ganha 1 ponto base sem mexer no resto e não passa a dever Presságio nas magias que já sabia.

---

## 4. Classes

Escolha no primeiro uso do **Emblema** (ou `/fendas:menu`). Troca de classe: permitida no Santuário pagando um
**Cristal de Brisa**; o progresso de nível é do personagem, a classe muda atributos iniciais e habilidades.

Cada classe tem: **papel**, **atributos iniciais** (soma 20 pontos extras sobre base 1), **recurso principal**,
**passiva**, e habilidades nos níveis **1 (assinatura — na fatia), 5, 10, 15** (roadmap).

### 4.1 Guerreiro — *a muralha que bate de volta*
- **Papel:** tanque/dano corpo a corpo. **Recurso:** stamina.
- **Atributos:** VIG 6, FOL 5, FOR 7, DES 2.
- **Passiva — Couraça:** −10% dano recebido; golpes pesados custam −20% stamina.
- **Nv1 — Brado de Guerra** (40 stamina, recarga 20 s): Resistência I 6 s pra você, Força I 6 s pros aliados próximos, Fraqueza + Lentidão nos inimigos em 8 blocos. **[v0.1]** "Provocar" de verdade (forçar o alvo dos mobs) não existe na API estável; fica para quando existir.
- Nv5 Investida (avança 6 blocos derrubando) · Nv10 Pisotão (onda de choque, quebra postura) · Nv15 Última Trincheira (não morre por 5 s).

### 4.2 Mago — *controle e área*
- **Papel:** dano mágico em área, controle. **Recurso:** mana.
- **Atributos:** MEN 7, INT 9, FOL 2, VIG 2.
- **Passiva — Ressonância [v0.15.52]:** Orbe e Explosão Arcana ecoam num anel 2 blocos maior (metade do dano, sem repetir em quem já levou); com 2+
  alvos devolvem 4 de mana por alvo além do primeiro, nunca mais que metade do custo. Segue com +25% de regeneração de mana.
- **Nv1 — Orbe Arcana** (20 mana, 1,5 s): projétil teleguiado leve que explode (3 blocos, sem quebrar blocos), dano 4 + 0,5×INT.
- Nv5 Lança de Gelo (lentidão) · Nv10 Teleporte Curto · Nv15 Meteoro (canalizado, enorme).

### 4.3 Paladino — *o escudo do grupo*
- **Papel:** tanque/suporte, cura leve. **Recurso:** mana + stamina.
- **Atributos:** VIG 6, FOR 5, FE 6, MEN 3.
- **Passiva — Aura Sagrada:** aliados a 6 blocos recebem −8% dano; dano ×1,5 contra mortos-vivos.
- **Nv1 — Luz Restauradora** (30 mana, 15 s): cura 4 + 0,4×FE de você e aliados em 6 blocos, remove Veneno/Wither.
- Nv5 Julgamento (golpe sagrado que marca o alvo) · Nv10 Escudo de Fé (absorção no grupo) · Nv15 Ressurreição (levanta um aliado caído).

### 4.4 Arqueiro — *precisão à distância*
- **Papel:** dano à distância, utilidade. **Recurso:** stamina.
- **Atributos:** DES 9, FOL 5, VIG 3, MEN 3.
- **Passiva — Olho de Falcão:** flechas a 20+ blocos causam +25%; esquiva custa −20%.
- **Nv1 — Saraivada** (35 stamina, 10 s): dispara 5 flechas em leque (dano por flecha 3 + 0,3×DES).
- Nv5 Flecha Marcadora (alvo brilha p/ o grupo, +15% dano recebido) · Nv10 Salto para Trás · Nv15 Chuva de Flechas.

### 4.5 Assassino — *quem você não vê*
- **Papel:** dano explosivo em alvo único. **Recurso:** stamina.
- **Atributos:** DES 8, FOR 4, FOL 6, VIG 2.
- **Passiva — Lâmina Oculta:** críticos pelas costas ×2,2 (em vez de ×1,5); esquiva com i-frames +50%.
- **Nv1 — Passo Sombrio** (30 stamina, 12 s): teleporta para trás do alvo que você está mirando (até 12 blocos) e fica invisível 2 s.
- Nv5 Veneno na Lâmina · Nv10 Bomba de Fumaça (cegueira em área) · Nv15 Execução (dano triplo em alvos < 30% vida).

### 4.6 Druida — *a natureza como arma e remédio*
- **Papel:** suporte/cura em área, invocações. **Recurso:** mana.
- **Atributos:** FE 7, MEN 6, VIG 4, FOL 3.
- **Passiva — Seiva [v0.15.52]:** depois de magia de vida ou bênção, o mais ferido a até 12 blocos (pode ser o próprio) recebe 8% da vida e
  regeneração por 6 s; a mesma pessoa só a cada 10 s. Ninguém ferido, nada. (A Raízes, de regenerar na grama, saiu.)
- **Nv1 — Bosque Vivo** (35 mana, 18 s): cria um círculo de 5 blocos por 8 s que dá Regeneração II a aliados e Lentidão a inimigos.
- Nv5 Chamado da Matilha (2 lobos espirituais) · Nv10 Espinhos · Nv15 Forma de Urso.

### 4.7 Monge — *o corpo é a arma*
- **Papel:** dano corpo a corpo veloz, mobilidade. **Recurso:** stamina ("Chi").
- **Atributos:** DES 6, FOL 8, FOR 4, VIG 2.
- **Passiva — Disciplina:** desarmado causa dano de espada de ferro (escala com DES); a **primeira esquiva a cada 4 s não custa stamina**.
- **Nv1 — Palma Trovejante** (30 stamina, 8 s): soco que arremessa o alvo longe e quebra postura de uma vez.
- Nv5 Rajada de Golpes · Nv10 Passo do Vento (corrida sobre o vazio por 2 s — perfeito no Arquipélago) · Nv15 Iluminação.

### 4.8 Bruxo — *pactos e maldições*
- **Papel:** dano ao longo do tempo, dreno de vida, debuffs. **Recurso:** mana **e vida**.
- **Atributos [v0.15.51]:** PRE 5, FE 4, MEN 5, VIG 5, INT 1.
- **Passiva — Pacto [v0.15.52]:** sem mana, magias consomem vida (2 de vida = 10 de mana). Maldições duram 40% mais e, quando o amaldiçoado
  morre, passam a outro a até 6 blocos com o tempo que faltava (dois pulos no máximo). Cada morte devolve 5 de mana, até 10 por maldição lançada.
  A Maldição Definhante também deixa lento.
- **Nv1 — Maldição Definhante** (25 mana, 6 s): marca o alvo por 8 s: Wither, recebe +15% de dano do grupo, e ao morrer explode em sombras.
- Nv5 Dreno de Alma · Nv10 Servo Sombrio · Nv15 Pacto Final.

### 4.9 Feiticeiro — *poder bruto, risco bruto*
- **Papel:** magia elemental, dano explosivo em um alvo. **Recurso:** mana.
- **Atributos:** INT 8, MEN 6, FOL 3, VIG 3.
- **Passiva — Sangue Arcano [v0.15.52]:** magia de fogo, água, gelo ou raio sai **carregada** se for de elemento diferente da anterior ou se
  passaram 8 s: ×1,6 no primeiro inimigo que ela tocar, e só nele. Sustentadas, canções e artefatos não contam. Começa também com Brasa.
  (A Sobrecarga saiu.)
- **Nv1 — Lança de Raios** (25 mana, 2 s): raio instantâneo em linha (16 blocos), atravessa alvos. Dano 5 + 0,6×INT.
- Nv5 Explosão Arcana · Nv10 Pele de Mana (mana absorve dano) · Nv15 Tempestade.

**Mago × Feiticeiro × Bruxo** — para não parecerem a mesma coisa:
Mago = **mana, orbes e área**; Feiticeiro = **elementos, um alvo**; Bruxo = **maldições, controle e dano contínuo**;
Druida e Bardo = **suporte**. A origem dá afinidade, não exclusividade.

**Bardo — Virtuose [v0.15.52]:** cantar desafina por 5 s os inimigos a até 8 blocos (ferem 15% menos, não soma); cada amigo a até 12 blocos
(máx. 3) alonga o controle em 15% e barateia as sustentadas em 15%.

### 4.10 Sinergias de grupo (o motivo de existirem 9)
- Guerreiro provoca → Assassino ataca pelas costas (crítico ×2,2).
- Arqueiro marca → todos causam +15%; Bruxo amaldiçoa → +15% (acumula).
- Paladino e Druida mantêm o grupo vivo; Monge e Assassino quebram postura de bosses; Mago controla a multidão.
- Com 5 jogadores, a composição ideal varia por boss — é proposital que ninguém tenha tudo.

---

## 5. Controles e Interface

| Item | O que faz |
|---|---|
| **Emblema da Classe** (item, slot livre) | Usar = habilidade selecionada · Agachar+Usar = trocar habilidade |
| **Diário do Andarilho** | Ficha (nível, atributos, distribuir pontos), missões, classe, ajuda |
| `/fendas:menu` | Mesmo que o Diário (PC) |

**HUD v0 (actionbar):** `❤ 18/26   ▰▰▰▰▰▰▱▱▱▱ ST 64   ▰▰▰▰▱▱ MP 40   ⚔ Nv 7 · 63%`
Fica sempre visível no centro-inferior. **v1:** barras desenhadas em JSON UI (resource pack), estilo Elden Ring no canto
superior esquerdo.

---

## 6. Itens, Raridade e Loot

- Raridades: **Comum, Raro, Épico, Lendário (boss)**. Cor no nome.
- **Afixos** (lore do item + efeito via script): "da Ventania" (+velocidade ao esquivar), "Faminto" (+dano, +fome),
  "Tempestuoso" (chance de raio), "do Vigia" (+dano de projétil). 1 afixo em Raro, 2 em Épico.
- Moedas: **Penas Celestes** (moeda do Arquipélago) — trocadas no Santuário por chaves, cristais e equipamento.
- Loot do boss: itens com efeito único (§8.5), nunca só "+números".

---

## 7. Reino I — Arquipélago Celeste

### 7.1 Fantasia
Um céu sem chão. Ilhas de pedra e grama flutuam sobre um vazio azul, ligadas por pontes quebradas e correntes de vento.
Ruínas de uma civilização que **prendeu a tempestade** — e a tempestade acordou.

### 7.2 Acesso
**[v0.1]** Pelo **Fragmento de Fenda** (item): todo jogador recebe um no kit inicial; receita = 4 penas + 4 lápis-lazúli
+ 1 pérola do End; também à venda no Mercador. Usar no Overworld → Santuário; usar no Arquipélago → volta para onde
estava. No Santuário também há um **anel de obsidiana chorosa**: atravessar = voltar para casa. Um portal físico no
Overworld fica para depois (mexer no spawn de um mundo já existente é arriscado).

### 7.3 Layout (gerado por script na primeira visita, determinístico pela seed)
```
                 [Ilha do Trono — arena da Zéfira]          ← y 180
                          ↑ (corrente de vento)
   [Ilha das Colmeias]  [Ninho Partido]  [Mina Flutuante]   ← y 120–150  (recursos/missões)
                 \          |          /
                 [Santuário dos Ventos]                      ← y 100 (hub seguro: retorno, quadro, altar)
```
- **Santuário dos Ventos:** ilha grande, segura (sem spawn hostil), com: portal de volta, **Quadro de Missões**,
  **Altar de Expedição**, mercador.
- **Ilhas de recurso:** minérios, árvores do céu, Cristais de Brisa, ninhos de mobs.
- **Ilha do Trono:** **[v0.1]** o ladrilho de vento só aceita quem carrega **3 Selos do Vento** (cada Nomeado derrotado
  dropa 1). Depois da primeira vitória sobre Zéfira, fica livre para todos.
- **Queda no vazio:** não mata — você é devolvido ao Santuário com Lentidão + perde 20% do XP do nível atual
  (nunca desce de nível). Perigo sem frustração.

### 7.4 Mobs do Arquipélago (aguardando concept art do grupo)
| Mob | Papel | Comportamento | Telegrafia |
|---|---|---|---|
| **Gaivoto** (Harpia) | Voador ágil | Mergulha em rasante | Grito agudo + sombra no chão |
| **Sentinela de Pedra** | Tanque lento | Ataque em área de 3 blocos, muita postura | Ergue os braços, partículas de pó |
| **Brisante** | Mago | Rajadas que empurram para fora da ilha | Espiral de vento 1 s antes |
| **Colmeia-Viva** | Ninho | Invoca enxame até ser destruída | Pulsa e zumbe |
| **Andarilho Partido** | Humanoide elite | Combos de espada, esquiva | Brilho na lâmina |

Na fatia, mobs usam **modelos vanilla** com nome, vida extra e dano escalados por script (placeholder) **[v0.1]**:

| Mob | Base vanilla (provisória) | Vida efetiva | Drop |
|---|---|---|---|
| Gaivoto | Phantom (resistente ao fogo) | ×1 | Pena Celeste 45% |
| Brisante | Breeze | ×1,2 | Cristal de Brisa 55% |
| Sentinela de Pedra | Husk lento | ×2,5, dano ×1,5 | Penas, ferro |
| Andarilho Partido | Vindicator | ×1,5 | Penas |
| Arqueiro Partido | Stray | ×1,2 | Penas |
| Enxame | Aranha da caverna | ×1 | Favo |

A Zéfira já tem **modelo e textura originais** (rainha alada flutuante, 128×64, gerados por código em
`addon/scripts/gen_assets.py`) — também placeholder até a concept art. Ao chegar a concept art, modelamos no Blockbench
(ver §14).

---

## 8. Boss — Zéfira, a Rainha da Tempestade

### 8.1 Arena
Ilha circular (raio 24) com 4 **pilares-para-raios** nas bordas e vazio em volta. Um anel de nuvens marca o limite.

### 8.2 Escalonamento por grupo
`vida = 300 × (1 + 0,6 × (jogadores_na_arena − 1))` ⚖ → 1 jogador 300, 5 jogadores 840.

### 8.3 Fases
| Fase | Vida | Ataques |
|---|---|---|
| **I — A Brisa** (100–66%) | | **Rajada**: cone de vento empurra (telegrafia: espiral 1 s). **Plumas Cortantes**: 6 projéteis em leque. |
| **II — O Vendaval** (66–33%) | ao entrar: invoca 2 **Brisantes** e fica **imune** até eles morrerem | + **Olho do Furacão**: puxa todos para o centro e explode após 2 s (saia correndo / esquive). |
| **III — A Tempestade** (33–0%) | | + **Raios**: círculos marcam o chão 1,2 s antes de cair raio. Os 4 **pilares** carregam; se 2 jogadores estiverem em pilares opostos ao mesmo tempo, ela é **derrubada** por 6 s (dano ×2). |

A mecânica dos pilares é **a** mecânica de grupo: dá pra vencer sem, mas é muito mais difícil.

### 8.4 Regras
- Ninguém na arena por 30 s → reinicia com vida cheia.
- Ela não pode ser empurrada para fora da ilha.
- Barra de boss nativa (componente `minecraft:boss`).

### 8.5 Recompensas (por jogador)
- 1.500 XP, 40 Penas Celestes, **Coração da Tempestade** (avança a Era).
- Drop pessoal, 1 de:
  - **Asa de Zéfira** (élitros que não gastam durabilidade no Arquipélago),
  - **Lâmina Tempestuosa** (espada: golpe pesado tem 30% de chance de raio),
  - **Arco do Céu Partido** (flechas atravessam e empurram),
  - **Cajado da Ventania** (Orbe/Lança/etc. custam −15% de mana).

---

## 9. Expedições (dungeons procedurais)

### 9.1 Fluxo
1. Obter **Chave de Expedição** (missões, loot, mercador).
   A chave tem **nível (1–10)** e **0–3 modificadores**, ex.: *Chave Nv 4 — Ventos Fortes, Inimigos Blindados*.
2. Usar no **Altar** → o servidor monta uma expedição numa dimensão reservada (`fendas:expedicoes`), num "slot"
   livre (grade de 512 blocos entre slots).
3. Jogadores a 8 blocos do altar entram juntos.
4. Concluir a **sala final** (guardião) → baú de recompensa + teleporte de volta. Slot é limpo depois.

### 9.2 Montador
- Grafo de **8–14 salas** (nível ↑ → mais salas), gerado de forma determinística a partir de uma seed da chave.
- Algoritmo: caminho principal (entrada → … → guardião) + ramos laterais curtos (tesouro/segredo). Salas numa grade
  3D de células de 16×12×16, conectadas por portas nas faces.
- **Catálogo de salas** (cada uma com variações de paleta):

| Tipo | Conteúdo | Frequência |
|---|---|---|
| Combate | Ondas de mobs, porta trava até limpar | Alta |
| Arena de elite | 1 elite com afixos | Média |
| Plataformas | Saltos sobre vazio, correntes de vento | Média |
| Armadilha | Flechas/lava/pistões com padrão | Média |
| Puzzle | Alavancas na ordem certa / placas | Baixa |
| Tesouro | Baú + chance de mímico | Ramos |
| Descanso | Fogueira (enche stamina/mana, cura 50%) | 1 por expedição |
| Guardião | Mini-boss da expedição | Sempre a última |

- Fase 1 (fatia): salas **construídas por código** (formas + paletas). Fase 2: salas **construídas pelo grupo** em
  criativo, salvas como `.mcstructure` com marcadores de porta/spawn, e o montador mistura as duas.

### 9.3 Modificadores (amostra)
| Modificador | Efeito | Bônus de recompensa |
|---|---|---|
| Ventos Fortes | Rajadas periódicas empurram | +10% |
| Inimigos Blindados | Mobs com Resistência I | +15% |
| Sem Fôlego | Stamina regenera 30% mais devagar | +20% |
| Sangue Fervente | Mobs explodem ao morrer | +15% |
| Escuridão | Escuridão periódica | +10% |
| Tempo Contado | Bônus se terminar em X minutos | +25% se cumprir |

### 9.4 Escala
- Vida/dano de mobs: `×(1 + 0,15 × nível)` e `×(1 + 0,35 × (jogadores − 1))`.
- Recompensa: XP e Penas ∝ nível; chance de Épico a partir do Nv 4; concluir dá chave do nível seguinte.

---

## 10. Side-quests procedurais

### 10.1 Quadro de Missões
No Santuário (e em vilas do Overworld, roadmap). Mostra **3 missões pessoais** (renovam a cada dia de jogo real)
e **1 missão de grupo semanal**.

### 10.2 Gerador
Uma missão = **Quem pede + Modelo + Alvo + Recompensa + (opcional) Gancho**.

- **Quem pede:** NPC gerado (nome + ofício + traço): *"Ilda, a cartógrafa ansiosa"*, *"Brom, ferreiro rabugento"*.
  NPCs lembram o jogador (reputação 0–100 → descontos, missões melhores).
- **Modelos:**

| Modelo | Exemplo gerado |
|---|---|
| Caça | "Elimine 8 Gaivotos no Ninho Partido" |
| Coleta | "Traga 12 Cristais de Brisa" |
| Exploração | "Encontre a ruína ao norte da Mina Flutuante (coordenada aproximada)" |
| Nomeado | "Acabe com **Krag, o Asa-Quebrada**" (elite com nome e afixos) |
| Expedição | "Conclua uma expedição Nv 3+ com o modificador Escuridão" |
| Entrega/escolta (roadmap) | Leve um item/NPC de A até B |

- **Alvo** vem do **estado real do mundo**: ilhas ainda não visitadas, mobs do reino atual, itens que o jogador ainda
  não tem.
- **Gancho (25%)**: ao concluir, gera uma continuação ligada ("o Nomeado carregava um mapa…" → Exploração →
  Expedição com chave específica). Cadeias de até 3.

### 10.3 Nomeados (Nemesis)
- Elites raros recebem **nome + título + 1–2 afixos** (Veloz, Blindado, Vampírico, Explosivo, Invocador).
- **Se um Nomeado matar um jogador**, ele **sobe de nível, ganha um título** ("…, Matador de Luis") e vira
  missão para o grupo. Ele aparece de novo depois. Gera rivalidades e histórias.

### 10.4 Eventos do mundo (roadmap)
Invasão do Santuário, Fenda Instável (expedição temporária com loot dobrado), Mercador Errante.

---

## 11. Efeitos visuais das armas

| Encantamento | Aura | Extra |
|---|---|---|
| Aspecto Flamejante | Chamas e brasas na arma | Golpe pesado solta faíscas |
| Afiação IV–V | Faíscas brancas (crit) | — |
| Golpe Sagrado (Smite) | Chamas de alma azuis | — |
| Perdição dos Artrópodes | Fumaça verde | — |
| Repulsão | Rajadas de vento | — |
| Pilhagem | Brilho de esmeralda | — |
| Chama (arco) | Chama na flecha (vanilla) + aura no arco | — |
| Itens Lendários | Aura própria (ex.: raio estático na Lâmina Tempestuosa) | — |

v0: partículas por script em volta da mão (visíveis a todos). v1: **attachables** com glow e animação de item.

---

## 12. Mundo, Morte e Regras do Servidor

- **Morte no Overworld:** vanilla (keepInventory desligado ⚖ — decidir em grupo).
- **Morte nas Fendas:** inventário mantido, mas perde 20% do XP do nível atual e o equipamento perde durabilidade.
  Motivo: o risco fica no conteúdo novo, sem destruir horas de progresso.
- Dificuldade: **Difícil**. PvP: desligado por padrão (decidir).
- O mundo principal nunca usa recursos experimentais.

---

## 13. Arquitetura Técnica

```
~/Projects/fendas/
├── docs/DESIGN.md            ← este documento
├── addon/
│   ├── src/                  TypeScript (compilado com esbuild → BP/scripts/main.js)
│   │   ├── main.ts           bootstrap, registro de dimensões/comandos/componentes
│   │   ├── core/             dados do jogador (dynamic properties, JSON versionado), util
│   │   ├── combat/           stamina, mana, esquiva, dano, HUD, VFX de arma
│   │   ├── classes/          definições das 9 classes e habilidades
│   │   ├── progression/      XP, níveis, atributos
│   │   ├── realm/            geração do Arquipélago, Fendas
│   │   ├── dungeon/          montador de expedições
│   │   ├── boss/             máquina de estados da Zéfira
│   │   ├── quests/           gerador de side-quests, Nomeados
│   │   └── ui/               formulários (server-ui)
│   ├── BP/                   behavior pack (entities, items, dimension, recipes, loot)
│   ├── RP/                   resource pack (textures, entity, particles, texts pt_BR/en_US)
│   └── scripts/              build/deploy/test
└── bds/                      Bedrock Dedicated Server 1.26.71 (systemd --user: fendas-bds.service)
```

**APIs usadas (todas estáveis em `@minecraft/server` 2.12 / `server-ui` 2.4):**
`world.beforeEvents.entityHurt` (cancelar/alterar dano → i-frames, multiplicadores), `playerButtonInput` +
`inputInfo.getMovementVector()` (esquiva), `playerSwingStart` (custo de golpe), `system.beforeEvents.startup`
(`dimensionRegistry`, `customCommandRegistry`, `itemComponentRegistry`), `structureManager.place/placeJigsaw`,
dynamic properties (persistência), `onScreenDisplay.setActionBar` (HUD).

**Dados do jogador:** um JSON por jogador em dynamic property `fendas:p` com campo `v` (versão) e migrações —
permite atualizar o add-on sem perder progresso.

**Limites conhecidos do Bedrock e como contornamos:**
| Limite | Contorno |
|---|---|
| Só 2 botões detectáveis (Pular, Agachar) | Combinações + itens de habilidade |
| Atributos (vida máx., velocidade) não editáveis direto | Efeitos (Health Boost, Velocidade) + multiplicadores no `entityHurt` |
| Dimensões customizadas só "void" | Terreno do Reino gerado por script (ilhas → combina com o tema!) |
| HUD custom exige JSON UI | v0 actionbar; v1 JSON UI |
| Consoles não adicionam servidor por IP | Ver §15 |

---

## 14. Pipeline de Arte (para as concept arts)

Mandem por mob/boss: **frente + lado** (pode ser rabisco), **tamanho em blocos**, **cores principais**, **1 frase de
comportamento**. A gente converte em:
- Modelo **Blockbench (Bedrock Entity)**, textura 64×64 (mobs) / 128×128 (boss), estilo pixel coerente com vanilla.
- Animações: `idle`, `walk`, `attack`, + 1 por ataque telegrafado (é a telegrafia que importa!).
- Quem do grupo gostar de construir: **salas de expedição** em criativo (instruções em `docs/SALAS.md`, roadmap).

---

## 15. Servidor e Plataformas

- **BDS 1.26.71** no PC do Luis (CachyOS), serviço `systemd --user` com reinício automático e backup diário (7 dias).
- **PC (Windows/Bedrock):** Servidores → Adicionar → IP + porta 19132.
- **Switch 2 — PROBLEMA CONHECIDO:** consoles não têm "Adicionar servidor". Opções em dez/2026:
  1. **MCXboxBroadcast** (standalone, Java) com uma **conta Microsoft secundária** que vira "amiga" dos jogadores;
     eles entram pela aba Amigos. Funciona com 26.60+, mas é ferramenta de terceiros (README avisa risco de ToS para
     a conta-bot — nunca usar a conta principal).
  2. **BedrockConnect (DNS)**: quebrado em consoles na 26.70 e com problema conhecido no Switch 2.
  3. **Realms** (pago): aceita mundo com add-on enviado do PC; perde só recursos exclusivos de BDS.
  → Decisão pendente com o grupo.
- **Acesso pela internet:** precisa redirecionamento de porta UDP 19132 no roteador **ou** túnel (playit.gg) se o
  provedor usar CGNAT. A verificar.

---

## 15b. O que a v0.1 entrega de fato

- Combate: stamina/mana, golpe leve/pesado, esquiva com i-frames (agachar+pular ou duplo-agachar), exaustão, crítico
  pelas costas, postura/atordoamento, HUD na actionbar.
- 7 atributos, níveis 1–20 (35 após a Zéfira), XP compartilhado, XP de descanso (na v0.1; ver §3 para o de hoje).
- 9 classes com passiva + habilidade de nível 1 (as de nível 5/10/15 aparecem no Diário como "em breve").
- Arquipélago gerado por código (Santuário, 3 ilhas de recurso, Trono, 6 ilhotas), ladrilhos de viagem, spawner
  por ilha, queda no vazio/derrubada = resgate com −20% do XP do nível (nunca perde itens).
- Nomeados com afixos e sistema Nemesis (sobem de rank ao derrubar alguém).
- Zéfira: 3 fases, escudo de Brisantes, Rajada/Plumas/Olho do Furacão/Raios, pilares, escala por jogadores,
  recompensas lendárias.
- Expedições procedurais (7–14 salas, 8 tipos, puzzle de alavancas, mímico, 6 modificadores, chave do próximo nível).
- Quadro de missões (5 tipos, encadeamento, troca diária), Mercador, Diário com ficha/atributos/opções/ajuda.
- Auras de arma por encantamento + itens lendários.
- Autotestes: `scriptevent fendas:teste tudo` (servidor) e `scriptevent fendas:sim tudo` (jogador simulado, só no
  mundo de teste).

## 16. Roadmap

| Versão | Conteúdo |
|---|---|
| **0.1 (esta fatia)** | Combate, atributos, 9 classes c/ assinatura, Arquipélago, Zéfira, expedições por código, quadro de missões, Nomeados, auras |
| 0.2 | Concept arts → modelos reais dos 5 mobs + Zéfira; HUD em JSON UI; habilidades Nv5 |
| 0.3 | Salas construídas pelo grupo (.mcstructure); mais modificadores; Diário completo |
| 0.4 | Ofícios (tree capitator/vein miner como desbloqueio), Eras, habilidades Nv10 |
| 0.5 | Reino II, eventos do mundo, crônica + Discord |

## 17. Perguntas abertas para o grupo
1. keepInventory no Overworld? PvP?
2. Switch 2: MCXboxBroadcast (conta-bot) ou Realms?
3. Esquiva no Switch: agachar+pular ou duplo-agachar? (testar os dois)
4. Nomes: "Fendas" serve? "Zéfira"?
5. Quem desenha / quem constrói salas?
