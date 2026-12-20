BEGIN;
CREATE SCHEMA IF NOT EXISTS lab3;
CREATE MATERIALIZED VIEW IF NOT EXISTS lab3.conference_summary AS
WITH section_metrics AS (
    SELECT s.conference_id, s.section_no,
           count(t.talk_id) AS talk_count,
           coalesce(sum(t.duration_minutes), 0) AS total_minutes,
           extract(epoch FROM (s.ends_at - s.starts_at)) / 60 AS available_minutes
    FROM lab1.sections s
    LEFT JOIN lab1.talks t USING (conference_id, section_no)
    GROUP BY s.conference_id, s.section_no, s.starts_at, s.ends_at
), program AS (
    SELECT conference_id,
           count(*) AS section_count,
           count(*) FILTER (WHERE talk_count = 0) AS empty_sections,
           sum(talk_count) AS talk_count,
           sum(total_minutes) AS talk_minutes,
           sum(available_minutes) AS available_minutes
    FROM section_metrics GROUP BY conference_id
), registrations AS (
    SELECT conference_id, count(*) AS registration_count,
           count(*) FILTER (WHERE status = 'confirmed') AS confirmed_count
    FROM lab1.registrations GROUP BY conference_id
)
SELECT c.conference_id, c.title, c.starts_on,
       coalesce(p.section_count, 0) AS section_count,
       coalesce(p.empty_sections, 0) AS empty_sections,
       coalesce(p.talk_count, 0) AS talk_count,
       coalesce(p.talk_minutes, 0) AS talk_minutes,
       coalesce(p.available_minutes, 0) AS available_minutes,
       100.0 * p.talk_minutes / nullif(p.available_minutes, 0) AS program_fill_pct,
       coalesce(r.registration_count, 0) AS registration_count,
       coalesce(r.confirmed_count, 0) AS confirmed_count,
       coalesce(r.confirmed_count, 0) * c.registration_fee AS expected_fees
FROM lab1.conferences c
LEFT JOIN program p USING (conference_id)
LEFT JOIN registrations r USING (conference_id);

COMMIT;
