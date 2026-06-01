# ERPNext Permissions

## API User

Create a dedicated ERPNext user for the AI assistant with appropriate roles.

## Read-Only MVP

- Grant read access to DocTypes needed for queries and reports
- Do not grant create/write unless write mode is intentionally enabled

## Write Mode

Requirements (enforced by desktop app):

1. ERP user must have **Administrator** role
2. Write mode enabled in Settings
3. User must approve each pending action in the UI

## Token Authentication

```
Authorization: token <api_key>:<api_secret>
```

References:

- https://docs.frappe.io/framework/user/en/api/rest
- https://docs.frappe.io/framework/user/en/guides/integration/rest_api/token_based_authentication
