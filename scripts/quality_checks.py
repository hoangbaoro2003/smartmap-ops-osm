"""Rules M1-M8. Output is a list of CANDIDATES, never confirmed errors."""
from __future__ import annotations

import datetime as dt
import hashlib
import re
from difflib import SequenceMatcher

from shapely import transform
from shapely.geometry import Point
from shapely.strtree import STRtree

from .common import Data, RoadGraph, category, drivable, norm, write_csv, write_geojson, feature

FIELDS = ["issue_id", "rule", "issue_type", "osm_id", "name", "lat", "lon", "severity",
          "confidence", "priority", "evidence", "suggested_action", "assigned_team", "osm_url"]
LOW_NAME_NEED = {"parking", "motorcycle_parking", "bicycle_parking", "atm", "fuel", "toilets",
                 "bench", "waste_basket", "vending_machine", "parking_entrance", "shelter"}
# keyword at START of normalised name -> accepted amenity/shop values
NAME_CATEGORY = [(r"^(nha thuoc|pharmacity)\b", {"pharmacy", "chemist"}),
                 (r"^benh vien\b", {"hospital", "clinic"}),
                 (r"^(truong tieu hoc|truong thcs|truong thpt)\b", {"school"}),
                 (r"^ngan hang\b", {"bank", "atm"})]
MAJOR = {"trunk", "primary", "secondary", "tertiary"}


def priority(severity: str, confidence: str) -> str:
    score = {"High": 3, "Medium": 2, "Low": 1}
    total = score[severity] + score[confidence]
    return "P1" if total >= 5 else "P2" if total == 4 else "P3"


class Issues(list):
    def __init__(self, data: Data):
        super().__init__()
        self.data = data

    def add(self, rule, kind, obj_id, name, point_m, severity, confidence, evidence, action,
            team="Map Operations"):
        # Stable ID: survives re-runs, so manual review decisions stay attached.
        digest = hashlib.sha1(f"{rule}|{kind}|{obj_id}".encode()).hexdigest()[:8].upper()
        issue_id = f"{rule}-{digest}"
        if any(i["issue_id"] == issue_id for i in self):
            return
        ll = self.data.lonlat(point_m)
        if not self.data.bbox.covers(ll):
            return
        url = "https://www.openstreetmap.org/" + obj_id.split("+")[0] if "/" in obj_id else ""
        self.append(dict(zip(FIELDS, [issue_id, rule, kind, obj_id, name, round(ll.y, 6),
                    round(ll.x, 6), severity, confidence, priority(severity, confidence),
                    evidence, action, team, url], strict=True)))


def m1_attributes(d: Data, out: Issues):
    for o in d.pois:
        p, cat = o["p"], category(o["p"])
        pt = o["m"].representative_point()
        name = (p.get("name") or "").strip()
        if not name:
            low = cat in LOW_NAME_NEED
            out.add("M1", "poi_missing_name", o["id"], "", pt, "Low" if low else "Medium",
                    "Low" if low else "Medium", f"category={cat}, no name tag",
                    "Verify on the ground or imagery; add name only from an allowed source")
            continue
        for pattern, accepted in NAME_CATEGORY:
            if re.search(pattern, norm(name)) and p.get("amenity") not in accepted \
                    and p.get("shop") not in accepted:
                out.add("M1", "category_mismatch", o["id"], name, pt, "Medium", "Medium",
                        f"name suggests {sorted(accepted)}, tagged {cat}",
                        "Check real use, then fix tag or name")


def m2_duplicates(d: Data, out: Issues):
    named = [o for o in d.pois if o["p"].get("name")]
    pts = [o["m"].representative_point() for o in named]
    tree, limit = STRtree(pts), d.cfg["thresholds"]["duplicate_m"]
    for i, a in enumerate(named):
        for j in tree.query(pts[i], predicate="dwithin", distance=limit):
            if j <= i:
                continue
            b = named[int(j)]
            ratio = SequenceMatcher(None, norm(a["p"]["name"]), norm(b["p"]["name"])).ratio()
            if ratio < 0.9 or category(a["p"]) != category(b["p"]):
                continue
            gap = pts[i].distance(pts[int(j)])
            out.add("M2", "suspected_duplicate", "+".join(sorted([a["id"], b["id"]])), a["p"]["name"],
                    pts[i], "High" if gap < 15 else "Medium", "Medium",
                    f"same category, name similarity {ratio:.2f}, {gap:.0f} m apart",
                    "Compare both records; branches or two ATMs can be legitimate")


def m3_m7_access(d: Data, graph: RoadGraph, out: Issues):
    limit = d.cfg["thresholds"]["far_from_road_m"]
    venue_ids = {v["id"] for v in d.venues()}
    for o in d.pois:
        if o["id"] in venue_ids:
            pin = o["m"].centroid
            gap = graph.snap(pin)[2]
            if gap > limit:
                out.add("M7", "centre_pin_far_from_road", o["id"], o["p"]["name"], pin, "High", "Medium",
                        f"venue centre is {gap:.0f} m from the nearest routable road",
                        "Define a pickup point at a verified entrance", "Product")
        else:
            gap = graph.snap(o["m"])[2]
            if gap > limit:
                out.add("M3", "poi_far_from_road", o["id"], o["p"].get("name", ""),
                        o["m"].representative_point(), "Medium", "Low",
                        f"{gap:.0f} m from the nearest routable road",
                        "Check for a missing alley/service road or a misplaced POI")


def m4_entrances(d: Data, graph: RoadGraph, out: Issues):
    for v in d.venues():
        near = [e for e in d.entrances if e["m"].distance(v["m"]) <= 10]
        if not near:
            out.add("M4", "no_entrance_evidence", v["id"], v["p"]["name"], v["m"].centroid,
                    "Medium", "Low", "no entrance/gate mapped within 10 m of the venue outline",
                    "Survey entrances (missing data is not proof of a map error)")
        for e in near:
            gap = graph.snap(e["m"])[2]
            if gap > d.cfg["thresholds"]["far_from_road_m"]:
                out.add("M4", "entrance_not_connected", e["id"], v["p"]["name"], e["m"], "High",
                        "Medium", f"entrance is {gap:.0f} m from a routable road",
                        "Check for a missing internal road")


def m5_roads(d: Data, out: Issues):
    roads = [r for r in d.roads if r["geom"].geom_type == "LineString" and drivable(r["p"])]
    use, points, owner = {}, [], []
    for i, r in enumerate(roads):
        for x, y in r["m"].coords:
            use.setdefault((x, y), set()).add(i)
            points.append(Point(x, y))
            owner.append(i)
    tree, limit = STRtree(points), d.cfg["thresholds"]["near_miss_m"]
    level = lambda r: (r["p"].get("layer", "0"), "bridge" in r["p"], "tunnel" in r["p"])
    for i, r in enumerate(roads):
        p = r["p"]
        if p.get("highway") in MAJOR and not (p.get("name") or p.get("ref")):
            out.add("M5", "major_road_missing_name", r["id"], "", r["m"].interpolate(0.5, normalized=True),
                    "Medium", "Medium", f"highway={p['highway']} without name/ref", "Verify road name")
        for end in (r["m"].coords[0], r["m"].coords[-1]):
            if len(use[end]) > 1 or p.get("noexit") == "yes":
                continue
            here = Point(end)
            gaps = [(here.distance(points[j]), roads[owner[j]]) for j in
                    tree.query(here, predicate="dwithin", distance=limit) if owner[j] != i]
            gaps = [(g, o) for g, o in gaps if level(o) == level(r)]
            if gaps:
                gap, other = min(gaps, key=lambda t: t[0])
                out.add("M5", "road_near_miss", f"{r['id']}", p.get("name", ""), here,
                        "High" if gap < 5 else "Medium", "Low",
                        f"open end {gap:.1f} m from {other['id']}",
                        "Check imagery: missing connection, or a real wall/gate", "Map Operations")


def m6_restrictions(d: Data, out: Issues):
    near = d.cfg["thresholds"]["venue_service_m"]
    services = [r for r in d.roads if r["p"].get("highway") == "service"
                and not any(k in r["p"] for k in ("access", "motorcycle", "vehicle", "motor_vehicle"))]
    for v in d.venues():
        hits = [r for r in services if r["m"].distance(v["m"]) <= near]
        if hits:
            out.add("M6", "access_unknown_near_venue", v["id"], v["p"]["name"], v["m"].centroid,
                    "Medium", "Low", f"{len(hits)} service road(s) within {near} m have no access tags",
                    "Confirm whether motorbikes may enter")
    for el in d.restrictions:
        if el.get("type") != "relation":
            continue
        roles = [m["role"] for m in el.get("members", [])]
        problems = [f"{r} x{roles.count(r)}" for r in ("from", "to") if roles.count(r) != 1]
        if "via" not in roles:
            problems.append("no via")
        if not any(k.startswith("restriction") for k in el.get("tags", {})):
            problems.append("no restriction tag")
        lat, lon = el.get("lat"), el.get("lon")
        if problems and lat is not None:
            out.add("M6", "invalid_turn_restriction", f"relation/{el['id']}", "",
                    transform(Point(lon, lat), d.fwd, interleaved=False), "High", "High", "; ".join(problems),
                    "Fix relation members/tags", "Map Operations")


def m8_stale(d: Data, out: Issues, today: dt.date | None = None):
    today = today or dt.date.today()
    years = d.cfg["thresholds"]["stale_years"]
    for v in d.venues():
        stamp = v["p"].get("@timestamp")
        if stamp and (today - dt.date.fromisoformat(stamp[:10])).days > 365 * years:
            out.add("M8", "not_edited_recently", v["id"], v["p"]["name"], v["m"].centroid, "Low", "Low",
                    f"last edit {stamp[:10]} (age is a review signal, not an error)", "Re-verify attributes")


def coverage(d: Data) -> list[dict]:
    """State explicitly which rules could not be evaluated, so '0 issues' is not misread."""
    def row(rule, ok, why):
        return {"rule": rule, "status": "evaluated" if ok else "not_evaluated", "note": "" if ok else why}
    return [row("M1", True, ""), row("M2", True, ""), row("M3", True, ""),
            row("M4", bool(d.entrances), "no entrance data: only reports missing evidence"),
            row("M5", True, ""),
            row("M6", bool(d.restrictions), "no restriction relations: only service-road access checked"),
            row("M7", True, ""),
            row("M8", any("@timestamp" in o["p"] for o in d.pois), "input has no edit timestamps")]


def run(d: Data, graph: RoadGraph) -> list[dict]:
    out = Issues(d)
    m1_attributes(d, out)
    m2_duplicates(d, out)
    m3_m7_access(d, graph, out)
    m4_entrances(d, graph, out)
    m5_roads(d, out)
    m6_restrictions(d, out)
    m8_stale(d, out)
    out.sort(key=lambda i: (i["priority"], i["rule"], i["issue_id"]))
    processed = d.cfg["_root"] / "data" / "processed"
    write_csv(processed / "issues.csv", out, FIELDS)
    write_geojson(processed / "issues.geojson",
                  [feature(Point(i["lon"], i["lat"]), i) for i in out])
    write_csv(processed / "rule_coverage.csv", coverage(d), ["rule", "status", "note"])
    return list(out)
