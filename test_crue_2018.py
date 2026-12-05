import requests, numpy as np, pandas as pd
from timestral import TimestralForecaster

B = "https://hubeau.eaufrance.fr/api/v2/hydrometrie/obs_elab"
r = requests.get(B, params={"code_entite": "F700000103", "grandeur_hydro_elab": "HIXnJ",
                            "date_debut_obs_elab": "2006-01-01", "size": 20000}, timeout=60)
df = pd.DataFrame(r.json()["data"])
s = df.set_index(pd.to_datetime(df["date_obs_elab"]))["resultat_obs_elab"].sort_index() / 1000
print(f"Historique hauteur max journaliere Austerlitz: {len(s)} jours, {s.index.min().date()} -> {s.index.max().date()}")
print(f"Pic historique sur la periode: {s.max():.2f} m le {s.idxmax().date()}")

model = TimestralForecaster.from_pretrained("mistralai/Timestral-209M", device="cpu")
for cut in ["2018-01-18", "2018-01-22"]:
    ctx = s[:cut].values
    fc = model.forecast(ctx, prediction_length=10)
    med = np.asarray(fc.median).ravel()
    q90 = np.asarray(fc.quantile(0.9)).ravel()
    real = s[pd.Timestamp(cut) + pd.Timedelta(days=1):].values[:10]
    print(f"\nPrevision faite le {cut} (10 jours):")
    print("  reel  :", np.round(real, 2))
    print("  median:", np.round(med, 2))
    print("  q90   :", np.round(q90, 2))
