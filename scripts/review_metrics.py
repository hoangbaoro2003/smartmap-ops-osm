"""Manual review queue, per-rule precision and the operations issue tracker.

operations/reviews.csv and operations/issue_tracker.csv hold human work: filled rows are never lost.
"""
from __future__ import annotations

import math
import random
from collections import defaultdict

from .common import read_csv, write_csv

VALID = {"confirmed", "false_positive", "needs_investigation"}
REVIEW_FIELDS = ["issue_id", "rule", "issue_type", "name", "lat", "lon", "evidence", "osm_url",
                 "verification_status", "reviewer", "reviewed_at", "evidence_source", "note"]
TRACKER_FIELDS = ["ticket_id", "issue_id", "priority", "severity", "confidence", "issue_type", "name",
                  "lat", "lon", "verification_status", "workflow_status", "assigned_team", "owner",
                  "opened_at", "closed_at", "resolution_note"]


def wilson(k: int, n: int, z: float = 1.96):
    if n == 0:
        return ("", "")
    p = k / n
    mid = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    scale = 1 + z * z / n
    return (round(max(0, (mid - half) / scale), 3), round(min(1, (mid + half) / scale), 3))


def sync_reviews(cfg: dict, issues: list[dict]) -> list[dict]:
    path = cfg["_root"] / "operations" / "reviews.csv"
    done = [r for r in read_csv(path) if any((r.get(k) or "").strip()
            for k in ("verification_status", "reviewer", "note"))]
    for r in done:
        status = (r.get("verification_status") or "").strip().lower()
        if status and status not in VALID:
            raise ValueError(f"{r['issue_id']}: verification_status must be one of {sorted(VALID)}")
        r["verification_status"] = status
    seen = {r["issue_id"] for r in done}
    groups = defaultdict(list)
    for i in issues:
        groups[(i["rule"], i["issue_type"])].append(i)
    rng = random.Random(cfg["review"]["seed"])
    queue = list(done)
    for key in sorted(groups):
        pool = sorted(groups[key], key=lambda i: i["issue_id"])
        # Fixed draw from ALL candidates, so the sample does not drift as reviews come in.
        sample = rng.sample(pool, min(len(pool), cfg["review"]["sample_per_type"]))
        queue += [i for i in sample if i["issue_id"] not in seen]
    write_csv(path, queue, REVIEW_FIELDS)
    return queue


def precision_table(reviews: list[dict]) -> list[dict]:
    counts = defaultdict(lambda: defaultdict(int))
    for r in reviews:
        counts[(r["rule"], r["issue_type"])][r.get("verification_status") or "not_reviewed"] += 1
    rows = []
    for (rule, kind), c in sorted(counts.items()):
        tp, fp = c["confirmed"], c["false_positive"]
        low, high = wilson(tp, tp + fp)
        rows.append({"rule": rule, "issue_type": kind, "sampled": sum(c.values()), "confirmed": tp,
                     "false_positive": fp, "needs_investigation": c["needs_investigation"],
                     "not_reviewed": c["not_reviewed"],
                     "precision": round(tp / (tp + fp), 3) if tp + fp else "",
                     "ci95_low": low, "ci95_high": high})
    return rows


def sync_tracker(cfg: dict, issues: list[dict], reviews: list[dict]) -> list[dict]:
    path = cfg["_root"] / "operations" / "issue_tracker.csv"
    tracker = {t["issue_id"]: t for t in read_csv(path)}
    by_id = {i["issue_id"]: i for i in issues}
    number = max([int(t["ticket_id"].split("-")[1]) for t in tracker.values()], default=0)
    for r in sorted(reviews, key=lambda r: r["issue_id"]):
        status, issue = r.get("verification_status"), by_id.get(r["issue_id"])
        if r["issue_id"] in tracker:
            tracker[r["issue_id"]]["verification_status"] = status
        elif issue and status in ("confirmed", "needs_investigation"):
            number += 1
            tracker[r["issue_id"]] = {**issue, "ticket_id": f"MAP-{number:03d}",
                                      "verification_status": status,
                                      "workflow_status": "Prioritized" if status == "confirmed" else "Validating",
                                      "opened_at": r.get("reviewed_at", "")}
    rows = sorted(tracker.values(), key=lambda t: t["ticket_id"])
    write_csv(path, rows, TRACKER_FIELDS)
    return rows


def run(cfg: dict, issues: list[dict]):
    reviews = sync_reviews(cfg, issues)
    table = precision_table(reviews)
    write_csv(cfg["_root"] / "data" / "processed" / "precision_by_rule.csv", table,
              list(table[0]) if table else ["rule"])
    return reviews, table, sync_tracker(cfg, issues, reviews)
