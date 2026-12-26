INSERT INTO lab1.users (name, email, password_hash)
    VALUES (%s, %s, %s)
RETURNING
    user_id, name, email;
