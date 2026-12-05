"""Alerte : modele vs regle naive, a la fois avance ET fausses alertes (semaine d'alerte sans depassement du seuil dans les 3 semaines)."""
import sys, numpy as np, pandas as pd
import db
niveau = sys.argv[1] if len(sys.argv) > 1 else "dep"
d = db._corrigees_local(niveau)
bt = d[(d.saison != "2026-2027") & (d.saison >= "2023-2024")].dropna(subset=["reel"])
h1 = bt[bt.horizon == 1].sort_values("date_prevision")
h2 = bt[bt.horizon == 2].set_index(["zone", "indicateur", "saison", "date_prevision"])


def evalue(regle):
    leads, n_al, fa, ok_al = [], 0, 0, 0
    for (z, i, s), o in h1.groupby(["zone", "indicateur", "saison"]):
        seuil = o.seuil_alerte.iloc[0]
        if pd.isna(seuil): continue
        o = o.reset_index(drop=True)
        al = regle(o, z, i, s, seuil)
        dates = o.date_prevision
        for k in np.where(al)[0]:
            fut = o.dernier.iloc[k + 1:k + 4]
            if o.dernier.iloc[k] >= seuil: continue          # deja au-dessus : pas une alerte anticipee
            n_al += 1
            if len(fut) and fut.max() < seuil: fa += 1
        constat = dates[o.dernier >= seuil].min()
        if pd.isna(constat): continue
        prem = dates[al & (o.dernier < seuil)].min()
        leads.append(max((constat - prem).days, 0) if pd.notna(prem) and prem <= constat else 0)
    L = np.array(leads)
    return dict(cas=len(L), avance_med=float(np.median(L)), avance_moy=round(L.mean(), 1), pct14=round(100 * (L >= 14).mean()),
                alertes=n_al, fausses=fa, pct_fausses=round(100 * fa / max(n_al, 1), 1))


def modele(o, z, i, s, seuil):
    x = h2.loc[(z, i, s)].reindex(o.date_prevision)
    return (x.q90_corrige.values >= seuil)


def naif(k):
    def f(o, z, i, s, seuil):
        prev = o.dernier.shift(1)
        return (o.dernier * (o.dernier / prev.clip(lower=1e-6)).clip(upper=3) ** k >= seuil).values
    return f


def modele_median(o, z, i, s, seuil):
    x = h2.loc[(z, i, s)].reindex(o.date_prevision)
    return (x.q50.values >= seuil)


for nom, r in [("modele borne haute corrigee", modele), ("modele mediane", modele_median), ("naif tendance x2 sem", naif(2)), ("naif tendance x1 sem", naif(1))]:
    print(niveau, nom, evalue(r), flush=True)
