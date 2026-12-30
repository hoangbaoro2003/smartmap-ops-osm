-- 1. Nearest motorbike road per POI (KNN, uses the spatial index)
SELECT p.poi_id, p.name, r.road_id, round(ST_Distance(p.geom, r.geom)::numeric,1) AS dist_m
FROM pois p
CROSS JOIN LATERAL (SELECT road_id, geom FROM roads WHERE motorbike_ok
                    ORDER BY geom <-> p.geom LIMIT 1) r
ORDER BY dist_m DESC LIMIT 20;

-- 2. Candidate backlog by rule and priority
SELECT rule, priority, count(*) FROM quality_issues GROUP BY 1,2 ORDER BY 1,2;

-- 3. 500 m grid cells with the most candidates
SELECT floor(ST_X(geom)/500) AS gx, floor(ST_Y(geom)/500) AS gy, count(*) AS candidates
FROM quality_issues GROUP BY 1,2 ORDER BY 3 DESC LIMIT 10;

-- 4. Name completeness by category
SELECT category, count(*) AS pois, round(100.0*count(name)/count(*),1) AS named_pct
FROM pois GROUP BY 1 HAVING count(*) >= 10 ORDER BY named_pct;
