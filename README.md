# OGUR

Anticiper la tension hospitalière liée aux épidémies, département par département, 2 à 3 semaines avant,
avec des agents Mistral qui rendent des comptes. Piste libre du hackathon Ahead of Time (capacité hospitalière).

## Prévoir, puis prescrire
- **Prévoir (Timestral-209M)** : hospitalisations et passages aux urgences pour grippe, 94 départements et 12 régions,
  à 1, 2 et 3 semaines, 21 quantiles. L'historique est lu dans ClickHouse, les quantiles y sont réécrits
  avec la date de calcul et le modèle (`vague.previsions` : `cree_le`, `modele`, `mode_calcul`).
- **Prescrire (Mistral Large 4 + 4 agents)** : un niveau de réponse (vigilance, tension, crise) et un plan par département,
  avec la fourchette juste à côté (« dimensionner sur la borne haute : 104 % du pic de l'hiver dernier ; à la médiane : 53 % »).
  Rien ne part sans validation humaine.

## Multi-agents (`pipeline/orchestrateur.py`)
| Agent | Modèle | Rôle |
| --- | --- | --- |
| Orchestrateur | Mistral Large 4 | Annonce son plan, délègue, choisit les niveaux, pose la question finale à l'humain |
| agent_prevision | Timestral-209M | Met à jour les prévisions à partir de ClickHouse si une nouvelle semaine est publiée |
| agent_donnees | Mistral Small | Répond aux questions en écrivant du SQL en lecture seule (garde-fous : SELECT seul, base `vague` seule, `readonly`, 5 s) |
| agent_critique | Mistral Small + règles | Vérifie la fourchette et la fiabilité passée du département ; peut **rejeter** ou limiter à « vigilance » |
| agent_redacteur | Mistral Small | Rédige le plan ; la fourchette est écrite par le code depuis ClickHouse, jamais par le modèle ; plan **en attente** de validation |

## ClickHouse fait le gros du travail (`pipeline/schema.sql`)
Ingestion de l'open data Santé publique France par ClickHouse lui-même (vues matérialisées rafraîchissables, `url()` sur Parquet),
puis calibration de la fourchette, seuils, alertes, jauges, verdicts de chaque décision (fonctions de fenêtre) et bilan de l'agent,
tout en vues SQL. `pipeline/verifier_sql.py` : 11 990 verdicts, 0 différence avec un calcul indépendant en pandas.

## Langfuse
Chaque run de l'orchestrateur et de chaque agent est tracé (appels Mistral, requêtes SQL, durée, coût).
Scores : `cout_run_usd` (environ 0,03 $ et 66 s par run complet depuis la parallélisation du critique et du rédacteur, contre 0,26 $ et plus de 3 min avant), `validation_humaine`, `alerte_confirmee` (la réalité juge chaque plan 3 semaines plus tard).

## Backtest (données que le modèle n'a jamais vues)
Rejeu chaque lundi d'octobre à mars, hivers 2023-24 à 2025-26, calibration apprise sur les hivers passés seulement.
- Grippe, 94 départements : 72 % des franchissements de seuil vus au moins 14 jours avant (IC 95 % : 68 à 76),
  20 % de fausses pré-alertes contre 36 % pour la règle naïve « prolonger la tendance » ; alerte ferme : 5 % de fausses alertes contre 30 %.
- Erreur de prévision à 2 semaines : −28 % par rapport à « comme cette semaine ».
- Rejeu de l'agent sur la montée de la vague 2025-26 : 11 plans confirmés sur 14 jugés.
- Cinq épidémies par région, vue `vague.verdicts_epidemies` (hospitalisations, alertes confirmées / % fausses / vagues ratées, système contre naïf) :
  bronchiolite 113 / 50 % / 30 contre 53 / 64 % / 90 ; gastro 194 / 38 % / 27 contre 45 / 46 % / 176 ; grippe 76 / 11 % / 31 contre 51 / 16 % / 56 ;
  infections respiratoires 105 / 32 % / 40 contre 53 / 32 % / 92 ; Covid 60 / 61 % / 49 contre 40 / 62 % / 69.
- **Ce qui ne marche pas** : sur le Covid (vagues hors saison), plus de la moitié des alertes sont fausses, autant qu'avec la règle naïve ;
  la gastro-entérite et la bronchiolite gardent beaucoup de fausses alertes (38 à 50 %), même si le système rate bien moins de vagues ;
  sur 39 hivers de médecine de ville (réseau Sentinelles), la précision tient mais pas l'avantage des alertes.

## Ce qui a été fait avant et pendant l'événement
- **Avant (4 décembre)** : exploration des données, pipeline de prévision Timestral, backtests et évaluations (grippe, Covid, bronchiolite,
  gastro, infections respiratoires, Sentinelles), première version de l'agent.
- **Pendant (5 décembre)** : schéma et ingestion ClickHouse, toute la logique de décision en SQL et sa vérification, rejeu de l'agent jugé
  par la réalité, prévisions lues et écrites dans ClickHouse, architecture multi-agents, outil SQL en lecture seule, coût par run,
  traçabilité des prévisions, interface de démo.

## Démarrer
1. `python -m venv .venv`, `.venv\Scripts\activate`, `pip install -r requirements.txt`
2. Copier `.env.example` en `.env` et remplir les clés.
3. `streamlit run pipeline/app.py`, ou en ligne de commande : `python pipeline/orchestrateur.py`

Contexte complet : `CLAUDE.md`.
