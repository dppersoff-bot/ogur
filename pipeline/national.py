"""Conversion des parts en nombres de patients, calee sur le bilan officiel SPF 2025-26 (28 222 hospitalisations
apres passage aux urgences pour grippe) en supposant un nombre total d'hospitalisations apres urgences stable dans la saison."""
import requests, pandas as pd
u = "https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets/grippe-passages-aux-urgences-et-actes-sos-medecins-france/exports/json"
d = pd.DataFrame(requests.get(u, timeout=120).json())
d = d[d.sursaud_cl_age_gene.astype(str).str.contains("Tous")].copy()
d["date"] = pd.to_datetime(d.date_complet); d = d.sort_values("date").set_index("date")
s = d["taux_hospit_grippe_sau"].astype(float)["2025-11-01":"2026-03-31"] / 1e5
ep = s[s >= s.max() * 0.2]                                  # semaines epidemiques approx.
T = 28222 / ep.sum()
print(f"Semaines retenues: {len(ep)} | total hospitalisations apres urgences estime: {T:,.0f} / semaine")
print(f"Pic: {s.max():.2%} des hospitalisations, soit ~{s.max() * T:,.0f} hospitalisations grippe la semaine du {s.idxmax().date()}")
n = (s * T).round()
print(n[n > 300].to_string())
