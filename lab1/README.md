# Запуск

Нужны PostgreSQL 17 и утилиты `createdb`, `psql`.

```sh
cd /Users/dima-mozhaev/Documents/db/lab1
export PATH="/opt/homebrew/opt/postgresql@17/bin:$PATH"
```

Если локальный сервер ещё не запущен:

```sh
pg_ctl -D /opt/homebrew/var/postgresql@17 -l /tmp/lab1-postgresql.log start
```

Создать новую базу и загрузить структуру и данные (выполняется один раз):

```sh
createdb conference_lab1
psql -X -v ON_ERROR_STOP=1 -d conference_lab1 -f schema.sql
psql -X -v ON_ERROR_STOP=1 -d conference_lab1 -f data.sql
```

Запустить проверки и примеры запросов:

```sh
psql -X -v ON_ERROR_STOP=1 -d conference_lab1 -f constraints_test.sql
psql -X -v ON_ERROR_STOP=1 -d conference_lab1 -f queries.sql
```

Открыть базу для ручных запросов:

```sh
psql -d conference_lab1
```

Внутри `psql` выбрать схему:

```sql
SET search_path TO lab1, public;
```

При необходимости применить учебную миграцию (один раз):

```sh
psql -X -v ON_ERROR_STOP=1 -d conference_lab1 -f migration.sql
```
