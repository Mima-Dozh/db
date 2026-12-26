INSERT INTO conferences (title, starts_on, ends_on, registration_fee)
    VALUES ('Курсовая: Технологии и исследования', '2027-05-20', '2027-05-21', 2000)
RETURNING
    conference_id;
