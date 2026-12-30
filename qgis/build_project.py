"""Build qgis/smartmap_ops.qgz from pipeline outputs (relative paths).

Rebuild: QGIS > Plugins > Python Console > open this file > Run.
"""
import os
from pathlib import Path

from qgis.core import (QgsApplication, QgsCategorizedSymbolRenderer, QgsCoordinateReferenceSystem,
                       QgsProject, QgsRasterLayer, QgsReferencedRectangle, QgsRectangle,
                       QgsRendererCategory, QgsSymbol, QgsVectorLayer)
from qgis.PyQt.QtGui import QColor

try:
    ROOT = Path(__file__).resolve().parents[1]
except NameError:                       # console without __file__: open the project folder first
    ROOT = Path(os.getcwd())

app = None
if QgsApplication.instance() is None:   # running outside the QGIS desktop
    app = QgsApplication([], False)
    app.initQgis()

project = QgsProject.instance()
project.clear()
project.setFileName(str(ROOT / "qgis" / "smartmap_ops.qgz"))
project.setCrs(QgsCoordinateReferenceSystem("EPSG:3857"))


def style(layer, field, colors):
    categories = []
    for value, color in colors.items():
        symbol = QgsSymbol.defaultSymbol(layer.geometryType())
        symbol.setColor(QColor(color))
        categories.append(QgsRendererCategory(value, symbol, value))
    layer.setRenderer(QgsCategorizedSymbolRenderer(field, categories))


def add(path, name, field=None, colors=None, color=None):
    layer = QgsVectorLayer(str(ROOT / path), name, "ogr")
    if not layer.isValid():
        print("skipped (not found or empty):", path)
        return
    if color:
        layer.renderer().symbol().setColor(QColor(color))
    if field:
        style(layer, field, colors)
    project.addMapLayer(layer)


base = QgsRasterLayer("type=xyz&url=https://tile.openstreetmap.org/{z}/{x}/{y}.png&zmax=19&zmin=0",
                      "OSM basemap © OpenStreetMap contributors", "wms")
project.addMapLayer(base)
add("data/raw/roads.geojson", "Roads", color="#9aa3af")
add("data/raw/pois.geojson|geometrytype=Polygon", "POI areas", color="#cfe0f5")
add("data/raw/pois.geojson|geometrytype=Point", "POI points", color="#64748b")
add("data/processed/pickup_scenarios.geojson|geometrytype=LineString", "Simulated routes",
    "scenario", {"A": "#dc2626", "D": "#16a34a"})
add("data/processed/pickup_scenarios.geojson|geometrytype=Point", "Pickup points",
    "scenario", {"A": "#dc2626", "B": "#2563eb", "C": "#7c3aed", "D": "#16a34a"})
add("data/processed/issues.geojson", "Candidate issues by priority", "priority",
    {"P1": "#dc2626", "P2": "#f59e0b", "P3": "#9ca3af"})

extent = QgsRectangle(11877900, 1200300, 11882400, 1204900)   # study bbox in EPSG:3857
project.viewSettings().setDefaultViewExtent(
    QgsReferencedRectangle(extent, QgsCoordinateReferenceSystem("EPSG:3857")))
print("saved:", project.write(), project.fileName())
if app:
    app.exitQgis()
