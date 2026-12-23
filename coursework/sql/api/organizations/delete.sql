DELETE FROM lab1.organizations
WHERE organization_id = %(key_organization_id)s
RETURNING *;
