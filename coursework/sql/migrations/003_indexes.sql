CREATE INDEX registrations_participant_history ON lab1.registrations(participant_id,registered_at DESC);
CREATE INDEX registrations_pending_date ON lab1.registrations(registered_at,conference_id) WHERE status='registered';
CREATE INDEX payments_date ON lab1.payments(paid_at) INCLUDE(amount,conference_id);
CREATE INDEX talks_speaker ON lab1.talks(speaker_id);
CREATE INDEX sections_room ON lab1.sections(room_id);
