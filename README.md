# Fendas — RPG cooperativo para Minecraft Bedrock

Add-on de RPG souls-like para **Minecraft Bedrock 1.26.71** (só APIs estáveis, sem "Experimental"), feito para um mundo
cooperativo de ~5 amigos (BDS agora, Realms depois). Versão atual: **0.10.0 — Polimento do Arquipélago**.

- Combate souls: stamina, mana, combos, esquiva, dash, trava de alvo, rastros de lâmina, luz dinâmica.
- "Sem Classes" estilo Elden Ring: origens, escolas (técnica/feitiço/milagre/encantamento), escalonamento E–S+, Memória.
- 6 raças com peças no modelo, ofícios, o Arquipélago Celeste (Reino I) e a boss Zéfira.
- Roadmap: [`docs/ROADMAP.md`](docs/ROADMAP.md).

**Instalar num mundo:** baixe `addon/dist/Fendas.mcaddon` e abra com o Minecraft.
**Compilar:** `cd addon && npm install && ./scripts/build.sh` (precisa de Node e Python 3 com Pillow).

Projeto do Luis + amigos. Design completo: [`docs/DESIGN.md`](docs/DESIGN.md).

```
fendas/
├── docs/DESIGN.md        documento de design (vivo)
├── addon/                o add-on (TypeScript → behavior pack + resource pack)
│   ├── src/              código (main.ts, combat/, classes/, realm/, boss/, dungeon/, quests/, ui/, test/)
│   ├── scripts/          build.sh, build-test.sh, gen_assets.py, set_beta_apis.py
│   ├── BP/ RP/           packs gerados (BP/scripts/main.js é compilado)
│   └── dist/Fendas.mcaddon   pacote para instalar num mundo local/Realm
└── bds/                  Bedrock Dedicated Server 1.26.71 (serviço systemd do usuário)
```

## Servidor

| O quê | Comando |
|---|---|
| Status / logs | `systemctl --user status fendas-bds` · `tail -f ~/Projects/fendas/bds/logs/latest.log` |
| Reiniciar / parar | `systemctl --user restart fendas-bds` · `systemctl --user stop fendas-bds` |
| Comando no console | `~/Projects/fendas/bds/bds-cmd "say Olá"` |
| Virar operador | `bds-cmd "op SeuGamertag"` (depois de entrar uma vez) |
| Backup manual | `~/Projects/fendas/bds/backup.sh` (automático todo dia 05:00, guarda 7) |

- O serviço sobe sozinho com o PC (linger ativo). Mundo: `bds/worlds/Fendas`.
- **Rede (BDS 26.x usa NetherNet):** handshake em **TCP 19132** e jogo em **UDP 19132**.
  - Na mesma rede: Servidores → Adicionar → `<IP do PC na LAN>`, porta `19132`.
  - Pela internet: redirecionar **TCP e UDP 19132** no roteador para `<IP do PC na LAN>` e preencher
    `server-public-ip=<IP público>` no `server.properties`. Se o provedor usa CGNAT, não dá para redirecionar → túnel.
- **Switch 2:** console não tem "Adicionar servidor" — ver §15 do DESIGN.md (decisão pendente).
- Sem allowlist por enquanto (`allow-list=false`). Para fechar: `allow-list=true` + `bds-cmd "allowlist add Gamertag"`.

## Desenvolvimento

```bash
cd ~/Projects/fendas/addon
./scripts/build.sh                     # tsc + esbuild + assets + dist/Fendas.mcaddon
systemctl --user restart fendas-bds    # o BDS lê BP/RP direto (symlinks em bds/*_packs/)
```

Comandos no jogo: `/fendas:menu` (todos), `/fendas:arquipelago` e `/fendas:xp <n>` (operadores).

## Testes

- **Servidor (mundo real ou de teste):** `bds-cmd "scriptevent fendas:teste tudo"` — definições, geração do
  Arquipélago, mobs/escala de vida, expedição montada, fases da Zéfira. Partes: `defs`, `gerar`, `mobs`, `exp 4`, `boss`.
- **Jogador simulado (SÓ mundo de teste):** troque `level-name=fendas-teste` no `server.properties`, rode
  `./scripts/build-test.sh`, reinicie e `bds-cmd "scriptevent fendas:sim tudo"`. Cobre kit, viagem/ladrilhos/queda,
  9 habilidades, stamina/esquiva/i-frames, resgate + Nemesis, missões, expedição completa e vitória sobre a Zéfira.
  O mundo de teste tem o experimento Beta APIs ligado (`scripts/set_beta_apis.py`); **o mundo real não**.
- Resultado no log: linhas `OK`/`FALHA` e o resumo `===== … OK =====`.

## O que ainda precisa de gente de verdade jogando

Sensação do combate (números ⚖ no design), direção da esquiva com o analógico (constante `STRAFE_X_IS_LEFT` em
`combat.ts`), leitura da HUD, formulários no Switch, e se o modelo da Zéfira renderiza como planejado.
