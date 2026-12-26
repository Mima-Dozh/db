SELECT
    *
FROM lab1.create_conference(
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
);
