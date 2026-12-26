INSERT INTO lab1.sections (conference_id, section_no, title, room_id, starts_at, ends_at)
    VALUES (%(conference_id)s, %(section_no)s, %(title)s, %(room_id)s, %(starts_at)s, %(ends_at)s)
RETURNING
    *;
