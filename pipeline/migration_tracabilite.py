"""Ajoute a vague.previsions la date de calcul et le modele (regle du hack : chaque prevision dit quand et avec quel modele)."""
import db
c = db.client()
c.command("ALTER TABLE vague.previsions ADD COLUMN IF NOT EXISTS cree_le Nullable(DateTime) COMMENT 'date du calcul ; NULL = calcule pendant le backtest de preparation (4-5 dec. 2026)'")
c.command("ALTER TABLE vague.previsions ADD COLUMN IF NOT EXISTS modele LowCardinality(String) DEFAULT 'Timestral-209M'")
c.command("ALTER TABLE vague.previsions ADD COLUMN IF NOT EXISTS mode_calcul LowCardinality(String) MATERIALIZED if(cree_le IS NULL, 'backtest', 'temps_reel')")
print(c.query_df("SELECT modele, count() n, min(date_prevision) debut, max(date_prevision) fin FROM vague.previsions FINAL GROUP BY modele"))
