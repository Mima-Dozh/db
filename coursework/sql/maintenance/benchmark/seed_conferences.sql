INSERT INTO conferences
SELECT
    n,
    'Конференция ' || n
FROM generate_series(1, %s) g (n);
