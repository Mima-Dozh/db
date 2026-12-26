INSERT INTO payments
SELECT
    n,
    (n - 1) / 10000 + 1, (n - 1) %%10000 + 1,
    2000,
    '2027-01-01'::timestamptz + (n%%365) * interval '1 day'
FROM generate_series(1, %s) g (n);
