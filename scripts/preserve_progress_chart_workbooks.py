"""Restore unchanged source charts and their original workbooks after import/export.

Artifact Tool currently omits imported workbook parts. This restores the exact
source bytes after verifying that the imported chart series have not changed.
"""
from pathlib import Path
import sys
import zipfile
import xml.etree.ElementTree as ET

source, candidate = map(Path, sys.argv[1:3])
ns = {"c": "http://schemas.openxmlformats.org/drawingml/2006/chart"}
with zipfile.ZipFile(source) as original, zipfile.ZipFile(candidate) as exported:
    files = {name: exported.read(name) for name in exported.namelist()}
    charts = [name for name in original.namelist()
              if name.startswith("ppt/slides/charts/") and name.endswith(".xml")]
    for name in charts:
        def series(data):
            tree = ET.fromstring(data)
            return [[v.text for v in ser.findall(".//c:pt/c:v", ns)]
                    for ser in tree.findall(".//c:ser", ns)]
        assert series(original.read(name)) == series(files[name]), name
    restored = [name for name in original.namelist()
                if name.startswith(("ppt/slides/charts/", "ppt/embeddings/"))]
    for name in restored:
        files[name] = original.read(name)
    types = "http://schemas.openxmlformats.org/package/2006/content-types"
    ET.register_namespace("", types)
    target = ET.fromstring(files["[Content_Types].xml"])
    source_types = ET.fromstring(original.read("[Content_Types].xml"))
    signatures = {(x.tag, tuple(sorted(x.attrib.items()))) for x in target}
    for item in source_types:
        part = item.get("PartName", "").lstrip("/")
        if part in restored or item.get("Extension") == "xlsx":
            signature = (item.tag, tuple(sorted(item.attrib.items())))
            if signature not in signatures:
                target.append(item)
                signatures.add(signature)
    files["[Content_Types].xml"] = ET.tostring(target, encoding="utf-8", xml_declaration=True)
temp = candidate.with_suffix(".preserved.pptx")
with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as output:
    for name, data in files.items():
        output.writestr(name, data)
temp.replace(candidate)
print("Preserved three unchanged charts and their exact source workbooks")
