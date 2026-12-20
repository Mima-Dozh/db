SET search_path TO lab1, public;
SET TIME ZONE 'Europe/Moscow';
\echo '2.1.1 Подробный список регистраций: участник, конференция, состояние и взнос'
SELECT c.title AS conference, p.full_name, p.email, p.organization,
       r.registered_at, r.status, c.registration_fee
FROM registrations r
JOIN participants p USING (participant_id)
JOIN conferences c USING (conference_id)
ORDER BY c.starts_on, p.email;

\echo '2.1.2 Секции без докладов: где и когда нужно дополнить программу'
SELECT c.title AS conference, s.section_no, s.title AS section,
       s.starts_at, room.room_name, room.venue_address, count(t.talk_id) AS talk_count
FROM sections s
JOIN conferences c USING (conference_id)
JOIN rooms room USING (room_id)
LEFT JOIN talks t USING (conference_id, section_no)
WHERE t.talk_id IS NULL
GROUP BY c.conference_id, s.conference_id, s.section_no, room.room_id
ORDER BY s.starts_at, s.section_no;

\echo '2.1.3 Подтверждённые докладчики платных конференций с докладом от 30 минут'
SELECT c.title AS conference, p.full_name, s.title AS section,
       t.title AS talk, t.duration_minutes
FROM talks t
JOIN sections s USING (conference_id, section_no)
JOIN conferences c USING (conference_id)
JOIN participants p ON p.participant_id = t.speaker_id
JOIN registrations r ON r.conference_id = t.conference_id AND r.participant_id = t.speaker_id
WHERE r.status = 'confirmed' AND c.registration_fee > 0 AND t.duration_minutes >= 30
ORDER BY c.starts_on, p.full_name, t.talk_id;

\echo '2.2.1 Регистрации по конференциям и состояниям, включая конференции без регистраций'
SELECT c.title, count(r.participant_id) AS registrations,
       count(*) FILTER (WHERE r.status = 'confirmed') AS confirmed,
       count(*) FILTER (WHERE r.status = 'registered') AS pending,
       count(*) FILTER (WHERE r.status = 'cancelled') AS cancelled
FROM conferences c LEFT JOIN registrations r USING (conference_id)
GROUP BY c.conference_id ORDER BY c.starts_on;

\echo '2.2.2 Секции с программой от 60 минут: сумма, средняя, минимальная и максимальная длительность'
SELECT c.title AS conference, s.title AS section, count(*) AS talks,
       sum(t.duration_minutes) AS total_minutes,
       round(avg(t.duration_minutes), 2) AS avg_minutes,
       min(t.duration_minutes) AS shortest_minutes, max(t.duration_minutes) AS longest_minutes
FROM talks t JOIN sections s USING (conference_id, section_no)
JOIN conferences c USING (conference_id)
GROUP BY c.conference_id, s.conference_id, s.section_no
HAVING sum(t.duration_minutes) >= 60
ORDER BY total_minutes DESC, c.conference_id, s.section_no;

\echo '2.2.3 Сравнение активности по месяцам регистрации'
SELECT date_trunc('month', r.registered_at)::date AS registration_month,
       count(*) AS registrations, count(DISTINCT r.participant_id) AS unique_participants,
       round(100.0 * count(*) FILTER (WHERE r.status = 'cancelled') / count(*), 2) AS cancellation_pct,
       coalesce(sum(c.registration_fee) FILTER (WHERE r.status = 'confirmed'), 0) AS confirmed_fee_total
FROM registrations r JOIN conferences c USING (conference_id)
GROUP BY date_trunc('month', r.registered_at)::date
ORDER BY registration_month;

\echo '3.1 Доклады длиннее среднего в своей секции своей конференции'
SELECT t.conference_id, t.section_no, t.title, t.duration_minutes
FROM talks t
WHERE t.duration_minutes > (
    SELECT avg(other.duration_minutes) FROM talks other
    WHERE other.conference_id = t.conference_id AND other.section_no = t.section_no
)
ORDER BY t.conference_id, t.section_no, t.talk_id;

\echo '3.2 EXISTS: участники с подтверждённой регистрацией на платную конференцию'
SELECT p.full_name, p.email FROM participants p
WHERE EXISTS (
    SELECT 1 FROM registrations r JOIN conferences c USING (conference_id)
    WHERE r.participant_id = p.participant_id AND r.status = 'confirmed' AND c.registration_fee > 0
)
ORDER BY p.email;

\echo '3.3 NOT EXISTS: докладчики без подтверждённой регистрации на конференцию своего выступления'
SELECT c.title AS conference, p.full_name, t.title AS talk
FROM talks t JOIN participants p ON p.participant_id = t.speaker_id
JOIN conferences c USING (conference_id)
WHERE NOT EXISTS (
    SELECT 1 FROM registrations r
    WHERE r.participant_id = t.speaker_id AND r.conference_id = t.conference_id AND r.status = 'confirmed'
)
ORDER BY c.starts_on, p.full_name, t.talk_id;

\echo '3.4 Коррелированный подзапрос: последняя активная регистрация каждого участника'
SELECT p.full_name, p.email, (
    SELECT max(r.registered_at) FROM registrations r
    WHERE r.participant_id = p.participant_id AND r.status != 'cancelled'
) AS last_active_registration
FROM participants p ORDER BY last_active_registration DESC NULLS LAST, p.email;
