DELETE FROM lab1.sessions
WHERE expires_at <= CURRENT_TIMESTAMP;
