INSERT INTO lab1.organizations (name, contact_email)
    VALUES (%(name)s, %(contact_email)s)
RETURNING
    *;
