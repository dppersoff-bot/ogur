import requests, pandas as pd

BASE = "https://hubeau.eaufrance.fr/api/v2/hydrometrie"

r = requests.get(f"{BASE}/referentiel/stations", params={"libelle_cours_eau": "La Seine", "size": 200, "format": "json"}, timeout=30)
st = pd.DataFrame(r.json()["data"])
print("Stations sur la Seine:", len(st))
paris = st[st["libelle_station"].str.contains("Paris|Austerlitz", case=False, na=False)]
print(paris[["code_station", "libelle_station", "en_service"]].to_string(index=False))
for name in ["Melun", "Montereau", "Corbeil", "Alfortville"]:
    m = st[st["libelle_station"].str.contains(name, case=False, na=False)]
    if len(m):
        print(m[["code_station", "libelle_station", "en_service"]].to_string(index=False))

code = "F700000103"
r = requests.get(f"{BASE}/observations_tr", params={"code_entite": code, "grandeur_hydro": "H", "size": 1000}, timeout=30)
obs = pd.DataFrame(r.json()["data"])
print("\nTemps reel", code, ":", len(obs), "points, de", obs["date_obs"].min(), "a", obs["date_obs"].max())
print("Derniere hauteur (mm):", obs.sort_values("date_obs").iloc[-1]["resultat_obs"])

r = requests.get(f"{BASE}/obs_elab", params={"code_entite": code, "grandeur_hydro_elab": "QmJ", "date_debut_obs_elab": "2015-01-01", "size": 20000}, timeout=60)
el = r.json()
print("\nHistorique debits journaliers depuis 2015:", el.get("count"), "points")
if el.get("data"):
    df = pd.DataFrame(el["data"])
    df["date"] = pd.to_datetime(df["date_obs_elab"])
    pk = df.loc[df["resultat_obs_elab"].idxmax()]
    print("Pic de debit:", pk["date_obs_elab"], round(pk["resultat_obs_elab"] / 1000), "m3/s")
    print(df[df["date"].between("2018-01-15", "2018-02-05")][["date_obs_elab", "resultat_obs_elab"]].tail(5).to_string(index=False))
