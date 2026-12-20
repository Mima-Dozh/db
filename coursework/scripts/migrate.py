"""Versioned migrations. ADMIN_DATABASE_URL must point to a dedicated database."""
import hashlib
import os
from pathlib import Path
import psycopg

ROOT = Path(__file__).resolve().parents[1]

def migrate(dsn=None, through=None):
    with psycopg.connect(dsn or os.environ['ADMIN_DATABASE_URL']) as conn:
        conn.execute('SELECT pg_advisory_xact_lock(76120401)')
        conn.execute('CREATE TABLE IF NOT EXISTS public.schema_migrations(version text PRIMARY KEY, checksum text NOT NULL, applied_at timestamptz NOT NULL DEFAULT now())')
        for path in sorted((ROOT / 'sql/migrations').glob('*.sql')):
            if through and path.name > through:
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            row = conn.execute('SELECT checksum FROM public.schema_migrations WHERE version=%s', (path.name,)).fetchone()
            if row:
                if row[0] != digest:
                    raise RuntimeError('Applied migration was changed: ' + path.name)
                continue
            conn.execute(path.read_text())
            conn.execute('INSERT INTO public.schema_migrations(version, checksum) VALUES (%s,%s)', (path.name,digest))
            print('Applied',path.name)

if __name__ == '__main__':
    migrate()
