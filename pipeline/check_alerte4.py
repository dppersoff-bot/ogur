"""Robustesse par saison : pre-alerte (q80 h3) et alerte (q60 h3) vs regles naives a anticipation comparable."""
import sys, pandas as pd
import check_alerte2 as c2
from check_alerte3 import quant, naif
tout = c2.h1
for s in sorted(tout.saison.unique()):
    c2.h1 = tout[tout.saison == s]
    for nom, r in [("modele q80 h3", quant("q80", 3)), ("naif k=1.5", naif(1.5)), ("modele q60 h3", quant("q60", 3)), ("naif k=1", naif(1))]:
        e = c2.evalue(r)
        print(c2.niveau, s, nom, f"cas={e['cas']} >=14j={e['pct14']}% avance_moy={e['avance_moy']}j fausses={e['pct_fausses']}% ({e['fausses']}/{e['alertes']})", flush=True)
