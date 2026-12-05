"""Charge dans ClickHouse les backtests regionaux des autres epidemies (memes regles, aucun reglage) et cree la vue
vague.verdicts_epidemies (meme logique que vague.verdicts, niveau regional, toutes epidemies). Les vues grippe ne changent pas."""
import sys, pandas as pd, db
sys.stdout.reconfigure(encoding="utf-8")
c = db.client()
F = {"covid": "forecasts_covid_reg4.parquet", "bronchiolite": "forecasts_bronchiolite_reg_reg.parquet",
     "gastro": "forecasts_gastro_reg_reg.parquet", "ira": "forecasts_ira_reg_reg.parquet"}
cols = [r[0] for r in c.query("DESCRIBE TABLE vague.previsions").result_rows if r[0] != "mode_calcul"]
for p, f in F.items():
    d = pd.read_parquet(f)
    d["indicateur"] = d.indicateur.map({"passages": f"taux_passages_{p}_sau", "hospit": f"taux_hospit_{p}_sau"})
    d["niveau"] = "reg"; d["cree_le"] = None; d["modele"] = "Timestral-209M"
    for col in ["date_prevision", "date_cible"]:
        d[col] = pd.to_datetime(d[col]).dt.date
    d = d[[x for x in cols if x in d.columns]]
    for i in range(0, len(d), 20000):
        c.insert_df("vague.previsions", d.iloc[i:i + 20000])
    print(p, len(d), "previsions chargees", flush=True)

c.command("""
CREATE OR REPLACE VIEW vague.verdicts_epidemies AS
WITH base AS (
    SELECT h1.saison AS saison, h1.date_prevision AS date_prevision, h1.zone AS zone, h1.indicateur AS indicateur,
           h1.dernier AS dernier, h1.seuil_alerte AS seuil, h3.q60 AS q60_h3, h3.q80 AS q80_h3
    FROM vague.previsions_corrigees AS h1
    LEFT JOIN (SELECT zone, indicateur, saison, date_prevision, q60, q80 FROM vague.previsions_corrigees
               WHERE niveau = 'reg' AND horizon = 3) AS h3
         ON h3.zone = h1.zone AND h3.indicateur = h1.indicateur AND h3.saison = h1.saison AND h3.date_prevision = h1.date_prevision
    WHERE h1.niveau = 'reg' AND h1.horizon = 1 AND h1.saison >= '2023-2024' AND h1.seuil_alerte > 0
), fen AS (
    SELECT *,
           max(toNullable(dernier)) OVER (PARTITION BY zone, indicateur, saison ORDER BY date_prevision ROWS BETWEEN 1 FOLLOWING AND 3 FOLLOWING) AS max_3sem,
           lagInFrame(toNullable(dernier)) OVER (PARTITION BY zone, indicateur, saison ORDER BY date_prevision ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS precedent
    FROM base
), dec AS (
    SELECT *, multiIf(q60_h3 >= seuil, 'alerte', q80_h3 >= seuil, 'pre_alerte', 'aucune') AS decision_modele,
           if(precedent IS NOT NULL AND dernier * pow(least(dernier / greatest(precedent, 1e-6), 3), 1.5) >= seuil, 'alerte', 'aucune') AS decision_naive
    FROM fen
)
SELECT extract(indicateur, 'taux_(?:hospit|passages)_(.+)_sau') AS epidemie, saison, date_prevision, zone, indicateur, dernier, seuil,
       max_3sem, decision_modele, decision_naive,
       multiIf(dernier >= seuil, 'en_vague', max_3sem IS NULL, 'en_attente', decision_modele != 'aucune' AND max_3sem >= seuil, 'bonne_alerte',
               decision_modele != 'aucune', 'fausse_alerte', max_3sem >= seuil, 'ratee', 'calme_correct') AS verdict_modele,
       multiIf(dernier >= seuil, 'en_vague', max_3sem IS NULL, 'en_attente', decision_naive != 'aucune' AND max_3sem >= seuil, 'bonne_alerte',
               decision_naive != 'aucune', 'fausse_alerte', max_3sem >= seuil, 'ratee', 'calme_correct') AS verdict_naif
FROM dec""")
print(c.query_df("""
SELECT epidemie, count() AS decisions,
       countIf(verdict_modele = 'bonne_alerte') AS sys_confirmees, round(100 * countIf(verdict_modele = 'fausse_alerte') / greatest(countIf(verdict_modele IN ('bonne_alerte','fausse_alerte')), 1)) AS sys_fausses_pct,
       countIf(verdict_modele = 'ratee') AS sys_ratees,
       countIf(verdict_naif = 'bonne_alerte') AS naif_confirmees, round(100 * countIf(verdict_naif = 'fausse_alerte') / greatest(countIf(verdict_naif IN ('bonne_alerte','fausse_alerte')), 1)) AS naif_fausses_pct,
       countIf(verdict_naif = 'ratee') AS naif_ratees
FROM vague.verdicts_epidemies WHERE indicateur LIKE 'taux_hospit_%' GROUP BY epidemie ORDER BY epidemie""").to_string())
print(c.query_df("SELECT niveau, count() series_x_semaines, uniqExact(indicateur) indicateurs, uniqExact(zone) zones FROM vague.previsions FINAL GROUP BY niveau").to_string())
