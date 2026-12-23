-- У исторических конференций точное время неизвестно: сохраняем NULL.
ALTER TABLE lab1.conferences
    ADD COLUMN description text CHECK (description IS NULL OR (btrim(description) <> '' AND length(description) <= 10000)),
    ADD COLUMN venue_address varchar(250) CHECK (venue_address IS NULL OR btrim(venue_address) <> ''),
    ADD COLUMN start_time time without time zone,
    ADD COLUMN end_time time without time zone,
    ADD CONSTRAINT ck_conferences_time_range CHECK (
        (start_time IS NULL AND end_time IS NULL)
        OR (
            start_time IS NOT NULL AND end_time IS NOT NULL
            AND start_time < time '24:00'
            AND end_time < time '24:00'
            AND ends_on + end_time > starts_on + start_time
        )
    );

-- Вместимость хранится в существующих настройках и учитывает выданные билеты.
CREATE VIEW lab1.conference_details WITH (security_invoker = true) AS
SELECT c.*, s.capacity
FROM lab1.conferences c
JOIN lab1.conference_settings s USING (conference_id);

CREATE FUNCTION lab1.create_conference(
    p_title text, p_starts_on date, p_ends_on date,
    p_start_time time, p_end_time time, p_registration_fee numeric,
    p_organization_id bigint, p_description text, p_venue_address text, p_capacity integer
)
RETURNS SETOF lab1.conference_details
LANGUAGE plpgsql SECURITY INVOKER
SET search_path = pg_catalog, lab1, pg_temp AS $$
DECLARE
    new_id bigint;
BEGIN
    INSERT INTO lab1.conferences (
        title, starts_on, ends_on, start_time, end_time,
        registration_fee, organization_id, description, venue_address
    ) VALUES (
        p_title, p_starts_on, p_ends_on, p_start_time, p_end_time,
        p_registration_fee, p_organization_id, p_description, p_venue_address
    ) RETURNING conference_id INTO new_id;
    IF p_capacity IS NOT NULL THEN
        PERFORM lab1.set_capacity(new_id, p_capacity);
    END IF;
    RETURN QUERY SELECT * FROM lab1.conference_details WHERE conference_id = new_id;
END;
$$;

CREATE FUNCTION lab1.update_conference(
    p_id bigint, p_title text, p_starts_on date, p_ends_on date,
    p_start_time time, p_end_time time, p_registration_fee numeric,
    p_organization_id bigint, p_description text, p_venue_address text, p_capacity integer
)
RETURNS SETOF lab1.conference_details
LANGUAGE plpgsql SECURITY INVOKER
SET search_path = pg_catalog, lab1, pg_temp AS $$
BEGIN
    UPDATE lab1.conferences
    SET title = p_title, starts_on = p_starts_on, ends_on = p_ends_on,
        start_time = p_start_time, end_time = p_end_time,
        registration_fee = p_registration_fee, organization_id = p_organization_id,
        description = p_description, venue_address = p_venue_address
    WHERE conference_id = p_id;
    IF NOT FOUND THEN
        RETURN;
    END IF;
    IF p_capacity IS NOT NULL THEN
        PERFORM lab1.set_capacity(p_id, p_capacity);
    END IF;
    RETURN QUERY SELECT * FROM lab1.conference_details WHERE conference_id = p_id;
END;
$$;

REVOKE ALL ON FUNCTION lab1.create_conference(text,date,date,time,time,numeric,bigint,text,text,integer),
    lab1.update_conference(bigint,text,date,date,time,time,numeric,bigint,text,text,integer) FROM PUBLIC;
