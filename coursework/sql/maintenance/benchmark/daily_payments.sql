SELECT
    conference_id,
    sum(amount)
FROM payments
WHERE paid_at >= '2027-06-01'
    AND paid_at < '2027-06-02'
GROUP BY
    conference_id;
