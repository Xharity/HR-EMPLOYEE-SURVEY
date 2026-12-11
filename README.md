# HR Employee Survey Analytics

**Charity Umoh, Business Analyst | Business Intelligence**

**Power BI | Power Query | DAX | SQL | Python**

A review of a county government staff engagement survey: **14,575 answers** to **10 questions** from an estimated **1,462 respondents** in **21 departments**. I cleaned the survey workbook in Power Query, built a semantic model with 24 DAX measures, and designed a four page Power BI report that moves from the county result to the one department that stood apart, then to proposed actions. I answered each question in SQL and recalculated every reported figure in Python before it went on a page. The report is also delivered as an editable PowerPoint file.

**The questions:** how favourable were employees overall, which parts of the working experience scored highest and lowest, which departments and roles differed most, and where HR should act first.

![Power BI report, page 1: County results](images/report_page1.png)

[Download the report as an editable PowerPoint file](report/HR%20Employee%20Survey%20Dashboard.pptx)

---

## Project overview

The county asked every employee the same 10 questions on a five point scale, from Strongly Disagree to Strongly Agree, with Not Applicable as an option. HR needed one view of the results that showed the county picture, compared departments and roles fairly, and pointed to practical actions. The survey file had duplicate rows, incomplete answers, two wordings for one question, and no role recorded for most answers, so the data needed careful preparation before any comparison could be trusted.

## Tools and technologies

| Stage | Tools |
|---|---|
| Data source | One Excel workbook: survey responses and a data dictionary |
| Data cleaning and preparation | Power Query, SQL, Python (pandas) |
| Data model | Answers fact table with Questions, Departments, Roles and Responses |
| Measures | 24 DAX measures |
| Visualisation | Power BI project (PBIP) with a custom theme, four report pages and an editable PowerPoint version |
| Validation | 11 SQL data quality checks and a Python script that recalculates 53 reported figures |

## Data cleaning and preparation

1. Trimmed extra spaces from status, department, question and response text.
2. Removed 15 exact duplicate rows.
3. Kept complete answers only, leaving out 135 answers with no response recorded.
4. Unified the question wording. One question appeared in the source with two slightly different wordings, so every answer was matched to its question number.
5. Gave each question a short theme name, such as Clear expectations or Recent recognition, so charts stay readable.
6. Built one Role column from the Director, Manager, Supervisor and Staff flags, using the most senior flag when more than one was set, and Role not given when none was set.
7. Built a Responses table that marks each answer as answered or Not Applicable, and as favourable (Agree or Strongly Agree) or not.
8. Estimated respondents per department from the question with the most answers, because the survey has no person identifier, and added a department label that shows that count, such as Sheriff's Department (181).
9. Ran 11 data quality checks before building the report. Six must pass: answers loaded match the complete, distinct source rows; every answer has a question, department, role and response; every question maps to one of the 10 survey questions; no Response ID is used twice; no respondent has more than one role; and response values match their text. Five are flagged for the reader: 15 duplicates removed, 135 incomplete answers left out, 1 question wording unified, 394 Not Applicable answers and 10,461 answers with no role given.

## Power BI

| Part | What I built | Files |
|---|---|---|
| Power Query | Loads and cleans the survey workbook through one folder parameter, `DataFolder` | [`powerbi/project/`](powerbi/project/) |
| Data model | Answers at the centre with Questions, Departments, Roles and Responses around it | [`images/model_powerbi_view.png`](images/model_powerbi_view.png) |
| DAX measures | Favourable, Strongly Agree, Unfavourable and Not Applicable shares, estimated respondents, county and other department comparisons, the Sheriff's Department gap and share of unfavourable answers, highest and lowest question, and scores for recognition, job satisfaction and learning and growth | [`powerbi/measures.dax`](powerbi/measures.dax) |
| Report | Four pages: county results, departments, Sheriff's Department, then findings and proposed actions. Each page carries the data set name in a banner at the top, KPI cards with icons, and each visual in its own box with the insight written below it | [`powerbi/project/HRSurvey.Report/`](powerbi/project/HRSurvey.Report/) |
| Theme | A wine and rose palette with greys for the disagree side of the scale, and a darker wine to highlight the key bar | [`powerbi/theme_survey_wine.json`](powerbi/theme_survey_wine.json) |

![Data model](images/model_powerbi_view.png)

### Open the report

1. Open `powerbi/project/HRSurvey.pbip` in Power BI Desktop.
2. In Transform data, set the `DataFolder` parameter to the full path of this repository's `data/raw/` folder, ending with a backslash.
3. Refresh.

## Analysis areas

1. Favourable share for the county and for each of the 10 questions.
2. The full answer scale by question, from Strongly Disagree to Strongly Agree.
3. Favourable share by role, overall and for recognition.
4. Favourable share by department, and by department and question together.
5. The Sheriff's Department against all other departments, question by question and across the answer scale.

## What the data shows

**County results**

| Visual | Finding | Evidence |
|---|---|---|
| KPI cards | Most answers were favourable | 77% of applicable answers were favourable and 37% were Strongly Agree |
| Answers by question | Employees knew what was expected, but recognition lagged | Clear expectations scored 93%; recent recognition scored 65%, 27 points lower; 35% disagreed that they had been recognised in the past week |
| Lowest question | Having a best friend at work scored lowest | 52% favourable |
| Roles | Recognition showed the widest gap between directors and staff | Among answers with a role recorded, recognition was 93% favourable for directors and 59% for staff; across all questions the figures were 87% and 74% |

![Power BI report, page 2: Departments](images/report_page2.png)

**Departments**

| Visual | Finding | Evidence |
|---|---|---|
| Departments ranked | The Sheriff's Department was the only department below 74% favourable | 51%, 26 points below the county result and 23 points below District Court at 74%; every other department scored between 74% and 92% |
| Largest group | Planning and Public Works sat close to the county result | 469 estimated respondents, 79% favourable |
| Department by question | Clear expectations held up everywhere | Every department scored at least 82% |
| Department by question | The Sheriff's Department had the lowest score on eight of ten questions | Recent recognition at 27% |
| Department by question | Best friend at work was the weakest question almost everywhere | Lowest or tied for lowest in 19 departments |

![Power BI report, page 3: Sheriff's Department](images/report_page3.png)

**Sheriff's Department**

| Visual | Finding | Evidence |
|---|---|---|
| KPI cards | A small share of respondents gave a large share of unfavourable answers | About 12% of estimated respondents (181) and 26% of unfavourable answers; 51% favourable against 81% in other departments |
| Gap by question | Job satisfaction showed the largest gap | 36% against 82%, a 46 point gap; learning and growth 39% against 83%; recent recognition 27% against 70%; clear expectations 86% against 94% |
| Answer scale | Strong disagreement was more common | Strongly Disagree was 22% of applicable answers against 5% elsewhere; Strongly Agree was 17% against 40% |

## Proposed actions

1. **Start with the Sheriff's Department.** Hold confidential listening sessions on job satisfaction, growth and recognition, agree on specific actions with department leadership, and repeat the same survey questions to track progress.
2. **Improve recognition countywide.** Ask managers to give timely, specific recognition tied to the work employees did, and track the recognition score by department in the next survey.
3. **Review the friendship question.** It scored 52% and 13% of its answers were Not Applicable. If the goal is to measure team support, test a question that asks about it directly.
4. **Simplify role choices and track completion.** Role was missing from 72% of answers. If HR needs to link answers within a survey, use a random response ID and protect anonymity when reporting small groups.

![Power BI report, page 4: Findings and proposed actions](images/report_page4.png)

---

## How I validated it

| Layer | What it does | Files |
|---|---|---|
| **Database** | Star schema in DuckDB: `fact_answer` (14,575 rows), `dim_question` (10), `dim_department` (21), `dim_role` (5) and `dim_response` (5) | [`sql/01_create_schema.sql`](sql/01_create_schema.sql), [`sql/02_load_from_staging.sql`](sql/02_load_from_staging.sql) |
| **SQL** | 9 views, one per question, using CTEs and window functions | [`sql/03_analysis_views.sql`](sql/03_analysis_views.sql) |
| **Data quality** | 11 checks: 6 blocking, 5 flags | [`sql/04_data_quality_checks.sql`](sql/04_data_quality_checks.sql) |
| **Python** | Recalculates 53 reported figures from the raw workbook with pandas and matches them to the SQL views; also generates the Power BI project files and the PowerPoint version | [`python/`](python/) |
| **DAX** | The report figures were checked in Power BI against the SQL results: 1,462 estimated respondents, 14,575 answers, 77.3% favourable, 51.5% for the Sheriff's Department and 80.9% for other departments | [`powerbi/measures.dax`](powerbi/measures.dax) |

### Run it

```bash
pip install duckdb pandas openpyxl pillow
cd python
python build_database.py        # builds data/survey.duckdb, runs the quality checks, exports data/model/*.csv
python validate_findings.py     # 53 figures; exits 1 on any mismatch
python build_semantic_model.py  # Power BI semantic model (TMDL)
python build_report.py          # Power BI report pages (PBIR)
python build_pptx_spec.py
node build_pptx_pbi.js          # editable PowerPoint version (needs pptxgenjs and jszip)
```

### Reporting notes

- Favourable means Agree or Strongly Agree. Not Applicable answers are excluded from rating percentages.
- Respondent counts are estimates based on the question with the most answers, because the survey has no person identifier.
- Role comparisons use answers with a role recorded. Role was missing from 72% of answers.
- Some of the highest department scores came from offices with 20 or fewer estimated respondents, so small changes there move the percentage a lot.
