import requests, pandas as pd

print("=== Couleurs Tempo ===")
for url in ["https://www.api-couleur-tempo.fr/api/joursTempo?periode=2025-2026",
            "https://www.api-couleur-tempo.fr/api/jourTempo/tomorrow"]:
    try:
        r = requests.get(url, timeout=30, headers={"accept": "application/json"})
        j = r.json()
        print(url, r.status_code, (len(j) if isinstance(j, list) else j))
        if isinstance(j, list) and j:
            print("  exemple:", j[:2])
    except Exception as e:
        print(url, "ERREUR", e)

print("\n=== Consommation nationale RTE (ODRE, sans cle) ===")
url = "https://odre.opendatasoft.com/api/explore/v2.1/catalog/datasets/eco2mix-national-tr/records"
r = requests.get(url, params={"select": "date_heure,consommation", "order_by": "date_heure desc", "limit": 5}, timeout=30)
print("temps reel:", r.status_code, r.json().get("total_count"), r.json().get("results", [])[:2])
url2 = "https://odre.opendatasoft.com/api/explore/v2.1/catalog/datasets/eco2mix-national-cons-def/exports/csv"
r = requests.get(url2, params={"select": "date_heure,consommation", "where": "date_heure >= '2025-09-01'", "delimiter": ";"}, timeout=120)
print("historique consolide:", r.status_code, len(r.content) // 1024, "Ko")
open("rte_conso.csv", "wb").write(r.content)
df = pd.read_csv("rte_conso.csv", sep=";")
print(df.shape, df["date_heure"].min(), "->", df["date_heure"].max())
