SET LOCAL search_path TO lab1, public;

CREATE EXTENSION IF NOT EXISTS btree_gist;

REVOKE CREATE ON SCHEMA public FROM PUBLIC;

-- Снимок цены регистрации сохраняется при последующих изменениях тарифа.
ALTER TABLE registrations
    ADD COLUMN fee_due numeric(10, 2);

UPDATE registrations r
SET
    fee_due = c.registration_fee
FROM conferences c
WHERE c.conference_id = r.conference_id;

ALTER TABLE registrations
    ALTER COLUMN fee_due SET NOT NULL;

ALTER TABLE registrations
    ADD CHECK (fee_due BETWEEN 0 AND 1000000);

CREATE TABLE conference_settings (
    conference_id bigint PRIMARY KEY REFERENCES conferences ON DELETE CASCADE,
    capacity integer NOT NULL CHECK (capacity > 0),
    seats_used integer NOT NULL DEFAULT 0 CHECK (seats_used BETWEEN 0 AND capacity)
);

INSERT INTO conference_settings (conference_id, capacity)
SELECT
    conference_id,
    5000
FROM conferences;

CREATE TABLE payments (
    payment_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conference_id bigint NOT NULL,
    participant_id bigint NOT NULL,
    amount numeric(10, 2) NOT NULL CHECK (amount > 0),
    paid_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (conference_id, participant_id),
    FOREIGN KEY (conference_id, participant_id) REFERENCES registrations ON DELETE RESTRICT
);

CREATE TABLE refunds (
    refund_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    payment_id bigint NOT NULL UNIQUE REFERENCES payments ON DELETE RESTRICT,
    amount numeric(10, 2) NOT NULL CHECK (amount > 0),
    reason text NOT NULL CHECK (btrim(reason) <> ''),
    refunded_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tickets (
    ticket_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    conference_id bigint NOT NULL,
    participant_id bigint NOT NULL,
    issued_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (conference_id, participant_id),
    FOREIGN KEY (conference_id, participant_id) REFERENCES registrations ON DELETE RESTRICT
);

CREATE TABLE audit_log (
    audit_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    entity text NOT NULL,
    operation text NOT NULL,
    changed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    actor text NOT NULL DEFAULT SESSION_USER,
    old_data jsonb,
    new_data jsonb
);

-- include-function: 002_business.audit_change
CREATE TRIGGER registration_audit
    AFTER INSERT OR UPDATE OR DELETE ON registrations
    FOR EACH ROW
    EXECUTE FUNCTION audit_change ();

CREATE TRIGGER payment_audit
    AFTER INSERT OR UPDATE OR DELETE ON payments
    FOR EACH ROW
    EXECUTE FUNCTION audit_change ();

CREATE TRIGGER refund_audit
    AFTER INSERT OR UPDATE OR DELETE ON refunds
    FOR EACH ROW
    EXECUTE FUNCTION audit_change ();

-- include-function: 002_business.initialize_conference
CREATE TRIGGER conference_defaults
    AFTER INSERT ON conferences
    FOR EACH ROW
    EXECUTE FUNCTION initialize_conference ();

-- EXCLUDE защищает пересечения даже при одновременных INSERT разных транзакций.
ALTER TABLE sections
    ADD CONSTRAINT room_time_no_overlap
    EXCLUDE USING gist (room_id WITH =, tstzrange(starts_at, ends_at, '[)') WITH &&);

-- include-function: 002_business.check_program
CREATE TRIGGER program_capacity
    BEFORE INSERT OR UPDATE ON talks
    FOR EACH ROW
    EXECUTE FUNCTION check_program ();

-- include-function: 002_business.check_section_duration
CREATE TRIGGER section_duration
    BEFORE UPDATE ON sections
    FOR EACH ROW
    EXECUTE FUNCTION check_section_duration ();

-- include-function: 002_business.ticket_capacity
CREATE TRIGGER ticket_seat
    BEFORE INSERT OR DELETE ON tickets
    FOR EACH ROW
    EXECUTE FUNCTION ticket_capacity ();

-- include-function: 002_business.register_participant
-- include-function: 002_business.confirm_registration
-- include-function: 002_business.cancel_registration
-- include-function: 002_business.set_capacity
CREATE VIEW registration_details AS
SELECT
    r.*,
    p.full_name,
    p.email,
    c.title,
    c.starts_on,
    t.ticket_id
FROM registrations r
    JOIN participants p USING (participant_id)
    JOIN conferences c USING (conference_id)
    LEFT JOIN tickets t USING (conference_id, participant_id);

CREATE VIEW section_load AS
SELECT
    s.conference_id,
    s.section_no,
    s.title,
    count(t.talk_id) AS talks,
    coalesce(sum(t.duration_minutes), 0) AS talk_minutes,
    extract(epoch FROM (s.ends_at - s.starts_at)) / 60 AS available_minutes
FROM sections s
    LEFT JOIN talks t USING (conference_id, section_no)
GROUP BY
    s.conference_id,
    s.section_no;

CREATE MATERIALIZED VIEW daily_sales AS
SELECT
    (p.paid_at AT TIME ZONE 'Europe/Moscow')::date AS day,
    p.conference_id,
    count(*) AS payments,
    sum(p.amount) AS gross,
    coalesce(sum(r.amount), 0) AS refunded,
    sum(p.amount) - coalesce(sum(r.amount), 0) AS net
FROM payments p
    LEFT JOIN refunds r USING (payment_id)
GROUP BY
    1,
    2;

CREATE UNIQUE INDEX daily_sales_key ON daily_sales (day, conference_id);

-- include-function: 002_business.refresh_sales
