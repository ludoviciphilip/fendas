"""Clipes do corpo das técnicas de tiro, equipe polvora -> art/blockbench/player_anims_tiro_polvora.bbmodel.
Rodar: /usr/bin/python3 art/blockbench/build_player_tiro_polvora.py  (e commitar o .bbmodel).
Para mudar a DURAÇÃO: troque o número em DURA, rode este arquivo e ajuste o `dura` (ticks = segundos x 20) no
classes/tiro_polvora.ts. O gerador do pacote lê DURA daqui e recusa o .bbmodel com outra duração."""
import build_player_tiro_comum as tiro

DURA = {"tt_mosquete": 1.2, "tt_bacamarte": 1.0, "tt_pistola": 0.6, "tt_revolver_engrenagens": 1.5}  # segundos


def primeira_pessoa(anims):
    tiro.primeira_pessoa(anims, DURA)


def main():
    tiro.provisorio("tiro_polvora", DURA, {"tt_mosquete": "g", "tt_bacamarte": "g", "tt_pistola": "p", "tt_revolver_engrenagens": "p"})  # EQUIPE


if __name__ == "__main__":
    main()
