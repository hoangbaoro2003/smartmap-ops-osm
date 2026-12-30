import shutil

import networkx as nx
import pytest

import run_pipeline
from scripts import quality_checks, review_metrics
from scripts.common import ROOT, Data, RoadGraph, drivable, load_config, read_csv, write_csv, write_geojson
from scripts.data_collection import convert

# Mini city: a one-way square loop, one closed square school with a gate, two identical cafes.
O, S = (106.720, 10.740), 0.001
def xy(i, j):
    return (round(O[0] + i * S, 6), round(O[1] + j * S, 6))


def elements():
    pts = {1: xy(0, 0), 2: xy(2, 0), 3: xy(2, 2), 4: xy(0, 2),
           5: xy(.5, .5), 6: xy(1.5, .5), 7: xy(1.5, 1.5), 8: xy(.5, 1.5), 9: xy(1, .5),
           10: xy(.2, .05), 11: xy(.25, .05)}
    tags = {9: {"entrance": "main"}, 10: {"amenity": "cafe", "name": "Cafe Test"},
            11: {"amenity": "cafe", "name": "Café Test"}}
    nodes = [{"type": "node", "id": i, "lon": p[0], "lat": p[1], **({"tags": tags[i]} if i in tags else {})}
             for i, p in pts.items()]
    ways = [{"type": "way", "id": 100, "nodes": [1, 2, 3, 4, 1], "tags": {"highway": "residential", "oneway": "yes"}},
            {"type": "way", "id": 200, "nodes": [5, 9, 6, 7, 8, 5], "tags": {"amenity": "school", "name": "School"}}]
    return nodes + ways


@pytest.fixture
def project(tmp_path):
    (tmp_path / "config").mkdir()
    shutil.copy(ROOT / "config" / "area.yaml", tmp_path / "config")
    for folder in ("data/processed", "operations", "dashboard", "reports/screenshots"):
        (tmp_path / folder).mkdir(parents=True)
    pois, roads, entrances, _ = convert(elements())
    for name, rows in (("pois", pois), ("roads", roads), ("entrances", entrances)):
        write_geojson(tmp_path / "data" / "raw" / f"{name}.geojson", rows)
    return load_config(tmp_path / "config" / "area.yaml")


def test_convert_splits_layers():
    pois, roads, entrances, _ = convert(elements() * 2)   # repeated elements must not duplicate
    assert (len(pois), len(roads), len(entrances)) == (3, 1, 1)


@pytest.mark.parametrize("tags,ok", [({"highway": "residential"}, True), ({"highway": "footway"}, False),
    ({"highway": "service", "access": "private"}, False), ({"highway": "service", "motorcycle": "no"}, False),
    ({"highway": "service", "access": "no", "motorcycle": "yes"}, True)])
def test_motorbike_access(tags, ok):
    assert drivable(tags) is ok


def test_oneway_is_respected(project):
    graph = RoadGraph(Data(project))
    a, b = (xy(0, 0), xy(2, 0))
    forward = nx.shortest_path_length(graph.g, a, b, weight="w")
    back = nx.shortest_path_length(graph.g, b, a, weight="w")
    assert back == pytest.approx(3 * forward, rel=0.02)


def test_rules_and_stable_ids(project):
    data = Data(project)
    first = quality_checks.run(data, RoadGraph(data))
    second = quality_checks.run(data, RoadGraph(data))
    assert [i["issue_id"] for i in first] == [i["issue_id"] for i in second]
    types = {i["issue_type"] for i in first}
    assert "suspected_duplicate" in types
    assert "no_entrance_evidence" not in types          # the gate is mapped
    assert "road_near_miss" not in types                # closed loop


def test_field_survey_requires_date(project):
    path = project["_root"] / "data" / "survey" / "entrances_field.csv"
    write_csv(path, [{"lat": "10.74", "lon": "106.72", "surveyed_at": ""}], ["lat", "lon", "surveyed_at"])
    with pytest.raises(ValueError):
        Data(project)


def test_end_to_end_keeps_human_work(project):
    config = project["_root"] / "config" / "area.yaml"
    run_pipeline.main(config)
    path = project["_root"] / "operations" / "reviews.csv"
    rows = read_csv(path)
    rows[0].update(verification_status="Confirmed", reviewed_at="2026-12-12", note="checked")
    write_csv(path, rows, review_metrics.REVIEW_FIELDS)
    run_pipeline.main(config)
    tracker_path = project["_root"] / "operations" / "issue_tracker.csv"
    tracker = read_csv(tracker_path)
    assert len(tracker) == 1 and tracker[0]["ticket_id"] == "MAP-001"
    tracker[0].update(workflow_status="Closed", owner="me")
    write_csv(tracker_path, tracker, review_metrics.TRACKER_FIELDS)
    run_pipeline.main(config)
    assert read_csv(tracker_path)[0]["owner"] == "me"
    assert read_csv(path)[0]["note"] == "checked"


def test_bad_status_fails(project):
    issues = [{"issue_id": "M1-X", "rule": "M1", "issue_type": "t"}]
    write_csv(project["_root"] / "operations" / "reviews.csv",
              [{**issues[0], "verification_status": "yes"}], review_metrics.REVIEW_FIELDS)
    with pytest.raises(ValueError):
        review_metrics.sync_reviews(project, issues)


def test_wilson_reference():
    assert review_metrics.wilson(8, 10) == (0.49, 0.943)
