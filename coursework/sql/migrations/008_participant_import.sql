-- Один вызов из API. Вложенный блок EXCEPTION создаёт точку сохранения
-- для каждой строки: конфликт не отменяет успешно добавленных участников.
CREATE FUNCTION lab1.import_participants(p_rows jsonb)
RETURNS jsonb LANGUAGE plpgsql SECURITY INVOKER
SET search_path = pg_catalog, lab1, pg_temp AS $$
DECLARE
    input_row jsonb;
    participant_data lab1.participants;
    new_id bigint;
    accepted jsonb := '[]'::jsonb;
    rejected jsonb := '[]'::jsonb;
BEGIN
    FOR input_row IN SELECT value FROM jsonb_array_elements(p_rows)
    LOOP
        IF input_row->>'error' = 'validation' THEN
            rejected := rejected || jsonb_build_array(
                jsonb_build_object('row', input_row->'row', 'error', 'validation')
            );
            CONTINUE;
        END IF;

        BEGIN
            participant_data := jsonb_populate_record(
                NULL::lab1.participants, input_row->'participant'
            );
            INSERT INTO lab1.participants (full_name, email, organization)
            VALUES (participant_data.full_name, participant_data.email, participant_data.organization)
            RETURNING participant_id INTO new_id;
            accepted := accepted || jsonb_build_array(
                jsonb_build_object('row', input_row->'row', 'participant_id', new_id)
            );
        EXCEPTION WHEN integrity_constraint_violation THEN
            rejected := rejected || jsonb_build_array(
                jsonb_build_object('row', input_row->'row', 'error', SQLSTATE)
            );
        END;
    END LOOP;
    RETURN jsonb_build_object('accepted', accepted, 'rejected', rejected);
END;
$$;

REVOKE ALL ON FUNCTION lab1.import_participants(jsonb) FROM PUBLIC;
