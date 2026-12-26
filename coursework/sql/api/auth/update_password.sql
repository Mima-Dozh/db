UPDATE lab1.users
SET
    password_hash = %s
WHERE user_id = %s;
