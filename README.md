# Customer Retention & Revenue Leakage Intelligence

**A decision-support case study using Olist's historical Brazilian e-commerce dataset.**

[Portfolio case study](https://saylibhangale.github.io/customer-retention-intelligence/) · [Interactive Tableau dashboard](https://public.tableau.com/app/profile/sayli.bhangale1698/viz/Customer-Retention-Intelligence-Tableau-Public1/01ExecutiveOverview)

## Business problem

Repeat purchasing is unusually sparse in this marketplace dataset. How can a retention team identify which customer groups warrant further investigation, understand experience-related differences, and design a cost-conscious win-back experiment?

## Historical findings

| Metric | Result |
|---|---:|
| Qualifying delivered orders | 96,470 |
| Unique purchasing customers | 93,350 |
| Merchandise value (excluding freight) | R$13.22M |
| Historical multi-purchase customer share | 3.00% |
| First-order 90-day repeat (75,701 eligible customers) | 2.01% |
| High-value inactive customers (June 2018 snapshot) | 3,670 |
| Late delivery rate | 6.77% |
| 1–2 star reviews among reviewed orders | 12.81% |

Data covers qualifying delivered purchases before September 1, 2018. Merchandise value is not profit. Observed repeat purchasing is not contractual churn. First-order repeat rates differ between late (1.77%) and on-time (2.03%) deliveries; this comparison is descriptive, not causal.

## Architecture

```mermaid
flowchart LR
    A[Olist source CSVs] --> B[DuckDB raw schema]
    B --> C[dbt staging and dimensional marts]
    A --> D[Python analysis and time-based model]
    C --> E[Reconciliation tests]
    D --> E
    D --> F[Tableau aggregate CSV]
    F --> G[Published Tableau dashboard]
    D --> H[Separate synthetic experiment and scenarios]
    H --> F
```

- **Data engineering:** source ingestion, order-grain reconciliation, DuckDB, SQL/dbt staging and marts.
- **Analytics:** RFM-style segments, cohort activity, review ratings and exploratory keyword classification.
- **Predictive analysis:** logistic regression, time-based train/validation/holdout windows, rare-event evaluation against a baseline.
- **Decision support:** sensitivity analysis for a hypothetical retention campaign, plus a three-page interactive Tableau report.

## What the model and simulation do not establish

The June 1, 2018 holdout includes 36,209 eligible customers; 0.65% repeated within 90 days. ROC AUC is 0.597; average precision is 0.0253 vs a prevalence baseline of 0.00649. Brier error is slightly worse than the constant-rate baseline. This is an exploratory model, not a production targeting system.

The R$4.815M one-basket gap is a hypothetical opportunity proxy, **not realized revenue leakage**. A synthetic 10,000-customer experiment produced a 0.74 percentage-point lift (2.48% vs 3.22%); it is not an actual Olist campaign result. Scenario economics assume a 35% contribution margin and a median R$88 basket.

## Recommendations

1. Prioritize a controlled win-back pilot for high-value inactive customers, subject to contact eligibility and customer consent.
2. Investigate delivery and product-quality complaints; validate keyword themes before operational use.
3. Measure incremental contribution after outreach costs, rather than optimizing repeat rate alone.
4. Collect margin, return/refund, campaign exposure and response data; validate calibration and lift before deploying a model.

## Reproduce locally

Python 3.12 recommended. Create a virtual environment (Windows: `.venv\\Scripts\\activate`; macOS/Linux: `source .venv/bin/activate`).

```bash
python -m venv .venv
# Activate the environment for your operating system
pip install -r requirements.txt
python src/download_data.py
python src/run.py
python src/load_duckdb.py
dbt build --project-dir dbt --profiles-dir dbt/profiles
python src/build_tableau.py
pytest -q
```

If Kaggle download is blocked, manually download the nine official CSVs into `data/raw/`. Set `RETENTION_DB` to the absolute path of `data/retention.duckdb` for dbt if needed. Generated customer-level records and model binaries must not be committed. The Tableau generator recreates the earlier five-dashboard draft, not the final manually styled and published three-dashboard view.

## Documentation and evidence

- [Business scope & KPI definitions](docs/PHASE_1.md)
- [Data dictionary](docs/DATA_DICTIONARY.md)
- [Observed findings](reports/EXECUTIVE_FINDINGS.md)
- [Metrics](reports/metrics.json)
- [Validation evidence](reports/VALIDATION.md)
- [Optional Snowflake deployment](docs/DEPLOY.md) — not executed

The archived local build recorded 12 passing pytest checks, eight dbt tests and eight dbt models. The first [GitHub Actions reproducibility run](https://github.com/saylibhangale/customer-retention-intelligence/actions/runs/51215239522) also completed successfully, including source ingestion, analytics, dbt build, Tableau draft generation and 12 passing pytest tests. The published Tableau dashboard was opened and its navigation links tested. Snowflake deployment remains unexecuted.

## Source and attribution

Olist and collaborators, [Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0. No raw customer-level source files, review text, identifiers, credentials or fitted model binaries are redistributed. Aggregate derivatives retain applicable source terms.

Portfolio case study by Sayli Bhangale.
