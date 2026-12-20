"""Three real query patterns on >=100,000 rows, before/after secondary indexes."""
import argparse
import json
import os
import statistics
import time
import uuid
from pathlib import Path
import psycopg
from psycopg import sql

ROOT=Path(__file__).resolve().parents[1]

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--rows',type=int,default=100000)
    args=parser.parse_args()
    if args.rows<100000: parser.error('--rows must be >= 100000')
    schema='perf_'+uuid.uuid4().hex[:12]
    results={};plans={}
    with psycopg.connect(os.environ.get('ADMIN_DATABASE_URL','dbname=conference_coursework'),autocommit=True) as c:
        c.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))
        try:
            c.execute(sql.SQL('SET search_path TO {},public').format(sql.Identifier(schema)))
            c.execute('CREATE TABLE participants(participant_id bigint PRIMARY KEY,full_name text NOT NULL)')
            c.execute('CREATE TABLE conferences(conference_id bigint PRIMARY KEY,title text NOT NULL)')
            c.execute('CREATE TABLE registrations(conference_id bigint NOT NULL REFERENCES conferences,participant_id bigint NOT NULL REFERENCES participants,registered_at timestamptz NOT NULL,status varchar(20) NOT NULL,fee_due numeric(10,2) NOT NULL,PRIMARY KEY(conference_id,participant_id))')
            c.execute('CREATE TABLE payments(payment_id bigint PRIMARY KEY,conference_id bigint NOT NULL,participant_id bigint NOT NULL,amount numeric(10,2) NOT NULL,paid_at timestamptz NOT NULL,UNIQUE(conference_id,participant_id),FOREIGN KEY(conference_id,participant_id) REFERENCES registrations)')
            c.execute("INSERT INTO participants SELECT n,'Участник '||n FROM generate_series(1,10000) g(n)")
            c.execute("INSERT INTO conferences SELECT n,'Конференция '||n FROM generate_series(1,%s) g(n)",((args.rows+14999)//10000,))
            reg_insert="""INSERT INTO registrations SELECT (n-1)/10000+1,(n-1)%%10000+1,
                '2027-01-01'::timestamptz+(n%%365)*interval '1 day',
                CASE WHEN n%%5=0 THEN 'registered' ELSE 'confirmed' END,2000
                FROM generate_series(%s,%s) g(n)"""
            c.execute(reg_insert,(1,args.rows))
            c.execute("INSERT INTO payments SELECT n,(n-1)/10000+1,(n-1)%%10000+1,2000,'2027-01-01'::timestamptz+(n%%365)*interval '1 day' FROM generate_series(1,%s) g(n)",(args.rows,))
            for table in ('participants','conferences','registrations','payments'): c.execute('ANALYZE '+table)
            queries={
              'История участника': 'SELECT r.*,c.title FROM registrations r JOIN conferences c USING(conference_id) WHERE participant_id=42 ORDER BY registered_at DESC',
              'Ожидающие за период': "SELECT conference_id,count(*) FROM registrations WHERE status='registered' AND registered_at>='2027-03-01' AND registered_at<'2027-03-06' GROUP BY conference_id",
              'Оплаты за день': "SELECT conference_id,sum(amount) FROM payments WHERE paid_at>='2027-06-01' AND paid_at<'2027-06-02' GROUP BY conference_id",
            }
            for phase in ('before','after'):
                if phase=='after':
                    c.execute('CREATE INDEX registrations_participant_history ON registrations(participant_id,registered_at DESC)')
                    c.execute("CREATE INDEX registrations_pending_date ON registrations(registered_at,conference_id) WHERE status='registered'")
                    c.execute('CREATE INDEX payments_date ON payments(paid_at) INCLUDE(amount,conference_id)')
                    c.execute('ANALYZE registrations');c.execute('ANALYZE payments')
                for name,query in queries.items():
                    c.execute(query).fetchall()  # одинаковый прогрев
                    samples=[]
                    for i in range(5):
                        plan=c.execute('EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) '+query).fetchone()[0][0]
                        samples.append(plan['Execution Time'])
                        plans.setdefault(name,{}).setdefault(phase,[]).append(plan)
                    results.setdefault(name,{})[phase]={'median_ms':statistics.median(samples),'times_ms':samples,'shared_hit_blocks':plan['Plan']['Shared Hit Blocks'],'shared_read_blocks':plan['Plan']['Shared Read Blocks']}
                with c.transaction(force_rollback=True):
                    plan=c.execute('EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) '+reg_insert,(args.rows+1,args.rows+5000)).fetchone()[0][0]
                    results.setdefault('INSERT 5000 регистраций',{})[phase]={'median_ms':plan['Execution Time'],'note':'one run, rollback, includes FK checks'}
            version=c.execute('SELECT version()').fetchone()[0]
            out={'postgres':version,'rows_per_operation_table':args.rows,'results':results,'plans':plans}
            (ROOT/'results/benchmark.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
            lines=['# Измерения производительности','',version,'',f'В отдельной схеме: {args.rows:,} регистраций, {args.rows:,} оплат, 10 000 участников. Основные учебные данные не изменяются.',
             '','Для SELECT: прогрев и медиана пяти запусков EXPLAIN (ANALYZE, BUFFERS). Настройки планировщика не менялись. INSERT: один запуск каждой фазы с откатом, результат ориентировочный.',
             '','| Запрос | До, мс | После, мс | До / после |','|---|---:|---:|---:|']
            for name,r in results.items():
                b=r['before']['median_ms'];a=r['after']['median_ms']
                lines.append(f'| {name} | {b:.3f} | {a:.3f} | {b/a:.2f} |')
            lines.extend(['','JSON содержит полные планы, буферы и все пять времён каждого SELECT. Вторичные индексы добавляют место и работу при INSERT/UPDATE/DELETE; замер INSERT включает также внешние ключи. Замеры зависят от кэша и оборудования, переносить абсолютные значения на другой сервер нельзя.','', 'Платёжные строки в нагрузочной схеме предназначены для исследования планов: набор не моделирует завершённую оплату каждой регистрации. Бизнес-сценарии проверяются отдельно на основной модели.'])
            (ROOT/'results/benchmark.md').write_text('\n'.join(lines)+'\n')
            print('\n'.join(lines))
        finally:
            c.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(schema)))
if __name__=='__main__': main()
