SET search_path TO lab1, public;

SELECT c.conference_id, s.section_no, s.title AS section_title, s.starts_at, s.ends_at,
       r.venue_address, r.room_name, t.title AS talk_title,
       p.full_name AS speaker, t.duration_minutes
FROM conferences AS c
JOIN sections AS s USING (conference_id)
JOIN rooms AS r USING (room_id)
LEFT JOIN talks AS t USING (conference_id, section_no)
LEFT JOIN participants AS p ON p.participant_id = t.speaker_id
ORDER BY c.conference_id, s.section_no, t.talk_id;

SELECT c.conference_id, c.title,
       count(r.participant_id) FILTER (WHERE r.status <> 'cancelled') AS active_registrations
FROM conferences AS c
LEFT JOIN registrations AS r USING (conference_id)
GROUP BY c.conference_id
ORDER BY c.conference_id;

SELECT p.full_name, c.title, r.status, r.registered_at
FROM registrations AS r
JOIN conferences AS c USING (conference_id)
JOIN participants AS p USING (participant_id)
WHERE p.email = 'anna@example.org'
ORDER BY c.starts_on;

SELECT c.conference_id, s.section_no, s.title, count(t.talk_id) AS talk_count,
       coalesce(sum(t.duration_minutes), 0) AS total_minutes
FROM sections AS s
JOIN conferences AS c USING (conference_id)
LEFT JOIN talks AS t USING (conference_id, section_no)
GROUP BY c.conference_id, s.conference_id, s.section_no
ORDER BY c.conference_id, s.section_no;
