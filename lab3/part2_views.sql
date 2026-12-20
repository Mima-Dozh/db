BEGIN;
CREATE SCHEMA IF NOT EXISTS lab3;

CREATE OR REPLACE VIEW lab3.registration_sequence AS
WITH events AS (
    SELECT r.*,
           lag(registered_at) OVER w AS previous_registered_at,
           lag(conference_id) OVER w AS previous_conference_id
    FROM lab1.registrations r
    WINDOW w AS (PARTITION BY participant_id ORDER BY registered_at, conference_id)
)
SELECT e.*, p.full_name, c.title AS conference_title,
       registered_at - previous_registered_at AS registration_interval
FROM events e
JOIN lab1.participants p USING (participant_id)
JOIN lab1.conferences c USING (conference_id);

CREATE OR REPLACE VIEW lab3.talk_contributions AS
SELECT t.talk_id, t.conference_id, t.section_no, t.title AS talk_title,
       t.duration_minutes, p.full_name AS speaker_name,
       sum(t.duration_minutes) OVER w AS section_minutes,
       count(*) OVER w AS section_talk_count,
       100.0 * t.duration_minutes / nullif(sum(t.duration_minutes) OVER w, 0) AS share_pct
FROM lab1.talks t
JOIN lab1.participants p ON p.participant_id = t.speaker_id
WINDOW w AS (PARTITION BY t.conference_id, t.section_no);

CREATE OR REPLACE VIEW lab3.registration_details AS
SELECT r.conference_id, r.participant_id, c.title AS conference_title,
       c.starts_on, c.ends_on, p.full_name, p.email, p.organization,
       r.registered_at, r.status, c.registration_fee,
       CASE WHEN r.status = 'confirmed' THEN c.registration_fee ELSE 0 END AS expected_fee
FROM lab1.registrations r
JOIN lab1.conferences c USING (conference_id)
JOIN lab1.participants p USING (participant_id);

CREATE OR REPLACE VIEW lab3.active_registrations AS
SELECT conference_id, participant_id, registered_at, status
FROM lab1.registrations
WHERE status IN ('registered', 'confirmed')
WITH CHECK OPTION;

COMMIT;
