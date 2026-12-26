INSERT INTO lab1.talks (conference_id, section_no, speaker_id, title, duration_minutes)
    VALUES (%(conference_id)s, %(section_no)s, %(speaker_id)s, %(title)s, %(duration_minutes)s)
RETURNING
    *;
