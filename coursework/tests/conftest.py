import os
import uuid
import secrets
import psycopg
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.common.auth_context import current_user_id

@pytest.fixture(scope='session')
def test_identity():
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL'], autocommit=True) as conn:
        assert conn.execute('SELECT current_database()').fetchone()[0].startswith('conference_test_'), 'Run tests via scripts/verify.py'
    with TestClient(app) as client:
        response = client.post('/auth/register', headers={'X-Requested-With': 'conference-app'}, json={
            'name': 'Test operator', 'email': uuid.uuid4().hex + '@example.org',
            'password': secrets.token_urlsafe(24),
        })
        assert response.status_code == 201, response.text
        identity = response.json()
        identity['cookies'] = dict(client.cookies)
    # Assign only disposable test fixtures, never application data.
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL'], autocommit=True) as conn:
        for table in ('conferences', 'organizations', 'participants', 'rooms'):
            conn.execute(psycopg.sql.SQL('UPDATE lab1.{} SET owner_id=%s WHERE owner_id IS NULL').format(psycopg.sql.Identifier(table)), (identity['user']['user_id'],))
    return identity


@pytest.fixture
def admin(test_identity):
    user_id = test_identity['user']['user_id']
    marker = current_user_id.set(user_id)
    try:
        with psycopg.connect(os.environ['ADMIN_DATABASE_URL'],autocommit=True) as conn:
            conn.execute('SET search_path=lab1,public')
            conn.execute("SELECT set_config('app.user_id', %s, false)", (str(user_id),))
            yield conn
    finally:
        current_user_id.reset(marker)


@pytest.fixture
def anonymous_client():
    with TestClient(app) as client:
        yield client


@pytest.fixture
def client(test_identity):
    with TestClient(app, cookies=test_identity['cookies'], headers={'X-CSRF-Token': test_identity['csrf_token']}) as client:
        yield client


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
