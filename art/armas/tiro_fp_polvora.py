"""Gestos em 1ª pessoa das técnicas de tiro, equipe polvora (ver tiro_fp.py): GESTOS[arma] = f(G, t) -> ossos."""
from tiro_fp import provisorio

GESTOS = {"mosquete": provisorio(1.2), "bacamarte": provisorio(1.0), "pistola": provisorio(0.6), "revolver_engrenagens": provisorio(1.5)}  # EQUIPE
