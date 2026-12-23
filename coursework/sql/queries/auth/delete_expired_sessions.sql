DELETE
FROM lab1.sessions
WHERE expires_at <= current_timestamp;
