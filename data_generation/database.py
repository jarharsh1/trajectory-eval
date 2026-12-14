import psycopg
from psycopg import sql
from data_generation.config import DatabaseSettings, PathSettings


def get_connection(settings: DatabaseSettings, database: str = 'postgres', autocommit: bool = False) -> psycopg.Connection:
    connection = psycopg.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        user=settings.postgres_user,
        password=settings.postgres_password.get_secret_value(),
        dbname=database,
        sslmode=settings.postgres_sslmode,
        autocommit=autocommit,
        connect_timeout=10,
    )
    return connection


def test_connection(settings: DatabaseSettings) -> bool:
    try:
        with get_connection(settings) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                if cur.fetchone() == (1,):
                    return True
                else:
                    return False
    except psycopg.OperationalError as e:
        print(f"Connection failed: {e}")
        return False


def database_exists(settings: DatabaseSettings, database_name: str) -> bool:
    with get_connection(settings) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 from pg_database Where datname = %s", (database_name,))
            if cur.fetchone() == (1,):
                return True
            else:
                return False


def initialize_schema(settings: DatabaseSettings, path_settings: PathSettings) -> None:
    with open(path_settings.schema_file, 'r', encoding='utf-8') as f:
        schema_sql_str = f.read()
        with get_connection(settings, database=settings.postgres_db) as conn:
            with conn.cursor() as cur:
                cur.execute(schema_sql_str)
    print("Schema initialized successfully.")


def create_database(settings: DatabaseSettings, database_name: str) -> None:
    if database_exists(settings, database_name):
        print(f"Database {database_name} already exists.")
    else:
        with get_connection(settings, autocommit=True) as conn:
            with conn.cursor() as cur:
                cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database_name)))
                print(f"Database {database_name} created successfully.")


if __name__ == "__main__":
    db_settings = DatabaseSettings()
    path_settings = PathSettings()
    if test_connection(db_settings):
        print("Connection test passed!")
        create_database(db_settings, db_settings.postgres_db)
        initialize_schema(db_settings, path_settings)
    else:
        print("Connection test failed!")