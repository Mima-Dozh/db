CREATE INDEX registrations_pending_date ON registrations(registered_at,
                                             conference_id)
WHERE status='registered';
