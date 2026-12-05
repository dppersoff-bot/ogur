import json, numpy as np
from eval_lib import prepare, cas, resume, ic
d = prepare("forecasts_bronchiolite_reg_reg.parquet")
ev = sorted(d.saison.unique())[1:]
x = d[(d.indicateur == "hospit") & (d.horizon == 2) & d.reel.notna() & d.saison.isin(ev)]
print("saisons", ev, "gain h2", round(100 * (1 - (x.q50 - x.reel).abs().mean() / (x.dernier - x.reel).abs().mean()), 1))
c = cas(d[d.saison.isin(ev)])
for n in ["pre_alerte", "naif_k1.5", "alerte", "naif_k1"]:
    r = resume(c, n); print(n, {k: round(float(v), 1) for k, v in r.items()}, ic(c, n, "pct14", 500), ic(c, n, "pct_fausses", 500))
c22 = c[c.saison == "2022-2023"]
for n in ["pre_alerte", "naif_k1.5"]:
    print("2022-23", n, {k: round(float(v), 1) for k, v in resume(c22, n).items()})
