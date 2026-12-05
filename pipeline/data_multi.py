"""Telecharge les donnees departementales + regionales de plusieurs pathologies (meme format que la grippe).
Sortie : data_<patho>_dep.parquet / data_<patho>_reg.parquet avec colonnes standardisees passages / hospit / sos."""
import sys, requests, pandas as pd
B = "https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets/{}/exports/json"
SETS = {"covid": ("covid-19-passages-aux-urgences-et-actes-sos-medecins-departement", "covid-19-passages-aux-urgences-et-actes-sos-medecins-region"),
        "bronchiolite": ("bronchiolite-passages-aux-urgences-et-actes-sos-medecins-departement", "bronchiolite-passages-aux-urgences-et-actes-sos-medecins-region"),
        "gastro": ("gastro-enterite-aigue-passages-aux-urgences-et-actes-sos-medecins-departement", "gastro-enterite-aigue-passages-aux-urgences-et-actes-sos-medecins-region"),
        "ira": ("infections-respiratoires-aigues-ira-passages-aux-urgences-et-actes-sos-medecins-departement", "infections-respiratoires-aigues-ira-passages-aux-urgences-et-actes-sos-medecins-region")}
HORS = ["Guadeloupe", "Martinique", "Guyane", "La Réunion", "Réunion", "Mayotte", "Corse", "Corse-du-Sud", "Haute-Corse"]
for patho in (sys.argv[1:] or SETS):
    for niv, did in zip(["dep", "reg"], SETS[patho]):
        d = pd.DataFrame(requests.get(B.format(did), timeout=300).json())
        if niv == "dep" and patho == list(SETS)[0]: print(d.columns.tolist())
        cols = {c: ("passages" if c.startswith("taux_passages") else "hospit" if c.startswith("taux_hospit") else "sos")
                for c in d.columns if c.startswith("taux_") and ("sau" in c or "sos" in c)}
        zc = "libgeo" if "libgeo" in d.columns else [c for c in d.columns if c.startswith("dep") or c.startswith("reg")][0]
        agec = [c for c in d.columns if "age" in c][0]
        out = pd.DataFrame({"zone": d[zc], "date": pd.to_datetime(d.date_complet), "age": d[agec].astype(str)})
        if niv == "dep": out["reglib"] = d["reglib"] if "reglib" in d.columns else d.get("libgeo_reg", "")
        for c, n in cols.items(): out[n] = pd.to_numeric(d[c], errors="coerce")
        out = out[~out.zone.isin(HORS)]
        print(patho, niv, out.shape, out.zone.nunique(), "zones", out.date.min().date(), "->", out.date.max().date(),
              "| ages:", sorted(out.age.unique())[:8], "| colonnes:", cols)
        out.to_parquet(f"data_{patho}_{niv}.parquet", index=False)
