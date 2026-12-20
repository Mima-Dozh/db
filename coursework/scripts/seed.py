"""Deterministic operational fixture, separate from the performance dataset."""
import os
import psycopg

def seed(dsn=None):
    with psycopg.connect(dsn or os.environ['ADMIN_DATABASE_URL']) as c:
        c.execute('SELECT pg_advisory_xact_lock(76120402)')
        c.execute('SET LOCAL search_path=lab1,public')
        if c.execute("SELECT 1 FROM participants WHERE email='course.1@example.org'").fetchone():
            print('Operational seed already exists'); return
        cid=c.execute("INSERT INTO conferences(title,starts_on,ends_on,registration_fee) VALUES ('Курсовая: Технологии и исследования','2027-05-20','2027-05-21',2000) RETURNING conference_id").fetchone()[0]
        c.execute('SELECT set_capacity(%s,1000)',(cid,))
        room=c.execute("INSERT INTO rooms(venue_address,room_name,capacity) VALUES ('Учебный конгресс-центр','Большой зал',1000) RETURNING room_id").fetchone()[0]
        c.execute("INSERT INTO sections VALUES (%s,1,'Базы данных',%s,'2027-05-20 09:00+03','2027-05-20 13:00+03')",(cid,room))
        for n in range(1,601):
            pid=c.execute('INSERT INTO participants(full_name,email,organization) VALUES (%s,%s,%s) RETURNING participant_id',('Учебный участник '+str(n),f'course.{n}@example.org',None if n%4==0 else 'Технический университет')).fetchone()[0]
            c.execute('SELECT register_participant(%s,%s)',(cid,pid))
            c.execute("UPDATE registrations SET registered_at='2027-04-01 09:00+03'::timestamptz+(%s %% 30)*interval '1 day' WHERE conference_id=%s AND participant_id=%s",(n,cid,pid))
            if n<=400:
                c.execute('SELECT confirm_registration(%s,%s,2000)',(cid,pid))
                c.execute("UPDATE payments SET paid_at='2027-04-01 10:00+03'::timestamptz+(%s %% 30)*interval '1 day' WHERE conference_id=%s AND participant_id=%s",(n,cid,pid))
            if 351<=n<=450:
                c.execute("SELECT cancel_registration(%s,%s,'Изменение планов')",(cid,pid))
            if n<=4:
                c.execute('INSERT INTO talks(conference_id,section_no,speaker_id,title,duration_minutes) VALUES (%s,1,%s,%s,30)',(cid,pid,'Практика PostgreSQL '+str(n)))
        c.execute('UPDATE tickets t SET issued_at=p.paid_at FROM payments p WHERE t.conference_id=p.conference_id AND t.participant_id=p.participant_id AND t.conference_id=%s',(cid,))
        c.execute("UPDATE refunds r SET refunded_at='2027-05-05 10:00+03' FROM payments p WHERE r.payment_id=p.payment_id AND p.conference_id=%s",(cid,))
        c.execute('SELECT refresh_sales()')
        total=c.execute("SELECT sum(n) FROM (SELECT count(*) n FROM participants UNION ALL SELECT count(*) FROM registrations UNION ALL SELECT count(*) FROM payments UNION ALL SELECT count(*) FROM tickets UNION ALL SELECT count(*) FROM refunds) x").fetchone()[0]
        print('Seeded; operational rows:',total)

if __name__=='__main__': seed()
