"""Load an empty TechMart schema atomically using PostgreSQL COPY."""
from data_generation.config import DatabaseSettings

TABLE_COLUMNS = {
    'customers': ['customer_id','customer_name','mobile_number','gender','age','city','country','registered_at','segment','status'],
    'items': ['item_id','item_name','category','subcategory','brand','list_price','cost_price','launch_date','is_active'],
    'centres': ['centre_id','centre_name','area','city','region','country','opening_date'],
    'transactions': ['transaction_id','customer_id','item_id','centre_id','transaction_date','quantity','unit_price','discount_pct','gross_amount','net_amount','status','channel','payment_method'],
}


def ingest(frames):
    from psycopg import sql
    from data_generation.database import get_connection
    settings = DatabaseSettings()
    with get_connection(settings, database=settings.postgres_db) as conn:
        with conn.cursor() as cur:
            # Lock to prevent concurrent loads. Never truncate or overwrite an existing dataset.
            cur.execute('LOCK TABLE customers, items, centres, transactions IN SHARE ROW EXCLUSIVE MODE')
            for table in TABLE_COLUMNS:
                cur.execute(sql.SQL('SELECT EXISTS (SELECT 1 FROM {})').format(sql.Identifier(table)))
                if cur.fetchone()[0]:
                    raise RuntimeError(f'{table} is not empty; load aborted without changing data')
            for table, cols in TABLE_COLUMNS.items():
                df = frames[table][cols]
                query = sql.SQL('COPY {} ({}) FROM STDIN WITH (FORMAT CSV, NULL \'\\N\')').format(
                    sql.Identifier(table), sql.SQL(', ').join(map(sql.Identifier,cols)))
                with cur.copy(query) as copy:
                    for start in range(0,len(df),20_000):
                        # CSV is a transient COPY wire format only; no CSV files are written.
                        payload = df.iloc[start:start+20_000].to_csv(index=False,header=False,na_rep='\\N',float_format='%.2f',lineterminator='\n')
                        copy.write(payload.encode('utf-8'))
                cur.execute(sql.SQL('SELECT COUNT(*) FROM {}').format(sql.Identifier(table)))
                if cur.fetchone()[0] != len(df):
                    raise RuntimeError(f'{table}: row count mismatch')
                print(f'Loaded {table}: {len(df):,} (pending commit)',flush=True)
            cur.execute("SELECT COUNT(*), COALESCE(SUM(net_amount) FILTER (WHERE status != 'cancelled'),0) FROM transactions")
            count, revenue = cur.fetchone()
            expected_paise = round(frames['transactions'].loc[frames['transactions'].status!='cancelled','net_amount'].sum()*100)
            if count != len(frames['transactions']) or int(revenue*100) != expected_paise:
                raise RuntimeError('Database reconciliation failed; rolling back')
    print(f'COMMITTED: {count:,} transaction rows, net revenue INR {revenue:,.2f}',flush=True)
