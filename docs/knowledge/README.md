# Assistant Knowledge Documents

This folder contains curated documentation used by the ERPNext AI Assistant retrieval layer.

Current documents:
- `erpnext.md`: ERPNext modules, common DocTypes, reports, and business question mapping.
- `hrms.md`: Frappe HR / HRMS DocTypes, payroll, attendance, leave, recruitment, and salary mapping.
- `crm.md`: Frappe CRM and ERPNext CRM/Selling DocTypes, pipeline concepts, and analytics mapping.
- `original-doctypes-catalog.md`: common original DocTypes across Frappe, ERPNext, HRMS, and CRM.
- `custom-app-scenarios.md`: scenarios for custom Frappe apps, custom DocTypes, custom fields, reports, workflows, and domain-specific apps.

To index these files into the assistant knowledge base, call:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8765/api/knowledge/index-static"
```

The assistant should still fetch real ERPNext data for user questions about actual records, totals, salaries, invoices, customers, employees, or reports. These documents are only used to understand terminology and choose the right ERPNext DocTypes/tools.
