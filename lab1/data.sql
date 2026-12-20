BEGIN;
SET LOCAL search_path TO lab1, public;

INSERT INTO conferences
    (conference_id, title, starts_on, ends_on, registration_fee)
VALUES
    (1, 'Конференция 1', '2026-10-15', '2026-10-16', 1500.00),
    (2, 'Конференция 2', '2026-11-10', '2026-11-12', 2500.00),
    (3, 'Конференция 3', '2026-12-01', '2026-12-01', 0.00);

INSERT INTO rooms (room_id, venue_address, room_name, capacity) VALUES
    (1, 'ул 1', '1', 80),
    (2, 'ул 1', '2', 40),
    (3, 'ул 2', '1', 120),
    (4, 'ул 2', '3', 200);

INSERT INTO participants (participant_id, full_name, email) VALUES
    (1, 'Анна Смирнова', 'anna@example.org'),
    (2, 'Иван Петров', 'ivan@example.org'),
    (3, 'Мария Иванова', 'maria@example.org'),
    (4, 'Алексей Соколов', 'alexey@example.org'),
    (5, 'Елена Волкова', 'elena@example.org'),
    (6, 'Дмитрий Кузнецов', 'dmitry@example.org'),
    (7, 'Ольга Морозова', 'olga@example.org'),
    (8, 'Павел Орлов', 'pavel@example.org');

INSERT INTO registrations
    (conference_id, participant_id, registered_at, status)
VALUES
    (1, 1, '2026-09-01 10:00:00+03', 'confirmed'),
    (1, 2, '2026-09-02 11:00:00+03', 'confirmed'),
    (1, 3, '2026-09-03 12:00:00+03', 'registered'),
    (1, 4, '2026-09-04 13:00:00+03', 'cancelled'),
    (1, 5, '2026-09-05 14:00:00+03', 'confirmed'),
    (2, 1, '2026-09-10 10:00:00+03', 'confirmed'),
    (2, 3, '2026-09-11 11:00:00+03', 'confirmed'),
    (2, 6, '2026-09-12 12:00:00+03', 'registered'),
    (2, 7, '2026-09-13 13:00:00+03', 'confirmed'),
    (3, 2, '2026-09-20 10:00:00+03', 'confirmed'),
    (3, 5, '2026-09-21 11:00:00+03', 'registered'),
    (3, 6, '2026-09-22 12:00:00+03', 'confirmed');

INSERT INTO sections (conference_id, section_no, title, room_id, starts_at, ends_at) VALUES
    (1, 1, 'Тема 1', 1, '2026-10-15 10:00:00+03', '2026-10-15 12:00:00+03'),
    (1, 2, 'Тема 2', 2, '2026-10-16 10:00:00+03', '2026-10-16 12:00:00+03'),
    (2, 1, 'Тема 3', 3, '2026-11-10 10:00:00+03', '2026-11-10 12:00:00+03'),
    (2, 2, 'Тема 4', 4, '2026-11-11 10:00:00+03', '2026-11-11 12:00:00+03'),
    (3, 1, 'Тема 5', 1, '2026-12-01 10:00:00+03', '2026-12-01 12:00:00+03'),
    (3, 2, 'Тема 6', 2, '2026-12-01 13:00:00+03', '2026-12-01 15:00:00+03');

INSERT INTO talks
    (talk_id, conference_id, section_no, speaker_id, title, duration_minutes)
VALUES
    (1, 1, 1, 1, 'Речь 1', 30),
    (2, 1, 1, 2, 'Речь 2', 25),
    (3, 1, 2, 5, 'Речь 3', 40),
    (4, 2, 1, 3, 'Речь 4', 30),
    (5, 2, 1, 1, 'Речь 5', 20),
    (6, 2, 2, 7, 'Речь 6', 45),
    (7, 3, 1, 6, 'Речь 7', 15),
    (8, 3, 1, 8, 'Речь 8', 20);

SELECT setval(pg_get_serial_sequence('conferences', 'conference_id'), (SELECT max(conference_id) FROM conferences));
SELECT setval(pg_get_serial_sequence('rooms', 'room_id'), (SELECT max(room_id) FROM rooms));
SELECT setval(pg_get_serial_sequence('participants', 'participant_id'), (SELECT max(participant_id) FROM participants));
SELECT setval(pg_get_serial_sequence('talks', 'talk_id'), (SELECT max(talk_id) FROM talks));

COMMIT;
