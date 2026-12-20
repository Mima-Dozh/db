-- 1.2. Весь учебный сценарий откатывается; исходные данные сохраняются.
BEGIN;
SET LOCAL search_path TO lab1, public;

-- 1. Новая сущность и связанные операции. Идентификатор передаётся через RETURNING.
WITH new_participant AS (
    INSERT INTO participants (full_name, email, organization)
    VALUES ('Тестовый участник DML', 'lab2.dml@example.org', NULL)
    RETURNING participant_id
)
INSERT INTO registrations (conference_id, participant_id, registered_at, status)
SELECT c.conference_id, p.participant_id, '2027-01-10 12:00:00+03', 'registered'
FROM new_participant p CROSS JOIN conferences c
WHERE c.title = 'ЛР2: Инженерия данных'
RETURNING *;

-- 2. Подтверждение созданной регистрации.
UPDATE registrations r SET status = 'confirmed'
FROM participants p
WHERE r.participant_id = p.participant_id AND p.email = 'lab2.dml@example.org'
  AND r.status = 'registered'
RETURNING r.*;

-- 3. Отмена неподтверждённых регистраций на уже завершившиеся к дате среза события.
-- Фиксированная дата делает результат воспроизводимым.
UPDATE registrations r SET status = 'cancelled'
FROM conferences c
WHERE r.conference_id = c.conference_id
  AND c.ends_on < DATE '2027-03-01' AND r.status = 'registered'
RETURNING r.*;

-- 4. Сначала удаляется дочерняя запись, затем участник (FK ON DELETE RESTRICT).
DELETE FROM registrations r USING participants p
WHERE r.participant_id = p.participant_id AND p.email = 'lab2.dml@example.org'
RETURNING r.*;
DELETE FROM participants WHERE email = 'lab2.dml@example.org' RETURNING *;

-- 5. Возвращает и массово изменённые статусы. Значения sequence не откатываются.
ROLLBACK;
SELECT count(*) AS demo_participants_after_rollback
FROM lab1.participants WHERE email = 'lab2.dml@example.org';
