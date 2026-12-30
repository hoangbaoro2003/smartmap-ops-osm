"""Shared IO, geometry and road-graph helpers."""
from __future__ import annotations

import csv
import json
import unicodedata
from pathlib import Path

import networkx as nx
import yaml
from pyproj import Transformer
from shapely import transform
from shapely.geometry import LineString, Point, box, mapping, shape
from shapely.ops import nearest_points
from shapely.strtree import STRtree

ROOT = Path(__file__).resolve().parents[1]
# Ways a motorbike should not be routed on (motorway: motorbikes are banned on VN expressways).
NOT_DRIVABLE = {"footway", "steps", "path", "pedestrian", "cycleway", "bridleway", "corridor",
                "platform", "construction", "proposed", "motorway", "motorway_link",
                "elevator", "raceway", "bus_stop", "services", "rest_area"}


def load_config(path=None) -> dict:
    path = Path(path or ROOT / "config" / "area.yaml").resolve()
    cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
    cfg["_root"] = path.parents[1]
    return cfg


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8-sig", newline="") as f:
        sample = f.read(2048)
        f.seek(0)
        delimiter = ";" if sample.split("\n")[0].count(";") > sample.split("\n")[0].count(",") else ","
        return list(csv.DictReader(f, delimiter=delimiter))


def write_geojson(path: Path, features: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                               ensure_ascii=False), encoding="utf-8")


def feature(geom, props: dict) -> dict:
    return {"type": "Feature", "geometry": mapping(geom), "properties": props}


def norm(text: str) -> str:
    text = unicodedata.normalize("NFD", (text or "").lower().replace("đ", "d"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join("".join(c if c.isalnum() else " " for c in text).split())


class Data:
    """Loads one snapshot. `geom` is WGS84, `m` is projected in metres."""

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.dir = cfg["_root"] / cfg["data_dir"]
        self.fwd = Transformer.from_crs("EPSG:4326", cfg["crs_metric"], always_xy=True).transform
        self.inv = Transformer.from_crs(cfg["crs_metric"], "EPSG:4326", always_xy=True).transform
        self.bbox = box(*cfg["bbox"])
        self.pois = [o for o in self._load("pois.geojson") if o["geom"].intersects(self.bbox)]
        self.roads = self._load("roads.geojson")
        self.entrances = self._load("entrances.geojson", required=False) + self._survey()
        path = self.dir / "restrictions.json"
        self.restrictions = json.loads(path.read_text(encoding="utf-8"))["elements"] if path.exists() else []

    def _load(self, name: str, required: bool = True) -> list[dict]:
        path = self.dir / name
        if not path.exists():
            if required:
                raise FileNotFoundError(f"Missing input: {path}")
            return []
        out = []
        for f in json.loads(path.read_text(encoding="utf-8"))["features"]:
            if not f.get("geometry"):
                continue
            geom = shape(f["geometry"])
            if geom.is_empty:
                continue
            if not geom.is_valid:
                geom = geom.buffer(0)
            props = f.get("properties") or {}
            oid = str(props.get("@id") or f.get("id") or "")
            out.append({"id": oid, "p": props, "geom": geom, "m": transform(geom, self.fwd, interleaved=False)})
        return out

    def _survey(self) -> list[dict]:
        """Entrances observed in person (data/survey), kept separate from OSM data."""
        out = []
        rows = read_csv(self.cfg["_root"] / "data" / "survey" / "entrances_field.csv")
        for i, r in enumerate(rows, 1):
            if not (r.get("lat") or "").strip():
                continue
            if not (r.get("surveyed_at") or "").strip():
                raise ValueError(f"Survey row {i}: surveyed_at is required")
            geom = Point(float(r["lon"]), float(r["lat"]))
            props = {"entrance": r.get("entrance_type") or "yes", "motorcycle": r.get("motorcycle", ""),
                     "source": "field_survey"}
            out.append({"id": f"survey/{i}", "p": props, "geom": geom, "m": transform(geom, self.fwd, interleaved=False)})
        return out

    def lonlat(self, geom_m):
        return transform(geom_m, self.inv, interleaved=False)

    def venues(self) -> list[dict]:
        wanted = set(self.cfg["venue_categories"])
        return [o for o in self.pois
                if o["geom"].geom_type in ("Polygon", "MultiPolygon") and o["p"].get("name")
                and category(o["p"]) in wanted]


def category(p: dict) -> str:
    return p.get("amenity") or p.get("shop") or ""


def drivable(p: dict) -> bool:
    if p.get("highway") in NOT_DRIVABLE or p.get("area") == "yes":
        return False
    moto = p.get("motorcycle")
    if moto == "no":
        return False
    if moto in ("yes", "designated", "permissive"):
        return True
    vehicle = p.get("motor_vehicle") or p.get("vehicle") or p.get("access")
    return vehicle not in ("no", "private")


class RoadGraph:
    """Directed motorbike graph. OSM ways that connect share identical vertices."""

    def __init__(self, data: Data):
        self.g = nx.DiGraph()
        segments = []
        for road in data.roads:
            p = road["p"]
            if road["geom"].geom_type != "LineString" or not drivable(p):
                continue
            keys = [(round(x, 7), round(y, 7)) for x, y in road["geom"].coords]
            xy = list(road["m"].coords)
            oneway = p.get("oneway:motorcycle") or p.get("oneway")
            if oneway is None and p.get("junction") == "roundabout":
                oneway = "yes"
            for i in range(len(keys) - 1):
                u, v, a, b = keys[i], keys[i + 1], xy[i], xy[i + 1]
                length = Point(a).distance(Point(b))
                self.g.add_node(u, xy=a)
                self.g.add_node(v, xy=b)
                if oneway != "-1":
                    self.g.add_edge(u, v, w=length)
                if oneway not in ("yes", "true", "1"):
                    self.g.add_edge(v, u, w=length)
                segments.append((u, v, LineString([a, b])))
        if not segments:
            raise ValueError("No drivable roads in input")
        # Snap only to the main strongly connected network, so every snapped point is routable.
        main = max(nx.strongly_connected_components(self.g), key=len)
        self.main_share = len(main) / self.g.number_of_nodes()
        self.segments = [s for s in segments if s[0] in main and s[1] in main]
        self.tree = STRtree([s[2] for s in self.segments])
        self.main = list(main)
        self.node_tree = STRtree([Point(self.g.nodes[n]["xy"]) for n in self.main])

    def snap(self, geom_m):
        """Nearest point on the network to a geometry: (segment index, point, distance)."""
        idx = int(self.tree.nearest(geom_m))
        line = self.segments[idx][2]
        pt = nearest_points(line, geom_m)[0]
        return idx, pt, pt.distance(geom_m)

    def nearest_node(self, point_m):
        return self.main[int(self.node_tree.nearest(point_m))]

    def route(self, tree, target):
        """Shortest (length, coords) from a single-source Dijkstra result to a snapped point."""
        dist, paths = tree
        idx, pt, _ = target
        u, v, line = self.segments[idx]
        options = []
        for start, end in ((u, v), (v, u)):
            if self.g.has_edge(start, end) and start in dist:
                along = Point(self.g.nodes[start]["xy"]).distance(pt)
                coords = [self.g.nodes[n]["xy"] for n in paths[start]] + [(pt.x, pt.y)]
                options.append((dist[start] + along, coords))
        return min(options, key=lambda o: o[0]) if options else None
