# Лабораторная работа № 3: запуск

Нужны работающий PostgreSQL 17 и утилиты `psql`, `createdb`.

```sh
cd /Users/dima-mozhaev/Documents/db/lab3
export PATH="/opt/homebrew/opt/postgresql@17/bin:$PATH"
pg_isready
```

## Подготовка новой базы

Выполнить один раз для новой базы:

```sh
createdb conference_lab3
psql -X -v ON_ERROR_STOP=1 -d conference_lab3 -f ../lab1/schema.sql
psql -X -v ON_ERROR_STOP=1 -d conference_lab3 -f ../lab1/data.sql
psql -X -v ON_ERROR_STOP=1 -d conference_lab3 -f ../lab2/data.sql
```

Если база с ЛР1 и ЛР2 уже существует, пропустить подготовку и заменить
`conference_lab3` в следующих командах на её имя, например `conference_lab1`.
Повторная загрузка схемы и данных ЛР1/ЛР2 в существующую базу не нужна.

## Части 1 и 2

```sh
psql -X -v ON_ERROR_STOP=1 -d conference_lab3 -f part1_queries.sql
psql -X -v ON_ERROR_STOP=1 -d conference_lab3 -f part2_views.sql
```

Первая команда выводит результаты аналитических запросов. Вторая создаёт
обычные представления. Посмотреть данные представления:

```sh
psql -X -d conference_lab3 -c "SELECT * FROM lab3.registration_details ORDER BY conference_id, participant_id;"
```

## Части 3 и 4

Часть 3 создаёт сохранённую сводку напрямую по таблицам `lab1`;
представление `section_ranking` не требуется.

```sh
psql -X -v ON_ERROR_STOP=1 -d conference_lab3 -f part3_materialized_view.sql
psql -X -d conference_lab3 -c "SELECT * FROM lab3.conference_summary ORDER BY conference_id;"
```

После изменения исходных данных обновить сохранённый отчёт:

```sh
psql -X -v ON_ERROR_STOP=1 -d conference_lab3 -f part4_refresh.sql
```

Часть 4 выполняет ручное обновление; периодический запуск автоматически
не настраивается. Обычные представления из части 2 обновления через `REFRESH`
не требуют.

`IF NOT EXISTS` не заменяет определение уже существующего материализованного
представления. Если отчёт создан по старой версии SQL, его определение нужно
обновить отдельно; `REFRESH` пересчитывает данные по прежнему определению.
