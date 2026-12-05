import requests, json
B = "https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets"
for q in ["covid", "bronchiolite"]:
    r = requests.get(B, params={"where": f'search("{q}")', "limit": 50}, timeout=60).json()
    for d in r.get("results", []):
        did = d["dataset_id"]
        if "urgences" in did or "sos" in did or "passages" in did:
            print(q, "|", did)
