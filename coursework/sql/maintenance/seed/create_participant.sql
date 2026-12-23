INSERT INTO participants(full_name, email,
                         organization)
VALUES (%s,%s,%s) RETURNING participant_id;
