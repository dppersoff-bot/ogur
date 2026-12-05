import requests, numpy as np, pandas as pd, warnings
warnings.filterwarnings("ignore")
from timestral import TimestralForecaster

url = "https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets/grippe-passages-urgences-et-actes-sos-medecin_reg/exports/json"
raw = pd.DataFrame(requests.get(url, timeout=300).json())
raw = raw[raw.sursaud_cl_age_gene.astype(str).str.contains("Tous")]
excl = ["Guadeloupe", "Martinique", "Guyane", "Réunion", "La Réunion", "Mayotte", "Corse"]
raw = raw[~raw.reglib.isin(excl)]
raw["date"] = pd.to_datetime(raw.date_complet)
IND = ["taux_passages_grippe_sau", "taux_hospit_grippe_sau"]
P = {c: raw.pivot_table(index="date", columns="reglib", values=c).sort_index().interpolate(limit_direction="both") for c in IND + ["taux_actes_grippe_sos"]}
dates = P[IND[0]].index
zones = list(P[IND[0]].columns)
print("Zones:", len(zones), zones)

def vacances(ds):  # semaines de vacances de Noel et d'hiver (approx. nationale)
    wk = ds.isocalendar().week.values
    return ((wk >= 52) | (wk <= 1)).astype(float) + ((wk >= 7) & (wk <= 9)).astype(float) * 0.5

m = TimestralForecaster.from_pretrained("mistralai/Timestral-209M", device="cpu")
H = 3
rows = []
for s in [2022, 2023, 2024, 2025]:
    for cut in pd.date_range(f"{s}-10-30", f"{s+1}-03-20", freq="7D"):
        cut = dates[dates <= cut].max(); i = dates.get_loc(cut) + 1
        if i + H > len(dates) or i < 52: continue
        ctx = np.stack([np.stack([P[c][z].values[:i] for c in IND]) for z in zones])  # (B, V, T)
        sos = np.stack([[P["taux_actes_grippe_sos"][z].values[:i]] for z in zones])   # (B, 1, T)
        hol = np.tile(vacances(pd.DatetimeIndex(list(dates[:i]) + [dates[i - 1] + pd.Timedelta(weeks=k + 1) for k in range(H)])), (len(zones), 1, 1))
        fut = np.stack([np.stack([P[c][z].values[i:i + H] for c in IND]) for z in zones])
        variants = {"v1_univarie": dict(context=ctx.reshape(-1, i)),
                    "v2_joint+SOS+vacances": dict(context=ctx, past_covariates=sos, known_covariates=hol)}
        for name, kw in variants.items():
            fc = m.forecast(prediction_length=H, **{k: v.copy() for k, v in kw.items()})
            q = np.asarray(fc.quantiles)
            levels = np.asarray(getattr(fc, "quantile_levels", np.linspace(0.05, 0.95, q.shape[-1])))
            q = q.reshape(len(zones), len(IND), H, -1)
            med = q[..., np.argmin(np.abs(levels - 0.5))]; q10 = q[..., np.argmin(np.abs(levels - 0.1))]; q90 = q[..., np.argmin(np.abs(levels - 0.9))]
            for zi, z in enumerate(zones):
                for vi, c in enumerate(IND):
                    for h in range(H):
                        rows.append(dict(variante=name, zone=z, ind=c, saison=f"{s}-{s+1}", cut=cut, h=h + 1, reel=fut[zi, vi, h],
                                         dernier=ctx[zi, vi, -1], med=med[zi, vi, h], q10=q10[zi, vi, h], q90=q90[zi, vi, h]))
    print("saison", s, "ok", flush=True)
df = pd.DataFrame(rows); df.to_csv("backtest_v2.csv", index=False)

def resume(d):
    return pd.Series({"n": len(d), "gain_vs_naif_%": 100 * (1 - np.mean(np.abs(d.med - d.reel)) / np.mean(np.abs(d.dernier - d.reel))),
                      "couv80_%": 100 * np.mean((d.reel >= d.q10) & (d.reel <= d.q90)), "sous_q90_%": 100 * np.mean(d.reel <= d.q90)})
pd.set_option("display.width", 220)
print("\n=== GLOBAL (h=1..3) ===\n", df.groupby(["variante", "ind", "h"]).apply(resume).round(1).to_string())
print("\n=== PAR SAISON h=2 ===\n", df[df.h == 2].groupby(["variante", "ind", "saison"]).apply(resume).round(1).to_string())
mont = df[(df.h == 2) & (df.reel > df.dernier * 1.2)]
print("\n=== MONTEE h=2 ===\n", mont.groupby(["variante", "ind"]).apply(resume).round(1).to_string())
pk = []
for (v, z, i, s), d in df[df.h == 2].groupby(["variante", "zone", "ind", "saison"]):
    r = d.loc[d.reel.idxmax()]
    pk.append(dict(variante=v, ind=i, ecart=100 * (r.med - r.reel) / r.reel, ecart_q90=100 * (r.q90 - r.reel) / r.reel, couvert=r.reel <= r.q90))
pk = pd.DataFrame(pk)
print("\n=== PIC, prevision 2 sem. avant ===\n", pk.groupby(["variante", "ind"]).agg(ecart_median_pct=("ecart", "median"),
      ecart_q90_pct=("ecart_q90", "median"), pic_sous_q90_pct=("couvert", lambda x: 100 * x.mean()), n=("ind", "size")).round(1).to_string())
