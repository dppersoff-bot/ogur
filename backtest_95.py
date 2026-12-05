import requests, numpy as np, pandas as pd
from timestral import TimestralForecaster

B = "https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets/grippe-passages-aux-urgences-et-actes-sos-medecins-departement"
r = requests.get(B + "/records", params={"limit": 2}, timeout=60).json()
print("Colonnes:", list(r["results"][0].keys()))
raw = pd.DataFrame(requests.get(B + "/exports/json", params={"where": "dep='95'"}, timeout=180).json())
print("Lignes Val-d'Oise:", len(raw), "| classes d'age:", raw.filter(like="age").iloc[:, 0].unique())
agecol = [c for c in raw.columns if "age" in c][0]
d = raw[raw[agecol].astype(str).str.contains("Tous")].copy()
d["date"] = pd.to_datetime(d["date_complet"]); d = d.sort_values("date").set_index("date")
print(d.tail(4).to_string())

m = TimestralForecaster.from_pretrained("mistralai/Timestral-209M", device="cpu")
for col in [c for c in d.columns if c.startswith("taux_")]:
    y = d[col].astype(float).dropna()
    if len(y) < 100: continue
    rows = []
    for cut in pd.date_range("2025-11-03", "2026-02-02", freq="7D"):
        fc = m.forecast(y[:cut].values.copy(), prediction_length=3)
        real = y[cut + pd.Timedelta(days=1):].values[:3]
        if len(real) < 3: break
        rows.append([y[:cut].values[-1], real[1], np.asarray(fc.median).ravel()[1],
                     np.asarray(fc.quantile(0.1)).ravel()[1], np.asarray(fc.quantile(0.9)).ravel()[1]])
    a = np.array(rows)
    mae_m, mae_n = np.mean(np.abs(a[:, 2] - a[:, 1])), np.mean(np.abs(a[:, 0] - a[:, 1]))
    cov = np.mean((a[:, 1] >= a[:, 3]) & (a[:, 1] <= a[:, 4]))
    s = y["2025-09-01":"2026-04-30"]
    print(f"\n[{col}] pic {s.max():.0f} semaine du {s.idxmax().date()} | erreur a 2 sem: Timestral {mae_m:.0f} vs naif {mae_n:.0f} "
          f"({100*(1-mae_m/mae_n):.0f}% en moins) | couverture 80%: {cov:.0%}")
    fc = m.forecast(y.values.copy(), prediction_length=3)
    print("  derniere valeur", round(y.iloc[-1]), "| prevision 3 sem: median", np.round(np.asarray(fc.median).ravel()),
          "q90", np.round(np.asarray(fc.quantile(0.9)).ravel()))
