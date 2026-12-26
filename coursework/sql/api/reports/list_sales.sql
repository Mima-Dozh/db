SELECT
    *
FROM lab1.visible_daily_sales
ORDER BY
    day,
    conference_id
LIMIT %s OFFSET %s;
