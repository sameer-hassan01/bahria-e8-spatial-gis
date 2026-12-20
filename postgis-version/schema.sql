-- ============================================================
-- ADBMS Semester Project: Department Building, Bahria University E-8
-- DBMS: PostgreSQL 17 + PostGIS   |   CRS: WGS 84 (EPSG:4326)
-- Database: bu_e8_spatial  (create it first in pgAdmin, or: createdb -U postgres bu_e8_spatial)
-- Run in pgAdmin 4 Query Tool, or: psql -U postgres -d bu_e8_spatial -f schema.sql
-- Safe to re-run: drops and rebuilds both tables.
-- ============================================================

-- 1. Enable the PostGIS spatial extension
CREATE EXTENSION IF NOT EXISTS postgis;

DROP TABLE IF EXISTS department_building_polygon;
DROP TABLE IF EXISTS department_points;

-- 2. Table for the surveyed points (corners, entrances, landmarks)
--    Raw decimal coordinates are stored next to the native PostGIS geometry.
CREATE TABLE department_points (
    point_id     SERIAL PRIMARY KEY,
    point_code   VARCHAR(10)  UNIQUE NOT NULL,
    label        VARCHAR(100) NOT NULL,
    point_type   VARCHAR(20)  NOT NULL CHECK (point_type IN ('corner', 'entrance', 'landmark')),
    latitude     DOUBLE PRECISION NOT NULL,
    longitude    DOUBLE PRECISION NOT NULL,
    geom         GEOMETRY(Point, 4326) NOT NULL,
    recorded_at  TIMESTAMPTZ DEFAULT NOW()
);

-- 3. GiST spatial index for fast geospatial queries
CREATE INDEX idx_department_points_geom ON department_points USING GIST (geom);

-- 4. Collected coordinates (placed on satellite imagery, corners clockwise C01 -> C08)
--    NOTE: Google Maps shows (Latitude, Longitude); ST_MakePoint takes (Longitude, Latitude).
INSERT INTO department_points (point_code, label, point_type, latitude, longitude, geom) VALUES
('C01', 'gymnasium corner',                          'corner',   33.7156478, 73.0285531, ST_SetSRID(ST_MakePoint(73.0285531, 33.7156478), 4326)),
('C02', 'masjid corner',                             'corner',   33.7159023, 73.0290467, ST_SetSRID(ST_MakePoint(73.0290467, 33.7159023), 4326)),
('C03', 'nc corner',                                 'corner',   33.7157618, 73.0291486, ST_SetSRID(ST_MakePoint(73.0291486, 33.7157618), 4326)),
('C04', 'QuaidBlock corner',                         'corner',   33.7155475, 73.0292344, ST_SetSRID(ST_MakePoint(73.0292344, 33.7155475), 4326)),
('C05', 'entrance corner 1',                         'corner',   33.7155075, 73.0290547, ST_SetSRID(ST_MakePoint(73.0290547, 33.7155075), 4326)),
('C06', 'entrance corner 2',                         'corner',   33.7154674, 73.0289876, ST_SetSRID(ST_MakePoint(73.0289876, 33.7154674), 4326)),
('C07', 'bank corner',                               'corner',   33.7153514, 73.0288374, ST_SetSRID(ST_MakePoint(73.0288374, 33.7153514), 4326)),
('C08', 'tableTennis corner',                        'corner',   33.7155030, 73.0286551, ST_SetSRID(ST_MakePoint(73.0286551, 33.7155030), 4326)),
('E01', 'main entrance',                             'entrance', 33.7154784, 73.0290279, ST_SetSRID(ST_MakePoint(73.0290279, 33.7154784), 4326)),
('E02', 'masjid ground floor entrance',              'entrance', 33.7158532, 73.0290923, ST_SetSRID(ST_MakePoint(73.0290923, 33.7158532), 4326)),
('E03', 'Bites and Beans entrance',                  'entrance', 33.7154905, 73.0285927, ST_SetSRID(ST_MakePoint(73.0285927, 33.7154905), 4326)),
('E04', 'ground floor/ 1st floor corridor entrance', 'entrance', 33.7154850, 73.0286416, ST_SetSRID(ST_MakePoint(73.0286416, 33.7154850), 4326)),
('E05', 'sick bay entrance',                         'entrance', 33.7153936, 73.0286772, ST_SetSRID(ST_MakePoint(73.0286772, 33.7153936), 4326));

-- 5. Build the closed building footprint polygon automatically from the ordered corners.
--    ORDER BY sits inside ARRAY(...) so the corner order is guaranteed.
CREATE TABLE department_building_polygon AS
WITH ring AS (
    SELECT ST_MakeLine(ARRAY(
        SELECT geom FROM department_points
        WHERE point_type = 'corner'
        ORDER BY point_id
    )) AS line_geom
),
shape AS (
    SELECT ST_MakePolygon(ST_AddPoint(line_geom, ST_StartPoint(line_geom)))::GEOMETRY(Polygon, 4326) AS geom
    FROM ring
)
SELECT
    1                                                        AS building_id,
    'Department Building - Bahria University E-8'::VARCHAR(100) AS building_name,
    ST_NPoints(geom) - 1                                     AS corner_count,
    ROUND(ST_Y(ST_Centroid(geom))::NUMERIC, 7)::DOUBLE PRECISION AS centroid_latitude,   -- readable coordinates
    ROUND(ST_X(ST_Centroid(geom))::NUMERIC, 7)::DOUBLE PRECISION AS centroid_longitude,
    ST_AsText(geom)                                          AS wkt_coordinates,          -- every corner, ring closed
    geom
FROM shape;

ALTER TABLE department_building_polygon ADD PRIMARY KEY (building_id);
CREATE INDEX idx_department_building_polygon_geom ON department_building_polygon USING GIST (geom);

SELECT 'bu_e8_spatial ready: ' || (SELECT COUNT(*) FROM department_points) || ' points, '
       || (SELECT COUNT(*) FROM department_building_polygon) || ' polygon.' AS status;
