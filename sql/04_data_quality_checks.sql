-- =====================================================================
-- 04  Data quality checks
--     Blocking: the build stops if any fails.
--     Flag: reported in the README and on the report, does not stop the build.
-- =====================================================================
SELECT * FROM (
    SELECT 'Blocking' AS level, 'Answers loaded match complete, distinct source rows' AS check_name,
           ABS((SELECT COUNT(*) FROM fact_answer)
             - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM stg_survey) WHERE status = 'Complete')) AS failures
    UNION ALL
    SELECT 'Blocking', 'No Response ID used twice after removing duplicates',
           (SELECT COUNT(*) - COUNT(DISTINCT response_id) FROM fact_answer)
    UNION ALL
    SELECT 'Blocking', 'Every answer has a question, department, role and response',
           (SELECT COUNT(*) FROM fact_answer
             WHERE question_key IS NULL OR department_key IS NULL OR role_key IS NULL OR response_value IS NULL)
    UNION ALL
    SELECT 'Blocking', 'Response values are 0 to 4 and match the response text',
           (SELECT COUNT(*) FROM stg_survey s
             LEFT JOIN dim_response r ON r.response_value = s.response_value
             WHERE s.response_value IS NOT NULL AND (r.response_value IS NULL OR r.response_text <> s.response_text))
    UNION ALL
    SELECT 'Blocking', 'Every question maps to one of the 10 survey questions',
           (SELECT COUNT(*) FROM stg_survey WHERE question_key NOT BETWEEN 1 AND 10 OR question_key IS NULL)
    UNION ALL
    SELECT 'Blocking', 'No respondent marked with more than one role',
           (SELECT COUNT(*) FROM stg_survey WHERE director + manager + supervisor + staff > 1)
    UNION ALL
    SELECT 'Flag', 'Exact duplicate rows removed',
           (SELECT COUNT(*) FROM stg_survey) - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM stg_survey))
    UNION ALL
    SELECT 'Flag', 'Incomplete answers left out (no response recorded)',
           (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM stg_survey) WHERE status = 'Incomplete')
    UNION ALL
    SELECT 'Flag', 'Question wording varied in the source and was unified',
           (SELECT COUNT(DISTINCT raw_question) - 10 FROM stg_survey)
    UNION ALL
    SELECT 'Flag', 'Answers marked Not Applicable (left out of favourable shares)',
           (SELECT COUNT(*) FROM fact_answer WHERE response_value = 0)
    UNION ALL
    SELECT 'Flag', 'Answers with no role given',
           (SELECT COUNT(*) FROM fact_answer WHERE role_key = 5)
) ORDER BY level, check_name;
