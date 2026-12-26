SELECT
    user_id,
    name,
    email,
    password_hash
FROM lab1.users
WHERE email = %s;
