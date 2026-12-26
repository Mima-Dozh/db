SELECT
    *
FROM lab1.registration_details
WHERE (%s::bigint IS NULL
    OR conference_id = %s)
AND (%s::text IS NULL
    OR status = %s)
ORDER BY
    registered_at DESC,
    conference_id,
    participant_id
LIMIT %s OFFSET %s;
