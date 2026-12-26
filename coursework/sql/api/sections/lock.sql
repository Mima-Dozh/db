SELECT
    *
FROM lab1.sections
WHERE conference_id = %(key_conference_id)s
    AND section_no = %(key_section_no)s
FOR UPDATE;
