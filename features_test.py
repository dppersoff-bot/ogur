import numpy as np, pandas as pd
df = pd.read_csv("backtest_v2.csv", parse_dates=["cut"])
df = df[df.variante.str.startswith("v2")]
raw = df[df.h == 1][["zone", "ind", "cut", "dernier"]]  # serie observee a chaque coupure

# ---------- FEATURE A : ALERTE ANTICIPEE (regle "haut de fourchette") ----------
obs = pd.read_csv("backtest_v2.csv", parse_dates=["cut"])
obs = obs[(obs.variante.str.startswith("v2")) & (obs.h == 1)]
res = []
for (z, ind), g in df[df.h == 2].groupby(["zone", "ind"]):
    g = g.sort_values("cut")
    seasons = sorted(g.saison.unique())
    for i, s in enumerate(seasons[1:], 1):
        prev = g[g.saison == seasons[i - 1]]
        thr = 0.5 * prev.reel.max()                       # seuil connu a l'avance : 50% du pic de la saison precedente
        cur = g[g.saison == s]
        o = obs[(obs.zone == z) & (obs.ind == ind) & (obs.saison == s)].sort_values("cut")
        reac = o[o.dernier >= thr].cut.min()               # reactif : on constate le depassement
        if pd.isna(reac): continue
        al = cur[cur.q90 >= thr]
        ant = al.cut.min()
        fa = 0
        for c in al.cut:                                    # fausse alerte : seuil jamais atteint dans les 3 semaines
            fut = o[(o.cut > c) & (o.cut <= c + pd.Timedelta(weeks=3))]
            if len(fut) and fut.dernier.max() < thr: fa += 1
        res.append(dict(ind=ind, saison=s, avance_jours=(reac - ant).days if pd.notna(ant) else 0, fausses=fa, alertes=len(al)))
r = pd.DataFrame(res)
print("=== FEATURE A : alerte quand le haut de fourchette a J+14 depasse 50% du pic de l'an dernier ===")
print(r.groupby("ind").agg(cas=("avance_jours", "size"), avance_moy_jours=("avance_jours", "mean"),
      avance_med_jours=("avance_jours", "median"), pct_cas_en_avance=("avance_jours", lambda x: 100 * (x > 0).mean()),
      fausses_alertes_total=("fausses", "sum"), alertes_total=("alertes", "sum")).round(1).to_string())

# ---------- FEATURE B : FOURCHETTE AUTO-CALIBREE (calibre sur 2022-2025, teste sur 2025-26) ----------
print("\n=== FEATURE B : fourchette auto-corrigee (apprise sur saisons passees, testee sur 2025-26) ===")
for ind in df.ind.unique():
    d = df[(df.ind == ind) & (df.h == 2)].copy()
    tr, te = d[d.saison != "2025-2026"], d[d.saison == "2025-2026"].copy()
    up = ((tr.reel - tr.med) / (tr.q90 - tr.med).clip(lower=1e-6)); lo = ((tr.med - tr.reel) / (tr.med - tr.q10).clip(lower=1e-6))
    cu, cl = np.quantile(up, 0.9), np.quantile(lo, 0.9)
    te["q90c"] = te.med + cu * (te.q90 - te.med); te["q10c"] = (te.med - cl * (te.med - te.q10)).clip(lower=0)
    rise = te.reel > te.dernier * 1.2
    cov = lambda a, b, m: 100 * np.mean((te.reel[m] >= a[m]) & (te.reel[m] <= b[m]))
    allm = np.ones(len(te), bool)
    print(f"{ind}: facteurs haut x{cu:.2f} bas x{cl:.2f}")
    print(f"   couverture 80% globale : avant {cov(te.q10, te.q90, allm):.0f}% -> apres {cov(te.q10c, te.q90c, allm):.0f}%")
    print(f"   couverture en phase de montee : avant {cov(te.q10, te.q90, rise):.0f}% -> apres {cov(te.q10c, te.q90c, rise):.0f}%")
    print(f"   largeur moyenne de la fourchette : x{np.mean(te.q90c - te.q10c) / np.mean(te.q90 - te.q10):.2f}")
