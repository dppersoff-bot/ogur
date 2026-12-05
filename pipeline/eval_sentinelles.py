"""Evaluation des 40 hivers Sentinelles avec exactement les regles de eval_multi (+ resultats par decennie)."""
import json, glob, numpy as np, pandas as pd
from eval_lib import prepare, cas, resume, ic
p = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("forecasts_sentinelles_p*.parquet"))]).drop_duplicates(["zone", "saison", "date_prevision", "horizon"])
p.to_parquet("forecasts_sentinelles.parquet", index=False)
d = prepare("forecasts_sentinelles.parquet")
saisons = sorted(d.saison.unique()); ev = saisons[1:]
R = {"hivers_evalues": len(ev), "premier": ev[0], "dernier": ev[-1], "n_previsions": int(d.reel.notna().sum())}
for h in (1, 2, 3):
    x = d[(d.horizon == h) & d.reel.notna()]
    R[f"gain_vs_naif_h{h}"] = round(100 * (1 - (x.q50 - x.reel).abs().mean() / (x.dernier - x.reel).abs().mean()), 1)
x = d[d.saison.isin(ev) & (d.horizon == 2) & d.reel.notna()]; m = x[x.reel > 1.2 * x.dernier]
R["sous_borne_corrigee"] = round(100 * (x.reel <= x.q90c).mean(), 1); R["sous_borne_corrigee_montee"] = round(100 * (m.reel <= m.q90c).mean(), 1)
c = cas(d[d.saison.isin(ev)])
for n in ["pre_alerte", "naif_k1.5", "alerte", "naif_k1"]:
    r = resume(c, n); r = {k: (round(float(v), 1) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()}
    r["ic95_pct14"] = ic(c, n, "pct14", 500); r["ic95_pct_fausses"] = ic(c, n, "pct_fausses", 500); R[n] = r
c["decennie"] = c.saison.str[:3] + "0s"
R["par_decennie"] = {dec: {n: {k: round(float(v), 1) for k, v in resume(g, n).items()} for n in ["pre_alerte", "naif_k1.5"]} for dec, g in c.groupby("decennie")}
c["gagne"] = 0
R["par_hiver"] = {s: {n: round(float(resume(g, n)["pct_fausses"]), 1) for n in ["pre_alerte", "naif_k1.5"]} for s, g in c.groupby("saison")}
json.dump(R, open("resultats_sentinelles.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in R.items() if k != "par_hiver"}, ensure_ascii=False))
w = sum(1 for v in R["par_hiver"].values() if v["pre_alerte"] < v["naif_k1.5"]); print("hivers ou Vague fait moins de fausses pre-alertes:", w, "/", len(R["par_hiver"]))
