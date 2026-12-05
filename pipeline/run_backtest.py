"""Backtest walk-forward : chaque lundi d'octobre a mars, prevision a 1-3 semaines.
Usage : python run_backtest.py <dep|reg> [saisons ex 2024,2025] [inclure_actuel 0|1] [suffixe] [threads]
Sortie : forecasts_<niveau><suffixe>.parquet (une ligne par zone x indicateur x coupure x horizon), pret pour ClickHouse.
Le fichier est reecrit a chaque coupure (reprise possible) ; les coupures deja presentes sont sautees."""
import os, sys, numpy as np, pandas as pd, torch
torch.set_num_threads(int(sys.argv[5]) if len(sys.argv) > 5 else 4)
from forecast import panneaux, prevoir, IND

niveau = sys.argv[1] if len(sys.argv) > 1 else "dep"
saisons = [int(x) for x in (sys.argv[2] if len(sys.argv) > 2 else "2022,2023,2024,2025").split(",") if x]
actuel = (sys.argv[3] if len(sys.argv) > 3 else "1") == "1"
suffixe = sys.argv[4] if len(sys.argv) > 4 else ""
sortie = f"forecasts_{niveau}{suffixe}.parquet"
dep, reg = pd.read_parquet("data_dep.parquet"), pd.read_parquet("data_reg.parquet")
dates, zones, cible, sos = panneaux(dep, reg, niveau)
H = 3
deja = pd.read_parquet(sortie) if os.path.exists(sortie) else pd.DataFrame()
faits = set(zip(deja.saison, deja.date_prevision)) if len(deja) else set()
coupures = []
for s in saisons:
    coupures += [(f"{s}-{s+1}", c) for c in pd.date_range(f"{s}-10-30", f"{s+1}-03-20", freq="7D")]
if actuel:
    coupures.append(("2026-2027", dates[-1]))          # prevision ACTUELLE (saison en cours)
for saison, cut in coupures:
    cut = dates[dates <= cut].max(); i = dates.get_loc(cut) + 1
    if i < 52 or (saison, cut) in faits: continue
    q, lv = prevoir(dates, cible, sos, i, H)
    rows = []
    for zi, z in enumerate(zones):
        for vi, ind in enumerate(IND):
            for h in range(H):
                reel = cible[zi, vi, i + h] if i + h < len(dates) else np.nan
                rows.append(dict(niveau=niveau, zone=z, indicateur=ind, saison=saison, date_prevision=cut,
                                 date_cible=cut + pd.Timedelta(weeks=h + 1), horizon=h + 1, dernier=cible[zi, vi, i - 1],
                                 reel=reel, **{f"q{int(round(l*100)):02d}": q[zi, vi, h, k] for k, l in enumerate(lv)}))
    deja = pd.concat([deja, pd.DataFrame(rows)], ignore_index=True)
    deja.to_parquet(sortie, index=False)
    print(saison, cut.date(), "ok", flush=True)
print(deja.shape)
