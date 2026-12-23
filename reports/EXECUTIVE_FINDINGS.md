# Executive findings | Olist retention case study
**Real historical data**: 99,441 original orders; 96,470 qualifying delivered orders, 93,350 unique customers, R$ 13,220,248.93 merchandise value (not net profit).
- Only 3.00% of observed customers made multiple qualifying purchases. Among 75,701 first-order customers with sufficient observation, 2.01% repeated within 90 days.
- 6.77% of delivered orders were late; 12.81% of reviewed orders had a 1–2 star rating.
- First-order late customers repeated within 90 days at 1.77%, vs 2.03% among on-time customers. This is an unadjusted relationship; not a causal impact.
- The held-out June snapshot contains 36,209 eligible customers and only 0.65% actually repeated in the next 90 days.
- Logistic regression ROC AUC 0.597; PR AUC 0.025 vs prevalence baseline 0.006. Fixed validation-selected threshold precision 1.46%, recall 21.70%. Brier 0.006468 vs train-rate constant baseline 0.006455: probability accuracy is not materially better. Model is exploratory, not ready for autonomous customer targeting.
- R$ 41,832 estimated expectant one-basket value and R$ 4,814,630 hypothetical one-basket gap, not forecast lifetime revenue or verified lost revenue.
## Simulated experiment — explicitly synthetic
Simulated random allocation produced +0.74 percentage points lift, p=0.026, 95% Wald interval [0.09, 1.39] pp. This demonstrates experimental analysis, does not establish a real-world offer effect. Scenario table assumes 35% contribution margin and median basket; compare costs.
## Recommendations
1. Investigate repeat opportunities using product/category lifecycle and delivery complaints; validate topic classification manually.
2. Pilot randomized retention outreach and measure incremental contribution, not only repeat rate. Do not assume high inactivity risk means responsive to an offer.
3. Collect richer exposure, return/refund, margin and retention intervention data. Validate model probability calibration and lift before operational rollout.
4. Use cohorts and customer profiles as the primary decision support while the predictive model is improved.
