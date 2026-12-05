# OGUR : contexte pour Claude

Projet du hackathon Ahead of Time (Mistral x ClickHouse), Paris, 5 décembre 2026.

## Le projet en une phrase
Prévoir, par département, la tension hospitalière liée aux épidémies (grippe d'abord, aussi bronchiolite, covid, gastro, IRA),
déclencher des alertes graduées, et faire rédiger les plans d'action par un agent Mistral qui **rend des comptes** :
chaque décision est jugée par la réalité 3 semaines plus tard, et l'agent lit son propre bilan avant de décider.

## Architecture (règle d'or)
Open data Santé publique France → **ClickHouse** (ingestion + toute la logique de décision en SQL)
→ **Timestral-209M** (prévisions, en Python) → **Mistral Large 4** (agent avec outils, en Python) → **Langfuse** (traces + scores).

- **Toute la logique de décision vit dans `pipeline/schema.sql`** (vues ClickHouse). Ne jamais la recoder en pandas.
- Python ne fait que : prévoir (Timestral), rédiger (agent Mistral), afficher (Streamlit).
- `pipeline/db.py` ne fait qu'interroger ClickHouse. `pipeline/reference_pandas.py` sert uniquement à vérifier le SQL.

## Objets ClickHouse (base `vague`)
- Tables : `surveillance` (alimentée par ClickHouse lui-même), `previsions` (sorties Timestral), `decisions` (plans de l'agent).
- Ingestion : vues matérialisées rafraîchissables `ingestion_dep`, `ingestion_reg` (`url()` sur l'export Parquet Odissé, chaque semaine, APPEND).
- Vues : `calibration`, `previsions_corrigees`, `tableau(d)` (paramétrée), `fiabilite`, `verdicts` (fonctions de fenêtre),
  `mon_bilan(d)` (paramétrée), `bilan_agent`.

## Règles métier
- Seuil d'alerte = 50 % du pic de la saison précédente (même département, même indicateur).
- À 3 semaines : alerte si q60 ≥ seuil, pré-alerte si q80 ≥ seuil.
- Borne haute corrigée = q50 + facteur × (q90 − q50), facteur appris sur les saisons passées uniquement.
- Règle naïve de comparaison : prolonger la tendance de la semaine (croissance plafonnée à ×3), puissance 1,5.
- Verdict d'une décision prise sous le seuil : bonne alerte si le seuil est franchi dans les 3 semaines suivantes, fausse sinon ;
  pas d'alerte + seuil franchi = vague ratée.

## Chiffres de référence (ne pas casser)
Hospitalisations, départements, décisions prises sous le seuil :
| Saison | Système : confirmées / fausses / ratées | Naïf |
|---|---|---|
| 2023-24 | 143 / 53 (27 %) / 184 | 111 / 117 (51 %) / 216 |
| 2024-25 | 195 / 11 (5 %) / 127 | 132 / 64 (33 %) / 190 |
| 2025-26 | 233 / 69 (23 %) / 74 | 138 / 93 (40 %) / 169 |

Situation au 23/11/2026 : 19 départements en alerte, 26 en pré-alerte.
Rejeu de l'agent (17/11, 24/11, 01/12/2025) : 11 plans confirmés sur 14 jugés.
**Après toute modification du SQL, lancer `python pipeline/verifier_sql.py` : il doit afficher 0 différence.**

## Commandes
```
python -m venv .venv && .venv\Scripts\activate && pip install -r requirements.txt
cp .env.example .env              # puis remplir les clés
python pipeline/load_clickhouse.py   # schéma + ingestion + prévisions (lent : ~3 min d'envoi)
python pipeline/verifier_sql.py      # SQL == pandas ?
python pipeline/rejeu_agent.py 2025-11-17 2025-11-24 2025-12-01   # coûte des appels Mistral
streamlit run pipeline/app.py
```

## Pièges ClickHouse 26 déjà rencontrés
- Dans une jointure, deux colonnes de même nom ressortent préfixées (`p.niveau`) : toujours aliaser (`p.niveau AS niveau`).
- `quantile` est approximatif : utiliser `quantileExactInclusive` pour retrouver pandas.
- Ingestion régionale : `SETTINGS use_structure_from_insertion_table_in_table_functions = 0`.
- Tables `ReplacingMergeTree` : lire avec `FINAL`.
- `system.view_refreshes` : colonnes `status`, `last_success_time`, `exception`.
- Gros inserts depuis le Wi-Fi du lieu : par paquets de 20 000 lignes.

## Reste à faire
1. FAIT : `pipeline/prevoir_clickhouse.py` lit `vague.surveillance` et réécrit la prévision de la semaine dans `vague.previsions` (dép. 36 s, rég. 4 s).
2. FAIT : outil `requete_sql` de l'agent → `db.requete_lecture` : SELECT seul, base `vague` seule, pas de fonction de table externe
   ni `system.` ni `SETTINGS`, `readonly = 2`, 5 s max. Tests : `pipeline/test_sql_agent.py` (8 attaques bloquées),
   `pipeline/test_question_agent.py` (question libre, aucun plan enregistré).
2bis. FAIT (14 h) : multi-agents `pipeline/orchestrateur.py`. Mistral Large 4 orchestre (annonce son plan) et delegue a
   agent_prevision (Timestral via `prevoir_clickhouse.prevoir`), agent_donnees (Mistral Small + SQL lecture seule),
   agent_critique (Mistral Small + garde-fous, peut rejeter), agent_redacteur (Mistral Small ; la fourchette est ecrite par le code,
   jamais par le modele). Cout par run : `cost_details` sur chaque appel + score Langfuse `cout_run_usd` (~0,26 $, ~3 min).
   `vague.previsions` porte `cree_le`, `modele`, `mode_calcul` (backtest / temps_reel). L'app lance l'orchestrateur.
3. Validations humaines dans une table en ajout seul (`vague.validations`) au lieu de `ALTER UPDATE`.
4. Démo : afficher la requête SQL et son temps sous chaque bloc de l'app ; préparer le pitch.

## Conventions d'équipe
- Une branche par personne et par sujet ; pas de push direct sur `main`.
- Jamais de clé ni de mot de passe dans le code ou dans le dépôt (`.env` est ignoré).
- Code en français ; textes visibles (site, README) en anglais. Réponses courtes, pas d'emojis.
