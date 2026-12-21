# Fendas 0.11 — "O Mundo Vivo" — Bíblia Visual e de Lore

> Documento de concept art para modeladores (Blockbench/Bedrock Entity), pixel artist, animador e arquiteto de
> estruturas. Tudo aqui parte do que já existe (`docs/RACAS.md`, `docs/DESIGN.md`, `addon/src/races/defs.ts`,
> `addon/scripts/art_npcs.py`/`art_mobs.py`) e **substitui** os modelos atuais (caixas simples, pouco contraste,
> sem assimetria — ver `models_npc_*_final.png` nas referências do projeto) por um visual "Elden Ring dentro do
> Minecraft": sombrio, desenhado, com silhuetas fortes — mas **sempre bloco-sobre-bloco**, sem meshes.

## Índice

1. [`racas/herdeiro.md`](racas/herdeiro.md) — Herdeiros do Chão (construir primeiro)
2. [`racas/feerico.md`](racas/feerico.md) — Feéricos da Corte do Orvalho (construir primeiro)
3. [`racas/shadar.md`](racas/shadar.md) — Shadar-kai
4. [`racas/mudapele.md`](racas/mudapele.md) — Mudapeles
5. [`racas/ventano.md`](racas/ventano.md) — Ventanos
6. [`racas/forjado.md`](racas/forjado.md) — Forjados
7. [`inimigos.md`](inimigos.md) — Roteiro de inimigos do Overworld 0.11 (bandidos, cultistas, bestas, mini-chefes, chefe de castelo)
8. [`estruturas.md`](estruturas.md) — Vilarejos, dungeons procedurais, castelos/fortes/torre de mago
9. [`side-quests.md`](side-quests.md) — Cadeias de missão por vilarejo
10. [`flow_prompts.json`](flow_prompts.json) — Prompts de referência de mood (Google Flow / Nano Banana)

---

## 1. Por que remodelar

Os NPCs atuais (`addon/scripts/art_npcs.py`) são tecnicamente corretos — pixel art gerada por código, sem
chapado, com rosto, acessórios, texturas por raça — mas **leem como "aldeão com chapéu"**: proporção quase 1:1
(cabeça/corpo/pernas iguais em todas as raças), silhueta reta (tronco = retângulo, braços = retângulo, pernas
paralelas), paleta de 2–3 tons próximos sem contraste de valor, acessórios colados na superfície em vez de
quebrarem o contorno. O resultado é legível de perto e genérico de longe — o oposto do que o souls-like pede:
**reconhecer o personagem pela silhueta, a 20 blocos de distância, contra a luz**.

Esta bíblia dá a cada raça uma proporção própria, uma régua de cor com 1 único acento saturado, e uma lista de
"quebras de silhueta" (o que sai do retângulo do corpo: capa, chifre, asa, ombreira, cauda) — para que o
modelador NUNCA entregue um humanoide genérico reskinado.

## 2. Pilares de direção de arte

1. **Silhueta antes de detalhe.** Toda raça/mob tem no mínimo 2 "quebras de silhueta" fora da caixa
   cabeça+tronco+braços+pernas padrão (chapéu de aba, capa, ombreira assimétrica, chifre, asa, cauda, estandarte
   nas costas). Teste: achatada em preto sólido, a silhueta ainda precisa ser reconhecível e diferente de
   qualquer outra raça/mob.
2. **Paleta: base muda + 1 acento saturado.** Cada entidade usa 70–80% de tons dessaturados/escuros (couro,
   pedra, pano envelhecido, pele pálida) e **um único** elemento de cor saturada que carrega a identidade da raça
   (ex.: o violeta dos olhos Shadar-kai, o turquesa do núcleo dos Forjados, o rosa-pétala dos Feéricos). Nunca
   dois acentos saturados competindo na mesma silhueta — se a roupa é colorida, os olhos são neutros, e
   vice-versa.
3. **Assimetria controlada.** Armadura/roupa nunca 100% simétrica: uma ombreira maior que a outra, uma manga
   rasgada, um cinto cruzado, um brinco só de um lado. Isso é Blockbench puro: cubos com tamanhos/posições
   levemente diferentes entre o lado esquerdo e o direito — sem quebrar a legibilidade do idle/walk (que
   continuam simétricos nas animações, só a geometria é assimétrica).
4. **Panos em camadas, não uma capa só.** "Elden Ring dentro do Minecraft" começa aqui: pelo menos 2 camadas de
   pano/couro/pena por NPC "de destaque" (mercador, chefe, boss) — ex. capa curta + manto comprido, ou
   sobretudo + faixa de cintura solta —, cada camada em bone separado com leve delay de animação entre si
   (capa externa balança com +40 de fase sobre a interna). Cria profundidade sem polígonos extras.
5. **Emissivo = Vibrant Visuals, não decoração.** Brilho (`entity_emissive_alpha` / `texture_set` MER, como já
   usado em `art_mobs.py`) é reservado para: olhos/pupilas de criaturas não-humanas (Shadar-kai, Forjados,
   mortos-vivos, bosses), núcleos/cristais, runas rituais, e telegrafia de ataque (a parte do corpo que vai
   atacar pisca/acende antes do golpe). Humanos (Herdeiros, Ventanos) só têm emissivo em itens (lanterna,
   fogueira), nunca na pele — reserva o brilho para "isso não é humano" ou "isso está prestes a te acertar".
6. **Textura: ruído + sombra de AO, nunca cor chapada.** Seguir o padrão já em código: todo preenchimento tem
   variação de ruído (±8–14), gradiente de luz vertical e escurecimento de 1 px nas bordas (ambient occlusion
   de pixel art). Padrões de material (costura, prancha, escama, placa) reforçam a leitura do material a
   distância de ícone de inventário.
7. **Pontos de luz guiam o olho.** Cada silhueta tem no máximo 1–2 pontos de luz forte (olhos, núcleo, fivela
   metálica, lanterna) posicionados perto do centro de massa ou da cabeça — nunca espalhados, senão competem.

## 3. Régua de proporção por raça (altura total = 1.0, cabeça/corpo/perna em frações)

| Raça | Altura relativa | Cabeça | Tronco | Pernas | Leitura |
|---|---|---|---|---|---|
| Herdeiro | 1.0 (referência) | 0.28 | 0.40 | 0.32 | humano robusto, proporção vanilla+ |
| Shadar-kai | 1.12 | 0.24 | 0.42 | 0.34 | alto, esguio, pescoço longo |
| Mudapele | 0.92 | 0.27 | 0.38 (curvado) | 0.35 | corcunda, pernas curtas e grossas |
| Feérico | 0.62 | 0.30 | 0.36 | 0.34 | pequeno, cabeça proporcionalmente maior |
| Ventano | 1.02 | 0.26 | 0.41 | 0.33 | ereto, cerimonial |
| Forjado | 1.18 | 0.22 | 0.46 (largo) | 0.32 | maciço, cabeça pequena no corpo grande |

## 4. Convenções usadas em todo o documento

- **Box breakdown**: lista de bones com tamanho aproximado em pixels, pensando numa textura de referência de
  64 px de altura total (escala direto para 64×64 ou 128×128 reais — ver nota de textura de cada NPC/mob).
- **Paleta**: hex codes na ordem base → sombra → acento. Sempre ancorados nos materiais Bedrock reais já usados
  no addon (couro, pedra, cobre, pena) para o pixel artist não inventar cor fora do kit.
- **Telegrafia (inimigos)**: windup (aviso visual+sonoro) → attack (hitbox ativa) → recovery (vulnerável),
  seguindo a regra do §2.4 do `DESIGN.md` ("se o jogador morreu, ele deveria saber por quê").
- Blocos reais do Bedrock são citados pelo id (`minecraft:...`) para o arquiteto copiar direto no mundo/criativo.
