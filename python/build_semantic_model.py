"""
Write the Power BI semantic model (TMDL) for the PBIP project:
Power Query reads the survey workbook from the data folder, removes duplicate and incomplete rows and builds the dimension tables; DAX measures carry every figure on the report.
"""
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SM = ROOT / "powerbi" / "project" / "HRSurvey.SemanticModel"
DEF = SM / "definition"
(DEF / "tables").mkdir(parents=True, exist_ok=True)
DATA_FOLDER = r"C:\Users\BUSINESS-ANALSYT\Downloads\CY DATA\employee survey" + "\\"
_rng = __import__("random").Random(2021)
u = lambda: str(uuid.UUID(int=_rng.getrandbits(128), version=4))  # noqa: E731  (fixed seed: same tags on every build)


def ind(text, n):
    return "\n".join(("\t" * n + line) if line.strip() else "" for line in text.strip("\n").split("\n"))


def col(name, dtype, fmt=None, summarize="none", source=None, expr=None, sort_by=None, hidden=False):
    q = f"'{name}'" if " " in name else name
    head = f"\tcolumn {q}" + (f" = {expr}" if expr else "")
    lines = [head, f"\t\tdataType: {dtype}"]
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    if hidden:
        lines.append("\t\tisHidden")
    lines += [f"\t\tlineageTag: {u()}", f"\t\tsummarizeBy: {summarize}"]
    if not expr:
        lines.append(f"\t\tsourceColumn: {source or name}")
    if sort_by:
        lines.append(f"\t\tsortByColumn: '{sort_by}'" if " " in sort_by else f"\t\tsortByColumn: {sort_by}")
    lines.append("\n\t\tannotation SummarizationSetBy = Automatic\n")
    return "\n".join(lines)


def measure(name, expr, fmt, folder):
    q = f"'{name}'" if " " in name or "%" in name else name
    body = expr.strip()
    if "\n" in body:
        first = f"\tmeasure {q} =\n" + ind(body, 3)
    else:
        first = f"\tmeasure {q} = {body}"
    fmt_line = f"\t\tformatString: {fmt}\n" if fmt else ""
    return f"{first}\n{fmt_line}\t\tdisplayFolder: {folder}\n\t\tlineageTag: {u()}\n"


def table(name, cols, m, measures=(), hidden=False):
    q = f"'{name}'" if " " in name else name
    out = [f"table {q}", f"\tlineageTag: {u()}"] + (["\tisHidden"] if hidden else []) + [""]
    out += list(measures)
    out += cols
    out.append(f"\tpartition {q} = m\n\t\tmode: import\n\t\tsource =\n" + ind(m, 4) + "\n")
    out.append("\tannotation PBI_ResultType = Table\n")
    (DEF / "tables" / f"{name}.tmdl").write_text("\n".join(out))


CSV = lambda f, cols, enc=65001: (  # noqa: E731
    f'Source = Csv.Document(File.Contents(DataFolder & "{f}"), [Delimiter = ",", Columns = {cols}, Encoding = {enc}, QuoteStyle = QuoteStyle.Csv]),\n'
    '    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),')

# ---------------------------------------------------------------- Answers (fact)
ANSWERS_M = """
let
    Source = Excel.Workbook(File.Contents(DataFolder & "HR Employee Survey Responses.xlsx"), null, true),
    Sheet = Source{[Item = "HR Survey Reponses", Kind = "Sheet"]}[Data],
    Headers = Table.PromoteHeaders(Sheet, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Headers, {{"Response ID", Int64.Type}, {"Status", type text}, {"Department", type text}, {"Director", Int64.Type}, {"Manager", Int64.Type}, {"Supervisor", Int64.Type}, {"Staff", Int64.Type}, {"Question", type text}, {"Response", Int64.Type}, {"Response Text", type text}}),
    Trimmed = Table.TransformColumns(Typed, {{"Status", Text.Trim, type text}, {"Department", Text.Trim, type text}, {"Question", Text.Trim, type text}, {"Response Text", each if _ = null then null else Text.Trim(_), type text}}),
    RemovedDuplicates = Table.Distinct(Trimmed),
    CompleteOnly = Table.SelectRows(RemovedDuplicates, each [Status] = "Complete" and [Response] <> null),
    QuestionKey = Table.AddColumn(CompleteOnly, "Question Key", each Number.From(Text.BeforeDelimiter([Question], ".")), Int64.Type),
    Role = Table.AddColumn(QuestionKey, "Role", each if [Director] = 1 then "Director" else if [Manager] = 1 then "Manager" else if [Supervisor] = 1 then "Supervisor" else if [Staff] = 1 then "Staff" else "Role not given", type text),
    Kept = Table.SelectColumns(Role, {"Response ID", "Department", "Role", "Question Key", "Response"})
in
    Kept
"""
answer_cols = [col("Response ID", "int64", "0"), col("Department", "string", hidden=True), col("Role", "string", hidden=True),
               col("Question Key", "int64", "0", hidden=True), col("Response", "int64", "0", hidden=True)]
M = []
F = "Survey"
M.append(measure("Answers", "COUNTROWS ( Answers )", "#,0", F))
M.append(measure("Scored Answers", "CALCULATE ( [Answers], Responses[Is Answered] = TRUE () )", "#,0", F))
M.append(measure("Favourable Answers", "CALCULATE ( [Answers], Responses[Is Favourable] = TRUE () )", "#,0", F))
M.append(measure("Favourable %", "DIVIDE ( [Favourable Answers], [Scored Answers] )", "0%", F))
M.append(measure("Strongly Agree %", "DIVIDE ( CALCULATE ( [Answers], Responses[Response] = 4 ), [Scored Answers] )", "0%", F))
M.append(measure("Unfavourable %", "DIVIDE ( [Scored Answers] - [Favourable Answers], [Scored Answers] )", "0%", F))
M.append(measure("Not Applicable %", "DIVIDE ( CALCULATE ( [Answers], Responses[Is Answered] = FALSE () ), CALCULATE ( [Answers], REMOVEFILTERS ( Responses ) ) )", "0.0%", F))
M.append(measure("Share of Scored Answers",
                 "DIVIDE ( [Answers], CALCULATE ( [Scored Answers], REMOVEFILTERS ( Responses ) ) )", "0%", F))
M.append(measure("Respondents", "MAXX ( VALUES ( Questions[Question Key] ), CALCULATE ( [Answers], REMOVEFILTERS ( Responses ) ) )", "#,0", F))
M.append(measure("Share of Respondents",
                 "DIVIDE ( [Respondents], CALCULATE ( [Respondents], REMOVEFILTERS ( Departments ), REMOVEFILTERS ( Roles ) ) )", "0%", F))
F = "Comparison"
M.append(measure("County Favourable %", "CALCULATE ( [Favourable %], REMOVEFILTERS ( Departments ), REMOVEFILTERS ( Roles ) )", "0%", F))
M.append(measure("Gap to County",
                 "( [Favourable %] - [County Favourable %] ) * 100", '+0;−0;0', F))
M.append(measure("Sheriff Favourable %",
                 "CALCULATE ( [Favourable %], REMOVEFILTERS ( Departments ), Departments[Department] = \"Sheriff's Department\" )", "0%", F))
M.append(measure("Other Departments Favourable %",
                 "CALCULATE ( [Favourable %], REMOVEFILTERS ( Departments ), Departments[Department] <> \"Sheriff's Department\" )", "0%", F))
M.append(measure("Sheriff Gap",
                 "( [Sheriff Favourable %] - [Other Departments Favourable %] ) * 100", '+0;−0;0', F))
M.append(measure("Sheriff Respondents",
                 "CALCULATE ( [Respondents], Departments[Department] = \"Sheriff's Department\" )", "#,0", F))
M.append(measure("Sheriff Share of Unfavourable",
                 "DIVIDE ( CALCULATE ( [Scored Answers] - [Favourable Answers], Departments[Department] = \"Sheriff's Department\" ), "
                 "CALCULATE ( [Scored Answers] - [Favourable Answers], REMOVEFILTERS ( Departments ) ) )", "0%", F))
M.append(measure("Lowest Question %", "MINX ( VALUES ( Questions[Theme] ), [Favourable %] )", "0%", F))
M.append(measure("Lowest Question", """
VAR Scores = ADDCOLUMNS ( VALUES ( Questions[Theme] ), "@Fav", [Favourable %] )
RETURN MAXX ( TOPN ( 1, Scores, [@Fav], ASC ), Questions[Theme] )""", "", F))
M.append(measure("Highest Question %", "MAXX ( VALUES ( Questions[Theme] ), [Favourable %] )", "0%", F))
M.append(measure("Highest Question", """
VAR Scores = ADDCOLUMNS ( VALUES ( Questions[Theme] ), "@Fav", [Favourable %] )
RETURN MAXX ( TOPN ( 1, Scores, [@Fav], DESC ), Questions[Theme] )""", "", F))
F = "Questions"
M.append(measure("Recognition %", "CALCULATE ( [Favourable %], Questions[Question Key] = 3 )", "0%", F))
M.append(measure("Job Satisfaction %", "CALCULATE ( [Favourable %], Questions[Question Key] = 10 )", "0%", F))
M.append(measure("Learning and Growth %", "CALCULATE ( [Favourable %], Questions[Question Key] = 7 )", "0%", F))
table("Answers", answer_cols, ANSWERS_M, M)

# ---------------------------------------------------------------- Questions
Q = [(1, "I know what is expected of me at work", "Clear expectations"),
     (2, "At work, I have the opportunity to do what I do best every day", "Doing my best work"),
     (3, "In the last seven days, I have received recognition or praise for doing good work", "Recent recognition"),
     (4, "My supervisor, or someone at work, seems to care about me as a person", "Someone cares about me"),
     (5, "The mission or purpose of our organization makes me feel my job is important", "Purpose of my job"),
     (6, "I have a best friend at work", "Best friend at work"),
     (7, "This last year, I have had opportunities at work to learn and grow", "Learning and growth"),
     (8, "My supervisor holds employees accountable for performance", "Accountability"),
     (9, "My department is inclusive and demonstrates support of a diverse workforce", "Inclusion"),
     (10, "Overall I am satisfied with my job", "Job satisfaction")]
rows = ", ".join('{%d, "%s", "%s"}' % r for r in Q)
RANK_STEPS = """
    Scores = Table.Group(Answers, {"%(k)s"}, {{"Favourable", each List.Count(List.Select([Response], each _ >= 3)), Int64.Type}, {"Scored", each List.Count(List.Select([Response], each _ >= 1)), Int64.Type}}),
    Shares = Table.AddColumn(Scores, "Share", each [Favourable] / [Scored], type number),
    Sorted = Table.Sort(Shares, {{"Share", Order.Descending}}),
    Ranked = Table.AddIndexColumn(Sorted, "Favourable Rank", 1, 1, Int64.Type),"""
QUEST_M = f"""
let
    Base = #table(type table [Question Key = Int64.Type, Question = text, Theme = text], {{{rows}}}),{RANK_STEPS % {"k": "Question Key"}}
    Joined = Table.NestedJoin(Base, {{"Question Key"}}, Table.SelectColumns(Ranked, {{"Question Key", "Favourable Rank"}}), {{"Question Key"}}, "Rank", JoinKind.LeftOuter),
    Expanded = Table.ExpandTableColumn(Joined, "Rank", {{"Favourable Rank"}}),
    Label = Table.AddColumn(Expanded, "Question Label", each "Q" & Text.From([Question Key]) & " " & [Theme], type text)
in
    Label
"""
table("Questions", [col("Question Key", "int64", "0", hidden=True), col("Question", "string"),
                    col("Theme", "string", sort_by="Favourable Rank"), col("Favourable Rank", "int64", "0", hidden=True),
                    col("Question Label", "string", sort_by="Question Key")], QUEST_M)

# ---------------------------------------------------------------- Departments
DEPT_M = f"""
let{RANK_STEPS % {"k": "Department"}}
    Kept = Table.SelectColumns(Ranked, {{"Department", "Favourable Rank"}}),
    Grouped = Table.AddColumn(Kept, "Department Group", each if [Department] = "Sheriff's Department" then "Sheriff's Department" else "Other departments", type text),
    PerQuestion = Table.Group(Answers, {{"Department", "Question Key"}}, {{"Answers", each Table.RowCount(_), Int64.Type}}),
    Estimated = Table.Group(PerQuestion, {{"Department"}}, {{"Estimated Respondents", each List.Max([Answers]), Int64.Type}}),
    WithCounts = Table.NestedJoin(Grouped, {{"Department"}}, Estimated, {{"Department"}}, "Counts", JoinKind.LeftOuter),
    Expanded = Table.ExpandTableColumn(WithCounts, "Counts", {{"Estimated Respondents"}}),
    Label = Table.AddColumn(Expanded, "Department Label", each [Department] & " (" & Text.From([Estimated Respondents]) & ")", type text)
in
    Label
"""
table("Departments", [col("Department", "string", sort_by="Favourable Rank"), col("Favourable Rank", "int64", "0", hidden=True),
                      col("Department Group", "string"), col("Estimated Respondents", "int64", "#,0"),
                      col("Department Label", "string", sort_by="Favourable Rank")], DEPT_M)

# ---------------------------------------------------------------- Roles
ROLE_M = """
let
    Source = #table(type table [Role = text, Role Order = Int64.Type],
        {{"Director", 1}, {"Manager", 2}, {"Supervisor", 3}, {"Staff", 4}, {"Role not given", 5}})
in
    Source
"""
table("Roles", [col("Role", "string", sort_by="Role Order"), col("Role Order", "int64", "0", hidden=True)], ROLE_M)

# ---------------------------------------------------------------- Responses
RESP_M = """
let
    Source = #table(type table [Response = Int64.Type, Response Text = text, Sentiment = text, Is Answered = logical, Is Favourable = logical],
        {{0, "Not Applicable", "Not applicable", false, false}, {1, "Strongly Disagree", "Unfavourable", true, false},
         {2, "Disagree", "Unfavourable", true, false}, {3, "Agree", "Favourable", true, true}, {4, "Strongly Agree", "Favourable", true, true}})
in
    Source
"""
table("Responses", [col("Response", "int64", "0", hidden=True), col("Response Text", "string", sort_by="Response"),
                    col("Sentiment", "string"), col("Is Answered", "boolean"), col("Is Favourable", "boolean")], RESP_M)

# ---------------------------------------------------------------- Relationships, expressions, model, database
rels = [("Answers", "Question Key", "Questions", "Question Key"), ("Answers", "Department", "Departments", "Department"),
        ("Answers", "Role", "Roles", "Role"), ("Answers", "Response", "Responses", "Response")]
q = lambda t: f"'{t}'" if " " in t else t  # noqa: E731
qc = lambda c: f"'{c}'" if " " in c else c  # noqa: E731
(DEF / "relationships.tmdl").write_text("\n".join(
    f"relationship {u()}\n\tfromColumn: {q(a)}.{qc(b)}\n\ttoColumn: {q(c)}.{qc(d)}\n" for a, b, c, d in rels))
(DEF / "expressions.tmdl").write_text(
    f'expression DataFolder = "{DATA_FOLDER}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n'
    f"\tlineageTag: {u()}\n\n\tannotation PBI_ResultType = Text\n")
tables = ["Answers", "Questions", "Departments", "Roles", "Responses"]
(DEF / "model.tmdl").write_text(
    "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n"
    "\tdiscourageImplicitMeasures\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
    '\tannotation __PBI_TimeIntelligenceEnabled = 0\n\n\tannotation PBI_QueryOrder = ["DataFolder","Answers","Questions","Departments","Roles","Responses"]\n\n'
    + "".join(f"ref table {q(t)}\n" for t in tables))
(DEF / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1600\n")
(SM / "definition.pbism").write_text('{\n  "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",\n  "version": "4.2",\n  "settings": {}\n}\n')
(SM / ".platform").write_text('{\n  "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",\n'
                              '  "metadata": {\n    "type": "SemanticModel",\n    "displayName": "HRSurvey"\n  },\n'
                              f'  "config": {{\n    "version": "2.0",\n    "logicalId": "{u()}"\n  }}\n}}\n')
print("semantic model written")
