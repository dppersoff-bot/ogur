import requests, json
B = "https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets"
r = requests.get(B, params={"where": "search('grippe')", "limit": 50, "select": "dataset_id"}, timeout=60)
print(r.status_code, [d["dataset_id"] for d in r.json().get("results", [])])
for ds in ["grippe-passages-urgences-et-actes-sos-medecin_reg", "grippe-passages-urgences-et-actes-sos-medecin_fra"]:
    r = requests.get(f"{B}/{ds}/records", params={"limit": 2, "order_by": "1 desc"}, timeout=60)
    j = r.json()
    print("\n", ds, r.status_code, j.get("total_count"))
    print(json.dumps(j.get("results", [])[:2], ensure_ascii=False)[:1200])
