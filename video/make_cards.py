"""Title/explainer cards and lower-third captions for the project video (1920x1080)."""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cards")
os.makedirs(OUT, exist_ok=True)
W, H = 1920, 1080
INK, INK2, GOLD, PINK, WHITE, MUTED = "#12232e", "#1b3342", "#ffc93c", "#ff2e7e", "#ffffff", "#a9bac4"
F = "C:/Windows/Fonts/"


def font(size, bold=False):
    return ImageFont.truetype(F + ("segoeuib.ttf" if bold else "segoeui.ttf"), size)


def base():
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    d.rectangle([0, H - 14, W, H], fill=GOLD)
    return im, d


def text(d, xy, s, size, color=WHITE, bold=False, anchor="la"):
    d.text(xy, s, font=font(size, bold), fill=color, anchor=anchor)


def save(im, name):
    im.save(os.path.join(OUT, name + ".png"))
    print("card", name)


# 1. title -----------------------------------------------------------------
im, d = base()
text(d, (140, 300), "ADBMS SEMESTER PROJECT", 34, GOLD, True)
text(d, (140, 370), "Spatial Database & GIS Map", 96, WHITE, True)
text(d, (140, 490), "Department Building — Bahria University Islamabad, E-8 Campus", 48, WHITE)
text(d, (140, 600), "SQL Server  ·  PostgreSQL + PostGIS  ·  QGIS  ·  WGS 84 (EPSG:4326)", 34, MUTED)
save(im, "01_title")

# 2. problem & goal ----------------------------------------------------------
im, d = base()
text(d, (140, 150), "The problem", 40, GOLD, True)
text(d, (140, 215), "OpenStreetMap shows only the outer boundary of", 60, WHITE, True)
text(d, (140, 295), "Bahria E-8. No buildings are mapped inside.", 60, WHITE, True)
text(d, (140, 450), "Our goal: model our department building as real spatial data", 40, MUTED)
steps = [("1", "Capture", "real coordinates of corners and entrances"),
         ("2", "Store", "them as spatial objects in an advanced DBMS"),
         ("3", "Analyse", "with spatial SQL: distance, area, perimeter"),
         ("4", "Visualise", "live in a GIS over satellite imagery")]
y = 560
for n, a, b in steps:
    d.ellipse([140, y, 200, y + 60], fill=GOLD)
    text(d, (170, y + 30), n, 34, INK, True, "mm")
    text(d, (230, y + 6), a, 40, WHITE, True)
    text(d, (480, y + 10), b, 36, MUTED)
    y += 95
save(im, "02_problem")

# 3. how it fits together ------------------------------------------------------
im, d = base()
text(d, (140, 130), "How the system fits together", 56, WHITE, True)
boxes = [("Capture", "Point picker on\nsatellite imagery", "13 points, WGS 84"),
         ("Store", "SQL Server 2022\nPostgreSQL 17\n+ PostGIS 3.7", "geometry + geography"),
         ("Analyse", "Spatial SQL\n11 queries", "metres, m², indexes"),
         ("Visualise", "QGIS 3.44\nlive database layers", "map + print layout")]
bw, bh, gap, x0, y0 = 360, 330, 80, 140, 330
for i, (h, body, foot) in enumerate(boxes):
    x = x0 + i * (bw + gap)
    d.rounded_rectangle([x, y0, x + bw, y0 + bh], 22, fill=INK2, outline=GOLD if i == 1 else "#2c4a5c", width=4)
    text(d, (x + 30, y0 + 30), h, 46, GOLD, True)
    yy = y0 + 110
    for line in body.split("\n"):
        text(d, (x + 30, yy), line, 32, WHITE); yy += 46
    text(d, (x + 30, y0 + bh - 60), foot, 28, MUTED)
    if i < 3:
        ax = x + bw + 12
        d.polygon([(ax, y0 + bh / 2 - 22), (ax + gap - 24, y0 + bh / 2), (ax, y0 + bh / 2 + 22)], fill=GOLD)
text(d, (140, 760), "QGIS reads the tables directly from the database, so the map always shows the current data.", 34, MUTED)
save(im, "03_architecture")

# 4. key concepts --------------------------------------------------------------
im, d = base()
text(d, (140, 120), "Key ADBMS concepts we used", 56, WHITE, True)
cols = [("GEOMETRY", ["Flat plane, units in degrees", "Used for drawing (QGIS) and WKT",
                      "geometry::Point(longitude, latitude)"]),
        ("GEOGRAPHY", ["Round Earth (WGS 84 ellipsoid)", "Real metres and square metres",
                       "geography::Point(latitude, longitude)"]),
        ("SPATIAL INDEX", ["SQL Server: grid tessellation", "PostGIS: GiST (bounding boxes)",
                           "Fast search: index filter, then exact test"])]
for i, (h, lines) in enumerate(cols):
    x = 140 + i * 560
    d.rounded_rectangle([x, 260, x + 520, 700], 22, fill=INK2)
    text(d, (x + 36, 296), h, 40, GOLD, True)
    yy = 380
    for ln in lines:
        text(d, (x + 36, yy), ln, 27, WHITE); yy += 90
text(d, (140, 780), "Polygon built in SQL from the ordered corners, ring closed, and re-oriented for geography (left-hand rule).", 32, MUTED)
save(im, "04_concepts")

# 5. results -----------------------------------------------------------------------
im, d = base()
text(d, (140, 120), "Results: identical in SQL Server and PostgreSQL", 56, WHITE, True)
figs = [("2,035.23 m²", "footprint area"), ("183.36 m", "perimeter"), ("47.05 m", "main entrance → masjid corner"),
        ("8 + 5", "corners + entrances"), ("33.7156266 N\n73.0289070 E", "building centre"), ("3 of 5", "entrances off the main outline")]
for i, (v, c) in enumerate(figs):
    x = 140 + (i % 3) * 560; y = 270 + (i // 3) * 330
    d.rounded_rectangle([x, y, x + 520, y + 280], 22, fill=INK2)
    yy = y + 40
    for line in v.split("\n"):
        text(d, (x + 36, yy), line, 58 if "\n" not in v else 46, GOLD, True); yy += 70
    text(d, (x + 36, y + 210), c, 30, MUTED)
save(im, "05_results")

# 6. closing -----------------------------------------------------------------------
im, d = base()
text(d, (W // 2, 400), "Thank you", 110, WHITE, True, "mm")
text(d, (W // 2, 530), "Spatial database & GIS map of the department building, Bahria University E-8", 38, MUTED, False, "mm")
text(d, (W // 2, 640), "github.com/sameer-hassan01/bahria-e8-spatial-gis", 40, GOLD, True, "mm")
save(im, "06_closing")

# lower-third captions (transparent) ---------------------------------------------------
captions = {
    "lt_capture": ("1  Data collection", "Corners and entrances placed on satellite imagery (GPS unreliable on campus)"),
    "lt_schema": ("2  Database design", "SQL Server 2022: tables, constraints, geometry + geography columns"),
    "lt_queries": ("3  Spatial SQL", "Distances in metres, area, perimeter, containment, coordinates"),
    "lt_postgis": ("4  PostgreSQL + PostGIS", "The same database in pgAdmin 4, as specified in the brief"),
    "lt_qgis": ("5  Live GIS map in QGIS", "Layers read directly from the database"),
    "lt_layout": ("6  Final map layout", "Lat/long grid, north arrow, scale bar, locator, coordinates table"),
}
for name, (title, sub) in captions.items():
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tw = max(d.textlength(title, font=font(44, True)), d.textlength(sub, font=font(28))) + 100
    d.rounded_rectangle([60, H - 210, 60 + tw, H - 60], 18, fill=(18, 35, 46, 235))
    d.rectangle([60, H - 210, 72, H - 60], fill=GOLD)
    text(d, (100, H - 192), title, 44, WHITE, True)
    text(d, (100, H - 118), sub, 28, "#c9d6df")
    im.save(os.path.join(OUT, name + ".png"))
    print("caption", name)
