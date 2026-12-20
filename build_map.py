"""
Builds the QGIS deliverables for the ADBMS project, without opening the QGIS window.

  SQL Server (default):   department_map.qgz / .pdf / .png
  PostgreSQL + PostGIS:   department_map_postgis.qgz / .pdf / .png   (set BU_BACKEND=postgres)

Run with QGIS's own Python (setup.ps1 / setup_postgres.ps1 do this for you):
  "C:\\Program Files\\QGIS 3.44.x\\bin\\python-qgis-ltr.bat" build_map.py

Environment variables:
  BU_BACKEND      mssql (default) | postgres
  BU_SQL_SERVER   SQL Server instance, default localhost\\SQLEXPRESS
  BU_PG_HOST / BU_PG_PORT / BU_PG_USER / BU_PG_PASSWORD   PostgreSQL login (default localhost / 5432 / postgres / postgres)
"""
import os
import sys
from datetime import date
from urllib.parse import quote

from qgis.core import (
    Qgis, QgsApplication, QgsProject, QgsRasterLayer, QgsVectorLayer, QgsDataSourceUri,
    QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsFillSymbol, QgsMarkerSymbol, QgsLineSymbol,
    QgsSimpleLineSymbolLayer, QgsCategorizedSymbolRenderer, QgsRendererCategory, QgsSingleSymbolRenderer,
    QgsPalLayerSettings, QgsTextFormat, QgsTextBufferSettings, QgsVectorLayerSimpleLabeling,
    QgsPrintLayout, QgsLayoutItemMap, QgsLayoutItemLabel, QgsLayoutItemLegend, QgsLayoutItemScaleBar,
    QgsLayoutItemPicture, QgsLayoutItemAttributeTable, QgsLayoutFrame, QgsLayoutItemShape,
    QgsLayoutItemMapGrid, QgsLayoutItemMapOverview, QgsLayoutPoint, QgsLayoutSize, QgsUnitTypes,
    QgsLayoutExporter, QgsDistanceArea, QgsProviderRegistry, QgsSymbolLayerUtils, QgsPathResolver,
    QgsLayoutMeasurement, QgsWkbTypes, QgsRectangle, QgsLegendStyle, QgsReferencedRectangle,
    QgsLayoutTableStyle, QgsLayoutTable,
)
from qgis.core import QgsField
from qgis.PyQt.QtCore import Qt, QMetaType
from qgis.PyQt.QtGui import QColor, QFont

OUT = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.environ.get("BU_BACKEND", "mssql").lower()
DB = "bu_e8_spatial"
STEM = "department_map" if BACKEND == "mssql" else "department_map_postgis"

# palette
INK = "#12232e"        # header band, text
MUTED = "#5b6b75"
GOLD = "#ffc93c"       # building
PINK = "#ff2e7e"       # entrances
PAPER = "#ffffff"

app = QgsApplication([], False)
app.initQgis()

proj = QgsProject.instance()
proj.clear()
proj.setTitle("Department Building - Bahria University E-8 (ADBMS)")
proj.setCrs(QgsCoordinateReferenceSystem("EPSG:3857"))   # web-mercator, matches the satellite tiles
proj.setEllipsoid("EPSG:7030")                           # WGS 84 ellipsoid for measurements

# ---------------------------------------------------------------- 1. basemap
tile_url = "https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}"
sat = QgsRasterLayer(f"type=xyz&url={quote(tile_url, safe=':/')}&zmin=0&zmax=20", "Google Satellite", "wms")
if not sat.isValid():
    sys.exit("Satellite basemap failed to load")
# calm the imagery a little so the survey data stands out
sat.brightnessFilter().setBrightness(-12)
sat.brightnessFilter().setContrast(8)
sat.hueSaturationFilter().setSaturation(-35)

# ---------------------------------------------------------------- 2. data layers
if BACKEND == "postgres":
    PG = dict(host=os.environ.get("BU_PG_HOST", "localhost"), port=os.environ.get("BU_PG_PORT", "5432"),
              user=os.environ.get("BU_PG_USER", "postgres"), password=os.environ.get("BU_PG_PASSWORD", "postgres"))

    def make_uri(table, key, wkb):
        u = QgsDataSourceUri()
        u.setConnection(PG["host"], PG["port"], DB, PG["user"], PG["password"])
        u.setDataSource("public", table, "geom", "", key)
        u.setSrid("4326")
        u.setWkbType(wkb)
        return u
    PROVIDER, SOURCE = "postgres", "PostgreSQL + PostGIS"
    MEASURE_SQL = ("SELECT ST_Area(geom::geography), ST_Perimeter(geom::geography) "
                   "FROM department_building_polygon")
else:
    HOST = os.environ.get("BU_SQL_SERVER", r"localhost\SQLEXPRESS")

    def make_uri(table, key, wkb):
        u = QgsDataSourceUri()
        u.setConnection(HOST, "", DB, "", "")       # host, port, db, user, password; empty user -> Windows login
        u.setDataSource("dbo", table, "geom", "", key)
        u.setSrid("4326")
        u.setWkbType(wkb)
        return u
    PROVIDER, SOURCE = "mssql", "Microsoft SQL Server"
    MEASURE_SQL = "SELECT geog.STArea(), geog.STLength() FROM dbo.department_building_polygon"


def load(table, key, wkb, name):
    u = make_uri(table, key, wkb)
    lyr = QgsVectorLayer(u.uri(False), name, PROVIDER)
    if not lyr.isValid():
        sys.exit(f"Could not load {table} from {SOURCE}: {lyr.error().summary()}")
    return lyr, u


poly, poly_uri = load("department_building_polygon", "building_id", QgsWkbTypes.Polygon, "Department building footprint")
pts, _ = load("department_points", "point_id", QgsWkbTypes.Point, "Surveyed points")
print(f"Loaded from {SOURCE}: {pts.featureCount()} points, {poly.featureCount()} polygon")

for field, alias in (("point_code", "Code"), ("label", "Label")):
    pts.setFieldAlias(pts.fields().indexOf(field), alias)
# coordinates shown with all 7 decimals (a plain float would drop trailing zeros)
for name, expr, alias in (("lat_7dp", 'format_number("latitude", 7)', "Latitude"),
                          ("lon_7dp", 'format_number("longitude", 7)', "Longitude")):
    idx = pts.addExpressionField(expr, QgsField(name, QMetaType.QString))
    pts.setFieldAlias(pts.fields().indexOf(name), alias)


def txt(size, color=INK, bold=False, buffer=None, family="Arial"):
    f = QgsTextFormat()
    fnt = QFont(family)
    fnt.setBold(bold)
    f.setFont(fnt)
    f.setSize(size)
    f.setColor(QColor(color))
    if buffer:
        b = QgsTextBufferSettings()
        b.setEnabled(True)
        b.setSize(buffer[1])
        b.setColor(QColor(buffer[0]))
        f.setBuffer(b)
    return f


# ---------------------------------------------------------------- 3. styling
# Footprint: translucent gold fill, white casing under a gold outline (reads on any imagery)
fill = QgsFillSymbol.createSimple({"color": "255,201,60,70", "outline_style": "no"})
casing = QgsSimpleLineSymbolLayer(QColor(255, 255, 255, 230), 1.6)
edge = QgsSimpleLineSymbolLayer(QColor(GOLD), 0.9)
fill.appendSymbolLayer(casing)
fill.appendSymbolLayer(edge)
poly.setRenderer(QgsSingleSymbolRenderer(fill))

pl = QgsPalLayerSettings()
pl.fieldName = "'Department building'"
pl.isExpression = True
pl.setFormat(txt(10, "#ffffff", True, ("#12232e", 1.0)))
pl.placement = Qgis.LabelPlacement.OverPoint
poly.setLabeling(QgsVectorLayerSimpleLabeling(pl))
poly.setLabelsEnabled(True)


def marker(shape, color, size, outline="#12232e"):
    return QgsMarkerSymbol.createSimple({"name": shape, "color": color, "size": str(size),
                                         "outline_color": outline, "outline_width": "0.45"})


pts.setRenderer(QgsCategorizedSymbolRenderer("point_type", [
    QgsRendererCategory("corner", marker("circle", GOLD, 3.2), "Building corner (C01–C08)"),
    QgsRendererCategory("entrance", marker("triangle", PINK, 3.8, "#ffffff"), "Entrance (E01–E05)"),
    QgsRendererCategory("landmark", marker("square", "#3ad1ff", 3.2), "Landmark"),
]))

lab = QgsPalLayerSettings()
lab.fieldName = "point_code"
lab.setFormat(txt(7.5, INK, True, ("#ffffff", 0.8)))
lab.placement = Qgis.LabelPlacement.OrderedPositionsAroundPoint
lab.dist = 0.9
pts.setLabeling(QgsVectorLayerSimpleLabeling(lab))
pts.setLabelsEnabled(True)

for lyr in (sat, poly, pts):
    proj.addMapLayer(lyr, False)
root = proj.layerTreeRoot()
for lyr in (pts, poly, sat):   # points on top, polygon second, satellite at the bottom
    root.addLayer(lyr)

# ---------------------------------------------------------------- 4. figures straight from the database
try:
    conn = QgsProviderRegistry.instance().providerMetadata(PROVIDER).createConnection(poly_uri.uri(False), {})
    row = conn.executeSql(MEASURE_SQL)[0]
    area, perim = float(row[0]), float(row[1])
except Exception as ex:
    print("Measuring in QGIS instead of the database:", ex)
    da = QgsDistanceArea()
    da.setSourceCrs(poly.crs(), proj.transformContext())
    da.setEllipsoid("EPSG:7030")
    g = next(poly.getFeatures()).geometry()
    area, perim = da.measureArea(g), da.measurePerimeter(g)
n_corner = sum(1 for f in pts.getFeatures() if f["point_type"] == "corner")
n_entr = sum(1 for f in pts.getFeatures() if f["point_type"] == "entrance")

# ---------------------------------------------------------------- 5. layout (A4 landscape)
layout = QgsPrintLayout(proj)
layout.initializeDefaults()
layout.setName("Department Map")
page = layout.pageCollection().page(0)
page.setPageSize("A4", page.Landscape)
mm = QgsUnitTypes.LayoutMillimeters


def rect(x, y, w, h, color, stroke=None):
    s = QgsLayoutItemShape(layout)
    s.setShapeType(QgsLayoutItemShape.Rectangle)
    props = {"color": color, "outline_style": "no"} if not stroke else {"color": color, "outline_color": stroke, "outline_width": "0.25"}
    s.setSymbol(QgsFillSymbol.createSimple(props))
    s.attemptMove(QgsLayoutPoint(x, y, mm))
    s.attemptResize(QgsLayoutSize(w, h, mm))
    layout.addLayoutItem(s)
    return s


def label(text, x, y, w, h, fmt, halign=Qt.AlignLeft, valign=Qt.AlignTop):
    it = QgsLayoutItemLabel(layout)
    it.setText(text)
    it.setTextFormat(fmt)
    it.setHAlign(halign)
    it.setVAlign(valign)
    it.attemptMove(QgsLayoutPoint(x, y, mm))
    it.attemptResize(QgsLayoutSize(w, h, mm))
    layout.addLayoutItem(it)
    return it


# header band
rect(0, 0, 297, 21, INK)
rect(0, 21, 297, 1.2, GOLD)
label("Department Building — Bahria University Islamabad, E-8 Campus", 10, 3.5, 230, 9, txt(17, "#ffffff", True))
label(f"Spatial database & GIS map  ·  {SOURCE} spatial data  ·  WGS 84 (EPSG:4326)", 10, 12.6, 230, 6,
      txt(8.5, "#c9d6df"))
label("ADBMS semester project", 200, 6.5, 87, 6, txt(9, GOLD, True), Qt.AlignRight)

# main map (inset from the page so the coordinate frame and labels fit)
MX, MY, MW, MH = 16, 30, 178, 164
mp = QgsLayoutItemMap(layout)
mp.attemptMove(QgsLayoutPoint(MX, MY, mm))
mp.attemptResize(QgsLayoutSize(MW, MH, mm))
xf = QgsCoordinateTransform(poly.crs(), proj.crs(), proj)
ext = xf.transformBoundingBox(next(poly.getFeatures()).geometry().boundingBox())   # real polygon bounds
cx, cy = ext.center().x(), ext.center().y()
w, h = ext.width() * 1.55, ext.height() * 1.55
if w / h < MW / MH:
    w = h * MW / MH
else:
    h = w * MH / MW
mp.setExtent(QgsRectangle(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
mp.setLayers([pts, poly, sat])
mp.setKeepLayerSet(True)
mp.setFrameEnabled(True)
mp.setFrameStrokeWidth(QgsLayoutMeasurement(0.3, mm))
layout.addLayoutItem(mp)
proj.viewSettings().setDefaultViewExtent(   # starting view when the project is opened in QGIS
    QgsReferencedRectangle(QgsRectangle(cx - w * 0.6, cy - h * 0.6, cx + w * 0.6, cy + h * 0.6), proj.crs()))

# latitude / longitude grid around the map
grid = QgsLayoutItemMapGrid("Lat/Lon", mp)
mp.grids().addGrid(grid)
grid.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
grid.setUnits(QgsLayoutItemMapGrid.MapUnit)
grid.setIntervalX(0.0002)
grid.setIntervalY(0.0002)
grid.setStyle(QgsLayoutItemMapGrid.Solid)
grid.setGridLineColor(QColor(255, 255, 255, 70))
grid.setGridLineWidth(0.12)
grid.setFrameStyle(QgsLayoutItemMapGrid.Zebra)
grid.setFrameWidth(1.4)
grid.setFramePenSize(0.2)
grid.setFrameFillColor1(QColor(INK))
grid.setFrameFillColor2(QColor("#ffffff"))
grid.setAnnotationEnabled(True)
grid.setAnnotationFormat(QgsLayoutItemMapGrid.Decimal)
grid.setAnnotationPrecision(4)
grid.setAnnotationFrameDistance(1.2)
grid.setAnnotationTextFormat(txt(6, MUTED))
for side in (QgsLayoutItemMapGrid.Left, QgsLayoutItemMapGrid.Right, QgsLayoutItemMapGrid.Top, QgsLayoutItemMapGrid.Bottom):
    grid.setAnnotationPosition(QgsLayoutItemMapGrid.OutsideMapFrame, side)
grid.setAnnotationDisplay(QgsLayoutItemMapGrid.LatitudeOnly, QgsLayoutItemMapGrid.Left)
grid.setAnnotationDisplay(QgsLayoutItemMapGrid.LatitudeOnly, QgsLayoutItemMapGrid.Right)
grid.setAnnotationDisplay(QgsLayoutItemMapGrid.LongitudeOnly, QgsLayoutItemMapGrid.Top)
grid.setAnnotationDisplay(QgsLayoutItemMapGrid.LongitudeOnly, QgsLayoutItemMapGrid.Bottom)
grid.setAnnotationDirection(QgsLayoutItemMapGrid.Vertical, QgsLayoutItemMapGrid.Left)
grid.setAnnotationDirection(QgsLayoutItemMapGrid.Vertical, QgsLayoutItemMapGrid.Right)
grid.setAnnotationDirection(QgsLayoutItemMapGrid.Horizontal, QgsLayoutItemMapGrid.Top)
grid.setAnnotationDirection(QgsLayoutItemMapGrid.Horizontal, QgsLayoutItemMapGrid.Bottom)
mp.updateBoundingRect()

# north arrow (top-right inside the map, on a soft white disc)
disc = QgsLayoutItemShape(layout)
disc.setShapeType(QgsLayoutItemShape.Ellipse)
disc.setSymbol(QgsFillSymbol.createSimple({"color": "255,255,255,225", "outline_color": INK, "outline_width": "0.3"}))
disc.attemptMove(QgsLayoutPoint(MX + MW - 19, MY + 4, mm))
disc.attemptResize(QgsLayoutSize(15, 15, mm))
layout.addLayoutItem(disc)
na = QgsLayoutItemPicture(layout)
na.setPicturePath(QgsSymbolLayerUtils.svgSymbolNameToPath("arrows/NorthArrow_04.svg", QgsPathResolver()))
na.setLinkedMap(mp)
na.setNorthMode(QgsLayoutItemPicture.GridNorth)
na.setSvgFillColor(QColor(INK))       # dark arrow and "N" on the white disc
na.setSvgStrokeColor(QColor(INK))
na.attemptMove(QgsLayoutPoint(MX + MW - 17, MY + 5.5, mm))
na.attemptResize(QgsLayoutSize(11, 12, mm))
layout.addLayoutItem(na)

# scale bar (bottom-left inside the map)
sb = QgsLayoutItemScaleBar(layout)
sb.setStyle("Single Box")
sb.setLinkedMap(mp)
sb.setUnits(QgsUnitTypes.DistanceMeters)
sb.setUnitLabel("m")
sb.setUnitsPerSegment(10)
sb.setNumberOfSegments(4)
sb.setNumberOfSegmentsLeft(0)
sb.setHeight(2.2)
sb.setTextFormat(txt(7, INK))
sb.setBackgroundEnabled(True)
sb.setBackgroundColor(QColor(255, 255, 255, 215))
sb.setBoxContentSpace(1.6)
sb.attemptMove(QgsLayoutPoint(MX + 4, MY + MH - 14, mm))
layout.addLayoutItem(sb)
sb.update()

# ---------------- right panel
PX, PW = 205, 84

# locator inset: where the building sits on campus
label("Location on campus", PX, 29, PW, 5, txt(8, MUTED, True))
inset = QgsLayoutItemMap(layout)
inset.attemptMove(QgsLayoutPoint(PX, 34, mm))
inset.attemptResize(QgsLayoutSize(PW, 44, mm))
iw = 900.0
inset.setExtent(QgsRectangle(cx - iw / 2, cy - iw * 44 / PW / 2, cx + iw / 2, cy + iw * 44 / PW / 2))
inset.setLayers([sat])               # the pink box marks the main map; no labels at this scale
inset.setKeepLayerSet(True)
inset.setFrameEnabled(True)
inset.setFrameStrokeWidth(QgsLayoutMeasurement(0.3, mm))
layout.addLayoutItem(inset)
ov = QgsLayoutItemMapOverview("main map extent", inset)
inset.overviews().addOverview(ov)
ov.setLinkedMap(mp)
ov.setFrameSymbol(QgsFillSymbol.createSimple({"color": "255,46,126,60", "outline_color": PINK, "outline_width": "0.6"}))

# key figures, read from the database
cards = [(f"{area:,.0f} m²", "footprint area"), (f"{perim:,.1f} m", "perimeter"), (f"{n_corner} + {n_entr}", "corners + entrances")]
cw = PW / 3
for i, (val, cap) in enumerate(cards):
    x = PX + i * cw
    rect(x + (0.8 if i else 0), 82, cw - 0.8, 17, "#f1f4f6")
    label(val, x + 2, 84, cw - 4, 7, txt(12.5, INK, True))
    label(cap, x + 2, 92, cw - 4, 5, txt(6.5, MUTED))
label(f"Measured with {'geography' if BACKEND == 'mssql' else 'geom::geography'} on the WGS 84 ellipsoid",
      PX, 100, PW, 4, txt(6, MUTED))

# legend (survey layers only, not the basemap)
label("Legend", PX, 104, PW, 5, txt(8, MUTED, True))
lg = QgsLayoutItemLegend(layout)
lg.setTitle("")
lg.setLinkedMap(mp)
lg.setAutoUpdateModel(False)
lroot = lg.model().rootGroup()
for node in list(lroot.findLayers()):
    if node.layerId() == sat.id():
        lroot.removeChildNode(node)
lg.setLegendFilterByMapEnabled(True)
for s, size, bold in ((QgsLegendStyle.Title, 9, True), (QgsLegendStyle.Group, 8, True),
                      (QgsLegendStyle.Subgroup, 8, True), (QgsLegendStyle.SymbolLabel, 7.5, False)):
    st = lg.style(s)
    st.setTextFormat(txt(size, INK, bold))
    lg.setStyle(s, st)
lg.setSymbolHeight(3.5)
lg.setSymbolWidth(5)
lg.setBackgroundEnabled(False)
lg.setFrameEnabled(False)
lg.setResizeToContents(False)
lg.setBoxSpace(1.0)
lg.attemptMove(QgsLayoutPoint(PX - 1.0, 107, mm))
lg.attemptResize(QgsLayoutSize(PW, 27, mm))
layout.addLayoutItem(lg)

# coordinates table
label("Surveyed coordinates (WGS 84)", PX, 136, PW, 5, txt(8, MUTED, True))
tbl = QgsLayoutItemAttributeTable(layout)
tbl.setVectorLayer(pts)
tbl.setMaximumNumberOfFeatures(30)
tbl.setDisplayedFields(["point_code", "label", "lat_7dp", "lon_7dp"])
tbl.setHeaderTextFormat(txt(6.5, "#ffffff", True))
tbl.setContentTextFormat(txt(6, INK))
tbl.setCellMargin(0.9)
tbl.setGridStrokeWidth(0.1)
tbl.setGridColor(QColor("#d5dde2"))
tbl.setHorizontalGrid(True)
tbl.setVerticalGrid(False)
hdr = QgsLayoutTableStyle()
hdr.enabled = True
hdr.cellBackgroundColor = QColor(INK)
tbl.setCellStyle(QgsLayoutTable.HeaderRow, hdr)
odd = QgsLayoutTableStyle()
odd.enabled = True
odd.cellBackgroundColor = QColor("#f1f4f6")
tbl.setCellStyle(QgsLayoutTable.OddRows, odd)
layout.addMultiFrame(tbl)
fr = QgsLayoutFrame(layout, tbl)
fr.attemptMove(QgsLayoutPoint(PX, 141, mm))
fr.attemptResize(QgsLayoutSize(PW, 57, mm))
tbl.addFrame(fr)

# footer
rect(0, 201, 297, 9, "#f1f4f6")
label(f"Data: {SOURCE} database '{DB}' (read live)  ·  Points placed on satellite imagery (GPS unreliable on campus)  ·  "
      f"Basemap: Google Satellite  ·  Map: QGIS  ·  {date.today():%d %B %Y}",
      10, 203.2, 277, 5, txt(6.5, MUTED))

proj.layoutManager().addLayout(layout)

# ---------------------------------------------------------------- 6. export + save
exp = QgsLayoutExporter(layout)
pdf = exp.exportToPdf(os.path.join(OUT, STEM + ".pdf"), QgsLayoutExporter.PdfExportSettings())
img = QgsLayoutExporter.ImageExportSettings()
img.dpi = 220
png = exp.exportToImage(os.path.join(OUT, STEM + ".png"), img)
print("PDF export:", "OK" if pdf == QgsLayoutExporter.Success else pdf)
print("PNG export:", "OK" if png == QgsLayoutExporter.Success else png)
print("Project saved:", proj.write(os.path.join(OUT, STEM + ".qgz")))

app.exitQgis()
