SELECT
    conference_id,
    count(*)
FROM registrations
WHERE status = 'registered'
    AND registered_at >= '2027-03-01'
    AND registered_at < '2027-03-06'
GROUP BY
    conference_id;
