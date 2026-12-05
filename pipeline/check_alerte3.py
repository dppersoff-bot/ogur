"""Frontiere avance / fausses alertes : quantiles du modele (h2 et h3) vs regle naive a puissance variable."""
import sys, numpy as np, pandas as pd
import db
from check_alerte2 import evalue, h1, niveau
d = db._corrigees_local(niveau)
bt = d[(d.saison != "2026-2027") & (d.saison >= "2023-2024")]
idx = {h: bt[bt.horizon == h].set_index(["zone", "indicateur", "saison", "date_prevision"]) for h in (2, 3)}


def quant(col, h):
    def f(o, z, i, s, seuil):
        x = idx[h].loc[(z, i, s)].reindex(o.date_prevision)
        return x[col].values >= seuil
    return f


def naif(k):
    def f(o, z, i, s, seuil):
        prev = o.dernier.shift(1)
        return (o.dernier * (o.dernier / prev.clip(lower=1e-6)).clip(upper=3) ** k >= seuil).values
    return f


for h in (2, 3):
    for c in ["q50", "q60", "q70", "q80"]:
        print(niveau, f"modele {c} h{h}", evalue(quant(c, h)), flush=True)
for k in (1, 1.5, 2, 3):
    print(niveau, f"naif k={k}", evalue(naif(k)), flush=True)
