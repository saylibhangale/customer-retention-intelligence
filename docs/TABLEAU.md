# Tableau dashboard

## Published report

[Customer Retention & Revenue Leakage Intelligence](https://public.tableau.com/app/profile/sayli.bhangale1698/viz/Customer-Retention-Intelligence-Tableau-Public1/01ExecutiveOverview)

The final report has three pages: Executive Overview, Retention & Experience, Revenue Risk & Strategy. Tableau Public rendering and six native dashboard navigation links were verified. Dashboard components include observed KPIs, customer lifecycle, monthly activity, service and review associations, holdout model performance, relative inactivity risk, and explicitly simulated intervention economics.

The desktop report uses a fixed 1,440-pixel layout; smaller screens may scroll. Filters target the relevant lifecycle and relative-risk charts. The page at the public link is the authoritative visual release.

## Reproducing the aggregate layer

After generating the processed analytics outputs, run `python src/build_tableau.py` from the repository root. This produces the original five-dashboard draft and the underlying `tableau/retention_summary.csv`; it does not reproduce the later manually styled three-dashboard report exactly. The generator attempts a Hyper extract and can fall back to a packaged CSV. Tableau Public requires extracts, so convert the connection to an extract in Tableau Desktop/Public before publishing a regenerated draft.

The aggregate chart CSV contains four fields: Panel (metric/chart), Category, Series, and Value. Filter by Panel before aggregation; the values have different units and must not be summed across panels.
