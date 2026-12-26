INSERT INTO lab1.sessions (token_hash, user_id, csrf_token, expires_at)
    VALUES (%s, %s, %s, CURRENT_TIMESTAMP + %s * interval '1 second');
