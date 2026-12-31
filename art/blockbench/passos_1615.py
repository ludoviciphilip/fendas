#!/usr/bin/python3
"""0.16.15: passada de inimigos cujo pé deslizava. Mexe SÓ no clipe `move` dos .bbmodel desta pasta.

Meta: passada natural >= velocidade real / 2 (o fix_acoes toca o passo até 2,2x, pela tabela PASSO).
Quem já dobra a perna ganha amplitude (até 45 graus) e, se ainda faltar, ciclo mais curto (até 1,6x).
Quem não mexia a perna (ou mexia as duas juntas) ganha passo em fases opostas.
Rodar: /usr/bin/python3 art/blockbench/passos_1615.py   (idempotente: marca o clipe com `fendas_passo`)
"""
import json, math, re
from golpes_1615_lib import V, amostra, poe_pernas, grupos, HERE

PERNA = re.compile(r"(?i)leg|shin|foot|knee|paw|thigh|pata")
# (stem, velocidade real em blocos/s = 43,17 x movement², passada de antes, escala) — medidos no pacote de 0.16.13
AMPLIA = {"desbotado_lamina": (4.15, 1.47), "desbotado_lanceiro": (2.92, 1.10), "carcereiro_corrente": (2.70, 0.77),
          "carcereiro_diretor": (2.49, 0.63), "carcereiro_escudo": (1.90, 0.57), "oco_sentinela": (2.49, 0.75),
          "quebra_jura_trapaceiro": (4.70, 1.37), "sem_volta_chifrudo": (2.92, 0.76), "sem_volta_espreitador": (4.99, 1.23),
          "sem_volta_fera": (4.99, 0.91)}
# (stem, meio passo em px do modelo, altura do pé no ar em px)
NOVAS = {"atirador_quartzo": (5.0, 1.4), "escavador_automato": (3.4, 1.6), "guardia_favo": (4.0, 1.2), "sentinela_marmore": (3.0, 1.8), "matriarca_ninho": (5.0, 1.8)}
ANGULO_MAX = 45.0


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def amplia(a, fator):
    """afasta cada eixo das pernas da sua média; devolve o maior fator que respeita o ângulo máximo."""
    faixas, maior = [], 0.0
    for an in a["animators"].values():
        if not PERNA.search(an.get("name", "")):
            continue
        for canal in ("rotation", "position"):
            ks = [k for k in an.get("keyframes", []) if k["channel"] == canal]
            for eixo in "xyz":
                vals = [num(k["data_points"][0].get(eixo)) for k in ks]
                if not ks or any(v is None for v in vals) or max(vals) - min(vals) < 1e-6:
                    continue
                meio = (max(vals) + min(vals)) / 2
                faixas.append((ks, eixo, meio))
                if canal == "rotation" and eixo == "x":
                    maior = max(maior, max(vals) - meio)
    amp = min(fator, max(1.0, ANGULO_MAX / maior)) if maior else fator
    for ks, eixo, meio in faixas:
        for k in ks:
            v = float(k["data_points"][0][eixo])
            k["data_points"][0][eixo] = str(round(meio + (v - meio) * amp, 3))
    return amp


def encurta(a, k):
    a["length"] = round(a["length"] / k, 4)
    for an in a["animators"].values():
        for q in an.get("keyframes", []):
            q["time"] = round(q["time"] / k, 4)


def grava(arq, bruto, doc):
    linhas = bruto.split("\n", 2)
    recuo = len(linhas[1]) - len(linhas[1].lstrip(" ")) if len(linhas) > 1 and linhas[1] else None
    texto = json.dumps(doc, indent=recuo, separators=None if recuo else (",", ":"), ensure_ascii="\\u" in bruto)
    arq.write_text(texto + ("\n" if bruto.endswith("\n") else ""))


def main():
    for stem in [*AMPLIA, *NOVAS]:
        arq = HERE / f"{stem}.bbmodel"
        bruto = arq.read_text()
        doc = json.loads(bruto)
        a = next(x for x in doc["animations"] if x["name"] == "move")
        if stem in AMPLIA and a.get("fendas_passo"):  # o passo novo pode rodar de novo; a ampliação não
            print(stem, "já feito", a["fendas_passo"])
            continue
        if stem in AMPLIA:
            v, nat = AMPLIA[stem]
            preciso = v / 2.0 / nat
            f = amplia(a, preciso)
            k = min(1.6, max(1.0, preciso / f), a["length"] / 0.5 if a["length"] > 0.5 else 1.0)
            encurta(a, k)
            a["fendas_passo"] = f"pernas x{f:.2f}, ciclo /{k:.2f}"
        else:
            meio, sobe = NOVAS[stem]
            poe_pernas(doc, stem, a, meio, sobe)
            a["fendas_passo"] = f"passo novo ±{meio}px"
        grava(arq, bruto, doc)
        print(stem, a["fendas_passo"])


if __name__ == "__main__":
    main()
