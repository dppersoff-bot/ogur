-- ============ ClickHouse : schema du projet Vague ============
-- Toute la logique de decision est ici. Python ne fait que prevoir (Timestral) et rediger (Mistral).
CREATE DATABASE IF NOT EXISTS vague;

-- 1. Surveillance Sante publique France (taux pour 100 000)
CREATE TABLE IF NOT EXISTS vague.surveillance (
    niveau LowCardinality(String), zone String, reglib String, date Date, semaine String,
    age LowCardinality(String),
    taux_passages_grippe_sau Nullable(Float64), taux_hospit_grippe_sau Nullable(Float64),
    taux_actes_grippe_sos Nullable(Float64)
) ENGINE = ReplacingMergeTree ORDER BY (niveau, zone, age, date);

-- 1bis. Ingestion : ClickHouse lit lui-meme l'open data Odisse (export Parquet) et se met a jour chaque semaine.
--       Creer la vue declenche un premier import immediat. APPEND + ReplacingMergeTree = pas de doublons.
CREATE MATERIALIZED VIEW IF NOT EXISTS vague.ingestion_dep
REFRESH EVERY 1 WEEK APPEND TO vague.surveillance AS
SELECT 'dep' AS niveau, libgeo AS zone, reglib, toDate(date_complet) AS date, semaine, sursaud_cl_age_gene AS age,
       toNullable(toFloat64(taux_passages_grippe_sau)) AS taux_passages_grippe_sau,
       toNullable(toFloat64(taux_hospit_grippe_sau)) AS taux_hospit_grippe_sau,
       toNullable(toFloat64(taux_actes_grippe_sos)) AS taux_actes_grippe_sos
FROM url('https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets/grippe-passages-aux-urgences-et-actes-sos-medecins-departement/exports/parquet', Parquet)
WHERE libgeo NOT IN ('Guadeloupe', 'Martinique', 'Guyane', 'Réunion', 'La Réunion', 'Mayotte', 'Corse', 'Corse-du-Sud', 'Haute-Corse')
  AND reglib NOT IN ('Guadeloupe', 'Martinique', 'Guyane', 'Réunion', 'La Réunion', 'Mayotte', 'Corse');

CREATE MATERIALIZED VIEW IF NOT EXISTS vague.ingestion_reg
REFRESH EVERY 1 WEEK APPEND TO vague.surveillance AS
SELECT 'reg' AS niveau, reglib AS zone, reglib, toDate(date_complet) AS date, semaine, sursaud_cl_age_gene AS age,
       toNullable(toFloat64(taux_passages_grippe_sau)) AS taux_passages_grippe_sau,
       toNullable(toFloat64(taux_hospit_grippe_sau)) AS taux_hospit_grippe_sau,
       toNullable(toFloat64(taux_actes_grippe_sos)) AS taux_actes_grippe_sos
FROM url('https://odisse.santepubliquefrance.fr/api/explore/v2.1/catalog/datasets/grippe-passages-urgences-et-actes-sos-medecin_reg/exports/parquet', Parquet)
WHERE reglib NOT IN ('Guadeloupe', 'Martinique', 'Guyane', 'Réunion', 'La Réunion', 'Mayotte', 'Corse')
SETTINGS use_structure_from_insertion_table_in_table_functions = 0;

-- 2. Toutes les previsions jamais faites (backtest + temps reel), quantiles 1..99
CREATE TABLE IF NOT EXISTS vague.previsions (
    niveau LowCardinality(String), zone String, indicateur LowCardinality(String), saison String,
    date_prevision Date, date_cible Date, horizon UInt8, dernier Float64, reel Nullable(Float64),
    q01 Float64, q05 Float64, q10 Float64, q15 Float64, q20 Float64, q25 Float64, q30 Float64, q35 Float64, q40 Float64,
    q45 Float64, q50 Float64, q55 Float64, q60 Float64, q65 Float64, q70 Float64, q75 Float64, q80 Float64,
    q85 Float64, q90 Float64, q95 Float64, q99 Float64
) ENGINE = ReplacingMergeTree ORDER BY (niveau, indicateur, zone, date_prevision, horizon);

-- 3. Decisions de l'agent et validation humaine
CREATE TABLE IF NOT EXISTS vague.decisions (
    id UUID DEFAULT generateUUIDv4(), ts DateTime DEFAULT now(), date_prevision Date,
    zone String, niveau_reponse LowCardinality(String), plan String, langfuse_trace_id String,
    statut LowCardinality(String), valide_par String DEFAULT '', valide_le Nullable(DateTime)
) ENGINE = MergeTree ORDER BY (date_prevision, zone, ts);

-- 3bis. Retours humains (ajout seul) : chaque validation ou refus, avec son motif ; relus par l'orchestrateur avant de decider
CREATE TABLE IF NOT EXISTS vague.retours (
    ts DateTime DEFAULT now(), decision_id String, zone String, niveau_reponse LowCardinality(String),
    decision LowCardinality(String), motif String, valide_par String, langfuse_trace_id String
) ENGINE = MergeTree ORDER BY (zone, ts);

-- ============ Vues de decision (toute la logique est en SQL) ============

-- A. Auto-calibration : facteur d'elargissement de la fourchette, appris sur les saisons PASSEES uniquement
CREATE OR REPLACE VIEW vague.calibration AS
SELECT s.saison, p.niveau, p.indicateur, p.horizon,
       quantileExactInclusive(0.9)((p.reel - p.q50) / greatest(p.q90 - p.q50, 1e-6)) AS facteur_haut
FROM (SELECT DISTINCT saison FROM vague.previsions) AS s
CROSS JOIN (SELECT * FROM vague.previsions FINAL) AS p
WHERE p.saison < s.saison AND p.reel IS NOT NULL
GROUP BY s.saison, p.niveau, p.indicateur, p.horizon;

-- B. Previsions corrigees + seuil d'alerte (50% du pic de la saison precedente, connu a l'avance)
CREATE OR REPLACE VIEW vague.previsions_corrigees AS
WITH pics AS (
    SELECT niveau, zone, indicateur, saison, max(reel) AS pic FROM vague.previsions FINAL WHERE horizon = 1 GROUP BY ALL
)
SELECT p.niveau AS niveau, p.zone AS zone, p.indicateur AS indicateur, p.saison AS saison,
       p.date_prevision AS date_prevision, p.date_cible AS date_cible, p.horizon AS horizon,
       p.dernier AS dernier, p.reel AS reel,
       p.q01 AS q01, p.q05 AS q05, p.q10 AS q10, p.q15 AS q15, p.q20 AS q20, p.q25 AS q25, p.q30 AS q30, p.q35 AS q35,
       p.q40 AS q40, p.q45 AS q45, p.q50 AS q50, p.q55 AS q55, p.q60 AS q60, p.q65 AS q65, p.q70 AS q70, p.q75 AS q75,
       p.q80 AS q80, p.q85 AS q85, p.q90 AS q90, p.q95 AS q95, p.q99 AS q99,
       ifNull(c.facteur_haut, 1) AS facteur,
       p.q50 + ifNull(c.facteur_haut, 1) * (p.q90 - p.q50) AS q90_corrige,
       pp.pic AS pic_saison_precedente,
       0.5 * pp.pic AS seuil_alerte,
       (p.q50 + ifNull(c.facteur_haut, 1) * (p.q90 - p.q50)) >= 0.5 * pp.pic AS alerte,
       -- alerte graduee (choisie par backtest) : a horizon 3, q60 >= seuil -> alerte ; q80 >= seuil -> pre-alerte
       multiIf(p.q60 >= 0.5 * pp.pic, 'alerte', p.q80 >= 0.5 * pp.pic, 'pre_alerte', 'aucune') AS niveau_alerte,
       round(100 * p.q50 / pp.pic) AS jauge_centrale_pct,
       round(100 * (p.q50 + ifNull(c.facteur_haut, 1) * (p.q90 - p.q50)) / pp.pic) AS jauge_haute_pct
FROM (SELECT * FROM vague.previsions FINAL) AS p
LEFT JOIN vague.calibration AS c
     ON c.saison = p.saison AND c.niveau = p.niveau AND c.indicateur = p.indicateur AND c.horizon = p.horizon
LEFT JOIN pics AS pp ON pp.niveau = p.niveau AND pp.zone = p.zone AND pp.indicateur = p.indicateur
     AND pp.saison = concat(toString(toUInt16(substring(p.saison, 1, 4)) - 1), '-', substring(p.saison, 1, 4));

-- C. Tableau d'une semaine (vue parametree) : jauge a 2 semaines + niveau d'alerte a 3 semaines par departement
--    usage : SELECT * FROM vague.tableau(d = '2025-11-24')
CREATE OR REPLACE VIEW vague.tableau AS
WITH h3 AS (
    SELECT zone, niveau_alerte FROM vague.previsions_corrigees
    WHERE niveau = 'dep' AND indicateur = 'taux_hospit_grippe_sau' AND horizon = 3 AND date_prevision = {d:Date}
)
SELECT p.zone AS zone, p.date_prevision AS date_prevision, p.date_cible AS date_cible, p.dernier AS dernier, p.q50 AS q50,
       p.q90_corrige AS q90_corrige, p.pic_saison_precedente AS pic_saison_precedente,
       p.jauge_centrale_pct AS jauge_centrale_pct, p.jauge_haute_pct AS jauge_haute_pct, h3.niveau_alerte AS niveau_alerte_3sem
FROM vague.previsions_corrigees AS p LEFT JOIN h3 ON h3.zone = p.zone
WHERE p.niveau = 'dep' AND p.indicateur = 'taux_hospit_grippe_sau' AND p.horizon = 2 AND p.date_prevision = {d:Date}
ORDER BY multiIf(niveau_alerte_3sem = 'alerte', 0, niveau_alerte_3sem = 'pre_alerte', 1, 2), p.jauge_haute_pct DESC;

-- D. Auto-evaluation continue : fiabilite de la fourchette par saison
CREATE OR REPLACE VIEW vague.fiabilite AS
SELECT niveau, indicateur, saison, horizon, count() AS n,
       round(100 * avg(reel BETWEEN q10 AND q90), 1) AS couverture_brute_pct,
       round(100 * avg(reel <= q90_corrige), 1) AS sous_q90_corrige_pct,
       round(100 * (1 - avg(abs(q50 - reel)) / avg(abs(dernier - reel))), 1) AS gain_vs_naif_pct
FROM vague.previsions_corrigees WHERE reel IS NOT NULL
GROUP BY ALL ORDER BY niveau, indicateur, saison, horizon;

-- E. Verdicts : chaque lundi, la decision du systeme (et de la regle naive) est jugee 3 semaines plus tard.
--    Une decision prise sous le seuil est bonne si le seuil est franchi dans les 3 semaines suivantes, fausse sinon.
--    bonne_alerte / fausse_alerte / ratee / calme_correct ; en_vague = seuil deja franchi ; en_attente = futur inconnu
CREATE OR REPLACE VIEW vague.verdicts AS
WITH base AS (
    SELECT h1.saison AS saison, h1.date_prevision AS date_prevision, h1.zone AS zone, h1.indicateur AS indicateur,
           h1.dernier AS dernier, h1.seuil_alerte AS seuil, h3.q60 AS q60_h3, h3.q80 AS q80_h3
    FROM vague.previsions_corrigees AS h1
    LEFT JOIN (SELECT zone, indicateur, saison, date_prevision, q60, q80 FROM vague.previsions_corrigees
               WHERE niveau = 'dep' AND horizon = 3) AS h3
         ON h3.zone = h1.zone AND h3.indicateur = h1.indicateur AND h3.saison = h1.saison AND h3.date_prevision = h1.date_prevision
    WHERE h1.niveau = 'dep' AND h1.horizon = 1 AND h1.saison >= '2023-2024' AND h1.seuil_alerte > 0
), fen AS (
    SELECT *,
           max(toNullable(dernier)) OVER (PARTITION BY zone, indicateur, saison ORDER BY date_prevision
                                         ROWS BETWEEN 1 FOLLOWING AND 3 FOLLOWING) AS max_3sem,
           lagInFrame(toNullable(dernier)) OVER (PARTITION BY zone, indicateur, saison ORDER BY date_prevision
                                                 ROWS BETWEEN 1 PRECEDING AND CURRENT ROW) AS precedent
    FROM base
), dec AS (
    SELECT *,
           multiIf(q60_h3 >= seuil, 'alerte', q80_h3 >= seuil, 'pre_alerte', 'aucune') AS decision_modele,
           -- regle naive : prolonger la tendance de la semaine (croissance plafonnee a x3), puissance 1.5
           if(precedent IS NOT NULL AND dernier * pow(least(dernier / greatest(precedent, 1e-6), 3), 1.5) >= seuil,
              'alerte', 'aucune') AS decision_naive
    FROM fen
)
SELECT saison, date_prevision, date_prevision + 21 AS date_verdict, zone, indicateur, dernier, seuil, q60_h3, q80_h3, max_3sem,
       decision_modele, decision_naive,
       multiIf(dernier >= seuil, 'en_vague', max_3sem IS NULL, 'en_attente',
               decision_modele != 'aucune' AND max_3sem >= seuil, 'bonne_alerte', decision_modele != 'aucune', 'fausse_alerte',
               max_3sem >= seuil, 'ratee', 'calme_correct') AS verdict_modele,
       multiIf(dernier >= seuil, 'en_vague', max_3sem IS NULL, 'en_attente',
               decision_naive != 'aucune' AND max_3sem >= seuil, 'bonne_alerte', decision_naive != 'aucune', 'fausse_alerte',
               max_3sem >= seuil, 'ratee', 'calme_correct') AS verdict_naif
FROM dec;

-- F. Bilan connu a une date (vue parametree) : ce que l'agent sait de ses propres decisions passees
--    usage : SELECT * FROM vague.mon_bilan(d = '2025-12-01')
CREATE OR REPLACE VIEW vague.mon_bilan AS
SELECT saison, count() AS decisions_jugees,
       countIf(verdict_modele = 'bonne_alerte') AS systeme_confirmees, countIf(verdict_modele = 'fausse_alerte') AS systeme_fausses,
       countIf(verdict_modele = 'ratee') AS systeme_ratees,
       countIf(verdict_naif = 'bonne_alerte') AS naif_confirmees, countIf(verdict_naif = 'fausse_alerte') AS naif_fausses,
       countIf(verdict_naif = 'ratee') AS naif_ratees,
       arraySort(groupUniqArrayIf(zone, verdict_modele = 'fausse_alerte' AND date_verdict > {d:Date} - 21)) AS fausses_alertes_recentes,
       arraySort(groupUniqArrayIf(zone, verdict_modele = 'ratee' AND date_verdict > {d:Date} - 21)) AS vagues_ratees_recentes
FROM vague.verdicts
WHERE indicateur = 'taux_hospit_grippe_sau' AND date_verdict <= {d:Date}
  AND saison = (SELECT any(saison) FROM vague.previsions WHERE date_prevision = {d:Date})
GROUP BY saison;

-- G. Bilan de l'agent : chaque plan propose par l'agent, juge quand la realite arrive
CREATE OR REPLACE VIEW vague.bilan_agent AS
SELECT d.id AS id, d.date_prevision AS date_prevision, d.zone AS zone, d.niveau_reponse AS niveau_reponse,
       d.statut AS statut, d.langfuse_trace_id AS langfuse_trace_id,
       v.date_verdict AS date_verdict, v.dernier AS dernier, v.seuil AS seuil, v.max_3sem AS max_3sem,
       multiIf(v.max_3sem IS NULL, 'en_attente', v.dernier >= v.seuil, 'deja_en_vague',
               v.max_3sem >= v.seuil, 'confirmee', 'fausse_alerte') AS verdict
FROM vague.decisions AS d
LEFT JOIN (SELECT * FROM vague.verdicts WHERE indicateur = 'taux_hospit_grippe_sau') AS v
     ON v.zone = d.zone AND v.date_prevision = d.date_prevision;
