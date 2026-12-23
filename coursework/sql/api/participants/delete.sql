DELETE FROM lab1.participants
WHERE participant_id = %(key_participant_id)s
RETURNING *;
