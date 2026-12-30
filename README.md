# SmartMap Ops
**Can a driver actually reach the pickup point?** A small Map Operations workflow on OpenStreetMap data
around Phu My Hung, Ho Chi Minh City: quality screening, pickup-scenario routing simulation, manual
review, issue tracking and reporting. Personal portfolio project, not affiliated with any company.

## Case study

[Read the SmartMap Ops case study (PDF)](case-study/SmartMap_Ops_Case_Study.pdf)

### Diagrams

[Workflow](case-study/diagrams/01_workflow.svg) | [Architecture](case-study/diagrams/02_architecture.svg) | [Review decision](case-study/diagrams/03_review_decision.svg)
| [Root cause](case-study/diagrams/04_root_cause.svg) | [Priority](case-study/diagrams/05_priority.svg) | [Roadmap](case-study/diagrams/06_roadmap.svg)

![Workflow](case-study/diagrams/01_workflow.svg)

## Project overview

![QGIS overview](reports/screenshots/qgis_overview.png)

## Quick start (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -q
python run_pipeline.py          # about 1-2 minutes
python -m http.server 8000 --directory dashboard   # then open http://localhost:8000/ops_dashboard.html
```

Full guide (Vietnamese): [docs/HUONG_DAN.md](docs/HUONG_DAN.md)

## Work in this order
| # | Task | Command / file | Done when |
|---|---|---|---|
| 1 | Reproduce the baseline | quick start | tests pass; 742 POIs, 61 venues, 686 candidates |
| 2 | Collect a fresh snapshot (adds entrances) | `python -m scripts.data_collection`, then set `data_dir` in `config/area.yaml` | entrance count known |
| 3 | Survey missing entrances for about 10 venues | `data/survey/entrances_field.csv` | dated rows |
| 4 | Review the sample | `operations/reviews.csv`, see `operations/sop.md` | precision with CI in `reports/findings.md` |
| 5 | Work tickets | `operations/issue_tracker.csv` | statuses and notes filled |
| 6 | Spatial SQL (optional) | `docker compose up -d`, `python -m scripts.load_postgis`, `database/queries.sql` | queries run |
| 7 | Power BI | `dashboard/README.md` | .pbix and screenshots |
| 8 | Publish | update the table below and `operations/` | claims match files |

Do task 2 **before** task 4: reviews should refer to the snapshot you publish.

## Baseline results (data of 2026-12-05 / 12-08, no manual review)
| Item | Value |
|---|---|
| POIs / road features / venues | 742 / 4,980 / 61 |
| Candidate issues (not verified) | 686 |
| Median simulated route ratio, centre pin vs road point near outline | 1.012 |
| Highest venue ratio | 1.16 |
| Entrance data | none collected |

Reading: with no entrance data, the centre pin rarely changes simulated driving distance much. That does
**not** show pickup points are fine; the comparison that matters (entrance scenarios) needs tasks 2-3.

## How it works
`data/raw → quality_checks (M1-M8) + pickup_validation (A-D) → review_metrics → build_report`

- Motorbike graph from OSM ways: one-way and motorcycle/access tags; routes and snaps on the main connected network.
- Issue IDs are stable, so human decisions survive re-runs.
- Rules that lack input data are listed in `data/processed/rule_coverage.csv`.

## Limits
Distance-only simulation (no turn restrictions, traffic, side of road, time-based access); OSM completeness
varies; multipolygon POIs are skipped by the collector; no trip data, so no real-world impact is claimed.

## Layout
`config/` settings · `data/` inputs, survey, outputs · `scripts/` pipeline · `tests/` · `database/` PostGIS ·
`operations/` SOP, tracker, requirements · `dashboard/` HTML and Power BI tables · `qgis/` project ·
`notebooks/` exploration · `reports/` findings, dictionary, figures

Map data © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright).
