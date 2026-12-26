-- Создание и редактирование конференций, настройки вместимости.

-- function: 002_business.initialize_conference
CREATE FUNCTION initialize_conference ()
    RETURNS TRIGGER
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = pg_catalog, lab1
    AS $$
BEGIN
    INSERT INTO conference_settings (conference_id, capacity)
        VALUES (NEW.conference_id, 100);
    RETURN NEW;
END
$$;
-- end-function

-- function: 002_business.set_capacity
CREATE FUNCTION set_capacity (cid bigint, new_capacity integer)
    RETURNS void
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = pg_catalog, lab1
    AS $$
BEGIN
    UPDATE conference_settings
    SET
        capacity = new_capacity
    WHERE conference_id = cid;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Конференция не найдена'
            USING ERRCODE = 'P0002';
    END IF;
END
$$;
-- end-function

-- function: 007_application_operations.set_owned_capacity
CREATE FUNCTION lab1.set_owned_capacity(
    p_conference_id bigint,
    p_capacity integer
)
    RETURNS void
    LANGUAGE plpgsql
    SECURITY INVOKER
    SET search_path = pg_catalog, lab1, pg_temp
    AS $$
BEGIN
    PERFORM lab1.require_conference (p_conference_id);
    PERFORM lab1.set_capacity (p_conference_id, p_capacity);
END;
$$;
-- end-function

-- function: 009_conference_details.create_conference
CREATE FUNCTION lab1.create_conference(
    p_title text,
    p_starts_on date,
    p_ends_on date,
    p_start_time time,
    p_end_time time,
    p_registration_fee numeric,
    p_organization_id bigint,
    p_description text,
    p_venue_address text,
    p_capacity integer
)
    RETURNS SETOF lab1.conference_details
    LANGUAGE plpgsql
    SECURITY INVOKER
    SET search_path = pg_catalog, lab1, pg_temp
    AS $$
DECLARE
    new_id bigint;
BEGIN
    INSERT INTO lab1.conferences (title, starts_on, ends_on, start_time, end_time, registration_fee, organization_id, description, venue_address)
        VALUES (p_title, p_starts_on, p_ends_on, p_start_time, p_end_time, p_registration_fee, p_organization_id, p_description, p_venue_address)
    RETURNING
        conference_id INTO new_id;
    IF p_capacity IS NOT NULL THEN
        PERFORM lab1.set_capacity (new_id, p_capacity);
    END IF;
    RETURN QUERY
    SELECT
        *
    FROM lab1.conference_details
    WHERE conference_id = new_id;
END;
$$;
-- end-function

-- function: 009_conference_details.update_conference
CREATE FUNCTION lab1.update_conference(
    p_id bigint,
    p_title text,
    p_starts_on date,
    p_ends_on date,
    p_start_time time,
    p_end_time time,
    p_registration_fee numeric,
    p_organization_id bigint,
    p_description text,
    p_venue_address text,
    p_capacity integer
)
    RETURNS SETOF lab1.conference_details
    LANGUAGE plpgsql
    SECURITY INVOKER
    SET search_path = pg_catalog, lab1, pg_temp
    AS $$
BEGIN
    UPDATE lab1.conferences
    SET
        title = p_title,
        starts_on = p_starts_on,
        ends_on = p_ends_on,
        start_time = p_start_time,
        end_time = p_end_time,
        registration_fee = p_registration_fee,
        organization_id = p_organization_id,
        description = p_description,
        venue_address = p_venue_address
    WHERE conference_id = p_id;
    IF NOT FOUND THEN
        RETURN;
    END IF;
    IF p_capacity IS NOT NULL THEN
        PERFORM lab1.set_capacity (p_id, p_capacity);
    END IF;
    RETURN QUERY
    SELECT
        *
    FROM lab1.conference_details
    WHERE conference_id = p_id;
END;
$$;
-- end-function
