import sys, requests, numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
from timestral import TimestralForecaster

NIVEAU = sys.argv[1]  # "reg" ou "dep"
SAISONS = sys.argv[2].split(",")  # ex 2022,2023,2024,2025
DS = {"reg": "grippe-passages-urgences-et-actes-sos-medecin_reg",
      "dep": "grippe-passages-aux-urgences-et-actes-sos-medecins-departement"}[NIVEAU]
url = f"https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets/{DS}/exports/json"
raw = pd.DataFrame(requests.get(url, timeout=300).json())
raw = raw[raw.sursaud_cl_age_gene.astype(str).str.contains("Tous")]
key = "reglib" if NIVEAU == "reg" else "libgeo"
outremer = ["Guadeloupe", "Martinique", "Guyane", "La Réunion", "Mayotte", "Corse", "Haute-Corse", "Corse-du-Sud"]
raw = raw[~raw[key].isin(outremer)]
raw["date"] = pd.to_datetime(raw.date_complet)
m = TimestralForecaster.from_pretrained("mistralai/Timestral-209M", device="cpu")
H = 3
rows = []
for zone, g in raw.groupby(key):
    g = g.sort_values("date").set_index("date")
    for col in ["taux_passages_grippe_sau", "taux_hospit_grippe_sau"]:
        y = g[col].astype(float).interpolate().dropna()
        for s in SAISONS:
            s = int(s)
            for cut in pd.date_range(f"{s}-10-30", f"{s+1}-03-20", freq="7D"):
                cut = y.index[y.index <= cut].max()
                ctx = y[:cut].values
                fut = y[cut + pd.Timedelta(days=1):].values[:H]
                if len(fut) < H or len(ctx) < 52: continue
                fc = m.forecast(ctx.copy(), prediction_length=H)
                med = np.asarray(fc.median).ravel(); q10 = np.asarray(fc.quantile(0.1)).ravel(); q90 = np.asarray(fc.quantile(0.9)).ravel()
                for h in range(H):
                    rows.append(dict(zone=zone, ind=col, saison=f"{s}-{s+1}", cut=cut, h=h + 1, reel=fut[h], dernier=ctx[-1],
                                     med=med[h], q10=q10[h], q90=q90[h]))
    print(zone, "ok", flush=True)
df = pd.DataFrame(rows)
df.to_csv(f"backtest_{NIVEAU}.csv", index=False)

def resume(d):
    return pd.Series({"n": len(d),
                      "gain_vs_naif_%": 100 * (1 - np.mean(np.abs(d.med - d.reel)) / np.mean(np.abs(d.dernier - d.reel))),
                      "couverture80_%": 100 * np.mean((d.reel >= d.q10) & (d.reel <= d.q90)),
                      "sous_q90_%": 100 * np.mean(d.reel <= d.q90),
                      "zones_gagnantes_%": 100 * np.mean(d.groupby("zone").apply(lambda z: np.mean(np.abs(z.med - z.reel)) < np.mean(np.abs(z.dernier - z.reel))))})
pd.set_option("display.width", 200)
print("\n=== PAR INDICATEUR x HORIZON ===\n", df.groupby(["ind", "h"]).apply(resume).round(1).to_string())
print("\n=== PAR SAISON (horizon 2) ===\n", df[df.h == 2].groupby(["ind", "saison"]).apply(resume).round(1).to_string())
# phase de montee : reel > dernier * 1.2
mont = df[(df.h == 2) & (df.reel > df.dernier * 1.2)]
print("\n=== PHASE DE MONTEE (h=2, reel >= +20%) ===\n", mont.groupby("ind").apply(resume).round(1).to_string())
# pic : prevision faite 2 semaines avant la semaine du pic de chaque zone/saison
pk = []
for (z, i, s), d in df[df.h == 2].groupby(["zone", "ind", "saison"]):
    r = d.loc[d.reel.idxmax()]
    pk.append(dict(ecart_med_pct=100 * (r.med - r.reel) / r.reel, pic_sous_q90=r.reel <= r.q90, ind=i))
pk = pd.DataFrame(pk)
print("\n=== AU PIC (prevision faite 2 sem. avant) ===\n", pk.groupby("ind").agg(ecart_median_pct=("ecart_med_pct", "median"),
      pic_couvert_par_q90_pct=("pic_sous_q90", lambda x: 100 * x.mean()), n=("ind", "size")).round(1).to_string())
