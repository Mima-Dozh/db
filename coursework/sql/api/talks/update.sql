UPDATE lab1.talks
SET conference_id = %(conference_id)s,
    section_no = %(section_no)s,
    speaker_id = %(speaker_id)s,
    title = %(title)s,
    duration_minutes = %(duration_minutes)s
WHERE talk_id = %(key_talk_id)s
RETURNING *;
