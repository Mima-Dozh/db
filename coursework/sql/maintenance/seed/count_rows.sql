SELECT
    sum(n)
FROM (
    SELECT
        count(*) n
    FROM participants
    UNION ALL
    SELECT
        count(*)
    FROM registrations
    UNION ALL
    SELECT
        count(*)
    FROM payments
    UNION ALL
    SELECT
        count(*)
    FROM tickets
    UNION ALL
    SELECT
        count(*)
    FROM refunds) x;
