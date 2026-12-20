import os
from pathlib import Path
import sys
import uvicorn
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
if (ROOT/'.env').exists():
    for line in (ROOT/'.env').read_text().splitlines():
        key,value=line.split('=',1);os.environ.setdefault(key,value)
os.environ.setdefault('DATABASE_URL','dbname=conference_coursework')
uvicorn.run('app.main:app',host='127.0.0.1',port=8000)
