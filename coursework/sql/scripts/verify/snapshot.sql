SELECT to_jsonb(t)-'fee_due'-'organization_id'-'owner_id'
FROM lab1.{} t
ORDER BY to_jsonb(t)-'fee_due'-'organization_id'-'owner_id';
