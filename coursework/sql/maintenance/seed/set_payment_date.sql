UPDATE payments
SET
    paid_at = '2027-04-01 10:00+03'::timestamptz + (%s %% 30) * interval '1 day'
WHERE conference_id = %s
    AND participant_id = %s;
