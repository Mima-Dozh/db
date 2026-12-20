BEGIN;

ALTER TABLE lab1.registrations
    ADD COLUMN participation_format varchar(10) NOT NULL DEFAULT 'in_person';

ALTER TABLE lab1.registrations
    ADD CONSTRAINT ck_registrations_format
    CHECK (participation_format IN ('in_person', 'online'));

COMMIT;
