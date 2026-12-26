WITH LOCKED AS MATERIALIZED (
    SELECT
        conference_id,
        section_no
    FROM lab1.sections
    WHERE conference_id = %(key_conference_id)s
        AND section_no = %(key_section_no)s
    FOR UPDATE)
DELETE FROM lab1.sections
WHERE (conference_id, section_no) IN (
        SELECT
            conference_id,
            section_no
        FROM LOCKED)
RETURNING
    *;
