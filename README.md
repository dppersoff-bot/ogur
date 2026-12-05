<p align="center">
  <img src="logo.png" width="200" alt="OGUR" />
</p>

<h1 align="center">OGUR</h1>
<p align="center"><strong>Anticiper la tension hospitalière liée aux épidémies, département par département.</strong></p>
<p align="center">Hackathon <em>Ahead of Time</em> — Mistral × ClickHouse · Paris, 5 décembre 2026</p>

---

## Le problème

Les hôpitaux subissent chaque hiver des vagues épidémiques (grippe, bronchiolite, covid, gastro, IRA) qu'ils ne voient arriver qu'au moment où elles arrivent. OGUR prédit l'intensité attendue **à 1, 2 et 3 semaines** pour chaque département, déclenche des alertes graduées et fait rédiger les plans d'action par un agent IA qui **rend des comptes** : chaque décision est jugée par la réalité trois semaines plus tard, et l'agent lit son propre bilan avant de décider.

---

## Architecture

```
Open data Santé publique France (Parquet, Odissé)
        │
        ▼
  ┌─────────────┐
  │  ClickHouse │  ingestion auto (vues matérialisées)
  │             │  toute la logique de décision en SQL
  └──────┬──────┘
         │
         ▼
  ┌─────────────────────────────────────────────────────────────┐
  │                    orchestrateur.py                         │
  │               Mistral Large 4 (chef d'orchestre)            │
  │                                                             │
  │  ┌─────────────────┐   ┌────────────────┐                  │
  │  │ agent_prevision │   │  agent_donnees │                  │
  │  │ Timestral 209M  │   │  Mistral Small │                  │
  │  │ → ClickHouse    │   │  SQL read-only │                  │
  │  └─────────────────┘   └────────────────┘                  │
  │  ┌─────────────────┐   ┌────────────────┐                  │
  │  │ agent_critique  │   │ agent_redacteur│                  │
  │  │ Mistral Small   │   │ Mistral Small  │                  │
  │  │ peut BLOQUER    │   │ rédige le plan │                  │
  │  └─────────────────┘   └────────────────┘                  │
  └─────────────────────────────────────────────────────────────┘
         │
         ▼
  ┌──────────────┐    ┌─────────────────────────────┐
  │   Streamlit  │    │  Langfuse                   │
  │   (démo)     │    │  traces · scores · coûts    │
  └──────────────┘    └─────────────────────────────┘
```

**Règle d'or :** toute la logique de décision vit dans `pipeline/schema.sql`. Python ne fait que prévoir (Timestral), orchestrer (agents Mistral) et afficher (Streamlit).

---

## Résultats

### Échelle nationale — hospitalisations grippe par semaine

<p align="center">
  <img src="pipeline/rapport/f1_echelle.png" width="720" alt="Échelle nationale hospitalisations grippe" />
</p>

Estimation à ~1 300 hospitalisations/semaine au pic de la saison 2025-26 (calage sur le bilan SPF). La saison en cours (orange) dépasse déjà le niveau de l'hiver 2023-24 à même date.

---

### Backtest sur 4 départements — saison 2025-26

<p align="center">
  <img src="pipeline/rapport/f2_backtest_departements.png" width="740" alt="Backtest 4 départements" />
</p>

Le modèle détecte la montée **14 à 21 jours avant** le franchissement du seuil (pré-alerte orange, alerte rouge). La fourchette bleue contient l'observé dans la quasi-totalité des semaines.

---

### Compromis anticipation / fausses alertes (2023-2026)

<p align="center">
  <img src="pipeline/rapport/f3_compromis_alerte.png" width="620" alt="Compromis anticipation fausses alertes" />
</p>

À taux de détection identique (72 %), le modèle génère **45 % de fausses alertes en moins** que la règle naïve.

---

### Performances par saison

<p align="center">
  <img src="pipeline/rapport/f4_par_saison.png" width="720" alt="Performances par saison" />
</p>

| Saison   | Vagues vues ≥ 14 j — modèle | Naïf | Fausses alertes — modèle | Naïf   |
|----------|-----------------------------|------|--------------------------|--------|
| 2023–24  | 53 %                        | 80 % | 32,7 %                   | 50,8 % |
| 2024–25  | 72 %                        | 65 % | 3,8 %                    | 24,7 % |
| 2025–26  | 89 %                        | 72 % | 21,7 %                   | 30,9 % |

---

### Précision des prévisions vs. modèle naïf

<p align="center">
  <img src="pipeline/rapport/f5_precision.png" width="720" alt="Précision des prévisions" />
</p>

| Horizon | Gain dép. (hospit.) | Gain rég. (hospit.) |
|---------|--------------------:|--------------------:|
| H+1     | +21,6 %             | +36,9 %             |
| H+2     | +28,0 %             | +35,6 %             |
| H+3     | +31,3 %             | +35,0 %             |

---

### Fiabilité de la borne haute

<p align="center">
  <img src="pipeline/rapport/f6_calibration.png" width="620" alt="Fiabilité de la borne haute" />
</p>

La borne haute **corrigée** contient 93,3 % des réels (départements, toutes semaines) et 83,1 % en phase de montée de vague — au-dessus de la cible à 90 %.

---

### Situation au 23 novembre 2026

<p align="center">
  <img src="pipeline/rapport/f7_situation_actuelle.png" width="660" alt="Situation actuelle par département" />
</p>

- **19 départements en alerte** — dont Paris, Nord, Moselle, Yvelines, Seine-et-Marne
- **26 départements en pré-alerte**
- Jauges les plus hautes : Seine-et-Marne (119 %), Meuse (106 %), Oise (106 %)

---

### Multi-épidémies — alertes et précision (grippe, IRA, bronchiolite, covid, gastro)

<p align="center">
  <img src="pipeline/rapport/f8_alertes_epidemies.png" width="940" alt="Alertes multi-épidémies" />
</p>

<p align="center">
  <img src="pipeline/rapport/f9_precision_epidemies.png" width="640" alt="Précision multi-épidémies" />
</p>

Le gain le plus fort est sur la grippe (+28 % à H+2). IRA et bronchiolite atteignent respectivement +12 % et +18 %. Le modèle est compétitif sur toutes les épidémies testées.

---

### Covid — Île-de-France (été 2023 → été 2026)

<p align="center">
  <img src="pipeline/rapport/f10_covid_idf.png" width="840" alt="Covid Île-de-France" />
</p>

---

### Décisions de l'agent — hospitalisations, par département

| Saison   | Confirmées | Fausses (%) | Ratées | Naïf : fausses (%) |
|----------|------------|-------------|--------|---------------------|
| 2023–24  | 143        | 53 (27 %)   | 184    | 117 (51 %)          |
| 2024–25  | 195        | 11 (5 %)    | 127    | 64 (33 %)           |
| 2025–26  | 233        | 69 (23 %)   | 74     | 93 (40 %)           |

**Rejeu de l'agent (17/11, 24/11, 01/12/2025) : 11 plans confirmés sur 14 jugés. Coût par run : ~0,26 $ · ~3 min.**

---

## Démarrer

```bash
# 1. Environnement
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS
pip install -r requirements.txt

# 2. Configuration
cp .env.example .env
# Remplir MISTRAL_API_KEY, CLICKHOUSE_PASSWORD, LANGFUSE_*
# (demander l'accès ClickHouse et Langfuse à Dorian)

# 3. Lancer la démo
streamlit run pipeline/app.py
```

> Le service ClickHouse est déjà chargé. Ne relancer `load_clickhouse.py` que pour réinstaller depuis zéro (~3 min).

### Commandes avancées

```bash
# Recalculer les prévisions depuis ClickHouse (dép : 36 s, rég : 4 s)
python pipeline/prevoir_clickhouse.py

# Lancer l'orchestrateur multi-agents sur la date courante
python pipeline/orchestrateur.py

# Rejouer l'agent sur des dates passées → Langfuse (coûte des appels Mistral)
python pipeline/rejeu_agent.py 2025-11-17 2025-11-24 2025-12-01

# Vérifier que le SQL donne les mêmes chiffres que pandas
python pipeline/verifier_sql.py

# Régénérer toutes les figures
cd pipeline && python figures.py && python figures_multi.py
```

---

## Structure

```
pipeline/
├── schema.sql              tables, ingestion auto et vues de décision (ClickHouse)
├── db.py                   accès ClickHouse (lecture seule depuis Python)
├── orchestrateur.py        multi-agents : Large 4 orchestre 4 sous-agents Mistral
├── agent.py                agent solo (Mistral Large 4 + outils SQL)
├── prevoir_clickhouse.py   Timestral lit ClickHouse, réécrit les quantiles
├── forecast.py             appel Timestral bas niveau
├── app.py                  interface de démo (Streamlit)
├── figures.py              génère f1–f7 dans rapport/ (grippe)
├── figures_multi.py        génère f8–f10 dans rapport/ (multi-épidémies)
├── metrics.py / metrics_alerte.py   calcul des indicateurs de performance
├── run_backtest.py         backtest complet sur les saisons passées
├── rejeu_agent.py          rejoue l'agent sur des dates passées → Langfuse
├── verifier_sql.py         SQL == pandas ?
├── chiffres_cles.json      résultats de référence (ne pas modifier à la main)
├── resultats_multi.json    backtest multi-épidémies
├── resultats_sentinelles.json  backtest Sentinelles (1987–2026)
└── rapport/
    ├── f1_echelle.png      échelle nationale
    ├── f2_backtest_departements.png
    ├── f3_compromis_alerte.png
    ├── f4_par_saison.png
    ├── f5_precision.png
    ├── f6_calibration.png
    ├── f7_situation_actuelle.png
    ├── f8_alertes_epidemies.png
    ├── f9_precision_epidemies.png
    └── f10_covid_idf.png
```

---

## Règles métier

- **Seuil d'alerte** : 50 % du pic de la saison précédente (même département, même indicateur).
- **Pré-alerte** à H+3 : quantile 80 ≥ seuil.
- **Alerte** à H+3 : quantile 60 ≥ seuil.
- **Borne haute corrigée** : q50 + facteur × (q90 − q50), facteur appris sur les saisons passées uniquement.
- **Référence naïve** : prolonger la tendance hebdomadaire (croissance plafonnée à ×3), puissance 1,5.
- **Verdict** : bonne alerte si le seuil est franchi dans les 3 semaines suivant la décision ; fausse sinon.

---

## Stack technique

| Composant           | Rôle                                                        |
|---------------------|-------------------------------------------------------------|
| ClickHouse Cloud    | Stockage, ingestion open data, SQL décisionnel              |
| Timestral 209M      | Prévisions quantiles à H+1, H+2, H+3 (Mistral)             |
| Mistral Large 4     | Orchestrateur et agent principal                            |
| Mistral Small       | Sous-agents données, critique et rédaction                  |
| Langfuse            | Traçabilité, scores et suivi des coûts par run              |
| Streamlit           | Interface de démo                                           |
| Python 3.12         | Orchestration, évaluation, figures                          |

---

## Conventions

- Toute la logique de décision vit dans `pipeline/schema.sql`. Ne jamais la recoder en pandas.
- Après toute modification du SQL : `python pipeline/verifier_sql.py` (doit afficher 0 différence).
- Pas de clé ni de mot de passe dans le code (`.env` est ignoré par git).
- Une branche par personne et par sujet ; pas de push direct sur `main`.
