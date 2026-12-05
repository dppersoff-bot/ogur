# OGUR

Anticiper la tension hospitalière liée aux épidémies, département par département, avec un agent Mistral qui rend des comptes.

- **ClickHouse** : importe lui-même l'open data Santé publique France et porte toute la logique de décision en SQL.
- **Timestral-209M** (Mistral) : prévisions à 1, 2 et 3 semaines, avec quantiles.
- **Mistral Large 4** : agent qui lit son bilan, choisit un niveau de réponse et rédige les plans, validés par un humain.
- **Langfuse** : chaque décision est tracée, puis notée quand la réalité arrive.

## Démarrer
1. `python -m venv .venv` puis `.venv\Scripts\activate` (Windows) et `pip install -r requirements.txt`
2. Copier `.env.example` en `.env` et remplir les clés (demander l'accès ClickHouse et Langfuse à Dorian).
3. `streamlit run pipeline/app.py`

Le service ClickHouse est déjà chargé : inutile de relancer `load_clickhouse.py` sauf pour réinstaller.

## Structure
- `pipeline/schema.sql` : tables, ingestion et vues de décision
- `pipeline/db.py` : accès ClickHouse
- `pipeline/agent.py` : agent Mistral et ses outils
- `pipeline/rejeu_agent.py` : rejeu d'une saison, verdicts envoyés à Langfuse
- `pipeline/app.py` : interface de démo
- `pipeline/verifier_sql.py` : vérifie que le SQL redonne les chiffres de référence

Contexte complet pour Claude : `CLAUDE.md`.
