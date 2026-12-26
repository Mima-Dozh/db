-- Докладчики без подтверждения участия: организационный риск.
SELECT DISTINCT
    p.participant_id,
    p.full_name,
    c.conference_id,
    c.title
FROM lab1.talks t
    JOIN lab1.participants p ON p.participant_id = t.speaker_id
    JOIN lab1.conferences c USING (conference_id)
WHERE NOT EXISTS (
        SELECT
            1
        FROM lab1.registrations r
        WHERE r.conference_id = t.conference_id
            AND r.participant_id = t.speaker_id
            AND r.status = 'confirmed')
ORDER BY
    c.conference_id,
    p.participant_id;
