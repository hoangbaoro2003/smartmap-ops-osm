# SOP: from candidate to closed ticket

`Detected → Validating → Confirmed / False positive / Needs investigation → Prioritized → Assigned → QA → Closed`

## 1. Review (operations/reviews.csv)
1. Take the next row with an empty `verification_status`.
2. Open `qgis/smartmap_ops.qgz`, find the issue by `issue_id`, and open `osm_url`.
3. Decide:
   - `confirmed`: evidence shows the rule's claim is true.
   - `false_positive`: evidence shows it is not a problem (write why).
   - `needs_investigation`: imagery cannot answer; a field visit or another source is needed.
4. Fill `reviewer`, `reviewed_at` (YYYY-MM-DD), `evidence_source`, `note`.
5. Save as CSV UTF-8, run `python run_pipeline.py`.

Allowed evidence: OSM tags/history, imagery you are permitted to use, your own field notes.
Do not copy Google Maps data into OSM or into this dataset.

## 2. Priority (severity + confidence)
| Priority | Meaning | Target (simulated SLA) |
|---|---|---|
| P1 | High impact and reasonable evidence | review in 1 day |
| P2 | Medium | 3 days |
| P3 | Low impact or weak evidence | backlog |

Severity is impact if true. Confidence is how likely the rule is right. Reviewing changes neither.

## 3. Tickets (operations/issue_tracker.csv)
Created automatically for confirmed and needs_investigation rows. Edit `workflow_status`, `owner`,
`assigned_team`, `closed_at`, `resolution_note` by hand; the pipeline keeps them.

## 4. QA before Closed
State what changed, who checked it, and the evidence. This project does not edit OSM, so "Closed" means
the recommendation was documented, not that a map was fixed.

## 5. Escalate when
A P1 stays in Validating past target, the fix needs a code or product change, or safety/access rules are unclear.
