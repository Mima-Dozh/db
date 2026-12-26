INSERT INTO lab1.participants (full_name, email, organization)
    VALUES (%(full_name)s, %(email)s, %(organization)s)
RETURNING
    *;
