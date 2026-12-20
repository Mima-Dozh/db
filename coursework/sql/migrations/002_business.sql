SET LOCAL search_path TO lab1, public;
CREATE EXTENSION IF NOT EXISTS btree_gist;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;

-- Снимок цены регистрации сохраняется при последующих изменениях тарифа.
ALTER TABLE registrations ADD COLUMN fee_due numeric(10,2);
UPDATE registrations r SET fee_due=c.registration_fee FROM conferences c
WHERE c.conference_id=r.conference_id;
ALTER TABLE registrations ALTER COLUMN fee_due SET NOT NULL;
ALTER TABLE registrations ADD CHECK (fee_due BETWEEN 0 AND 1000000);

CREATE TABLE conference_settings (
 conference_id bigint PRIMARY KEY REFERENCES conferences ON DELETE CASCADE,
 capacity integer NOT NULL CHECK(capacity>0),
 seats_used integer NOT NULL DEFAULT 0 CHECK(seats_used BETWEEN 0 AND capacity)
);
INSERT INTO conference_settings(conference_id, capacity) SELECT conference_id,5000 FROM conferences;
CREATE TABLE payments (
 payment_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 conference_id bigint NOT NULL,
 participant_id bigint NOT NULL,
 amount numeric(10,2) NOT NULL CHECK(amount>0),
 paid_at timestamptz NOT NULL DEFAULT current_timestamp,
 UNIQUE(conference_id,participant_id),
 FOREIGN KEY(conference_id,participant_id) REFERENCES registrations ON DELETE RESTRICT
);
CREATE TABLE refunds (
 refund_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 payment_id bigint NOT NULL UNIQUE REFERENCES payments ON DELETE RESTRICT,
 amount numeric(10,2) NOT NULL CHECK(amount>0),
 reason text NOT NULL CHECK(btrim(reason)<>''),
 refunded_at timestamptz NOT NULL DEFAULT current_timestamp
);
CREATE TABLE tickets (
 ticket_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 conference_id bigint NOT NULL,
 participant_id bigint NOT NULL,
 issued_at timestamptz NOT NULL DEFAULT current_timestamp,
 UNIQUE(conference_id,participant_id),
 FOREIGN KEY(conference_id,participant_id) REFERENCES registrations ON DELETE RESTRICT
);
CREATE TABLE audit_log (
 audit_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 entity text NOT NULL, operation text NOT NULL,
 changed_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 actor text NOT NULL DEFAULT session_user,
 old_data jsonb, new_data jsonb
);
CREATE FUNCTION audit_change() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,lab1 AS $$
BEGIN
 INSERT INTO audit_log(entity,operation,old_data,new_data)
 VALUES(TG_TABLE_NAME,TG_OP,CASE WHEN TG_OP<>'INSERT' THEN to_jsonb(OLD) END,
 CASE WHEN TG_OP<>'DELETE' THEN to_jsonb(NEW) END);
 RETURN NULL;
END $$;
CREATE TRIGGER registration_audit AFTER INSERT OR UPDATE OR DELETE ON registrations
FOR EACH ROW EXECUTE FUNCTION audit_change();
CREATE TRIGGER payment_audit AFTER INSERT OR UPDATE OR DELETE ON payments
FOR EACH ROW EXECUTE FUNCTION audit_change();
CREATE TRIGGER refund_audit AFTER INSERT OR UPDATE OR DELETE ON refunds
FOR EACH ROW EXECUTE FUNCTION audit_change();

CREATE FUNCTION initialize_conference() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,lab1 AS $$
BEGIN
 INSERT INTO conference_settings(conference_id,capacity) VALUES(NEW.conference_id,100);
 RETURN NEW;
END $$;
CREATE TRIGGER conference_defaults AFTER INSERT ON conferences
FOR EACH ROW EXECUTE FUNCTION initialize_conference();

-- EXCLUDE защищает пересечения даже при одновременных INSERT разных транзакций.
ALTER TABLE sections ADD CONSTRAINT room_time_no_overlap EXCLUDE USING gist
(room_id WITH =, tstzrange(starts_at,ends_at,'[)') WITH &&);

CREATE FUNCTION check_program() RETURNS trigger LANGUAGE plpgsql
SET search_path=pg_catalog,lab1 AS $$
DECLARE used_minutes bigint; available_minutes numeric;
BEGIN
 -- Изменение ключей через API запрещено. Прямой перенос доклада также запрещён:
 -- для переноса следует удалить старый доклад и создать новый в одной транзакции.
 IF TG_OP='UPDATE' AND (OLD.conference_id,OLD.section_no) IS DISTINCT FROM
 (NEW.conference_id,NEW.section_no) THEN
  RAISE EXCEPTION 'Перенос между секциями выполняется удалением и созданием' USING ERRCODE='23514';
 END IF;
 SELECT extract(epoch FROM (ends_at-starts_at))/60 INTO available_minutes
 FROM sections WHERE conference_id=NEW.conference_id AND section_no=NEW.section_no FOR UPDATE;
 SELECT coalesce(sum(duration_minutes),0) INTO used_minutes FROM talks
 WHERE conference_id=NEW.conference_id AND section_no=NEW.section_no
 AND talk_id<>NEW.talk_id;
 IF used_minutes+NEW.duration_minutes>available_minutes THEN
  RAISE EXCEPTION 'Доклады превышают длительность секции' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER program_capacity BEFORE INSERT OR UPDATE ON talks
FOR EACH ROW EXECUTE FUNCTION check_program();
CREATE FUNCTION check_section_duration() RETURNS trigger LANGUAGE plpgsql
SET search_path=pg_catalog,lab1 AS $$
BEGIN
 IF (SELECT coalesce(sum(duration_minutes),0) FROM talks
 WHERE conference_id=OLD.conference_id AND section_no=OLD.section_no)>
 extract(epoch FROM (NEW.ends_at-NEW.starts_at))/60 THEN
 RAISE EXCEPTION 'Нельзя сократить секцию: программа не помещается' USING ERRCODE='23514';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER section_duration BEFORE UPDATE ON sections
FOR EACH ROW EXECUTE FUNCTION check_section_duration();

CREATE FUNCTION ticket_capacity() RETURNS trigger LANGUAGE plpgsql
SET search_path=pg_catalog,lab1 AS $$
BEGIN
 IF TG_OP='INSERT' THEN
  UPDATE conference_settings SET seats_used=seats_used+1
  WHERE conference_id=NEW.conference_id AND seats_used<capacity;
  IF NOT FOUND THEN RAISE EXCEPTION 'Свободных мест нет' USING ERRCODE='23514'; END IF;
  IF NOT EXISTS(SELECT 1 FROM registrations WHERE conference_id=NEW.conference_id
    AND participant_id=NEW.participant_id AND status='confirmed') THEN
   RAISE EXCEPTION 'Билет требует подтверждения регистрации' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
 END IF;
 UPDATE conference_settings SET seats_used=seats_used-1 WHERE conference_id=OLD.conference_id;
 RETURN OLD;
END $$;
CREATE TRIGGER ticket_seat BEFORE INSERT OR DELETE ON tickets
FOR EACH ROW EXECUTE FUNCTION ticket_capacity();

CREATE FUNCTION register_participant(cid bigint,pid bigint) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,lab1 AS $$
BEGIN
 INSERT INTO registrations(conference_id,participant_id,fee_due)
 SELECT conference_id,pid,registration_fee FROM conferences WHERE conference_id=cid;
 IF NOT FOUND THEN RAISE EXCEPTION 'Конференция не найдена' USING ERRCODE='P0002'; END IF;
END $$;

CREATE FUNCTION confirm_registration(cid bigint,pid bigint,paid numeric) RETURNS bigint
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,lab1 AS $$
DECLARE r registrations%ROWTYPE; tid bigint;
BEGIN
 -- Единый порядок блокировок для подтверждения и отмены: конференция, регистрация.
 PERFORM 1 FROM conference_settings WHERE conference_id=cid FOR UPDATE;
 SELECT * INTO r FROM registrations WHERE conference_id=cid AND participant_id=pid FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Регистрация не найдена' USING ERRCODE='P0002'; END IF;
 IF r.status<>'registered' THEN RAISE EXCEPTION 'Подтверждать можно только ожидающую регистрацию' USING ERRCODE='23514'; END IF;
 IF paid IS NULL OR paid<>r.fee_due THEN RAISE EXCEPTION 'Сумма не совпадает с ценой регистрации' USING ERRCODE='23514'; END IF;
 IF paid>0 THEN INSERT INTO payments(conference_id,participant_id,amount) VALUES(cid,pid,paid); END IF;
 UPDATE registrations SET status='confirmed' WHERE conference_id=cid AND participant_id=pid;
 -- Ошибка мест откатывает и платёж, и статус, и аудит.
 INSERT INTO tickets(conference_id,participant_id) VALUES(cid,pid) RETURNING ticket_id INTO tid;
 RETURN tid;
END $$;
CREATE FUNCTION cancel_registration(cid bigint,pid bigint,why text) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,lab1 AS $$
DECLARE r registrations%ROWTYPE;
BEGIN
 IF why IS NULL OR btrim(why)='' THEN RAISE EXCEPTION 'Укажите причину отмены' USING ERRCODE='23514'; END IF;
 PERFORM 1 FROM conference_settings WHERE conference_id=cid FOR UPDATE;
 SELECT * INTO r FROM registrations WHERE conference_id=cid AND participant_id=pid FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Регистрация не найдена' USING ERRCODE='P0002'; END IF;
 IF r.status='cancelled' THEN RAISE EXCEPTION 'Регистрация уже отменена' USING ERRCODE='23514'; END IF;
 INSERT INTO refunds(payment_id,amount,reason)
 SELECT payment_id,amount,why FROM payments WHERE conference_id=cid AND participant_id=pid;
 DELETE FROM tickets WHERE conference_id=cid AND participant_id=pid;
 UPDATE registrations SET status='cancelled' WHERE conference_id=cid AND participant_id=pid;
END $$;
CREATE FUNCTION set_capacity(cid bigint,new_capacity integer) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,lab1 AS $$
BEGIN
 UPDATE conference_settings SET capacity=new_capacity WHERE conference_id=cid;
 IF NOT FOUND THEN RAISE EXCEPTION 'Конференция не найдена' USING ERRCODE='P0002'; END IF;
END $$;

CREATE VIEW registration_details AS
SELECT r.*,p.full_name,p.email,c.title,c.starts_on,t.ticket_id
FROM registrations r JOIN participants p USING(participant_id)
JOIN conferences c USING(conference_id)
LEFT JOIN tickets t USING(conference_id,participant_id);
CREATE VIEW section_load AS
SELECT s.conference_id,s.section_no,s.title,count(t.talk_id) AS talks,
coalesce(sum(t.duration_minutes),0) AS talk_minutes,
extract(epoch FROM(s.ends_at-s.starts_at))/60 AS available_minutes
FROM sections s LEFT JOIN talks t USING(conference_id,section_no)
GROUP BY s.conference_id,s.section_no;
CREATE MATERIALIZED VIEW daily_sales AS
SELECT (p.paid_at AT TIME ZONE 'Europe/Moscow')::date AS day,p.conference_id,
count(*) AS payments,sum(p.amount) AS gross,coalesce(sum(r.amount),0) AS refunded,
sum(p.amount)-coalesce(sum(r.amount),0) AS net
FROM payments p LEFT JOIN refunds r USING(payment_id)
GROUP BY 1,2;
CREATE UNIQUE INDEX daily_sales_key ON daily_sales(day,conference_id);
CREATE FUNCTION refresh_sales() RETURNS void LANGUAGE plpgsql SECURITY DEFINER
SET search_path=pg_catalog,lab1 AS $$
BEGIN REFRESH MATERIALIZED VIEW daily_sales; END $$;
