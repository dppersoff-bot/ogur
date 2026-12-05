**Live demo: [ogur.vercel.app](https://ogur.vercel.app)**

Version française : [README.fr.md](README.fr.md)

<p align="center">
  <img src="logo.png" width="200" alt="OGUR" />
</p>

<h1 align="center">OGUR</h1>
<p align="center"><strong>Anticipating epidemic-driven hospital strain, department by department.</strong></p>
<p align="center"><em>Ahead of Time</em> hackathon — Mistral × ClickHouse · Paris, December 5, 2026</p>

---

## The problem

Every winter, hospitals are hit by epidemic waves (flu, bronchiolitis, covid, gastroenteritis, acute respiratory infections) that they only see coming once the wave is already there. OGUR forecasts the expected intensity **1, 2 and 3 weeks ahead** for each French department, triggers graded alerts, and has the action plans drafted by an AI agent that **is held accountable**: every decision is judged by reality three weeks later, and the agent reads its own track record before deciding.

---

## Architecture

```
Santé publique France open data (Parquet, Odissé)
        │
        ▼
  ┌─────────────┐
  │  ClickHouse │  automatic ingestion (materialized views)
  │             │  all the decision logic in SQL
  └──────┬──────┘
         │
         ▼
  ┌─────────────────────────────────────────────────────────────┐
  │                    orchestrateur.py                         │
  │               Mistral Large 4 (orchestrator)                │
  │                                                             │
  │  ┌─────────────────┐   ┌────────────────┐                  │
  │  │ agent_prevision │   │  agent_donnees │                  │
  │  │ Timestral 209M  │   │  Mistral Small │                  │
  │  │ → ClickHouse    │   │  SQL read-only │                  │
  │  └─────────────────┘   └────────────────┘                  │
  │  ┌─────────────────┐   ┌────────────────┐                  │
  │  │ agent_critique  │   │ agent_redacteur│                  │
  │  │ Mistral Small   │   │ Mistral Small  │                  │
  │  │ can BLOCK       │   │ drafts the plan│                  │
  │  └─────────────────┘   └────────────────┘                  │
  └─────────────────────────────────────────────────────────────┘
         │
         ▼
  ┌──────────────┐    ┌─────────────────────────────┐
  │   Streamlit  │    │  Langfuse                   │
  │   (demo)     │    │  traces · scores · costs    │
  └──────────────┘    └─────────────────────────────┘
```

**Golden rule:** all the decision logic lives in `pipeline/schema.sql`. Python only forecasts (Timestral), orchestrates (Mistral agents) and displays (Streamlit).

---

## Results

### National scale — weekly flu hospitalizations

<p align="center">
  <img src="pipeline/rapport/f1_echelle.png" width="720" alt="National scale, flu hospitalizations" />
</p>

Estimated at ~1,300 hospitalizations/week at the peak of the 2025-26 season (calibrated on the Santé publique France report). The current season (orange) is already above the 2023-24 winter level at the same date.

---

### Backtest on 4 departments — 2025-26 season

<p align="center">
  <img src="pipeline/rapport/f2_backtest_departements.png" width="740" alt="Backtest on 4 departments" />
</p>

The model detects the rise **14 to 21 days before** the threshold is crossed (orange early warning, red alert). The blue range contains the observed value in almost every week.

---

### Lead time vs false alarms trade-off (2023-2026)

<p align="center">
  <img src="pipeline/rapport/f3_compromis_alerte.png" width="620" alt="Lead time vs false alarms trade-off" />
</p>

At the same detection rate (72%), the model produces **45% fewer false alarms** than the naive baseline.

---

### Performance by season

<p align="center">
  <img src="pipeline/rapport/f4_par_saison.png" width="720" alt="Performance by season" />
</p>

| Season   | Waves seen ≥ 14 days ahead — model | Naive baseline | False alarms — model | Naive baseline |
|----------|------------------------------------|----------------|----------------------|----------------|
| 2023–24  | 53%                                | 80%            | 32.7%                | 50.8%          |
| 2024–25  | 72%                                | 65%            | 3.8%                 | 24.7%          |
| 2025–26  | 89%                                | 72%            | 21.7%                | 30.9%          |

---

### Forecast accuracy vs naive baseline

<p align="center">
  <img src="pipeline/rapport/f5_precision.png" width="720" alt="Forecast accuracy" />
</p>

| Horizon | Gain, departments (hosp.) | Gain, regions (hosp.) |
|---------|--------------------------:|----------------------:|
| H+1     | +21.6%                    | +36.9%                |
| H+2     | +28.0%                    | +35.6%                |
| H+3     | +31.3%                    | +35.0%                |

---

### Reliability of the upper bound

<p align="center">
  <img src="pipeline/rapport/f6_calibration.png" width="620" alt="Reliability of the upper bound" />
</p>

The **corrected** upper bound contains 93.3% of observed values (departments, all weeks) and 83.1% during the rising phase of a wave — above the 90% target.

---

### Situation on November 23, 2026

<p align="center">
  <img src="pipeline/rapport/f7_situation_actuelle.png" width="660" alt="Current situation by department" />
</p>

- **19 departments in alert** — including Paris, Nord, Moselle, Yvelines, Seine-et-Marne
- **26 departments in early warning**
- Highest gauges: Seine-et-Marne (119%), Meuse (106%), Oise (106%)

---

### Multiple epidemics — alerts and accuracy (flu, ARI, bronchiolitis, covid, gastroenteritis)

<p align="center">
  <img src="pipeline/rapport/f8_alertes_epidemies.png" width="940" alt="Alerts across epidemics" />
</p>

<p align="center">
  <img src="pipeline/rapport/f9_precision_epidemies.png" width="640" alt="Accuracy across epidemics" />
</p>

The largest gain is on flu (+28% at H+2). Acute respiratory infections and bronchiolitis reach +12% and +18% respectively. The model is competitive on every epidemic tested.

---

### Covid — Île-de-France (summer 2023 → summer 2026)

<p align="center">
  <img src="pipeline/rapport/f10_covid_idf.png" width="840" alt="Covid in Île-de-France" />
</p>

---

### Agent decisions — hospitalizations, by department

| Season   | Confirmed | False alarms (%) | Missed | Naive baseline: false alarms (%) |
|----------|-----------|------------------|--------|----------------------------------|
| 2023–24  | 143       | 53 (27%)         | 184    | 117 (51%)                        |
| 2024–25  | 195       | 11 (5%)          | 127    | 64 (33%)                         |
| 2025–26  | 233       | 69 (23%)         | 74     | 93 (40%)                         |

**Agent replay (Nov 17, Nov 24, Dec 1, 2025): 11 plans confirmed out of 14 judged. Cost per run: ~$0.26 · ~3 min.**

---

## Getting started

```bash
# 1. Environment
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # Linux / macOS
pip install -r requirements.txt

# 2. Configuration
cp .env.example .env
# Fill in MISTRAL_API_KEY, CLICKHOUSE_PASSWORD, LANGFUSE_*
# (ask Dorian for ClickHouse and Langfuse access)

# 3. Run the demo
streamlit run pipeline/app.py
```

> The ClickHouse service is already loaded. Only rerun `load_clickhouse.py` to reinstall from scratch (~3 min).

### Advanced commands

```bash
# Recompute forecasts from ClickHouse (departments: 36 s, regions: 4 s)
python pipeline/prevoir_clickhouse.py

# Run the multi-agent orchestrator on the current date
python pipeline/orchestrateur.py

# Replay the agent on past dates → Langfuse (costs Mistral calls)
python pipeline/rejeu_agent.py 2025-11-17 2025-11-24 2025-12-01

# Check that SQL gives the same figures as pandas
python pipeline/verifier_sql.py

# Regenerate all figures
cd pipeline && python figures.py && python figures_multi.py
```

---

## Structure

```
pipeline/
├── schema.sql              tables, automatic ingestion and decision views (ClickHouse)
├── db.py                   ClickHouse access (read-only from Python)
├── orchestrateur.py        multi-agent: Large 4 orchestrates 4 Mistral sub-agents
├── agent.py                single agent (Mistral Large 4 + SQL tools)
├── prevoir_clickhouse.py   Timestral reads ClickHouse, rewrites the quantiles
├── forecast.py             low-level Timestral call
├── app.py                  demo interface (Streamlit)
├── textes.py               every text shown in the app (English)
├── figures.py              generates f1–f7 in rapport/ (flu)
├── figures_multi.py        generates f8–f10 in rapport/ (multiple epidemics)
├── metrics.py / metrics_alerte.py   performance indicators
├── run_backtest.py         full backtest on past seasons
├── rejeu_agent.py          replays the agent on past dates → Langfuse
├── verifier_sql.py         SQL == pandas?
├── chiffres_cles.json      reference results (do not edit by hand)
├── resultats_multi.json    multi-epidemic backtest
├── resultats_sentinelles.json  Sentinelles backtest (1987–2026)
└── rapport/
    ├── f1_echelle.png      national scale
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

## Business rules

- **Alert threshold**: 50% of the previous season's peak (same department, same indicator).
- **Early warning** at H+3: quantile 80 ≥ threshold.
- **Alert** at H+3: quantile 60 ≥ threshold.
- **Corrected upper bound**: q50 + factor × (q90 − q50), factor learned on past seasons only.
- **Naive baseline**: extend the weekly trend (growth capped at ×3), power 1.5.
- **Verdict**: a good alert if the threshold is crossed within the 3 weeks after the decision; a false alarm otherwise.

---

## Tech stack

| Component           | Role                                                        |
|---------------------|-------------------------------------------------------------|
| ClickHouse Cloud    | Storage, open data ingestion, decision SQL                  |
| Timestral 209M      | Quantile forecasts at H+1, H+2, H+3 (Mistral)               |
| Mistral Large 4     | Orchestrator and main agent                                 |
| Mistral Small       | Data, critique and drafting sub-agents                      |
| Langfuse            | Traceability, scores and cost tracking per run              |
| Streamlit           | Demo interface                                              |
| Python 3.12         | Orchestration, evaluation, figures                          |

---

## Conventions

- All the decision logic lives in `pipeline/schema.sql`. Never re-implement it in pandas.
- After any SQL change: `python pipeline/verifier_sql.py` (must report 0 differences).
- No key or password in the code (`.env` is ignored by git).
- Code in French; visible text (app, README) in English.
- One branch per person and per topic; no direct push to `main`.
