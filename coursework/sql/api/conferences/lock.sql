SELECT
    c.*,
    s.capacity
FROM lab1.conferences c
    JOIN lab1.conference_settings s USING (conference_id)
WHERE c.conference_id = %(key_conference_id)s
FOR UPDATE
    OF c;
