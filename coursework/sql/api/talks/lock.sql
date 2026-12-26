SELECT
    *
FROM lab1.talks
WHERE talk_id = %(key_talk_id)s
FOR UPDATE;
