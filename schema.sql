/* ============================================================
   ADBMS Semester Project: Department Building, Bahria University E-8
   DBMS: Microsoft SQL Server 2022 (Express)   |   CRS: WGS 84 (SRID 4326)
   Database: bu_e8_spatial
   Run in SSMS (or: sqlcmd -S .\SQLEXPRESS -E -C -i schema.sql)
   Safe to re-run: drops and rebuilds both tables.
   ============================================================ */

IF DB_ID('bu_e8_spatial') IS NULL
    CREATE DATABASE bu_e8_spatial;
GO
USE bu_e8_spatial;
GO
-- Spatial indexes require these (SSMS has them ON by default, sqlcmd does not)
SET QUOTED_IDENTIFIER ON;
SET ANSI_NULLS ON;
GO

DROP TABLE IF EXISTS dbo.department_building_polygon;
DROP TABLE IF EXISTS dbo.department_points;
GO

/* 1. Table for department points (corners, entrances, landmarks).
      Raw decimal coordinates AND native spatial objects are stored side by side:
        geom = GEOMETRY  (flat X/Y plane, units = degrees)  -> used by QGIS for drawing
        geog = GEOGRAPHY (round-earth ellipsoid, units = metres) -> used for real distances/areas */
CREATE TABLE dbo.department_points (
    point_id     INT IDENTITY(1,1) CONSTRAINT PK_department_points PRIMARY KEY CLUSTERED,
    point_code   VARCHAR(10)  NOT NULL CONSTRAINT UQ_department_points_code UNIQUE,
    label        VARCHAR(100) NOT NULL,
    point_type   VARCHAR(20)  NOT NULL
                 CONSTRAINT CK_department_points_type CHECK (point_type IN ('corner', 'entrance', 'landmark')),
    latitude     FLOAT NOT NULL,
    longitude    FLOAT NOT NULL,
    geom         GEOMETRY  NOT NULL,
    geog         GEOGRAPHY NOT NULL,
    recorded_at  DATETIME2 NOT NULL CONSTRAINT DF_department_points_recorded DEFAULT SYSDATETIME(),
    CONSTRAINT CK_department_points_srid CHECK (geom.STSrid = 4326 AND geog.STSrid = 4326)
);
GO

/* 2. Spatial indexes (SQL Server's equivalent of PostGIS GiST).
      A GEOMETRY index needs a bounding box because the plane is unbounded;
      a GEOGRAPHY index covers the whole globe automatically. */
CREATE SPATIAL INDEX SIX_department_points_geom ON dbo.department_points (geom)
    USING GEOMETRY_AUTO_GRID
    WITH (BOUNDING_BOX = (73.00, 33.70, 73.05, 33.73));

CREATE SPATIAL INDEX SIX_department_points_geog ON dbo.department_points (geog)
    USING GEOGRAPHY_AUTO_GRID;
GO

/* 3. Collected coordinates (captured on satellite imagery, corners clockwise C01 -> C08).
      NOTE the argument order:
        geometry::Point(X, Y, srid)          -> X = longitude, Y = latitude
        geography::Point(lat, long, srid)    -> latitude FIRST
      ORDER BY seq guarantees the IDENTITY values follow the corner order. */
INSERT INTO dbo.department_points (point_code, label, point_type, latitude, longitude, geom, geog)
SELECT v.code, v.label, v.ptype, v.lat, v.lng,
       geometry::Point(v.lng, v.lat, 4326),
       geography::Point(v.lat, v.lng, 4326)
FROM (VALUES
    ( 1, 'C01', 'gymnasium corner',                          'corner',   33.7156478, 73.0285531),
    ( 2, 'C02', 'masjid corner',                             'corner',   33.7159023, 73.0290467),
    ( 3, 'C03', 'nc corner',                                 'corner',   33.7157618, 73.0291486),
    ( 4, 'C04', 'QuaidBlock corner',                         'corner',   33.7155475, 73.0292344),
    ( 5, 'C05', 'entrance corner 1',                         'corner',   33.7155075, 73.0290547),
    ( 6, 'C06', 'entrance corner 2',                         'corner',   33.7154674, 73.0289876),
    ( 7, 'C07', 'bank corner',                               'corner',   33.7153514, 73.0288374),
    ( 8, 'C08', 'tableTennis corner',                        'corner',   33.7155030, 73.0286551),
    ( 9, 'E01', 'main entrance',                             'entrance', 33.7154784, 73.0290279),
    (10, 'E02', 'masjid ground floor entrance',              'entrance', 33.7158532, 73.0290923),
    (11, 'E03', 'Bites and Beans entrance',                  'entrance', 33.7154905, 73.0285927),
    (12, 'E04', 'ground floor/ 1st floor corridor entrance', 'entrance', 33.7154850, 73.0286416),
    (13, 'E05', 'sick bay entrance',                         'entrance', 33.7153936, 73.0286772)
) AS v(seq, code, label, ptype, lat, lng)
ORDER BY v.seq;
GO

/* 4. Building footprint polygon table */
CREATE TABLE dbo.department_building_polygon (
    building_id         INT          NOT NULL CONSTRAINT PK_department_building_polygon PRIMARY KEY CLUSTERED,
    building_name       VARCHAR(100) NOT NULL,
    corner_count        INT          NOT NULL,
    centroid_latitude   FLOAT        NOT NULL,   -- centre of the building, readable coordinates
    centroid_longitude  FLOAT        NOT NULL,
    wkt_coordinates     VARCHAR(MAX) NOT NULL,   -- every corner as "longitude latitude", ring closed
    geom                GEOMETRY     NOT NULL,
    geog                GEOGRAPHY    NOT NULL
);
GO

/* 5. Build the closed polygon automatically from the ordered corner points.
      STRING_AGG ... WITHIN GROUP (ORDER BY point_id) joins the corners in order into WKT,
      and the first corner is appended again to close the ring. */
DECLARE @ring VARCHAR(MAX), @first VARCHAR(60), @wkt VARCHAR(MAX);

SELECT @ring = STRING_AGG(CONCAT(CAST(longitude AS DECIMAL(11,7)), ' ', CAST(latitude AS DECIMAL(10,7))), ', ')
               WITHIN GROUP (ORDER BY point_id)
FROM dbo.department_points
WHERE point_type = 'corner';

SELECT TOP (1) @first = CONCAT(CAST(longitude AS DECIMAL(11,7)), ' ', CAST(latitude AS DECIMAL(10,7)))
FROM dbo.department_points
WHERE point_type = 'corner'
ORDER BY point_id;

SET @wkt = CONCAT('POLYGON((', @ring, ', ', @first, '))');

/* GEOGRAPHY ring-orientation rule: SQL Server treats the area on the LEFT of the ring as the inside.
   Our corners run clockwise, so the raw geography would be "the whole Earth minus the building".
   EnvelopeAngle() > 90 detects that, and ReorientObject() flips it to the small building polygon.
   GEOMETRY is planar and does not care about orientation. */
DECLARE @g GEOGRAPHY = geography::STGeomFromText(@wkt, 4326);
IF @g.EnvelopeAngle() > 90 SET @g = @g.ReorientObject();

DECLARE @shape GEOMETRY = geometry::STGeomFromText(@wkt, 4326).MakeValid();

INSERT INTO dbo.department_building_polygon
       (building_id, building_name, corner_count, centroid_latitude, centroid_longitude, wkt_coordinates, geom, geog)
VALUES (1, 'Department Building - Bahria University E-8',
        @shape.STNumPoints() - 1,
        ROUND(@shape.STCentroid().STY, 7),           -- Y = latitude
        ROUND(@shape.STCentroid().STX, 7),           -- X = longitude
        @wkt,
        @shape,
        @g);
GO

CREATE SPATIAL INDEX SIX_department_building_polygon_geom ON dbo.department_building_polygon (geom)
    USING GEOMETRY_AUTO_GRID
    WITH (BOUNDING_BOX = (73.00, 33.70, 73.05, 33.73));

CREATE SPATIAL INDEX SIX_department_building_polygon_geog ON dbo.department_building_polygon (geog)
    USING GEOGRAPHY_AUTO_GRID;
GO

DECLARE @np INT = (SELECT COUNT(*) FROM dbo.department_points),
        @nb INT = (SELECT COUNT(*) FROM dbo.department_building_polygon);
PRINT CONCAT('bu_e8_spatial ready: ', @np, ' points, ', @nb, ' polygon.');
GO
