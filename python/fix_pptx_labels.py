"""
Make the percentages on the dark wine and dark grey segments of the response charts white, so they stay readable.
PptxGenJS sets one label colour per chart, so this rewrites the label colour of those two series in the chart XML.
Run after build_pptx_pbi.js:  python fix_pptx_labels.py
"""
import re
import shutil
import tempfile
import zipfile
from pathlib import Path

DECK = Path(__file__).resolve().parent.parent / "report" / "HR Employee Survey Dashboard.pptx"
DARK = ("5F5A66", "7A1E48")


def fix_series(ser):
    fill = re.search(r'<c:spPr><a:solidFill><a:srgbClr val="([0-9A-F]{6})"', ser)
    if fill and fill.group(1) in DARK and '<c:dLblPos val="ctr"/>' in ser:
        ser = re.sub(r'(<c:dLbls>.*?<a:defRPr[^>]*><a:solidFill><a:srgbClr val=")[0-9A-F]{6}', r"\1FFFFFF", ser, count=1, flags=re.S)
    return ser


tmp = Path(tempfile.mkdtemp()) / DECK.name
changed = 0
with zipfile.ZipFile(DECK) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
    for item in src.infolist():
        data = src.read(item.filename)
        if item.filename.startswith("ppt/charts/chart") and item.filename.endswith(".xml"):
            xml = data.decode("utf8")
            new = re.sub(r"<c:ser>.*?</c:ser>", lambda m: fix_series(m.group(0)), xml, flags=re.S)
            changed += new != xml
            data = new.encode("utf8")
        out.writestr(item, data)
shutil.move(tmp, DECK)
print(f"white labels set in {changed} charts")
