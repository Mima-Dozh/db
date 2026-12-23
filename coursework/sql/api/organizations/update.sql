UPDATE lab1.organizations
SET name = %(name)s,
    contact_email = %(contact_email)s
WHERE organization_id = %(key_organization_id)s
RETURNING *;
