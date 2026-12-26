SELECT
    r.*,
    p.conference_id,
    p.participant_id,
    c.title,
    u.full_name
FROM lab1.refunds r
    JOIN lab1.payments p USING (payment_id)
    JOIN lab1.conferences c USING (conference_id)
    JOIN lab1.participants u USING (participant_id)
ORDER BY
    r.refund_id DESC
LIMIT %s OFFSET %s;
