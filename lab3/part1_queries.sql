\pset pager off
SET TIME ZONE 'Europe/Moscow';
\echo '1.1. Рейтинг конференций по условному проценту доходимости'
WITH attendance AS (
    SELECT c.conference_id, c.title,
           count(r.participant_id) AS registration_count,
           count(r.participant_id) FILTER (
               WHERE r.status = 'confirmed'
           ) AS attended_count,
           100.0 * count(r.participant_id) FILTER (
               WHERE r.status = 'confirmed'
           ) / nullif(count(r.participant_id), 0) AS attendance_pct
    FROM lab1.conferences c
    LEFT JOIN lab1.registrations r USING (conference_id)
    GROUP BY c.conference_id, c.title
)
SELECT conference_id, title, registration_count, attended_count,
       round(attendance_pct, 2) AS attendance_pct,
       CASE WHEN registration_count > 0 THEN
           dense_rank() OVER (ORDER BY attendance_pct DESC NULLS LAST)
       END AS place
FROM attendance
ORDER BY place NULLS LAST, conference_id;

\echo '1.2. Последовательность регистраций участника (включая отменённые)'
WITH events AS (
    SELECT r.participant_id, r.conference_id, r.registered_at,
           lag(r.conference_id) OVER w AS previous_conference_id,
           lag(r.registered_at) OVER w AS previous_registered_at
    FROM lab1.registrations r
    WINDOW w AS (PARTITION BY r.participant_id ORDER BY r.registered_at, r.conference_id)
)
SELECT e.participant_id, p.full_name, e.conference_id, e.registered_at,
       e.previous_conference_id, e.previous_registered_at,
       e.registered_at - e.previous_registered_at AS registration_interval
FROM events e
JOIN lab1.participants p USING (participant_id)
ORDER BY e.participant_id, e.registered_at, e.conference_id;

\echo '1.3. Доля доклада во времени программы секции, каждый доклад — отдельная строка'
WITH contributions AS (
    SELECT t.talk_id, t.conference_id, t.section_no, t.title AS talk_title,
           t.duration_minutes, p.full_name AS speaker_name,
           sum(t.duration_minutes) OVER w AS section_minutes,
           count(*) OVER w AS section_talk_count,
           100.0 * t.duration_minutes / nullif(sum(t.duration_minutes) OVER w, 0) AS share_pct
    FROM lab1.talks t
    JOIN lab1.participants p ON p.participant_id = t.speaker_id
    WINDOW w AS (PARTITION BY t.conference_id, t.section_no)
)
SELECT *, round(share_pct, 2) AS share_pct_rounded
FROM contributions
ORDER BY conference_id, section_no, talk_id;
