"""Verifie ce que Langfuse a recu aujourd'hui (API v2) : runs de l'orchestrateur, agents, couts, scores. Lecture seule."""
import os, sys, requests, pandas as pd
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
sys.stdout.reconfigure(encoding="utf-8")
H = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com").rstrip("/")
A = (os.environ["LANGFUSE_PUBLIC_KEY"], os.environ["LANGFUSE_SECRET_KEY"])


def get(p, **q):
    r = requests.get(f"{H}/api/public/{p}", auth=A, params=q, timeout=60)
    if r.status_code != 200:
        print(p, r.status_code, r.text[:300]); return {}
    return r.json()


proj = get("projects")["data"][0]; base = f"{H}/project/{proj['id']}"
print("projet :", proj["name"], "|", base)
rows, cur = [], None
for _ in range(20):
    q = dict(fields="core,basic,usage", fromStartTime="2026-12-05T00:00:00Z", limit=1000)
    if cur: q["cursor"] = cur
    j = get("v2/observations", **q); rows += j.get("data", [])
    cur = (j.get("meta") or {}).get("cursor") or (j.get("meta") or {}).get("nextCursor")
    if not cur: break
o = pd.DataFrame(rows)
print("observations aujourd'hui :", len(o), "| colonnes :", [c for c in o.columns][:25])
if o.empty: sys.exit()
racines = o[o.name.isin(["ogur_orchestrateur", "agent_pilotage_hivernal"])]
print("runs :", racines.name.value_counts().to_dict())
cc = "totalCost" if "totalCost" in o.columns else ("calculatedTotalCost" if "calculatedTotalCost" in o.columns else None)
for _, r in racines[racines.name == "ogur_orchestrateur"].iterrows():
    x = o[o.traceId == r.traceId]
    print(f"\nrun {r.traceId} | {len(x)} observations | agents : {x.name.value_counts().to_dict()}")
    if cc: print("   cout total :", round(x[cc].fillna(0).sum(), 4), "$ | modeles :", x.get("providedModelName", x.get("model", pd.Series())).value_counts().to_dict())
    print("   lien :", f"{base}/traces/{r.traceId}")
s = get("v2/scores", limit=100) or get("scores", limit=100)
d = s.get("data", [])
print("\nscores :", pd.Series([x["name"] for x in d]).value_counts().to_dict() if d else "aucun lu")
