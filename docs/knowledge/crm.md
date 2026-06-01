# Frappe CRM Documentation Knowledge

## Purpose
Frappe CRM manages leads, deals/opportunities, contacts, organizations, activities, notes, tasks, communications, and pipeline reporting. ERPNext also has built-in CRM-style DocTypes such as Lead, Opportunity, Customer, Contact, Address, Quotation, Sales Order, and Sales Invoice.

Use this document to map sales pipeline and customer relationship questions to the correct DocTypes. Always fetch real site data before answering record, ranking, or analysis questions.

## CRM Concepts
- Lead: a potential customer or person/company showing interest.
- Opportunity or Deal: a qualified sales possibility with value, stage, and expected close date.
- Contact: a person linked to a customer, lead, or organization.
- Organization: company/account record in Frappe CRM.
- Customer: confirmed customer in ERPNext.
- Pipeline: opportunities/deals grouped by stage.
- Activity: task, call, email, note, meeting, or communication related to a lead/deal/customer.

## ERPNext CRM DocTypes
Common DocTypes:
- Lead
- Opportunity
- Customer
- Contact
- Address
- Quotation
- Sales Order
- Sales Invoice
- Communication
- ToDo
  
Common questions:
- Latest leads: Lead ordered by creation.
- Open opportunities: Opportunity filtered by status not closed/lost.
- Pipeline value: Opportunity grouped by sales_stage or status using opportunity_amount.
- Top customers: Sales Invoice grouped by customer using grand_total.
- Customer contact info: Contact and Address linked to Customer.
- Follow-up tasks: ToDo or Event linked to Lead, Opportunity, or Customer.

Important ERPNext fields:
- lead_name
- company_name
- customer_name
- opportunity_from
- party_name
- opportunity_amount
- sales_stage
- status
- expected_closing
- transaction_date
- grand_total
- territory
- source

## Frappe CRM DocTypes
Exact DocType names may vary by installed Frappe CRM version, but commonly include:
- CRM Lead
- CRM Deal
- CRM Organization
- CRM Contact
- CRM Note
- CRM Task
- CRM Call Log

Common questions:
- Deals by stage: CRM Deal grouped by stage.
- Highest value deals: CRM Deal ordered by deal value/amount.
- Leads by source: CRM Lead grouped by source.
- Open follow-ups: CRM Task filtered by status.

## Mapping Rules
- "lead" or "عميل محتمل" maps to Lead or CRM Lead.
- "deal", "pipeline", "opportunity", "فرصة" maps to Opportunity or CRM Deal.
- "customer", "عميل" maps to Customer.
- "quote", "quotation", "عرض سعر" maps to Quotation.
- "sales order", "أمر بيع" maps to Sales Order.
- "sales invoice", "فاتورة مبيعات" maps to Sales Invoice.

## Analytics Examples
- Top customers by sales: Sales Invoice grouped by customer, sum grand_total.
- Sales pipeline by stage: Opportunity or CRM Deal grouped by stage.
- Conversion path: Lead to Opportunity to Quotation to Sales Order to Sales Invoice.
- Lost opportunities: Opportunity where status is Lost or sales_stage indicates lost.
- Upcoming close dates: Opportunity ordered by expected_closing.

## Permissions
If CRM data is not found:
- Check whether the site uses ERPNext CRM DocTypes or the separate Frappe CRM app.
- Check if the connected ERP user has permissions for Lead, Opportunity, Customer, Contact, Quotation, Sales Order, Sales Invoice, and Communication.
- Do not invent leads, deals, customers, contact details, or sales amounts.

## Official Documentation Links
- Frappe CRM Documentation: https://docs.frappe.io/crm/
- Frappe CRM GitHub: https://github.com/frappe/crm
- ERPNext Selling Documentation: https://docs.erpnext.com/
