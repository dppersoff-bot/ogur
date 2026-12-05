"""Evaluation identique pour toutes les epidemies (hors echantillon) + intervalles de confiance (bootstrap par zone).
Regles FIXEES sur la grippe, appliquees telles quelles aux autres epidemies :
  seuil = 50 % du pic de la saison precedente ; pre-alerte = q80 a 3 sem. >= seuil ; alerte = q60 a 3 sem. >= seuil ;
  borne haute corrigee = q50 + facteur * (q90 - q50), facteur appris sur les saisons passees.
Usage : python eval_multi.py  -> resultats_multi.json"""
import json, numpy as np, pandas as pd
rng = np.random.default_rng(0)
FICHIERS = {"grippe|dep": "forecasts_dep.parquet", "grippe|reg": "forecasts_reg.parquet",
            "covid|reg": "forecasts_covid_reg4.parquet", "bronchiolite|reg": "forecasts_bronchiolite_reg_reg.parquet",
            "gastro|reg": "forecasts_gastro_reg_reg.parquet", "ira|reg": "forecasts_ira_reg_reg.parquet"}
HOSP = {"taux_hospit_grippe_sau": "hospit", "taux_passages_grippe_sau": "passages"}


def prepare(f):
    p = pd.read_parquet(f); p["indicateur"] = p.indicateur.replace(HOSP)
    out = []
    for s in sorted(p.saison.unique()):
        cur = p[p.saison == s].copy(); past = p[(p.saison < s) & p.reel.notna()]
        fac = past.assign(z=(past.reel - past.q50) / (past.q90 - past.q50).clip(lower=1e-6)).groupby(["indicateur", "horizon"]).z.quantile(0.9).rename("facteur")
        cur = cur.join(fac, on=["indicateur", "horizon"]); cur["facteur"] = cur.facteur.fillna(1.0)
        prev = f"{int(s[:4]) - 1}-{s[:4]}"
        pic = p[(p.saison == prev) & (p.horizon == 1)].groupby(["zone", "indicateur"]).reel.max().rename("pic")
        out.append(cur.join(pic, on=["zone", "indicateur"]))
    d = pd.concat(out); d["q90c"] = d.q50 + d.facteur * (d.q90 - d.q50); d["seuil"] = 0.5 * d.pic
    return d


def cas(d):
    """Une ligne par (zone, indicateur, saison) evaluable : date du constat, premiere pre-alerte/alerte modele et naive, fausses alertes."""
    h1 = d[d.horizon == 1].sort_values("date_prevision"); h3 = d[d.horizon == 3].set_index(["zone", "indicateur", "saison", "date_prevision"])
    R = []
    for (z, i, s), o in h1.groupby(["zone", "indicateur", "saison"]):
        seuil = o.seuil.iloc[0]
        if pd.isna(seuil) or seuil <= 0: continue
        o = o.reset_index(drop=True); x = h3.loc[(z, i, s)].reindex(o.date_prevision)
        prev = o.dernier.shift(1).clip(lower=1e-6); g = (o.dernier / prev).clip(upper=3)
        regles = {"pre_alerte": x.q80.values >= seuil, "alerte": x.q60.values >= seuil,
                  "naif_k1.5": (o.dernier * g ** 1.5 >= seuil).values, "naif_k1": (o.dernier * g >= seuil).values}
        sous = (o.dernier < seuil).values
        constat = o.date_prevision[o.dernier >= seuil].min()
        r = dict(zone=z, ind=i, saison=s, franchi=pd.notna(constat))
        for n, a in regles.items():
            a = a & sous; idx = np.where(a)[0]
            fa = sum(1 for k in idx if len(o.dernier.iloc[k + 1:k + 4]) and o.dernier.iloc[k + 1:k + 4].max() < seuil)
            r[f"{n}_alertes"], r[f"{n}_fausses"] = len(idx), fa
            prem = o.date_prevision[a].min()
            r[f"{n}_avance"] = (max((constat - prem).days, 0) if pd.notna(prem) and prem <= constat else 0) if pd.notna(constat) else np.nan
        R.append(r)
    return pd.DataFrame(R)


def resume(c, n):
    f = c[c.franchi]
    return dict(cas=int(len(f)), pct14=100 * (f[f"{n}_avance"] >= 14).mean() if len(f) else np.nan,
                avance_moy=f[f"{n}_avance"].mean() if len(f) else np.nan,
                pct_fausses=100 * c[f"{n}_fausses"].sum() / max(c[f"{n}_alertes"].sum(), 1), alertes=int(c[f"{n}_alertes"].sum()))


def ic(c, n, cle, B=1000):
    zones = c.zone.unique(); g = {z: c[c.zone == z] for z in zones}; v = []
    for _ in range(B):
        v.append(resume(pd.concat([g[z] for z in rng.choice(zones, len(zones))]), n)[cle])
    return [round(float(np.nanpercentile(v, 2.5)), 1), round(float(np.nanpercentile(v, 97.5)), 1)]


RES = {}
for nom, f in FICHIERS.items():
    try: d = prepare(f)
    except FileNotFoundError: print(nom, "absent"); continue
    saisons = sorted(d.saison.unique()); ev = [s for s in saisons[1:] if s != "2026-2027"]
    bt = d[d.saison.isin(ev) & d.reel.notna()]
    R = {"saisons_evaluees": ev, "n_previsions": int(len(d[d.reel.notna()]))}
    for ind in ["hospit", "passages"]:
        for h in (1, 2, 3):
            x = d[(d.indicateur == ind) & (d.horizon == h) & d.reel.notna()]
            R[f"gain_vs_naif_{ind}_h{h}"] = round(100 * (1 - (x.q50 - x.reel).abs().mean() / (x.dernier - x.reel).abs().mean()), 1)
    x = bt[bt.horizon == 2]; m = x[x.reel > 1.2 * x.dernier]
    R["sous_borne_brute"] = round(100 * (x.reel <= x.q90).mean(), 1); R["sous_borne_corrigee"] = round(100 * (x.reel <= x.q90c).mean(), 1)
    R["sous_borne_brute_montee"] = round(100 * (m.reel <= m.q90).mean(), 1); R["sous_borne_corrigee_montee"] = round(100 * (m.reel <= m.q90c).mean(), 1)
    c = cas(d[d.saison.isin(ev)])
    for n in ["pre_alerte", "naif_k1.5", "alerte", "naif_k1"]:
        r = resume(c, n); r = {k: (round(float(v), 1) if isinstance(v, (float, np.floating)) else v) for k, v in r.items()}
        r["ic95_pct14"] = ic(c, n, "pct14"); r["ic95_pct_fausses"] = ic(c, n, "pct_fausses"); R[n] = r
    RES[nom] = R
    print(nom, json.dumps({k: R[k] for k in ["saisons_evaluees", "gain_vs_naif_hospit_h2", "sous_borne_corrigee", "pre_alerte", "naif_k1.5", "alerte", "naif_k1"]}, default=str), flush=True)
json.dump(RES, open("resultats_multi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
