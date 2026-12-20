SET search_path TO lab1, public;
SET TIME ZONE 'Europe/Moscow';
-- Вопрос: сколько подтверждённых участников и ожидаемых взносов у конференций,
-- насколько заполнена программа и какие конференции требуют внимания?
WITH registration_metrics AS (
    SELECT conference_id, count(*) AS registrations,
           count(*) FILTER (WHERE status = 'confirmed') AS confirmed,
           count(*) FILTER (WHERE status = 'registered') AS pending,
           count(*) FILTER (WHERE status = 'cancelled') AS cancelled
    FROM registrations GROUP BY conference_id
), section_metrics AS (
    SELECT s.conference_id, s.section_no, count(t.talk_id) AS talks,
           coalesce(sum(t.duration_minutes), 0) AS talk_minutes,
           extract(epoch FROM (s.ends_at - s.starts_at)) / 60 AS available_minutes
    FROM sections s LEFT JOIN talks t USING (conference_id, section_no)
    GROUP BY s.conference_id, s.section_no
), program_metrics AS (
    SELECT conference_id, count(*) AS sections, sum(talks) AS talks,
           count(*) FILTER (WHERE talks = 0) AS empty_sections,q
           count(*) FILTER (WHERE talk_minutes > available_minutes) AS overloaded_sections,
           sum(talk_minutes) AS talk_minutes, sum(available_minutes) AS available_minutes
    FROM section_metrics GROUP BY conference_id
), speaker_issues AS (
    SELECT t.conference_id, count(DISTINCT t.speaker_id) AS unconfirmed_speakers
    FROM talks t
    WHERE NOT EXISTS (
        SELECT 1 FROM registrations r
        WHERE r.conference_id = t.conference_id AND r.participant_id = t.speaker_id
          AND r.status = 'confirmed'
    )
    GROUP BY t.conference_id
)
SELECT c.title, c.starts_on,
       coalesce(r.registrations, 0) AS registrations,
       coalesce(r.confirmed, 0) AS confirmed,
       coalesce(r.pending, 0) AS pending,
       coalesce(r.cancelled, 0) AS cancelled,
       round(100.0 * r.cancelled / nullif(r.registrations, 0), 2) AS cancellation_pct,
       c.registration_fee * coalesce(r.confirmed, 0) AS expected_fees,
       coalesce(p.sections, 0) AS sections, coalesce(p.talks, 0) AS talks,
       coalesce(p.empty_sections, 0) AS empty_sections,
       coalesce(p.overloaded_sections, 0) AS overloaded_sections,
       round(100.0 * p.talk_minutes / nullif(p.available_minutes, 0), 2) AS program_fill_pct,
       coalesce(i.unconfirmed_speakers, 0) AS unconfirmed_speakers,
       (coalesce(r.confirmed, 0) = 0 OR coalesce(p.sections, 0) = 0
        OR coalesce(p.empty_sections, 0) > 0 OR coalesce(p.overloaded_sections, 0) > 0
        OR coalesce(i.unconfirmed_speakers, 0) > 0) AS needs_attention
FROM conferences c
LEFT JOIN registration_metrics r USING (conference_id)
LEFT JOIN program_metrics p USING (conference_id)
LEFT JOIN speaker_issues i USING (conference_id)
ORDER BY needs_attention DESC, c.starts_on, c.conference_id;
