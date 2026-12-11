"""
Read the Power BI report definition (positions, text, cards, chart titles) and the DuckDB views (chart data),
and write report/pptx_spec.json so the PowerPoint mirrors the Power BI pages with native, editable charts, tables and text.
"""
import glob
import json
from decimal import Decimal
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "powerbi" / "project" / "HRSurvey.Report" / "definition" / "pages"
con = duckdb.connect(str(ROOT / "data" / "survey.duckdb"), read_only=True)


def q(sql):
    return [tuple(float(x) if isinstance(x, Decimal) else x for x in r) for r in con.execute(sql).fetchall()]


def lit(o):
    return o["expr"]["Literal"]["Value"]


def unq(v):
    return v.strip("'").replace("''", "'") if isinstance(v, str) else v


RESP = ["Strongly Disagree", "Disagree", "Agree", "Strongly Agree"]
qs = q("""SELECT theme, strongly_disagree_share, disagree_share, agree_share, strongly_agree_share
          FROM v_question_scores ORDER BY favourable_share DESC""")
roles = q("SELECT role, favourable_share FROM v_role_scores ORDER BY favourable_share DESC")
depts = q("SELECT department, favourable_share, respondents FROM v_department_scores ORDER BY favourable_share DESC")
themes = [t for t, *_ in qs]
grid = {(d, t): v for d, t, v in q("SELECT department, theme, favourable_share FROM v_department_question")}
sheriff = q("SELECT theme, sheriff, other_departments FROM v_sheriff_vs_rest ORDER BY gap")
mix = q("""SELECT CASE WHEN department = 'Sheriff''s Department' THEN 'Sheriff''s Department' ELSE 'Other departments' END AS grp,
                  response_value, COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (PARTITION BY grp)
           FROM v_answer WHERE is_answered GROUP BY grp, response_value""")
mixd = {(g, v): s for g, v, s in mix}
GROUPS = ["Other departments", "Sheriff's Department"]
O = dict(zip([d[0] for d in con.execute("SELECT * FROM v_overall").description], q("SELECT * FROM v_overall")[0]))
sh = dict(zip(["fav", "resp"], q("SELECT favourable_share, respondents FROM v_department_scores WHERE department LIKE 'Sheriff%'")[0]))
other = q("SELECT AVG(CASE WHEN is_favourable THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered AND department NOT LIKE 'Sheriff%') FROM v_answer")[0][0]
unfav = q("SELECT COUNT(*) FILTER (WHERE department LIKE 'Sheriff%') * 1.0 / COUNT(*) FROM v_answer WHERE is_answered AND NOT is_favourable")[0][0]
pct = lambda v: f"{v * 100:.0f}%"  # noqa: E731
CARD = {"Respondents": f"{O['respondents']:,}", "Favourable %": pct(O["favourable_share"]),
        "Strongly Agree %": pct(O["strongly_agree_share"]), "Highest Question %": pct(qs[0][3] + qs[0][4]),
        "Lowest Question %": pct(qs[-1][3] + qs[-1][4]), "Sheriff Respondents": f"{sh['resp']:,}",
        "Sheriff Favourable %": pct(sh["fav"]), "Other Departments Favourable %": pct(other), "Sheriff Share of Unfavourable": pct(unfav),
        "Recognition %": pct(next(r[3] + r[4] for r in qs if r[0] == "Recent recognition")),
        "Job Satisfaction %": pct(next(r[3] + r[4] for r in qs if r[0] == "Job satisfaction"))}

CHARTS = {
    "Clear expectations scored": {"kind": "stack", "labels": themes,
                                    "series": [{"name": r, "values": [round(row[i + 1], 4) for row in qs]} for i, r in enumerate(RESP)]},
    "Recognition showed the widest": {"kind": "bar", "labels": [r for r, _ in roles], "series": [{"name": "Favourable", "values": [round(v, 4) for _, v in roles]}],
                           "highlight": "Staff"},
    "The Sheriff's Department was 23": {"kind": "bar", "labels": [f"{d} ({n})" for d, _, n in depts],
                         "series": [{"name": "Favourable", "values": [round(v, 4) for _, v, _ in depts]}],
                         "highlight": "Sheriff's Department (181)"},
    "Clear expectations held up": {"kind": "table", "rows": [d for d, _, _ in depts], "cols": themes,
                                "values": [[round(grid[(d, t)], 4) for t in themes] for d, _, _ in depts]},
    "Job satisfaction showed": {"kind": "bar", "labels": [t for t, _, _ in sheriff], "legend": True,
                        "series": [{"name": "Sheriff's Department", "values": [round(v, 4) for _, v, _ in sheriff]},
                                   {"name": "All other departments", "values": [round(v, 4) for _, _, v in sheriff]}]},
    "Strong disagreement": {"kind": "stack", "labels": GROUPS,
                              "series": [{"name": r, "values": [round(mixd[(g, i + 1)], 4) for g in GROUPS]} for i, r in enumerate(RESP)]},
}

pages = []
order = json.loads((PAGES / "pages.json").read_text())["pageOrder"]
for pid in order:
    pj = json.loads((PAGES / pid / "page.json").read_text())
    items = []
    for f in sorted(glob.glob(str(PAGES / pid / "visuals" / "*" / "visual.json"))):
        v = json.loads(Path(f).read_text())
        pos, t = v["position"], v["visual"]["visualType"]
        it = {"type": t, "x": pos["x"], "y": pos["y"], "w": pos["width"], "h": pos["height"], "z": pos["z"]}
        vco = v["visual"].get("visualContainerObjects", {})
        bgp = vco.get("background", [{}])[0].get("properties", {})
        if unq(lit(bgp.get("show", {"expr": {"Literal": {"Value": "false"}}}))) == "true":
            it["fill"] = unq(lit(bgp["color"]["solid"]["color"])) if "color" in bgp else "#FFFFFF"
        if t == "shape":
            it["fill"] = unq(lit(v["visual"]["objects"]["fill"][0]["properties"]["fillColor"]["solid"]["color"]))
        elif t == "textbox":
            it["paragraphs"] = [[{"text": r["value"], "size": float(r["textStyle"]["fontSize"].rstrip("pt")),
                                  "bold": r["textStyle"]["fontWeight"] == "bold", "color": r["textStyle"]["color"]}
                                 for r in p["textRuns"]] for p in v["visual"]["objects"]["general"][0]["properties"]["paragraphs"]]
        elif t == "image":
            it["image"] = v["visual"]["objects"]["general"][0]["properties"]["imageUrl"]["expr"]["ResourcePackageItem"]["ItemName"]
            ti = vco.get("title", [{}])[0].get("properties", {})
            if "text" in ti and unq(lit(ti["show"])) == "true":
                it["title"] = unq(lit(ti["text"]))
        elif t == "cardVisual":
            o = v["visual"]["objects"]
            m = v["visual"]["query"]["queryState"]["Data"]["projections"][0]["nativeQueryRef"]
            it["label"] = unq(lit(o["label"][1]["properties"]["text"]))
            it["value"] = CARD[m]
            it["icon"] = unq(lit(o["image"][0]["properties"]["image"]["image"]["name"]))
            it["size"] = float(lit(o["value"][0]["properties"]["fontSize"]).rstrip("D"))
        else:
            it["title"] = unq(lit(vco["title"][0]["properties"]["text"]))
            it["subtitle"] = unq(lit(vco["subTitle"][0]["properties"]["text"]))
            it["chart"] = CHARTS[next(k for k in CHARTS if it["title"].startswith(k))]
        items.append(it)
    pages.append({"id": pid, "name": pj["displayName"], "items": sorted(items, key=lambda i: i["z"])})

(ROOT / "report" / "pptx_spec.json").write_text(json.dumps({"pages": pages}, indent=1))
print("spec written:", [len(p["items"]) for p in pages])
