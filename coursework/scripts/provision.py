"""Provision one restricted application role; credentials come only from env."""
import os
import psycopg
from psycopg import sql

def provision():
    role = os.environ.get('APP_DB_USER','conference_app')
    password = os.environ['APP_DB_PASSWORD']
    if len(password)<16:
        raise ValueError('APP_DB_PASSWORD must contain at least 16 characters')
    with psycopg.connect(os.environ['ADMIN_DATABASE_URL']) as conn:
        if not conn.execute('SELECT 1 FROM pg_roles WHERE rolname=%s',(role,)).fetchone():
            conn.execute(sql.SQL('CREATE ROLE {} LOGIN').format(sql.Identifier(role)))
        conn.execute(sql.SQL('ALTER ROLE {} PASSWORD {} NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION').format(sql.Identifier(role), sql.Literal(password)))
        conn.execute('REVOKE ALL ON ALL FUNCTIONS IN SCHEMA lab1 FROM PUBLIC')
        conn.execute(sql.SQL('GRANT USAGE ON SCHEMA lab1 TO {}').format(sql.Identifier(role)))
        conn.execute(sql.SQL('GRANT SELECT ON ALL TABLES IN SCHEMA lab1 TO {}').format(sql.Identifier(role)))
        conn.execute(sql.SQL('REVOKE ALL ON lab1.audit_log FROM {}').format(sql.Identifier(role)))
        conn.execute(sql.SQL('REVOKE ALL ON lab1.daily_sales FROM {}').format(sql.Identifier(role)))
        for table in ('users', 'sessions', 'auth_rate_limits'):
            conn.execute(sql.SQL('GRANT INSERT, UPDATE, DELETE ON lab1.{} TO {}').format(sql.Identifier(table), sql.Identifier(role)))
        conn.execute(sql.SQL('GRANT USAGE ON SEQUENCE lab1.users_user_id_seq TO {}').format(sql.Identifier(role)))
        for table in ('conferences','participants','rooms','sections','talks','organizations'):
            conn.execute(sql.SQL('GRANT INSERT, UPDATE, DELETE ON lab1.{} TO {}').format(sql.Identifier(table),sql.Identifier(role)))
        conn.execute(sql.SQL('GRANT USAGE ON SEQUENCE lab1.conferences_conference_id_seq, lab1.participants_participant_id_seq, lab1.rooms_room_id_seq, lab1.talks_talk_id_seq, lab1.organizations_organization_id_seq TO {}').format(sql.Identifier(role)))
        for signature in ('register_participant(bigint,bigint)', 'confirm_registration(bigint,bigint,numeric)', 'cancel_registration(bigint,bigint,text)', 'set_capacity(bigint,integer)', 'refresh_sales()'):
            conn.execute(sql.SQL('GRANT EXECUTE ON FUNCTION lab1.'+signature+' TO {}').format(sql.Identifier(role)))
        print('Application role provisioned')

if __name__=='__main__':
    provision()
