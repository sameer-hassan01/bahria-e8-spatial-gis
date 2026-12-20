-- ============================================================
-- ADBMS Semester Project: spatial SQL queries for PostgreSQL + PostGIS (run after schema.sql)
-- Screenshot each result in pgAdmin 4 for the report.
-- Casting geom::geography gives real-world metres / m² on the WGS 84 ellipsoid.
-- ============================================================

-- Query 1: List all stored points with Well-Known Text (WKT) geometry
SELECT point_code, label, point_type, latitude, longitude, ST_AsText(geom) AS wkt_geometry
FROM department_points
ORDER BY point_id;

-- Query 2: Real-world distance (metres) between two department points
SELECT
    a.label AS from_point,
    b.label AS to_point,
    ROUND(ST_Distance(a.geom::geography, b.geom::geography)::NUMERIC, 2) AS distance_meters
FROM department_points a, department_points b
WHERE a.point_code = 'E01' AND b.point_code = 'C02';

-- Query 3: Building perimeter (metres) and footprint area (square metres)
SELECT
    building_name,
    ROUND(ST_Perimeter(geom::geography)::NUMERIC, 2) AS perimeter_meters,
    ROUND(ST_Area(geom::geography)::NUMERIC, 2)      AS footprint_area_sq_meters
FROM department_building_polygon;

-- Query 4: Which points lie on or within 2 metres of the building footprint
SELECT
    p.point_code,
    p.label,
    ST_DWithin(p.geom::geography, b.geom::geography, 2.0) AS is_on_or_inside_building
FROM department_points p
CROSS JOIN department_building_polygon b
ORDER BY p.point_id;

-- ---------- Extra queries (good for the viva) ----------

-- Query 5: Exact distance (metres) from each entrance to the building's outer wall
SELECT
    p.point_code,
    p.label,
    ROUND(ST_Distance(p.geom::geography, ST_ExteriorRing(b.geom)::geography)::NUMERIC, 2) AS meters_from_wall,
    CASE WHEN ST_Intersects(p.geom, b.geom) THEN 'inside' ELSE 'outside' END AS position
FROM department_points p
CROSS JOIN department_building_polygon b
WHERE p.point_type = 'entrance'
ORDER BY meters_from_wall;

-- Query 6: Polygon validity, corner count and centroid
SELECT
    ST_IsValid(geom)              AS is_valid,
    ST_NPoints(geom) - 1          AS corner_count,
    GeometryType(geom)            AS shape_type,
    ST_AsText(ST_Centroid(geom))  AS centroid_wkt
FROM department_building_polygon;

-- Query 7: Length of every wall (each corner to the next, last wraps to first)
WITH c AS (
    SELECT point_id, point_code, geom,
           LEAD(point_code) OVER w AS next_code,
           LEAD(geom)       OVER w AS next_geom,
           FIRST_VALUE(point_code) OVER w AS first_code,
           FIRST_VALUE(geom)       OVER w AS first_geom
    FROM department_points
    WHERE point_type = 'corner'
    WINDOW w AS (ORDER BY point_id ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
)
SELECT point_code || ' -> ' || COALESCE(next_code, first_code) AS wall,
       ROUND(ST_Distance(geom::geography, COALESCE(next_geom, first_geom)::geography)::NUMERIC, 2) AS length_m
FROM c
ORDER BY point_id;

-- Query 8: Nearest-neighbour (KNN) search using the GiST index: 3 entrances closest to E01
SELECT p.point_code, p.label,
       ROUND(ST_Distance(p.geom::geography, e.geom::geography)::NUMERIC, 2) AS distance_meters
FROM department_points p,
     (SELECT geom FROM department_points WHERE point_code = 'E01') e
WHERE p.point_type = 'entrance' AND p.point_code <> 'E01'
ORDER BY p.geom <-> e.geom
LIMIT 3;

-- Query 9: Radius search: every point within 25 m of the building's centre
SELECT p.point_code, p.label,
       ROUND(ST_Distance(p.geom::geography, ST_Centroid(b.geom)::geography)::NUMERIC, 2) AS meters_from_centre
FROM department_points p
CROSS JOIN department_building_polygon b
WHERE ST_DWithin(p.geom::geography, ST_Centroid(b.geom)::geography, 25)
ORDER BY meters_from_centre;

-- Query 10: Spatial (GiST) indexes in the database (proof they exist)
SELECT tablename, indexname, indexdef
FROM pg_indexes
WHERE indexdef ILIKE '%gist%'
ORDER BY tablename, indexname;

-- Query 11: The building's own coordinates (centre point + every corner as text)
SELECT building_name, corner_count, centroid_latitude, centroid_longitude, wkt_coordinates
FROM department_building_polygon;
