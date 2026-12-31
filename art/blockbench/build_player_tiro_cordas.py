"""Clipes do corpo das técnicas de tiro, equipe cordas -> art/blockbench/player_anims_tiro_cordas.bbmodel.
Rodar: /usr/bin/python3 art/blockbench/build_player_tiro_cordas.py  (e commitar o .bbmodel).
Para mudar a DURAÇÃO: troque o número em DURA, rode este arquivo e ajuste o `dura` (ticks = segundos x 20) no
classes/tiro_cordas.ts. O gerador do pacote lê DURA daqui e recusa o .bbmodel com outra duração."""
import build_player_tiro_comum as tiro

DURA = {"tt_arco_curto": 0.8, "tt_arco_longo": 1.4, "tt_arco_roldanas": 1.0, "tt_besta_manivela": 0.8}  # segundos


def primeira_pessoa(anims):
    tiro.primeira_pessoa(anims, DURA)


def main():
    tiro.provisorio("tiro_cordas", DURA, {"tt_arco_curto": "ar", "tt_arco_longo": "ar", "tt_arco_roldanas": "ar", "tt_besta_manivela": "g"})  # EQUIPE


if __name__ == "__main__":
    main()
