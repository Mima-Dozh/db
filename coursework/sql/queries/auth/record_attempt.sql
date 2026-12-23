INSERT INTO lab1.auth_rate_limits(key, attempts)
VALUES (%s, 1)
ON CONFLICT (key) DO UPDATE SET
    attempts = CASE
        WHEN auth_rate_limits.window_start < current_timestamp - interval '15 minutes'
            THEN 1
        ELSE auth_rate_limits.attempts + 1
    END,
    window_start = CASE
        WHEN auth_rate_limits.window_start < current_timestamp - interval '15 minutes'
            THEN current_timestamp
        ELSE auth_rate_limits.window_start
    END
RETURNING attempts;
