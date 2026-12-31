#!/usr/bin/env bash
# Compila o TypeScript, regenera assets e empacota .mcaddon em dist/
set -euo pipefail
cd "$(dirname "$0")/.."
# um por linha: numa corrente de && o `set -e` não para quando um do meio falha
/usr/bin/python3 scripts/gen_dissidentes.py >/dev/null
/usr/bin/python3 scripts/gen_vilas.py >/dev/null
/usr/bin/python3 scripts/gen_laboratorio.py >/dev/null  # marcos do laboratório -> world/laboratorio_dados.ts
/usr/bin/python3 scripts/gen_particles.py >/dev/null
/usr/bin/python3 scripts/gen_numeros.py >/dev/null  # 0.16.1: algarismos do número de dano
/usr/bin/python3 scripts/gen_player_anims.py >/dev/null
/usr/bin/python3 scripts/bb_player_anims.py >/dev/null
/usr/bin/python3 scripts/gen_blade_paths.py >/dev/null
/usr/bin/python3 scripts/gen_goela.py boca >/dev/null  # a boca do machado por tick (antes do tsc)
/usr/bin/python3 scripts/gen_vfx.py >/dev/null
/usr/bin/python3 scripts/gen_vulto.py >/dev/null  # 0.16.0: o vulto da esquiva (entidade própria)
/usr/bin/python3 scripts/gen_lua_ceu.py >/dev/null  # lua vermelha do céu (textura e partículas)
/usr/bin/python3 scripts/gen_abadia_luz.py >/dev/null  # 0.15.29: feixes, reflexo e sino da Abadia
/usr/bin/python3 scripts/gen_casas_luz.py >/dev/null  # janelas, caldeirão e reflexos das casas de bruxa
/usr/bin/python3 scripts/gen_alq_luz.py >/dev/null  # casa alquímica e círculo druida: fumaça, espuma, estações e halos
/usr/bin/python3 scripts/gen_academia_luz.py >/dev/null  # 0.15.32: cúpula, anel, estufa e janelas da Academia
npx tsc -p . 
npx esbuild src/main.ts --bundle --format=esm --target=es2022 \
  --external:@minecraft/server --external:@minecraft/server-ui \
  --outfile=BP/scripts/main.js --log-level=warning
node scripts/confere_carga.mjs BP/scripts/main.js  # o mod liga? (ciclo de importação passa pelo tsc e pelo esbuild)
/usr/bin/python3 scripts/gen_assets.py >/dev/null
/usr/bin/python3 scripts/art_items.py >/dev/null  # depois do gen_assets: substitui texturas placeholder dos itens
/usr/bin/python3 scripts/gen_preparos.py >/dev/null  # 0.15.54: ícones dos preparos da Alquimia
/usr/bin/python3 scripts/gen_armas.py >/dev/null  # v0.13.12: modelos das armas na mão e ícones (depois do art_items)
/usr/bin/python3 scripts/gen_foice_voa.py >/dev/null  # 0.16.2: a foice arremessada é o modelo da arma (depois do gen_armas)
/usr/bin/python3 scripts/gen_foice_lendarias.py >/dev/null  # 0.16.4: estrela e sino da arma reagem à técnica (depois do gen_armas)
/usr/bin/python3 scripts/gen_andarilho.py >/dev/null  # 0.15.60: Diário e Emblema em 3D e ícones 32x32 (depois do art_items e do gen_armas)
/usr/bin/python3 scripts/gen_blocks.py >/dev/null
/usr/bin/python3 scripts/gen_hud.py >/dev/null
/usr/bin/python3 scripts/gen_ui.py >/dev/null
/usr/bin/python3 scripts/gen_ui_hud.py >/dev/null
/usr/bin/python3 scripts/gen_particles.py >/dev/null
/usr/bin/python3 scripts/gen_player_anims.py >/dev/null
/usr/bin/python3 scripts/bb_player_anims.py >/dev/null  # v0.11.3: clipes do jogador autorados no Blockbench
/usr/bin/python3 scripts/gen_cameras.py >/dev/null
/usr/bin/python3 scripts/art_mobs.py >/dev/null  # depois do gen_assets: substitui a Zéfira provisória
/usr/bin/python3 scripts/art_npcs.py >/dev/null
/usr/bin/python3 scripts/art_enemies.py >/dev/null  # v0.11: roster de inimigos do Mundo Vivo
/usr/bin/python3 scripts/art_bestiario.py >/dev/null  # v0.11: bestiário próprio do Arquipélago (12 criaturas)
/usr/bin/python3 scripts/ia_guardioes.py  # 0.16.8: guardião sem alvo da IA do jogo
/usr/bin/python3 scripts/gen_ilusao.py >/dev/null  # 0.15: a cópia das Miragens
/usr/bin/python3 scripts/gen_espantalho.py >/dev/null  # 0.16.5: entidade do Espantalho
/usr/bin/python3 scripts/gen_familiares.py >/dev/null  # 0.15: familiares e servos (antes do bb_import)
/usr/bin/python3 scripts/gen_sapo.py >/dev/null  # 0.15.36: Sapo do Brejo (antes do bb_import)
/usr/bin/python3 scripts/gen_nuvem.py >/dev/null  # 0.15.38: Nuvem de Estimação (antes do bb_import)
/usr/bin/python3 scripts/gen_sombra.py >/dev/null  # 0.15.40: Sombra Desobediente (antes do bb_import)
/usr/bin/python3 scripts/gen_sementes.py >/dev/null  # 0.15.40: Sementes Travessas
/usr/bin/python3 scripts/gen_livro.py >/dev/null  # 0.15.40: Livro Faminto (antes do bb_import)
/usr/bin/python3 scripts/gen_grimorio.py >/dev/null  # 0.15.47: o livro que flutua e os ícones do Grimório e das páginas
/usr/bin/python3 scripts/gen_bruxas.py >/dev/null  # moradoras das casas de bruxa (antes do bb_import)
/usr/bin/python3 scripts/gen_alq_npcs.py >/dev/null  # alquimista e guardiã: visual provisório (antes do bb_import, que o substitui)
/usr/bin/python3 scripts/gen_magos.py >/dev/null  # magos do mundo: visual provisório (antes do bb_import)
/usr/bin/python3 scripts/gen_irmas.py >/dev/null  # as Três Irmãs: entidades, brasa e visual provisório (antes do bb_import)
/usr/bin/python3 scripts/gen_experimento.py >/dev/null  # chefe que muda de elemento: entidade, material e visual provisório (antes do bb_import)
/usr/bin/python3 scripts/gen_reitor.py >/dev/null  # o Reitor: entidade, vela, material e materiais do modelo (antes do bb_import)
/usr/bin/python3 scripts/gen_ator.py >/dev/null  # o Último Ator: entidade, material e controladores do modelo (antes do bb_import)
/usr/bin/python3 scripts/bb_import.py >/dev/null  # importa modelos Blockbench (art/blockbench/<id>.bbmodel) por cima dos geradores acima
/usr/bin/python3 scripts/fix_acoes.py  # v0.11.22: golpes tocam e seguram a pose; quebra o build se houver nome errado
/usr/bin/python3 scripts/gen_lang_entities.py >/dev/null  # v0.11.2: nomes das entidades (barra de chefe)
/usr/bin/python3 scripts/gen_atmos.py >/dev/null  # v0.11.14: luz colorida, neblina e névoa das vilas
/usr/bin/python3 scripts/gen_feixe.py >/dev/null  # v0.12.10: coluna de luz das construções
/usr/bin/python3 scripts/gen_coven.py >/dev/null  # fogo verde do coven e a luz dele
/usr/bin/python3 scripts/gen_focos.py >/dev/null  # luz pontual colorida dos lugares (Vibrant Visuals), depois do gen_atmos
/usr/bin/python3 scripts/gen_lugares_poder.py >/dev/null  # lugares de poder: brasa, veio, gelo manso, focos e partículas (depois do gen_focos)
/usr/bin/python3 scripts/gen_corrente.py >/dev/null  # v0.11.16: corrente que conecta no que está pendurado e nos postes
/usr/bin/python3 scripts/gen_race_parts.py RP >/dev/null  # v0.10: peças de raça no modelo (opção B)
/usr/bin/python3 scripts/gen_armaduras.py >/dev/null  # v0.13.36: armaduras (depois do gen_race_parts)
/usr/bin/python3 scripts/gen_escudos.py >/dev/null  # 0.16.7: os cinco escudos (depois do gen_armaduras: lê dele quais saias vão até o chão)
/usr/bin/python3 scripts/gen_corpos.py >/dev/null  # v0.14: corpo do Fendas (depois do gen_armaduras)
/usr/bin/python3 scripts/gen_cabelos.py >/dev/null  # v0.13.43: cabelos 3D (depois do gen_armaduras)
/usr/bin/python3 scripts/gen_modos.py >/dev/null  # peles e lua da Rainha da Lua (depois do gen_cabelos, antes do gen_formas)
/usr/bin/python3 scripts/gen_luvas.py >/dev/null  # v0.13.48: luvas no corpo e punho que cerra (depois do gen_cabelos)
/usr/bin/python3 scripts/gen_aureolas.py >/dev/null  # v0.13.44: luz das auréolas (depois do gen_cabelos)
/usr/bin/python3 scripts/gen_formas.py >/dev/null  # v0.14: formas do Mudapele (por último: tira de cena o que os outros desenham no jogador)
/usr/bin/python3 scripts/gen_aura.py >/dev/null  # camadas de luz no jogador: aura da arma, bênçãos e voo (depois do gen_formas)
/usr/bin/python3 scripts/gen_artefatos.py >/dev/null  # artefatos flutuantes no jogador e ícones deles (depois do gen_aura)
/usr/bin/python3 scripts/gen_vassouras.py >/dev/null  # vassouras voadoras: entidades, itens e a pose de quem monta
/usr/bin/python3 scripts/confere_vassouras.py RP BP >/dev/null
/usr/bin/python3 scripts/gen_lua.py >/dev/null  # 0.15.15: a Lua da Viúva no jogador (depois do gen_artefatos)
/usr/bin/python3 scripts/gen_boca.py >/dev/null  # a boca de cada arma de fogo na mão -> combat/tiro_boca.ts
/usr/bin/python3 scripts/gen_lanca.py >/dev/null  # a ponta da Espinha do Dragão nos golpes -> combat/lanca_ponta.ts
/usr/bin/python3 scripts/gen_punho.py >/dev/null  # o punho das luvas nos golpes -> combat/punho.ts
/usr/bin/python3 scripts/gen_oleo.py >/dev/null  # 0.15.56: passar óleo em 3ª pessoa (depois de todos que mexem no jogador)
/usr/bin/python3 scripts/gen_goela.py pacote >/dev/null  # o sopro preso à boca do machado (depois de tudo que lê clipe e mexe no jogador)
/usr/bin/python3 scripts/brilho.py >/dev/null  # por último: acende o passe emissivo por cima do que os geradores e o bb_import gravaram
/usr/bin/python3 scripts/gen_cede.py  # 0.16.1: o corpo que cede ao golpe (depois de tudo que grava geometria)
/usr/bin/python3 scripts/assa_formulas.py  # 0.16.6: fórmula de 1ª pessoa só vale em quadro simples (depois de tudo que grava clipe)
/usr/bin/python3 scripts/confere_clipes.py  # formato que o cliente aceita; recusa é calada
/usr/bin/python3 - <<'PY'
import io, zipfile, pathlib
root = pathlib.Path(".")
(root / "dist").mkdir(exist_ok=True)
def pack(folder):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted((root / folder).rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(root / folder).as_posix())
    return buf.getvalue()
with zipfile.ZipFile(root / "dist" / "Fendas.mcaddon", "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("Fendas_BP.mcpack", pack("BP"))
    z.writestr("Fendas_RP.mcpack", pack("RP"))
PY
echo "build ok: dist/Fendas.mcaddon"
