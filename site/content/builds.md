# Builds

## Sem classes fixas

Desde a v0.8, o Fendas abandonou classes fixas: **qualquer personagem aprende qualquer habilidade** (via
pergaminhos do Mercador, Cinzas de Guerra, ou drops de chefes). O que muda é o que você consegue **equipar e
usar de verdade**:

- Atingir os **atributos pedidos** pela habilidade.
- Nas magias, ter o **catalisador certo na mão** (principal ou secundária).

Veja a lista completa gerada do código em [Habilidades](habilidades.html).

## Escolas de magia e catalisadores

| Escola | O que é | Catalisador necessário |
|---|---|---|
| **Técnica** | golpes e manobras ligadas à arma na mão | a família de arma certa (ex.: arco, punhos, corpo a corpo) |
| **Feitiço** | magia arcana | **Cajado** |
| **Milagre** | magia de fé/cura | **Selo** |
| **Encantamento** | magia híbrida | **Cajado OU Selo** |
| **Racial** | habilidade do Povo, presa ao Emblema | nenhum (sempre disponível) |

Cada mão pode carregar um item diferente, e o jogo sempre escolhe, entre as duas mãos, o catalisador que
melhor serve à escola que você está lançando.

<div class="inline-row">
<div class="ic"><img src="assets/icons/cajado_aprendiz.png" alt="Cajado do Aprendiz"><span>Cajado</span></div>
<div class="ic"><img src="assets/icons/selo_aurora.png" alt="Selo da Aurora"><span>Selo</span></div>
<div class="ic"><img src="assets/icons/cajado_tormenta.png" alt="Cajado da Tormenta"><span>Cajado+</span></div>
<div class="ic"><img src="assets/icons/selo_eclipse.png" alt="Selo do Eclipse"><span>Selo+</span></div>
</div>

## Escalonamento (E–S+)

Armas e catalisadores escalam dano/potência com letras de **E** (fraco) até **S+** (reservado a itens lendários).
Cada letra dá um coeficiente que multiplica uma curva do atributo relevante — investir pontos no atributo certo
rende muito até por volta de 20, metade disso até 40, e cada vez menos depois. Veja a tabela completa, item por
item, gerada do código em [Armas & Catalisadores](armas.html).

<p>
<span class="letter letter-E">E</span><span class="letter letter-D">D</span><span class="letter letter-C">C</span>
<span class="letter letter-B">B</span><span class="letter letter-A">A</span><span class="letter letter-S">S</span>
<span class="letter letter-Splus">S+</span> — do mais fraco ao mais forte.
</p>

## Memória (vagas de habilidade)

- Você começa com **3 vagas ativas** de Memória.
- Ganha mais vagas nos **níveis 10, 20, 30 e 40**.
- E ainda mais com **Pedras da Memória** (até 4 extras).
- Trocar o que está equipado só pode ser feito **no Santuário ou perto de uma cama**.

## Pergaminhos e Cinzas de Guerra

- **Pergaminhos** ensinam habilidades de Feitiço/Milagre/Encantamento/Racial — aprendidas, ocupam uma vaga de
  Memória para serem usadas.
- **Cinzas de Guerra** (v0.9+) gravam uma **técnica presa à arma**: a técnica vem junto com a arma (compatível
  com a família certa) e **não ocupa vaga de Memória**. É a forma de ter uma técnica de combate sempre pronta
  sem competir com feitiços/milagres pelo mesmo slot.

## Pedra da Memória

Item de progressão que, quando obtido, concede **+1 vaga de Memória permanente** (até o limite de 4 pedras).
São raras e normalmente vêm de conteúdo de alto nível (chefes, expedições profundas).
