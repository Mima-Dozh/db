-- Список участников с конференциями и необязательным билетом.
SELECT
    *
FROM lab1.registration_details
ORDER BY
    registered_at DESC,
    conference_id,
    participant_id;
