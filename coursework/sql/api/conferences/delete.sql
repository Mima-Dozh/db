WITH LOCKED AS MATERIALIZED (
    SELECT
        conference_id
    FROM lab1.conferences
    WHERE conference_id = %(key_conference_id)s
    FOR UPDATE)
DELETE FROM lab1.conferences
WHERE (conference_id) IN (
        SELECT
            conference_id
        FROM LOCKED)
RETURNING
    *;
