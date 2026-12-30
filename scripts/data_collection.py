"""Download ONE consistent OSM snapshot and split it into the pipeline's input files.

python -m scripts.data_collection                       -> data/snapshots/YYYYMMDD/
python -m scripts.data_collection --from-file a.json b.json c.json  -> convert manual exports
python -m scripts.data_collection --print-query         -> print the queries (paste into overpass-turbo.eu)
Never overwrites data/raw. Point config `data_dir` at the new folder to use it.
"""
import argparse
import datetime as dt
import json
import time

import requests

from .common import load_config, write_geojson

MIRRORS = ["https://overpass-api.de/api/interpreter",
           "https://overpass.kumi.systems/api/interpreter",
           "https://overpass.private.coffee/api/interpreter"]
RETRY_STATUS = {429, 502, 503, 504}
AREA_WAYS = ("amenity", "shop", "building")


def build_queries(bbox):
    """Three small queries are far less likely to time out than one big one."""
    w, s, e, n = bbox
    head = f"[out:json][timeout:120][bbox:{s},{w},{n},{e}];"
    tail = "out meta; >; out meta qt;"
    return {"pois": f"{head}(nwr[amenity];nwr[shop];);{tail}",
            "roads": f"{head}way[highway];{tail}",
            "access": f'{head}(node[entrance];node[barrier~"^(gate|lift_gate)$"];relation[type=restriction];);{tail}'}


def fetch(query, rounds=3, pause=(10, 30, 60), post=requests.post, sleep=time.sleep):
    """Try every mirror, several rounds, backing off. Raises with a readable summary."""
    problems = []
    for attempt in range(rounds):
        for url in MIRRORS:
            try:
                res = post(url, data={"data": query}, timeout=200,
                           headers={"User-Agent": "smartmap-ops-portfolio"})
                if res.status_code in RETRY_STATUS:
                    problems.append(f"{url}: HTTP {res.status_code}")
                    continue
                res.raise_for_status()
                payload = res.json()
                if "remark" in payload:        # partial result (timeout / out of memory)
                    problems.append(f"{url}: {payload['remark'][:120]}")
                    continue
                return payload
            except (requests.RequestException, ValueError) as exc:
                problems.append(f"{url}: {type(exc).__name__}")
        if attempt < rounds - 1:
            print(f"All servers busy (round {attempt + 1}/{rounds}). Waiting {pause[attempt]} s...")
            sleep(pause[attempt])
    raise RuntimeError("Overpass unavailable after retries:\n  " + "\n  ".join(problems[-6:]) +
                       "\nTry later, or use: python -m scripts.data_collection --print-query, "
                       "run it on overpass-turbo.eu, export 'raw OSM data' and pass --from-file.")


def merge(payloads):
    """Combine responses; keep the copy of an element that carries tags."""
    merged = {}
    for payload in payloads:
        for el in payload["elements"]:
            key = (el["type"], el["id"])
            if key not in merged or (el.get("tags") and not merged[key].get("tags")):
                merged[key] = el
    return list(merged.values())


def convert(elements):
    """Overpass JSON -> (pois, roads, entrances, restrictions). Multipolygon POIs are skipped."""
    nodes = {e["id"]: (e["lon"], e["lat"]) for e in elements if e["type"] == "node"}
    ways = {e["id"]: e for e in elements if e["type"] == "way"}
    pois, roads, entrances, restrictions, seen = [], [], [], [], set()

    def feat(el, kind, coords):
        props = {"@id": f"{el['type']}/{el['id']}", **el.get("tags", {})}
        if "timestamp" in el:
            props["@timestamp"] = el["timestamp"]
        return {"type": "Feature", "properties": props,
                "geometry": {"type": kind, "coordinates": coords}}

    for el in elements:
        tags, key = el.get("tags", {}), (el["type"], el["id"])
        if not tags or key in seen:
            continue
        seen.add(key)
        is_poi = "amenity" in tags or "shop" in tags
        if el["type"] == "node":
            xy = list(nodes[el["id"]])
            if "entrance" in tags or tags.get("barrier") in ("gate", "lift_gate") \
                    or tags.get("amenity") == "parking_entrance":
                entrances.append(feat(el, "Point", xy))
            if is_poi:
                pois.append(feat(el, "Point", xy))
        elif el["type"] == "way":
            line = [list(nodes[i]) for i in el.get("nodes", []) if i in nodes]
            if len(line) < 2:
                continue
            if "highway" in tags:
                roads.append(feat(el, "LineString", line))
            if is_poi and any(k in tags for k in AREA_WAYS) and len(line) >= 4 and line[0] == line[-1]:
                pois.append(feat(el, "Polygon", [line]))
        elif tags.get("type") == "restriction":
            via = next((m for m in el.get("members", []) if m["role"] == "via"), None)
            ref = via and (nodes.get(via["ref"]) if via["type"] == "node" else
                           nodes.get(next(iter(ways.get(via["ref"], {}).get("nodes", [])), None)))
            restrictions.append({**el, **({"lon": ref[0], "lat": ref[1]} if ref else {})})
    return pois, roads, entrances, restrictions


def save(elements, out):
    out.mkdir(parents=True, exist_ok=True)
    (out / "overpass_raw.json").write_text(json.dumps({"elements": elements}, ensure_ascii=False), encoding="utf-8")
    pois, roads, entrances, restrictions = convert(elements)
    for name, rows in (("pois", pois), ("roads", roads), ("entrances", entrances)):
        write_geojson(out / f"{name}.geojson", rows)
    (out / "restrictions.json").write_text(json.dumps({"elements": restrictions}, ensure_ascii=False),
                                           encoding="utf-8")
    print(f"{len(pois)} POIs, {len(roads)} roads, {len(entrances)} entrances, "
          f"{len(restrictions)} restrictions -> {out}")
    print(f"Next: set data_dir: data/snapshots/{out.name} in config/area.yaml")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-file", nargs="+", help="one or more Overpass JSON files saved manually")
    ap.add_argument("--print-query", action="store_true")
    args = ap.parse_args()
    cfg = load_config()
    queries = build_queries(cfg["bbox"])
    if args.print_query:
        for name, query in queries.items():
            print(f"--- {name} ---\n{query}\n")
        return
    if args.from_file:
        payloads = [json.loads(open(f, encoding="utf-8").read()) for f in args.from_file]
    else:
        payloads = []
        for name, query in queries.items():
            print(f"Downloading {name}...")
            payloads.append(fetch(query))
    out = cfg["_root"] / "data" / "snapshots" / f"{dt.date.today():%Y%m%d}"
    save(merge(payloads), out)


if __name__ == "__main__":
    main()
