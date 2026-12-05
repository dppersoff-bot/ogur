"""Backtest sur 40 hivers (1985-2026) : incidence des syndromes grippaux du reseau Sentinelles, 21 anciennes regions.
Meme modele, memes regles. Usage : python run_sentinelles.py <annee_debut> <annee_fin> <suffixe> [threads]"""
import os, sys, numpy as np, pandas as pd, torch
a0, a1, suffixe = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
torch.set_num_threads(int(sys.argv[4]) if len(sys.argv) > 4 else 4)
from forecast import modele, vacances
CTX, H, LOT = 104, 3, 12
d = pd.read_csv("sentinelles_reg.csv")
d = d[~d.geo_name.isin(["OUTRE-MER", "CORSE"]) & (d.geo_insee != 0)].copy()
d["inc100"] = pd.to_numeric(d.inc100, errors="coerce")
d["date"] = pd.to_datetime(d.week.astype(str) + "1", format="%G%V%u")
piv = d.pivot_table(index="date", columns="geo_name", values="inc100").sort_index()
dates = pd.date_range(piv.index.min(), piv.index.max(), freq="7D")
piv = piv.reindex(dates).interpolate(limit_direction="both").fillna(0)
zones = list(piv.columns); B = len(zones)
cible = piv.values.T[:, None, :]
sortie = f"forecasts_sentinelles{suffixe}.parquet"
deja = pd.read_parquet(sortie) if os.path.exists(sortie) else pd.DataFrame()
faits = set(zip(deja.saison, deja.date_prevision)) if len(deja) else set()
coupures = []
for a in range(a0, a1 + 1):
    for c in pd.date_range(f"{a}-09-01", f"{a+1}-03-31", freq="7D"):
        cc = dates[dates <= c].max()
        if (f"{a}-{a+1}", cc) not in faits and dates.get_loc(cc) + 1 >= CTX: coupures.append((f"{a}-{a+1}", cc))
print(B, "regions,", len(coupures), "coupures", flush=True)
for k in range(0, len(coupures), LOT):
    lot = coupures[k:k + LOT]; ctx, kc = [], []
    for s, c in lot:
        i = dates.get_loc(c) + 1
        fut = pd.DatetimeIndex(list(dates[i - CTX:i]) + [c + pd.Timedelta(weeks=h + 1) for h in range(H)])
        ctx.append(cible[:, :, i - CTX:i]); kc.append(np.tile(vacances(fut), (B, 1, 1)))
    fc = modele().forecast(np.concatenate(ctx).copy(), prediction_length=H, known_covariates=np.concatenate(kc))
    q, lv = np.asarray(fc.quantiles), np.asarray(fc.quantile_levels)
    rows = []
    for j, (s, c) in enumerate(lot):
        i = dates.get_loc(c) + 1
        for zi, z in enumerate(zones):
            for h in range(H):
                rows.append(dict(niveau="reg", patho="sentinelles", zone=z, indicateur="incidence", saison=s, date_prevision=c,
                                 date_cible=c + pd.Timedelta(weeks=h + 1), horizon=h + 1, dernier=cible[zi, 0, i - 1],
                                 reel=cible[zi, 0, i + h] if i + h < len(dates) else np.nan,
                                 **{f"q{int(round(l * 100)):02d}": q[j * B + zi, 0, h, kk] for kk, l in enumerate(lv)}))
    deja = pd.concat([deja, pd.DataFrame(rows)], ignore_index=True); deja.to_parquet(sortie, index=False)
    print(lot[0][1].date(), "->", lot[-1][1].date(), "ok", flush=True)
print("FINI", deja.shape, flush=True)
