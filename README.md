# Fendas: um RPG souls-like dentro do Minecraft Bedrock

Fendas é um add-on que transforma o **Minecraft Bedrock** em um RPG cooperativo, inspirado em Elden Ring e Breath of the Wild. É feito para
jogar com amigos e usa só APIs estáveis, sem ligar nada em "Experimental".

*A souls-like co-op RPG add-on for Minecraft Bedrock. The game and the docs are in Brazilian Portuguese.*

![Um cavaleiro diante de um chefe esqueleto coroado, ao pôr do sol](docs/images/chefe.jpg)

**[Wiki do mod](https://ludoviciphilip.github.io/fendas/)** · [Roadmap](docs/ROADMAP.md) · [Design](docs/DESIGN.md)

> **Em desenvolvimento.** Ainda não há versão pública para baixar: o mod está em teste com um grupo pequeno, e mudanças podem quebrar mundos
> antigos. A versão neste ramo é a **0.16.17**.

## O que já existe

- **Combate com peso:** stamina, combos, esquiva, trava de mira, postura, escudos, parry e armas de duas mãos.
- **Armas com jeito próprio:** espadas, espadonas, katanas, lanças, foices, luvas, arcos e armas de fogo a vapor, com Cinzas de Guerra.
- **Magia que leva tempo:** cada feitiço tem conjuração e pode ser interrompido. Há cajados, selos, varinhas, artefatos e vassouras.
- **Seis povos** e várias origens, cada um com aparência e poderes próprios.
- **Um mundo para explorar:** vilas, castelos, criptas, uma academia de magia, missões e ofícios.
- **Chefes** com golpes que se aprendem, sozinho ou em grupo.

| | |
|---|---|
| ![Academia de magia à noite](docs/images/academia.jpg) | ![Quatro dos seis povos](docs/images/povos.jpg) |
| ![Magia de fogo](docs/images/magia.jpg) | ![Uma das vilas](docs/images/vila.jpg) |

## Novidades da 0.16

- Os golpes ganharam impacto, empurrão e novas técnicas.
- Chegaram as foices, com Cinzas de Guerra próprias.
- Escudos com guarda e parry, e postura refeita nos inimigos e chefes.
- Cinco armas à distância a vapor, tiro no ponto, recarga com ritmo, tiro na cabeça e flechas de fogo, gelo e fumaça.
- Doze técnicas para arcos e armas de fogo, e três escudos simples.
- Treze inimigos novos e o Último Ator, chefe de um teatro em ruínas.
- Lutas em grupo refeitas: os golpes de todos contam, e o prêmio do chefe é de todos que estão no mundo.

A seguir vem a 0.17, com os povos refeitos. O que está planejado fica no [roadmap](docs/ROADMAP.md).

## Compilar

Precisa de Node, Python 3 com Pillow e um shell Bash.

```bash
cd addon
npm install
./scripts/build.sh
```

O script gera texturas, modelos e animações, compila o TypeScript e monta os pacotes de comportamento e de recursos em `addon/BP` e `addon/RP`.

```
addon/src/       código do jogo (combate, magia, mundo, chefes, interface e testes)
addon/scripts/   geradores de itens, modelos, efeitos e conferências
art/             modelos do Blockbench e construtores das armas
docs/            design, roadmap e desenhos de referência
site/            gerador da wiki
```

Os testes rodam em um servidor Bedrock com jogadores simulados, em um pacote separado (`addon/scripts/build-test.sh`) que nunca deve ser usado em
um mundo de verdade.

---

Projeto de fã, sem ligação com a Mojang ou a Microsoft. Minecraft é marca da Mojang Synergies AB.
