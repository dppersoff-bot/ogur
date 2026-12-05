"""Backtest walk-forward pour une pathologie quelconque, SANS AUCUN reglage specifique (meme modele, memes covariables).
Usage : python run_backtest_multi.py <patho> <mode saison|annee> <annees ex 2022,2023> <suffixe> [threads] [lot]
 - saison : coupures chaque lundi du 30/10 au 20/03 ; annee : chaque lundi du 01/07 au 30/06 (Covid, vagues d'ete)
 - contexte = 156 dernieres semaines (identique pour toutes les coupures -> plusieurs coupures par appel du modele)
Sortie : forecasts_<patho>_dep<suffixe>.parquet, reecrit apres chaque lot (reprise possible)."""
import os, sys, numpy as np, pandas as pd, torch
patho, mode, annees, suffixe = sys.argv[1], sys.argv[2], [int(a) for a in sys.argv[3].split(",")], sys.argv[4]
torch.set_num_threads(int(sys.argv[5]) if len(sys.argv) > 5 else 4)
LOT = int(sys.argv[6]) if len(sys.argv) > 6 else 6
from forecast import modele, vacances
CTX, H = int(os.environ.get("CTX", 76)), 3
ZD = set(pd.read_parquet("data_dep.parquet").zone)
ZR = set(pd.read_parquet("data_reg.parquet").zone)
age = "0 an" if patho == "bronchiolite" else "Tous"
NIV = os.environ.get("NIVEAU", "dep")
reg = pd.read_parquet(f"data_{patho}_reg.parquet")
CODES = {"11": "le-de-France", "24": "Centre-Val", "27": "Bourgogne", "28": "Normandie", "32": "Hauts-de-France", "44": "Grand Est",
         "52": "Pays de la Loire", "53": "Bretagne", "75": "Nouvelle Aquitaine", "76": "Occitanie", "84": "Auvergne", "93": "Provence"}
nom = {c: next(z for z in ZR if m in z) for c, m in CODES.items()}
reg["zone"] = reg.zone.astype(str).map(lambda z: nom.get(z, z))
reg = reg[reg.zone.isin(ZR) & reg.age.str.contains(age)]
if NIV == "dep":
    dep = pd.read_parquet(f"data_{patho}_dep.parquet"); dep = dep[dep.zone.isin(ZD) & dep.age.str.contains(age)]
else:
    dep = reg.copy(); dep["reglib"] = dep.zone
dates = pd.DatetimeIndex(sorted(dep.date.unique()))
zones = sorted(dep.zone.unique())
piv = {c: dep.pivot_table(index="date", columns="zone", values=c).reindex(dates).interpolate(limit_direction="both").fillna(0) for c in ["passages", "hospit"]}
cible = np.stack([np.stack([piv[c][z].values for c in ["passages", "hospit"]]) for z in zones])
sosr = reg.pivot_table(index="date", columns="zone", values="sos").reindex(dates).interpolate(limit_direction="both").fillna(0)
z2r = dep.drop_duplicates("zone").set_index("zone").reglib.to_dict()
sos = np.stack([[sosr[z2r[z]].values if z2r.get(z) in sosr.columns else np.zeros(len(dates))] for z in zones])
sortie = f"forecasts_{patho}_{NIV}{suffixe}.parquet"
deja = pd.read_parquet(sortie) if os.path.exists(sortie) else pd.DataFrame()
faits = set(zip(deja.saison, deja.date_prevision)) if len(deja) else set()
coupures = []
for a in annees:
    rng = pd.date_range(f"{a}-09-01", f"{a+1}-03-31", freq="7D") if mode == "saison" else pd.date_range(f"{a}-07-01", f"{a+1}-06-30", freq="7D")
    coupures += [(f"{a}-{a+1}", dates[dates <= c].max()) for c in rng]
coupures = [(s, c) for s, c in coupures if (s, c) not in faits and dates.get_loc(c) + 1 >= CTX]
print(patho, len(zones), "zones,", len(coupures), "coupures a faire", flush=True)
B = len(zones)
for k in range(0, len(coupures), LOT):
    lot = coupures[k:k + LOT]
    ctx, pc, kc = [], [], []
    for s, c in lot:
        i = dates.get_loc(c) + 1
        fut = pd.DatetimeIndex(list(dates[i - CTX:i]) + [c + pd.Timedelta(weeks=h + 1) for h in range(H)])
        ctx.append(cible[:, :, i - CTX:i]); pc.append(sos[:, :, i - CTX:i]); kc.append(np.tile(vacances(fut), (B, 1, 1)))
    fc = modele().forecast(np.concatenate(ctx).copy(), prediction_length=H, past_covariates=np.concatenate(pc).copy(), known_covariates=np.concatenate(kc))
    q, lv = np.asarray(fc.quantiles), np.asarray(fc.quantile_levels)
    rows = []
    for j, (s, c) in enumerate(lot):
        i = dates.get_loc(c) + 1
        for zi, z in enumerate(zones):
            for vi, ind in enumerate(["passages", "hospit"]):
                for h in range(H):
                    rows.append(dict(niveau=NIV, patho=patho, zone=z, indicateur=ind, saison=s, date_prevision=c,
                                     date_cible=c + pd.Timedelta(weeks=h + 1), horizon=h + 1, dernier=cible[zi, vi, i - 1],
                                     reel=cible[zi, vi, i + h] if i + h < len(dates) else np.nan,
                                     **{f"q{int(round(l * 100)):02d}": q[j * B + zi, vi, h, kk] for kk, l in enumerate(lv)}))
    deja = pd.concat([deja, pd.DataFrame(rows)], ignore_index=True)
    deja.to_parquet(sortie, index=False)
    print(patho, lot[0][1].date(), "->", lot[-1][1].date(), "ok", flush=True)
print("FINI", deja.shape, flush=True)
