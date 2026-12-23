# Cloud deployment (not executed)
Local DuckDB + dbt were actually built and tested. Snowflake is a deployment target, not a verified deployed service.

1. Sign into an existing Snowflake account. Review credit consumption; the supplied XSMALL warehouse auto-suspends after 60 seconds.
2. Run sql/snowflake_setup.sql up to the stage creation. Upload the source CSV files to the stage through Snowsight, naming them exactly as downloaded.
3. Run the remaining statements in sql/snowflake_setup.sql to infer the schema and copy all nine CSVs into these table names: customers, orders, order_items, order_payments, order_reviews, products, sellers, geolocation, category_translation (product_category_name_translation.csv).
4. Install dbt-snowflake in your virtual environment; export SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER, SNOWFLAKE_PASSWORD (do not commit), SNOWFLAKE_WAREHOUSE, SNOWFLAKE_DATABASE and optionally SNOWFLAKE_ROLE. Configure the least-privilege role granted access to raw and analytics schemas.
5. From the repository root: dbt build --project-dir dbt --profiles-dir dbt/profiles --target snowflake
6. Reconcile SELECT COUNT(*), SUM(item_sales) FROM ANALYTICS.FCT_ORDERS against reports/metrics.json. Verify all tests on Snowflake before claiming deployment.

No passwords are included or required for local execution. This cloud deployment requires a real Snowflake account and is not part of the local test evidence.
