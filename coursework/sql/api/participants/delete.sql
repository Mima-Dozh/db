WITH LOCKED AS MATERIALIZED (
    SELECT
        participant_id
    FROM lab1.participants
    WHERE participant_id = %(key_participant_id)s
    FOR UPDATE)
DELETE FROM lab1.participants
WHERE (participant_id) IN (
        SELECT
            participant_id
        FROM LOCKED)
RETURNING
    *;
