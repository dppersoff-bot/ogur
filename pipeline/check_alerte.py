"""Controle d'honnetete de l'alerte : alertes des la 1re semaine ? comparaison avec une regle naive (tendance)."""
import sys, numpy as np, pandas as pd
import db
niveau = sys.argv[1] if len(sys.argv) > 1 else "dep"
d = db._corrigees_local(niveau)
bt = d[(d.saison != "2026-2027") & (d.saison >= "2023-2024")].dropna(subset=["reel"])
h1 = bt[bt.horizon == 1].sort_values("date_prevision")
h2 = bt[bt.horizon == 2]
res = []
for (z, i, s), o in h1.groupby(["zone", "indicateur", "saison"]):
    seuil = o.seuil_alerte.iloc[0]
    if pd.isna(seuil): continue
    o = o.reset_index(drop=True)
    constat = o[o.dernier >= seuil].date_prevision.min()
    if pd.isna(constat): continue
    x = h2[(h2.zone == z) & (h2.indicateur == i) & (h2.saison == s)].sort_values("date_prevision")
    prem_mod = x[x.alerte].date_prevision.min()
    # regle naive : extrapolation de la croissance hebdo sur 2 semaines
    prev = o.dernier.shift(1)
    naif = o.dernier * (o.dernier / prev.clip(lower=1e-6)).clip(upper=3) ** 2
    prem_naif = o[naif >= seuil].date_prevision.min()
    debut = o.date_prevision.min()
    res.append(dict(zone=z, ind=i, saison=s, constat=constat, debut=debut,
                    lead_mod=max((constat - prem_mod).days, 0) if pd.notna(prem_mod) else 0,
                    lead_naif=max((constat - prem_naif).days, 0) if pd.notna(prem_naif) else 0,
                    mod_des_debut=prem_mod == debut, constat_des_debut=constat == debut))
r = pd.DataFrame(res)
print("cas", len(r), "| constat des la 1re semaine:", int(r.constat_des_debut.sum()), "| alerte modele des la 1re semaine:", int(r.mod_des_debut.sum()))
v = r[~r.constat_des_debut & ~r.mod_des_debut]
for nom, x in [("tous", r), ("hors debut de saison", v)]:
    print(f"{nom}: n={len(x)} avance mediane modele={x.lead_mod.median()}j naif={x.lead_naif.median()}j | moyenne modele={x.lead_mod.mean():.1f} naif={x.lead_naif.mean():.1f} | >=14j modele={100*(x.lead_mod>=14).mean():.0f}% naif={100*(x.lead_naif>=14).mean():.0f}%")
hh = v[v.ind == "taux_hospit_grippe_sau"]
print(f"hospit hors debut: n={len(hh)} mediane modele={hh.lead_mod.median()}j naif={hh.lead_naif.median()}j, >=14j modele={100*(hh.lead_mod>=14).mean():.0f}% naif={100*(hh.lead_naif>=14).mean():.0f}%")
# fausses alertes regle naive vs modele (semaines d'alerte sans depassement dans les 3 semaines)
