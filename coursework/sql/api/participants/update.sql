WITH LOCKED AS MATERIALIZED (
    SELECT
        participant_id
    FROM lab1.participants
    WHERE participant_id = %(key_participant_id)s
    FOR UPDATE)
UPDATE lab1.participants
SET
    full_name = %(full_name)s,
    email = %(email)s,
    organization = %(organization)s
WHERE (participant_id) IN (
    SELECT
        participant_id
    FROM LOCKED)
RETURNING
    *;
