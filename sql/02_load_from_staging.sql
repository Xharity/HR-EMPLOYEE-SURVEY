-- =====================================================================
-- 02  Load the star schema from the staged survey sheet
--     stg_survey is the raw sheet with question text and department trimmed.
--     Exact duplicate rows and incomplete (blank) answers are left out here
--     and counted in 04_data_quality_checks.sql.
-- =====================================================================
INSERT INTO dim_question
SELECT q.question_key, q.question_text, q.theme
FROM (VALUES
    (1,  'I know what is expected of me at work',                                    'Clear expectations'),
    (2,  'At work, I have the opportunity to do what I do best every day',            'Doing my best work'),
    (3,  'In the last seven days, I have received recognition or praise for doing good work', 'Recent recognition'),
    (4,  'My supervisor, or someone at work, seems to care about me as a person',     'Someone cares about me'),
    (5,  'The mission or purpose of our organization makes me feel my job is important', 'Purpose of my job'),
    (6,  'I have a best friend at work',                                              'Best friend at work'),
    (7,  'This last year, I have had opportunities at work to learn and grow',        'Learning and growth'),
    (8,  'My supervisor holds employees accountable for performance',                 'Accountability'),
    (9,  'My department is inclusive and demonstrates support of a diverse workforce', 'Inclusion'),
    (10, 'Overall I am satisfied with my job',                                        'Job satisfaction')
) AS q (question_key, question_text, theme);

INSERT INTO dim_department
SELECT ROW_NUMBER() OVER (ORDER BY department) AS department_key, department
FROM (SELECT DISTINCT department FROM stg_survey);

INSERT INTO dim_role VALUES
    (1, 'Director', 1), (2, 'Manager', 2), (3, 'Supervisor', 3), (4, 'Staff', 4), (5, 'Role not given', 5);

INSERT INTO dim_response VALUES
    (0, 'Not Applicable',    FALSE, FALSE, 'Not applicable'),
    (1, 'Strongly Disagree', TRUE,  FALSE, 'Unfavourable'),
    (2, 'Disagree',          TRUE,  FALSE, 'Unfavourable'),
    (3, 'Agree',             TRUE,  TRUE,  'Favourable'),
    (4, 'Strongly Agree',    TRUE,  TRUE,  'Favourable');

INSERT INTO fact_answer
WITH distinct_rows AS (          -- removes exact duplicate rows
    SELECT DISTINCT * FROM stg_survey
)
SELECT
    s.response_id,
    s.question_key,
    d.department_key,
    CASE WHEN s.director = 1 THEN 1
         WHEN s.manager = 1 THEN 2
         WHEN s.supervisor = 1 THEN 3
         WHEN s.staff = 1 THEN 4
         ELSE 5 END                       AS role_key,
    s.response_value
FROM distinct_rows s
JOIN dim_department d ON d.department = s.department
WHERE s.status = 'Complete' AND s.response_value IS NOT NULL;
