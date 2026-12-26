WITH LOCKED AS MATERIALIZED (
    SELECT
        conference_id
    FROM lab1.conferences
    WHERE conference_id = %(key_conference_id)s
    FOR UPDATE
)
SELECT
    updated.*
FROM LOCKED
    CROSS JOIN LATERAL lab1.update_conference(
    locked.conference_id,
    %(title)s,
    %(starts_on)s,
    %(ends_on)s,
    %(start_time)s,
    %(end_time)s,
    %(registration_fee)s,
    %(organization_id)s,
    %(description)s,
    %(venue_address)s,
    %(capacity)s
) AS updated;
