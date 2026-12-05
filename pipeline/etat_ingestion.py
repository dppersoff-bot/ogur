"""Etat de l'ingestion faite par ClickHouse (vues materialisees rafraichissables)."""
import db
c = db.client()
cols = [r[0] for r in c.query("DESCRIBE system.view_refreshes").result_rows]
voulu = [x for x in ["view", "status", "last_success_time", "last_refresh_time", "next_refresh_time", "exception"] if x in cols]
print(c.query_df(f"SELECT {', '.join(voulu)} FROM system.view_refreshes WHERE database = 'vague'").to_string())
print(c.query_df("SELECT niveau, count() n, uniqExact(zone) zones, min(date) debut, max(date) fin "
                 "FROM vague.surveillance FINAL GROUP BY niveau").to_string())
