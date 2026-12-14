import psycopg

from data_generation.config import DatabaseSettings

def get_connection(
        settings: DatabaseSettings,
        database:str = 'postgres',
        autocommit: bool = False,
        )-> psycopg.Connection:

    connection = psycopg.connect(
        host=settings.postgres_host,
        port= settings.postgres_port,
        user=settings.postgres_user,
        password=settings.postgres_password.get_secret_value(),
        dbname=database,
        sslmode=settings.postgres_sslmode,
        autocommit=autocommit,
        connect_timeout=10
    )

    return connection

if __name__ == "__main__":
    db_settings = DatabaseSettings()
    with get_connection(db_settings) as conn:
        print("Connection established successfully!",not conn.closed)
