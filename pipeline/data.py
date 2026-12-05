"""Telechargement des donnees de surveillance Sante publique France (Odisse, open data, sans cle).
Taux = nombre pour 100 000 passages (ou hospitalisations, ou actes SOS) avec diagnostic renseigne."""
import requests, pandas as pd

BASE = "https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets"
DS = {"reg": "grippe-passages-urgences-et-actes-sos-medecin_reg",
      "dep": "grippe-passages-aux-urgences-et-actes-sos-medecins-departement"}
HORS_METROPOLE = {"Guadeloupe", "Martinique", "Guyane", "Réunion", "La Réunion", "Mayotte", "Corse",
                  "Corse-du-Sud", "Haute-Corse"}
COLS = ["taux_passages_grippe_sau", "taux_hospit_grippe_sau", "taux_actes_grippe_sos"]


def charger(niveau: str) -> pd.DataFrame:
    raw = pd.DataFrame(requests.get(f"{BASE}/{DS[niveau]}/exports/json", timeout=300).json())
    raw["date"] = pd.to_datetime(raw["date_complet"])
    raw["zone"] = raw["reglib"] if niveau == "reg" else raw["libgeo"]
    raw = raw[~raw["zone"].isin(HORS_METROPOLE) & ~raw["reglib"].isin(HORS_METROPOLE)]
    raw["niveau"] = niveau
    keep = ["niveau", "zone", "reglib", "date", "semaine", "sursaud_cl_age_gene"] + COLS + (["dep"] if niveau == "dep" else [])
    return raw[keep].rename(columns={"sursaud_cl_age_gene": "age"})


if __name__ == "__main__":
    for n in ["reg", "dep"]:
        d = charger(n)
        d.to_parquet(f"data_{n}.parquet", index=False)
        print(n, d.shape, d.zone.nunique(), "zones", d.date.min().date(), "->", d.date.max().date())
