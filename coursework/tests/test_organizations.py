import uuid

import psycopg
import pytest


@pytest.fixture
def organization(client):
    response = client.post('/organizations', json={
        'name': 'Организатор ' + uuid.uuid4().hex,
        'contact_email': 'Events@Example.org',
    })
    assert response.status_code == 201, response.text
    row = response.json()
    yield row
    assert client.delete(f"/organizations/{row['organization_id']}").status_code == 200


def test_organization_crud_and_search(client, organization):
    path = f"/organizations/{organization['organization_id']}"
    assert organization['contact_email'] == 'events@example.org'
    assert client.get(path).json() == organization
    listing = client.get('/organizations', params={
        'q': organization['name'], 'sort': 'name', 'limit': 1,
    })
    assert listing.status_code == 200
    assert listing.json()['items'] == [organization]
    assert listing.json()['total'] == 1
    updated = client.put(path, json={'name': organization['name'] + ' обновлён'})
    assert updated.status_code == 200
    assert updated.json()['contact_email'] is None
    assert client.get(path).json()['name'] == updated.json()['name']


def test_organization_hosts_multiple_conferences_and_cannot_be_deleted(client, organization):
    ident = organization['organization_id']
    conferences = []
    try:
        for i in range(2):
            created = client.post('/conferences', json={
                'title': f'Конференция организатора {i}',
                'starts_on': '2029-03-10', 'ends_on': '2029-03-11',
                'organization_id': ident,
            })
            assert created.status_code == 201, created.text
            row = created.json()
            conferences.append(row['conference_id'])
            assert row['organization_id'] == ident
            assert client.get(f"/conferences/{row['conference_id']}").json()['organization_id'] == ident
        assert client.delete(f'/organizations/{ident}').status_code == 409
        assert client.get(f'/organizations/{ident}').status_code == 200
    finally:
        for cid in conferences:
            assert client.delete(f'/conferences/{cid}').status_code == 200


def test_assign_organizer_to_existing_conference(client, organization):
    payload = {'title': 'Без организатора', 'starts_on': '2029-01-01', 'ends_on': '2029-01-01'}
    created = client.post('/conferences', json=payload)
    assert created.status_code == 201
    row = created.json()
    assert row['organization_id'] is None
    path = f"/conferences/{row['conference_id']}"
    try:
        assigned = client.put(path, json={**payload, 'organization_id': organization['organization_id']})
        assert assigned.status_code == 200
        assert client.get(path).json()['organization_id'] == organization['organization_id']
    finally:
        assert client.delete(path).status_code == 200


@pytest.mark.parametrize('payload', [
    {'name': ''}, {'name': '   '}, {'name': 'x' * 201},
    {'name': 'Организация', 'contact_email': 'bad'},
    {'name': 'Организация', 'unexpected': 'value'},
])
def test_organization_validation(client, payload):
    assert client.post('/organizations', json=payload).status_code == 422


def test_unknown_organizer_rejected(client, admin):
    missing = admin.execute('SELECT coalesce(max(organization_id), 0) + 1 FROM organizations').fetchone()[0]
    payload = {'title': 'Неизвестный организатор', 'starts_on': '2029-01-01', 'ends_on': '2029-01-01'}
    assert client.post('/conferences', json={**payload, 'organization_id': missing}).status_code == 403
    assert client.post('/conferences', json={**payload, 'organization_id': 0}).status_code == 422


def test_organization_database_constraints(admin):
    with pytest.raises(psycopg.errors.CheckViolation):
        with admin.transaction():
            admin.execute("INSERT INTO organizations(name) VALUES ('   ')")
    with pytest.raises(psycopg.errors.CheckViolation):
        with admin.transaction():
            admin.execute("INSERT INTO organizations(name,contact_email) VALUES ('Test','bad')")


def test_legacy_conferences_keep_unknown_organizer(admin):
    assert admin.execute('SELECT count(*) FROM conferences WHERE conference_id<=7 AND organization_id IS NULL').fetchone()[0] == 7
