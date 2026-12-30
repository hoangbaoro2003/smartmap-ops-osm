# Data dictionary

## data/processed/issues.csv
| Column | Meaning |
|---|---|
| issue_id | rule + hash of rule, type, object; stable across runs |
| rule, issue_type | M1..M8 and the specific check |
| osm_id | `type/id`; `a+b` for a duplicate pair |
| lat, lon | WGS84 |
| severity, confidence, priority | impact if true, trust in the rule, derived P1-P3 |
| evidence, suggested_action, assigned_team, osm_url | review support |

## data/processed/pickup_analysis.csv
| Column | Meaning |
|---|---|
| scenario | A centre pin, B entrance, C motorbike entrance, D road point nearest outline |
| origins_reached | simulated origins with a route (max 8) |
| median_route_m | median simulated route length |
| median_detour_ratio | median over origins of route(scenario)/route(D) |
| pin_to_road_m | distance from the scenario's pin to a routable road |
| walk_gap_m | road drop point to `walk_target` (entrance if known, else outline); straight line |

## Rules
| Rule | Checks | Main blind spot |
|---|---|---|
| M1 | missing name; name vs category | some objects need no name |
| M2 | same category, similar name, close | branches, two ATMs |
| M3 | POI far from routable road | unmapped alleys, indoor POIs |
| M4 | venue entrances missing / unconnected | absence of data is not an error |
| M5 | near-miss road ends; major road unnamed | real walls and gates |
| M6 | untagged service roads by venues; broken turn restrictions | |
| M7 | venue centre far from road | large campuses by design |
| M8 | not edited for N years (needs timestamps) | old is not wrong |
