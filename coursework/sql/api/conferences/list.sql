WITH filtered AS MATERIALIZED (
    SELECT *
    FROM lab1.conference_details
    WHERE title ILIKE ('%%' || %(q)s || '%%')
), page AS (
    SELECT *
    FROM filtered
    ORDER BY {order_by}
    LIMIT %(limit)s
    OFFSET %(offset)s
)
SELECT
    COALESCE(
        (SELECT jsonb_agg(to_jsonb(page) ORDER BY {order_by}) FROM page),
        '[]'::jsonb
    ) AS items,
    (SELECT count(*) FROM filtered) AS total,
    %(limit)s::integer AS limit,
    %(offset)s::integer AS offset;
