CREATE INDEX registrations_participant_history ON registrations(participant_id,
                                                    registered_at DESC);
