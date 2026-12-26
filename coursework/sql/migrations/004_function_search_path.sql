-- pg_temp задан последним явно: временные таблицы вызывающего не могут
-- подменить отношения внутри SECURITY DEFINER и триггерных функций.
DO $$
DECLARE
    f record;
BEGIN
    FOR f IN
        SELECT
            p.oid::regprocedure AS signature
        FROM pg_proc p
            JOIN pg_namespace n ON n.oid = p.pronamespace
        WHERE n.nspname = 'lab1'
    LOOP
        EXECUTE format('ALTER FUNCTION %s SET search_path=pg_catalog,lab1,pg_temp', f.signature);
    END LOOP;
END
$$;
