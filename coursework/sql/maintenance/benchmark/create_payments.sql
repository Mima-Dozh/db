CREATE TABLE payments (
    payment_id bigint PRIMARY KEY,
    conference_id bigint NOT NULL,
    participant_id bigint NOT NULL,
    amount numeric(10, 2) NOT NULL,
    paid_at timestamptz NOT NULL,
    UNIQUE (conference_id, participant_id),
    FOREIGN KEY (conference_id, participant_id) REFERENCES registrations
);
