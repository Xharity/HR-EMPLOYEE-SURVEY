"""
Recalculate every figure shown on the report from the raw workbook with pandas, independently of SQL,
then check each one against the DuckDB views and against the rounded number printed on the report.

Usage
    python validate_findings.py        (exits 1 on any mismatch)
"""
from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "HR Employee Survey Responses.xlsx"
con = duckdb.connect(str(ROOT / "data" / "survey.duckdb"), read_only=True)
SHERIFF = "Sheriff's Department"

# ---------------------------------------------------------------- independent pandas rebuild
raw = pd.read_excel(RAW, sheet_name="HR Survey Reponses")
for c in ("Status", "Department", "Question", "Response Text"):
    raw[c] = raw[c].astype("string").str.strip()
raw["q"] = raw["Question"].str.extract(r"^(\d+)\.", expand=False).astype(int)
d = raw.drop_duplicates()
d = d[(d["Status"] == "Complete") & d["Response"].notna()].copy()
d["role"] = "Role not given"
for r in ("Staff", "Supervisor", "Manager", "Director"):   # last assignment wins, so Director outranks the others
    d.loc[d[r] == 1, "role"] = r
s = d[d["Response"] > 0].copy()                            # scored answers, Not Applicable left out
s["fav"] = s["Response"] >= 3


def fav(frame):
    return frame["fav"].mean()


def respondents(frame):
    return frame.groupby("q").size().max()


sher, other = s[s["Department"] == SHERIFF], s[s["Department"] != SHERIFF]
sql = lambda q: con.execute(q).fetchone()[0]  # noqa: E731

checks = [  # (figure on the report, shown as, pandas value, SQL value)
    ("Duplicate rows removed", "15", len(raw) - len(raw.drop_duplicates()), None),
    ("Incomplete answers left out", "135", int((raw.drop_duplicates()["Status"] == "Incomplete").sum()), None),
    ("Respondents", "1,462", respondents(d), sql("SELECT respondents FROM v_overall")),
    ("Departments", "21", d["Department"].nunique(), sql("SELECT departments FROM v_overall")),
    ("Favourable share", "77%", fav(s), sql("SELECT favourable_share FROM v_overall")),
    ("Strongly Agree share", "37%", (s["Response"] == 4).mean(), sql("SELECT strongly_agree_share FROM v_overall")),
    ("Not Applicable share", "2.7%", (d["Response"] == 0).mean(), sql("SELECT not_applicable_share FROM v_overall")),
    ("Role not given share of answers", "72%", (d["role"] == "Role not given").mean(),
     sql("SELECT COUNT(*) FILTER (WHERE role = 'Role not given') * 1.0 / COUNT(*) FROM v_answer")),
    ("Clear expectations", "93%", fav(s[s.q == 1]), sql("SELECT favourable_share FROM v_question_scores WHERE question_key = 1")),
    ("Best friend at work", "52%", fav(s[s.q == 6]), sql("SELECT favourable_share FROM v_question_scores WHERE question_key = 6")),
    ("Recent recognition", "65%", fav(s[s.q == 3]), sql("SELECT favourable_share FROM v_question_scores WHERE question_key = 3")),
    ("Recognition disagreed", "35%", 1 - fav(s[s.q == 3]),
     sql("SELECT disagree_share + strongly_disagree_share FROM v_question_scores WHERE question_key = 3")),
    ("Best friend Not Applicable", "13%", (d[d.q == 6]["Response"] == 0).mean(),
     sql("SELECT not_applicable_share FROM v_question_scores WHERE question_key = 6")),
    ("Directors favourable", "87%", fav(s[s.role == "Director"]), sql("SELECT favourable_share FROM v_role_scores WHERE role = 'Director'")),
    ("Staff favourable", "74%", fav(s[s.role == "Staff"]), sql("SELECT favourable_share FROM v_role_scores WHERE role = 'Staff'")),
    ("Directors recognition", "93%", fav(s[(s.role == "Director") & (s.q == 3)]),
     sql("SELECT favourable_share FROM v_role_question WHERE role = 'Director' AND question_key = 3")),
    ("Staff recognition", "59%", fav(s[(s.role == "Staff") & (s.q == 3)]),
     sql("SELECT favourable_share FROM v_role_question WHERE role = 'Staff' AND question_key = 3")),
    ("Sheriff respondents", "181", respondents(d[d["Department"] == SHERIFF]),
     sql(f"SELECT respondents FROM v_department_scores WHERE department = '{SHERIFF.replace(chr(39), chr(39) * 2)}'")),
    ("Sheriff share of respondents", "12%", respondents(d[d["Department"] == SHERIFF]) / respondents(d), None),
    ("Sheriff favourable", "51%", fav(sher), sql("SELECT favourable_share FROM v_department_scores WHERE department LIKE 'Sheriff%'")),
    ("Other departments favourable", "81%", fav(other),
     sql("SELECT AVG(CASE WHEN is_favourable THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered AND department NOT LIKE 'Sheriff%') FROM v_answer")),
    ("Sheriff gap to county (points)", "26", (fav(s) - fav(sher)) * 100,
     -100 * sql("SELECT gap_to_county FROM v_department_scores WHERE department LIKE 'Sheriff%'")),
    ("Sheriff share of unfavourable answers", "26%", (~sher["fav"]).sum() / (~s["fav"]).sum(),
     sql("SELECT COUNT(*) FILTER (WHERE department LIKE 'Sheriff%') * 1.0 / COUNT(*) FROM v_answer WHERE is_answered AND NOT is_favourable")),
    ("Sheriff job satisfaction", "36%", fav(sher[sher.q == 10]), sql("SELECT sheriff FROM v_sheriff_vs_rest WHERE question_key = 10")),
    ("Other departments job satisfaction", "82%", fav(other[other.q == 10]),
     sql("SELECT other_departments FROM v_sheriff_vs_rest WHERE question_key = 10")),
    ("Sheriff learning and growth", "39%", fav(sher[sher.q == 7]), sql("SELECT sheriff FROM v_sheriff_vs_rest WHERE question_key = 7")),
    ("Other departments learning and growth", "83%", fav(other[other.q == 7]),
     sql("SELECT other_departments FROM v_sheriff_vs_rest WHERE question_key = 7")),
    ("Sheriff recognition", "27%", fav(sher[sher.q == 3]), sql("SELECT sheriff FROM v_sheriff_vs_rest WHERE question_key = 3")),
    ("Other departments recognition", "70%", fav(other[other.q == 3]),
     sql("SELECT other_departments FROM v_sheriff_vs_rest WHERE question_key = 3")),
    ("Sheriff clear expectations", "86%", fav(sher[sher.q == 1]), sql("SELECT sheriff FROM v_sheriff_vs_rest WHERE question_key = 1")),
    ("Other departments clear expectations", "94%", fav(other[other.q == 1]),
     sql("SELECT other_departments FROM v_sheriff_vs_rest WHERE question_key = 1")),
    ("Sheriff best friend at work", "52%", fav(sher[sher.q == 6]), sql("SELECT sheriff FROM v_sheriff_vs_rest WHERE question_key = 6")),
    ("Other departments best friend at work", "52%", fav(other[other.q == 6]),
     sql("SELECT other_departments FROM v_sheriff_vs_rest WHERE question_key = 6")),
    ("Questions where Sheriff trailed", "9", int(sum(fav(sher[sher.q == q]) < fav(other[other.q == q]) - 0.005 for q in range(1, 11))),
     sql("SELECT COUNT(*) FROM v_sheriff_vs_rest WHERE gap < -0.005")),
    ("Sheriff Strongly Disagree share", "22%", (sher["Response"] == 1).mean(), None),
    ("Other departments Strongly Disagree share", "5%", (other["Response"] == 1).mean(), None),
    ("Sheriff Strongly Agree share", "17%", (sher["Response"] == 4).mean(), None),
    ("Other departments Strongly Agree share", "40%", (other["Response"] == 4).mean(), None),
    ("Planning and Public Works respondents", "469", respondents(d[d["Department"] == "Planning and Public Works"]),
     sql("SELECT respondents FROM v_department_scores WHERE department = 'Planning and Public Works'")),
    ("Planning and Public Works favourable", "79%", fav(s[s["Department"] == "Planning and Public Works"]),
     sql("SELECT favourable_share FROM v_department_scores WHERE department = 'Planning and Public Works'")),
    ("District Court favourable", "74%", fav(s[s["Department"] == "District Court"]),
     sql("SELECT favourable_share FROM v_department_scores WHERE department = 'District Court'")),
    ("Highest department (Communications Office)", "92%", s.groupby("Department")["fav"].mean().max(),
     sql("SELECT MAX(favourable_share) FROM v_department_scores")),
    ("Lowest department other than Sheriff", "74%", s[s["Department"] != SHERIFF].groupby("Department")["fav"].mean().min(),
     sql("SELECT MIN(favourable_share) FROM v_department_scores WHERE department NOT LIKE 'Sheriff%'")),
    ("Largest respondents among the top two departments", "20",
     max(respondents(d[d["Department"] == x]) for x in ("Communications Office", "Emergency Management")), None),
    ("Departments where best friend was the lowest question", "19",
     int((s.groupby(["Department", "q"])["fav"].mean().unstack().idxmin(axis=1) == 6).sum()), None),
    ("Questions where Sheriff had the lowest department score", "8",
     int((s.groupby(["Department", "q"])["fav"].mean().unstack().rank(method="min").loc[SHERIFF] == 1).sum()), None),
    ("Lowest department score on clear expectations", "82%", s[s.q == 1].groupby("Department")["fav"].mean().min(),
     sql("SELECT MIN(favourable_share) FROM v_department_question WHERE question_key = 1")),
    ("County without Sheriff (favourable)", "81%", fav(other), None),
    ("Clear expectations above recent recognition (points)", "27", (fav(s[s.q == 1]) - fav(s[s.q == 3])) * 100, None),
    ("Sheriff below next lowest department (points)", "23",
     (s[s["Department"] != SHERIFF].groupby("Department")["fav"].mean().min() - fav(sher)) * 100, None),
    ("Sheriff job satisfaction gap (points)", "46", (fav(other[other.q == 10]) - fav(sher[sher.q == 10])) * 100,
     -100 * sql("SELECT gap FROM v_sheriff_vs_rest WHERE question_key = 10")),
    ("Departments where best friend was lowest or tied", "19",
     int((lambda g: (g[6] <= g.min(axis=1) + 1e-12).sum())(s.groupby(["Department", "q"])["fav"].mean().unstack())), None),
    ("Widest director and staff gap is recognition (points)", "34",
     (fav(s[(s.role == "Director") & (s.q == 3)]) - fav(s[(s.role == "Staff") & (s.q == 3)])) * 100, None),
]


def shown(value, text):
    """The rounded number on the report must equal the computed value."""
    t = text.replace(",", "").replace("%", "")
    if "%" in text:
        decimals = len(t.split(".")[1]) if "." in t else 0
        return round(value * 100, decimals) == float(t)
    return round(value) == float(t)


bad = 0
for name, text, py, sq in checks:
    ok_sql = sq is None or abs(float(py) - float(sq)) < (1e-3 if abs(float(py)) <= 1 else 1e-2)
    ok_text = shown(float(py), text)
    flag = "OK " if ok_sql and ok_text else "BAD"
    bad += flag == "BAD"
    print(f"{flag} {name:<55} shown {text:>6}   python {float(py):.4f}   sql {'' if sq is None else f'{float(sq):.4f}'}")
print(f"\n{len(checks)} figures checked, {bad} mismatches")
sys.exit(1 if bad else 0)
