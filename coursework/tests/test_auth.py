import secrets
import uuid

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api.procedures import auth


@pytest.fixture
def accounts(admin):
    # Rate-limit state is isolated per test, within the disposable test database.
    admin.execute('DELETE FROM auth_rate_limits')
    clients = []

    def create():
        client = TestClient(app)
        clients.append(client)
        payload = {'name': 'Пользователь', 'email': uuid.uuid4().hex + '@example.org', 'password': secrets.token_urlsafe(24)}
        response = client.post('/auth/register', json=payload, headers={'X-Requested-With': 'conference-app'})
        assert response.status_code == 201
        data = response.json()
        client.headers['X-CSRF-Token'] = data['csrf_token']
        return client, payload, data

    yield create
    for client in clients:
        client.close()


def conference(client, title='Своё мероприятие', **kwargs):
    response = client.post('/conferences', json={'title': title, 'starts_on': '2029-01-01', 'ends_on': '2029-01-01', 'registration_fee': '100', **kwargs})
    assert response.status_code == 201, response.text
    return response.json()


def test_signup_login_logout_and_session_storage(accounts, admin):
    client, payload, data = accounts()
    assert set(data['user']) == {'user_id', 'name', 'email'}
    assert client.get('/auth/me').json()['user'] == data['user']
    stored = admin.execute('SELECT password_hash FROM users WHERE user_id=%s', (data['user']['user_id'],)).fetchone()[0]
    assert stored.startswith('$argon2id$') and stored != payload['password']
    old_token = client.cookies.get(auth.COOKIE_NAME)
    stored_token = admin.execute('SELECT token_hash FROM sessions WHERE user_id=%s', (data['user']['user_id'],)).fetchone()[0]
    assert stored_token == auth.digest(old_token) and stored_token != old_token
    assert client.post('/auth/logout').status_code == 204
    assert client.get('/auth/me').status_code == 401
    with TestClient(app, cookies={auth.COOKIE_NAME: old_token}) as stale:
        assert stale.get('/auth/me').status_code == 401
    login = client.post('/auth/login', json={'email': payload['email'].upper(), 'password': payload['password']}, headers={'X-Requested-With': 'conference-app'})
    assert login.status_code == 200
    cookie = login.headers['set-cookie'].lower()
    assert 'httponly' in cookie and 'samesite=lax' in cookie and 'max-age=43200' in cookie
    assert client.cookies.get(auth.COOKIE_NAME) != old_token


@pytest.mark.parametrize('path', ['/conferences', '/organizations', '/participants', '/rooms', '/sections', '/talks', '/registrations', '/reports', '/reports/03_finance', '/sales'])
def test_guests_cannot_read_private_data(anonymous_client, path):
    assert anonymous_client.get(path).status_code == 401


def test_guest_and_csrf_write_protection(anonymous_client, accounts):
    assert anonymous_client.post('/conferences', json={}).status_code == 401
    client, _, _ = accounts()
    assert client.post('/conferences', json={}, headers={'X-CSRF-Token': ''}).status_code == 403
    assert client.post('/auth/logout', headers={'X-CSRF-Token': ''}).status_code == 403
    assert client.post('/conferences', json={}, headers={'Origin': 'https://other.example'}).status_code == 403
    assert anonymous_client.post('/auth/login', json={'email': 'a@example.org', 'password': 'wrong'}).status_code == 403
    assert anonymous_client.post('/auth/register', json={}, headers={'X-Requested-With': 'conference-app', 'Origin': 'https://other.example'}).status_code == 403


def test_session_expiration_and_bad_credentials(accounts, admin):
    client, payload, data = accounts()
    bad = client.post('/auth/login', json={'email': payload['email'], 'password': 'incorrect'}, headers={'X-Requested-With': 'conference-app'})
    assert bad.status_code == 401
    unknown = client.post('/auth/login', json={'email': uuid.uuid4().hex + '@example.org', 'password': 'incorrect'}, headers={'X-Requested-With': 'conference-app'})
    assert unknown.json() == bad.json()
    admin.execute("UPDATE sessions SET expires_at=current_timestamp-interval '1 second' WHERE user_id=%s", (data['user']['user_id'],))
    assert client.get('/conferences').status_code == 401


def test_duplicate_registration_and_password_redaction(accounts):
    client, payload, _ = accounts()
    headers = {'X-Requested-With': 'conference-app'}
    assert client.post('/auth/register', json=payload, headers=headers).status_code == 409
    invalid = client.post('/auth/register', json={**payload, 'password': 'secret_42'}, headers=headers)
    assert invalid.status_code == 422
    assert all('input' not in error for error in invalid.json()['detail'])
    assert 'secret_42' not in invalid.text


def test_rate_limit(accounts, monkeypatch):
    client, _, _ = accounts()
    monkeypatch.setattr(auth, 'MAX_AUTH_ATTEMPTS', 2)
    headers = {'X-Requested-With': 'conference-app'}
    payload = {'email': 'unknown@example.org', 'password': 'incorrect'}
    assert client.post('/auth/login', json=payload, headers=headers).status_code == 401
    assert client.post('/auth/login', json=payload, headers=headers).status_code == 401
    limited = client.post('/auth/login', json=payload, headers=headers)
    assert limited.status_code == 429 and limited.headers['retry-after'] == '900'


def test_ownership_for_conferences_organizations_and_reports(accounts):
    first, _, first_data = accounts()
    second, _, _ = accounts()
    org = first.post('/organizations', json={'name': 'Личная организация'}).json()
    own = conference(first, organization_id=org['organization_id'])
    other = conference(second, title='Другое мероприятие')
    assert own['owner_id'] == first_data['user']['user_id']
    for path in (f"/conferences/{own['conference_id']}", f"/organizations/{org['organization_id']}"):
        assert second.get(path).status_code == 404
        assert second.delete(path).status_code == 404
    assert second.put(f"/conferences/{own['conference_id']}", json={'title': 'Changed', 'starts_on': '2029-01-01', 'ends_on': '2029-01-01'}).status_code == 404
    assert second.post('/conferences', json={'title': 'Foreign org', 'starts_on': '2029-01-01', 'ends_on': '2029-01-01', 'organization_id': org['organization_id']}).status_code == 403
    assert second.get('/organizations').json()['total'] == 0
    assert [row['conference_id'] for row in second.get('/conferences').json()['items']] == [other['conference_id']]
    assert [row['conference_id'] for row in second.get('/reports/03_finance').json()] == [other['conference_id']]
    assert second.post('/organizations', json={'name': 'Fake owner', 'owner_id': first_data['user']['user_id']}).status_code == 422


def test_business_actions_and_sales_are_private(accounts):
    first, _, _ = accounts()
    second, _, _ = accounts()
    conf = conference(first)
    participant = first.post('/participants', json={'full_name': 'Участник', 'email': uuid.uuid4().hex + '@example.org'}).json()
    cid, pid = conf['conference_id'], participant['participant_id']
    assert first.post('/registrations', json={'conference_id': cid, 'participant_id': pid}).status_code == 201
    assert second.post('/registrations', json={'conference_id': cid, 'participant_id': pid}).status_code == 404
    assert second.put(f'/conferences/{cid}/capacity', json={'capacity': 50}).status_code == 404
    assert second.post(f'/registrations/{cid}/{pid}/confirm', json={'amount': 100}).status_code == 404
    assert first.post(f'/registrations/{cid}/{pid}/confirm', json={'amount': 100}).status_code == 200
    assert second.post(f'/registrations/{cid}/{pid}/cancel', json={'reason': 'Нет доступа'}).status_code == 404
    assert second.get('/registrations').json() == []
    assert second.get('/reports/01_registrations').json() == []
    assert first.post('/sales/refresh').status_code == 200
    assert any(row['conference_id'] == cid for row in first.get('/sales').json())
    assert second.get('/sales').json() == []


def test_foreign_room_and_speaker_cannot_be_used(accounts):
    first, _, _ = accounts()
    second, _, _ = accounts()
    conf = conference(first)
    room_payload = {'venue_address': 'Одинаковый адрес', 'room_name': 'Зал', 'capacity': 10}
    foreign_room = second.post('/rooms', json=room_payload).json()
    own_room_response = first.post('/rooms', json=room_payload)
    assert own_room_response.status_code == 201
    section = {'conference_id': conf['conference_id'], 'section_no': 1, 'title': 'Секция', 'room_id': foreign_room['room_id'], 'starts_at': '2029-01-01T10:00:00+03:00', 'ends_at': '2029-01-01T11:00:00+03:00'}
    assert first.post('/sections', json=section).status_code == 403
    section['room_id'] = own_room_response.json()['room_id']
    assert first.post('/sections', json=section).status_code == 201
    speaker_payload = {'full_name': 'Докладчик', 'email': uuid.uuid4().hex+'@example.org'}
    foreign_speaker = second.post('/participants', json=speaker_payload).json()
    assert first.post('/participants', json=speaker_payload).status_code == 201
    assert first.post('/talks', json={'conference_id': conf['conference_id'], 'section_no': 1, 'speaker_id': foreign_speaker['participant_id'], 'title': 'Доклад', 'duration_minutes': 10}).status_code == 403


def test_historical_records_not_claimed_on_signup(accounts, admin):
    row = admin.execute("INSERT INTO conferences(title,starts_on,ends_on,owner_id) VALUES ('Historical','2029-01-01','2029-01-01',NULL) RETURNING conference_id").fetchone()[0]
    client, _, _ = accounts()
    assert client.get(f'/conferences/{row}').status_code == 404
    assert admin.execute('SELECT owner_id FROM conferences WHERE conference_id=%s', (row,)).fetchone()[0] is None
