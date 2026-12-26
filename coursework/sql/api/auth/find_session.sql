SELECT
    u.user_id,
    u.name,
    u.email,
    s.csrf_token
FROM lab1.sessions s
    JOIN lab1.users u USING (user_id)
WHERE s.token_hash = %s
    AND s.expires_at > CURRENT_TIMESTAMP;
