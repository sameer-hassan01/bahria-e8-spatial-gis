/* ============================================================
   ADBMS Semester Project: spatial SQL queries (run after schema.sql)
   SQL Server 2022. Screenshot each result grid in SSMS for the report.
   Distances/areas use the GEOGRAPHY column, so results are in metres / m².
   ============================================================ */
USE bu_e8_spatial;
GO
SET QUOTED_IDENTIFIER ON;
SET NOCOUNT ON;
GO

-- Query 1: List all stored points with Well-Known Text (WKT) geometry
SELECT point_code, label, point_type,
       CAST(latitude  AS DECIMAL(10,7)) AS latitude,
       CAST(longitude AS DECIMAL(11,7)) AS longitude,
       geom.STAsText() AS wkt_geometry
FROM dbo.department_points
ORDER BY point_id;
GO

-- Query 2: Real-world distance (metres) between two department points
SELECT a.label AS from_point,
       b.label AS to_point,
       CAST(a.geog.STDistance(b.geog) AS DECIMAL(10,2)) AS distance_meters
FROM dbo.department_points a
CROSS JOIN dbo.department_points b
WHERE a.point_code = 'E01' AND b.point_code = 'C02';
GO

-- Query 3: Building perimeter (metres) and footprint area (square metres)
SELECT building_name,
       CAST(geog.STLength() AS DECIMAL(10,2)) AS perimeter_meters,
       CAST(geog.STArea()   AS DECIMAL(10,2)) AS footprint_area_sq_meters
FROM dbo.department_building_polygon;
GO

-- Query 4: Which points lie on or within 2 metres of the building footprint
SELECT p.point_code,
       p.label,
       CAST(CASE WHEN p.geog.STDistance(b.geog) <= 2.0 THEN 1 ELSE 0 END AS BIT) AS is_on_or_inside_building
FROM dbo.department_points p
CROSS JOIN dbo.department_building_polygon b
ORDER BY p.point_id;
GO

/* ---------------- Extra queries (good for the viva) ---------------- */

-- Query 5: Exact distance (metres) from each entrance to the building's outer wall
--          RingN(1) = the exterior ring of the polygon as a line
SELECT p.point_code,
       p.label,
       CAST(p.geog.STDistance(b.geog.RingN(1)) AS DECIMAL(10,2)) AS meters_from_wall,
       CASE WHEN b.geog.STIntersects(p.geog) = 1 THEN 'inside' ELSE 'outside' END AS position
FROM dbo.department_points p
CROSS JOIN dbo.department_building_polygon b
WHERE p.point_type = 'entrance'
ORDER BY meters_from_wall;
GO

-- Query 6: Polygon validity, corner count and centroid
SELECT geom.STIsValid()                 AS is_valid,
       geom.STNumPoints() - 1           AS corner_count,
       geom.STGeometryType()            AS shape_type,
       geom.STCentroid().STAsText()     AS centroid_wkt
FROM dbo.department_building_polygon;
GO

-- Query 7: Length of every wall (each corner to the next, last wraps to first)
WITH c AS (
    SELECT point_code, geog,
           LEAD(point_code) OVER (ORDER BY point_id) AS next_code,
           LEAD(geog)       OVER (ORDER BY point_id) AS next_geog,
           FIRST_VALUE(point_code) OVER (ORDER BY point_id) AS first_code,
           point_id
    FROM dbo.department_points
    WHERE point_type = 'corner'
)
SELECT c.point_code + ' -> ' + ISNULL(c.next_code, c.first_code) AS wall,
       CAST(c.geog.STDistance(ISNULL(c.next_geog, f.geog)) AS DECIMAL(10,2)) AS length_m
FROM c
CROSS JOIN (SELECT geog FROM dbo.department_points WHERE point_code = 'C01') f
ORDER BY c.point_id;
GO

-- Query 8: Nearest-neighbour search: the 3 entrances closest to the main entrance E01
DECLARE @e01 GEOGRAPHY = (SELECT geog FROM dbo.department_points WHERE point_code = 'E01');
SELECT TOP (3) point_code, label,
       CAST(geog.STDistance(@e01) AS DECIMAL(10,2)) AS distance_meters
FROM dbo.department_points
WHERE point_type = 'entrance' AND point_code <> 'E01'
  AND geog.STDistance(@e01) IS NOT NULL
ORDER BY geog.STDistance(@e01);
GO

-- Query 9: Radius search forced through the spatial index:
--          every point within 25 m of the building's centre
DECLARE @centre GEOGRAPHY = (SELECT geog.EnvelopeCenter() FROM dbo.department_building_polygon);
SELECT point_code, label,
       CAST(geog.STDistance(@centre) AS DECIMAL(10,2)) AS meters_from_centre
FROM dbo.department_points WITH (INDEX(SIX_department_points_geog))
WHERE geog.STDistance(@centre) <= 25
ORDER BY meters_from_centre;
GO

-- Query 10: Spatial indexes in the database (proof they exist)
SELECT OBJECT_NAME(i.object_id) AS table_name, i.name AS index_name,
       si.spatial_index_type_desc, si.tessellation_scheme
FROM sys.spatial_indexes si
JOIN sys.indexes i ON i.object_id = si.object_id AND i.index_id = si.index_id
ORDER BY table_name, index_name;
GO

-- Query 11: The building's own coordinates (centre point + every corner as text)
SELECT building_name, corner_count,
       CAST(centroid_latitude  AS DECIMAL(10,7)) AS centroid_latitude,
       CAST(centroid_longitude AS DECIMAL(11,7)) AS centroid_longitude,
       wkt_coordinates
FROM dbo.department_building_polygon;
GO
