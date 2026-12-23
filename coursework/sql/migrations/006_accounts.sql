SET LOCAL search_path TO lab1, public;

CREATE TABLE users (
    user_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name varchar(150) NOT NULL CHECK (btrim(name) <> ''),
    email varchar(254) NOT NULL UNIQUE CHECK (email = lower(email)),
    password_hash text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT current_timestamp
);
CREATE TABLE sessions (
    token_hash char(64) PRIMARY KEY,
    user_id bigint NOT NULL REFERENCES users ON DELETE CASCADE,
    csrf_token text NOT NULL,
    expires_at timestamptz NOT NULL,
    created_at timestamptz NOT NULL DEFAULT current_timestamp
);
CREATE INDEX sessions_expiry_idx ON sessions(expires_at);
CREATE INDEX sessions_user_idx ON sessions(user_id);
CREATE TABLE auth_rate_limits (
    key text PRIMARY KEY,
    attempts integer NOT NULL,
    window_start timestamptz NOT NULL DEFAULT current_timestamp
);

-- No automatic assignment of historical data to a newly registered account.
ALTER TABLE organizations ADD COLUMN owner_id bigint REFERENCES users
    DEFAULT nullif(current_setting('app.user_id', true), '')::bigint;
ALTER TABLE conferences ADD COLUMN owner_id bigint REFERENCES users
    DEFAULT nullif(current_setting('app.user_id', true), '')::bigint;
ALTER TABLE participants ADD COLUMN owner_id bigint REFERENCES users
    DEFAULT nullif(current_setting('app.user_id', true), '')::bigint;
ALTER TABLE rooms ADD COLUMN owner_id bigint REFERENCES users
    DEFAULT nullif(current_setting('app.user_id', true), '')::bigint;
CREATE INDEX organizations_owner_idx ON organizations(owner_id);
CREATE INDEX conferences_owner_idx ON conferences(owner_id);
CREATE INDEX participants_owner_idx ON participants(owner_id);
CREATE INDEX rooms_owner_idx ON rooms(owner_id);
ALTER TABLE participants DROP CONSTRAINT uq_participants_email;
ALTER TABLE participants ADD CONSTRAINT uq_participants_email UNIQUE NULLS NOT DISTINCT (owner_id, email);
ALTER TABLE rooms DROP CONSTRAINT uq_rooms_location;
ALTER TABLE rooms ADD CONSTRAINT uq_rooms_location UNIQUE NULLS NOT DISTINCT (owner_id, venue_address, room_name);

ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE conferences ENABLE ROW LEVEL SECURITY;
ALTER TABLE participants ENABLE ROW LEVEL SECURITY;
ALTER TABLE rooms ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_rows ON organizations USING (owner_id = nullif(current_setting('app.user_id', true), '')::bigint);
CREATE POLICY own_rows ON participants USING (owner_id = nullif(current_setting('app.user_id', true), '')::bigint);
CREATE POLICY own_rows ON rooms USING (owner_id = nullif(current_setting('app.user_id', true), '')::bigint);
CREATE POLICY own_rows ON conferences
    USING (owner_id = nullif(current_setting('app.user_id', true), '')::bigint)
    WITH CHECK (owner_id = nullif(current_setting('app.user_id', true), '')::bigint
        AND (organization_id IS NULL OR EXISTS (
            SELECT 1 FROM organizations o WHERE o.organization_id = conferences.organization_id)));

ALTER TABLE sections ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_rows ON sections USING (
    EXISTS (SELECT 1 FROM conferences c WHERE c.conference_id = sections.conference_id)
) WITH CHECK (
    EXISTS (SELECT 1 FROM conferences c WHERE c.conference_id = sections.conference_id)
    AND EXISTS (SELECT 1 FROM rooms r WHERE r.room_id = sections.room_id)
);
ALTER TABLE talks ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_rows ON talks USING (
    EXISTS (SELECT 1 FROM conferences c WHERE c.conference_id = talks.conference_id)
) WITH CHECK (
    EXISTS (SELECT 1 FROM conferences c WHERE c.conference_id = talks.conference_id)
    AND EXISTS (SELECT 1 FROM participants p WHERE p.participant_id = talks.speaker_id)
);
ALTER TABLE registrations ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_rows ON registrations USING (
    EXISTS (SELECT 1 FROM conferences c WHERE c.conference_id = registrations.conference_id)
);
ALTER TABLE conference_settings ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_rows ON conference_settings USING (
    EXISTS (SELECT 1 FROM conferences c WHERE c.conference_id = conference_settings.conference_id)
);
ALTER TABLE payments ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_rows ON payments USING (
    EXISTS (SELECT 1 FROM conferences c WHERE c.conference_id = payments.conference_id)
);
ALTER TABLE tickets ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_rows ON tickets USING (
    EXISTS (SELECT 1 FROM conferences c WHERE c.conference_id = tickets.conference_id)
);
ALTER TABLE refunds ENABLE ROW LEVEL SECURITY;
CREATE POLICY own_rows ON refunds USING (
    EXISTS (SELECT 1 FROM payments p WHERE p.payment_id = refunds.payment_id)
);
ALTER VIEW registration_details SET (security_invoker = true);
ALTER VIEW section_load SET (security_invoker = true);

-- Materialized views cannot use RLS; expose an explicitly filtered projection.
CREATE VIEW visible_daily_sales AS
SELECT d.* FROM daily_sales d JOIN conferences c USING(conference_id)
WHERE c.owner_id = nullif(current_setting('app.user_id', true), '')::bigint;
