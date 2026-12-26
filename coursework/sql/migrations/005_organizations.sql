SET LOCAL search_path TO lab1, public;

CREATE TABLE organizations (
    organization_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name varchar(200) NOT NULL CHECK (btrim(name) <> ''),
    contact_email varchar(254),
    CONSTRAINT ck_organizations_email CHECK (
        contact_email IS NULL
        OR (
            contact_email = lower(contact_email)
            AND contact_email ~ '^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$'
        )
    )
);

-- Historical conferences have no known organizer: preserve them with NULL.
ALTER TABLE conferences
    ADD COLUMN organization_id bigint REFERENCES organizations (organization_id) ON DELETE RESTRICT;

CREATE INDEX conferences_organization_idx ON conferences (organization_id);
