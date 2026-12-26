ALTER TABLE lab1.registrations
    ADD COLUMN user_id bigint REFERENCES lab1.users;

ALTER TABLE lab1.registrations
    ADD CONSTRAINT uq_registration_user UNIQUE (conference_id, user_id);

-- Организатор видит данные записавшегося участника, но не может менять его профиль.
CREATE POLICY enrolled_participants ON lab1.participants
    FOR SELECT
        USING (EXISTS (
            SELECT
                1
            FROM lab1.registrations r
                JOIN lab1.conferences c USING (conference_id)
            WHERE r.participant_id = participants.participant_id AND c.owner_id = nullif (current_setting('app.user_id', TRUE), '')::bigint));

-- Каталог раскрывает только сведения о мероприятии и статус текущего пользователя.
-- include-function: 010_attendee_signup.event_catalog
-- include-function: 010_attendee_signup.signup_for_conference
REVOKE ALL ON FUNCTION
    lab1.event_catalog (integer, integer),
    lab1.signup_for_conference (bigint)
FROM PUBLIC;
