"""Connect to an RDS for PostgreSQL instance over verified TLS and run a round trip.
pip install "psycopg[binary]"
Download the CA bundle first:
  curl -o global-bundle.pem https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem
Set the connection details as environment variables (never hard-code passwords):
  export PGHOST=<your-db>.xxxxxxxx.<region>.rds.amazonaws.com PGUSER=postgres PGPASSWORD=... PGDATABASE=postgres
"""
import os

import psycopg

conninfo = (
    f"host={os.environ['PGHOST']} port={os.getenv('PGPORT', '5432')} "
    f"dbname={os.getenv('PGDATABASE', 'postgres')} user={os.environ['PGUSER']} "
    f"password={os.environ['PGPASSWORD']} "
    "sslmode=verify-full sslrootcert=global-bundle.pem connect_timeout=10"
)

with psycopg.connect(conninfo) as conn:
    with conn.cursor() as cur:
        cur.execute("CREATE TABLE IF NOT EXISTS notes (id serial PRIMARY KEY, body text NOT NULL)")
        cur.execute("INSERT INTO notes (body) VALUES (%s) RETURNING id", ("Hello from Python",))
        new_id = cur.fetchone()[0]
        cur.execute("SELECT id, body FROM notes WHERE id = %s", (new_id,))
        print(cur.fetchone())
        cur.execute("SELECT version()")
        print(cur.fetchone()[0])
    # leaving the 'with' block commits the transaction
