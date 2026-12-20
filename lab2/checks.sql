SET search_path TO lab1, public;
SET TIME ZONE 'Europe/Moscow';
DO $$
DECLARE total_rows bigint;
BEGIN
    SELECT (SELECT count(*) FROM conferences) + (SELECT count(*) FROM rooms)
         + (SELECT count(*) FROM participants) + (SELECT count(*) FROM registrations)
         + (SELECT count(*) FROM sections) + (SELECT count(*) FROM talks) INTO total_rows;
    ASSERT total_rows >= 100, 'Требуется минимум 100 содержательных записей';
    ASSERT (SELECT count(*) >= 30 FROM registrations), 'Требуется минимум 30 операций';
    ASSERT (SELECT count(DISTINCT status) >= 3 FROM registrations), 'Требуется три состояния';
    ASSERT (SELECT count(DISTINCT date_trunc('month', registered_at)) >= 3 FROM registrations), 'Требуется три месяца';
    ASSERT EXISTS (SELECT participant_id FROM registrations GROUP BY participant_id HAVING count(*) > 1), 'Нет повторных операций';
    ASSERT EXISTS (SELECT 1 FROM participants p WHERE NOT EXISTS (
        SELECT 1 FROM registrations r WHERE r.participant_id = p.participant_id)), 'Нет участников без регистраций';
    ASSERT EXISTS (SELECT 1 FROM participants WHERE organization IS NULL), 'Нет NULL';
    ASSERT EXISTS (SELECT 1 FROM conferences WHERE registration_fee = 0), 'Нет нулевого взноса';
    ASSERT EXISTS (SELECT 1 FROM talks WHERE duration_minutes = 5), 'Нет минимальной длительности';
    ASSERT EXISTS (SELECT 1 FROM sections s WHERE NOT EXISTS (
        SELECT 1 FROM talks t WHERE t.conference_id = s.conference_id AND t.section_no = s.section_no)), 'Нет пустых секций';
    -- Контрольные значения нового набора: три конференции по 30 регистраций.
    ASSERT (SELECT count(*) = 90 FROM registrations r JOIN conferences c USING (conference_id)
        WHERE c.title IN ('ЛР2: Инженерия данных', 'ЛР2: Открытая наука', 'ЛР2: Надёжные системы')), 'Ожидалось 90 регистраций';
    ASSERT (SELECT count(*) = 16 FROM registrations r JOIN conferences c USING (conference_id)
        WHERE c.title = 'ЛР2: Инженерия данных' AND r.status = 'confirmed'), 'Ожидалось 16 подтверждений';
    ASSERT (SELECT sum(c.registration_fee) = 48000 FROM registrations r JOIN conferences c USING (conference_id)
        WHERE c.title = 'ЛР2: Инженерия данных' AND r.status = 'confirmed'), 'Ожидалось 48000 ожидаемых взносов';
    ASSERT (SELECT sum(t.duration_minutes) = 210 FROM talks t JOIN conferences c USING (conference_id)
        WHERE c.title = 'ЛР2: Инженерия данных'), 'Ожидалось 210 минут программы';
    RAISE NOTICE 'PASS: объём, состояния, даты, пограничные случаи и контрольные суммы; всего строк: %', total_rows;
END $$;
SELECT 'conferences' AS table_name, count(*) AS rows FROM conferences
UNION ALL SELECT 'rooms', count(*) FROM rooms
UNION ALL SELECT 'participants', count(*) FROM participants
UNION ALL SELECT 'registrations', count(*) FROM registrations
UNION ALL SELECT 'sections', count(*) FROM sections
UNION ALL SELECT 'talks', count(*) FROM talks;
