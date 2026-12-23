-- Проверки видимости выполняются с правами вызывающего: политики RLS действуют.
CREATE FUNCTION lab1.require_conference(p_conference_id bigint)
RETURNS void LANGUAGE plpgsql SECURITY INVOKER
SET search_path = pg_catalog, lab1, pg_temp AS $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM lab1.conferences WHERE conference_id = p_conference_id) THEN
        RAISE EXCEPTION 'Conference not found' USING ERRCODE = 'P1001';
    END IF;
END;
$$;

CREATE FUNCTION lab1.require_registration(p_conference_id bigint, p_participant_id bigint)
RETURNS void LANGUAGE plpgsql SECURITY INVOKER
SET search_path = pg_catalog, lab1, pg_temp AS $$
BEGIN
    PERFORM lab1.require_conference(p_conference_id);
    IF NOT EXISTS (
        SELECT 1 FROM lab1.registrations
        WHERE conference_id = p_conference_id AND participant_id = p_participant_id
    ) THEN
        RAISE EXCEPTION 'Registration not found' USING ERRCODE = 'P1002';
    END IF;
END;
$$;

CREATE FUNCTION lab1.register_owned_participant(p_conference_id bigint, p_participant_id bigint)
RETURNS void LANGUAGE plpgsql SECURITY INVOKER
SET search_path = pg_catalog, lab1, pg_temp AS $$
BEGIN
    PERFORM lab1.require_conference(p_conference_id);
    IF NOT EXISTS (SELECT 1 FROM lab1.participants WHERE participant_id = p_participant_id) THEN
        RAISE EXCEPTION 'Participant not found' USING ERRCODE = 'P1003';
    END IF;
    PERFORM lab1.register_participant(p_conference_id, p_participant_id);
END;
$$;

CREATE FUNCTION lab1.confirm_owned_registration(p_conference_id bigint, p_participant_id bigint, p_amount numeric)
RETURNS bigint LANGUAGE plpgsql SECURITY INVOKER
SET search_path = pg_catalog, lab1, pg_temp AS $$
BEGIN
    PERFORM lab1.require_registration(p_conference_id, p_participant_id);
    RETURN lab1.confirm_registration(p_conference_id, p_participant_id, p_amount);
END;
$$;

CREATE FUNCTION lab1.cancel_owned_registration(p_conference_id bigint, p_participant_id bigint, p_reason text)
RETURNS void LANGUAGE plpgsql SECURITY INVOKER
SET search_path = pg_catalog, lab1, pg_temp AS $$
BEGIN
    PERFORM lab1.require_registration(p_conference_id, p_participant_id);
    PERFORM lab1.cancel_registration(p_conference_id, p_participant_id, p_reason);
END;
$$;

CREATE FUNCTION lab1.set_owned_capacity(p_conference_id bigint, p_capacity integer)
RETURNS void LANGUAGE plpgsql SECURITY INVOKER
SET search_path = pg_catalog, lab1, pg_temp AS $$
BEGIN
    PERFORM lab1.require_conference(p_conference_id);
    PERFORM lab1.set_capacity(p_conference_id, p_capacity);
END;
$$;

-- Секция и все доклады создаются атомарно. Любая ошибка откатывает всю операцию.
CREATE FUNCTION lab1.create_program(p_section jsonb, p_talks jsonb)
RETURNS jsonb LANGUAGE plpgsql SECURITY INVOKER
SET search_path = pg_catalog, lab1, pg_temp AS $$
DECLARE
    new_section lab1.sections;
    talk_data lab1.talks;
    new_talk lab1.talks;
    created_talks jsonb := '[]'::jsonb;
BEGIN
    INSERT INTO lab1.sections (conference_id, section_no, title, room_id, starts_at, ends_at)
    SELECT conference_id, section_no, title, room_id, starts_at, ends_at
    FROM jsonb_populate_record(NULL::lab1.sections, p_section)
    RETURNING * INTO new_section;

    FOR talk_data IN
        SELECT * FROM jsonb_populate_recordset(NULL::lab1.talks, p_talks)
    LOOP
        IF talk_data.conference_id IS DISTINCT FROM new_section.conference_id
           OR talk_data.section_no IS DISTINCT FROM new_section.section_no THEN
            RAISE EXCEPTION 'Talk belongs to another section' USING ERRCODE = 'P1004';
        END IF;
        INSERT INTO lab1.talks (conference_id, section_no, speaker_id, title, duration_minutes)
        VALUES (talk_data.conference_id, talk_data.section_no, talk_data.speaker_id,
                talk_data.title, talk_data.duration_minutes)
        RETURNING * INTO new_talk;
        created_talks := created_talks || jsonb_build_array(to_jsonb(new_talk));
    END LOOP;
    RETURN jsonb_build_object('section', to_jsonb(new_section), 'talks', created_talks);
END;
$$;

REVOKE ALL ON FUNCTION lab1.require_conference(bigint),
    lab1.require_registration(bigint, bigint),
    lab1.register_owned_participant(bigint, bigint),
    lab1.confirm_owned_registration(bigint, bigint, numeric),
    lab1.cancel_owned_registration(bigint, bigint, text),
    lab1.set_owned_capacity(bigint, integer),
    lab1.create_program(jsonb, jsonb) FROM PUBLIC;
