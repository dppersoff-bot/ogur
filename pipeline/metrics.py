"""Chiffres cles du projet, calcules uniquement hors echantillon (calibration apprise sur les saisons passees)."""
import json, sys, numpy as np, pandas as pd
import db

res = {}
for niveau in sys.argv[1:] or ["dep", "reg"]:
    d = db._corrigees_local(niveau)
    bt = d[d.saison != "2026-2027"].dropna(subset=["reel"])
    R = {}
    # 1. precision vs prevision naive
    g = bt.groupby(["indicateur", "horizon"]).apply(lambda x: 100 * (1 - np.mean(abs(x.q50 - x.reel)) / np.mean(abs(x.dernier - x.reel))))
    R["gain_vs_naif_pct"] = {f"{i}|h{h}": round(v, 1) for (i, h), v in g.items()}
    gs = bt[bt.horizon == 2].groupby(["indicateur", "saison"]).apply(lambda x: 100 * (1 - np.mean(abs(x.q50 - x.reel)) / np.mean(abs(x.dernier - x.reel))))
    R["gain_h2_par_saison_pct"] = {f"{i}|{s}": round(v, 1) for (i, s), v in gs.items()}
    # 2. fiabilite de la borne haute (corrigee, hors echantillon : saisons >= 2023)
    oos = bt[(bt.saison >= "2023-2024") & (bt.horizon == 2)]
    mont = oos[oos.reel > 1.2 * oos.dernier]
    for nom, x in [("toutes_semaines", oos), ("phases_de_montee", mont)]:
        R[f"reel_sous_borne_haute_brute_pct|{nom}"] = round(100 * np.mean(x.reel <= x.q90), 1)
        R[f"reel_sous_borne_haute_corrigee_pct|{nom}"] = round(100 * np.mean(x.reel <= x.q90_corrige), 1)
    # 3. alerte anticipee vs constat
    leads, rates, fa, n_al = [], 0, 0, 0
    obs = bt[bt.horizon == 1][["zone", "indicateur", "saison", "date_prevision", "dernier", "seuil_alerte"]]
    for (z, i, s), x in bt[(bt.horizon == 2) & (bt.saison >= "2023-2024")].groupby(["zone", "indicateur", "saison"]):
        o = obs[(obs.zone == z) & (obs.indicateur == i) & (obs.saison == s)].sort_values("date_prevision")
        seuil = x.seuil_alerte.iloc[0]
        if pd.isna(seuil): continue
        constat = o[o.dernier >= seuil].date_prevision.min()
        al = x[x.alerte].sort_values("date_prevision")
        n_al += len(al)
        for c in al.date_prevision:
            f = o[(o.date_prevision > c) & (o.date_prevision <= c + pd.Timedelta(weeks=3))]
            if len(f) and f.dernier.max() < seuil: fa += 1
        if pd.isna(constat): continue
        premier = al.date_prevision.min()
        if pd.isna(premier) or premier > constat: rates += 1; leads.append(0)
        else: leads.append((constat - premier).days)
    L = np.array(leads)
    R["alerte"] = dict(cas=int(len(L)), avance_moyenne_jours=round(float(L.mean()), 1), avance_mediane_jours=float(np.median(L)),
                       pct_cas_avec_avance=round(100 * float((L > 0).mean()), 1), pct_cas_avance_14j_ou_plus=round(100 * float((L >= 14).mean()), 1),
                       semaines_alerte=int(n_al), semaines_fausse_alerte=int(fa), pct_fausse_alerte=round(100 * fa / max(n_al, 1), 1),
                       cas_rates=int(rates))
    # 4. situation actuelle
    cur = d[(d.saison == "2026-2027") & (d.indicateur == "taux_hospit_grippe_sau") & (d.horizon == 2)]
    R["actuel"] = dict(date_donnees=str(cur.date_prevision.max())[:10], zones=int(len(cur)), zones_en_alerte=int(cur.alerte.sum()),
                       top=cur.sort_values("jauge_haute_pct", ascending=False).head(10)[["zone", "jauge_centrale_pct", "jauge_haute_pct"]].to_dict("records"))
    R["n_previsions_backtest"] = int(len(bt))
    res[niveau] = R
    print(json.dumps({niveau: R}, ensure_ascii=False, indent=1, default=str))
json.dump(res, open("chiffres_cles.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
