WITH LOCKED AS MATERIALIZED (
    SELECT
        conference_id,
        section_no
    FROM lab1.sections
    WHERE conference_id = %(key_conference_id)s
        AND section_no = %(key_section_no)s
    FOR UPDATE)
UPDATE lab1.sections
SET
    conference_id = %(conference_id)s,
    section_no = %(section_no)s,
    title = %(title)s,
    room_id = %(room_id)s,
    starts_at = %(starts_at)s,
    ends_at = %(ends_at)s
WHERE (conference_id, section_no) IN (
    SELECT
        conference_id,
        section_no
    FROM LOCKED)
RETURNING
    *;
