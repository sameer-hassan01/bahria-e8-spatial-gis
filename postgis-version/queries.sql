-- ============================================================
-- ADBMS Semester Project: spatial SQL queries (run after schema.sql)
-- Screenshot each result grid in pgAdmin for the report.
-- ============================================================

-- Query 1: List all stored points with Well-Known Text (WKT) geometry
SELECT point_code, label, point_type, latitude, longitude, ST_AsText(geom) AS wkt_geometry
FROM department_points
ORDER BY point_id;

-- Query 2: Real-world distance (meters) between two department points
SELECT
    a.label AS from_point,
    b.label AS to_point,
    ROUND(ST_Distance(a.geom::geography, b.geom::geography)::NUMERIC, 2) AS distance_meters
FROM department_points a, department_points b
WHERE a.point_code = 'E01' AND b.point_code = 'C02';

-- Query 3: Building perimeter (meters) and footprint area (square meters)
SELECT
    building_name,
    ROUND(ST_Perimeter(geom::geography)::NUMERIC, 2) AS perimeter_meters,
    ROUND(ST_Area(geom::geography)::NUMERIC, 2)      AS footprint_area_sq_meters
FROM department_building_polygon;

-- Query 4: Which points lie on or within 2 meters of the building footprint
SELECT
    p.point_code,
    p.label,
    ST_DWithin(p.geom::geography, b.geom::geography, 2.0) AS is_on_or_inside_building
FROM department_points p
CROSS JOIN department_building_polygon b
ORDER BY p.point_id;

-- ---------- Extra queries (good for the viva) ----------

-- Query 5: Exact distance (meters) from each entrance to the building outline
SELECT
    p.point_code,
    p.label,
    ROUND(ST_Distance(p.geom::geography, ST_ExteriorRing(b.geom)::geography)::NUMERIC, 2) AS meters_from_wall
FROM department_points p
CROSS JOIN department_building_polygon b
WHERE p.point_type = 'entrance'
ORDER BY meters_from_wall;

-- Query 6: Polygon validity check, vertex count and centroid
SELECT
    ST_IsValid(geom)                    AS is_valid,
    ST_NPoints(geom) - 1                AS corner_count,
    ST_AsText(ST_Centroid(geom))        AS centroid_wkt
FROM department_building_polygon;

-- Query 7: Length of every wall (consecutive corner pairs) in meters
SELECT
    a.point_code || ' -> ' || b.point_code AS wall,
    ROUND(ST_Distance(a.geom::geography, b.geom::geography)::NUMERIC, 2) AS length_m
FROM department_points a
JOIN department_points b
  ON b.point_id = (
       SELECT COALESCE(MIN(point_id), (SELECT MIN(point_id) FROM department_points WHERE point_type = 'corner'))
       FROM department_points
       WHERE point_type = 'corner' AND point_id > a.point_id
     )
WHERE a.point_type = 'corner'
ORDER BY a.point_id;

-- Query 8: Nearest entrance to the main entrance E01 (KNN using the GiST index)
SELECT p.point_code, p.label,
       ROUND(ST_Distance(p.geom::geography, e.geom::geography)::NUMERIC, 2) AS distance_meters
FROM department_points p, (SELECT geom FROM department_points WHERE point_code = 'E01') e
WHERE p.point_type = 'entrance' AND p.point_code <> 'E01'
ORDER BY p.geom <-> e.geom
LIMIT 3;
