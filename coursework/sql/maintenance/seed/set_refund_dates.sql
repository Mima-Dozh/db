UPDATE refunds r
SET
    refunded_at = '2027-05-05 10:00+03'
FROM payments p
WHERE r.payment_id = p.payment_id
    AND p.conference_id = %s;
