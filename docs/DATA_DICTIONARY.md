# Data dictionary
## Olist source grains
| Source | Grain | Join |
|---|---|---|
| customers | order-associated customer_id | orders.customer_id; customer_unique_id identifies repeat buyers |
| orders | order_id | transactional order key |
| order_items | order_id + order_item_id | aggregate item price and freight before joining |
| order_payments | order_id + payment_sequential | aggregate payment value before joining |
| order_reviews | review record | latest answered review per order, deterministic tie break |
| products | product_id | items.product_id |
| sellers | seller_id | items.seller_id |
| geolocation | many rows per ZIP prefix | not joined directly to order data |
| category_translation | Portuguese category | product category mapping |
## Analytical outputs
| CSV | Grain / key | Definition |
|---|---|---|
| orders | order_id | one qualifying delivered order; item_sales excludes freight; paid is recorded payment total |
| cohorts | cohort, month_age | cohort size and monthly purchasing activity, zero filled only observed months |
| customer_snapshot | customer_key | June 1 2018 eligible customer; historical features, held-out repeat outcome and predicted probabilities |
| experience | topic, rating_sentiment | latest reviewed orders by Portuguese keyword topic and star rating class |
| experience_retention | late_group, rating_group | first-order customer counts with fully observed next 90 days, repeat rate |
| model_deciles | decile | holdout observed and predicted repeat rates, ranked by probability |
| model_coefficients | feature | standardized numeric and encoded state logistic log-odds weights (associational) |
| experiment | group | simulated randomized retention treatment; isolated from real data |
| strategy_scenarios | lift_pp, intervention_cost_brl | hypothetical target 10,000, 35% contribution margin |
| retention_summary | Panel, Category, Series | chart aggregate source for Tableau; Value definition depends on Panel label |
