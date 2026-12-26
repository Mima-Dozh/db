INSERT INTO registrations
SELECT
    (n - 1) / 10000 + 1, (n - 1) %%10000 + 1,
    '2027-01-01'::timestamptz + (n%%365) * interval '1 day',
    CASE WHEN n%%5 = 0 THEN
        'registered'
    ELSE
        'confirmed'
    END,
    2000
FROM generate_series(%s, %s) g (n);
