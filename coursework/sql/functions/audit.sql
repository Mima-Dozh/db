-- Аудит изменений записей.

-- function: 002_business.audit_change
CREATE FUNCTION audit_change ()
    RETURNS TRIGGER
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = pg_catalog, lab1
    AS $$
BEGIN
    INSERT INTO audit_log (entity, operation, old_data, new_data)
        VALUES (TG_TABLE_NAME, TG_OP, CASE WHEN TG_OP <> 'INSERT' THEN
                to_jsonb (OLD)
            END, CASE WHEN TG_OP <> 'DELETE' THEN
                to_jsonb (NEW)
            END);
    RETURN NULL;
END
$$;
-- end-function
