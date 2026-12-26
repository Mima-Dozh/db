INSERT INTO participants
SELECT
    n,
    'Участник ' || n
FROM generate_series(1, 10000) g (n);
