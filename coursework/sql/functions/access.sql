-- Проверки доступности конференции и регистрации текущему пользователю.

-- function: 007_application_operations.require_conference
CREATE FUNCTION lab1.require_conference (p_conference_id bigint)
    RETURNS void
    LANGUAGE plpgsql
    SECURITY INVOKER
    SET search_path = pg_catalog, lab1, pg_temp
    AS $$
BEGIN
    IF NOT EXISTS (
        SELECT
            1
        FROM lab1.conferences
        WHERE conference_id = p_conference_id) THEN
        RAISE EXCEPTION 'Conference not found'
            USING ERRCODE = 'P1001';
    END IF;
END;
$$;
-- end-function

-- function: 007_application_operations.require_registration
CREATE FUNCTION lab1.require_registration(
    p_conference_id bigint,
    p_participant_id bigint
)
    RETURNS void
    LANGUAGE plpgsql
    SECURITY INVOKER
    SET search_path = pg_catalog, lab1, pg_temp
    AS $$
BEGIN
    PERFORM lab1.require_conference (p_conference_id);
    IF NOT EXISTS (
        SELECT
            1
        FROM lab1.registrations
        WHERE conference_id = p_conference_id
            AND participant_id = p_participant_id) THEN
        RAISE EXCEPTION 'Registration not found'
            USING ERRCODE = 'P1002';
    END IF;
END;
$$;
-- end-function
