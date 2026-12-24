# NYC taxi analytics with DuckDB

Analyze a year of New York City taxi trips on a laptop with Parquet files and SQL, then turn the analysis into a tested, repeatable pipeline.

## Project brief

- **Dataset:** [NYC TLC trip records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)
- **Prerequisites:** Chapter 09, Chapter 10, Chapter 30
- **Deliverable:** A repeatable pipeline with data quality checks and a short report on demand by time and place.

## Objectives

- Query Parquet with SQL
- Write data quality checks
- Build a repeatable pipeline

## Evaluation

Checks pass on every monthly file, key results match a second implementation in Polars, and the whole pipeline reruns from one command.

## Suggested repository structure

```text
data/README.md
sql/
src/download.py
src/checks.py
src/pipeline.py
tests/
reports/
requirements.txt
README.md
```

## Start here

1. Create the folders shown above.
2. Record the dataset source and license in `data/README.md`.
3. Build the simplest defensible baseline first.
4. Keep validation data separate from model decisions.
5. Report errors, assumptions, and limitations with the final result.

Return to the [Datlas project library](https://are1v.github.io/Datlas/projects/).
