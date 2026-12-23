import os
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import psycopg
import pytest
from app.common.database import connect
from app.common.auth_context import current_user_id

ROOT=Path(__file__).resolve().parents[1]

def value(c,q,args=()): return c.execute(q,args).fetchone()[0]

def test_legacy_rows_preserved(admin):
    assert value(admin,'SELECT count(*) FROM conferences WHERE conference_id<=7')==7
    assert value(admin,'SELECT count(*) FROM participants WHERE participant_id<=48')==48
    assert value(admin,'SELECT count(*) FROM registrations WHERE conference_id<=7')==102
    assert value(admin,'SELECT count(*) FROM talks WHERE talk_id<=26')==26
    assert value(admin,'SELECT count(*) FROM sections WHERE conference_id<=7')==15
    assert value(admin,"SELECT count(*) FROM registrations r JOIN conferences c USING(conference_id) WHERE conference_id<=7 AND fee_due<>registration_fee")==0

@pytest.mark.parametrize('statement',[
 "INSERT INTO participants(full_name,email) VALUES ('','bad@example.org')",
 "INSERT INTO rooms(venue_address,room_name,capacity) VALUES ('A','B',0)",
 "INSERT INTO conferences(title,starts_on,ends_on) VALUES ('bad','2028-02-01','2028-01-01')",
 "INSERT INTO registrations(conference_id,participant_id,fee_due) VALUES (999999,999999,0)",
 "INSERT INTO participants(full_name,email) VALUES ('Test','UPPER@example.org')",
])
def test_constraints(admin,statement):
    with pytest.raises(psycopg.IntegrityError): admin.execute(statement)

def test_confirm_cancel_audit(admin,client,scenario):
    cid,(pid,_)=scenario
    response=client.post(f'/registrations/{cid}/{pid}/confirm',json={'amount':100})
    assert response.status_code==200,response.text
    assert value(admin,'SELECT seats_used FROM conference_settings WHERE conference_id=%s',(cid,))==1
    assert value(admin,'SELECT count(*) FROM payments WHERE conference_id=%s',(cid,))==1
    assert client.post(f'/registrations/{cid}/{pid}/cancel',json={'reason':'Не смогу приехать'}).status_code==200
    assert value(admin,'SELECT count(*) FROM tickets WHERE conference_id=%s',(cid,))==0
    assert value(admin,'SELECT seats_used FROM conference_settings WHERE conference_id=%s',(cid,))==0
    assert value(admin,'SELECT sum(r.amount) FROM refunds r JOIN payments p USING(payment_id) WHERE p.conference_id=%s',(cid,))==100
    entities=admin.execute("SELECT DISTINCT entity FROM audit_log WHERE new_data->>'conference_id'=%s",(str(cid),)).fetchall()
    assert ('registrations',) in entities and ('payments',) in entities
    assert client.post(f'/registrations/{cid}/{pid}/cancel',json={'reason':'Повтор'}).status_code==409

def test_capacity_failure_rolls_back_everything(admin,client,scenario):
    cid,(p1,p2)=scenario
    assert client.post(f'/registrations/{cid}/{p1}/confirm',json={'amount':100}).status_code==200
    before=value(admin,'SELECT count(*) FROM audit_log')
    assert client.post(f'/registrations/{cid}/{p2}/confirm',json={'amount':100}).status_code==409
    assert value(admin,'SELECT status FROM registrations WHERE conference_id=%s AND participant_id=%s',(cid,p2))=='registered'
    assert value(admin,'SELECT count(*) FROM payments WHERE conference_id=%s AND participant_id=%s',(cid,p2))==0
    assert value(admin,'SELECT count(*) FROM audit_log')==before
    assert client.put(f'/conferences/{cid}/capacity',json={'capacity':0}).status_code==422

def test_cancel_outer_rollback(admin,scenario):
    cid,(pid,_)=scenario
    admin.execute('SELECT confirm_registration(%s,%s,100)',(cid,pid))
    try:
        with admin.transaction():
            admin.execute("SELECT cancel_registration(%s,%s,'rollback demo')",(cid,pid))
            admin.execute('SELECT 1/0')
    except psycopg.errors.DivisionByZero: pass
    assert value(admin,'SELECT count(*) FROM tickets WHERE conference_id=%s',(cid,))==1
    assert value(admin,'SELECT count(*) FROM refunds r JOIN payments p USING(payment_id) WHERE p.conference_id=%s',(cid,))==0
    assert value(admin,'SELECT status FROM registrations WHERE conference_id=%s AND participant_id=%s',(cid,pid))=='confirmed'

def test_wrong_payment_and_duplicate(admin,client,scenario):
    cid,(pid,_)=scenario
    assert client.post(f'/registrations/{cid}/{pid}/confirm',json={'amount':99}).status_code==409
    assert client.post('/registrations',json={'conference_id':cid,'participant_id':pid}).status_code==409
    assert value(admin,'SELECT count(*) FROM payments WHERE conference_id=%s',(cid,))==0

def test_free_conference(admin,client,scenario):
    cid,(pid,_)=scenario
    admin.execute('UPDATE registrations SET fee_due=0 WHERE conference_id=%s',(cid,))
    assert client.post(f'/registrations/{cid}/{pid}/confirm',json={'amount':0}).status_code==200
    assert value(admin,'SELECT count(*) FROM payments WHERE conference_id=%s',(cid,))==0
    assert client.post(f'/registrations/{cid}/{pid}/cancel',json={'reason':'Отмена'}).status_code==200

def test_fee_snapshot(admin,scenario):
    cid,(pid,_)=scenario
    admin.execute('UPDATE conferences SET registration_fee=200 WHERE conference_id=%s',(cid,))
    assert value(admin,'SELECT fee_due FROM registrations WHERE conference_id=%s AND participant_id=%s',(cid,pid))==100

@pytest.mark.parametrize('sql',[
 'UPDATE lab1.registrations SET status=\'confirmed\'',
 'DELETE FROM lab1.payments',
 'DELETE FROM lab1.tickets',
 'UPDATE lab1.conference_settings SET seats_used=0',
 'SELECT * FROM lab1.audit_log',
 'CREATE TABLE lab1.intrusion(id int)',
])
def test_application_privileges(sql):
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        with connect() as c: c.execute(sql)

def test_crud_pagination_validation(client):
    email=uuid.uuid4().hex+'@example.org'
    payload={'full_name':'Проверка CRUD','email':email,'organization':None}
    r=client.post('/participants',json=payload); assert r.status_code==201,r.text
    pid=r.json()['participant_id']
    assert client.get(f'/participants/{pid}').json()['email']==email
    payload['full_name']='Изменённый участник'
    assert client.put(f'/participants/{pid}',json=payload).status_code==200
    page=client.get('/participants',params={'q':'Изменённый','sort':'full_name','limit':1,'offset':0})
    assert page.status_code==200 and len(page.json()['items'])==1
    assert client.get('/participants',params={'sort':'email; DROP TABLE participants'}).status_code==422
    assert client.get('/participants?limit=0').status_code==422
    assert client.post('/participants',json={'full_name':'X','email':'invalid'}).status_code==422
    assert client.delete(f'/participants/{pid}').status_code==200
    assert client.get(f'/participants/{pid}').status_code==404

def test_batch_savepoints(client,admin):
    email=uuid.uuid4().hex+'@example.org'
    response=client.post('/participants/import',json={'rows':[
      {'full_name':'Импорт','email':email}, {'full_name':'Дубликат','email':email},
      {'full_name':'','email':'bad'}, {'full_name':'Импорт 2','email':'2'+email}]})
    assert response.status_code==200,response.text
    assert len(response.json()['accepted'])==2 and len(response.json()['rejected'])==2
    assert value(admin,'SELECT count(*) FROM participants WHERE email IN (%s,%s)',(email,'2'+email))==2

def test_program_constraints_and_rollback(admin,client,scenario):
    cid,(pid,_)=scenario
    room=value(admin,"INSERT INTO rooms(venue_address,room_name,capacity) VALUES (%s,'A',50) RETURNING room_id",(uuid.uuid4().hex,))
    section={'conference_id':cid,'section_no':1,'title':'Секция','room_id':room,'starts_at':'2028-01-01T10:00:00+03:00','ends_at':'2028-01-01T11:00:00+03:00'}
    talk={'conference_id':cid,'section_no':1,'speaker_id':pid,'title':'Доклад','duration_minutes':40}
    assert client.post('/program',json={'section':section,'talks':[talk,talk]}).status_code==409
    assert value(admin,'SELECT count(*) FROM sections WHERE conference_id=%s',(cid,))==0
    assert client.post('/program',json={'section':section,'talks':[talk]}).status_code==201
    section2={**section,'section_no':2,'title':'Пересечение'}
    assert client.post('/sections',json=section2).status_code==409
    short={**section,'ends_at':'2028-01-01T10:30:00+03:00'}
    assert client.put(f'/sections/{cid}:1',json=short).status_code==409
    assert client.delete(f'/sections/{cid}:1').status_code==200
    assert value(admin,'SELECT count(*) FROM talks WHERE conference_id=%s',(cid,))==0

def test_analytics_control_values(admin):
    from psycopg.rows import dict_row
    with admin.cursor(row_factory=dict_row) as cur:
        finance=cur.execute((ROOT/'sql/reports/03_finance.sql').read_text()).fetchall()
        base=next(r for r in finance if r['title']=='ЛР2: Инженерия данных')
        assert base['registrations']==30 and base['confirmed']==16
        assert float(base['program_fill_pct'])==58.33
        course=next(r for r in finance if r['title']=='Курсовая: Технологии и исследования')
        assert (course['registrations'],course['confirmed'],course['gross'],course['refunded'],course['net'])==(600,350,800000,100000,700000)
        latest=cur.execute((ROOT/'sql/reports/07_latest_registration.sql').read_text()).fetchall()
        row=next(r for r in latest if r['email']=='anna@example.org')
        assert row['conference_id']==2
        missing=cur.execute((ROOT/'sql/reports/05_speakers.sql').read_text()).fetchall()
        assert any(r['participant_id']==8 and r['conference_id']==3 for r in missing)

def test_all_reports_and_refresh(client):
    names=client.get('/reports').json(); assert len(names)==8
    for name in names:
        r=client.get('/reports/'+name+'?limit=2'); assert r.status_code==200,r.text
        assert len(r.json())<=2
    assert client.post('/sales/refresh').status_code==200
    assert client.get('/sales').status_code==200
    assert client.get('/openapi.json').status_code==200

def test_last_seat_two_connections(admin,scenario):
    cid,pids=scenario
    barrier=threading.Barrier(2)
    user_id = current_user_id.get()
    def worker(pid):
        with connect(user_id=user_id) as c:
            barrier.wait(timeout=10)
            try:
                c.execute('SELECT lab1.confirm_registration(%s,%s,100)',(cid,pid));c.commit()
                return 'committed'
            except psycopg.errors.CheckViolation:
                c.rollback();return '23514'
    with ThreadPoolExecutor(2) as pool: outcomes=list(pool.map(worker,pids))
    assert sorted(outcomes)==['23514','committed']
    assert value(admin,'SELECT seats_used FROM conference_settings WHERE conference_id=%s',(cid,))==1
    assert value(admin,'SELECT count(*) FROM tickets WHERE conference_id=%s',(cid,))==1
    assert value(admin,'SELECT count(*) FROM payments WHERE conference_id=%s',(cid,))==1
    print('Last seat, independent connections:',outcomes)

def test_lock_timeout_and_retry(admin,scenario):
    cid,(pid,_)=scenario
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as blocker:
        blocker.execute('SELECT 1 FROM lab1.conference_settings WHERE conference_id=%s FOR UPDATE',(cid,))
        with connect() as other:
            other.execute("SET LOCAL lock_timeout='100ms'")
            with pytest.raises(psycopg.errors.LockNotAvailable):
                other.execute('SELECT lab1.confirm_registration(%s,%s,100)',(cid,pid))
            other.rollback()
    with connect() as other: other.execute('SELECT lab1.confirm_registration(%s,%s,100)',(cid,pid))
    assert value(admin,'SELECT count(*) FROM tickets WHERE conference_id=%s',(cid,))==1

def test_unprotected_anomaly(admin):
    # Isolated disposable demonstration, not production tables.
    admin.execute('CREATE TABLE public.race_demo(used int NOT NULL)')
    admin.execute('INSERT INTO public.race_demo VALUES (0)')
    barrier=threading.Barrier(2)
    def naive(_):
        with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as c:
            used=value(c,'SELECT used FROM public.race_demo')
            barrier.wait(timeout=10)
            if used<1:
                c.execute('UPDATE public.race_demo SET used=used+1')
                return 'sold'
    with ThreadPoolExecutor(2) as pool: result=list(pool.map(naive,range(2)))
    assert result==['sold','sold']
    assert value(admin,'SELECT used FROM public.race_demo')==2
    admin.execute('DROP TABLE public.race_demo')
    print('Unprotected check-then-write: sold 2 seats with capacity 1')

def test_temp_table_cannot_shadow_business_tables(admin,scenario):
    cid,(pid,_)=scenario
    with connect() as c:
        c.execute('CREATE TEMP TABLE registrations(conference_id bigint,participant_id bigint,fee_due numeric)')
        c.execute('SELECT lab1.confirm_registration(%s,%s,100)',(cid,pid))
        assert c.execute('SELECT count(*) n FROM pg_temp.registrations').fetchone()['n']==0
    assert value(admin,'SELECT count(*) FROM tickets WHERE conference_id=%s',(cid,))==1

def test_seed_timestamps(admin):
    assert value(admin,"SELECT count(*) FROM tickets t JOIN registrations r USING(conference_id,participant_id) WHERE t.issued_at<r.registered_at AND r.conference_id=(SELECT conference_id FROM conferences WHERE title='Курсовая: Технологии и исследования')")==0
    assert value(admin,'SELECT count(*) FROM refunds r JOIN payments p USING(payment_id) WHERE r.refunded_at<p.paid_at')==0

@pytest.mark.parametrize('table,payload,change',[
 ('conferences',{'title':'CRUD конференция','starts_on':'2029-01-01','ends_on':'2029-01-02','registration_fee':100},{'registration_fee':200}),
 ('rooms',{'venue_address':'CRUD адрес','room_name':'CRUD зал','capacity':100},{'capacity':200}),
])
def test_other_reference_crud(client,table,payload,change):
    row=client.post('/'+table,json=payload);assert row.status_code==201,row.text
    key='conference_id' if table=='conferences' else 'room_id'
    ident=row.json()[key]
    assert client.get(f'/{table}/{ident}').status_code==200
    assert client.put(f'/{table}/{ident}',json={**payload,**change}).status_code==200
    assert client.delete(f'/{table}/{ident}').status_code==200

def test_talk_crud_and_concurrent_program_limit(admin,client,scenario):
    cid,(pid,_)=scenario
    rid=value(admin,"INSERT INTO rooms(venue_address,room_name,capacity) VALUES (%s,'test',10) RETURNING room_id",(uuid.uuid4().hex,))
    admin.execute("INSERT INTO sections VALUES (%s,1,'test',%s,'2028-01-01 10:00+03','2028-01-01 11:00+03')",(cid,rid))
    payload={'conference_id':cid,'section_no':1,'speaker_id':pid,'title':'CRUD доклад','duration_minutes':20}
    created=client.post('/talks',json=payload);assert created.status_code==201,created.text
    tid=created.json()['talk_id']
    assert client.get(f'/talks/{tid}').status_code==200
    assert client.put(f'/talks/{tid}',json={**payload,'duration_minutes':30}).status_code==200
    assert client.delete(f'/talks/{tid}').status_code==200
    barrier=threading.Barrier(2)
    user_id = current_user_id.get()
    def add_talk(i):
        with connect(user_id=user_id) as c:
            barrier.wait(timeout=10)
            try:
                c.execute("INSERT INTO lab1.talks(conference_id,section_no,speaker_id,title,duration_minutes) VALUES (%s,1,%s,%s,40)",(cid,pid,'Concurrent '+str(i)))
                c.commit();return 'committed'
            except psycopg.errors.CheckViolation:
                c.rollback();return '23514'
    with ThreadPoolExecutor(2) as pool: outcomes=list(pool.map(add_talk,range(2)))
    assert sorted(outcomes)==['23514','committed']
    assert value(admin,'SELECT sum(duration_minutes) FROM talks WHERE conference_id=%s',(cid,))==40
