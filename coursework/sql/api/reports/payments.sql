SELECT
    p.*,
    c.title,
    u.full_name
FROM lab1.payments p
    JOIN lab1.conferences c USING (conference_id)
    JOIN lab1.participants u USING (participant_id)
ORDER BY
    p.payment_id DESC
LIMIT %s OFFSET %s;
