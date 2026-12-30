-- Geometry is stored in EPSG:32648 (metres), so distances need no casts and use the GiST index.
-- Re-running drops these tables. Human review data lives in operations/*.csv, not here.
CREATE EXTENSION IF NOT EXISTS postgis;
DROP TABLE IF EXISTS pois, roads, quality_issues;
CREATE TABLE pois (poi_id text PRIMARY KEY, name text, category text, geom geometry(Geometry,32648) NOT NULL);
CREATE TABLE roads (road_id text PRIMARY KEY, name text, highway text, motorbike_ok boolean,
                    geom geometry(Geometry,32648) NOT NULL);
CREATE TABLE quality_issues (issue_id text PRIMARY KEY, rule text, issue_type text, osm_id text,
                             severity text, confidence text, priority text, evidence text,
                             geom geometry(Point,32648));
CREATE INDEX ON pois USING gist (geom);
CREATE INDEX ON roads USING gist (geom);
CREATE INDEX ON quality_issues USING gist (geom);
