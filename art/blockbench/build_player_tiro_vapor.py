"""Clipes do corpo das técnicas de tiro, equipe vapor -> art/blockbench/player_anims_tiro_vapor.bbmodel.
Rodar: /usr/bin/python3 art/blockbench/build_player_tiro_vapor.py  (e commitar o .bbmodel).
Para mudar a DURAÇÃO: troque o número em DURA, rode este arquivo e ajuste o `dura` (ticks = segundos x 20) no
classes/tiro_vapor.ts. O gerador do pacote lê DURA daqui e recusa o .bbmodel com outra duração."""
import build_player_tiro_comum as tiro

DURA = {"tt_rifle_bobina": 1.0, "tt_repetidor": 1.2, "tt_arpao_vapor": 1.0, "tt_morteiro_mao": 1.0}  # segundos


def primeira_pessoa(anims):
    tiro.primeira_pessoa(anims, DURA)


def main():
    tiro.provisorio("tiro_vapor", DURA, {"tt_rifle_bobina": "g", "tt_repetidor": "g", "tt_arpao_vapor": "g", "tt_morteiro_mao": "g"})  # EQUIPE


if __name__ == "__main__":
    main()
