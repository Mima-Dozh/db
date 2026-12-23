CREATE INDEX payments_date ON payments(paid_at) INCLUDE(amount,
                                                  conference_id);
