# OGUR

**Anticiper la tension hospitalière liée aux épidémies, département par département.**

Hackathon [Ahead of Time](https://www.mistral.ai/) — Mistral × ClickHouse, Paris, 5 décembre 2026.

---

## Le problème

Les hôpitaux subissent chaque hiver des vagues épidémiques (grippe, bronchiolite, covid, gastro) qu'ils ne voient arriver qu'au moment où elles arrivent. OGUR prédit l'intensité attendue **à 1, 2 et 3 semaines** pour chaque département, déclenche des alertes graduées et fait rédiger les plans d'action par un agent IA qui **rend des comptes** : chaque décision est jugée par la réalité trois semaines plus tard.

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
  ┌──────────────┐
  │ Timestral    │  prévisions quantiles à H+1, H+2, H+3
  │ 209M (Mistral│  par département et par indicateur
  └──────┬───────┘
         │
         ▼
  ┌─────────────────┐
  │ Mistral Large 4 │  agent avec outils SQL
  │  (agent)        │  lit son propre bilan, choisit le niveau
  │                 │  d'alerte, rédige le plan d'action
  └──────┬──────────┘
         │
         ▼
  ┌──────────────┐    ┌─────────────────┐
  │   Streamlit  │    │    Langfuse      │
  │   (démo)     │    │  traces + scores │
  └──────────────┘    └─────────────────┘
```

---

## Résultats

### Prévisions — grippe, hospitalisations, par département (backtest 2022–2026)

| Horizon | Gain vs. modèle naïf |
|---------|----------------------|
| H+1     | +21,6 %              |
| H+2     | +28,0 %              |
| H+3     | +31,3 %              |

La borne haute corrigée contient **93,3 % des réels** (toutes semaines), **83,1 %** en phase de montée.

### Alertes graduées — grippe, hospitalisations, par département (2023–2026)

|                             | Modèle (pré-alerte) | Naïf (pré-alerte) | Modèle (alerte) | Naïf (alerte) |
|-----------------------------|--------------------:|------------------:|----------------:|--------------:|
| Vagues détectées à 14 jours | **72 %**            | 72 %              | 36 %            | 45 %          |
| Avance moyenne              | 16,4 j              | 19,9 j            | 8,2 j           | 12,6 j        |
| Fausses alertes             | **20 %**            | 36 %              | **5 %**         | 30 %          |

> Le modèle maintient le même taux de détection que le naïf tout en divisant les fausses alertes par **1,8×** en pré-alerte, et par **6×** en alerte.

### Décisions de l'agent — hospitalisations, par département

| Saison   | Confirmées | Fausses (%) | Ratées | Naïf : fausses (%) |
|----------|------------|-------------|--------|---------------------|
| 2023–24  | 143        | 53 (27 %)   | 184    | 117 (51 %)          |
| 2024–25  | 195        | 11 (5 %)    | 127    | 64 (33 %)           |
| 2025–26  | 233        | 69 (23 %)   | 74     | 93 (40 %)           |

**Rejeu de l'agent (17/11, 24/11, 01/12/2025) : 11 plans confirmés sur 14 jugés.**

### Situation au 23 novembre 2026

- **19 départements en alerte** (dont Paris, Nord, Moselle, Seine-et-Marne, Yvelines…)
- **26 départements en pré-alerte**
- Départements les plus tendus : Seine-et-Marne (jauge haute 119 %), Meuse (106 %), Oise (106 %)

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

---

## Structure

```
pipeline/
├── schema.sql          tables, ingestion auto et vues de décision (ClickHouse)
├── db.py               accès ClickHouse (lecture seule depuis Python)
├── data.py / data_multi.py   chargement des données locales
├── forecast.py         appel Timestral et écriture des quantiles
├── agent.py            agent Mistral Large 4 et ses outils SQL
├── app.py              interface de démo (Streamlit)
├── metrics.py / metrics_alerte.py   calcul des indicateurs de performance
├── run_backtest.py     backtest complet sur les saisons passées
├── rejeu_agent.py      rejoue l'agent sur des dates passées → Langfuse
├── verifier_sql.py     vérifie que le SQL donne les mêmes chiffres que pandas
├── chiffres_cles.json  résultats de référence (ne pas modifier à la main)
├── resultats_multi.json        backtest multi-épidémies
└── resultats_sentinelles.json  backtest sur données Sentinelles (1987–2026)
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

| Composant        | Rôle                                      |
|------------------|-------------------------------------------|
| ClickHouse Cloud | Stockage, ingestion open data, SQL décisionnel |
| Timestral 209M   | Prévisions quantiles (Mistral)            |
| Mistral Large 4  | Agent avec outils, rédaction des plans    |
| Langfuse         | Traçabilité et notation des décisions     |
| Streamlit        | Interface de démo                         |
| Python 3.12      | Orchestration, évaluation                 |

---

## Conventions

- Toute la logique de décision vit dans `pipeline/schema.sql`. Ne jamais la recoder en pandas.
- Après toute modification du SQL : `python pipeline/verifier_sql.py` (doit afficher 0 différence).
- Pas de clé ni de mot de passe dans le code (`.env` est ignoré par git).
- Une branche par personne et par sujet ; pas de push direct sur `main`.
