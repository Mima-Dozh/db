-- У исторических конференций точное время неизвестно: сохраняем NULL.
ALTER TABLE lab1.conferences
    ADD COLUMN description text CHECK (
        description IS NULL
        OR (btrim(description) <> '' AND length(description) <= 10000)
    ),
    ADD COLUMN venue_address varchar(250) CHECK (
        venue_address IS NULL OR btrim(venue_address) <> ''
    ),
    ADD COLUMN start_time time without time zone,
    ADD COLUMN end_time time without time zone,
    ADD CONSTRAINT ck_conferences_time_range CHECK (
        (start_time IS NULL AND end_time IS NULL)
        OR (
            start_time IS NOT NULL
            AND end_time IS NOT NULL
            AND start_time < time '24:00'
            AND end_time < time '24:00'
            AND ends_on + end_time > starts_on + start_time
        )
    );

-- Вместимость хранится в существующих настройках и учитывает выданные билеты.
CREATE VIEW lab1.conference_details WITH (security_invoker = TRUE) AS
SELECT
    c.*,
    s.capacity
FROM lab1.conferences c
JOIN lab1.conference_settings s USING (conference_id);

-- include-function: 009_conference_details.create_conference
-- include-function: 009_conference_details.update_conference
REVOKE ALL ON FUNCTION
    lab1.create_conference (text, date, date, time, time, numeric, bigint, text, text, integer),
    lab1.update_conference (bigint, text, date, date, time, time, numeric, bigint, text, text, integer)
FROM PUBLIC;
