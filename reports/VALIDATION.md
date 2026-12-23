# Validation and release evidence

## Archived local run

The original archived build recorded:
- Nine official source tables downloaded and profiled.
- Eight dbt models (five staging views, three table models) and eight data tests; 16 successful tasks using DuckDB.
- 12 passing pytest tests: order grain; revenue and unique-customer reconciliation; analysis period; cohort bounds; snapshot grain and horizon; score ranges; simulation isolation; denominator checks; draft Tableau package references; dbt reconciliation.

The original log files are evidence of that run, not a claim of a new execution on GitHub. The earlier workbook generator produces a five-dashboard draft; this is separate from the final published Tableau workbook.

## Published Tableau release

The public three-dashboard report was opened, rendered, and its six native navigation links tested on December 22, 2026 (US Central). All three destinations were verified. The fixed-width design may require horizontal scrolling on smaller displays.

## Limits

The optional Snowflake deployment is unexecuted. Remote CI is not asserted to pass until a successful run is visible. The model is exploratory: performance on a sparse-response holdout is modest, calibration is not adequately validated, and the synthetic treatment does not establish causal lift.
