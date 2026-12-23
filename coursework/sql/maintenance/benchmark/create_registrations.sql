CREATE TABLE registrations (
    conference_id bigint NOT NULL REFERENCES conferences,
    participant_id bigint NOT NULL REFERENCES participants,
    registered_at timestamptz NOT NULL,
    status varchar(20) NOT NULL,
    fee_due numeric(10, 2) NOT NULL,
    PRIMARY KEY (conference_id, participant_id)
);
