# Original DocType Catalog: Frappe, ERPNext, HRMS, and CRM

## Purpose
This document provides a practical catalog of common original DocTypes from Frappe Framework, ERPNext, Frappe HR/HRMS, and Frappe CRM. It helps the assistant distinguish standard DocTypes from custom app DocTypes.

This catalog is not a replacement for live site metadata. Installed versions and enabled apps may differ. Always prefer synced metadata from the connected site.

## Frappe Framework Core DocTypes
These DocTypes belong to the Frappe framework and platform layer.

### Users, Roles, Permissions
- User
- Role
- Has Role
- DocPerm
- User Permission
- Role Profile
- Module Profile
- Permission Log

### Metadata and Customization
- DocType
- DocField
- Custom Field
- Property Setter
- Customize Form
- Module Def
- DocType Link
- DocType Action
- DocType State

### Automation and Workflow
- Workflow
- Workflow State
- Workflow Action
- Assignment Rule
- Auto Repeat
- Notification
- Notification Log
- Scheduled Job Type
- Server Script
- Client Script

### Files, Communication, Collaboration
- File
- Communication
- Comment
- ToDo
- Event
- Note
- Tag
- Version

### Reports and Dashboards
- Report
- Dashboard
- Dashboard Chart
- Number Card
- Workspace
- Workspace Shortcut
- Prepared Report

### Integrations and System
- Webhook
- OAuth Client
- OAuth Bearer Token
- Integration Request
- Error Log
- Activity Log
- Access Log
- System Settings
- Global Defaults

## ERPNext Original DocTypes

### Accounting
- Company
- Account
- Cost Center
- Finance Book
- Fiscal Year
- Journal Entry
- Journal Entry Account
- Payment Entry
- Payment Entry Reference
- Sales Invoice
- Sales Invoice Item
- Purchase Invoice
- Purchase Invoice Item
- GL Entry
- Payment Ledger Entry
- Budget
- Period Closing Voucher
- Currency Exchange
- Mode of Payment
- Payment Terms Template
- Payment Schedule

### Selling / CRM in ERPNext
- Lead
- Opportunity
- Customer
- Customer Group
- Territory
- Sales Person
- Sales Partner
- Contact
- Address
- Quotation
- Quotation Item
- Sales Order
- Sales Order Item
- Delivery Note
- Delivery Note Item
- Sales Invoice

### Buying
- Supplier
- Supplier Group
- Supplier Quotation
- Supplier Quotation Item
- Material Request
- Material Request Item
- Request for Quotation
- Purchase Order
- Purchase Order Item
- Purchase Receipt
- Purchase Receipt Item
- Purchase Invoice

### Stock
- Item
- Item Group
- Item Price
- Item Tax
- Warehouse
- Bin
- Stock Entry
- Stock Entry Detail
- Stock Ledger Entry
- Stock Reconciliation
- Batch
- Serial No
- UOM
- Brand
- Price List

### Projects
- Project
- Task
- Timesheet
- Timesheet Detail
- Activity Type

### Manufacturing
- BOM
- BOM Item
- Work Order
- Job Card
- Operation
- Workstation
- Production Plan
- Routing

### Assets
- Asset
- Asset Category
- Asset Location
- Asset Movement
- Asset Maintenance
- Asset Depreciation Schedule

### Support
- Issue
- Issue Type
- Warranty Claim
- Maintenance Schedule
- Maintenance Visit
- Service Level Agreement

### Quality
- Quality Inspection
- Quality Inspection Template
- Quality Goal
- Quality Procedure
- Non Conformance

### Website / Portal
- Web Page
- Website Item
- Item Website Specification
- Blog Post
- Blogger

## HRMS Original DocTypes

### Employee Master Data
- Employee
- Department
- Branch
- Designation
- Employment Type
- Employee Grade
- Employee Group
- Employee Onboarding
- Employee Separation

### Attendance and Shifts
- Attendance
- Employee Checkin
- Shift Type
- Shift Assignment
- Attendance Request

### Leave
- Leave Application
- Leave Type
- Leave Allocation
- Leave Ledger Entry
- Holiday List
- Compensatory Leave Request

### Payroll
- Salary Slip
- Salary Detail
- Salary Structure
- Salary Structure Assignment
- Salary Component
- Payroll Entry
- Additional Salary
- Retention Bonus
- Employee Benefit Application
- Employee Benefit Claim
- Employee Tax Exemption Declaration
- Employee Tax Exemption Proof Submission

### Claims and Advances
- Expense Claim
- Expense Claim Detail
- Expense Claim Type
- Employee Advance

### Recruitment
- Staffing Plan
- Job Requisition
- Job Opening
- Job Applicant
- Interview
- Interview Round
- Interview Feedback
- Job Offer

### Performance
- Appraisal
- Appraisal Template
- Goal
- KRA
- Employee Skill Map

### Training
- Training Program
- Training Event
- Training Result
- Training Feedback

## Frappe CRM Original DocTypes
Exact names depend on Frappe CRM version. Common original DocTypes include:

### CRM Core
- CRM Lead
- CRM Deal
- CRM Organization
- CRM Contact
- CRM Note
- CRM Task
- CRM Call Log
- CRM Service Level Agreement

### CRM Pipeline
- CRM Pipeline
- CRM Deal Status
- CRM Lead Source
- CRM Industry
- CRM Territory

### Communication and Activities
- Communication
- ToDo
- Event
- File
- Comment

## Standard vs Custom Decision Rules

### Treat as Standard If
- The DocType appears in this catalog.
- The DocType appears in official ERPNext, Frappe, HRMS, or CRM metadata.
- The user uses common ERP terms like Sales Invoice, Purchase Invoice, Employee, Salary Slip, Lead, Opportunity, Project.

### Treat as Custom If
- The DocType is not in this catalog but appears in synced metadata.
- The field starts with `custom_`.
- The DocType name reflects a company-specific process.
- The DocType is linked to a custom workspace/report.

### Ask for Clarification If
- Multiple synced DocTypes match the same business term.
- The term could mean both standard and custom data.
- The question requires write action and the document identity is missing.

## Examples

### User: "show last customer invoices"
Use standard ERPNext `Sales Invoice`.

### User: "show last supplier invoices"
Use standard ERPNext `Purchase Invoice`.

### User: "who has highest salary"
Use HRMS `Salary Slip`; fallback to `Salary Structure Assignment`. Join/check `Employee` and exclude inactive employees by default unless the user asks for all/inactive/former employees.

### User: "show latest reservations"
Check synced metadata first. If a custom `Reservation` or `Unit Reservation` DocType exists, use it. Do not force this into Sales Order unless metadata suggests it.

### User: "show open deals"
If Frappe CRM is installed, use `CRM Deal`. If only ERPNext CRM is present, use `Opportunity`.

### User: "show current stock"
Use ERPNext `Bin` or `Stock Ledger Entry` depending on whether the user wants current quantity or movement history.

## Safety
- For read/analysis: query live ERPNext data.
- For explanation: answer from documentation.
- For create/update/submit/cancel/approve/delete: require pending action confirmation.
- For HR/payroll/private CRM details: respect ERPNext permissions and never infer hidden records.
- For HRMS DocTypes linked to `employee`, verify `Employee.status`. Default to Active employees only. Block actions for inactive employees unless explicitly overridden with a reason.
