"""Installe le projet dans ClickHouse Cloud :
1. schema + vues (schema.sql) ; la creation des vues d'ingestion fait importer l'open data par ClickHouse lui-meme ;
2. charge les previsions Timestral (seule donnee calculee hors ClickHouse) ;
3. migre les decisions prises hors ligne (decisions.csv), s'il y en a."""
import os, re, time, uuid, pandas as pd, db
os.chdir(db.ICI)
c = db.client()

script = re.sub(r"--[^\n]*", "", open("schema.sql", encoding="utf-8").read())
for stmt in script.split(";"):
    if stmt.strip():
        c.command(stmt)
print("schema ok")

# 1. ingestion faite par ClickHouse (vues materialisees rafraichissables) : on attend la fin du premier import
for v in ["ingestion_dep", "ingestion_reg"]:
    c.command(f"SYSTEM REFRESH VIEW vague.{v}")
for _ in range(60):
    st = c.query_df("SELECT view, status, last_success_time, exception FROM system.view_refreshes WHERE database = 'vague'")
    if st.status.isin(["Scheduled"]).all() and st.last_success_time.notna().all():
        break
    if (st.exception.astype(str).str.len() > 0).any() and st.status.isin(["Scheduled"]).all():
        raise RuntimeError("echec ingestion : " + st.exception.astype(str).str[:300].to_string())
    time.sleep(5)
print(st[["view", "status", "last_success_time"]].to_string())
print(c.query_df("SELECT niveau, count() n, uniqExact(zone) zones, min(date) debut, max(date) fin FROM vague.surveillance FINAL GROUP BY niveau").to_string())

# 2. previsions Timestral
c.command("TRUNCATE TABLE vague.previsions")
for n in ["reg", "dep"]:
    f = pd.read_parquet(f"forecasts_{n}.parquet")
    for i in range(0, len(f), 20000):
        c.insert_df("vague.previsions", f.iloc[i:i + 20000])
    print(n, len(f), "previsions")

# 3. decisions prises hors ligne
if os.path.exists("decisions.csv") and not c.query("SELECT count() FROM vague.decisions").result_rows[0][0]:
    d = pd.read_csv("decisions.csv")
    d["id"] = d.id.map(uuid.UUID); d["ts"] = pd.to_datetime(d.ts); d["date_prevision"] = pd.to_datetime(d.date_prevision).dt.date
    d["valide_par"] = d.valide_par.fillna("").astype(str); d["langfuse_trace_id"] = d.langfuse_trace_id.fillna("").astype(str)
    d["valide_le"] = None
    c.insert_df("vague.decisions", d[["id", "ts", "date_prevision", "zone", "niveau_reponse", "plan", "langfuse_trace_id",
                                      "statut", "valide_par", "valide_le"]])
    print(len(d), "decisions migrees")

print(db.compter_alertes())
print(db.tableau_semaine(5).to_string())
print(c.query_df("SELECT verdict, count() n FROM vague.bilan_agent GROUP BY verdict").to_string())
