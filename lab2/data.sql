-- 1.1. Расширяем исходную схему lab1, сохраняя все прежние записи.
BEGIN;
SET LOCAL search_path TO lab1, public;
SET LOCAL TIME ZONE 'Europe/Moscow';


ALTER TABLE participants ADD COLUMN organization varchar(200)
    CHECK (organization IS NULL OR btrim(organization) <> '');

INSERT INTO participants (full_name, email, organization)
SELECT 'Участник ' || n, 'lab2.participant.' || n || '@example.org',
       CASE WHEN n % 4 = 0 THEN NULL
            WHEN n % 2 = 0 THEN 'Университет' ELSE 'Исследовательский центр' END
FROM generate_series(1, 40) AS g(n);

INSERT INTO conferences (title, starts_on, ends_on, registration_fee) VALUES
    ('ЛР2: Инженерия данных', '2027-01-20', '2027-01-20', 3000),
    ('ЛР2: Открытая наука', '2027-02-20', '2027-02-20', 0),
    ('ЛР2: Надёжные системы', '2027-03-20', '2027-03-20', 4500),
    ('ЛР2: Будущая конференция', '2027-04-20', '2027-04-20', 2000);

INSERT INTO registrations (conference_id, participant_id, registered_at, status)
SELECT c.conference_id, p.participant_id,
       (c.starts_on - 10 + (g.n % 5))::timestamp AT TIME ZONE 'Europe/Moscow',
       CASE WHEN g.n % 5 = 0 THEN 'cancelled'
            WHEN g.n % 3 = 0 THEN 'registered' ELSE 'confirmed' END
FROM conferences c
CROSS JOIN generate_series(1, 30) AS g(n)
JOIN participants p ON p.email = 'lab2.participant.' || g.n || '@example.org'
WHERE c.title IN ('ЛР2: Инженерия данных', 'ЛР2: Открытая наука', 'ЛР2: Надёжные системы');

INSERT INTO sections (conference_id, section_no, title, room_id, starts_at, ends_at)
SELECT c.conference_id, g.n,
       CASE g.n WHEN 1 THEN 'Практика' WHEN 2 THEN 'Исследования' ELSE 'Открытая дискуссия' END,
       (SELECT min(room_id) FROM rooms),
       (c.starts_on + time '09:00' + (g.n - 1) * interval '3 hours') AT TIME ZONE 'Europe/Moscow',
       (c.starts_on + time '11:00' + (g.n - 1) * interval '3 hours') AT TIME ZONE 'Europe/Moscow'
FROM conferences c CROSS JOIN generate_series(1, 3) AS g(n)
WHERE c.title IN ('ЛР2: Инженерия данных', 'ЛР2: Открытая наука', 'ЛР2: Надёжные системы');


INSERT INTO talks (conference_id, section_no, speaker_id, title, duration_minutes)
SELECT s.conference_id, s.section_no, p.participant_id,
       'ЛР2: Доклад ' || s.section_no || '.' || g.n,
       CASE WHEN s.section_no = 1 THEN CASE g.n WHEN 1 THEN 5 WHEN 2 THEN 35 ELSE 80 END
            ELSE g.n * 15 END
FROM sections s JOIN conferences c USING (conference_id)
CROSS JOIN generate_series(1, 3) AS g(n)
JOIN participants p ON p.email = 'lab2.participant.' || (g.n + 5) || '@example.org'
WHERE c.title IN ('ЛР2: Инженерия данных', 'ЛР2: Открытая наука', 'ЛР2: Надёжные системы')
  AND s.section_no <= 2;
COMMIT;
