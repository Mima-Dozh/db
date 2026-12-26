-- Комплексный отчёт: календарная сетка, дневная воронка, накопление и изменение.
WITH bounds AS (
    SELECT
        min((registered_at AT TIME ZONE 'Europe/Moscow')::date) lo,
        max((registered_at AT TIME ZONE 'Europe/Moscow')::date) hi
    FROM lab1.registrations
),
days AS (
    SELECT
        generate_series(lo::timestamp, hi::timestamp, interval '1 day')::date AS day
    FROM bounds
),
daily AS (
    SELECT
        (registered_at AT TIME ZONE 'Europe/Moscow')::date AS day,
        count(*) AS registrations,
    count(*) FILTER (WHERE status = 'cancelled') AS cancelled
FROM lab1.registrations
GROUP BY
    1
),
filled AS (
    SELECT
        day,
        coalesce(registrations, 0) AS registrations,
        coalesce(cancelled, 0) AS cancelled
    FROM days
        LEFT JOIN daily USING (day))
SELECT
    *,
    sum(registrations) OVER (ORDER BY day) AS cumulative,
        registrations - lag(registrations) OVER (ORDER BY day) AS change_from_previous_day
        FROM filled
        ORDER BY
            day;
