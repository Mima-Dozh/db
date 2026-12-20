"""Local setup using credentials generated in .env; never prints values."""
import os
from pathlib import Path
from migrate import migrate
from provision import provision
from seed import seed
for line in (Path(__file__).resolve().parents[1]/'.env').read_text().splitlines():
    k,v=line.split('=',1); os.environ.setdefault(k,v)
os.environ.setdefault('ADMIN_DATABASE_URL','dbname=conference_coursework')
migrate(); provision(); seed()
