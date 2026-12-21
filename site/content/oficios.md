# Ofícios

Os Ofícios são sistemas de progressão paralelos ao combate — coleta, produção e especialização que dão sentido
a atividades do dia a dia no Overworld e no Arquipélago.

<div class="inline-row">
<div class="ic"><img src="assets/icons/cinza_guerra.png" alt="Cinza de Guerra"><span>Cinza de Guerra</span></div>
<div class="ic"><img src="assets/icons/pergaminho.png" alt="Pergaminho"><span>Pergaminho</span></div>
<div class="ic"><img src="assets/icons/chave_expedicao.png" alt="Chave de Expedição"><span>Chave</span></div>
<div class="ic"><img src="assets/icons/cristal_brisa.png" alt="Cristal de Brisa"><span>Cristal de Brisa</span></div>
<div class="ic"><img src="assets/icons/pena_celeste.png" alt="Pena Celeste"><span>Pena Celeste</span></div>
</div>

> Esta página reúne o que está documentado e implementado (`addon/src/oficios/`). Mecânicas específicas de cada
> Ofício que ainda não têm uma descrição estável no design não foram incluídas aqui para não inventar
> comportamento — consulte o changelog do mod para o detalhe mais recente.

## Onde usar

- Ofícios aparecem no **Diário do Andarilho** como uma seção própria, com progresso e recompensas associadas.
- O comando de simulação `fendas:simof` (ambiente de teste) valida a progressão de Ofícios a cada build.

## O que já existe

- Sistema de dados e UI de Ofícios ativo desde as versões anteriores a 0.11 (ver `addon/src/oficios/`),
  integrado ao loop principal de simulação (`sim classes|...|tudo`).
- Recompensas de Ofício se somam às recompensas normais de XP/itens do mundo — não substituem o combate, o
  complementam.

Se você está procurando uma lista completa de receitas e materiais, veja [Receitas](receitas.html), que é gerada
diretamente de `addon/BP/recipes/*.json` e nunca fica desatualizada.
