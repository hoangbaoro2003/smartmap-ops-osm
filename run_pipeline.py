"""One command: load -> quality rules -> pickup simulation -> review sync -> reports."""
import argparse

from scripts import build_report, pickup_validation, quality_checks, review_metrics
from scripts.common import Data, RoadGraph, load_config


def main(config=None):
    cfg = load_config(config)
    data = Data(cfg)
    print(f"Loaded: {len(data.pois)} POIs, {len(data.roads)} roads, {len(data.entrances)} entrances, "
          f"{len(data.venues())} venues")
    graph = RoadGraph(data)
    print(f"Motorbike graph: {graph.g.number_of_nodes()} nodes, main network {graph.main_share:.1%}")
    issues = quality_checks.run(data, graph)
    print(f"Candidates: {len(issues)}")
    pickup = pickup_validation.run(data, graph)
    print(f"Pickup scenarios: {len(pickup)} rows")
    reviews, precision, tracker = review_metrics.run(cfg, issues)
    reviewed = sum(bool(r.get("verification_status")) for r in reviews)
    print(f"Review queue: {len(reviews)} ({reviewed} reviewed), tracker: {len(tracker)} tickets")
    build_report.run(data, issues, pickup, reviews, precision, tracker)
    print("Done. Open dashboard/ops_dashboard.html and reports/findings.md")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", help="path to area.yaml")
    main(parser.parse_args().config)
