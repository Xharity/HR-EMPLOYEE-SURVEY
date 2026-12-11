# HR Employee Survey Analysis

## Project Overview

The objective of this project is to analyse an employee engagement survey from a county government and help HR understand how staff feel about their work. I wanted to answer three things: how positive employees are overall, which departments and roles need attention, and where HR should act first.

The survey has 10 questions answered on a five point scale, from Strongly Disagree to Strongly Agree, with Not Applicable as an option. After cleaning, the data covers 14,575 answers from an estimated 1,462 employees in 21 departments.

![Dashboard](images/report_page1.png)

[Download the report as an editable PowerPoint file](report/HR%20Employee%20Survey%20Dashboard.pptx)

## Scope of the Project

### Data Collection

The dataset is an Excel workbook with the survey responses and a data dictionary. Each row is one answer to one question, with the department, the response and flags showing if the person is a Director, Manager, Supervisor or Staff.

### Tools and Technologies

Data Source: Excel workbook

ETL Tools: Power Query, SQL (DuckDB) and Python for data preparation

Data Modelling: Star schema with an Answers table linked to Questions, Departments, Roles and Responses

Visualization Tool: Power BI, with an editable PowerPoint version of the report

### Data Cleaning and Transformation

1. Removed extra spaces from the department, question and response columns.
2. Removed 15 exact duplicate rows.
3. Kept complete answers only. 135 answers had no response recorded, so I left them out.
4. One question was written in two slightly different ways, so I matched every answer to its question number.
5. Gave each question a short name, for example Clear expectations and Recent recognition, so the charts are easy to read.
6. Created one Role column from the Director, Manager, Supervisor and Staff flags. Where more than one flag was set, I used the most senior one. Where none was set, the role is Role not given.
7. Marked each answer as favourable (Agree or Strongly Agree) or not, and kept Not Applicable answers out of the percentages.
8. The survey has no employee ID, so I estimated the number of respondents in each department from the question with the most answers.
9. Ran 11 data quality checks before building the report. Six must pass for the build to continue, and five are shown as notes for the reader.

### Analysis Areas

What share of answers were favourable across the county?

Which questions scored highest and which scored lowest?

Do directors, managers, supervisors and staff feel differently, especially about recognition?

Which departments scored lowest, and on which questions?

How does the Sheriff's Department compare with all the other departments?

### Key Metrics

Favourable %: share of applicable answers that were Agree or Strongly Agree

Strongly Agree % and Not Applicable %

Estimated respondents by department and role

Gap to the county result and gap to other departments

Share of all unfavourable answers coming from one department

### Power BI Features I Used

Power Query: one DataFolder parameter loads and cleans the workbook, so the report refreshes from any computer.

Data Modelling: star schema with one to many relationships from the four lookup tables to the Answers table.

DAX: 24 measures, including favourable share, estimated respondents, county comparison, the Sheriff's Department gap and the highest and lowest question.

Report Design: four pages, with the data set name at the top of every page, KPI cards with icons, and each visual in its own box with the insight written under it.

![Data model](images/model_powerbi_view.png)

![Departments](images/report_page2.png)

![Sheriff's Department](images/report_page3.png)

## Insights

1. 77% of applicable answers were favourable and 37% were Strongly Agree.
2. Clear expectations scored highest at 93%. Recent recognition scored 65%, 27 points lower, and 35% disagreed that they had been recognised in the past week.
3. Having a best friend at work scored lowest at 52%, and it was the lowest or tied lowest question in 19 departments.
4. Recognition showed the widest gap by role: 93% favourable for directors and 59% for staff.
5. The Sheriff's Department was the only department below 74%. It scored 51%, while every other department scored between 74% and 92%.
6. The Sheriff's Department had about 12% of estimated respondents but 26% of all unfavourable answers. The biggest gaps were job satisfaction (36% against 82%), learning and growth (39% against 83%) and recent recognition (27% against 70%).

## Recommendations

These are proposals for HR to consider.

1. Start with the Sheriff's Department. Hold confidential listening sessions on job satisfaction, growth and recognition, agree actions with department leadership, and repeat the same questions to track progress.
2. Improve recognition across the county. Ask managers to give timely, specific recognition tied to the work done, and track the recognition score by department in the next survey.
3. Review the friendship question. It scored 52% and 13% of its answers were Not Applicable. If the goal is to measure team support, test a question that asks about it directly.
4. Simplify the role choices. Role was missing from 72% of answers. A random response ID would help link answers while keeping the survey anonymous.

![Findings and actions](images/report_page4.png)

## How I Checked the Numbers

I built the same data model in DuckDB and wrote SQL views to answer each analysis question. I then wrote a Python script that recalculates 53 figures from the raw workbook and compares them with the SQL results. All 53 matched before any number went on the report. The SQL, Python and Power BI files are all in this repository.

To open the report: open `powerbi/project/HRSurvey.pbip` in Power BI Desktop, set the DataFolder parameter to this repository's `data/raw/` folder, then click Refresh.

## Notes

Favourable means Agree or Strongly Agree. Not Applicable answers are left out of the percentages.

Respondent counts are estimates, because the survey has no employee ID.

Role comparisons only use answers where a role was recorded.

Some of the highest department scores come from small offices with 20 or fewer estimated respondents.
