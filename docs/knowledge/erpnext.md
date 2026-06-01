# ERPNext Documentation Knowledge

## Purpose
ERPNext is an open-source ERP system built on Frappe. It manages business operations across accounting, sales, purchasing, stock, projects, assets, manufacturing, support, quality, and website modules.

Use this document as general product knowledge when interpreting user questions. Always prefer real data from the connected ERPNext site when the user asks for records, totals, rankings, reports, or analysis.

## Core Concepts
- DocType: the main data model in ERPNext. Examples: Customer, Supplier, Item, Sales Invoice, Purchase Invoice, Journal Entry, Project.
- Document: one record of a DocType.
- Child Table: rows inside a parent document, such as Sales Invoice Item rows inside a Sales Invoice.
- Workflow: approval or state process applied to a document.
- Report: saved query or script report.
- Dashboard: visual summary of KPIs and links.
- Workspace: module landing page.
- Permissions: ERPNext enforces role, user, and document permissions. If a query returns nothing, mention current-user permissions as a possible reason.

## Accounting
Common DocTypes:
- Company
- Account
- Cost Center
- Journal Entry
- Payment Entry
- Sales Invoice
- Purchase Invoice
- GL Entry
- Fiscal Year
- Budget

Common questions:
- Latest invoice: query Sales Invoice or Purchase Invoice depending on customer/supplier wording.
- Income vs expense: use Account and GL Entry.
- Customer receivables: Sales Invoice and Payment Entry.
- Supplier payables: Purchase Invoice and Payment Entry.
- Journal entries: Journal Entry.

Important fields:
- posting_date
- company
- customer
- supplier
- grand_total
- outstanding_amount
- status
- docstatus
- currency

## Sales
Common DocTypes:
- Lead
- Opportunity
- Customer
- Quotation
- Sales Order
- Delivery Note
- Sales Invoice
- Sales Partner
- Territory

Common questions:
- Top customers: aggregate Sales Invoice by customer.
- Sales trend: group Sales Invoice or GL Entry by month.
- Open sales orders: Sales Order where status is not completed/closed.
- Latest quotations: Quotation ordered by creation or transaction_date.

## Buying
Common DocTypes:
- Supplier
- Supplier Quotation
- Material Request
- Purchase Order
- Purchase Receipt
- Purchase Invoice

Interpretation rules:
- Supplier invoice means Purchase Invoice.
- Purchase invoice means Purchase Invoice.
- Vendor invoice means Purchase Invoice.
- Biggest supplier invoices: aggregate Purchase Invoice by supplier using grand_total.
- Most supplier invoices: count Purchase Invoice by supplier.

## Stock
Common DocTypes:
- Item
- Warehouse
- Stock Entry
- Stock Ledger Entry
- Stock Reconciliation
- Delivery Note
- Purchase Receipt
- Bin

Common questions:
- Current stock: Bin or Stock Ledger Entry.
- Stock movement: Stock Ledger Entry.
- Low stock items: Bin with actual_qty compared to reorder levels where available.

## Projects
Common DocTypes:
- Project
- Task
- Timesheet

Arabic mapping:
- المشاريع means Project.
- مشروع means Project.
- المهام means Task.

Common questions:
- Latest projects: Project ordered by creation.
- Open projects: Project where status is Open.
- Project progress: percent_complete.

## Assets
Common DocTypes:
- Asset
- Asset Category
- Asset Movement
- Asset Depreciation Schedule

Common questions:
- Active assets: Asset filtered by status.
- Depreciation: Asset Depreciation Schedule.

## Safety
Default assistant behavior must be read-only. For create, update, submit, cancel, workflow action, or delete requests:
- Explain the proposed action.
- Require explicit confirmation.
- Use pending action approval flow.
- Never perform write actions silently.

## Official Documentation Links
- ERPNext Documentation: https://docs.erpnext.com/
- Frappe Framework Documentation: https://frappeframework.com/docs/
- Frappe REST API: https://frappeframework.com/docs/user/en/api/rest
