-- =====================================================================
-- 01  Star schema: one survey answer per row, four dimensions
-- =====================================================================
CREATE TABLE dim_question (
    question_key   SMALLINT PRIMARY KEY,    -- 1 to 10, the number printed on the survey
    question_text  VARCHAR NOT NULL,        -- full wording, one version per question
    theme          VARCHAR NOT NULL         -- short label used on the report
);

CREATE TABLE dim_department (
    department_key SMALLINT PRIMARY KEY,
    department     VARCHAR NOT NULL UNIQUE
);

CREATE TABLE dim_role (
    role_key       SMALLINT PRIMARY KEY,
    role           VARCHAR NOT NULL,        -- Director, Manager, Supervisor, Staff, Role not given
    role_order     SMALLINT NOT NULL
);

CREATE TABLE dim_response (
    response_value SMALLINT PRIMARY KEY,    -- 0 to 4
    response_text  VARCHAR NOT NULL,
    is_answered    BOOLEAN NOT NULL,        -- false for Not Applicable
    is_favourable  BOOLEAN NOT NULL,        -- Agree or Strongly Agree
    sentiment      VARCHAR NOT NULL         -- Favourable, Unfavourable, Not applicable
);

CREATE TABLE fact_answer (
    response_id    INTEGER PRIMARY KEY,     -- source Response ID, one answer to one question
    question_key   SMALLINT REFERENCES dim_question (question_key),
    department_key SMALLINT REFERENCES dim_department (department_key),
    role_key       SMALLINT REFERENCES dim_role (role_key),
    response_value SMALLINT REFERENCES dim_response (response_value)
);
