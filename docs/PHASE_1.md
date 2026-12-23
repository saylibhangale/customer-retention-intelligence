# Phase 1 — business requirements
Scenario: online retail marketplace struggling to convert first-time buyers into repeat customers. Stakeholders: retention manager, marketing analytics lead, customer experience and business leadership.
Primary decision: which customer groups deserve a retention experiment, which dissatisfaction themes merit investigation and how much contribution might be earned at incremental retention lift?
Source: Brazilian E-Commerce Public Dataset by Olist, https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce (nine historical anonymized commercial CSVs; CC BY-NC-SA 4.0; credit Olist and collaborators).
Scope: delivered transactions through August 2018; later sparse months excluded. Unique customer identifier links repeat purchases; order-specific customer ID does not. Separate item/payments/reviews are aggregated before joining.
KPI definitions:
- Merchandise revenue: sum price at delivered order grain, BRL, excludes freight; not company net revenue/profit.
- Historical repeat rate: share of observed unique customers with >1 delivered order.
- First-order 90-day repeat: share of eligible first-order customers with next purchase within 90 days; only fully observed horizons.
- Cohort activity: distinct customers purchasing during month N / distinct cohort members.
- Negative rating: review score <=2 among reviewed delivered orders, not a language model.
- Late delivery: calendar delivery date after estimated calendar date.
- Historical customer value: observed merchandise purchases, not predicted lifetime profit.
- Next-90-day repeat propensity: predicted probability of at least one future delivered-recorded purchase; no claim of permanent churn.
- Opportunity proxy: hypothetical one basket per non-returning customer estimated using historical basket size; not realized lost revenue or preventable leakage.
- Simulated retention lift: randomized synthetic treated minus control repeat share; not an Olist campaign observation.

Acceptance criteria: raw source inventory, tested unique keys, reconciled sales, time-split evaluation, explicitly labeled simulation, reproducible local build, editable Tableau dashboard draft and documented cloud deployment limitations.
