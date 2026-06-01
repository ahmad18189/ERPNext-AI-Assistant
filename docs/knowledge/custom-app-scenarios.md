# Custom Frappe App and Custom DocType Scenarios

## Purpose
Frappe and ERPNext sites often contain custom apps, custom DocTypes, custom fields, custom reports, and business-specific workflows. The assistant must not assume that only standard ERPNext, HRMS, or CRM DocTypes exist.

Use this document to decide how to handle custom app questions safely and accurately.

## Core Rule
When the user asks about a business term that is not clearly a standard DocType, first check synced site metadata. Custom DocTypes and custom fields from the connected ERPNext site are more important than generic documentation.

Examples:
- "project file" may be a custom child table or custom DocType.
- "unit reservation" may be a real estate custom app DocType.
- "milestone payment" may be a custom DocType or a Project/Payment Schedule child table.
- "contract approval" may be a workflow on a custom Contract DocType.

## Custom App Detection
Signals that a site uses custom apps:
- Synced DocTypes not found in standard Frappe, ERPNext, HRMS, or CRM docs.
- DocType names with company-specific language.
- Custom fields starting with `custom_`.
- Child tables with custom names.
- Reports or Workspaces named after internal business processes.
- DocTypes linked to installed apps outside ERPNext/HRMS/CRM.

## Handling Unknown Business Terms
Scenario: user asks "show latest reservations"

Assistant behavior:
1. Translate and normalize the question if needed.
2. Search synced metadata for DocTypes containing Reservation, Unit Reservation, Booking, or Arabic equivalents.
3. If a matching synced DocType exists, query that DocType.
4. If multiple matches exist, ask a short clarification or choose the strongest match and explain.
5. If no match exists, say that no synced DocType matched the business term and suggest syncing metadata.

Do not invent a standard DocType if the site likely has a custom one.

## Handling Custom Fields
Scenario: user asks "show project handover date"

Assistant behavior:
1. Check Project metadata for fields like handover_date, custom_handover_date, delivery_date, expected_end_date.
2. Prefer exact custom field matches.
3. Query only fields available in metadata.
4. Display user-friendly labels.

## Handling Custom Reports
Scenario: user asks "run the sales commission report"

Assistant behavior:
1. Search synced Report metadata for exact or fuzzy report name.
2. If found, use report execution.
3. If not found, search DocTypes for Commission, Sales Partner, Sales Person, Sales Invoice.
4. If still unclear, ask the user which report to run.

## Handling Custom Workflows
Scenario: user asks "approve this contract"

Assistant behavior:
1. Identify DocType and document name.
2. Check workflow/action metadata if available.
3. Because this is a write/workflow action, create a pending action.
4. Require explicit user approval.
5. Never approve, submit, cancel, delete, or update silently.

## Handling Custom Apps by Domain

### Real Estate
Possible custom DocTypes:
- Property
- Unit
- Building
- Project Unit
- Reservation
- Booking
- Contract
- Payment Schedule
- Handover

Common questions:
- Available units: query Unit/Property filtered by status.
- Latest reservations: query Reservation/Booking ordered by creation.
- Project progress: Project or custom construction progress DocType.
- Outstanding installments: Payment Schedule or Sales Invoice.

### Construction
Possible custom DocTypes:
- Project Milestone
- Site Progress
- Contractor
- Subcontract
- Material Request Extension
- Work Order Extension
- BOQ
- Variation Order

Common questions:
- Delayed milestones: query milestone/progress DocTypes by planned vs actual dates.
- Contractor payments: Purchase Invoice, Payment Entry, or custom Subcontract Payment.

### Retail / POS
Possible custom DocTypes:
- POS Shift
- Cash Closing
- Store Target
- Loyalty Rule Extension

Common questions:
- Daily sales: POS Invoice or Sales Invoice.
- Store performance: Sales Invoice grouped by cost center/warehouse/store.

### Services
Possible custom DocTypes:
- Service Contract
- SLA
- Maintenance Visit
- Ticket Extension

Common questions:
- Open service tickets: Issue or custom Ticket.
- Contract renewals: Service Contract filtered by expiry date.

## Arabic Business Term Mapping
- الحجز: Reservation, Booking
- الوحدة: Unit
- العقار: Property
- العقد: Contract
- الدفعة: Payment, Installment
- القسط: Installment, Payment Schedule
- التسليم: Handover, Delivery
- المقاول: Contractor, Supplier
- المستخلص: Progress Invoice, Contractor Claim, Purchase Invoice, custom claim DocType

## Fallback Response Pattern
If no custom or standard DocType matches:

"I could not find a synced DocType or Report matching this business term. Please sync ERP metadata, or tell me the exact DocType/report name used in your ERPNext site."

Arabic:

"لم أجد DocType أو تقريراً متزامناً يطابق هذا المصطلح. يرجى مزامنة بيانات ERP أو تزويدي باسم DocType/التقرير المستخدم في موقع ERPNext."

## Implementation Notes
- Synced metadata from the live site has priority over static documentation.
- Static documentation helps interpret terminology, but it must never override real site metadata.
- For read questions, fetch real ERPNext data.
- For write questions, use pending action confirmation.
