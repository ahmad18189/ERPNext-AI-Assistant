import json
import re
from collections import Counter
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from app.models.chat import Chat, GeneratedChart, GeneratedQuery, Message
from app.models.connection import ERPConnection
from app.models.metadata import MetadataCache
from app.schemas.chat import ChartPayload, ChatRunResponse, MessageResponse
from app.services.ai.factory import get_provider
from app.services.audit_service import log_event_async
from app.services.erpnext.client import ERPNextClient
from app.services.rag.service import retrieve
from app.services.settings_service import get_settings_response
from app.services.erpnext.client import ERPNextClientError
from app.services.tools.registry import ToolContext, tool_erp_query, tool_erp_report

GENERIC_TERM_MAP = {
    "purchase invoice": "Purchase Invoice",
    "purchase invoices": "Purchase Invoice",
    "purcase invoice": "Purchase Invoice",
    "purcase invoices": "Purchase Invoice",
    "supplier invoice": "Purchase Invoice",
    "supplier invoices": "Purchase Invoice",
    "invoice supplier": "Purchase Invoice",
    "فواتير المشتريات": "Purchase Invoice",
    "فاتورة مشتريات": "Purchase Invoice",
    "المشاريع": "Project",
    "مشاريع": "Project",
    "مشروع": "Project",
    "العملاء": "Customer",
    "عميل": "Customer",
    "الموردين": "Supplier",
    "مورد": "Supplier",
    "الفواتير": "Sales Invoice",
    "فاتورة": "Sales Invoice",
    "الموظفين": "Employee",
    "موظف": "Employee",
    "المهام": "Task",
    "مهمة": "Task",
    "الاصول": "Asset",
    "الأصول": "Asset",
    "اصل": "Asset",
    "حساب": "Account",
    "الحسابات": "Account",
    "راتب": "Salary Slip",
    "رواتب": "Salary Slip",
    "الرواتب": "Salary Slip",
    "salary": "Salary Slip",
    "salaries": "Salary Slip",
    "payroll": "Salary Slip",
}

BUSINESS_FIELD_LABELS_EN = {
    "name": "ID",
    "project_name": "Project",
    "status": "Status",
    "company": "Company",
    "customer": "Customer",
    "customer_name": "Customer",
    "supplier": "Supplier",
    "supplier_name": "Supplier",
    "posting_date": "Date",
    "creation": "Created",
    "modified": "Last Updated",
    "expected_start_date": "Start Date",
    "expected_end_date": "End Date",
    "percent_complete": "Progress",
    "grand_total": "Total",
    "outstanding_amount": "Outstanding",
    "currency": "Currency",
    "voucher_type": "Type",
    "total_debit": "Debit",
    "total_credit": "Credit",
    "user_remark": "Notes",
    "owner": "Owner",
    "employee": "Employee ID",
    "employee_name": "Employee",
    "gross_pay": "Gross Salary",
    "net_pay": "Net Salary",
    "rounded_total": "Net Salary",
    "total_deduction": "Deductions",
    "start_date": "Period Start",
    "end_date": "Period End",
    "base": "Base Salary",
    "salary_structure": "Salary Structure",
    "from_date": "Effective From",
    "employee_status": "Employee Status",
}

BUSINESS_FIELD_LABELS_AR = {
    "name": "الرقم",
    "project_name": "المشروع",
    "status": "الحالة",
    "company": "الشركة",
    "customer": "العميل",
    "customer_name": "العميل",
    "supplier": "المورد",
    "supplier_name": "المورد",
    "posting_date": "التاريخ",
    "creation": "تاريخ الإنشاء",
    "modified": "آخر تحديث",
    "expected_start_date": "تاريخ البداية",
    "expected_end_date": "تاريخ النهاية",
    "percent_complete": "نسبة الإنجاز",
    "grand_total": "الإجمالي",
    "outstanding_amount": "المتبقي",
    "currency": "العملة",
    "voucher_type": "النوع",
    "total_debit": "مدين",
    "total_credit": "دائن",
    "user_remark": "ملاحظات",
    "owner": "المستخدم",
    "employee": "رقم الموظف",
    "employee_name": "الموظف",
    "gross_pay": "إجمالي الراتب",
    "net_pay": "صافي الراتب",
    "rounded_total": "صافي الراتب",
    "total_deduction": "الاستقطاعات",
    "start_date": "بداية الفترة",
    "end_date": "نهاية الفترة",
    "base": "الراتب الأساسي",
    "salary_structure": "هيكل الراتب",
    "from_date": "ساري من",
    "employee_status": "حالة الموظف",
}

BUSINESS_DOCTYPE_LABELS_EN = {
    "Project": "Projects",
    "Purchase Invoice": "Purchase Invoices",
    "Sales Invoice": "Sales Invoices",
    "Journal Entry": "Journal Entries",
    "Salary Slip": "Salary Slips",
    "Salary Structure Assignment": "Salary Structure Assignments",
}

BUSINESS_DOCTYPE_LABELS_AR = {
    "Project": "المشاريع",
    "Purchase Invoice": "فواتير المشتريات",
    "Sales Invoice": "فواتير المبيعات",
    "Journal Entry": "القيود اليومية",
    "Salary Slip": "مسيرات الرواتب",
    "Salary Structure Assignment": "تعيينات هياكل الرواتب",
}

TECHNICAL_FIELDS = {
    "naming_series",
    "modified_by",
    "owner",
    "creation",
    "modified",
    "docstatus",
}


SYSTEM_PROMPT_EN = """You are an ERPNext AI Assistant. You help users understand and analyze ERPNext data.
You have access to ERP metadata and, when provided, real ERPNext API data. Default mode is READ ONLY.
Critical rule: never invent ERP records, document names, dates, customers, suppliers, amounts, or entries.
If ERP Data is present, answer only from that data and mention it came from the connected ERPNext site.
If ERP Data is empty or unavailable, say you could not retrieve matching ERP data and explain the issue.
Write for non-technical business users. Use clear headings, short summaries, friendly field labels, and tables when useful.
Do not show API URLs, raw JSON, internal ERPNext field names, or implementation details unless the user explicitly asks.
If you need to show sales trends, describe chart data as JSON in a fenced block:
```chart
{"chart_type":"bar","title":"Monthly Sales","labels":["Jan","Feb"],"values":[100,200]}
```
Respond in English unless the user writes in Arabic.
"""

SYSTEM_PROMPT_AR = """أنت مساعد ERPNext الذكي. تساعد المستخدمين على فهم وتحليل بيانات ERPNext.
الوضع الافتراضي للقراءة فقط.
قاعدة مهمة: لا تخترع أي سجلات أو أرقام أو تواريخ أو عملاء أو موردين.
إذا توفرت بيانات ERP في السياق، أجب فقط اعتماداً عليها واذكر أنها من موقع ERPNext المتصل.
إذا لم تتوفر بيانات ERP، أخبر المستخدم أنه لم يتم جلب بيانات مطابقة واشرح السبب.
اكتب للمستخدمين غير التقنيين: عنوان واضح، ملخص قصير، أسماء حقول مفهومة، وجدول عند الحاجة.
لا تعرض روابط API أو JSON خام أو أسماء حقول تقنية داخلية إلا إذا طلب المستخدم ذلك صراحة.
لعرض مخطط، استخدم:
```chart
{"chart_type":"bar","title":"المبيعات","labels":["يناير","فبراير"],"values":[100,200]}
```
"""


def _parse_chart_blocks(content: str) -> tuple[str, list[dict]]:
    charts = []
    pattern = r"```chart\s*([\s\S]*?)```"

    def replacer(m):
        try:
            data = json.loads(m.group(1).strip())
            charts.append(data)
        except json.JSONDecodeError:
            pass
        return ""

    cleaned = re.sub(pattern, replacer, content).strip()
    return cleaned, charts


def _extract_json_object(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?", "", cleaned).strip()
        cleaned = re.sub(r"```$", "", cleaned).strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start >= 0 and end > start:
        cleaned = cleaned[start : end + 1]
    try:
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


async def _ai_intent_check(provider, user_message: str, language: str) -> dict:
    """First AI pass: normalize intent before RAG/tool selection."""
    prompt = f"""
You are the ERPNext AI Assistant router. Convert the user request into a compact JSON object.
Do not answer the user. Do not invent data.

Return JSON only with these keys:
- language: "en" or "ar"
- normalized_query: English normalized meaning of the user request
- needs_erp_data: boolean
- operation: one of ["list", "latest", "aggregate", "chart", "create", "update", "workflow", "answer"]
- doctype_hint: nearest ERPNext DocType name if obvious, else null
- metric: useful metric if obvious, else null
- date_range: useful date range phrase if obvious, else null
- chart_requested: boolean

Important ERPNext mappings:
- supplier + invoice = Purchase Invoice
- received invoice / purchase invoice / purcase invoice = Purchase Invoice
- customer invoice / sales invoice = Sales Invoice
- projects / المشاريع = Project
- journal entry / قيد = Journal Entry
- income + expenses chart = Account + GL Entry
- highest salary / أعلى راتب / الرواتب = Salary Slip, with Salary Structure Assignment as fallback

User language preference: {language}
User request: {user_message}
"""
    try:
        raw = await provider.chat(
            [{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=500,
        )
        data = _extract_json_object(raw)
    except Exception:
        data = {}

    normalized = data.get("normalized_query")
    if not isinstance(normalized, str) or not normalized.strip():
        normalized = user_message
    data["normalized_query"] = normalized
    data.setdefault("needs_erp_data", True)
    data.setdefault("operation", "answer")
    data.setdefault("doctype_hint", None)
    data.setdefault("chart_requested", False)
    data.setdefault("language", language)
    return data


def _analysis_message(user_message: str, ai_check: dict) -> str:
    parts = [user_message]
    for key in ["normalized_query", "doctype_hint", "operation", "metric", "date_range"]:
        value = ai_check.get(key)
        if value:
            parts.append(str(value))
    if ai_check.get("chart_requested"):
        parts.append("chart requested")
    return "\n".join(parts)


def _business_doctype_label(doctype: str, language: str) -> str:
    labels = BUSINESS_DOCTYPE_LABELS_AR if language == "ar" else BUSINESS_DOCTYPE_LABELS_EN
    return labels.get(doctype, doctype)


def _business_field_label(field: str, language: str) -> str:
    labels = BUSINESS_FIELD_LABELS_AR if language == "ar" else BUSINESS_FIELD_LABELS_EN
    return labels.get(field, field.replace("_", " ").title())


def _format_business_value(field: str, value) -> str:
    if value in (None, "", [], {}):
        return ""
    if field == "percent_complete":
        try:
            return f"{float(value):g}%"
        except (TypeError, ValueError):
            return str(value)
    if field in {
        "grand_total",
        "outstanding_amount",
        "total_debit",
        "total_credit",
        "gross_pay",
        "net_pay",
        "rounded_total",
        "total_deduction",
        "base",
    }:
        try:
            return f"{float(value):,.2f}"
        except (TypeError, ValueError):
            return str(value)
    return str(value)


def _record_title(record: dict, doctype: str) -> str:
    for key in ["project_name", "supplier_name", "customer_name", "title", "name"]:
        value = record.get(key)
        if value not in (None, ""):
            return str(value)
    return doctype


def _source_line(site_name: str | None, language: str, count: int | None = None) -> str:
    site = f" `{site_name}`" if site_name else ""
    if language == "ar":
        base = f"هذه بيانات حقيقية من ERPNext{site}."
        return f"{base} تم عرض {count} سجل/سجلات." if count is not None else base
    base = f"This is real ERPNext data from{site}."
    return f"{base} Showing {count} record(s)." if count is not None else base


def _summary_line_for_record(record: dict, doctype: str, language: str) -> str:
    if doctype == "Project":
        status = record.get("status")
        project = record.get("project_name") or record.get("name")
        if language == "ar":
            return f"أحدث مشروع هو **{project}**{f' وحالته **{status}**' if status else ''}."
        return f"The latest project is **{project}**{f' with status **{status}**' if status else ''}."
    if doctype in {"Purchase Invoice", "Sales Invoice"}:
        party = record.get("supplier_name") or record.get("supplier") or record.get("customer_name") or record.get("customer")
        total = _format_business_value("grand_total", record.get("grand_total"))
        currency = record.get("currency") or ""
        if language == "ar":
            return f"أحدث فاتورة هي **{record.get('name')}**{f' لـ **{party}**' if party else ''}{f' بقيمة **{total} {currency}**' if total else ''}."
        return f"The latest invoice is **{record.get('name')}**{f' for **{party}**' if party else ''}{f' worth **{total} {currency}**' if total else ''}."
    return (
        f"أحدث سجل هو **{_record_title(record, doctype)}**."
        if language == "ar"
        else f"The latest record is **{_record_title(record, doctype)}**."
    )


def _business_fields_for_doctype(doctype: str, rows: list[dict]) -> list[str]:
    if doctype == "Project":
        preferred = ["name", "project_name", "status", "percent_complete", "customer", "expected_start_date", "creation"]
    elif doctype == "Purchase Invoice":
        preferred = ["name", "supplier_name", "posting_date", "status", "grand_total", "outstanding_amount", "currency"]
    elif doctype == "Sales Invoice":
        preferred = ["name", "customer_name", "posting_date", "status", "grand_total", "outstanding_amount", "currency"]
    elif doctype == "Journal Entry":
        preferred = ["name", "posting_date", "voucher_type", "total_debit", "total_credit", "user_remark"]
    elif doctype == "Salary Slip":
        preferred = [
            "employee_name",
            "employee",
            "employee_status",
            "gross_pay",
            "net_pay",
            "total_deduction",
            "currency",
            "start_date",
            "end_date",
            "status",
        ]
    elif doctype == "Salary Structure Assignment":
        preferred = [
            "employee_name",
            "employee",
            "employee_status",
            "base",
            "salary_structure",
            "company",
            "from_date",
        ]
    else:
        preferred = [key for key in rows[0].keys() if key not in TECHNICAL_FIELDS][:6] if rows else []
    available = {key for row in rows for key, value in row.items() if value not in (None, "", [], {})}
    return [key for key in preferred if key in available][:7]


def _records_markdown_table(doctype: str, rows: list[dict], language: str) -> list[str]:
    fields = _business_fields_for_doctype(doctype, rows)
    if not fields:
        return []
    lines = [
        "| " + " | ".join(_business_field_label(field, language) for field in fields) + " |",
        "| " + " | ".join("---" for _ in fields) + " |",
    ]
    for row in rows:
        values = [_format_business_value(field, row.get(field)).replace("|", "\\|") for field in fields]
        lines.append("| " + " | ".join(values) + " |")
    return lines


def _contains_arabic(text: str) -> bool:
    return any("\u0600" <= ch <= "\u06ff" for ch in text)


def _detect_latest_doctype(message: str) -> tuple[str, list[str], int, str | None] | None:
    msg = message.lower()
    asks_latest = any(
        word in msg
        for word in ["latest", "last", "newest", "recent", "اخر", "آخر", "أحدث", "احدث"]
    )
    if not asks_latest:
        return None

    if "journal" in msg or "قيد" in msg:
        return (
            "Journal Entry",
            [
                "name",
                "posting_date",
                "voucher_type",
                "company",
                "total_debit",
                "total_credit",
                "user_remark",
                "creation",
                "modified",
                "owner",
            ],
            1,
            None,
        )

    if "invoice" in msg or "فاتورة" in msg:
        if any(
            word in msg
            for word in [
                "purchase",
                "purcase",
                "supplier",
                "received",
                "payable",
                "مشتريات",
                "مورد",
            ]
        ):
            return (
                "Purchase Invoice",
                [
                    "name",
                    "supplier",
                    "supplier_name",
                    "posting_date",
                    "grand_total",
                    "outstanding_amount",
                    "status",
                    "docstatus",
                    "currency",
                    "creation",
                    "modified",
                    "owner",
                ],
                1,
                None,
            )
        return (
            "Sales Invoice",
            [
                "name",
                "customer",
                "customer_name",
                "posting_date",
                "grand_total",
                "outstanding_amount",
                "status",
                "docstatus",
                "currency",
                "creation",
                "modified",
                "owner",
            ],
            1,
            None,
        )

    if any(word in msg for word in ["project", "projects", "مشروع", "مشاريع", "المشاريع"]):
        plural = any(word in msg for word in ["projects", "مشاريع", "المشاريع"])
        return (
            "Project",
            [
                "name",
                "project_name",
                "status",
                "project_type",
                "expected_start_date",
                "expected_end_date",
                "percent_complete",
                "customer",
                "company",
                "creation",
                "modified",
                "owner",
            ],
            5 if plural else 1,
            "Arabic term `المشاريع` was mapped to nearest ERPNext DocType `Project`."
            if _contains_arabic(message)
            else None,
        )

    return None


def _detect_income_expense_chart(message: str) -> bool:
    msg = message.lower()
    wants_chart = any(word in msg for word in ["chart", "graph", "show", "compare", "مخطط", "رسم", "اعرض"])
    mentions_income = any(word in msg for word in ["income", "revenue", "sales", "دخل", "ايراد", "إيراد", "الايراد"])
    mentions_expense = any(
        word in msg
        for word in ["expense", "expenses", "expence", "cost", "costs", "مصروف", "مصروفات", "تكلفة"]
    )
    return wants_chart and mentions_income and mentions_expense


def _detect_chart_request(message: str) -> bool:
    msg = message.lower()
    return any(
        word in msg
        for word in [
            "chart",
            "graph",
            "plot",
            "visualize",
            "visualise",
            "in a chart",
            "as chart",
            "مخطط",
            "رسم",
            "رسم بياني",
            "بياني",
            "كشارت",
        ]
    )


def _detect_supplier_invoice_analytics(message: str) -> tuple[str, bool] | None:
    msg = message.lower()
    mentions_supplier = any(word in msg for word in ["supplier", "vendor", "مورد", "المورد"])
    mentions_invoice = any(word in msg for word in ["invoice", "invoices", "فاتورة", "فواتير"])
    if not mentions_supplier or not mentions_invoice:
        return None
    if any(word in msg for word in ["biggest", "largest", "highest", "top", "amount", "value", "total", "اكبر", "أكبر"]):
        return "total", "past year" in msg or "last year" in msg or "سنة" in msg
    if any(word in msg for word in ["most", "count", "number", "كم", "عدد"]):
        return "count", "past year" in msg or "last year" in msg or "سنة" in msg
    return None


def _detect_highest_salary(message: str) -> bool:
    msg = message.lower()
    mentions_salary = any(
        word in msg
        for word in [
            "salary",
            "salaries",
            "payroll",
            "wage",
            "wages",
            "راتب",
            "راتب",
            "رواتب",
            "الرواتب",
            "مرتب",
        ]
    )
    asks_highest = any(
        word in msg
        for word in [
            "highest",
            "largest",
            "biggest",
            "top",
            "max",
            "maximum",
            "اعلى",
            "أعلى",
            "اكبر",
            "أكبر",
        ]
    )
    return mentions_salary and asks_highest


def _detect_company_health_question(message: str) -> bool:
    msg = message.lower()
    mentions_company = any(
        word in msg
        for word in [
            "company",
            "business",
            "organization",
            "الشركة",
            "العمل",
            "المؤسسة",
        ]
    )
    asks_health = any(
        word in msg
        for word in [
            "doing",
            "performing",
            "performance",
            "health",
            "enhance",
            "improve",
            "better",
            "growth",
            "profit",
            "financial",
            "operational",
            "وضع",
            "اداء",
            "أداء",
            "تحسين",
            "نحسن",
            "تطوير",
            "مالي",
            "تشغيلي",
        ]
    )
    return mentions_company and asks_health


def _include_inactive_employees(message: str) -> bool:
    msg = message.lower()
    return any(
        word in msg
        for word in [
            "inactive",
            "disabled",
            "left employees",
            "former employee",
            "former employees",
            "all employees",
            "غير نشط",
            "غير نشطين",
            "الموظفين السابقين",
            "كل الموظفين",
            "جميع الموظفين",
        ]
    )


def _detect_documentation_question(message: str) -> bool:
    msg = message.lower().strip()
    asks_explanation = any(
        phrase in msg
        for phrase in [
            "what is",
            "what are",
            "what do",
            "what does",
            "how does",
            "how do",
            "explain",
            "meaning",
            "mean in",
            "documentation",
            "docs",
            "ما هو",
            "ما هي",
            "ما معنى",
            "اشرح",
            "شرح",
            "كيف يعمل",
        ]
    )
    asks_data = any(
        word in msg
        for word in [
            "latest",
            "last",
            "newest",
            "recent",
            "list",
            "show",
            "top",
            "highest",
            "biggest",
            "most",
            "total",
            "count",
            "اعلى",
            "أعلى",
            "اخر",
            "آخر",
            "اعرض",
            "كم",
            "عدد",
            "إجمالي",
        ]
    )
    return asks_explanation and not asks_data


async def _employee_status_map(client: ERPNextClient) -> dict[str, dict]:
    try:
        employees = await client.get_list(
            "Employee",
            fields=["name", "employee", "employee_name", "status"],
            limit=10000,
        )
    except ERPNextClientError:
        return {}

    status_by_key: dict[str, dict] = {}
    for employee in employees:
        keys = [
            employee.get("name"),
            employee.get("employee"),
            employee.get("employee_name"),
        ]
        for key in keys:
            if key:
                status_by_key[str(key)] = employee
    return status_by_key


async def _filter_employee_rows_by_status(
    client: ERPNextClient,
    rows: list[dict],
    *,
    include_inactive: bool,
) -> tuple[list[dict], dict]:
    status_by_key = await _employee_status_map(client)
    if not status_by_key:
        return rows, {
            "employee_status_filter": "not_applied",
            "employee_status_filter_reason": "Employee status could not be read with the current user's permissions.",
            "inactive_rows_excluded": 0,
        }

    filtered: list[dict] = []
    inactive_rows = 0
    for row in rows:
        employee_key = row.get("employee") or row.get("employee_name")
        employee = status_by_key.get(str(employee_key)) if employee_key else None
        status = (employee or {}).get("status")
        row["employee_status"] = status or "Unknown"
        if include_inactive or status == "Active":
            filtered.append(row)
        else:
            inactive_rows += 1

    return filtered, {
        "employee_status_filter": "all_employees" if include_inactive else "active_only",
        "inactive_rows_excluded": inactive_rows,
    }


def _top_salary_per_employee(rows: list[dict], metric: str, limit: int = 5) -> list[dict]:
    best_by_employee: dict[str, dict] = {}
    for row in rows:
        employee_key = row.get("employee") or row.get("employee_name") or row.get("name")
        if not employee_key:
            continue
        current = best_by_employee.get(employee_key)
        if current is None or float(row.get(metric) or 0) > float(current.get(metric) or 0):
            best_by_employee[employee_key] = row
    return sorted(
        best_by_employee.values(),
        key=lambda item: float(item.get(metric) or 0),
        reverse=True,
    )[:limit]


async def _fetch_highest_salary(
    client: ERPNextClient, *, include_inactive: bool = False
) -> tuple[str, list[dict], dict]:
    salary_slip_fields = [
        "name",
        "employee",
        "employee_name",
        "company",
        "start_date",
        "end_date",
        "posting_date",
        "gross_pay",
        "net_pay",
        "rounded_total",
        "total_deduction",
        "currency",
        "status",
        "docstatus",
    ]
    salary_slip_filters = [["docstatus", "!=", 2]]
    try:
        rows = await client.get_list(
            "Salary Slip",
            fields=salary_slip_fields,
            filters=salary_slip_filters,
            limit=1000,
            order_by="gross_pay desc",
        )
        filtered_rows, employee_status_info = await _filter_employee_rows_by_status(
            client, rows, include_inactive=include_inactive
        )
        top_rows = _top_salary_per_employee(filtered_rows, "gross_pay")
        return (
            "Salary Slip",
            top_rows,
            {
                "source": "ERPNext REST API",
                "doctype": "Salary Slip",
                "fields": salary_slip_fields,
                "filters": salary_slip_filters,
                "limit": 1000,
                "order_by": "gross_pay desc",
                "metric": "gross_pay",
                "row_count": len(top_rows),
                "salary_rows_read": len(rows),
                "salary_rows_after_employee_filter": len(filtered_rows),
                **employee_status_info,
            },
        )
    except ERPNextClientError as salary_slip_error:
        fallback_fields = [
            "name",
            "employee",
            "employee_name",
            "company",
            "salary_structure",
            "base",
            "from_date",
            "docstatus",
        ]
        fallback_filters = [["docstatus", "!=", 2]]
        try:
            rows = await client.get_list(
                "Salary Structure Assignment",
                fields=fallback_fields,
                filters=fallback_filters,
                limit=1000,
                order_by="base desc",
            )
            filtered_rows, employee_status_info = await _filter_employee_rows_by_status(
                client, rows, include_inactive=include_inactive
            )
            top_rows = _top_salary_per_employee(filtered_rows, "base")
            return (
                "Salary Structure Assignment",
                top_rows,
                {
                    "source": "ERPNext REST API",
                    "doctype": "Salary Structure Assignment",
                    "fields": fallback_fields,
                    "filters": fallback_filters,
                    "limit": 1000,
                    "order_by": "base desc",
                    "metric": "base",
                    "row_count": len(top_rows),
                    "salary_rows_read": len(rows),
                    "salary_rows_after_employee_filter": len(filtered_rows),
                    "fallback_reason": salary_slip_error.detail,
                    **employee_status_info,
                },
            )
        except ERPNextClientError as fallback_error:
            raise ERPNextClientError(
                "Could not read salary data from ERPNext.",
                detail=(
                    "Salary Slip read failed: "
                    f"{salary_slip_error.detail}. Salary Structure Assignment read failed: {fallback_error.detail}"
                ),
            ) from fallback_error


def _format_highest_salary_answer(
    doctype: str,
    rows: list[dict],
    query_info: dict,
    site_name: str | None,
    language: str,
) -> str:
    if language == "ar":
        lines = ["## أعلى راتب", _source_line(site_name, language, len(rows))]
        if not rows:
            lines.append("لم أجد بيانات رواتب متاحة ضمن صلاحيات المستخدم الحالي.")
            return "\n".join(lines)
        metric_label = "إجمالي الراتب" if query_info["metric"] == "gross_pay" else "الراتب الأساسي"
        lines.append(
            f"تم تحليل `{query_info.get('salary_rows_read', len(rows))}` سجل راتب وترتيب الموظفين حسب **{metric_label}**."
        )
        if query_info.get("employee_status_filter") == "active_only":
            lines.append(
                f"تم استبعاد الموظفين غير النشطين افتراضياً (`{query_info.get('inactive_rows_excluded', 0)}` سجل)."
            )
        elif query_info.get("employee_status_filter") == "all_employees":
            lines.append("تم تضمين الموظفين النشطين وغير النشطين لأن السؤال طلب ذلك.")
        elif query_info.get("employee_status_filter") == "not_applied":
            lines.append("تنبيه: لم أتمكن من التحقق من حالة الموظفين بسبب صلاحيات قراءة Employee.")
    else:
        lines = ["## Highest Salary", _source_line(site_name, language, len(rows))]
        if not rows:
            lines.append("No salary records were available with the current user's permissions.")
            return "\n".join(lines)
        metric_label = "gross salary" if query_info["metric"] == "gross_pay" else "base salary"
        lines.append(
            f"Analyzed `{query_info.get('salary_rows_read', len(rows))}` salary record(s) and ranked employees by **{metric_label}**."
        )
        if query_info.get("employee_status_filter") == "active_only":
            lines.append(
                f"Inactive employees were excluded by default (`{query_info.get('inactive_rows_excluded', 0)}` row(s))."
            )
        elif query_info.get("employee_status_filter") == "all_employees":
            lines.append("Active and inactive employees were included because the question requested it.")
        elif query_info.get("employee_status_filter") == "not_applied":
            lines.append("Note: I could not verify employee status because Employee read permission was unavailable.")

    top = rows[0]
    employee = top.get("employee_name") or top.get("employee") or top.get("name")
    metric_value = _format_business_value(query_info["metric"], top.get(query_info["metric"]))
    currency = top.get("currency") or ""
    if language == "ar":
        lines.append(f"أعلى راتب ظاهر هو **{employee}** بقيمة **{metric_value} {currency}**.")
        lines.append("")
    else:
        lines.append(f"The highest visible salary is **{employee}** at **{metric_value} {currency}**.")
        lines.append("")

    lines.extend(_records_markdown_table(doctype, rows, language))
    return "\n".join(lines)


async def _safe_get_list(
    client: ERPNextClient,
    doctype: str,
    *,
    fields: list[str],
    filters: list | None = None,
    limit: int = 1000,
    order_by: str | None = None,
) -> tuple[list[dict], str | None]:
    try:
        rows = await client.get_list(
            doctype,
            fields=fields,
            filters=filters,
            limit=limit,
            order_by=order_by,
        )
        return rows, None
    except ERPNextClientError as e:
        return [], e.detail


def _sum_amount(rows: list[dict], field: str) -> float:
    total = 0.0
    for row in rows:
        try:
            total += float(row.get(field) or 0)
        except (TypeError, ValueError):
            continue
    return total


def _count_by(rows: list[dict], field: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        key = str(row.get(field) or "Unknown")
        counts[key] = counts.get(key, 0) + 1
    return counts


async def _fetch_company_health(client: ERPNextClient) -> tuple[dict, dict]:
    start_date = (date.today() - timedelta(days=365)).isoformat()
    missing: list[str] = []
    queries: dict[str, dict] = {}

    sales_fields = [
        "name",
        "customer",
        "customer_name",
        "posting_date",
        "grand_total",
        "outstanding_amount",
        "status",
        "currency",
        "docstatus",
    ]
    sales_rows, sales_error = await _safe_get_list(
        client,
        "Sales Invoice",
        fields=sales_fields,
        filters=[["posting_date", ">=", start_date], ["docstatus", "!=", 2]],
        limit=10000,
        order_by="posting_date desc",
    )
    queries["Sales Invoice"] = {"fields": sales_fields, "error": sales_error, "row_count": len(sales_rows)}
    if sales_error:
        missing.append(f"Sales Invoice: {sales_error}")

    purchase_fields = [
        "name",
        "supplier",
        "supplier_name",
        "posting_date",
        "grand_total",
        "outstanding_amount",
        "status",
        "currency",
        "docstatus",
    ]
    purchase_rows, purchase_error = await _safe_get_list(
        client,
        "Purchase Invoice",
        fields=purchase_fields,
        filters=[["posting_date", ">=", start_date], ["docstatus", "!=", 2]],
        limit=10000,
        order_by="posting_date desc",
    )
    queries["Purchase Invoice"] = {"fields": purchase_fields, "error": purchase_error, "row_count": len(purchase_rows)}
    if purchase_error:
        missing.append(f"Purchase Invoice: {purchase_error}")

    project_fields = [
        "name",
        "project_name",
        "status",
        "percent_complete",
        "expected_start_date",
        "expected_end_date",
        "customer",
        "creation",
        "modified",
    ]
    project_rows, project_error = await _safe_get_list(
        client,
        "Project",
        fields=project_fields,
        limit=1000,
        order_by="modified desc",
    )
    queries["Project"] = {"fields": project_fields, "error": project_error, "row_count": len(project_rows)}
    if project_error:
        missing.append(f"Project: {project_error}")

    customer_rows, customer_error = await _safe_get_list(
        client,
        "Customer",
        fields=["name", "customer_name", "creation", "modified"],
        limit=10000,
    )
    queries["Customer"] = {"fields": ["name", "customer_name"], "error": customer_error, "row_count": len(customer_rows)}
    if customer_error:
        missing.append(f"Customer: {customer_error}")

    employee_rows, employee_error = await _safe_get_list(
        client,
        "Employee",
        fields=["name", "employee_name", "status", "department", "designation"],
        limit=10000,
    )
    queries["Employee"] = {
        "fields": ["name", "employee_name", "status", "department", "designation"],
        "error": employee_error,
        "row_count": len(employee_rows),
    }
    if employee_error:
        missing.append(f"Employee: {employee_error}")

    sales_total = _sum_amount(sales_rows, "grand_total")
    sales_outstanding = _sum_amount(sales_rows, "outstanding_amount")
    purchase_total = _sum_amount(purchase_rows, "grand_total")
    purchase_outstanding = _sum_amount(purchase_rows, "outstanding_amount")
    gross_margin_proxy = sales_total - purchase_total
    sales_currency = next((row.get("currency") for row in sales_rows if row.get("currency")), "")
    purchase_currency = next((row.get("currency") for row in purchase_rows if row.get("currency")), sales_currency)
    project_status = _count_by(project_rows, "status")
    employee_status = _count_by(employee_rows, "status")

    metrics = {
        "period_start": start_date,
        "period_end": date.today().isoformat(),
        "sales_invoice_count": len(sales_rows),
        "sales_total": sales_total,
        "sales_outstanding": sales_outstanding,
        "purchase_invoice_count": len(purchase_rows),
        "purchase_total": purchase_total,
        "purchase_outstanding": purchase_outstanding,
        "gross_margin_proxy": gross_margin_proxy,
        "currency": sales_currency or purchase_currency,
        "project_count": len(project_rows),
        "project_status": project_status,
        "customer_count": len(customer_rows),
        "employee_count": len(employee_rows),
        "employee_status": employee_status,
        "missing_or_limited_data": missing,
    }
    return metrics, {"source": "ERPNext REST API", "period_days": 365, "queries": queries}


def _format_money(value: float, currency: str | None = None) -> str:
    suffix = f" {currency}" if currency else ""
    return f"{value:,.2f}{suffix}"


def _format_company_health_answer(metrics: dict, query_info: dict, site_name: str | None, language: str) -> str:
    currency = metrics.get("currency") or ""
    sales_total = float(metrics.get("sales_total") or 0)
    purchase_total = float(metrics.get("purchase_total") or 0)
    margin_proxy = float(metrics.get("gross_margin_proxy") or 0)
    sales_outstanding = float(metrics.get("sales_outstanding") or 0)
    purchase_outstanding = float(metrics.get("purchase_outstanding") or 0)
    receivable_ratio = (sales_outstanding / sales_total) if sales_total else 0
    project_status = metrics.get("project_status") or {}
    open_projects = project_status.get("Open", 0)
    employee_status = metrics.get("employee_status") or {}
    active_employees = employee_status.get("Active", 0)
    missing = metrics.get("missing_or_limited_data") or []

    if language == "ar":
        lines = [
            "## تقييم وضع الشركة",
            _source_line(site_name, language),
            f"اعتمدت على البيانات المتاحة خلال الفترة من `{metrics['period_start']}` إلى `{metrics['period_end']}`.",
            "",
            "### الملخص",
        ]
        if sales_total or purchase_total:
            if margin_proxy > 0:
                lines.append("الشركة تظهر وضعاً مالياً إيجابياً مبدئياً لأن المبيعات أعلى من فواتير المشتريات المتاحة.")
            elif margin_proxy < 0:
                lines.append("هناك ضغط مالي محتمل لأن فواتير المشتريات المتاحة أعلى من المبيعات في البيانات المقروءة.")
            else:
                lines.append("لا يظهر فرق واضح بين المبيعات والمشتريات من البيانات المتاحة.")
        else:
            lines.append("لا توجد بيانات مبيعات/مشتريات كافية لإعطاء حكم مالي قوي.")

        lines.extend(
            [
                "",
                "### مؤشرات مالية",
                f"- المبيعات: **{_format_money(sales_total, currency)}** من `{metrics['sales_invoice_count']}` فاتورة مبيعات.",
                f"- المبالغ غير المحصلة من العملاء: **{_format_money(sales_outstanding, currency)}**.",
                f"- المشتريات/المصاريف من فواتير الموردين: **{_format_money(purchase_total, currency)}** من `{metrics['purchase_invoice_count']}` فاتورة مشتريات.",
                f"- المبالغ المستحقة للموردين: **{_format_money(purchase_outstanding, currency)}**.",
                f"- هامش تقديري مبسط: **{_format_money(margin_proxy, currency)}**.",
                "",
                "### مؤشرات تشغيلية",
                f"- عدد المشاريع المقروءة: `{metrics['project_count']}`.",
                f"- المشاريع المفتوحة: `{open_projects}`.",
                f"- عدد العملاء: `{metrics['customer_count']}`.",
                f"- عدد الموظفين: `{metrics['employee_count']}`، النشطون: `{active_employees}`.",
                "",
                "### رأيي العملي",
            ]
        )
        if receivable_ratio > 0.35:
            lines.append("- أولوية التحسين: التحصيل. نسبة المبالغ غير المحصلة مرتفعة مقارنة بالمبيعات.")
        if purchase_outstanding > sales_outstanding and purchase_outstanding > 0:
            lines.append("- راقب السيولة لأن المستحقات للموردين أعلى من المستحقات لدى العملاء.")
        if open_projects:
            lines.append("- راجع المشاريع المفتوحة وحدد المشاريع المتأخرة أو ضعيفة التقدم لتحسين التنفيذ.")
        if not lines[-1].startswith("-"):
            lines.append("- الوضع يحتاج متابعة دورية عبر لوحة مؤشرات مالية وتشغيلية، لكن لا تظهر إشارة خطر واضحة من البيانات المتاحة فقط.")

        lines.append("")
        lines.append("### لتحسين الشركة")
        lines.extend(
            [
                "- بناء لوحة KPI شهرية: مبيعات، تحصيل، مشتريات، مستحقات، تقدم المشاريع.",
                "- متابعة الفواتير غير المحصلة ووضع خطة تحصيل أسبوعية.",
                "- مراجعة الموردين الأعلى تكلفة والتفاوض على الأسعار أو شروط الدفع.",
                "- تحديث حالات المشاريع ونسب الإنجاز باستمرار حتى تكون التحليلات أدق.",
                "- ربط CRM بالمبيعات لمعرفة مصدر العملاء والفرص التي تحقق أفضل عائد.",
            ]
        )
        if missing:
            lines.append("")
            lines.append("### بيانات ناقصة أو محدودة")
            lines.extend(f"- {item}" for item in missing[:8])
        lines.append("")
        lines.append("ملاحظة: هذا تقييم إداري مبسط من البيانات المتاحة، وليس قائمة مالية مدققة.")
        return "\n".join(lines)

    lines = [
        "## Company Health Check",
        _source_line(site_name, language),
        f"I used available ERP data from `{metrics['period_start']}` to `{metrics['period_end']}`.",
        "",
        "### Summary",
    ]
    if sales_total or purchase_total:
        if margin_proxy > 0:
            lines.append("The company looks financially positive at a high level because available sales exceed purchase invoices.")
        elif margin_proxy < 0:
            lines.append("There may be financial pressure because available purchase invoices exceed sales invoices.")
        else:
            lines.append("Sales and purchase invoices are roughly balanced in the available data.")
    else:
        lines.append("There is not enough sales/purchase data to make a strong financial judgment.")

    lines.extend(
        [
            "",
            "### Financial Signals",
            f"- Sales: **{_format_money(sales_total, currency)}** from `{metrics['sales_invoice_count']}` Sales Invoices.",
            f"- Customer receivables: **{_format_money(sales_outstanding, currency)}**.",
            f"- Purchases/supplier invoices: **{_format_money(purchase_total, currency)}** from `{metrics['purchase_invoice_count']}` Purchase Invoices.",
            f"- Supplier payables: **{_format_money(purchase_outstanding, currency)}**.",
            f"- Simple margin proxy: **{_format_money(margin_proxy, currency)}**.",
            "",
            "### Operational Signals",
            f"- Projects read: `{metrics['project_count']}`.",
            f"- Open projects: `{open_projects}`.",
            f"- Customers: `{metrics['customer_count']}`.",
            f"- Employees: `{metrics['employee_count']}`, active: `{active_employees}`.",
            "",
            "### My Opinion",
        ]
    )
    if receivable_ratio > 0.35:
        lines.append("- The first improvement area is collection: receivables are high compared with sales.")
    if purchase_outstanding > sales_outstanding and purchase_outstanding > 0:
        lines.append("- Watch cash flow because supplier payables are higher than customer receivables.")
    if open_projects:
        lines.append("- Review open projects and identify delayed or low-progress work to improve delivery.")
    if not lines[-1].startswith("-"):
        lines.append("- Based on the available data, there is no single obvious red flag, but the company needs a monthly KPI dashboard.")

    lines.append("")
    lines.append("### Recommended Improvements")
    lines.extend(
        [
            "- Create a monthly KPI dashboard for sales, collections, purchases, payables, project progress, and headcount.",
            "- Follow up customer receivables weekly and define collection owners.",
            "- Review top suppliers and negotiate price/payment terms.",
            "- Keep project status and progress updated so operational analysis is reliable.",
            "- Connect CRM pipeline data to sales so management can see where revenue is coming from.",
        ]
    )
    if missing:
        lines.append("")
        lines.append("### Missing or Limited Data")
        lines.extend(f"- {item}" for item in missing[:8])
    lines.append("")
    lines.append("Note: this is a management health check from available ERP data, not an audited financial statement.")
    return "\n".join(lines)


async def _fetch_supplier_invoice_analytics(client: ERPNextClient, metric: str, past_year: bool) -> tuple[dict, dict, list[dict]]:
    filters = [["docstatus", "!=", 2]]
    date_from = None
    if past_year:
        date_from = (date.today() - timedelta(days=365)).isoformat()
        filters.append(["posting_date", ">=", date_from])

    rows = await client.get_list(
        "Purchase Invoice",
        fields=[
            "name",
            "supplier",
            "supplier_name",
            "posting_date",
            "grand_total",
            "outstanding_amount",
            "status",
            "currency",
            "docstatus",
        ],
        filters=filters,
        limit=10000,
        order_by="posting_date desc",
    )

    suppliers: dict[str, dict] = {}
    for row in rows:
        supplier_key = row.get("supplier") or row.get("supplier_name") or "Unknown Supplier"
        entry = suppliers.setdefault(
            supplier_key,
            {
                "supplier": supplier_key,
                "supplier_name": row.get("supplier_name") or supplier_key,
                "invoice_count": 0,
                "total_amount": 0.0,
                "outstanding_amount": 0.0,
                "currency": row.get("currency"),
                "latest_invoice": row.get("name"),
                "latest_posting_date": row.get("posting_date"),
            },
        )
        entry["invoice_count"] += 1
        entry["total_amount"] += float(row.get("grand_total") or 0)
        entry["outstanding_amount"] += float(row.get("outstanding_amount") or 0)
        if str(row.get("posting_date") or "") > str(entry.get("latest_posting_date") or ""):
            entry["latest_invoice"] = row.get("name")
            entry["latest_posting_date"] = row.get("posting_date")

    sort_key = "invoice_count" if metric == "count" else "total_amount"
    ranked = sorted(suppliers.values(), key=lambda item: item[sort_key], reverse=True)
    top = ranked[:10]
    chart = {
        "chart_type": "bar",
        "title": "Top Suppliers by Purchase Invoice Count" if metric == "count" else "Top Suppliers by Purchase Invoice Value",
        "data": {
            "labels": [item["supplier_name"] for item in top],
            "datasets": [
                {
                    "label": "Invoice Count" if metric == "count" else "Total Purchase Invoice Value",
                    "data": [round(item[sort_key], 2) for item in top],
                }
            ],
        },
    }
    query_info = {
        "source": "ERPNext REST API",
        "doctype": "Purchase Invoice",
        "fields": [
            "name",
            "supplier",
            "supplier_name",
            "posting_date",
            "grand_total",
            "outstanding_amount",
            "status",
            "currency",
            "docstatus",
        ],
        "filters": filters,
        "date_from": date_from,
        "date_to": date.today().isoformat(),
        "metric": metric,
        "invoice_rows_read": len(rows),
        "supplier_count": len(ranked),
    }
    return chart, query_info, top


def _format_supplier_invoice_analytics_answer(
    top: list[dict], query_info: dict, site_name: str | None, language: str
) -> str:
    metric = query_info["metric"]
    if language == "ar":
        lines = [
            "## ملخص الموردين",
            _source_line(site_name, language),
            f"تم تحليل `{query_info['invoice_rows_read']}` فاتورة مشتريات ضمن صلاحيات المستخدم الحالي.",
        ]
        if not top:
            lines.append("لم أجد فواتير مشتريات مطابقة للفترة المطلوبة.")
        else:
            lines.append("أعلى الموردين حسب عدد الفواتير:" if metric == "count" else "أعلى الموردين حسب قيمة الفواتير:")
    else:
        lines = [
            "## Supplier Summary",
            _source_line(site_name, language),
            f"Analyzed `{query_info['invoice_rows_read']}` Purchase Invoices available to the current user.",
        ]
        if not top:
            lines.append("No matching Purchase Invoice records were found for the requested period.")
        else:
            lines.append("Top suppliers by invoice count:" if metric == "count" else "Top suppliers by invoice value:")

    for index, item in enumerate(top, start=1):
        if metric == "count":
            lines.append(
                f"{index}. **{item['supplier_name']}** — `{item['invoice_count']}` invoices, "
                f"total `{item['total_amount']:,.2f}` {item.get('currency') or ''}"
            )
        else:
            lines.append(
                f"{index}. **{item['supplier_name']}** — total `{item['total_amount']:,.2f}` "
                f"{item.get('currency') or ''}, `{item['invoice_count']}` invoices"
            )
    return "\n".join(lines)


def _normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"[^\w\s\u0600-\u06ff]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _doctype_variants(name: str) -> set[str]:
    normalized = _normalize_text(name)
    variants = {normalized, normalized.replace(" ", ""), normalized.replace("-", " ")}
    if normalized.endswith("s"):
        variants.add(normalized[:-1])
    return {v for v in variants if v}


def _metadata_fields_from_payload(payload: dict) -> list[str]:
    fields = ["name"]
    raw_fields = []
    meta = payload.get("meta") if isinstance(payload, dict) else None
    if isinstance(meta, dict):
        raw_fields = meta.get("fields") or meta.get("docs", [{}])[0].get("fields", [])
    elif isinstance(payload, dict):
        raw_fields = payload.get("fields") or []

    preferred_types = {
        "Data",
        "Link",
        "Select",
        "Date",
        "Datetime",
        "Currency",
        "Float",
        "Int",
        "Percent",
        "Check",
        "Small Text",
        "Text",
    }
    for field in raw_fields:
        if not isinstance(field, dict):
            continue
        fieldname = field.get("fieldname")
        fieldtype = field.get("fieldtype")
        if not fieldname or fieldtype not in preferred_types:
            continue
        if fieldname not in fields:
            fields.append(fieldname)
        if len(fields) >= 12:
            break

    for system_field in ["creation", "modified", "owner"]:
        if system_field not in fields:
            fields.append(system_field)
    return fields


def _find_synced_doctype(db: Session, connection_id: int | None, message: str) -> tuple[str, list[str], str] | None:
    if not connection_id:
        return None
    normalized_message = _normalize_text(message)

    for term, doctype in GENERIC_TERM_MAP.items():
        if term in message or _normalize_text(term) in normalized_message:
            row = (
                db.query(MetadataCache)
                .filter_by(connection_id=connection_id, kind="doctype", name=doctype)
                .first()
            )
            if row:
                payload = json.loads(row.payload_json)
                return doctype, _metadata_fields_from_payload(payload), f"Mapped `{term}` to synced DocType `{doctype}`."

    rows = db.query(MetadataCache).filter_by(connection_id=connection_id, kind="doctype").all()
    best: tuple[int, MetadataCache, str] | None = None
    compact_message = normalized_message.replace(" ", "")
    for row in rows:
        variants = _doctype_variants(row.name)
        score = 0
        matched_variant = ""
        for variant in variants:
            if not variant:
                continue
            if variant in normalized_message or variant in compact_message:
                score = max(score, len(variant) + 20)
                matched_variant = variant
            else:
                words = [w for w in variant.split() if len(w) > 2]
                word_hits = sum(1 for word in words if word in normalized_message)
                if word_hits:
                    score = max(score, word_hits * 5)
                    matched_variant = variant
        if score and (best is None or score > best[0]):
            best = (score, row, matched_variant)

    if not best:
        return None
    row = best[1]
    payload = json.loads(row.payload_json)
    return row.name, _metadata_fields_from_payload(payload), f"Matched request text to synced DocType `{row.name}`."


def _generic_limit_and_order(message: str) -> tuple[int, str]:
    msg = message.lower()
    latest = any(word in msg for word in ["latest", "last", "newest", "recent", "اخر", "آخر", "أحدث", "احدث"])
    if latest:
        plural = any(word in msg for word in ["list", "show", "all", "projects", "مشاريع", "المشاريع"])
        return (5 if plural else 1), "creation desc"
    if any(word in msg for word in ["all", "list", "show", "اعرض", "كل"]):
        return 20, "modified desc"
    return 10, "modified desc"


async def _fetch_generic_doctype_records(
    client: ERPNextClient, doctype: str, fields: list[str], message: str
) -> tuple[list[dict], dict]:
    limit, order_by = _generic_limit_and_order(message)
    rows = await client.get_list(doctype, fields=fields, limit=limit, order_by=order_by)
    query_info = {
        "source": "ERPNext REST API",
        "doctype": doctype,
        "fields": fields,
        "limit": limit,
        "order_by": order_by,
        "row_count": len(rows),
    }
    return rows, query_info


def _build_generic_doctype_chart(
    doctype: str, rows: list[dict], site_name: str | None, language: str
) -> tuple[dict, dict] | None:
    if not rows:
        return None

    chart_title = (
        f"{_business_doctype_label(doctype, language)} - Chart View"
        if language != "ar"
        else f"{_business_doctype_label(doctype, language)} - عرض بياني"
    )

    # Attendance/business records are most useful when grouped by status.
    status_values = [str(row.get("status") or "").strip() for row in rows if row.get("status")]
    if status_values:
        status_counts = Counter(status_values)
        labels = list(status_counts.keys())
        values = [status_counts[label] for label in labels]
        chart = {
            "chart_type": "bar",
            "title": chart_title,
            "data": {
                "labels": labels,
                "datasets": [
                    {
                        "label": "Count" if language != "ar" else "العدد",
                        "data": values,
                    }
                ],
            },
        }
        chart_query = {
            "source": "ERPNext REST API",
            "chart_strategy": "group_by_status",
            "doctype": doctype,
            "row_count": len(rows),
            "site": site_name,
        }
        return chart, chart_query

    # Fallback: chart counts by date-like field if status is not available.
    date_fields = ["attendance_date", "posting_date", "transaction_date", "date", "creation"]
    selected_date_field = next((field for field in date_fields if any(row.get(field) for row in rows)), None)
    if not selected_date_field:
        return None
    normalized_dates = []
    for row in rows:
        value = row.get(selected_date_field)
        if value is None:
            continue
        normalized_dates.append(str(value)[:10])
    if not normalized_dates:
        return None
    date_counts = Counter(normalized_dates)
    labels = sorted(date_counts.keys())
    values = [date_counts[label] for label in labels]
    chart = {
        "chart_type": "line",
        "title": chart_title,
        "data": {
            "labels": labels,
            "datasets": [
                {
                    "label": "Records" if language != "ar" else "السجلات",
                    "data": values,
                }
            ],
        },
    }
    chart_query = {
        "source": "ERPNext REST API",
        "chart_strategy": "count_by_date",
        "date_field": selected_date_field,
        "doctype": doctype,
        "row_count": len(rows),
        "site": site_name,
    }
    return chart, chart_query


def _format_generic_records_answer(
    doctype: str,
    rows: list[dict],
    query_info: dict,
    site_name: str | None,
    language: str,
    mapping_note: str,
) -> str:
    label = _business_doctype_label(doctype, language)
    if language == "ar":
        lines = [
            f"## {label}",
            _source_line(site_name, language, len(rows)),
        ]
        if not rows:
            lines.append("لم أجد سجلات مطابقة ضمن صلاحيات المستخدم الحالي.")
        else:
            lines.append("إليك أهم البيانات بشكل مبسط:")
    else:
        lines = [
            f"## {label}",
            _source_line(site_name, language, len(rows)),
        ]
        if not rows:
            lines.append("No matching records were found with the current user's permissions.")
        else:
            lines.append("Here is the key information in a simple view:")

    if rows:
        lines.append("")
        lines.extend(_records_markdown_table(doctype, rows[:20], language))
    return "\n".join(lines)


def _month_labels_for_past_year(today: date | None = None) -> list[str]:
    today = today or date.today()
    first_this_month = today.replace(day=1)
    labels = []
    for offset in range(11, -1, -1):
        year = first_this_month.year
        month = first_this_month.month - offset
        while month <= 0:
            month += 12
            year -= 1
        labels.append(f"{year:04d}-{month:02d}")
    return labels


async def _fetch_income_expense_chart(client: ERPNextClient) -> tuple[dict, dict]:
    labels = _month_labels_for_past_year()
    start_date = f"{labels[0]}-01"
    account_rows = await client.get_list(
        "Account",
        fields=["name", "root_type", "account_type", "account_name"],
        filters=[["root_type", "in", ["Income", "Expense"]]],
        limit=5000,
    )
    account_root_type = {
        row.get("name"): row.get("root_type")
        for row in account_rows
        if row.get("name") and row.get("root_type") in {"Income", "Expense"}
    }

    if not account_root_type:
        raise ERPNextClientError(
            "Could not find permitted Income/Expense accounts.",
            detail="The connected ERPNext user may not have read permission for Account.",
        )

    try:
        gl_rows = await client.get_list(
            "GL Entry",
            fields=["posting_date", "account", "debit", "credit", "company", "voucher_type"],
            filters=[["posting_date", ">=", start_date], ["is_cancelled", "=", 0]],
            limit=10000,
            order_by="posting_date asc",
        )
    except ERPNextClientError:
        gl_rows = await client.get_list(
            "GL Entry",
            fields=["posting_date", "account", "debit", "credit", "company", "voucher_type"],
            filters=[["posting_date", ">=", start_date]],
            limit=10000,
            order_by="posting_date asc",
        )

    income = {label: 0.0 for label in labels}
    expense = {label: 0.0 for label in labels}

    for row in gl_rows:
        posting_date = str(row.get("posting_date") or "")
        month = posting_date[:7]
        if month not in income:
            continue
        root_type = account_root_type.get(row.get("account"))
        debit = float(row.get("debit") or 0)
        credit = float(row.get("credit") or 0)
        if root_type == "Income":
            income[month] += credit - debit
        elif root_type == "Expense":
            expense[month] += debit - credit

    chart = {
        "chart_type": "bar",
        "title": "Monthly Income vs Expenses - Past Year",
        "data": {
            "labels": labels,
            "datasets": [
                {"label": "Income", "data": [round(max(income[label], 0), 2) for label in labels]},
                {"label": "Expenses", "data": [round(max(expense[label], 0), 2) for label in labels]},
            ],
        },
    }
    query_info = {
        "source": "ERPNext REST API",
        "doctypes": ["Account", "GL Entry"],
        "date_from": start_date,
        "date_to": date.today().isoformat(),
        "gl_entries_read": len(gl_rows),
        "income_expense_accounts_read": len(account_root_type),
        "filters": {
            "Account": [["root_type", "in", ["Income", "Expense"]]],
            "GL Entry": [["posting_date", ">=", start_date], ["is_cancelled", "=", 0]],
        },
    }
    return chart, query_info


def _format_income_expense_answer(chart: dict, query_info: dict, site_name: str | None, language: str) -> str:
    datasets = chart["data"]["datasets"]
    income_total = sum(datasets[0]["data"])
    expense_total = sum(datasets[1]["data"])
    if language == "ar":
        return (
            "## ملخص الدخل والمصروفات\n"
            f"{_source_line(site_name, language)}\n\n"
            f"تم تحليل بيانات آخر سنة ضمن صلاحيات المستخدم الحالي.\n\n"
            f"- إجمالي الدخل: `{income_total:,.2f}`\n"
            f"- إجمالي المصروفات: `{expense_total:,.2f}`\n\n"
            "المخطط يوضح الحركة الشهرية للدخل والمصروفات."
        )
    return (
        "## Income vs Expenses\n"
        f"{_source_line(site_name, language)}\n\n"
        "I analyzed the past year of permitted accounting data.\n\n"
        f"- Total income: `{income_total:,.2f}`\n"
        f"- Total expenses: `{expense_total:,.2f}`\n\n"
        "The chart shows monthly income and expenses."
    )


def _compact_doc(doc: dict) -> dict:
    skip = {
        "doctype",
        "idx",
        "docstatus",
        "parent",
        "parentfield",
        "parenttype",
        "amended_from",
        "_user_tags",
        "_comments",
        "_assign",
        "_liked_by",
    }
    compact: dict = {}
    child_rows: dict[str, list] = {}

    for key, value in doc.items():
        if key in skip or value in (None, "", [], {}):
            continue
        if isinstance(value, list):
            rows = []
            for row in value[:10]:
                if isinstance(row, dict):
                    rows.append(
                        {
                            k: v
                            for k, v in row.items()
                            if k not in skip and v not in (None, "", [], {})
                        }
                    )
            if rows:
                child_rows[key] = rows
        elif not isinstance(value, dict):
            compact[key] = value

    if child_rows:
        compact["child_tables"] = child_rows
    return compact


async def _fetch_latest_document(
    client: ERPNextClient, doctype: str, fields: list[str], limit: int = 1
) -> tuple[dict | list[dict] | None, dict]:
    query = {
        "doctype": doctype,
        "fields": fields,
        "limit": limit,
        "order_by": "creation desc",
    }
    rows = await client.get_list(doctype, fields=fields, limit=limit, order_by="creation desc")
    if not rows:
        return None, {**query, "row_count": 0}

    if limit > 1:
        docs = []
        for row in rows:
            name = row.get("name")
            if not name:
                docs.append(row)
                continue
            try:
                docs.append(_compact_doc(await client.get_doc(doctype, name)))
            except ERPNextClientError:
                docs.append(row)
        return docs, {**query, "row_count": len(docs)}

    name = rows[0].get("name")
    if not name:
        return rows[0], {**query, "row_count": 1}

    try:
        doc = await client.get_doc(doctype, name)
        return _compact_doc(doc), {**query, "row_count": 1, "document_name": name}
    except ERPNextClientError:
        return rows[0], {**query, "row_count": 1, "document_name": name}


def _format_latest_answer(
    *,
    doctype: str,
    data: dict | list[dict] | None,
    query_info: dict,
    site_name: str | None,
    language: str,
    mapping_note: str | None = None,
) -> str:
    if not data:
        if language == "ar":
            return f"لم أجد أي سجل في ERPNext لنوع المستند `{doctype}`."
        return f"I could not find any `{doctype}` records in the connected ERPNext site."

    lines = []
    records = data if isinstance(data, list) else [data]
    label = _business_doctype_label(doctype, language)
    if language == "ar":
        lines.append(f"## أحدث {label}")
        lines.append(_source_line(site_name, language, len(records)))
        if len(records) == 1:
            lines.append(_summary_line_for_record(records[0], doctype, language))
        else:
            lines.append("إليك آخر السجلات بشكل مبسط:")
    else:
        lines.append(f"## Latest {label}")
        lines.append(_source_line(site_name, language, len(records)))
        if len(records) == 1:
            lines.append(_summary_line_for_record(records[0], doctype, language))
        else:
            lines.append("Here are the latest records in a simple view:")

    lines.append("")
    if len(records) > 1:
        lines.extend(_records_markdown_table(doctype, records, language))
    else:
        fields = _business_fields_for_doctype(doctype, records)
        for key in fields:
            value = _format_business_value(key, records[0].get(key))
            if value:
                lines.append(f"- **{_business_field_label(key, language)}:** {value}")

    if len(records) == 1:
        child_tables = records[0].get("child_tables")
        if isinstance(child_tables, dict):
            for table_name, rows in list(child_tables.items())[:2]:
                lines.append(f"\n**{_business_field_label(table_name, language)}:**")
                for index, row in enumerate(rows[:3], start=1):
                    row_text = ", ".join(
                        f"{_business_field_label(k, language)}: {_format_business_value(k, v)}"
                        for k, v in list(row.items())[:4]
                        if k not in TECHNICAL_FIELDS and v not in (None, "", [], {})
                    )
                    lines.append(f"{index}. {row_text}")
    return "\n".join(lines)


async def run_chat(
    db: Session,
    chat_id: int,
    user_message: str,
    *,
    connection_id: int | None = None,
    language: str = "en",
) -> ChatRunResponse:
    if _contains_arabic(user_message):
        language = "ar"

    chat = db.query(Chat).filter_by(id=chat_id).first()
    if not chat:
        raise ValueError("Chat not found")

    settings = get_settings_response(db)
    provider = get_provider(settings.ai)
    conn_id = connection_id or settings.active_connection_id or chat.connection_id
    client = None
    connection = None
    if conn_id:
        connection = db.query(ERPConnection).filter_by(id=conn_id).first()
        if connection:
            client = ERPNextClient.from_connection(
                connection.site_url, connection.api_key, connection.api_secret_encrypted
            )

    db.add(Message(chat_id=chat_id, role="user", content=user_message))
    db.commit()

    ai_check = await _ai_intent_check(provider, user_message, language)
    if ai_check.get("language") in {"en", "ar"}:
        language = ai_check["language"]
    analysis_message = _analysis_message(user_message, ai_check)

    ctx = ToolContext(db, client, connection, conn_id, language, chat_id)
    rag_context = retrieve(db, analysis_message, conn_id)

    erp_data = ""
    real_query_info: dict | None = None

    if _detect_documentation_question(analysis_message):
        system = SYSTEM_PROMPT_AR if language == "ar" else SYSTEM_PROMPT_EN
        doc_prompt = (
            f"{system}\n\n"
            "The user is asking for documentation or explanation, not live ERP records. "
            "Answer from the documentation context below. Keep it concise, practical, and business-friendly. "
            "If the documentation context is insufficient, say what is missing.\n\n"
            f"Documentation Context:\n{rag_context}"
        )
        assistant_text = await provider.chat(
            [
                {"role": "system", "content": doc_prompt},
                {"role": "user", "content": user_message},
            ],
            temperature=settings.ai.temperature,
            max_tokens=settings.ai.max_tokens,
        )
        cleaned, chart_specs = _parse_chart_blocks(assistant_text)
        assistant_msg = Message(chat_id=chat_id, role="assistant", content=cleaned)
        db.add(assistant_msg)
        db.commit()
        db.refresh(assistant_msg)

        db.add(
            GeneratedQuery(
                message_id=assistant_msg.id,
                query_type="documentation_rag",
                payload_json=json.dumps(
                    {"source": "static documentation", "context_preview": rag_context[:2000]},
                    default=str,
                ),
            )
        )
        db.commit()

        chat.updated_at = datetime.utcnow()
        if not chat.title or chat.title == "New Chat":
            chat.title = user_message[:80]
        db.commit()

        await log_event_async(
            db,
            "chat_response",
            connection_id=conn_id,
            chat_id=chat_id,
            user_label=connection.erp_user if connection else None,
            prompt=user_message,
            response=cleaned,
            payload={"source": "static documentation"},
        )

        msg_resp = MessageResponse(
            id=assistant_msg.id,
            chat_id=chat_id,
            role="assistant",
            content=cleaned,
            metadata_json=None,
            created_at=assistant_msg.created_at,
            charts=chart_specs,
            queries=[{"source": "static documentation"}],
        )
        return ChatRunResponse(message=msg_resp, charts=[])

    if client and _detect_highest_salary(analysis_message):
        try:
            doctype, rows, query_info = await _fetch_highest_salary(
                client,
                include_inactive=_include_inactive_employees(analysis_message),
            )
            cleaned = _format_highest_salary_answer(
                doctype,
                rows,
                query_info,
                connection.site_name if connection else None,
                language,
            )
            assistant_msg = Message(chat_id=chat_id, role="assistant", content=cleaned)
            db.add(assistant_msg)
            db.commit()
            db.refresh(assistant_msg)

            db.add(
                GeneratedQuery(
                    message_id=assistant_msg.id,
                    query_type="erp_highest_salary",
                    payload_json=json.dumps(
                        {
                            "query": query_info,
                            "result_preview": rows,
                        },
                        default=str,
                    ),
                )
            )
            db.commit()

            chat.updated_at = datetime.utcnow()
            if not chat.title or chat.title == "New Chat":
                chat.title = user_message[:80]
            db.commit()

            await log_event_async(
                db,
                "chat_response",
                connection_id=conn_id,
                chat_id=chat_id,
                user_label=connection.erp_user if connection else None,
                prompt=user_message,
                response=cleaned,
                payload={"query": query_info, "source": "ERPNext REST API"},
            )

            msg_resp = MessageResponse(
                id=assistant_msg.id,
                chat_id=chat_id,
                role="assistant",
                content=cleaned,
                metadata_json=None,
                created_at=assistant_msg.created_at,
                charts=[],
                queries=[{"query": query_info, "result": rows}],
            )
            return ChatRunResponse(message=msg_resp, charts=[])
        except ERPNextClientError as e:
            erp_data = json.dumps(
                {
                    "error": "ERPNext salary read failed",
                    "message": str(e),
                    "detail": e.detail,
                    "required_doctypes": ["Salary Slip", "Salary Structure Assignment"],
                },
                default=str,
            )

    if client and _detect_company_health_question(analysis_message):
        metrics, query_info = await _fetch_company_health(client)
        cleaned = _format_company_health_answer(
            metrics,
            query_info,
            connection.site_name if connection else None,
            language,
        )
        assistant_msg = Message(chat_id=chat_id, role="assistant", content=cleaned)
        db.add(assistant_msg)
        db.commit()
        db.refresh(assistant_msg)

        db.add(
            GeneratedQuery(
                message_id=assistant_msg.id,
                query_type="erp_company_health",
                payload_json=json.dumps(
                    {"query": query_info, "metrics": metrics},
                    default=str,
                ),
            )
        )
        db.commit()

        chat.updated_at = datetime.utcnow()
        if not chat.title or chat.title == "New Chat":
            chat.title = user_message[:80]
        db.commit()

        await log_event_async(
            db,
            "chat_response",
            connection_id=conn_id,
            chat_id=chat_id,
            user_label=connection.erp_user if connection else None,
            prompt=user_message,
            response=cleaned,
            payload={"query": query_info, "source": "ERPNext REST API"},
        )

        msg_resp = MessageResponse(
            id=assistant_msg.id,
            chat_id=chat_id,
            role="assistant",
            content=cleaned,
            metadata_json=None,
            created_at=assistant_msg.created_at,
            charts=[],
            queries=[{"query": query_info, "metrics": metrics}],
        )
        return ChatRunResponse(message=msg_resp, charts=[])

    if client and _detect_income_expense_chart(analysis_message):
        try:
            chart_payload, query_info = await _fetch_income_expense_chart(client)
            cleaned = _format_income_expense_answer(
                chart_payload,
                query_info,
                connection.site_name if connection else None,
                language,
            )
            assistant_msg = Message(chat_id=chat_id, role="assistant", content=cleaned)
            db.add(assistant_msg)
            db.commit()
            db.refresh(assistant_msg)

            db.add(
                GeneratedChart(
                    message_id=assistant_msg.id,
                    chart_type=chart_payload["chart_type"],
                    title=chart_payload["title"],
                    payload_json=json.dumps(chart_payload, default=str),
                )
            )
            db.add(
                GeneratedQuery(
                    message_id=assistant_msg.id,
                    query_type="erp_income_expense_chart",
                    payload_json=json.dumps(query_info, default=str),
                )
            )
            db.commit()

            chat.updated_at = datetime.utcnow()
            if not chat.title or chat.title == "New Chat":
                chat.title = user_message[:80]
            db.commit()

            await log_event_async(
                db,
                "chat_response",
                connection_id=conn_id,
                chat_id=chat_id,
                user_label=connection.erp_user if connection else None,
                prompt=user_message,
                response=cleaned,
                payload={"query": query_info, "source": "ERPNext REST API"},
            )

            chart_model = ChartPayload(**chart_payload)
            msg_resp = MessageResponse(
                id=assistant_msg.id,
                chat_id=chat_id,
                role="assistant",
                content=cleaned,
                metadata_json=None,
                created_at=assistant_msg.created_at,
                charts=[chart_model.model_dump()],
                queries=[query_info],
            )
            return ChatRunResponse(message=msg_resp, charts=[chart_model])
        except ERPNextClientError as e:
            erp_data = json.dumps(
                {
                    "error": "ERPNext finance chart read failed",
                    "message": str(e),
                    "detail": e.detail,
                    "required_doctypes": ["Account", "GL Entry"],
                },
                default=str,
            )

    supplier_invoice_metric = _detect_supplier_invoice_analytics(analysis_message)
    if client and supplier_invoice_metric:
        metric, past_year = supplier_invoice_metric
        try:
            chart_payload, query_info, top_suppliers = await _fetch_supplier_invoice_analytics(
                client, metric, past_year
            )
            cleaned = _format_supplier_invoice_analytics_answer(
                top_suppliers,
                query_info,
                connection.site_name if connection else None,
                language,
            )
            assistant_msg = Message(chat_id=chat_id, role="assistant", content=cleaned)
            db.add(assistant_msg)
            db.commit()
            db.refresh(assistant_msg)

            db.add(
                GeneratedChart(
                    message_id=assistant_msg.id,
                    chart_type=chart_payload["chart_type"],
                    title=chart_payload["title"],
                    payload_json=json.dumps(chart_payload, default=str),
                )
            )
            db.add(
                GeneratedQuery(
                    message_id=assistant_msg.id,
                    query_type="erp_supplier_invoice_analytics",
                    payload_json=json.dumps(
                        {"query": query_info, "top_suppliers": top_suppliers},
                        default=str,
                    ),
                )
            )
            db.commit()

            chat.updated_at = datetime.utcnow()
            if not chat.title or chat.title == "New Chat":
                chat.title = user_message[:80]
            db.commit()

            await log_event_async(
                db,
                "chat_response",
                connection_id=conn_id,
                chat_id=chat_id,
                user_label=connection.erp_user if connection else None,
                prompt=user_message,
                response=cleaned,
                payload={"query": query_info, "source": "ERPNext REST API"},
            )

            chart_model = ChartPayload(**chart_payload)
            msg_resp = MessageResponse(
                id=assistant_msg.id,
                chat_id=chat_id,
                role="assistant",
                content=cleaned,
                metadata_json=None,
                created_at=assistant_msg.created_at,
                charts=[chart_model.model_dump()],
                queries=[{"query": query_info, "top_suppliers": top_suppliers}],
            )
            return ChatRunResponse(message=msg_resp, charts=[chart_model])
        except ERPNextClientError as e:
            erp_data = json.dumps(
                {
                    "error": "ERPNext supplier invoice analytics read failed",
                    "message": str(e),
                    "detail": e.detail,
                    "required_doctype": "Purchase Invoice",
                },
                default=str,
            )

    latest_intent = _detect_latest_doctype(analysis_message)
    if client and latest_intent:
        doctype, fields, limit, mapping_note = latest_intent
        try:
            latest_doc, query_info = await _fetch_latest_document(client, doctype, fields, limit)
            real_query_info = query_info
            cleaned = _format_latest_answer(
                doctype=doctype,
                data=latest_doc,
                query_info=query_info,
                site_name=connection.site_name if connection else None,
                language=language,
                mapping_note=mapping_note,
            )
            assistant_msg = Message(chat_id=chat_id, role="assistant", content=cleaned)
            db.add(assistant_msg)
            db.commit()
            db.refresh(assistant_msg)

            db.add(
                GeneratedQuery(
                    message_id=assistant_msg.id,
                    query_type="erp_latest_document",
                    payload_json=json.dumps(
                        {
                            "query": query_info,
                            "result": latest_doc,
                            "source": "ERPNext REST API",
                            "mapping_note": mapping_note,
                        },
                        default=str,
                    ),
                )
            )
            db.commit()

            chat.updated_at = datetime.utcnow()
            if not chat.title or chat.title == "New Chat":
                chat.title = user_message[:80]
            db.commit()

            await log_event_async(
                db,
                "chat_response",
                connection_id=conn_id,
                chat_id=chat_id,
                user_label=connection.erp_user if connection else None,
                prompt=user_message,
                response=cleaned,
                payload={"query": query_info, "source": "ERPNext REST API", "mapping_note": mapping_note},
            )

            msg_resp = MessageResponse(
                id=assistant_msg.id,
                chat_id=chat_id,
                role="assistant",
                content=cleaned,
                metadata_json=None,
                created_at=assistant_msg.created_at,
                charts=[],
                queries=[{"query": query_info, "result": latest_doc, "mapping_note": mapping_note}],
            )
            return ChatRunResponse(message=msg_resp, charts=[])
        except ERPNextClientError as e:
            erp_data = json.dumps(
                {
                    "error": "ERPNext read failed",
                    "message": str(e),
                    "detail": e.detail,
                    "intent": {"doctype": doctype, "fields": fields, "limit": limit},
                },
                default=str,
            )

    if client:
        generic_match = _find_synced_doctype(db, conn_id, analysis_message)
        if generic_match:
            doctype, fields, mapping_note = generic_match
            try:
                rows, query_info = await _fetch_generic_doctype_records(
                    client, doctype, fields, analysis_message
                )
                chart_requested = _detect_chart_request(analysis_message) or bool(ai_check.get("chart_requested"))
                chart_payload = None
                chart_query = None
                if chart_requested:
                    chart_result = _build_generic_doctype_chart(
                        doctype,
                        rows,
                        connection.site_name if connection else None,
                        language,
                    )
                    if chart_result:
                        chart_payload, chart_query = chart_result
                cleaned = _format_generic_records_answer(
                    doctype,
                    rows,
                    query_info,
                    connection.site_name if connection else None,
                    language,
                    mapping_note,
                )
                assistant_msg = Message(chat_id=chat_id, role="assistant", content=cleaned)
                db.add(assistant_msg)
                db.commit()
                db.refresh(assistant_msg)

                if chart_payload:
                    db.add(
                        GeneratedChart(
                            message_id=assistant_msg.id,
                            chart_type=chart_payload["chart_type"],
                            title=chart_payload["title"],
                            payload_json=json.dumps(chart_payload, default=str),
                        )
                    )
                db.add(
                    GeneratedQuery(
                        message_id=assistant_msg.id,
                        query_type="erp_generic_doctype_query",
                        payload_json=json.dumps(
                            {
                                "query": query_info,
                                "result_preview": rows[:20],
                                "mapping_note": mapping_note,
                                "chart": chart_query,
                            },
                            default=str,
                        ),
                    )
                )
                db.commit()

                chat.updated_at = datetime.utcnow()
                if not chat.title or chat.title == "New Chat":
                    chat.title = user_message[:80]
                db.commit()

                await log_event_async(
                    db,
                    "chat_response",
                    connection_id=conn_id,
                    chat_id=chat_id,
                    user_label=connection.erp_user if connection else None,
                    prompt=user_message,
                    response=cleaned,
                    payload={"query": query_info, "source": "ERPNext REST API", "mapping_note": mapping_note},
                )

                chart_model = ChartPayload(**chart_payload) if chart_payload else None
                msg_resp = MessageResponse(
                    id=assistant_msg.id,
                    chat_id=chat_id,
                    role="assistant",
                    content=cleaned,
                    metadata_json=None,
                    created_at=assistant_msg.created_at,
                    charts=[chart_model.model_dump()] if chart_model else [],
                    queries=[
                        {
                            "query": query_info,
                            "result": rows,
                            "mapping_note": mapping_note,
                            "chart": chart_query,
                        }
                    ],
                )
                return ChatRunResponse(message=msg_resp, charts=[chart_model] if chart_model else [])
            except ERPNextClientError as e:
                erp_data = json.dumps(
                    {
                        "error": "ERPNext generic DocType read failed",
                        "message": str(e),
                        "detail": e.detail,
                        "doctype": doctype,
                        "fields": fields,
                    },
                    default=str,
                )

    msg_lower = user_message.lower()
    if client and any(w in msg_lower for w in ["customer", "sales", "invoice", "report", "list", "show", "top"]):
        if "report" in msg_lower:
            try:
                erp_data = await tool_erp_report(ctx, "Sales Analytics", {})
            except Exception:
                pass
        if "customer" in msg_lower or "sales" in msg_lower:
            try:
                erp_data = await tool_erp_query(
                    ctx,
                    "Customer",
                    fields=["name", "customer_name"],
                    limit=10,
                )
            except Exception:
                pass

    system = SYSTEM_PROMPT_AR if language == "ar" else SYSTEM_PROMPT_EN
    history = (
        db.query(Message).filter_by(chat_id=chat_id).order_by(Message.id).all()
    )
    messages = [{"role": "system", "content": system}]
    messages.append(
        {
            "role": "system",
            "content": (
                f"AI Intent Check:\n{json.dumps(ai_check, ensure_ascii=False)}\n\n"
                f"ERP Metadata Context:\n{rag_context}\n\n"
                f"ERP Data (use only this if present; do not fabricate records):\n{erp_data[:6000]}"
            ),
        }
    )
    for m in history[-10:]:
        messages.append({"role": m.role, "content": m.content})

    assistant_text = await provider.chat(
        messages,
        temperature=settings.ai.temperature,
        max_tokens=settings.ai.max_tokens,
    )

    cleaned, chart_specs = _parse_chart_blocks(assistant_text)

    assistant_msg = Message(chat_id=chat_id, role="assistant", content=cleaned)
    db.add(assistant_msg)
    db.commit()
    db.refresh(assistant_msg)

    charts_out: list[ChartPayload] = []
    for spec in chart_specs:
        chart = GeneratedChart(
            message_id=assistant_msg.id,
            chart_type=spec.get("chart_type", "bar"),
            title=spec.get("title"),
            payload_json=json.dumps(spec),
        )
        db.add(chart)
        charts_out.append(
            ChartPayload(
                chart_type=spec.get("chart_type", "bar"),
                title=spec.get("title"),
                data=spec.get("data") or {
                    "labels": spec.get("labels", []),
                    "datasets": [{"label": spec.get("title", ""), "data": spec.get("values", [])}],
                },
            )
        )

    if erp_data:
        db.add(
            GeneratedQuery(
                message_id=assistant_msg.id,
                query_type="erp_query",
                payload_json=json.dumps({"preview": erp_data[:4000], "query": real_query_info}),
            )
        )

    db.commit()
    chat.updated_at = datetime.utcnow()
    if not chat.title or chat.title == "New Chat":
        chat.title = user_message[:80]
    db.commit()

    await log_event_async(
        db,
        "chat_response",
        connection_id=conn_id,
        chat_id=chat_id,
        user_label=connection.erp_user if connection else None,
        prompt=user_message,
        response=cleaned,
    )

    msg_resp = MessageResponse(
        id=assistant_msg.id,
        chat_id=chat_id,
        role="assistant",
        content=cleaned,
        metadata_json=None,
        created_at=assistant_msg.created_at,
        charts=[c.model_dump() for c in charts_out],
        queries=[],
    )
    return ChatRunResponse(message=msg_resp, charts=charts_out)
