-- Обновление агрегированных данных для отчётов.

-- function: 002_business.refresh_sales
CREATE FUNCTION refresh_sales ()
    RETURNS void
    LANGUAGE plpgsql
    SECURITY DEFINER
    SET search_path = pg_catalog, lab1
    AS $$
BEGIN
    REFRESH MATERIALIZED VIEW daily_sales;
END
$$;
-- end-function
