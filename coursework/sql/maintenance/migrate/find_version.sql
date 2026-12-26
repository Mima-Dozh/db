SELECT
    checksum
FROM public.schema_migrations
WHERE version = %s;
