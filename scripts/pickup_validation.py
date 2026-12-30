"""Compare pickup-point scenarios per venue with a simulated motorbike route.

A: pin at venue centre, driver goes to the nearest road to that pin
B: mapped entrance (main preferred)
C: entrance/gate explicitly open to motorcycles
D: routable road point closest to the venue outline (geometric baseline, NOT field-verified)
"""
from __future__ import annotations

import math
import statistics

import networkx as nx
from shapely.geometry import LineString, Point

from .common import Data, RoadGraph, category, feature, write_csv, write_geojson

FIELDS = ["venue_id", "venue", "category", "scenario", "origins_reached", "median_route_m",
          "median_detour_ratio", "pin_to_road_m", "walk_gap_m", "walk_target"]


def candidates(venue: dict, data: Data):
    near = [e for e in data.entrances if e["m"].distance(venue["m"]) <= 10]
    near.sort(key=lambda e: (e["p"].get("entrance") != "main", e["id"]))
    found = {"A": venue["m"].centroid}
    if near:
        found["B"] = near[0]["m"]
    moto = [e for e in near if e["p"].get("motorcycle") in ("yes", "designated", "permissive")]
    if moto:
        found["C"] = moto[0]["m"]
    found["D"] = venue["m"].boundary
    target = (near[0]["m"], "entrance") if near else (venue["m"], "venue outline")
    return found, target


def run(data: Data, graph: RoadGraph):
    cfg = data.cfg["routing"]
    rows, shapes = [], []
    for venue in data.venues():
        centre = venue["m"].centroid
        trees = []
        for k in range(cfg["origin_count"]):
            angle = 2 * math.pi * k / cfg["origin_count"]
            start = graph.nearest_node(Point(centre.x + cfg["origin_radius_m"] * math.cos(angle),
                                             centre.y + cfg["origin_radius_m"] * math.sin(angle)))
            trees.append(nx.single_source_dijkstra(graph.g, start, weight="w"))
        found, (target, target_kind) = candidates(venue, data)
        snapped = {key: graph.snap(geom) for key, geom in found.items()}
        routes = {key: [graph.route(t, s) for t in trees] for key, s in snapped.items()}
        for key, snap in snapped.items():
            ok = [r for r in routes[key] if r]
            ratios = [r[0] / base[0] for r, base in zip(routes[key], routes["D"], strict=True) if r and base and base[0] > 1]
            rows.append({"venue_id": venue["id"], "venue": venue["p"]["name"],
                         "category": category(venue["p"]), "scenario": key, "origins_reached": len(ok),
                         "median_route_m": round(statistics.median(r[0] for r in ok)) if ok else "",
                         "median_detour_ratio": round(statistics.median(ratios), 3) if ratios else "",
                         "pin_to_road_m": round(snap[2], 1), "walk_gap_m": round(snap[1].distance(target), 1),
                         "walk_target": target_kind})
            props = {"venue_id": venue["id"], "venue": venue["p"]["name"], "scenario": key}
            shapes.append(feature(data.lonlat(snap[1]), {**props, "kind": "pickup_point"}))
        # Draw one comparable pair: the origin where A and D differ the most.
        pairs = [(abs(a[0] - b[0]), i) for i, (a, b) in enumerate(zip(routes["A"], routes["D"], strict=True)) if a and b]
        if pairs:
            i = max(pairs)[1]
            for key in ("A", "D"):
                coords = routes[key][i][1]
                if len(coords) > 1:
                    shapes.append(feature(data.lonlat(LineString(coords)),
                                          {"venue_id": venue["id"], "venue": venue["p"]["name"],
                                           "scenario": key, "kind": "route"}))
    processed = data.cfg["_root"] / "data" / "processed"
    write_csv(processed / "pickup_analysis.csv", rows, FIELDS)
    write_geojson(processed / "pickup_scenarios.geojson", shapes)
    return rows
