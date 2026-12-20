"""Conference operations API. OpenAPI: /docs and /openapi.json."""
import os
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Optional, List
import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

app = FastAPI(title='Организация конференций', version='1.0.0', description='Учебная система. Оплата — запись учебной операции, внешнего эквайринга нет. CRUD основных сущностей, регистрация, билет, возврат, программа и аналитика.')
ROOT=Path(__file__).resolve().parents[1]

def connect():
    return psycopg.connect(os.environ.get('DATABASE_URL',''),
        user=os.environ.get('APP_DB_USER','conference_app'),
        password=os.environ['APP_DB_PASSWORD'],row_factory=dict_row)

@app.exception_handler(psycopg.Error)
def database_error(request, exc):
    state=exc.sqlstate or ''
    if state=='P0002': status,message=404,'Объект не найден'
    elif state.startswith('23') or state in ('40001','40P01','55P03'):
        status,message=409,'Операция конфликтует с данными или бизнес-правилом'
    elif state.startswith('22'): status,message=422,'Недопустимое значение'
    else: status,message=503,'База данных недоступна или операция не выполнена'
    return JSONResponse(status_code=status,content={'detail':message,'sqlstate':state})

class Input(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
class Participant(Input):
    full_name: str=Field(min_length=1,max_length=150)
    email: str=Field(min_length=3,max_length=254,pattern=r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
    organization: Optional[str]=Field(default=None,min_length=1,max_length=200)
    @field_validator('email')
    @classmethod
    def lower_email(cls,value): return value.lower()
class Conference(Input):
    title: str=Field(min_length=1,max_length=200)
    starts_on: date
    ends_on: date
    registration_fee: Decimal=Field(default=0,ge=0,le=1000000,max_digits=10,decimal_places=2)
class Room(Input):
    venue_address: str=Field(min_length=1,max_length=250)
    room_name: str=Field(min_length=1,max_length=80)
    capacity: int=Field(gt=0)
class Section(Input):
    conference_id: int=Field(gt=0)
    section_no: int=Field(gt=0)
    title: str=Field(min_length=1,max_length=150)
    room_id: int=Field(gt=0)
    starts_at: datetime
    ends_at: datetime
    @field_validator('starts_at','ends_at')
    @classmethod
    def aware(cls,value):
        if value.tzinfo is None: raise ValueError('Укажите часовой пояс')
        return value
class Talk(Input):
    conference_id: int=Field(gt=0)
    section_no: int=Field(gt=0)
    speaker_id: int=Field(gt=0)
    title: str=Field(min_length=1,max_length=250)
    duration_minutes: int=Field(ge=5,le=180)

TABLES={
 'participants':(Participant,['participant_id'],'full_name'),
 'conferences':(Conference,['conference_id'],'title'),
 'rooms':(Room,['room_id'],'room_name'),
 'sections':(Section,['conference_id','section_no'],'title'),
 'talks':(Talk,['talk_id'],'title'),
}

def table_ident(name): return sql.Identifier('lab1',name)
def insert(conn,table,values):
    columns=list(values)
    statement=sql.SQL('INSERT INTO {} ({}) VALUES ({}) RETURNING *').format(table_ident(table),sql.SQL(',').join(map(sql.Identifier,columns)),sql.SQL(',').join(sql.Placeholder() for _ in columns))
    return conn.execute(statement,[values[k] for k in columns]).fetchone()
def key_where(keys,key):
    try:
        values=[int(v) for v in key.split(':')]
        if len(values)!=len(keys) or min(values)<1: raise ValueError()
    except ValueError:
        raise HTTPException(422,'Ключ: положительный ID; для секции conference_id:section_no')
    return sql.SQL(' AND ').join(sql.SQL('{}=%s').format(sql.Identifier(k)) for k in keys),values

def crud(table,model,keys,search_field):
    def listing(q: str='',sort: str=keys[0],descending: bool=False,limit: int=Query(20,ge=1,le=100),offset: int=Query(0,ge=0)):
        if sort not in list(model.model_fields)+keys: raise HTTPException(422,'Неизвестное поле сортировки')
        order=[sort]+[k for k in keys if k!=sort]
        statement=sql.SQL('SELECT * FROM {} WHERE {} ILIKE %s ORDER BY {} LIMIT %s OFFSET %s').format(table_ident(table),sql.Identifier(search_field),sql.SQL(',').join(sql.SQL('{} {}').format(sql.Identifier(k),sql.SQL('DESC' if descending else 'ASC')) for k in order))
        with connect() as conn:
            items=conn.execute(statement,('%'+q+'%',limit,offset)).fetchall()
            total=conn.execute(sql.SQL('SELECT count(*) n FROM {} WHERE {} ILIKE %s').format(table_ident(table),sql.Identifier(search_field)),('%'+q+'%',)).fetchone()['n']
        return {'items':items,'total':total,'limit':limit,'offset':offset}
    def create(payload):
        with connect() as conn: return insert(conn,table,payload.model_dump())
    create.__annotations__['payload']=model
    def read(key: str):
        where,values=key_where(keys,key)
        with connect() as conn: row=conn.execute(sql.SQL('SELECT * FROM {} WHERE {}').format(table_ident(table),where),values).fetchone()
        if row is None: raise HTTPException(404,'Объект не найден')
        return row
    def update(key: str,payload):
        where,values=key_where(keys,key)
        data=payload.model_dump()
        for k,v in zip(keys,values):
            if k in data and data[k]!=v: raise HTTPException(422,'Изменение первичного ключа запрещено')
        with connect() as conn:
            row=conn.execute(sql.SQL('UPDATE {} SET {} WHERE {} RETURNING *').format(table_ident(table),sql.SQL(',').join(sql.SQL('{}=%s').format(sql.Identifier(k)) for k in data),where),list(data.values())+values).fetchone()
        if row is None: raise HTTPException(404,'Объект не найден')
        return row
    update.__annotations__['payload']=model
    def delete(key: str):
        where,values=key_where(keys,key)
        with connect() as conn: row=conn.execute(sql.SQL('DELETE FROM {} WHERE {} RETURNING *').format(table_ident(table),where),values).fetchone()
        if row is None: raise HTTPException(404,'Объект не найден')
        return {'deleted':row}
    for suffix,method,handler in [('', 'GET',listing),('', 'POST',create),('/{key}','GET',read),('/{key}','PUT',update),('/{key}','DELETE',delete)]:
        app.add_api_route('/'+table+suffix,handler,methods=[method],tags=[table],name=method+'_'+table,status_code=201 if method=='POST' else 200)

class Batch(Input):
    rows: List[dict]=Field(min_length=1,max_length=500)
@app.post('/participants/import',tags=['import'])
def batch_import(payload: Batch):
    accepted=[]; rejected=[]
    with connect() as conn:
        conn.execute("SELECT 1")  # outer transaction, rows use nested savepoints
        for i,row in enumerate(payload.rows,1):
            try:
                value=Participant.model_validate(row)
                with conn.transaction(): result=insert(conn,'participants',value.model_dump())
                accepted.append({'row':i,'participant_id':result['participant_id']})
            except ValidationError:
                rejected.append({'row':i,'error':'validation'})
            except psycopg.IntegrityError as exc:
                rejected.append({'row':i,'error':exc.sqlstate})
    return {'accepted':accepted,'rejected':rejected}

for table,(model,keys,search_field) in TABLES.items(): crud(table,model,keys,search_field)

class Registration(Input):
    conference_id: int=Field(gt=0)
    participant_id: int=Field(gt=0)
class Confirmation(Input):
    amount: Decimal=Field(ge=0,le=1000000,max_digits=10,decimal_places=2)
class Cancellation(Input):
    reason: str=Field(min_length=1,max_length=1000)
class Capacity(Input):
    capacity: int=Field(gt=0)

@app.post('/registrations',status_code=201,tags=['business'])
def register(payload: Registration):
    with connect() as conn:
        conn.execute('SELECT lab1.register_participant(%s,%s)',(payload.conference_id,payload.participant_id))
    return {'status':'registered',**payload.model_dump()}
@app.get('/registrations',tags=['business'])
def registrations(conference_id: Optional[int]=None,status: Optional[str]=None,limit: int=Query(20,ge=1,le=100),offset: int=Query(0,ge=0)):
    if status not in (None,'registered','confirmed','cancelled'): raise HTTPException(422,'Неизвестный статус')
    with connect() as conn:
        return conn.execute('SELECT * FROM lab1.registration_details WHERE (%s::bigint IS NULL OR conference_id=%s) AND (%s::text IS NULL OR status=%s) ORDER BY registered_at DESC,conference_id,participant_id LIMIT %s OFFSET %s',(conference_id,conference_id,status,status,limit,offset)).fetchall()
@app.post('/registrations/{cid}/{pid}/confirm',tags=['business'])
def confirm(cid: int,pid: int,payload: Confirmation):
    with connect() as conn: result=conn.execute('SELECT lab1.confirm_registration(%s,%s,%s) AS ticket_id',(cid,pid,payload.amount)).fetchone()
    return result
@app.post('/registrations/{cid}/{pid}/cancel',tags=['business'])
def cancel(cid: int,pid: int,payload: Cancellation):
    with connect() as conn: conn.execute('SELECT lab1.cancel_registration(%s,%s,%s)',(cid,pid,payload.reason))
    return {'status':'cancelled'}
@app.put('/conferences/{cid}/capacity',tags=['business'])
def capacity(cid: int,payload: Capacity):
    with connect() as conn: conn.execute('SELECT lab1.set_capacity(%s,%s)',(cid,payload.capacity))
    return payload.model_dump()
class Program(Input):
    section: Section
    talks: List[Talk]=Field(min_length=1,max_length=100)
@app.post('/program',tags=['business'],status_code=201)
def program(payload: Program):
    with connect() as conn:
        section=insert(conn,'sections',payload.section.model_dump())
        talks=[]
        for talk in payload.talks:
            if (talk.conference_id,talk.section_no)!=(payload.section.conference_id,payload.section.section_no):
                raise HTTPException(422,'Доклад относится к другой секции')
            talks.append(insert(conn,'talks',talk.model_dump()))
    return {'section':section,'talks':talks}

REPORTS={p.stem:p for p in (ROOT/'sql/reports').glob('*.sql')}
@app.get('/reports',tags=['reports'])
def reports(): return sorted(REPORTS)
@app.get('/reports/{name}',tags=['reports'])
def report(name: str,limit: int=Query(100,ge=1,le=1000),offset: int=Query(0,ge=0)):
    if name not in REPORTS: raise HTTPException(404,'Отчёт не найден')
    query=REPORTS[name].read_text().strip().rstrip(';')
    with connect() as conn: return conn.execute(query+' LIMIT %s OFFSET %s',(limit,offset)).fetchall()
@app.post('/sales/refresh',tags=['reports'])
def refresh():
    with connect() as conn: conn.execute('SELECT lab1.refresh_sales()')
    return {'refreshed':True}
@app.get('/sales',tags=['reports'])
def sales(limit: int=Query(100,ge=1,le=1000),offset: int=Query(0,ge=0)):
    with connect() as conn: return conn.execute('SELECT * FROM lab1.daily_sales ORDER BY day,conference_id LIMIT %s OFFSET %s',(limit,offset)).fetchall()
@app.get('/health',tags=['system'])
def health():
    with connect() as conn: conn.execute('SELECT 1 FROM lab1.conferences LIMIT 1')
    return {'status':'ok'}
