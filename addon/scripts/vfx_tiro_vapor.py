"""Efeitos em entidade das técnicas de tiro, equipe vapor (classes/tiro_vapor.ts). Chamado pelo gen_vfx.py.
Todo nome começa com `tv_`. `V` traz os nomes do gen_vfx.py (V.lua, V.onda, V.plano, V.pe, V.RAIZ, as paletas, V.VOO...):

    EFEITOS["tv_exemplo"] = dict(quadros=V.lua(pal=V.OURO, seed=1), tam=(112, 112), dura=11,
                               bones=[V.RAIZ, V.plano("a", 92, 112, pai="raiz")], anim={"raiz": {"scale": 1.0}})
"""
PREFIXO = "tv_"
EFEITOS: dict = {}


def registra(V):
    pass  # EQUIPE
