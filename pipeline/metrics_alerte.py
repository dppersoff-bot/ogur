"""Ajoute a chiffres_cles.json l'evaluation de l'alerte graduee (vs regle naive) et la situation actuelle."""
import json, importlib, sys
import pandas as pd
res = json.load(open("chiffres_cles.json", encoding="utf-8"))
for niveau in ["dep", "reg"]:
    sys.argv = ["x", niveau]
    import check_alerte2 as c2; importlib.reload(c2)
    import check_alerte3 as c3; importlib.reload(c3)
    regles = {"pre_alerte_modele_q80_h3": c3.quant("q80", 3), "naif_tendance_k1.5": c3.naif(1.5),
              "alerte_modele_q60_h3": c3.quant("q60", 3), "naif_tendance_k1": c3.naif(1)}
    tout = c2.h1
    A = {"global_2023_2026": {n: c2.evalue(r) for n, r in regles.items()}}
    for s in sorted(tout.saison.unique()):
        c2.h1 = tout[tout.saison == s]
        A[s] = {n: c2.evalue(r) for n, r in regles.items()}
    c2.h1 = tout
    d = c2.d
    cur = d[(d.saison == "2026-2027") & (d.indicateur == "taux_hospit_grippe_sau") & (d.horizon == 3)]
    A["actuel_h3"] = cur.niveau_alerte.value_counts().to_dict()
    A["actuel_liste"] = cur[cur.niveau_alerte != "aucune"].sort_values("q80", ascending=False)[["zone", "niveau_alerte"]].to_dict("records")
    res[niveau].pop("alerte", None)
    res[niveau]["alerte_graduee"] = A
    print(niveau, json.dumps(A["global_2023_2026"], default=float), A["actuel_h3"])
json.dump(res, open("chiffres_cles.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)
