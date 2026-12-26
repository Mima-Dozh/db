UPDATE registrations
SET
    registered_at = '2027-04-01 09:00+03'::timestamptz + (%s %% 30) * interval '1 day'
WHERE conference_id = %s
    AND participant_id = %s;
