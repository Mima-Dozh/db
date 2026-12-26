WITH LOCKED AS MATERIALIZED (
    SELECT
        talk_id
    FROM lab1.talks
    WHERE talk_id = %(key_talk_id)s
    FOR UPDATE)
DELETE FROM lab1.talks
WHERE (talk_id) IN (
        SELECT
            talk_id
        FROM LOCKED)
RETURNING
    *;
