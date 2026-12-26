WITH LOCKED AS MATERIALIZED (
    SELECT
        organization_id
    FROM lab1.organizations
    WHERE organization_id = %(key_organization_id)s
    FOR UPDATE)
UPDATE lab1.organizations
SET
    name = %(name)s,
    contact_email = %(contact_email)s
WHERE (organization_id) IN (
    SELECT
        organization_id
    FROM LOCKED)
RETURNING
    *;
