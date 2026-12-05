"""Preuve que le passage en SQL n'a rien change : compare les vues ClickHouse a la reference pandas."""
import time, pandas as pd, db, reference_pandas as ref

t = time.time(); s = db.lire_verdicts(); t_sql = time.time() - t
t = time.time(); p = ref.verdicts(); t_pd = time.time() - t
print(f"verdicts : SQL {len(s)} lignes en {t_sql:.2f} s | pandas {len(p)} lignes en {t_pd:.2f} s")
k = ["zone", "indicateur", "saison", "date_prevision"]
s["date_prevision"] = pd.to_datetime(s.date_prevision); p["date_prevision"] = pd.to_datetime(p.date_prevision)
m = s.merge(p, on=k, suffixes=("_sql", "_pd"), how="outer", indicator=True)
print("lignes seulement d'un cote :", m._merge.value_counts().to_dict())
m = m[m._merge == "both"]
for col in ["decision_modele", "decision_naive", "verdict_modele", "verdict_naif"]:
    diff = m[m[f"{col}_sql"] != m[f"{col}_pd"]]
    print(f"{col}: {len(diff)} differences")
    if len(diff):
        print(diff[k + [f"{col}_sql", f"{col}_pd", "seuil_sql", "max_3sem_sql", "max_3sem_pd"]].head(5).to_string())
h = s[s.indicateur == db.HOSP]
for sa, g in h.groupby("saison"):
    for qui in ["modele", "naif"]:
        c = g[f"verdict_{qui}"].value_counts()
        b, f, r = c.get("bonne_alerte", 0), c.get("fausse_alerte", 0), c.get("ratee", 0)
        print(sa, qui, f"confirmees={b} fausses={f} ({100*f/max(b+f,1):.0f}%) ratees={r}")
print("alertes actuelles :", db.compter_alertes())
print("bilan au 01/12/2025 :", db.mon_bilan("2025-12-01"))
