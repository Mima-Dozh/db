SELECT * FROM lab1.update_conference(
    %(key_conference_id)s,
    %(title)s, %(starts_on)s, %(ends_on)s, %(start_time)s, %(end_time)s,
    %(registration_fee)s, %(organization_id)s, %(description)s, %(venue_address)s, %(capacity)s
);
