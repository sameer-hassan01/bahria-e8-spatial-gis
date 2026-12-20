"""Generates VIVA_PREP.docx: how the project was built + viva preparation."""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
INK = RGBColor(0x10, 0x14, 0x18)
ACC = RGBColor(0x1D, 0x2B, 0xD8)

doc = Document()
for s in doc.sections:
    s.left_margin = s.right_margin = Cm(2.2)
    s.top_margin = s.bottom_margin = Cm(2)
st = doc.styles["Normal"]
st.font.name = "Calibri"
st.font.size = Pt(11)
for lvl, size in ((1, 17), (2, 13.5), (3, 12)):
    h = doc.styles[f"Heading {lvl}"]
    h.font.name = "Calibri"
    h.font.size = Pt(size)
    h.font.color.rgb = ACC if lvl == 1 else INK


def shade(cell, hex_fill):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear")
    sh.set(qn("w:color"), "auto")
    sh.set(qn("w:fill"), hex_fill)
    tcPr.append(sh)


def H(text, lvl=1):
    doc.add_heading(text, lvl)


def P(text="", bold_lead=None, italic=False):
    p = doc.add_paragraph()
    if bold_lead:
        r = p.add_run(bold_lead)
        r.bold = True
    r = p.add_run(text)
    r.italic = italic
    p.paragraph_format.space_after = Pt(6)
    return p


def B(text, bold_lead=None, level=0):
    p = doc.add_paragraph(style="List Bullet" if level == 0 else "List Bullet 2")
    if bold_lead:
        r = p.add_run(bold_lead)
        r.bold = True
    p.add_run(text)
    return p


def N(text, bold_lead=None):
    p = doc.add_paragraph(style="List Number")
    if bold_lead:
        p.add_run(bold_lead).bold = True
    p.add_run(text)
    return p


def CODE(text):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.rows[0].cells[0]
    shade(c, "F2F4F7")
    c.paragraphs[0].text = ""
    lines = text.strip("\n").split("\n")
    p = c.paragraphs[0]
    for i, line in enumerate(lines):
        r = p.add_run(line)
        r.font.name = "Consolas"
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        r.font.size = Pt(8.5)
        if i < len(lines) - 1:
            r.add_break()
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def T(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(9.5)
        shade(c, "DCE3F5")
    for row in rows:
        cells = t.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(v))
            r.font.size = Pt(9.5)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def QA(q, a):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.keep_with_next = True
    r = p.add_run("Q: " + q)
    r.bold = True
    p2 = doc.add_paragraph()
    p2.paragraph_format.left_indent = Cm(0.6)
    p2.paragraph_format.space_after = Pt(8)
    p2.add_run("A: ").bold = True
    p2.add_run(a)


def IMG(path, caption, width=16):
    if os.path.exists(path):
        doc.add_picture(path, width=Cm(width))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        c = doc.add_paragraph(caption)
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        c.runs[0].italic = True
        c.runs[0].font.size = Pt(9)


# ------------------------------------------------------------------ title
t = doc.add_paragraph()
r = t.add_run("ADBMS Semester Project")
r.font.size = Pt(12)
r.font.color.rgb = ACC
r.bold = True
t = doc.add_paragraph()
r = t.add_run("Spatial Database & GIS Map of the Department Building\nBahria University Islamabad (E-8 Campus)")
r.font.size = Pt(22)
r.bold = True
P("How the project was built, step by step, and everything you need for the viva.", italic=True)

H("1. The project in 60 seconds (say this first)")
P("We built a spatial database of our department building at Bahria University E-8. We recorded 13 real "
  "coordinates (8 building corners and 5 entrances) and stored them, with their latitude and longitude, in "
  "Microsoft SQL Server (GEOMETRY and GEOGRAPHY types) and in PostgreSQL with PostGIS. The database automatically joins the 8 corners into the building's "
  "footprint polygon. We added spatial indexes and ran spatial SQL that measures real-world distances in "
  "metres, the building's perimeter (183.36 m) and floor footprint area (2,035.23 m²), and checks which entrances "
  "lie on the building outline. Finally we connected QGIS directly to the database and produced a map of the "
  "building over Google satellite imagery, with a legend, north arrow and scale bar.")

T(["Key result", "Value"], [
    ["Points stored", "13 (8 corners C01–C08, 5 entrances E01–E05)"],
    ["Footprint area", "2,035.23 m²"],
    ["Perimeter", "183.36 m"],
    ["Longest wall", "C01 → C02 (gymnasium corner → masjid corner): 53.76 m"],
    ["Main entrance → masjid corner", "47.05 m"],
    ["Entrances on the building outline (≤ 2 m)", "E01 main entrance, E02 masjid ground-floor entrance"],
    ["Entrances away from the outline", "E04 corridor (2.30 m), E03 Bites and Beans (5.69 m), E05 sick bay (7.16 m)"],
    ["Polygon valid?", "Yes (STIsValid = 1), 8 corners, clockwise"],
    ["Building centre (centroid)", "33.7156266 N, 73.0289070 E"],
    ["Databases", "SQL Server 2022 and PostgreSQL 17 + PostGIS 3.7: identical results"],
], widths=[6, 10.5])

# ------------------------------------------------------------------ why
H("2. Why we built it (the purpose)")
B("A normal database stores numbers and text. An Advanced DBMS can also store shapes (points, lines, polygons) "
  "and answer questions about location: how far, how big, what is inside what. This project demonstrates that.",
  "Academic purpose: ")
B("OpenStreetMap shows only the outer boundary of Bahria E-8, with no buildings inside. "
  "We filled that gap with our own surveyed data.", "Real-world gap: ")
B("(1) capture real coordinates, (2) store them as spatial objects, (3) analyse them with spatial SQL, "
  "(4) visualise them live in a GIS.", "The four objectives from the brief: ")

H("3. Tools we used and why")
T(["Tool", "Role", "Why this one"], [
    ["Microsoft SQL Server 2022 Express", "The database (DBMS)", "Our ADBMS labs were done in SQL Server; it has built-in spatial types, functions and spatial indexes."],
    ["SQL Server Management Studio (SSMS) 20", "Writing and running SQL, result screenshots", "Standard GUI for SQL Server (the equivalent of pgAdmin)."],
    ["PostgreSQL 17 + PostGIS 3.7", "The same database, as specified in the brief", "Open-source DBMS; PostGIS adds GEOMETRY/GEOGRAPHY types, ST_ functions and GiST indexes."],
    ["pgAdmin 4", "Running the PostGIS queries, screenshots", "Standard GUI for PostgreSQL, as specified in the brief."],
    ["QGIS 3.44.15 LTR", "GIS: draws the map from the database", "Free, professional GIS; connects directly to SQL Server; LTR = long-term-release, stable."],
    ["Google Satellite (XYZ tiles)", "Background imagery on the map", "High-resolution imagery of the campus, as specified in the project guide."],
    ["Point picker (point-picker.html)", "Collecting coordinates", "A small web tool we used to click exact corners on satellite imagery (GPS was unreliable on campus)."],
    ["Python + PyQGIS (build_map.py)", "Automates building the QGIS project and exporting the map", "Makes the map reproducible: re-run it after any data change."],
], widths=[4.5, 4.5, 7.5])
P("Note on the brief: the guide specifies PostgreSQL + PostGIS + pgAdmin, and our labs used SQL Server, so we built "
  "the database in both. The main walkthrough below uses SQL Server; Section 7 shows the PostGIS version and how each "
  "step maps across. Both give the same results (2,035.23 m², 183.36 m).", italic=True)

# ------------------------------------------------------------------ build
H("4. How we built it, step by step")

H("Step 1: Collecting the coordinates", 2)
P("The guide asks us to stand at each corner and drop a pin in Google Maps. On campus the GPS was unreliable: "
  "there is signal interference, and tall concrete walls reflect satellite signals (multipath), which makes the "
  "blue GPS dot drift 5–15 m. The guide's own advice is to place each pin on the roof corner visible in the "
  "satellite image instead of trusting the GPS dot, so that is what we did.")
B("We used a point-picker web page showing Esri satellite imagery with a metre grid over it.")
B("Corners were clicked in clockwise order, walking around the building: C01, C02 … C08.")
B("Entrances were added as E01 … E05. Each point was given a meaningful label (gymnasium corner, masjid corner, etc.).")
B("Pins were dragged to fine-tune them, and the tool exported ready-made SQL INSERT statements and coordinates.csv.")
T(["Code", "Label", "Type", "Latitude", "Longitude"], [
    ["C01", "gymnasium corner", "corner", "33.7156478", "73.0285531"],
    ["C02", "masjid corner", "corner", "33.7159023", "73.0290467"],
    ["C03", "nc corner", "corner", "33.7157618", "73.0291486"],
    ["C04", "QuaidBlock corner", "corner", "33.7155475", "73.0292344"],
    ["C05", "entrance corner 1", "corner", "33.7155075", "73.0290547"],
    ["C06", "entrance corner 2", "corner", "33.7154674", "73.0289876"],
    ["C07", "bank corner", "corner", "33.7153514", "73.0288374"],
    ["C08", "tableTennis corner", "corner", "33.7155030", "73.0286551"],
    ["E01", "main entrance", "entrance", "33.7154784", "73.0290279"],
    ["E02", "masjid ground floor entrance", "entrance", "33.7158532", "73.0290923"],
    ["E03", "Bites and Beans entrance", "entrance", "33.7154905", "73.0285927"],
    ["E04", "ground floor/ 1st floor corridor entrance", "entrance", "33.7154850", "73.0286416"],
    ["E05", "sick bay entrance", "entrance", "33.7153936", "73.0286772"],
], widths=[1.4, 6.4, 2.2, 3.1, 3.1])

H("Step 2: Creating the database and the points table (schema.sql)", 2)
P("We created a database called bu_e8_spatial and the table department_points:")
T(["Column", "Type", "Purpose"], [
    ["point_id", "INT IDENTITY, PRIMARY KEY (clustered)", "Auto-numbered ID; also fixes the corner order. A clustered primary key is required before SQL Server allows a spatial index."],
    ["point_code", "VARCHAR(10), UNIQUE", "C01…C08, E01…E05. UNIQUE stops duplicate codes."],
    ["label", "VARCHAR(100)", "Human name of the point."],
    ["point_type", "VARCHAR(20), CHECK", "Only 'corner', 'entrance' or 'landmark' are allowed (data integrity)."],
    ["latitude, longitude", "FLOAT", "Raw decimal coordinates exactly as collected (human-readable evidence)."],
    ["geom", "GEOMETRY (SRID 4326)", "Flat (planar) spatial object. Used by QGIS to draw. Units are degrees."],
    ["geog", "GEOGRAPHY (SRID 4326)", "Round-earth spatial object on the WGS 84 ellipsoid. Used for distances/areas. Units are metres."],
    ["recorded_at", "DATETIME2, DEFAULT SYSDATETIME()", "When the row was inserted."],
], widths=[3.3, 5, 8.2])
P("A CHECK constraint also makes sure both spatial columns use SRID 4326, so data in the wrong coordinate system "
  "cannot be inserted.")
P("Inserting the points. Each row is inserted with both spatial objects built from the same latitude/longitude:")
CODE("""INSERT INTO dbo.department_points (point_code, label, point_type, latitude, longitude, geom, geog)
SELECT v.code, v.label, v.ptype, v.lat, v.lng,
       geometry::Point(v.lng, v.lat, 4326),      -- X = longitude, Y = latitude
       geography::Point(v.lat, v.lng, 4326)      -- latitude FIRST
FROM (VALUES (1, 'C01', 'gymnasium corner', 'corner', 33.7156478, 73.0285531), ... ) AS v(seq, code, label, ptype, lat, lng)
ORDER BY v.seq;""")
B("geometry::Point takes (X, Y) = (longitude, latitude), but geography::Point takes (latitude, longitude). "
  "Google Maps also shows latitude first. Mixing these up is the most common mistake.", "Watch the argument order: ")
B("INSERT … SELECT … ORDER BY guarantees the IDENTITY values follow C01 → C08, which is what keeps the corners "
  "in the right order for the polygon.", "Why ORDER BY seq: ")

H("Step 3: Spatial indexes", 2)
P("We created four spatial indexes, one on each spatial column of each table:")
CODE("""CREATE SPATIAL INDEX SIX_department_points_geom ON dbo.department_points (geom)
    USING GEOMETRY_AUTO_GRID WITH (BOUNDING_BOX = (73.00, 33.70, 73.05, 33.73));
CREATE SPATIAL INDEX SIX_department_points_geog ON dbo.department_points (geog)
    USING GEOGRAPHY_AUTO_GRID;""")
B("A spatial index divides space into a hierarchy of grid cells (tessellation). Each shape is stored as the list of "
  "cells it touches, and those cells are kept in an ordinary B-tree.", "How it works: ")
B("Primary filter: the index quickly finds candidate rows whose cells overlap the search area. "
  "Secondary filter: the exact spatial calculation runs only on those few candidates.", "Two-stage search: ")
B("Up to 8 cells per object for geometry, 12 for geography (the AUTO_GRID defaults, confirmed in "
  "sys.spatial_index_tessellations).", "Our settings: ")
B("A GEOMETRY index needs a BOUNDING_BOX because a flat plane has no edges; we used a box around Islamabad E-8. "
  "A GEOGRAPHY index needs none: the whole globe is its boundary.", "Why a bounding box: ")
B("A normal B-tree index sorts one value at a time (1-D), so it cannot answer 2-D questions like "
  "'what is within 25 m of this point?'.", "Why not a normal index: ")

H("Step 4: Building the footprint polygon automatically", 2)
P("The second table, department_building_polygon, holds one row: the building outline. It is built from the corner "
  "points by SQL, not typed by hand:")
CODE("""SELECT @ring = STRING_AGG(CONCAT(CAST(longitude AS DECIMAL(11,7)), ' ', CAST(latitude AS DECIMAL(10,7))), ', ')
               WITHIN GROUP (ORDER BY point_id)
FROM dbo.department_points WHERE point_type = 'corner';
-- @wkt = 'POLYGON((73.0285531 33.7156478, 73.0290467 33.7159023, ..., 73.0285531 33.7156478))'

DECLARE @g GEOGRAPHY = geography::STGeomFromText(@wkt, 4326);
IF @g.EnvelopeAngle() > 90 SET @g = @g.ReorientObject();     -- fix ring orientation
INSERT INTO dbo.department_building_polygon VALUES
  (1, 'Department Building - Bahria University E-8', geometry::STGeomFromText(@wkt, 4326).MakeValid(), @g);""")
B("STRING_AGG … WITHIN GROUP (ORDER BY point_id) joins the 8 corners, in order, into one Well-Known Text (WKT) string.",
  "1. Join corners: ")
B("The first corner is added again at the end. A polygon ring must be closed: it must start and end at the same point.",
  "2. Close the ring: ")
B("For GEOGRAPHY, SQL Server uses the left-hand rule: the inside of the polygon is on your LEFT as you walk along the "
  "ring. We walked clockwise, so the inside was on the RIGHT, and SQL Server read the shape as 'the whole Earth except "
  "our building'. EnvelopeAngle() > 90° detects a shape bigger than a hemisphere, and ReorientObject() flips it. "
  "GEOMETRY is flat and does not care about direction.", "3. Ring orientation (great viva point): ")
B("MakeValid() repairs any invalid geometry (for example self-crossing edges). Ours was already valid; it is a safety step.",
  "4. MakeValid: ")
B("Besides the shape itself, the polygon table stores readable coordinates: centroid_latitude and centroid_longitude "
  "(the building's centre, 33.7156266, 73.0289070, from STCentroid) and wkt_coordinates (every corner as text). "
  "Query 11 shows them.", "5. Coordinates of the building: ")

H("Step 5: Spatial SQL queries (queries.sql)", 2)
P("All distances and areas use the GEOGRAPHY column, so the answers are real metres and square metres on the WGS 84 "
  "ellipsoid. Queries 1–4 are required by the brief; 5–11 are extras for the viva.")
T(["#", "Question answered", "Main SQL Server function", "Result"], [
    ["1", "List every point with its geometry as text", "geom.STAsText()", "13 rows, e.g. POINT (73.0285531 33.7156478)"],
    ["2", "Distance from main entrance (E01) to masjid corner (C02)", "a.geog.STDistance(b.geog)", "47.05 m"],
    ["3", "Perimeter and footprint area", "geog.STLength(), geog.STArea()", "183.36 m, 2,035.23 m²"],
    ["4", "Which points are on/within 2 m of the building", "p.geog.STDistance(b.geog) <= 2", "All corners + E01, E02 = 1; E03, E04, E05 = 0"],
    ["5", "Exact distance of each entrance to the wall", "STDistance(geog.RingN(1)), STIntersects", "0.79 m to 7.16 m, all outside"],
    ["6", "Is the polygon valid? corners? centre?", "STIsValid(), STNumPoints(), STCentroid()", "Valid, 8 corners, Polygon"],
    ["7", "Length of every wall", "LEAD() window function + STDistance", "7.65 m to 53.76 m"],
    ["8", "3 entrances nearest the main entrance (KNN)", "TOP(3) … ORDER BY STDistance", "Sick bay 33.84 m, corridor 35.81 m, café 40.36 m"],
    ["9", "Points within 25 m of the building centre (forced through the spatial index)", "WITH (INDEX(...)), EnvelopeCenter()", "C05, C06, E01"],
    ["10", "Proof the spatial indexes exist", "sys.spatial_indexes", "4 indexes"],
    ["11", "The building's own coordinates", "centroid + wkt_coordinates columns", "33.7156266, 73.0289070; 8 corners as WKT"],
], widths=[0.8, 5.6, 5, 5.1])
P("Interpreting Query 4. E03 (Bites and Beans) and E05 (sick bay) are 5.69 m and 7.16 m from the main outline: "
  "they are entrances to separate structures (the café and the sick bay) beside the main block. E04 (corridor) is "
  "2.30 m away, just outside the 2 m tolerance, likely because of a porch/step or a small placement error. "
  "This shows the query really is testing distance, not just returning 'true' for everything.")
P("Note on Query 9: with only 13 rows the optimiser would normally just scan the table because it is so small; "
  "the WITH (INDEX(...)) hint forces it to use the spatial index so we can demonstrate it.")

H("Step 6: The GIS map in QGIS (department_map.qgz / .pdf / .png)", 2)
N("Google Satellite basemap: XYZ tile layer with URL https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}.",
  "Basemap: ")
N("QGIS's MSSQL provider: host localhost\\SQLEXPRESS, database bu_e8_spatial, Windows (trusted) authentication; "
  "tables dbo.department_points (geom, key point_id) and dbo.department_building_polygon (geom, key building_id). "
  "The layers are read live from the database.", "Connect to SQL Server: ")
N("department_points on top, the footprint polygon second, satellite at the bottom.", "Layer order: ")
N("Polygon: yellow fill at 35% opacity with a bright outline. Points: categorised by point_type (yellow circles = "
  "corners, pink triangles = entrances). Labels: code + label with a white text buffer so they read over the imagery.",
  "Styling: ")
N("The data is stored in EPSG:4326 (lat/long degrees), but the map is displayed in EPSG:3857 (Web Mercator) to match "
  "the satellite tiles. QGIS re-projects on the fly.", "Coordinate systems: ")
N("A4 landscape print layout: title band; the main map framed by a latitude/longitude grid (EPSG:4326 coordinates "
  "every 0.0002°); north arrow; scale bar (0–40 m); a locator inset showing where the building sits on campus; the "
  "area and perimeter read live from the database; the legend; and a table of every point with its latitude and "
  "longitude. Exported to PDF and PNG. A second copy (department_map_postgis) reads the same layers from PostgreSQL.",
  "Print layout: ")
P("We built the QGIS project with a Python script (build_map.py) so it can be re-created in seconds. "
  "Opening department_map.qgz in QGIS shows the same project, connected live to SQL Server.")

H("Step 7: Query screenshots", 2)
P("Every query was run in SSMS and the result grid captured (screenshots folder). Each screenshot shows the query, "
  "the result grid, the 'Query executed successfully' bar, the server and the database.")

# ------------------------------------------------------------------ concepts
H("5. Key concepts you must know")
T(["Term", "Meaning"], [
    ["Spatial data", "Data that describes location and shape: points, lines (linestrings), polygons."],
    ["GEOMETRY", "Spatial type on a flat plane (Euclidean). Calculations are fast but in the units of the coordinates (degrees for us)."],
    ["GEOGRAPHY", "Spatial type on the curved Earth (ellipsoid). Distances in metres, areas in m². Correct for real-world measurement."],
    ["SRID", "Spatial Reference ID: a number saying which coordinate system the coordinates are in."],
    ["EPSG:4326 / WGS 84", "The global latitude/longitude system used by GPS and Google Maps. SRID 4326."],
    ["EPSG:3857", "Web Mercator: the flat projection used by web map tiles (Google, OSM). Used only for display in QGIS."],
    ["WKT", "Well-Known Text, a text format for shapes, e.g. POINT (73.03 33.72), POLYGON((x y, x y, …))."],
    ["WKB", "Well-Known Binary: the same, in binary form; how SQL Server stores spatial values internally."],
    ["Polygon ring", "The closed boundary line of a polygon: first point = last point."],
    ["Ring orientation", "Clockwise vs anticlockwise. GEOGRAPHY uses the left-hand rule to decide which side is inside."],
    ["Spatial index", "Grid-based (tessellation) index stored in a B-tree; makes spatial searches fast (primary + secondary filter)."],
    ["Tessellation", "Splitting space into grid cells at several levels; each shape is recorded as the cells it covers."],
    ["KNN", "K-nearest-neighbour search: find the k closest objects (Query 8)."],
    ["Multipath", "GPS error caused by signals bouncing off walls before reaching the phone."],
    ["Centroid", "The geometric centre of a shape (STCentroid, available on GEOMETRY)."],
], widths=[3.8, 12.7])

H("6. Geometry vs geography: the single most important idea")
T(["", "GEOMETRY", "GEOGRAPHY"], [
    ["Model of the Earth", "Flat sheet of paper", "Round ellipsoid (WGS 84)"],
    ["Units of STDistance / STArea", "Degrees / square degrees (meaningless for us)", "Metres / square metres"],
    ["Point constructor", "geometry::Point(longitude, latitude, 4326)", "geography::Point(latitude, longitude, 4326)"],
    ["Ring orientation matters?", "No", "Yes (left-hand rule)"],
    ["Spatial index", "Needs a BOUNDING_BOX", "No bounding box (whole globe)"],
    ["Used in our project for", "Drawing in QGIS, WKT output, validity, centroid", "All distances, perimeter, area, radius & nearest searches"],
], widths=[4.3, 6.1, 6.1])

# ------------------------------------------------------------------ PostGIS mapping
H("7. The PostgreSQL + PostGIS version")
P("The same database also runs in PostgreSQL 17 with PostGIS 3.7 (postgis-version/schema.sql and queries.sql, set up by setup_postgres.bat). The table below maps every step; the results are identical.")
T(["PostGIS (brief)", "SQL Server (our project)"], [
    ["CREATE EXTENSION postgis", "Built in: nothing to install"],
    ["GEOMETRY(Point, 4326)", "GEOMETRY column + CHECK (geom.STSrid = 4326)"],
    ["geom::geography cast", "Separate GEOGRAPHY column (geog)"],
    ["ST_SetSRID(ST_MakePoint(lng, lat), 4326)", "geometry::Point(lng, lat, 4326) / geography::Point(lat, lng, 4326)"],
    ["GiST index", "Spatial index (GEOMETRY_AUTO_GRID / GEOGRAPHY_AUTO_GRID)"],
    ["ST_AsText", "STAsText()"],
    ["ST_Distance", "STDistance()"],
    ["ST_Perimeter / ST_Area", "STLength() / STArea() on the polygon"],
    ["ST_DWithin(a, b, 2)", "a.STDistance(b) <= 2"],
    ["ST_MakeLine + ST_MakePolygon", "STRING_AGG into WKT + STGeomFromText"],
    ["ST_IsValid / ST_Centroid", "STIsValid() / STCentroid()"],
    ["pgAdmin 4", "SSMS"],
    ["QGIS PostgreSQL connection", "QGIS MSSQL connection"],
], widths=[8, 8.5])

# ------------------------------------------------------------------ Q&A
H("8. Likely viva questions, with answers")
qa = [
    ("What is the purpose of your project?",
     "To show how an advanced DBMS stores and analyses spatial data. We surveyed our department building, stored its "
     "corners and entrances as spatial objects, built its footprint polygon in SQL, measured it with spatial SQL, and "
     "displayed it live in QGIS. It also fills a gap: OpenStreetMap has no building data inside the E-8 campus."),
    ("Why not just store latitude and longitude as two FLOAT columns?",
     "Floats cannot be indexed spatially, and you would have to write your own maths for distance on a curved Earth, "
     "polygon area, containment and so on. Spatial types give built-in, accurate functions (STDistance, STArea, "
     "STIntersects) and spatial indexes. We still keep the raw floats as human-readable evidence and for CSV export."),
    ("What is the difference between geometry and geography?",
     "Geometry treats the world as a flat plane; geography models the Earth as an ellipsoid. With SRID 4326, geography "
     "returns distances in metres and areas in square metres, so we use it for every measurement. Geometry is used for "
     "drawing in QGIS and for functions that only exist on geometry, such as STCentroid."),
    ("What does SRID 4326 mean?",
     "It is the code for WGS 84, the latitude/longitude coordinate system used by GPS and Google Maps (EPSG:4326)."),
    ("Why is latitude first in geography::Point but second in geometry::Point?",
     "Geometry follows the mathematical (X, Y) convention: longitude is X (east-west), latitude is Y (north-south). "
     "SQL Server's geography::Point method takes (Lat, Long). Getting it wrong would place the building in the wrong part of the world."),
    ("How did you create the building polygon?",
     "Automatically in SQL. STRING_AGG with WITHIN GROUP (ORDER BY point_id) joins the corner coordinates in order into "
     "WKT, we repeat the first corner to close the ring, then STGeomFromText converts the text into a polygon."),
    ("Why must the corners be in order?",
     "A polygon's boundary is drawn point to point. If the order were wrong, the edges would cross each other "
     "(a 'bow-tie'), which is an invalid polygon with a wrong area. We clicked the corners clockwise and the "
     "IDENTITY order preserves that."),
    ("What problem did you face with geography polygons?",
     "Ring orientation. Geography uses the left-hand rule: the inside is on the left as you walk the ring. Our ring was "
     "clockwise, so SQL Server read it as the whole Earth minus our building. We detect that with EnvelopeAngle() > 90 "
     "and fix it with ReorientObject()."),
    ("What is a spatial index and how does it work?",
     "It splits space into grid cells at several levels (tessellation) and stores, in a B-tree, which cells each shape "
     "touches. A query first uses the index to keep only rows in nearby cells (primary filter), then runs the exact "
     "calculation on those candidates (secondary filter). A normal B-tree index only sorts one value, so it cannot "
     "answer 2-D questions efficiently. It is SQL Server's equivalent of PostGIS's GiST index."),
    ("Why does the geometry index need a bounding box?",
     "A flat plane has no natural edges, so SQL Server needs to know the area to divide into grid cells. We used a box "
     "around E-8 (73.00–73.05 E, 33.70–33.73 N). Geography covers the globe, so it needs no box."),
    ("Why did you use a clustered primary key?",
     "It uniquely identifies each point, and SQL Server requires a table to have a clustered primary key before you can "
     "create a spatial index on it."),
    ("How accurate are your distances?",
     "The calculations are exact on the WGS 84 ellipsoid; the limit is the input data. Points were placed on satellite "
     "imagery, typically within about 1–2 m. Imagery can be slightly offset, and roofs can overhang walls."),
    ("Why did you not use GPS on site?",
     "There is signal interference on campus, and concrete walls cause multipath error (5–15 m drift). The project guide "
     "itself says to place pins on the satellite image rather than trust the GPS dot, which is what we did."),
    ("Explain Query 4's result.",
     "It checks whether each point is within 2 m of the footprint. All corners and E01/E02 are true. E03 (café) and E05 "
     "(sick bay) are 5.7 m and 7.2 m away because they belong to separate structures next to the main block; E04 is 2.3 m "
     "away, just outside the tolerance. Query 5 shows the exact distances."),
    ("What is the difference between STIntersects, STContains and STWithin?",
     "STIntersects: the shapes share at least one point. A.STContains(B): B lies completely inside A. A.STWithin(B): A "
     "lies completely inside B (the reverse of contains)."),
    ("How do you find the nearest entrance?",
     "Query 8: SELECT TOP (3) … WHERE STDistance(@e01) IS NOT NULL ORDER BY STDistance(@e01). That pattern is SQL Server's "
     "nearest-neighbour query and can use the spatial index."),
    ("How did you prove the spatial index is used?",
     "Query 10 lists the four spatial indexes from the system catalogue. Query 9 forces a radius search through the index "
     "with a WITH (INDEX(...)) hint; the execution plan would show a Spatial Index Seek. With only 13 rows the optimiser "
     "would normally just scan."),
    ("How does QGIS get the data?",
     "Through its MSSQL data provider over ODBC, logging in with Windows authentication to localhost\\SQLEXPRESS. It reads "
     "the geom column of each table directly, so the map reflects the database, not a copied file."),
    ("Your data is in EPSG:4326 but the map is in EPSG:3857. Why?",
     "Satellite tiles are published in Web Mercator (EPSG:3857). QGIS re-projects our 4326 data on the fly so it lines up "
     "with the tiles. The stored data does not change."),
    ("If you add a new point, does everything update?",
     "Points appear on the map immediately because QGIS reads the table live. The polygon is a derived table, so it must "
     "be rebuilt by re-running the polygon step; an improvement would be a view or a trigger that rebuilds it automatically."),
    ("Is the schema normalised?",
     "department_points is in 3NF: every column depends only on point_id. The polygon table is derived data, built from "
     "the corners and stored for convenience and speed (like a materialised result); the trade-off is that it must be "
     "rebuilt when the corners change."),
    ("What are the constraints in your table, and why?",
     "PRIMARY KEY on point_id, UNIQUE on point_code (no duplicate codes), CHECK on point_type (only corner/entrance/"
     "landmark), CHECK that both spatial columns use SRID 4326 (no mixed coordinate systems), and NOT NULL on all "
     "required fields. They enforce data integrity inside the database."),
    ("What is WKT and where did you use it?",
     "Well-Known Text, the standard text representation of shapes. Query 1 outputs each point as WKT, and we built the "
     "polygon by assembling a WKT string and parsing it with STGeomFromText."),
    ("Why STLength for perimeter?",
     "For a polygon, STLength returns the total length of its boundary, which is the perimeter. On geography it is in metres."),
    ("What does GO do? Why SET QUOTED_IDENTIFIER ON?",
     "GO is a batch separator understood by SSMS/sqlcmd, not a T-SQL statement. QUOTED_IDENTIFIER (and related SET "
     "options) must be ON to create spatial indexes; SSMS has it on by default, sqlcmd does not, so the script sets it."),
    ("Why did you build it in two databases?",
     "The brief specifies PostgreSQL + PostGIS and pgAdmin, while our labs were in SQL Server. Building both shows the "
     "concepts are the same: both store GEOMETRY, both measure on the WGS 84 ellipsoid (geography), both have spatial "
     "indexes (GiST in PostGIS, grid tessellation in SQL Server), and both give 2,035.23 m² and 183.36 m."),
    ("Where are the building's coordinates stored?",
     "Every point has latitude and longitude columns plus its spatial object. The polygon table stores the building's "
     "centre (centroid_latitude 33.7156266, centroid_longitude 73.0289070) and wkt_coordinates, the full list of corners "
     "as text. Query 1 and Query 11 show them; the map's table and grid show them too."),
    ("What is a GiST index (PostGIS)?",
     "Generalized Search Tree. For geometry it stores bounding boxes in a balanced tree (an R-tree style index), so a "
     "query first compares boxes (fast) and then runs the exact test only on candidates. The <-> operator in Query 8 "
     "uses it for nearest-neighbour ordering."),
    ("What are the limitations and how could it be improved?",
     "Accuracy is limited by imagery (about 1–2 m); only one building and one floor; the polygon must be rebuilt after "
     "edits. Improvements: survey-grade GPS (RTK), all campus buildings, indoor rooms and floors, a view/trigger for the "
     "polygon, a web map front end, and a 3D or 360° walkthrough of the building."),
]
for q, a in qa:
    QA(q, a)

# ------------------------------------------------------------------ demo
H("9. Live demo checklist (for the viva)")
N("Open SSMS → connect to .\\SQLEXPRESS (Windows Authentication; if a certificate error appears, click Options >> and "
  "tick 'Trust server certificate').")
N("Object Explorer → Databases → bu_e8_spatial → Tables: show department_points and department_building_polygon.")
N("Open queries.sql, highlight each query and press F5 (or Execute). Point at the results: 47.05 m, 183.36 m, 2,035.23 m².")
N("Optional: right-click the polygon's geom value in a SELECT result and open the 'Spatial results' tab to see the building drawn inside SSMS.")
N("Open department_map.qgz in QGIS: the layers load from SQL Server; click a point with Identify Features to show its attributes.")
N("Show department_map.pdf as the final print layout.")
N("PostgreSQL version: open pgAdmin 4 → Servers → PostgreSQL 17 (password postgres) → Databases → bu_e8_spatial → "
  "Query Tool; open postgis-version/queries.sql and run each query (select it, press F5). Open "
  "department_map_postgis.qgz in QGIS to show the same map read from PostgreSQL.")

H("10. Files in the project folder")
T(["File", "What it is"], [
    ["coordinates.csv", "Deliverable 1: the 13 collected points."],
    ["schema.sql", "Deliverable 2: database, tables, constraints, spatial indexes, data, polygon."],
    ["queries.sql", "Deliverable 3: 11 spatial queries (4 required + 7 extra)."],
    ["department_map.qgz", "Deliverable 4: QGIS project (basemap + SQL Server layers + print layout)."],
    ["department_map.pdf / .png", "Deliverable 5: exported map."],
    ["screenshots/", "Deliverable 5: SSMS screenshots of each query and its results."],
    ["results/query_results.txt", "Text output of all queries."],
    ["point-picker.html", "The tool used to collect coordinates on satellite imagery."],
    ["build_map.py", "Python/PyQGIS script that builds the QGIS project and exports the map."],
    ["postgis-version/", "The same schema and queries written for PostgreSQL + PostGIS."],
    ["setup.bat / setup.ps1", "One-step setup on a new PC: builds the database, runs the queries and the map."],
    ["setup_postgres.bat / .ps1", "The same one-step setup for PostgreSQL + PostGIS."],
    ["department_map_postgis.*", "The same map, read live from PostgreSQL."],
    ["screenshots/pgadmin/", "pgAdmin 4 screenshots of the PostGIS queries."],
    ["README.md", "Project overview and setup instructions (GitHub front page)."],
    ["VIVA_PREP.docx", "This document."],
], widths=[5, 11.5])

# ------------------------------------------------------------------ appendix
doc.add_page_break()
H("Appendix: outputs")
IMG(os.path.join(HERE, "department_map.png"), "Final QGIS print layout (department_map.png)", 16.5)
for folder, tag in ((os.path.join(HERE, "screenshots"), "SSMS"), (os.path.join(HERE, "screenshots", "pgadmin"), "pgAdmin")):
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            if name.lower().endswith(".png"):
                IMG(os.path.join(folder, name), f"{tag}: {name[:-4].replace('_', ' ')}", 16.5)

out = os.path.join(HERE, "VIVA_PREP.docx")
doc.save(out)
print("saved", out)
