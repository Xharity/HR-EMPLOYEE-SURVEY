"""
Build the HR employee survey database in DuckDB.

Steps
    1. Stage the survey sheet: trim text, take the question number from the question text,
       keep the raw wording so the quality checks can count the variants
    2. Run sql/01 to sql/03: schema, load, analysis views
    3. Run sql/04: stop if a blocking check fails, log the flags
    4. Export model tables to data/model/*.csv for Power BI

Usage
    python build_database.py
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "HR Employee Survey Responses.xlsx"
SQL = ROOT / "sql"
DB = ROOT / "data" / "survey.duckdb"
EXPORT = ROOT / "data" / "model"
MODEL_TABLES = ["fact_answer", "dim_question", "dim_department", "dim_role", "dim_response"]
log = logging.getLogger("build")


def stage() -> pd.DataFrame:
    s = pd.read_excel(RAW, sheet_name="HR Survey Reponses")
    s.columns = ["response_id", "status", "department", "director", "manager", "supervisor", "staff",
                 "raw_question", "response_value", "response_text"]
    for c in ("status", "department", "raw_question", "response_text"):
        s[c] = s[c].astype("string").str.strip()
    s["question_key"] = s["raw_question"].str.extract(r"^(\d+)\.", expand=False).astype("Int64")
    s["response_value"] = s["response_value"].astype("Int64")
    return s


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    stg_survey = stage()
    log.info("Staged %s rows from %s", f"{len(stg_survey):,}", RAW.name)

    DB.unlink(missing_ok=True)
    con = duckdb.connect(str(DB))
    con.execute("CREATE TABLE stg_survey AS SELECT * FROM stg_survey")
    for f in ("01_create_schema.sql", "02_load_from_staging.sql", "03_analysis_views.sql"):
        log.info("Running %s", f)
        con.execute((SQL / f).read_text())

    checks = con.execute((SQL / "04_data_quality_checks.sql").read_text()).df()
    for r in checks.itertuples():
        log.info("DQ %-8s %-62s %s", r.level, r.check_name, r.failures)
    if checks.query("level == 'Blocking'").failures.sum() > 0:
        log.error("A blocking data quality check failed")
        return 1

    EXPORT.mkdir(parents=True, exist_ok=True)
    for t in MODEL_TABLES:
        con.execute(f"COPY {t} TO '{EXPORT / (t + '.csv')}' (HEADER, DELIMITER ',')")
    log.info("Exported %s model tables to %s", len(MODEL_TABLES), EXPORT)
    print(con.execute("SELECT * FROM v_overall").df().to_string(index=False))
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
