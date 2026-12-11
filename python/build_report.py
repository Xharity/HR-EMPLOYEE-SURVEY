"""
Generate the Power BI report (PBIR) for the HR Employee Survey PBIP project.
Design: a wine banner naming the data set on every page, white cards with a thin rose edge on a warm grey page,
wine for favourable answers and greys for unfavourable ones. Insight text sits below each visual, in Aptos.
Run after build_semantic_model.py; validate with: powerbi-report-author validate powerbi/project/HRSurvey.Report
"""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REP = ROOT / "powerbi" / "project" / "HRSurvey.Report"
DEFN = REP / "definition"
PAGES = DEFN / "pages"
RES = REP / "StaticResources" / "RegisteredResources"
VC_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
INK, SUB, WINE, ROSE, BLUSH = "#22202A", "#4A4450", "#7A1E48", "#D9A0B8", "#F6E3EB"
GREY_DARK, GREY_LIGHT, PAGE_BG, EDGE = "#5F5A66", "#BDB7C0", "#F5F2F3", "#E8D9E0"
FONT = "Aptos, 'Segoe UI', sans-serif"  # Aptos first; Segoe UI only if Aptos is not installed on the machine
W, H = 1600, 1000
THEME = "SurveyWine.json"
DATASET = "HR Employee Survey"
SCOPE = "County government staff survey, 1,462 respondents in 21 departments"


def lit(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, int):
        s = f"{v}L"
    elif isinstance(v, float):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def color(hexv):
    return {"solid": {"color": lit(hexv)}}


def props(**kw):
    return [{"properties": dict(kw)}]


def col(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def mea(entity, prop):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def proj(field):
    kind = "Column" if "Column" in field else "Measure"
    e, p = field[kind]["Expression"]["SourceRef"]["Entity"], field[kind]["Property"]
    return {"field": field, "queryRef": f"{e}.{p}", "nativeQueryRef": p}


def bool_filter(entity, prop, value):
    return {"name": "f", "field": col(entity, prop), "type": "Categorical",
            "filter": {"Version": 2, "From": [{"Name": "d", "Entity": entity, "Type": 0}],
                       "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": prop}}],
                                                        "Values": [[lit(value)["expr"]]]}}}]}}


def resource(name):
    return {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": name}}}


def scope(entity, column, value):
    v = f"{value}L" if isinstance(value, int) else "'" + str(value).replace("'", "''") + "'"
    return {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0,
                                                 "Left": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": column}},
                                                 "Right": {"Literal": {"Value": v}}}}}]}


NO_CHROME = {"title": props(show=lit(False)), "background": props(show=lit(False)), "border": props(show=lit(False)),
             "dropShadow": props(show=lit(False)), "padding": props(top=lit(0.0), bottom=lit(0.0), left=lit(0.0), right=lit(0.0))}


class Page:
    def __init__(self, name, display):
        self.id, self.display, self.visuals, self.z, self.nf = name, display, [], 0, 0

    def add(self, vtype, x, y, w, h, visual):
        self.z += 1000
        vid = f"{self.id[:12]}v{self.z // 1000:03d}"
        visual["visualType"] = vtype
        self.visuals.append({"$schema": VC_SCHEMA, "name": vid,
                             "position": {"x": x, "y": y, "z": self.z, "height": h, "width": w, "tabOrder": self.z},
                             "visual": visual})
        return self.visuals[-1]

    def shape(self, x, y, w, h, fill, radius=0.0):
        return self.add("shape", x, y, w, h, {
            "objects": {"shape": props(tileShape=lit("rectangle")),
                        "fill": [{"properties": {"fillColor": color(fill), "transparency": lit(0.0)}, "selector": {"id": "default"}}],
                        "outline": props(show=lit(False))},
            "visualContainerObjects": {"title": props(show=lit(False)), "background": props(show=lit(False)),
                                       "border": props(show=lit(False)), "dropShadow": props(show=lit(False))}})

    def text(self, x, y, w, h, paragraphs, card=None):
        """paragraphs: list of lists of (text, size, bold, colour). card: background colour for a boxed text."""
        paras = [{"textRuns": [{"value": t, "textStyle": {"fontSize": f"{s}pt", "fontWeight": "bold" if b else "normal",
                                                          "color": c, "fontFamily": FONT}} for t, s, b, c in runs]}
                 for runs in paragraphs]
        vco = {"background": props(show=lit(False)), "border": props(show=lit(False)), "dropShadow": props(show=lit(False)),
               "padding": props(top=lit(2.0), bottom=lit(2.0), left=lit(4.0), right=lit(4.0))}
        if card:
            vco["background"] = props(show=lit(True), color=color(card), transparency=lit(0.0))
            vco["border"] = props(show=lit(True), color=color(EDGE), radius=lit(8.0))
            vco["padding"] = props(top=lit(10.0), bottom=lit(8.0), left=lit(16.0), right=lit(16.0))
        return self.add("textbox", x, y, w, h, {"objects": {"general": props(paragraphs=paras)}, "visualContainerObjects": vco})

    def insight(self, x, y, w, h, text, alert=False):
        return self.text(x, y, w, h, [[(text, 14, True, INK)]], card=BLUSH if alert else "#FFFFFF")

    def chart(self, vtype, x, y, w, h, title, subtitle, query, objects=None, filters=None, sort=None):
        vis = {"query": {"queryState": query},
               "objects": objects or {},
               "visualContainerObjects": {
                   "title": props(show=lit(True), text=lit(title), fontSize=lit(16.0), bold=lit(True), fontColor=color(INK),
                                  fontFamily=lit(FONT)),
                   "subTitle": props(show=lit(True), text=lit(subtitle), fontSize=lit(12.0), fontColor=color(SUB),
                                     fontFamily=lit(FONT))}}
        if sort:
            vis["query"]["sortDefinition"] = sort
        v = self.add(vtype, x, y, w, h, vis)
        if filters:
            for f in filters:
                self.nf += 1
                f["name"] = f"{self.id[:12]}f{self.nf:03d}"
            v["filterConfig"] = {"filters": filters}
        return v

    def image(self, x, y, w, h, name, title=None):
        vco = dict(NO_CHROME)
        if title:
            vco = {"title": props(show=lit(True), text=lit(title), fontSize=lit(16.0), bold=lit(True), fontColor=color(INK), fontFamily=lit(FONT)),
                   "background": props(show=lit(True), color=color("#FFFFFF"), transparency=lit(0.0))}
        return self.add("image", x, y, w, h, {
            "objects": {"general": props(imageUrl=resource(name)), "imageScaling": props(imageScalingType=lit("Fit"))},
            "visualContainerObjects": vco})

    def write(self):
        d = PAGES / self.id
        if d.exists():
            shutil.rmtree(d)
        (d / "visuals").mkdir(parents=True)
        page = {"$schema": PAGE_SCHEMA, "name": self.id, "displayName": self.display, "displayOption": "FitToPage",
                "height": H, "width": W,
                "objects": {"background": props(color=color(PAGE_BG), transparency=lit(0.0)),
                            "outspace": props(color=color(PAGE_BG))}}
        (d / "page.json").write_text(json.dumps(page, indent=2))
        for v in self.visuals:
            (d / "visuals" / v["name"]).mkdir()
            (d / "visuals" / v["name"] / "visual.json").write_text(json.dumps(v, indent=2))


def labels(size=12.0, colour=INK):
    return {"labels": props(show=lit(True), fontSize=lit(size), color=color(colour), bold=lit(True), fontFamily=lit(FONT))}


def header(pg, section, title, lede):
    """Wine banner naming the data set on every page, then the page headline and its story."""
    pg.shape(0, 0, W, 64, WINE)
    pg.image(24, 12, 40, 40, "icon_dataset.png")
    pg.text(76, 11, 1170, 42, [[(DATASET, 18, True, "#FFFFFF"), (f"      {SCOPE}      {section}", 12, False, "#F6E3EB")]])
    pg.text(1250, 6, 330, 54, [[("Prepared by ", 12, False, "#FFFFFF"), ("Charity Umoh", 12, True, "#FFFFFF")],
                                [("Business Analyst, Business Intelligence", 12, False, "#FFFFFF")]])
    pg.text(40, 76, 1520, 42, [[(title, 21, True, INK)]])
    if lede:
        pg.text(40, 116, 1520, 64, [[(lede, 14, False, INK)]])


def kpi_card(pg, x, y, w, h, measure, label, icon, size=26.0):
    pg.add("cardVisual", x, y, w, h, {
        "query": {"queryState": {"Data": {"projections": [proj(mea("Answers", measure))]}}},
        "objects": {
            "value": [{"properties": {"fontSize": lit(size), "bold": lit(True), "labelDisplayUnits": {"expr": {"Literal": {"Value": "1D"}}}, "fontColor": color(WINE), "fontFamily": lit(FONT)},
                       "selector": {"id": "default"}}],
            "label": [{"properties": {"fontSize": lit(13.0), "bold": lit(True), "fontColor": color(INK), "textWrap": lit(True),
                                      "fontFamily": lit(FONT)}, "selector": {"id": "default"}},
                      {"properties": {"text": lit(label)}, "selector": {"metadata": f"Answers.{measure}"}}],
            "image": [{"properties": {"show": lit(True), "imageType": lit("image"), "position": lit("Left"), "fixedSize": lit(True),
                                      "size": lit(44), "padding": lit(12),
                                      "image": {"image": {"name": lit(f"icon_{icon}.png"), "url": resource(f"icon_{icon}.png"),
                                                          "scaling": lit("Fit")}}},
                       "selector": {"id": "default"}}],
            "fillCustom": [{"properties": {"show": lit(True), "fillColor": color("#FFFFFF"), "transparency": lit(0.0)},
                            "selector": {"id": "default"}}],
            "shapeCustomRectangle": [{"properties": {"tileShape": lit("rectangleRoundedByPixel"), "rectangleRoundedCurve": lit(8)}}]},
        "visualContainerObjects": NO_CHROME})


ANS = "Answers"
FAV, SHARE = mea(ANS, "Favourable %"), mea(ANS, "Share of Scored Answers")
RESPONSE_COLOURS = {"Strongly Disagree": GREY_DARK, "Disagree": GREY_LIGHT, "Agree": ROSE, "Strongly Agree": WINE}


def likert_objects():
    objs = {"dataPoint": [{"properties": {"fill": color(c)}, "selector": scope("Responses", "Response Text", t)}
                          for t, c in RESPONSE_COLOURS.items()],
            "labels": [{"properties": {"show": lit(True), "fontSize": lit(12.0), "bold": lit(True), "color": color(INK),
                                       "fontFamily": lit(FONT), "labelPrecision": lit(0)}},
                       {"properties": {"color": color("#FFFFFF")}, "selector": scope("Responses", "Response Text", "Strongly Agree")},
                       {"properties": {"color": color("#FFFFFF")}, "selector": scope("Responses", "Response Text", "Strongly Disagree")}],
            "legend": props(show=lit(True), position=lit("Top"), fontSize=lit(12.0), labelColor=color(INK), fontFamily=lit(FONT)),
            "valueAxis": props(show=lit(False)),
            "categoryAxis": props(fontSize=lit(12.0), labelColor=color(INK), fontFamily=lit(FONT), innerPadding=lit(30))}
    return objs


def bar_objects(entity, column, highlight, size=12.0, axis_end=None, axis_font=12.0, margin=None):
    objs = labels(size)
    objs["dataPoint"] = [{"properties": {"fill": color(ROSE)}},
                         {"properties": {"fill": color(WINE)}, "selector": scope(entity, column, highlight)}]
    objs["valueAxis"] = props(show=lit(False), start=lit(0.0), **({"end": lit(axis_end)} if axis_end else {}))
    objs["categoryAxis"] = props(fontSize=lit(axis_font), labelColor=color(INK), fontFamily=lit(FONT),
                                 **({"maxMarginFactor": {"expr": {"Literal": {"Value": f"{margin}L"}}}} if margin else {}))
    return objs


ANSWERED = lambda: bool_filter("Responses", "Is Answered", True)  # noqa: E731
desc = lambda field: {"field": field, "direction": "Descending"}  # noqa: E731

# ================================================================ Page 1  County results
p1 = Page("countyresults00000001", "County results")
header(p1, "County results", "Employees knew what was expected, but only 65% reported recent recognition",
       "Across 21 departments, 77% of applicable survey answers were favourable. Clear expectations scored highest at 93%, while 65% "
       "agreed they had received recognition or praise in the previous seven days. The question about having a best friend at work "
       "scored lowest at 52%. Recognition gives managers a specific practice they can improve and measure in the next survey.")
for i, (m, label, icon) in enumerate([("Respondents", "Estimated respondents", "respondents"),
                                      ("Favourable %", "Favourable answers", "favourable"),
                                      ("Strongly Agree %", "Strongly agree", "strong"),
                                      ("Highest Question %", "Clear expectations", "highest"),
                                      ("Recognition %", "Recent recognition", "lowest")]):
    kpi_card(p1, 40, 188 + i * 159, 300, 146, m, label, icon)
p1.chart("hundredPercentStackedBarChart", 356, 188, 820, 680, "Clear expectations scored 27 points above recent recognition",
         "Share of answers by question, highest favourable share at the top. Not Applicable answers are left out",
         {"Category": {"projections": [dict(proj(col("Questions", "Theme")), active=True)]},
          "Series": {"projections": [proj(col("Responses", "Response Text"))]},
          "Y": {"projections": [proj(SHARE)]}},
         objects=likert_objects(), filters=[ANSWERED()])
p1.insight(356, 880, 820, 98, "While 93% agreed they knew what was expected of them, 35% disagreed that they had received recognition "
           "or praise in the previous week.", alert=True)
p1.chart("clusteredBarChart", 1192, 188, 368, 420, "Recognition showed the widest gap between directors and staff",
         "Favourable share of answers by role",
         {"Category": {"projections": [dict(proj(col("Roles", "Role")), active=True)]}, "Y": {"projections": [proj(FAV)]}},
         objects=bar_objects("Roles", "Role", "Staff", axis_end=1.15),
         sort={"sort": [desc(FAV)], "isDefaultSort": False})
p1.insight(1192, 618, 368, 150, "Among answers with a role recorded, recognition was 93% favourable for directors and 59% for staff. "
           "Across all questions, the figures were 87% and 74%.")
p1.text(1192, 778, 368, 200, [[("How to read this report", 15, True, WINE)],
                              [("Favourable means Agree or Strongly Agree. Not Applicable answers are excluded from rating percentages. "
                                "Respondent counts are estimates based on the question with the most answers. Role was missing from "
                                "72% of answers, so role comparisons use answers with a role recorded.", 13, False, INK)]], card="#FFFFFF")

# ================================================================ Page 2  Departments
p2 = Page("departments000000002", "Departments")
header(p2, "Departments", "The Sheriff's Department was the only department below 74% favourable",
       "The Sheriff's Department scored 51% favourable, 26 percentage points below the county result of 77%. Every other department "
       "scored between 74% and 92%. Planning and Public Works, the largest group in the survey with 469 estimated respondents, scored "
       "79%. Some of the highest scores came from offices with 20 or fewer estimated respondents.")
p2.chart("clusteredBarChart", 40, 188, 460, 680, "The Sheriff's Department was 23 points below the next lowest department",
         "Favourable share, estimated respondents in brackets",
         {"Category": {"projections": [dict(proj(col("Departments", "Department Label")), active=True)]}, "Y": {"projections": [proj(FAV)]}},
         objects=bar_objects("Departments", "Department Label", "Sheriff's Department (181)", axis_end=1.25, margin=67),
         sort={"sort": [desc(FAV)], "isDefaultSort": False})
p2.insight(40, 878, 460, 100, "District Court was next at 74%. Estimated respondent counts show how many responses sit behind each "
           "result.", alert=True)
heat_ref = "Answers.Favourable %"
p2.chart("pivotTable", 516, 188, 1044, 680, "Clear expectations held up across departments. Recognition was the Sheriff's lowest score",
         "Favourable share by department and question. Darker cells are lower scores. Questions run from the highest county score to the lowest",
         {"Rows": {"projections": [dict(proj(col("Departments", "Department")), active=True)]},
          "Columns": {"projections": [proj(col("Questions", "Theme"))]},
          "Values": {"projections": [proj(FAV)]}},
         objects={
             "values": [{"properties": {"fontSize": lit(12.0), "fontColor": color(INK), "fontFamily": lit(FONT)}},
                        {"properties": {"backColor": {"solid": {"color": {"expr": {"FillRule": {
                            "Input": {"SelectRef": {"ExpressionName": heat_ref}},
                            "FillRule": {"linearGradient3": {
                                "min": {"color": {"Literal": {"Value": "'#C9628A'"}}, "value": {"Literal": {"Value": "0.25D"}}},
                                "mid": {"color": {"Literal": {"Value": "'#F3D3E0'"}}, "value": {"Literal": {"Value": "0.7D"}}},
                                "max": {"color": {"Literal": {"Value": "'#FFFFFF'"}}, "value": {"Literal": {"Value": "1D"}}},
                                "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'noColor'"}}}}}}}}}}},
                         "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": heat_ref}}],
             "columnHeaders": props(fontSize=lit(12.0), bold=lit(True), fontColor=color(INK), wordWrap=lit(True),
                                    fontFamily=lit(FONT), alignment=lit("Center"),
                                    autoSizeColumnWidth=lit(False), defaultColumnWidth=lit(80.0)),
             "rowHeaders": props(fontSize=lit(12.0), fontColor=color(INK), fontFamily=lit(FONT), wordWrap=lit(True)),
             "columnWidth": [{"properties": {"value": lit(80.0)}, "selector": {"metadata": heat_ref}}],
             "subTotals": props(rowSubtotals=lit(False), columnSubtotals=lit(False)),
             "grid": props(gridVertical=lit(True), gridVerticalColor=color("#FFFFFF"), gridHorizontal=lit(True),
                           gridHorizontalColor=color("#FFFFFF"), rowPadding=lit(3))})
p2.insight(516, 878, 1044, 100, "Every department scored at least 82% on clear expectations. The Sheriff's Department had the lowest "
           "score on eight of ten questions, with recent recognition at 27%. Having a best friend at work ranked lowest or tied for lowest "
           "in 19 departments.")

# ================================================================ Page 3  Sheriff's Department
p3 = Page("sheriffsdept00000003", "Sheriff's Department")
header(p3, "Sheriff's Department", "Job satisfaction, growth and recognition were the biggest gaps in the Sheriff's Department",
       "The Sheriff's Department accounted for about 12% of estimated respondents and 26% of unfavourable answers. Its overall "
       "favourable score was 51%, compared with 81% across the other departments. The largest difference was in job satisfaction, "
       "followed by learning and growth and recent recognition.")
for i, (m, label, icon) in enumerate([("Sheriff Respondents", "Estimated respondents", "respondents"),
                                      ("Sheriff Favourable %", "Sheriff favourable", "alert"),
                                      ("Other Departments Favourable %", "Other departments", "compare"),
                                      ("Sheriff Share of Unfavourable", "Share of unfavourable answers", "lowest")]):
    kpi_card(p3, 40 + i * 384, 188, 368, 110, m, label, icon, size=24.0)
p3.chart("clusteredBarChart", 40, 314, 980, 552, "Job satisfaction showed the largest gap at 46 percentage points",
         "Favourable share by question, Sheriff's Department against all other departments",
         {"Category": {"projections": [dict(proj(col("Questions", "Theme")), active=True)]},
          "Y": {"projections": [dict(proj(mea(ANS, "Sheriff Favourable %")), displayName="Sheriff's Department"),
                                dict(proj(mea(ANS, "Other Departments Favourable %")), displayName="All other departments")]},
          "Tooltips": {"projections": [proj(mea(ANS, "Sheriff Gap"))]}},
         objects={**labels(12.0),
                  "dataPoint": [{"properties": {"fill": color(WINE)}, "selector": {"metadata": "Answers.Sheriff Favourable %"}},
                                {"properties": {"fill": color(GREY_LIGHT)}, "selector": {"metadata": "Answers.Other Departments Favourable %"}}],
                  "legend": props(show=lit(True), position=lit("Top"), fontSize=lit(12.0), labelColor=color(INK), fontFamily=lit(FONT)),
                  "valueAxis": props(show=lit(False), start=lit(0.0), end=lit(1.1)),
                  "categoryAxis": props(fontSize=lit(12.0), labelColor=color(INK), fontFamily=lit(FONT))},
         sort={"sort": [{"field": mea(ANS, "Sheriff Gap"), "direction": "Ascending"}], "isDefaultSort": False})
p3.insight(40, 878, 980, 100, "Job satisfaction was 36% favourable versus 82% elsewhere. Learning and growth scored 39% versus 83%, and "
           "recent recognition scored 27% versus 70%. Clear expectations scored 86%, compared with 94% elsewhere.", alert=True)
p3.chart("hundredPercentStackedBarChart", 1036, 314, 524, 430, "Strong disagreement was more common in the Sheriff's Department",
         "Share of answers by response. Not Applicable answers are left out",
         {"Category": {"projections": [dict(proj(col("Departments", "Department Group")), active=True)]},
          "Series": {"projections": [proj(col("Responses", "Response Text"))]},
          "Y": {"projections": [proj(SHARE)]}},
         objects=likert_objects(), filters=[ANSWERED()])
p3.insight(1036, 756, 524, 222, "Strongly Disagree accounted for 22% of applicable answers, compared with 5% elsewhere. Strongly Agree "
           "accounted for 17%, compared with 40%.")

# ================================================================ Page 4  Findings and actions
p4 = Page("findingsactions00004", "Findings and actions")
header(p4, "Findings and proposed actions", "Start with the Sheriff's Department and improve recognition countywide", "")
pairs = [
    ("Job satisfaction, growth and recognition were the biggest gaps in the Sheriff's Department.",
     "Hold confidential listening sessions on those three topics. Agree on specific actions with department leadership and repeat "
     "the same survey questions to track progress.", True),
    ("Recent recognition was 65% favourable countywide and 59% among answers identified as staff.",
     "Ask managers to give timely, specific recognition tied to the work employees did. Track the recognition score by department "
     "in the next survey.", False),
    ("The friendship question scored 52%, and 13% of its answers were marked Not Applicable.",
     "Review whether the question captures what HR wants to understand about working relationships. If the goal is to measure team "
     "support, test a question that asks about it directly.", False),
    ("Role was missing from 72% of answers, and the survey had no respondent identifier.",
     "Simplify the role choices and track completion. If HR needs to link answers within a survey, use a random response ID and "
     "protect anonymity when reporting small groups.", True)]
p4.text(40, 124, 600, 36, [[("Finding", 18, True, WINE)]])
p4.text(660, 124, 900, 36, [[("Proposed action", 18, True, WINE)]])
y = 162
for f, a, al in pairs:
    p4.text(40, y, 600, 100, [[(f, 15, True, INK)]], card=BLUSH if al else "#FFFFFF")
    p4.text(660, y, 900, 100, [[(a, 15, True, INK)]], card="#FFFFFF")
    y += 106
p4.text(40, y + 10, 1080, 204, [[("How I built it", 22, True, WINE)],
                                [("I used Power Query to read the survey workbook, remove 15 duplicate rows and 135 incomplete answers, "
                                  "unify the question wording and build the question, department, role and response tables. I wrote "
                                  "24 DAX measures covering favourable share, comparisons with the county and with other departments, "
                                  "and respondent counts. I recalculated every reported figure in Python and reconciled it to the SQL "
                                  "results.", 17, False, INK)]], card="#FFFFFF")
p4.text(40, y + 224, 1080, 168, [[("Reporting notes", 22, True, WINE)],
                                 [("Favourable means Agree or Strongly Agree. Not Applicable answers are excluded from rating "
                                   "percentages. Respondent counts are estimates based on the question with the most answers. Role "
                                   "comparisons use answers with a role recorded.", 17, False, INK)]], card=BLUSH)
p4.image(1136, y + 10, 424, 382, "model_survey.png", title="Data model")

# ================================================================ Theme, resources, report.json, pages.json
PAGES.mkdir(parents=True, exist_ok=True)
for old in PAGES.iterdir():
    if old.is_dir():
        shutil.rmtree(old)
ALL = (p1, p2, p3, p4)
for pg in ALL:
    pg.write()
(PAGES / "pages.json").write_text(json.dumps({
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
    "pageOrder": [p.id for p in ALL], "activePageName": p1.id}, indent=2))
RES.mkdir(parents=True, exist_ok=True)
for f in RES.iterdir():
    f.unlink()
ICONS = ["respondents", "favourable", "strong", "highest", "lowest", "dataset", "alert", "compare"]
for n in ICONS:
    shutil.copy(ROOT / "images" / "icons" / f"icon_{n}.png", RES / f"icon_{n}.png")
model_img = ROOT / "images" / "model_powerbi_view.png"
shutil.copy(model_img if model_img.exists() else ROOT / "images" / "model_powerbi.png", RES / "model_survey.png")
theme = {
    "name": THEME,
    "dataColors": [WINE, ROSE, GREY_DARK, GREY_LIGHT, "#9B3F68", "#F3D3E0"],
    "background": "#FFFFFF", "foreground": INK, "tableAccent": WINE,
    "textClasses": {"label": {"fontFace": FONT, "color": INK, "fontSize": 12},
                    "title": {"fontFace": FONT, "color": INK, "fontSize": 16},
                    "callout": {"fontFace": FONT, "color": WINE, "fontSize": 24}},
    "visualStyles": {"*": {"*": {
        "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
        "border": [{"show": True, "color": {"solid": {"color": EDGE}}, "radius": 8, "width": 1}],
        "dropShadow": [{"show": False}],
        "visualHeader": [{"show": False}],
        "padding": [{"top": 12, "bottom": 8, "left": 14, "right": 14}],
        "valueAxis": [{"gridlineColor": {"solid": {"color": "#EEE6EA"}}, "labelColor": {"solid": {"color": INK}}}],
        "categoryAxis": [{"labelColor": {"solid": {"color": INK}}}]}}},
}
(RES / THEME).write_text(json.dumps(theme, indent=2))
rep = json.loads((DEFN / "report.json").read_text())
rep["themeCollection"]["customTheme"] = {"name": THEME, "reportVersionAtImport": rep["themeCollection"]["baseTheme"]["reportVersionAtImport"],
                                         "type": "RegisteredResources"}
rep["resourcePackages"] = [p for p in rep["resourcePackages"] if p["name"] != "RegisteredResources"] + [{
    "name": "RegisteredResources", "type": "RegisteredResources",
    "items": [{"name": THEME, "path": THEME, "type": "CustomTheme"}]
             + [{"name": "model_survey.png", "path": "model_survey.png", "type": "Image"}]
             + [{"name": f"icon_{n}.png", "path": f"icon_{n}.png", "type": "Image"} for n in ICONS]}]
(DEFN / "report.json").write_text(json.dumps(rep, indent=2))
print("report written")
