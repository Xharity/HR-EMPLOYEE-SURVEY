-- =====================================================================
-- 03  Analysis views, one per question the report answers
--     Favourable share = Agree or Strongly Agree, out of answers that were
--     not Not Applicable. This is the standard way to report engagement.
--     The survey has no person ID, so respondents are estimated as the
--     largest number of answers given to any one question.
-- =====================================================================

-- Answers joined to every label the views need
CREATE OR REPLACE VIEW v_answer AS
SELECT f.response_id, q.question_key, q.theme, q.question_text, d.department, r.role, r.role_order,
       f.response_value, s.response_text, s.is_answered, s.is_favourable, s.sentiment
FROM fact_answer f
JOIN dim_question q   ON q.question_key = f.question_key
JOIN dim_department d ON d.department_key = f.department_key
JOIN dim_role r       ON r.role_key = f.role_key
JOIN dim_response s   ON s.response_value = f.response_value;

-- 1. Headline figures
CREATE OR REPLACE VIEW v_overall AS
WITH per_question AS (
    SELECT question_key, COUNT(*) AS answers FROM v_answer GROUP BY question_key
)
SELECT
    (SELECT MAX(answers) FROM per_question)                                        AS respondents,
    COUNT(*)                                                                        AS answers,
    COUNT(*) FILTER (WHERE is_answered)                                             AS scored_answers,
    COUNT(DISTINCT department)                                                      AS departments,
    ROUND(AVG(CASE WHEN is_favourable THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered), 4)      AS favourable_share,
    ROUND(AVG(CASE WHEN response_value = 4 THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered), 4) AS strongly_agree_share,
    ROUND(AVG(CASE WHEN NOT is_answered THEN 1.0 ELSE 0 END), 4)                    AS not_applicable_share
FROM v_answer;

-- 2. Every question: response mix out of scored answers
CREATE OR REPLACE VIEW v_question_scores AS
SELECT
    question_key, theme,
    COUNT(*) FILTER (WHERE is_answered)                                                        AS scored_answers,
    ROUND(AVG(CASE WHEN is_favourable THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered), 4)      AS favourable_share,
    ROUND(AVG(CASE WHEN response_value = 4 THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered), 4) AS strongly_agree_share,
    ROUND(AVG(CASE WHEN response_value = 3 THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered), 4) AS agree_share,
    ROUND(AVG(CASE WHEN response_value = 2 THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered), 4) AS disagree_share,
    ROUND(AVG(CASE WHEN response_value = 1 THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered), 4) AS strongly_disagree_share,
    ROUND(AVG(CASE WHEN NOT is_answered THEN 1.0 ELSE 0 END), 4)                               AS not_applicable_share,
    RANK() OVER (ORDER BY AVG(CASE WHEN is_favourable THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered) DESC) AS rank_high_to_low
FROM v_answer
GROUP BY question_key, theme;

-- 3. Departments ranked, with the gap to the county result
CREATE OR REPLACE VIEW v_department_scores AS
WITH per_question AS (
    SELECT department, question_key, COUNT(*) AS answers FROM v_answer GROUP BY department, question_key
), dept AS (
    SELECT department,
           COUNT(*) FILTER (WHERE is_answered) AS scored_answers,
           AVG(CASE WHEN is_favourable THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered) AS favourable_share
    FROM v_answer GROUP BY department
)
SELECT d.department,
       (SELECT MAX(answers) FROM per_question p WHERE p.department = d.department) AS respondents,
       d.scored_answers,
       ROUND(d.favourable_share, 4) AS favourable_share,
       ROUND(d.favourable_share - (SELECT favourable_share FROM v_overall), 4) AS gap_to_county,
       RANK() OVER (ORDER BY d.favourable_share DESC) AS rank_high_to_low
FROM dept d;

-- 4. Department by question grid (the heatmap)
CREATE OR REPLACE VIEW v_department_question AS
SELECT department, question_key, theme,
       COUNT(*) FILTER (WHERE is_answered) AS scored_answers,
       ROUND(AVG(CASE WHEN is_favourable THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered), 4) AS favourable_share
FROM v_answer
GROUP BY department, question_key, theme;

-- 5. Sheriff's Department against all other departments, question by question
CREATE OR REPLACE VIEW v_sheriff_vs_rest AS
WITH s AS (
    SELECT question_key, theme,
           AVG(CASE WHEN is_favourable THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered AND department = 'Sheriff''s Department')  AS sheriff,
           AVG(CASE WHEN is_favourable THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered AND department <> 'Sheriff''s Department') AS other_departments
    FROM v_answer GROUP BY question_key, theme
)
SELECT question_key, theme, ROUND(sheriff, 4) AS sheriff, ROUND(other_departments, 4) AS other_departments,
       ROUND(sheriff - other_departments, 4) AS gap
FROM s;

-- 6. Role, with the share of answers where the role was given
CREATE OR REPLACE VIEW v_role_scores AS
WITH per_question AS (
    SELECT role, question_key, COUNT(*) AS answers FROM v_answer GROUP BY role, question_key
)
SELECT a.role, a.role_order,
       (SELECT MAX(answers) FROM per_question p WHERE p.role = a.role)           AS respondents,
       COUNT(*) FILTER (WHERE is_answered)                                        AS scored_answers,
       ROUND(AVG(CASE WHEN is_favourable THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered), 4) AS favourable_share
FROM v_answer a
GROUP BY a.role, a.role_order;

-- 7. Role by question, leaders against staff
CREATE OR REPLACE VIEW v_role_question AS
SELECT role, role_order, question_key, theme,
       ROUND(AVG(CASE WHEN is_favourable THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered), 4) AS favourable_share
FROM v_answer
GROUP BY role, role_order, question_key, theme;

-- 8. Recognition and job satisfaction by department (the two questions behind the main finding)
CREATE OR REPLACE VIEW v_recognition_satisfaction AS
SELECT department,
       ROUND(AVG(CASE WHEN is_favourable THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered AND question_key = 3), 4)  AS recognition_share,
       ROUND(AVG(CASE WHEN is_favourable THEN 1.0 ELSE 0 END) FILTER (WHERE is_answered AND question_key = 10), 4) AS satisfaction_share
FROM v_answer
GROUP BY department;
