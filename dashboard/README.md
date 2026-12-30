# Dashboard

- `ops_dashboard.html`: works now, open in a browser (needs internet for map library and tiles).
- `SmartMap_Ops.pbix`: **not included**. A .pbix must be built in Power BI Desktop. Steps below.

## Build the Power BI report
1. Get data → Text/CSV → every file in `dashboard/data/` (UTF-8). `fact_tickets.csv` appears after the first review.
2. Model: `fact_issues[issue_id]` 1—1 `fact_tickets[issue_id]`. Keep `fact_pickup`, `fact_precision` standalone.
3. Set `lat`/`lon` data categories to Latitude/Longitude; `median_detour_ratio` to decimal.
4. Measures:
```DAX
Candidates = COUNTROWS(fact_issues)
P1 Candidates = CALCULATE([Candidates], fact_issues[priority] = "P1")
Confirmed = SUM(fact_precision[confirmed])
Reviewed = SUM(fact_precision[confirmed]) + SUM(fact_precision[false_positive])
Sample Precision = DIVIDE([Confirmed], [Reviewed])
Median Detour (simulated) =
    CALCULATE(MEDIAN(fact_pickup[median_detour_ratio]), fact_pickup[scenario] = "A")
Open Tickets = CALCULATE(COUNTROWS(fact_tickets), fact_tickets[workflow_status] <> "Closed")
```
5. Pages: **Overview** (cards, candidates by rule/priority, map) · **Pickup** (venue table, scenario slicer) ·
   **Operations** (precision with n and CI, tickets by status).
6. Rules: label simulated values; show n next to every percentage; do not rank on tiny samples.
   `Sample Precision` pools rule types with equal sample sizes, so it is not the precision of all candidates.
