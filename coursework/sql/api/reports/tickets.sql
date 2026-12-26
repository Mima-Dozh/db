SELECT
    t.*,
    c.title,
    u.full_name
FROM lab1.tickets t
    JOIN lab1.conferences c USING (conference_id)
    JOIN lab1.participants u USING (participant_id)
ORDER BY
    t.ticket_id DESC
LIMIT %s OFFSET %s;
