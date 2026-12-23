UPDATE lab1.participants
SET full_name = %(full_name)s,
    email = %(email)s,
    organization = %(organization)s
WHERE participant_id = %(key_participant_id)s
RETURNING *;
