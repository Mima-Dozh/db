"""Generate private Compose credentials without printing them."""
import os
import secrets
from pathlib import Path
path=Path(__file__).resolve().parents[1]/'.env'
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
with os.fdopen(fd,'w') as f:
    f.write('POSTGRES_PASSWORD='+secrets.token_urlsafe(32)+'\n')
    f.write('APP_DB_PASSWORD='+secrets.token_urlsafe(32)+'\n')
print('Created .env (mode 0600)')
