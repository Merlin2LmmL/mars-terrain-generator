"""Named surface features for the map: python scripts/build_names.py <MARS_nomenclature_center_pts.kmz>

Source: Gazetteer of Planetary Nomenclature, International Astronomical Union and U.S. Geological Survey, https://planetarynames.wr.usgs.gov
"""
import json
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

with zipfile.ZipFile(sys.argv[1]) as z:
    root = ElementTree.fromstring(z.read("MARS_nomenclature_center_pts.kml"))
names = []
for place in root.findall(".//{*}Placemark"):
    v = {d.get("name"): d.text for d in place.findall(".//{*}SimpleData")}
    if v["approval"] == "Adopted by IAU":
        lon = (float(v["center_lon"]) + 180) % 360 - 180
        names.append([place.find("{*}name").text, v["code"], round(lon, 3), round(float(v["center_lat"]), 3), round(float(v["diameter"]), 1)])
names.sort(key=lambda n: -n[4])
out = Path(__file__).parents[1] / "src/marsterrain/web/globe/names.json"
out.write_text(json.dumps(names, ensure_ascii=False, separators=(",", ":")) + "\n")
print(len(names), "names,", out.stat().st_size, "bytes")
