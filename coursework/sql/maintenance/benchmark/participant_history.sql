SELECT
    r.*,
    c.title
FROM registrations r
    JOIN conferences c USING (conference_id)
WHERE participant_id = 42
ORDER BY
    registered_at DESC;
