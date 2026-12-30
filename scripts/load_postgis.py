"""Load processed outputs into PostGIS.  python -m scripts.load_postgis --dsn "..." """
import argparse
import json

import psycopg2
from psycopg2.extras import execute_values
from shapely.geometry import mapping

from .common import Data, drivable, load_config, read_csv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dsn", default="host=localhost port=5432 dbname=smartmap user=smartmap password=smartmap")
    args = ap.parse_args()
    cfg = load_config()
    data, root = Data(cfg), cfg["_root"]
    geom = "ST_Transform(ST_SetSRID(ST_GeomFromGeoJSON(%s),4326),32648)"
    with psycopg2.connect(args.dsn) as conn, conn.cursor() as cur:
        conn.set_client_encoding("UTF8")
        cur.execute((root / "database" / "schema.sql").read_text(encoding="utf-8"))
        execute_values(cur, "INSERT INTO pois VALUES %s",
                       [(o["id"], o["p"].get("name"), o["p"].get("amenity") or o["p"].get("shop"),
                         json.dumps(mapping(o["geom"]))) for o in data.pois],
                       template=f"(%s,%s,%s,{geom})")
        execute_values(cur, "INSERT INTO roads VALUES %s",
                       [(o["id"], o["p"].get("name"), o["p"].get("highway"), drivable(o["p"]),
                         json.dumps(mapping(o["geom"]))) for o in data.roads],
                       template=f"(%s,%s,%s,%s,{geom})")
        issues = read_csv(root / "data" / "processed" / "issues.csv")
        execute_values(cur, "INSERT INTO quality_issues VALUES %s",
                       [(i["issue_id"], i["rule"], i["issue_type"], i["osm_id"], i["severity"],
                         i["confidence"], i["priority"], i["evidence"], i["lon"], i["lat"]) for i in issues],
                       template="(%s,%s,%s,%s,%s,%s,%s,%s,ST_Transform(ST_SetSRID(ST_MakePoint(%s,%s),4326),32648))")
    print(f"Loaded {len(data.pois)} POIs, {len(data.roads)} roads, {len(issues)} issues")


if __name__ == "__main__":
    main()
