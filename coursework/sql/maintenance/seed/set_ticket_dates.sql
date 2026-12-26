UPDATE tickets t
SET
    issued_at = p.paid_at
FROM payments p
WHERE t.conference_id = p.conference_id
    AND t.participant_id = p.participant_id
    AND t.conference_id = %s;
