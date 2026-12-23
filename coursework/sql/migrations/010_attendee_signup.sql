ALTER TABLE lab1.registrations ADD COLUMN user_id bigint REFERENCES lab1.users;
ALTER TABLE lab1.registrations ADD CONSTRAINT uq_registration_user UNIQUE (conference_id, user_id);

-- Организатор видит данные записавшегося участника, но не может менять его профиль.
CREATE POLICY enrolled_participants ON lab1.participants FOR SELECT USING (
    EXISTS (
        SELECT 1 FROM lab1.registrations r
        JOIN lab1.conferences c USING (conference_id)
        WHERE r.participant_id = participants.participant_id
          AND c.owner_id = nullif(current_setting('app.user_id', true), '')::bigint
    )
);

-- Каталог раскрывает только сведения о мероприятии и статус текущего пользователя.
CREATE FUNCTION lab1.event_catalog(p_limit integer, p_offset integer)
RETURNS jsonb LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog, lab1, pg_temp AS $$
    WITH events AS MATERIALIZED (
        SELECT c.conference_id, c.title, c.description, c.venue_address,
               c.starts_on, c.ends_on, c.start_time, c.end_time, c.registration_fee,
               o.name AS organization_name, s.capacity, s.capacity - s.seats_used AS available_seats,
               r.status AS registration_status
        FROM lab1.conferences c
        JOIN lab1.conference_settings s USING (conference_id)
        LEFT JOIN lab1.organizations o USING (organization_id)
        LEFT JOIN lab1.registrations r ON r.conference_id = c.conference_id
            AND r.user_id = nullif(current_setting('app.user_id', true), '')::bigint
        WHERE c.owner_id IS NOT NULL AND c.starts_on >= CURRENT_DATE
          AND EXISTS (SELECT 1 FROM lab1.users WHERE user_id = nullif(current_setting('app.user_id', true), '')::bigint)
    ), page AS (
        SELECT * FROM events ORDER BY starts_on, start_time NULLS LAST, conference_id
        LIMIT greatest(1, least(p_limit, 100)) OFFSET greatest(0, p_offset)
    )
    SELECT jsonb_build_object(
        'items', coalesce((SELECT jsonb_agg(to_jsonb(page) ORDER BY starts_on, start_time NULLS LAST, conference_id) FROM page), '[]'::jsonb),
        'total', (SELECT count(*) FROM events)
    );
$$;

CREATE FUNCTION lab1.signup_for_conference(p_conference_id bigint)
RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog, lab1, pg_temp AS $$
DECLARE
    account lab1.users;
    event lab1.conferences;
    settings lab1.conference_settings;
    participant bigint;
    signup_status text;
BEGIN
    SELECT * INTO account FROM lab1.users
    WHERE user_id = nullif(current_setting('app.user_id', true), '')::bigint;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Authentication required' USING ERRCODE = '42501';
    END IF;
    -- Тот же порядок блокировок, что при подтверждении билета и отмене записи.
    SELECT * INTO settings FROM lab1.conference_settings
    WHERE conference_id = p_conference_id FOR UPDATE;
    SELECT * INTO event FROM lab1.conferences
    WHERE conference_id = p_conference_id AND owner_id IS NOT NULL;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Conference not found' USING ERRCODE = 'P1001';
    END IF;
    SELECT status INTO signup_status FROM lab1.registrations
    WHERE conference_id = p_conference_id AND user_id = account.user_id;
    IF NOT FOUND THEN
        IF event.starts_on < CURRENT_DATE THEN
            RAISE EXCEPTION 'Registration closed' USING ERRCODE = 'P1005';
        END IF;
        IF settings.seats_used >= settings.capacity THEN
            RAISE EXCEPTION 'No seats available' USING ERRCODE = 'P1006';
        END IF;
        INSERT INTO lab1.participants (full_name, email, owner_id)
        VALUES (account.name, account.email, account.user_id)
        ON CONFLICT (owner_id, email) DO UPDATE SET full_name = EXCLUDED.full_name
        RETURNING participant_id INTO participant;
        INSERT INTO lab1.registrations (conference_id, participant_id, fee_due, user_id)
        VALUES (p_conference_id, participant, event.registration_fee, account.user_id);
        signup_status := 'registered';
    END IF;
    RETURN jsonb_build_object('conference_id', p_conference_id, 'status', signup_status);
END;
$$;

REVOKE ALL ON FUNCTION lab1.event_catalog(integer, integer),
    lab1.signup_for_conference(bigint) FROM PUBLIC;
