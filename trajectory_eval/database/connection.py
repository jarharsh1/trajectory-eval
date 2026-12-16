"""Local DuckDB utilities for the synthetic Text-to-SQL evaluation dataset."""

import duckdb
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data_generation" / "sample_data"


def get_connection() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(database=":memory:")


def load_data(conn: duckdb.DuckDBPyConnection) -> None:
    csv_files = sorted(DATA_DIR.glob("*.csv"))

    if not csv_files:
        raise FileNotFoundError(f"No CSV files found in {DATA_DIR}")

    for file in csv_files:
        table_name = file.stem.replace('"', '""')
        conn.execute(f"""
            CREATE OR REPLACE TABLE "{table_name}" AS
            SELECT * FROM read_csv_auto(?)
        """, [str(file)])
        print(f"Loaded table: {file.stem}")


def get_schema(conn: duckdb.DuckDBPyConnection) -> dict:
    rows = conn.execute("""
        SELECT table_name, column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'main'
        ORDER BY table_name, ordinal_position
    """).fetchall()

    schema = {}
    for table_name, column_name, data_type in rows:
        schema.setdefault(table_name, []).append({
            "column_name": column_name,
            "data_type": data_type
        })
    return schema


def execute_sql(
    conn: duckdb.DuckDBPyConnection,
    query: str
) -> dict[str, Any]:
    """Execute trusted internal test SQL only; not a security boundary."""
    result = conn.execute(query)
    columns = [column[0] for column in result.description]
    rows = result.fetchall()
    return {"columns": columns, "rows": rows, "row_count": len(rows)}


if __name__ == "__main__":
    from pprint import pprint

    conn = get_connection()
    try:
        load_data(conn)
        print("\nAvailable Tables:")
        pprint(execute_sql(conn, "SHOW TABLES"))
        print("\nDatabase Schema:")
        pprint(get_schema(conn))
        print("\nTable Record Counts:")

        for table in get_schema(conn):
            table_name = table.replace('"', '""')
            result = execute_sql(conn, f'SELECT COUNT(*) FROM "{table_name}"')
            print(f"{table}: {result['rows'][0][0]}")
    finally:
        conn.close()
