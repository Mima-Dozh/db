-- Последняя неотменённая регистрация для адресной коммуникации.
WITH ranked AS (
    SELECT
        r.*,
        row_number() OVER (PARTITION BY participant_id ORDER BY registered_at DESC,
            conference_id DESC) AS rn
    FROM lab1.registrations r
    WHERE status <> 'cancelled'
)
SELECT
    r.participant_id,
    p.full_name,
    p.email,
    r.conference_id,
    r.status,
    r.registered_at
FROM ranked r
    JOIN lab1.participants p USING (participant_id)
WHERE rn = 1
ORDER BY
    participant_id;
