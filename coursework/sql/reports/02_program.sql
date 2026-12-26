-- Пустые и недозаполненные секции требуют работы программного комитета.
SELECT
    c.title AS conference,
    s.*,
    round(100.0 * talk_minutes / nullif (available_minutes, 0), 2) AS fill_pct
FROM lab1.section_load s
    JOIN lab1.conferences c USING (conference_id)
WHERE talk_minutes < available_minutes
ORDER BY
    fill_pct,
    conference_id,
    section_no;
