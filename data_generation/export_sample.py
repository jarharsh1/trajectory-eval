from data_generation.config import DatabaseSettings, PathSettings
from data_generation.database import get_connection

settings = DatabaseSettings()
paths = PathSettings()

output_dir = paths.base_dir / "sample_data"
output_dir.mkdir(parents=True, exist_ok=True)

sample_customers = """
    SELECT customer_id
    FROM public.customers
    ORDER BY MD5(customer_id::text), customer_id
    LIMIT 5000
"""

queries = {
    "customers": f"""
        SELECT *
        FROM public.customers
        WHERE customer_id IN ({sample_customers})
    """,

    "items": """
        SELECT * FROM public.items
    """,

    "centres": """
        SELECT * FROM public.centres
    """,

    "transactions": f"""
        SELECT *
        FROM public.transactions
        WHERE customer_id IN ({sample_customers})
    """
}

with get_connection(
    settings,
    database=settings.postgres_db
) as conn:

    with conn.cursor() as cur:

        cur.execute(
            "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
        )

        for table, query in queries.items():

            file_path = output_dir / f"{table}.csv"

            with open(file_path, "wb") as file:

                with cur.copy(
                    f"COPY ({query}) TO STDOUT WITH CSV HEADER"
                ) as copy:

                    for block in copy:
                        file.write(block)

            print(f"Exported: {file_path.name}")

print(f"\nSample data saved in: {output_dir}")