"""Reference pandas des vues SQL (ancien calcul hors ligne). Ne sert plus en production :
uniquement a verifier que ClickHouse donne exactement les memes resultats (voir verifier_sql.py)."""
import os, numpy as np, pandas as pd
ICI = os.path.dirname(__file__)


def corrigees(niveau="dep") -> pd.DataFrame:
    p = pd.read_parquet(os.path.join(ICI, f"forecasts_{niveau}.parquet"))
    out = []
    for s in sorted(p.saison.unique()):
        cur = p[p.saison == s].copy()
        past = p[(p.saison < s) & p.reel.notna()]
        fac = past.assign(z=(past.reel - past.q50) / (past.q90 - past.q50).clip(lower=1e-6)) \
                  .groupby(["indicateur", "horizon"]).z.quantile(0.9).rename("facteur")
        cur = cur.join(fac, on=["indicateur", "horizon"]); cur["facteur"] = cur.facteur.fillna(1.0)
        prev = f"{int(s[:4]) - 1}-{s[:4]}"
        pic = p[(p.saison == prev) & (p.horizon == 1)].groupby(["zone", "indicateur"]).reel.max().rename("pic_saison_precedente")
        out.append(cur.join(pic, on=["zone", "indicateur"]))
    d = pd.concat(out)
    d["q90_corrige"] = d.q50 + d.facteur * (d.q90 - d.q50)
    d["seuil_alerte"] = 0.5 * d.pic_saison_precedente
    d["niveau_alerte"] = np.select([d.q60 >= d.seuil_alerte, d.q80 >= d.seuil_alerte], ["alerte", "pre_alerte"], "aucune")
    return d


def verdicts(niveau="dep") -> pd.DataFrame:
    d = corrigees(niveau)
    d = d[d.saison >= "2023-2024"]
    h1 = d[d.horizon == 1].sort_values("date_prevision")
    h3 = d[d.horizon == 3].set_index(["zone", "indicateur", "saison", "date_prevision"])[["q60", "q80"]].sort_index()
    R = []
    for (z, i, s), o in h1.groupby(["zone", "indicateur", "saison"]):
        seuil = o.seuil_alerte.iloc[0]
        if pd.isna(seuil) or seuil <= 0:
            continue
        o = o.reset_index(drop=True)
        x = h3.loc[(z, i, s)].reindex(o.date_prevision).reset_index(drop=True)
        g = (o.dernier / o.dernier.shift(1).clip(lower=1e-6)).clip(upper=3)
        naif = (o.dernier * g ** 1.5 >= seuil)
        mx = pd.Series([o.dernier.iloc[k + 1:k + 4].max() if k + 1 < len(o) else np.nan for k in range(len(o))])
        dm = np.select([x.q60 >= seuil, x.q80 >= seuil], ["alerte", "pre_alerte"], "aucune")
        dn = np.where(naif, "alerte", "aucune")

        def juge(dec):
            return np.select([o.dernier >= seuil, mx.isna(), (dec != "aucune") & (mx >= seuil), dec != "aucune", mx >= seuil],
                             ["en_vague", "en_attente", "bonne_alerte", "fausse_alerte", "ratee"], "calme_correct")
        R.append(pd.DataFrame(dict(saison=s, date_prevision=o.date_prevision, zone=z, indicateur=i, dernier=o.dernier, seuil=seuil,
                                   max_3sem=mx, decision_modele=dm, decision_naive=dn, verdict_modele=juge(dm), verdict_naif=juge(dn))))
    return pd.concat(R, ignore_index=True)
