import inspect, requests, numpy as np, pandas as pd
from timestral import TimestralForecaster

B = "https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets/grippe-passages-urgences-et-actes-sos-medecin_reg/exports/json"
raw = pd.DataFrame(requests.get(B, timeout=120).json())
print("Classes d'age:", raw.sursaud_cl_age_gene.unique())
d = raw[(raw.reglib == "Île-de-France") & (raw.sursaud_cl_age_gene.str.contains("Tous"))].copy()
d["date"] = pd.to_datetime(d.date_complet)
d = d.sort_values("date").set_index("date")
y = d["taux_passages_grippe_sau"].astype(float)
sos = d["taux_actes_grippe_sos"].astype(float)
print(f"IDF tous ages: {len(y)} semaines, {y.index.min().date()} -> {y.index.max().date()}")
print("Dernieres semaines:\n", d[["semaine", "taux_passages_grippe_sau", "taux_actes_grippe_sos"]].tail(6).to_string())

m = TimestralForecaster.from_pretrained("mistralai/Timestral-209M", device="cpu")
print("\nSignature forecast:", inspect.signature(m.forecast))

s25 = y["2025-09-01":"2026-04-30"]
pk = s25.idxmax()
print(f"\nSaison 2025-26 : pic reel {s25.max():.0f} (pour 10 000 passages) semaine du {pk.date()}")

H = 3
rows = []
for cut in pd.date_range("2025-11-03", "2026-02-02", freq="7D"):
    ctx = y[:cut].values
    fc = m.forecast(ctx.copy(), prediction_length=H)
    med, lo, hi = (np.asarray(fc.median).ravel(), np.asarray(fc.quantile(0.1)).ravel(), np.asarray(fc.quantile(0.9)).ravel())
    real = y[cut + pd.Timedelta(days=1):].values[:H]
    if len(real) < H: break
    rows.append(dict(coupure=cut.date(), dernier=ctx[-1], reel_j14=real[1], prev_j14=med[1], q10_j14=lo[1], q90_j14=hi[1],
                     reel_j21=real[2], prev_j21=med[2], q90_j21=hi[2]))
bt = pd.DataFrame(rows)
pd.set_option("display.width", 200)
print("\nBacktest (taux pour 10 000 passages, horizon 2 et 3 semaines):\n", bt.round(0).to_string(index=False))
for h in ["j14", "j21"]:
    mae_m = np.mean(np.abs(bt[f"prev_{h}"] - bt[f"reel_{h}"]))
    mae_n = np.mean(np.abs(bt["dernier"] - bt[f"reel_{h}"]))
    print(f"Horizon {h}: erreur moyenne Timestral {mae_m:.1f} vs naif (valeur actuelle) {mae_n:.1f} -> {100*(1-mae_m/mae_n):.0f}% d'erreur en moins")
cov = np.mean((bt.reel_j14 >= bt.q10_j14) & (bt.reel_j14 <= bt.q90_j14))
print(f"Couverture fourchette 80% a 2 semaines: {cov:.0%}")

fc = m.forecast(y.values.copy(), prediction_length=3)
print("\nPREVISION ACTUELLE IDF (3 prochaines semaines): median", np.round(np.asarray(fc.median).ravel(), 0),
      "q90", np.round(np.asarray(fc.quantile(0.9)).ravel(), 0))
