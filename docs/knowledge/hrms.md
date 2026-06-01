# Frappe HR / HRMS Documentation Knowledge

## Purpose
Frappe HR, also known as HRMS, manages employees, attendance, leave, payroll, shifts, expenses, performance, recruitment, and HR operations in the Frappe ecosystem.

Use this document to map HR questions to the correct DocTypes and reports. Always fetch real ERPNext/HRMS data before answering questions about employees, salaries, leave, attendance, or payroll.

## Active and Inactive Employee Rule
For all HRMS-related reads, reports, analytics, and actions, employee status matters.

Default behavior:
- Use only Active employees unless the user explicitly asks for inactive, former, left, disabled, or all employees.
- If querying HRMS transaction DocTypes that reference `employee`, verify employee status from the Employee DocType when possible.
- If employee status cannot be read because of permissions, clearly mention that the active/inactive filter could not be verified.

Action behavior:
- Before creating, updating, approving, submitting, or cancelling HRMS records linked to an employee, verify the Employee status.
- If the employee is not Active, block the action by default.
- Allow inactive employee actions only when the user explicitly requests it and the pending action payload includes an override reason.
- Never silently create payroll, attendance, leave, expense, appraisal, or shift records for inactive employees.

Common inactive terms:
- inactive
- disabled
- former employee
- left employee
- غير نشط
- غير نشطين
- موظف سابق
- الموظفين السابقين
- كل الموظفين
- جميع الموظفين

## Core HR DocTypes
- Employee
- Department
- Branch
- Designation
- Employment Type
- Employee Grade
- Employee Group
- Employee Onboarding
- Employee Separation

Common questions:
- Employee list: Employee.
- Employees by department: Employee grouped or filtered by department.
- Latest employees: Employee ordered by date_of_joining or creation.
- Active employees: Employee where status is Active.
- Inactive employees: Employee where status is Inactive or Left, depending on site configuration.

Important fields:
- employee
- employee_name
- status
- company
- department
- designation
- branch
- date_of_joining
- relieving_date

## Attendance and Shifts
Common DocTypes:
- Attendance
- Employee Checkin
- Shift Type
- Shift Assignment
- Attendance Request

Common questions:
- Who was absent today: Attendance filtered by attendance_date and status Absent.
- Late employees: Employee Checkin or Attendance with late entry fields where available.
- Monthly attendance: Attendance grouped by employee and status.

Important fields:
- employee
- employee_name
- attendance_date
- status
- shift
- in_time
- out_time
- late_entry
- early_exit

## Leave Management
Common DocTypes:
- Leave Application
- Leave Type
- Leave Allocation
- Leave Ledger Entry
- Holiday List

Common questions:
- Employees on leave today: Leave Application overlapping today's date with approved status.
- Leave balance: Leave Allocation and Leave Ledger Entry.
- Pending leave requests: Leave Application with workflow/pending status.

Important fields:
- employee
- employee_name
- leave_type
- from_date
- to_date
- total_leave_days
- status

## Payroll
Common DocTypes:
- Salary Slip
- Salary Structure
- Salary Structure Assignment
- Salary Component
- Payroll Entry
- Additional Salary
- Employee Benefit Application
- Employee Tax Exemption Declaration

Interpretation rules:
- "highest salary", "top salary", "أعلى راتب", "اعلى راتب" map to Salary Slip first.
- If Salary Slip is unavailable, use Salary Structure Assignment and base salary as fallback.
- "salary" in Arabic can be راتب, رواتب, المرتبات, الأجور.
- For actual paid salary, use Salary Slip.
- For configured base salary, use Salary Structure Assignment.
- For payroll runs, use Payroll Entry.

Common questions:
- Highest salary in the company: Salary Slip ordered by gross_pay descending, deduplicated by employee.
- Highest salary by active employees: Salary Slip ordered by gross_pay and filtered by Employee status Active.
- Highest salary including inactive employees: include inactive only if the user explicitly asks for all/inactive employees.
- Net salary: Salary Slip net_pay or rounded_total.
- Gross salary: Salary Slip gross_pay.
- Deductions: Salary Slip total_deduction.
- Salary by month: Salary Slip grouped by start_date or end_date.
- Payroll status: Payroll Entry.

Important fields:
- employee
- employee_name
- company
- start_date
- end_date
- posting_date
- gross_pay
- net_pay
- rounded_total
- total_deduction
- currency
- status
- docstatus
- base
- salary_structure
- from_date

## Expense Claims
Common DocTypes:
- Expense Claim
- Expense Claim Type
- Employee Advance

Common questions:
- Pending expense claims: Expense Claim filtered by status.
- Total employee expenses: Expense Claim grouped by employee.

## Recruitment
Common DocTypes:
- Job Opening
- Job Applicant
- Interview
- Interview Round
- Interview Feedback
- Job Offer

Common questions:
- Open positions: Job Opening.
- Candidates by status: Job Applicant.
- Upcoming interviews: Interview.

## Performance
Common DocTypes:
- Appraisal
- Appraisal Template
- Goal
- KRA

Common questions:
- Employee performance: Appraisal.
- Goals progress: Goal.

## Permissions and Privacy
HR and payroll data is sensitive. If ERPNext returns no records or permission errors:
- Do not guess salaries or employee data.
- Explain that the connected ERP user may not have permission for Salary Slip, Employee, or Payroll DocTypes.
- Suggest using an ERPNext user with HR Manager, HR User, Payroll Manager, or equivalent read permissions.
- If Employee read permission is unavailable, say that employee active/inactive status could not be verified.

## Official Documentation Links
- Frappe HR Documentation: https://docs.frappe.io/hr/
- Frappe HR GitHub: https://github.com/frappe/hrms
- ERPNext HR Module Documentation: https://docs.erpnext.com/
