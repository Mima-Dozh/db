import os
import uuid
import psycopg
import pytest
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture
def admin():
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL'],autocommit=True) as conn:
        conn.execute('SET search_path=lab1,public')
        yield conn
@pytest.fixture
def client():
    with TestClient(app) as c: yield c
@pytest.fixture
def scenario(admin):
    suffix=uuid.uuid4().hex
    cid=admin.execute("INSERT INTO conferences(title,starts_on,ends_on,registration_fee) VALUES (%s,'2028-01-01','2028-01-02',100) RETURNING conference_id",('Test '+suffix,)).fetchone()[0]
    pids=[]
    for i in range(2):
        pid=admin.execute('INSERT INTO participants(full_name,email) VALUES (%s,%s) RETURNING participant_id',('Тест '+str(i),f'{suffix}.{i}@example.org')).fetchone()[0]
        admin.execute('SELECT register_participant(%s,%s)',(cid,pid));pids.append(pid)
    admin.execute('SELECT set_capacity(%s,1)',(cid,))
    return cid,pids
