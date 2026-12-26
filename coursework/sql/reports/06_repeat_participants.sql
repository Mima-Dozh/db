-- Участники с опытом подтверждённого участия в нескольких конференциях.
SELECT
    p.participant_id,
    p.full_name,
    count(*) AS conferences
FROM lab1.participants p
    JOIN lab1.registrations r USING (participant_id)
WHERE r.status = 'confirmed'
GROUP BY
    p.participant_id
HAVING
    count(*) >= 2
ORDER BY
    conferences DESC,
    p.participant_id;
