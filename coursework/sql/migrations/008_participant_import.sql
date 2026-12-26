-- Один вызов из API. Вложенный блок EXCEPTION создаёт точку сохранения
-- для каждой строки: конфликт не отменяет успешно добавленных участников.
-- include-function: 008_participant_import.import_participants
REVOKE ALL ON FUNCTION
    lab1.import_participants (jsonb)
FROM PUBLIC;
