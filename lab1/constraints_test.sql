BEGIN;
SET LOCAL search_path TO lab1, public;

DO $$
DECLARE
    test record;
    actual_state text;
    actual_constraint text;
    actual_column text;
    passed integer := 0;
BEGIN
    IF (SELECT count(*) FROM conferences) <> 3
       OR (SELECT count(*) FROM registrations) <> 12
       OR (SELECT count(*) FROM talks) <> 8 THEN
        RAISE EXCEPTION 'Нужен исходный тестовый набор из data.sql';
    END IF;

    INSERT INTO sections (conference_id, section_no, title, room_id, starts_at, ends_at)
    VALUES (1, 3, 'Временная секция для проверки составного FK', 1,
            '2026-10-15 13:00:00+03', '2026-10-15 14:00:00+03');

    FOR test IN
        SELECT * FROM (VALUES
            ('01. PRIMARY KEY: идентификатор конференции',
             $sql$INSERT INTO conferences (conference_id, title, starts_on, ends_on)
                  VALUES (1, 'Дубликат', '2026-10-15', '2026-10-16')$sql$,
             '23505', 'conferences_pkey', NULL),

            ('02. UNIQUE: email участника',
             $sql$INSERT INTO participants (full_name, email)
                  VALUES ('Другой участник', 'anna@example.org')$sql$,
             '23505', 'uq_participants_email', NULL),
            
            ('03. Составной UNIQUE: адрес и аудитория',
             $sql$INSERT INTO rooms (venue_address, room_name, capacity)
                  VALUES ('ул 1', '1', 50)$sql$,
             '23505', 'uq_rooms_location', NULL),
            
            ('04. Составной PK: повторная регистрация',
             $sql$INSERT INTO registrations (conference_id, participant_id)
                  VALUES (1, 1)$sql$,
             '23505', 'pk_registrations', NULL),
            
            ('05. CHECK: конец конференции раньше начала',
             $sql$UPDATE conferences SET ends_on = '2026-10-14' WHERE conference_id = 1$sql$,
             '23514', 'ck_conferences_dates', NULL),
            
            ('06. CHECK: отрицательная стоимость',
             $sql$UPDATE conferences SET registration_fee = -1 WHERE conference_id = 1$sql$,
             '23514', 'ck_conferences_fee', NULL),
            
            ('07. CHECK: нулевая вместимость',
             $sql$UPDATE rooms SET capacity = 0 WHERE room_id = 1$sql$,
             '23514', 'ck_rooms_capacity', NULL),
            
            ('08. CHECK: длительность доклада',
             $sql$UPDATE talks SET duration_minutes = 181 WHERE talk_id = 1$sql$,
             '23514', 'ck_talks_duration', NULL),
            
            ('09. CHECK: неизвестный статус',
             $sql$UPDATE registrations SET status = 'unknown'
                  WHERE conference_id = 1 AND participant_id = 1$sql$,
             '23514', 'ck_registrations_status', NULL),
            
            ('10. NOT NULL: имя участника',
             $sql$INSERT INTO participants (full_name, email)
                  VALUES (NULL, 'null-name@example.org')$sql$,
             '23502', NULL, 'full_name'),
            
            ('11. FK: несуществующий участник',
             $sql$INSERT INTO registrations (conference_id, participant_id)
                  VALUES (1, -1)$sql$,
             '23503', 'fk_registrations_participant', NULL),
            
            ('12. Составной FK: секция другой конференции',
             $sql$UPDATE talks SET conference_id = 2, section_no = 3 WHERE talk_id = 1$sql$,
             '23503', 'fk_talks_section', NULL),
            
            ('13. CHECK: пустое название доклада',
             $sql$UPDATE talks SET title = '' WHERE talk_id = 1$sql$,
             '23514', 'ck_talks_title', NULL),
            
            ('14. CHECK: ненормализованный email',
             $sql$UPDATE participants SET email = 'ANNA@example.org' WHERE participant_id = 1$sql$,
             '23514', 'ck_participants_email', NULL),
            
            ('15. RESTRICT: аудитория используется секцией',
             $sql$DELETE FROM rooms WHERE room_id = 1$sql$,
             '23503', 'fk_sections_room', NULL),
            
            ('16. RESTRICT: участник является докладчиком',
             $sql$DELETE FROM participants WHERE participant_id = 8$sql$,
             '23503', 'fk_talks_speaker', NULL),

            ('17. FK: несуществующая конференция',
             $sql$INSERT INTO registrations (conference_id, participant_id) VALUES (-1, 1)$sql$,
             '23503', 'fk_registrations_conference', NULL),
            
            ('18. FK: несуществующая аудитория',
             $sql$UPDATE sections SET room_id = -1 WHERE conference_id = 1 AND section_no = 1$sql$,
             '23503', 'fk_sections_room', NULL),
            
            ('19. FK: несуществующий докладчик',
             $sql$UPDATE talks SET speaker_id = -1 WHERE talk_id = 1$sql$,
             '23503', 'fk_talks_speaker', NULL),
            
            ('20. CHECK: секция заканчивается раньше начала',
             $sql$UPDATE sections SET ends_at = starts_at - INTERVAL '1 minute' WHERE conference_id = 1 AND section_no = 1$sql$,
             '23514', 'ck_sections_time', NULL),
            
            ('21. CHECK: нулевая длительность секции',
             $sql$UPDATE sections SET ends_at = starts_at WHERE conference_id = 1 AND section_no = 1$sql$,
             '23514', 'ck_sections_time', NULL),
            
            ('22. NOT NULL: начало секции',
             $sql$UPDATE sections SET starts_at = NULL WHERE conference_id = 1 AND section_no = 1$sql$,
             '23502', NULL, 'starts_at'),
            
            ('23. NOT NULL: окончание секции',
             $sql$UPDATE sections SET ends_at = NULL WHERE conference_id = 1 AND section_no = 1$sql$,
             '23502', NULL, 'ends_at')
        ) AS cases(label, statement, expected_state, expected_constraint, expected_column)
    LOOP
        BEGIN
            EXECUTE test.statement;
            RAISE EXCEPTION 'FAIL: % — некорректная операция принята', test.label;
        EXCEPTION WHEN integrity_constraint_violation THEN
            GET STACKED DIAGNOSTICS
                actual_state = RETURNED_SQLSTATE,
                actual_constraint = CONSTRAINT_NAME,
                actual_column = COLUMN_NAME;
            IF actual_state IS DISTINCT FROM test.expected_state
               OR (test.expected_constraint IS NOT NULL
                   AND actual_constraint IS DISTINCT FROM test.expected_constraint)
               OR (test.expected_column IS NOT NULL
                   AND actual_column IS DISTINCT FROM test.expected_column) THEN
                RAISE EXCEPTION 'FAIL: %, получены SQLSTATE %, constraint %, column %',
                    test.label, actual_state, actual_constraint, actual_column;
            END IF;
            passed := passed + 1;
            RAISE NOTICE 'PASS: % (SQLSTATE %)', test.label, actual_state;
        END;
    END LOOP;
    DELETE FROM sections WHERE conference_id = 1 AND section_no = 3;
    RAISE NOTICE 'Отрицательных тестов пройдено: %', passed;
END;
$$;

UPDATE conferences SET registration_fee = 0, ends_on = starts_on WHERE conference_id = 1;
UPDATE talks SET duration_minutes = 5 WHERE talk_id = 1;
UPDATE talks SET duration_minutes = 180 WHERE talk_id = 2;
INSERT INTO registrations (conference_id, participant_id) VALUES (3, 8);

DELETE FROM conferences WHERE conference_id = 1;
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM registrations WHERE conference_id = 1)
       OR EXISTS (SELECT 1 FROM sections WHERE conference_id = 1)
       OR EXISTS (SELECT 1 FROM talks WHERE conference_id = 1) THEN
        RAISE EXCEPTION 'FAIL: зависимые строки не удалены каскадно';
    END IF;
    IF (SELECT count(*) FROM conferences) <> 2
       OR (SELECT count(*) FROM registrations WHERE conference_id <> 1) <> 8
       OR (SELECT count(*) FROM sections) <> 4
       OR (SELECT count(*) FROM talks) <> 5
       OR (SELECT count(*) FROM participants) <> 8
       OR (SELECT count(*) FROM rooms) <> 4 THEN
        RAISE EXCEPTION 'FAIL: удалены посторонние строки';
    END IF;
    RAISE NOTICE 'PASS: граничные значения, регистрация приглашённого докладчика и CASCADE';
END;
$$;

ROLLBACK;
