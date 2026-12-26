-- Создание программы и проверка длительности секций и докладов.

-- function: 002_business.check_program
CREATE FUNCTION check_program ()
    RETURNS TRIGGER
    LANGUAGE plpgsql
    SET search_path = pg_catalog, lab1
    AS $$
DECLARE
    used_minutes bigint;
    available_minutes numeric;
BEGIN
    -- Изменение ключей через API запрещено. Прямой перенос доклада также запрещён:
    -- для переноса следует удалить старый доклад и создать новый в одной транзакции.
    IF TG_OP = 'UPDATE' AND (OLD.conference_id,
        OLD.section_no) IS DISTINCT FROM (NEW.conference_id,
    NEW.section_no) THEN
        RAISE EXCEPTION 'Перенос между секциями выполняется удалением и созданием'
            USING ERRCODE = '23514';
    END IF;
    SELECT
        extract(epoch FROM (ends_at - starts_at)) / 60 INTO available_minutes
    FROM sections
    WHERE conference_id = NEW.conference_id
        AND section_no = NEW.section_no
    FOR UPDATE;
    SELECT
        coalesce(sum(duration_minutes), 0) INTO used_minutes
    FROM talks
    WHERE conference_id = NEW.conference_id
        AND section_no = NEW.section_no
        AND talk_id <> NEW.talk_id;
    IF used_minutes + NEW.duration_minutes > available_minutes THEN
        RAISE EXCEPTION 'Доклады превышают длительность секции'
            USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END
$$;
-- end-function

-- function: 002_business.check_section_duration
CREATE FUNCTION check_section_duration ()
    RETURNS TRIGGER
    LANGUAGE plpgsql
    SET search_path = pg_catalog, lab1
    AS $$
BEGIN
    IF (
        SELECT
            coalesce(sum(duration_minutes), 0)
        FROM talks
        WHERE conference_id = OLD.conference_id AND section_no = OLD.section_no) > extract(epoch FROM (NEW.ends_at - NEW.starts_at)) / 60 THEN
        RAISE EXCEPTION 'Нельзя сократить секцию: программа не помещается'
            USING ERRCODE = '23514';
    END IF;
    RETURN NEW;
END
$$;
-- end-function

-- function: 007_application_operations.create_program
CREATE FUNCTION lab1.create_program (p_section jsonb, p_talks jsonb)
    RETURNS jsonb
    LANGUAGE plpgsql
    SECURITY INVOKER
    SET search_path = pg_catalog, lab1, pg_temp
    AS $$
DECLARE
    new_section lab1.sections;
    talk_data lab1.talks;
    new_talk lab1.talks;
    created_talks jsonb := '[]'::jsonb;
BEGIN
    INSERT INTO lab1.sections (conference_id, section_no, title, room_id, starts_at, ends_at)
    SELECT
        conference_id,
        section_no,
        title,
        room_id,
        starts_at,
        ends_at
    FROM jsonb_populate_record(NULL::lab1.sections, p_section)
    RETURNING
        * INTO new_section;

    FOR talk_data IN
        SELECT
            *
        FROM jsonb_populate_recordset(NULL::lab1.talks, p_talks)
    LOOP
        IF talk_data.conference_id IS DISTINCT FROM new_section.conference_id OR talk_data.section_no IS DISTINCT FROM new_section.section_no THEN
            RAISE EXCEPTION 'Talk belongs to another section'
                USING ERRCODE = 'P1004';
        END IF;
        INSERT INTO lab1.talks (conference_id, section_no, speaker_id, title, duration_minutes)
            VALUES (talk_data.conference_id, talk_data.section_no, talk_data.speaker_id, talk_data.title, talk_data.duration_minutes)
        RETURNING
            * INTO new_talk;
        created_talks := created_talks || jsonb_build_array(to_jsonb (new_talk));
    END LOOP;
    RETURN jsonb_build_object('section', to_jsonb (new_section), 'talks', created_talks);
END;
$$;
-- end-function
