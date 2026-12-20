"""
Builds the QGIS deliverables for the ADBMS project, without opening the QGIS window:
  department_map.qgz  - saved QGIS project (basemap + SQL Server layers + print layout)
  department_map.pdf  - exported print layout
  department_map.png  - same layout as an image

Run with QGIS's own Python (setup.ps1 does this for you):
  "C:\\Program Files\\QGIS 3.44.x\\bin\\python-qgis-ltr.bat" build_map.py
Requires the bu_e8_spatial database (run schema.sql first).
"""
import os
import sys
from datetime import date
from urllib.parse import quote

from qgis.core import (
    QgsApplication, QgsProject, QgsRasterLayer, QgsVectorLayer, QgsDataSourceUri,
    QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsFillSymbol, QgsMarkerSymbol,
    QgsCategorizedSymbolRenderer, QgsRendererCategory, QgsPalLayerSettings, QgsTextFormat,
    QgsTextBufferSettings, QgsVectorLayerSimpleLabeling, QgsPrintLayout, QgsLayoutItemMap,
    QgsLayoutItemLabel, QgsLayoutItemLegend, QgsLayoutItemScaleBar, QgsLayoutItemPicture,
    QgsLayoutItemAttributeTable, QgsLayoutFrame, QgsLayoutTableColumn, QgsLayoutPoint,
    QgsLayoutSize, QgsUnitTypes, QgsLayoutExporter, QgsDistanceArea, QgsProviderRegistry,
    QgsSymbolLayerUtils, QgsPathResolver, QgsLayoutMeasurement, QgsWkbTypes, QgsRectangle,
    QgsLegendStyle, QgsReferencedRectangle,
)
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor, QFont

OUT = os.path.dirname(os.path.abspath(__file__))
# SQL Server instance: set BU_SQL_SERVER to override (setup.ps1 does this), e.g. "localhost" or ".\MSSQLSERVER01"
HOST = os.environ.get("BU_SQL_SERVER", r"localhost\SQLEXPRESS")
DB = "bu_e8_spatial"

app = QgsApplication([], False)
app.initQgis()

proj = QgsProject.instance()
proj.clear()
proj.setTitle("Department Building - Bahria University E-8 (ADBMS)")
proj.setCrs(QgsCoordinateReferenceSystem("EPSG:3857"))   # web-mercator, matches the satellite tiles
proj.setEllipsoid("EPSG:7030")                           # WGS 84 ellipsoid for measurements

# ---------- 1. Google Satellite basemap (XYZ tiles, as in the project guide) ----------
tile_url = "https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}"
sat = QgsRasterLayer(f"type=xyz&url={quote(tile_url, safe=':/')}&zmin=0&zmax=20", "Google Satellite", "wms")
if not sat.isValid():
    sys.exit("Satellite basemap failed to load")

# ---------- 2. Layers straight from SQL Server (MSSQL provider, Windows authentication) ----------
def mssql_layer(table, key, wkb, name):
    uri = QgsDataSourceUri()
    uri.setConnection(HOST, "", DB, "", "")          # host, port, db, user, password; empty user -> Windows login
    uri.setDataSource("dbo", table, "geom", "", key)
    uri.setSrid("4326")
    uri.setWkbType(wkb)
    lyr = QgsVectorLayer(uri.uri(), name, "mssql")
    if not lyr.isValid():
        sys.exit(f"Could not load {table} from SQL Server: {lyr.error().summary()}")
    return lyr, uri

poly, poly_uri = mssql_layer("department_building_polygon", "building_id", QgsWkbTypes.Polygon, "Department building footprint")
pts, _ = mssql_layer("department_points", "point_id", QgsWkbTypes.Point, "Department points")
print(f"Loaded from SQL Server: {pts.featureCount()} points, {poly.featureCount()} polygon")

# ---------- 3. Styling ----------
# Footprint: 35% opacity fill + bright outline
poly.setRenderer(poly.renderer().__class__(QgsFillSymbol.createSimple({
    "color": "255,216,74,89", "outline_color": "255,216,74,255", "outline_width": "0.9",
})))

def marker(shape, color):
    return QgsMarkerSymbol.createSimple({
        "name": shape, "color": color, "size": "3.4",
        "outline_color": "0,0,0,255", "outline_width": "0.5",
    })

pts.setRenderer(QgsCategorizedSymbolRenderer("point_type", [
    QgsRendererCategory("corner",   marker("circle",   "255,216,74,255"), "Corner (C)"),
    QgsRendererCategory("entrance", marker("triangle", "255,46,126,255"), "Entrance (E)"),
    QgsRendererCategory("landmark", marker("square",   "58,209,255,255"), "Landmark (L)"),
]))

# Labels: code + label, white text buffer for readability over imagery
fmt = QgsTextFormat()
fmt.setFont(QFont("Arial"))
fmt.setSize(7)
fmt.setColor(QColor("black"))
buf = QgsTextBufferSettings()
buf.setEnabled(True)
buf.setSize(0.9)
buf.setColor(QColor("white"))
fmt.setBuffer(buf)
pal = QgsPalLayerSettings()
pal.fieldName = "point_code + ' ' + label"
pal.isExpression = True
pal.setFormat(fmt)
pal.placement = QgsPalLayerSettings.OrderedPositionsAroundPoint
pal.dist = 1.2
pts.setLabeling(QgsVectorLayerSimpleLabeling(pal))
pts.setLabelsEnabled(True)

# Layer order: points on top, polygon second, satellite at bottom
for lyr in (sat, poly, pts):
    proj.addMapLayer(lyr, False)
root = proj.layerTreeRoot()
for lyr in (pts, poly, sat):
    root.addLayer(lyr)

# ---------- 4. Key figures straight from SQL Server (same as Query 3) ----------
area = perim = None
try:
    conn = QgsProviderRegistry.instance().providerMetadata("mssql").createConnection(poly_uri.uri(), {})
    row = conn.executeSql("SELECT geog.STArea(), geog.STLength() FROM dbo.department_building_polygon")[0]
    area, perim = float(row[0]), float(row[1])
    src = "SQL Server geography (Query 3)"
except Exception as ex:
    print("SQL query via QGIS failed, measuring in QGIS instead:", ex)
    da = QgsDistanceArea()
    da.setSourceCrs(poly.crs(), proj.transformContext())
    da.setEllipsoid("EPSG:7030")
    g = next(poly.getFeatures()).geometry()
    area, perim = da.measureArea(g), da.measurePerimeter(g)
    src = "QGIS ellipsoidal measurement"

# ---------- 5. Print layout (A4 landscape) ----------
layout = QgsPrintLayout(proj)
layout.initializeDefaults()
layout.setName("Department Map")
page = layout.pageCollection().page(0)
page.setPageSize("A4", page.Landscape)
mm = QgsUnitTypes.LayoutMillimeters

def add_label(text, x, y, w, h, size, bold=False, color="#101418"):
    it = QgsLayoutItemLabel(layout)
    it.setText(text)
    f = QgsTextFormat()
    fnt = QFont("Arial")
    fnt.setBold(bold)
    f.setFont(fnt)
    f.setSize(size)
    f.setColor(QColor(color))
    it.setTextFormat(f)
    it.attemptMove(QgsLayoutPoint(x, y, mm))
    it.attemptResize(QgsLayoutSize(w, h, mm))
    layout.addLayoutItem(it)
    return it

add_label("Department Building — Bahria University Islamabad (E-8 Campus)", 10, 7, 277, 10, 17, bold=True)
add_label("Spatial database & GIS map  ·  SQL Server 2022 spatial (geometry / geography)  ·  WGS 84 (EPSG:4326)",
          10, 16.5, 277, 6, 9, color="#4a5560")

# Map frame
mp = QgsLayoutItemMap(layout)
mp.attemptMove(QgsLayoutPoint(10, 25, mm))
mp.attemptResize(QgsLayoutSize(192, 175, mm))
xf = QgsCoordinateTransform(poly.crs(), proj.crs(), proj)
# use the real polygon's bounds (the provider's layer extent comes from the spatial index bounding box)
ext = xf.transformBoundingBox(next(poly.getFeatures()).geometry().boundingBox())
ext.grow(max(ext.width(), ext.height()) * 0.28)
# match the frame's aspect ratio so nothing is cropped
fw, fh = 192, 175
cx, cy = ext.center().x(), ext.center().y()
w, h = ext.width(), ext.height()
if w / h < fw / fh:
    w = h * fw / fh
else:
    h = w * fh / fw
mp.setExtent(QgsRectangle(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
# starting view for the main QGIS window when the project is opened (zoomed to the building)
proj.viewSettings().setDefaultViewExtent(
    QgsReferencedRectangle(QgsRectangle(cx - w * 0.6, cy - h * 0.6, cx + w * 0.6, cy + h * 0.6), proj.crs()))
mp.setLayers([pts, poly, sat])
mp.setKeepLayerSet(True)
mp.setFrameEnabled(True)
mp.setFrameStrokeWidth(QgsLayoutMeasurement(0.4, mm))
layout.addLayoutItem(mp)

# North arrow
na = QgsLayoutItemPicture(layout)
na.setPicturePath(QgsSymbolLayerUtils.svgSymbolNameToPath("arrows/NorthArrow_02.svg", QgsPathResolver()))
na.setLinkedMap(mp)
na.setNorthMode(QgsLayoutItemPicture.GridNorth)
na.attemptMove(QgsLayoutPoint(186, 29, mm))
na.attemptResize(QgsLayoutSize(12, 18, mm))
layout.addLayoutItem(na)

# Scale bar
sb = QgsLayoutItemScaleBar(layout)
sb.setStyle("Single Box")
sb.setLinkedMap(mp)
sb.setUnits(QgsUnitTypes.DistanceMeters)
sb.setUnitLabel("m")
sb.setUnitsPerSegment(10)
sb.setNumberOfSegments(4)
sb.setNumberOfSegmentsLeft(0)
sbf = QgsTextFormat()
sbf.setFont(QFont("Arial"))
sbf.setSize(8)
sb.setTextFormat(sbf)
sb.setHeight(2.5)
sb.setBackgroundEnabled(True)
sb.setBackgroundColor(QColor(255, 255, 255, 220))
sb.attemptMove(QgsLayoutPoint(13, 188, mm))
layout.addLayoutItem(sb)
sb.update()

# Legend (points + footprint + basemap)
lg = QgsLayoutItemLegend(layout)
lg.setTitle("Legend")
lg.setLinkedMap(mp)
lg.setAutoUpdateModel(True)
lg.setLegendFilterByMapEnabled(True)            # only show categories that exist on the map
for s, size in ((QgsLegendStyle.Title, 12), (QgsLegendStyle.Group, 9), (QgsLegendStyle.Subgroup, 9),
                (QgsLegendStyle.SymbolLabel, 8.5)):
    st = lg.style(s)
    tf = st.textFormat()
    tf.setFont(QFont("Arial"))
    tf.setSize(size)
    st.setTextFormat(tf)
    lg.setStyle(s, st)
lg.attemptMove(QgsLayoutPoint(207, 25, mm))
lg.setFrameEnabled(True)
lg.setBackgroundEnabled(True)
lg.setResizeToContents(False)
lg.attemptResize(QgsLayoutSize(80, 50, mm))
layout.addLayoutItem(lg)
y = 25 + 50 + 5

# Key figures from the database
add_label(f"Footprint area:  {area:,.2f} m²\nPerimeter:  {perim:,.2f} m\nCorners: 8  ·  Entrances: 5\nSource: {src}",
          207, y, 80, 20, 9)
y += 24

# Attribute table of the points
tbl = QgsLayoutItemAttributeTable(layout)
tbl.setVectorLayer(pts)
tbl.setMaximumNumberOfFeatures(30)
tbl.setDisplayedFields(["point_code", "label"])
hf = QgsTextFormat(); hf.setFont(QFont("Arial", 7, QFont.Bold)); hf.setSize(7)
cf = QgsTextFormat(); cf.setFont(QFont("Arial", 7)); cf.setSize(6.5)
tbl.setHeaderTextFormat(hf)
tbl.setContentTextFormat(cf)
layout.addMultiFrame(tbl)
fr = QgsLayoutFrame(layout, tbl)
fr.attemptMove(QgsLayoutPoint(207, y, mm))
fr.attemptResize(QgsLayoutSize(80, 200 - y, mm))
tbl.addFrame(fr)

add_label(f"Basemap: Google Satellite  ·  Layers read live from SQL Server database '{DB}'  ·  "
          f"Coordinates captured on satellite imagery  ·  {date.today():%d %B %Y}",
          10, 202, 277, 5, 7, color="#4a5560")

proj.layoutManager().addLayout(layout)

# ---------- 6. Export + save ----------
exp = QgsLayoutExporter(layout)
pdf = exp.exportToPdf(os.path.join(OUT, "department_map.pdf"), QgsLayoutExporter.PdfExportSettings())
img_set = QgsLayoutExporter.ImageExportSettings()
img_set.dpi = 200
png = exp.exportToImage(os.path.join(OUT, "department_map.png"), img_set)
print("PDF export:", "OK" if pdf == QgsLayoutExporter.Success else pdf)
print("PNG export:", "OK" if png == QgsLayoutExporter.Success else png)
print("Project saved:", proj.write(os.path.join(OUT, "department_map.qgz")))

app.exitQgis()
