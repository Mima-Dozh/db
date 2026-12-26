SELECT
    to_jsonb (t) - %s::text[] AS row
FROM lab1.{} t
ORDER BY
    ROW;
