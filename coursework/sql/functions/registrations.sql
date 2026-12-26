-- Регистрация участников, подтверждение оплаты, отмена и учёт билетов.

-- function: 002_business.ticket_capacity
CREATE FUNCTION ticket_capacity ()
    RETURNS TRIGGER
    LANGUAGE plpgsql
    SET search_path = pg_catalog, lab1
    AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE conference_settings
        SET
            seats_used = seats_used + 1
        WHERE conference_id = NEW.conference_id
            AND seats_used < capacity;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'Свободных мест нет'
                USING ERRCODE = '23514';
        END IF;
        IF NOT EXISTS (
            SELECT
                1
            FROM registrations
            WHERE conference_id = NEW.conference_id
                AND participant_id = NEW.participant_id
                AND status = 'confirmed') THEN
            RAISE EXCEPTION 'Билет требует подтверждения регистрации'
                USING ERRCODE = '23514';
        END IF;
        RETURN NEW;
    END IF;
    UPDATE conference_settings
    SET
        seats_used = seats_used - 1
    WHERE conference_id = OLD.conference_id;
    RETURN OLD;
END
$$;
-- end-function

-- function: 002_business.register_participant
CREATE FUNCTION register_participant (cid bigint, pid bigint)
    RETURNS void
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = pg_catalog, lab1
    AS $$
BEGIN
    INSERT INTO registrations (conference_id, participant_id, fee_due)
    SELECT
        conference_id,
        pid,
        registration_fee
    FROM conferences
    WHERE conference_id = cid;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Конференция не найдена'
            USING ERRCODE = 'P0002';
    END IF;
END
$$;
-- end-function

-- function: 002_business.confirm_registration
CREATE FUNCTION confirm_registration (cid bigint, pid bigint, paid numeric)
    RETURNS bigint
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = pg_catalog, lab1
    AS $$
DECLARE
    r registrations%ROWTYPE;
    tid bigint;
BEGIN
    -- Единый порядок блокировок для подтверждения и отмены: конференция, регистрация.
    PERFORM 1
    FROM conference_settings
    WHERE conference_id = cid
    FOR UPDATE;
    SELECT
        * INTO r
    FROM registrations
    WHERE conference_id = cid
        AND participant_id = pid
    FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Регистрация не найдена'
            USING ERRCODE = 'P0002';
    END IF;
    IF r.status <> 'registered' THEN
        RAISE EXCEPTION 'Подтверждать можно только ожидающую регистрацию'
            USING ERRCODE = '23514';
    END IF;
    IF paid IS NULL OR paid <> r.fee_due THEN
        RAISE EXCEPTION 'Сумма не совпадает с ценой регистрации'
            USING ERRCODE = '23514';
    END IF;
    IF paid > 0 THEN
        INSERT INTO payments (conference_id, participant_id, amount)
            VALUES (cid, pid, paid);
    END IF;
    UPDATE registrations
    SET
        status = 'confirmed'
    WHERE conference_id = cid
        AND participant_id = pid;
    -- Ошибка мест откатывает и платёж, и статус, и аудит.
    INSERT INTO tickets (conference_id, participant_id)
        VALUES (cid, pid)
    RETURNING
        ticket_id INTO tid;
    RETURN tid;
END
$$;
-- end-function

-- function: 002_business.cancel_registration
CREATE FUNCTION cancel_registration (cid bigint, pid bigint, why text)
    RETURNS void
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = pg_catalog, lab1
    AS $$
DECLARE
    r registrations%ROWTYPE;
BEGIN
    IF why IS NULL OR btrim(why) = '' THEN
        RAISE EXCEPTION 'Укажите причину отмены'
            USING ERRCODE = '23514';
    END IF;
    PERFORM 1
    FROM conference_settings
    WHERE conference_id = cid
    FOR UPDATE;
    SELECT
        * INTO r
    FROM registrations
    WHERE conference_id = cid
        AND participant_id = pid
    FOR UPDATE;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'Регистрация не найдена'
            USING ERRCODE = 'P0002';
    END IF;
    IF r.status = 'cancelled' THEN
        RAISE EXCEPTION 'Регистрация уже отменена'
            USING ERRCODE = '23514';
    END IF;
    INSERT INTO refunds (payment_id, amount, reason)
    SELECT
        payment_id,
        amount,
        why
    FROM payments
    WHERE conference_id = cid
        AND participant_id = pid;
    DELETE FROM tickets
    WHERE conference_id = cid
        AND participant_id = pid;
    UPDATE registrations
    SET
        status = 'cancelled'
    WHERE conference_id = cid
        AND participant_id = pid;
END
$$;
-- end-function

-- function: 007_application_operations.register_owned_participant
CREATE FUNCTION lab1.register_owned_participant(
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
        FROM lab1.participants
        WHERE participant_id = p_participant_id) THEN
        RAISE EXCEPTION 'Participant not found'
            USING ERRCODE = 'P1003';
    END IF;
    PERFORM lab1.register_participant (p_conference_id, p_participant_id);
END;
$$;
-- end-function

-- function: 007_application_operations.confirm_owned_registration
CREATE FUNCTION lab1.confirm_owned_registration(
    p_conference_id bigint,
    p_participant_id bigint,
    p_amount numeric
)
    RETURNS bigint
    LANGUAGE plpgsql
    SECURITY INVOKER
    SET search_path = pg_catalog, lab1, pg_temp
    AS $$
BEGIN
    PERFORM lab1.require_registration (p_conference_id, p_participant_id);
    RETURN lab1.confirm_registration (p_conference_id, p_participant_id, p_amount);
END;
$$;
-- end-function

-- function: 007_application_operations.cancel_owned_registration
CREATE FUNCTION lab1.cancel_owned_registration(
    p_conference_id bigint,
    p_participant_id bigint,
    p_reason text
)
    RETURNS void
    LANGUAGE plpgsql
    SECURITY INVOKER
    SET search_path = pg_catalog, lab1, pg_temp
    AS $$
BEGIN
    PERFORM lab1.require_registration (p_conference_id, p_participant_id);
    PERFORM lab1.cancel_registration (p_conference_id, p_participant_id, p_reason);
END;
$$;
-- end-function
