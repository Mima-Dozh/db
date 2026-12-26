SELECT
    *
FROM lab1.conference_details
WHERE conference_id = %(key_conference_id)s;
