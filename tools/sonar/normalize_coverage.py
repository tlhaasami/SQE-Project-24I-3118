#!/usr/bin/env python3
"""Rewrite a coverage.py Cobertura XML so SonarQube can resolve its files.

coverage.py writes <source>/app</source> (inside the backend container) or the
runner's absolute checkout path (CI) and file names relative to it. The
scanner container mounts the repository at /usr/src, so every <source> is
replaced by /usr/src/backend. Line/branch data are not touched.

usage: normalize_coverage.py IN.xml OUT.xml [--source /usr/src/backend]
"""
import sys
import xml.etree.ElementTree as ET

src_in, src_out = sys.argv[1], sys.argv[2]
new_source = sys.argv[4] if len(sys.argv) > 4 and sys.argv[3] == "--source" else "/usr/src/backend"
tree = ET.parse(src_in)
root = tree.getroot()
sources = root.find("sources")
for s in list(sources):
    sources.remove(s)
el = ET.SubElement(sources, "source")
el.text = new_source
tree.write(src_out, encoding="utf-8", xml_declaration=True)
files = root.findall(".//class")
print(f"normalised {len(files)} file entries -> source {new_source}")
