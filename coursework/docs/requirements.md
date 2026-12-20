# Соответствие техническому заданию

| Пункт ТЗ | Реализация и проверка |
|---|---|
| 2.1: ≥8 связанных содержательных таблиц | 10 таблиц; `sql/migrations/001_labs.sql`, `002_business.sql`, `docs/er_diagram.mmd`. Аудит и реестр миграций не посчитаны |
| 1:1, 1:N, M:N | conference_settings-конференция; конференция-секции; участники-конференции через registrations |
| 3НФ, зависимости и решения | Разделы 1–3 `docs/report.md`: зависимости по ключам, снимок тарифа и счётчик мест |
| Типы, PK/FK/NOT NULL/UNIQUE/CHECK | Миграции 001–002, тесты ограничений |
| ON DELETE / ON UPDATE | Каскад программы, RESTRICT финансов и участников; ON UPDATE NO ACTION, ключи неизменяемые |
| ≥3 бизнес-ограничений | Лимит билетов, отсутствие пересечений залов, программа помещается в секцию; `tests/test_system.py` |
| 2.2: ≥1000 строк | Воспроизводимый `scripts/seed.py`, реальные количества в `results/seed_counts.json` |
| ≥100000 для нагрузки | `scripts/benchmark.py`: 100000 регистраций + 100000 оплат в отдельной временной схеме |
| Пакетный импорт | `POST /participants/import`: до 500 строк, валидация, номера ошибок, savepoint на строку |
| Миграция с сохранением | 002 добавляет fee_due и бизнес-таблицы; полное сравнение строк в `scripts/verify.py`, `results/migration_check.json`; SHA-256 и повторный запуск |
| 3: ≥8 SQL-запросов | `sql/reports/01`–`08`; JOIN/LEFT JOIN, GROUP BY/HAVING, NOT EXISTS, CTE, ROW_NUMBER/RANK/LAG/SUM OVER |
| 2 комплексных отчёта | 03_finance: независимые агрегаты финансов/регистраций/программы; 04_dynamics: календарная сетка, агрегация, оконные показатели |
| 2 VIEW + MATERIALIZED VIEW | registration_details, section_load, daily_sales; `POST /sales/refresh` |
| 4: ≥2 функций | register_participant, confirm_registration, cancel_registration, set_capacity, refresh_sales |
| ≥2 триггеров | ticket_seat, program_capacity, section_duration, conference_defaults; аудит регистраций, оплат, возвратов |
| Аудит ≥2 сущностей | audit_log: таблица, INSERT/UPDATE/DELETE, old/new JSONB, время, session_user; откатывается вместе с операцией |
| 5: ≥2 атомарных операций | Подтверждение: оплата+статус+билет; отмена: возврат+удаление билета+статус; также программа: секция+доклады |
| Конкурентность и аномалия | Два независимых соединения, последнее место; отдельный незащищённый check-then-write продаёт два места; блокировка устраняет ошибку |
| Ошибка блокировки | lock_timeout -> 55P03, rollback и повтор; конфликт бизнес-условия -> 23514, HTTP 409 |
| 6: ≥3 EXPLAIN ANALYZE BUFFERS | Полные планы и времена в `results/benchmark.json`; сравнение, анализ плана и стоимость вставки в записке |
| 7: приложение | REST API, Swagger `/docs`, OpenAPI `/openapi.json`; пять CRUD-сущностей, фильтры, сортировка, limit/offset, обработка ошибок |
| ≥3 законченных сценариев | Регистрация+подтверждение+билет; отмена+возврат; составление программы |
| Отдельная роль | `scripts/provision.py`: без суперпользователя/DDL, финансовые записи только через функции; секреты из env, pg_temp последним в search_path |
| 8: автоматические проверки | `scripts/verify.py`, `tests/test_system.py`; протокол pytest в results |
| Docker Compose | `compose.yaml`, `Dockerfile`, генератор секретов; контейнерный запуск проверен: PostgreSQL/API healthy, 31 тест прошёл, протоколы results/docker |
| 9: материалы | Исходники, SQL, ER, записка PDF + Markdown, инструкции, `docs/contribution.md` |
| Записка ≤20 страниц основного текста | PDF с нумерацией, Times New Roman 14 пт, интервал 1,5, поля 30/15/20/20 мм; титульные реквизиты оставлены для заполнения |

ТЗ допускает LLM, но требует личного понимания. Перед сдачей заполните достоверные реквизиты и вклад, согласуйте предметную область, разберите демонстрационные сценарии и повторите запуск перед защитой.
