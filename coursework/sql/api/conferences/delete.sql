DELETE FROM lab1.conferences
WHERE conference_id = %(key_conference_id)s
RETURNING *;
