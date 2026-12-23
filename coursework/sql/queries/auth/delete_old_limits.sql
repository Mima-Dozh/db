DELETE
FROM lab1.auth_rate_limits
WHERE window_start < current_timestamp - interval '1 day';
