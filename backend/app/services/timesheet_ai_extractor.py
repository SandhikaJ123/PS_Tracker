import json
import base64
from typing import List, Dict

from app.core.config import settings

EXTRACTION_PROMPT = """You are extracting timesheet/work hours data from a document.

The document may be in any format — it could be a "Project Work Hours Summary", a daily time log, attendance report, or any table of employee hours. Column names will vary across organizations.

IMPORTANT: Documents come in two forms:
1. SUMMARY format — one row per employee with total hours for a period (no per-row date column)
2. DAILY ENTRY format — one row per employee per day, with a Date column for each row

Extract EVERY row that represents an employee's logged hours. For each row, extract:
- employee_code: The employee number/code/ID (look for columns like "Employee Number", "Emp Code", "Employee ID", "Staff ID", etc.)
- employee_name: The employee's name (look for "Employee", "Employee Name", "Name", "Resource", etc.)
- project_code: The project code/identifier (look for "Project Code", "Project", "Project Name", etc.) — preserve exact spacing as shown in the document (e.g., "Citi ADM" not "CitiADM")
- task: The task/phase description if available (look for "Task", "Phase", "Activity", etc.) — null if not present
- billable_hours: Billable hours worked (look for "Task Billable Hours", "Billable Hours", "Hours", "Total Hours", etc.)
- non_billable_hours: Non-billable hours if present (look for "Task Non Billable Hours", "Non Billable", etc.) — 0 if not present
- total_hours: Total hours (look for "Total Hours", "Total", etc.) — if not present, use billable_hours + non_billable_hours
- work_date: The specific date for this entry in YYYY-MM-DD format. For DAILY ENTRY format, use the per-row date. For SUMMARY format, use the period end date from the document header.

IMPORTANT:
- Skip summary/total rows (rows that aggregate multiple employees)
- For DAILY ENTRY format: each row has its own date (e.g. "01-May-2026", "04-May-2026") — use THAT date as work_date. Do NOT aggregate or skip duplicate employees — each day is a separate entry.
- For SUMMARY format: there is no per-row date. Use the period end date from the title/header for all rows.
- If the same employee appears multiple times on different dates, output each as a SEPARATE row.
- Only include rows where hours > 0 (skip zero-hour entries).

Return a JSON array of objects. If you cannot find any data rows, return an empty array.
Only return the JSON array, no other text.

Example output for SUMMARY format (monthly total, one row per employee):
[
  {"employee_code": "76", "employee_name": "Dhinesh Santhanam", "project_code": "ASTRAL", "task": "Support - Offshore", "billable_hours": 128, "non_billable_hours": 0, "total_hours": 128, "work_date": "2026-05-31"}
]

Example output for DAILY ENTRY format (one row per employee per day):
[
  {"employee_code": "US40", "employee_name": "Balaji Murali", "project_code": "CitiADM", "task": "Development", "billable_hours": 8, "non_billable_hours": 0, "total_hours": 8, "work_date": "2026-05-01"},
  {"employee_code": "US40", "employee_name": "Balaji Murali", "project_code": "CitiADM", "task": "Development", "billable_hours": 8, "non_billable_hours": 0, "total_hours": 8, "work_date": "2026-05-04"}
]"""


def extract_timesheet_from_pdf(content: bytes, filename: str) -> List[Dict[str, str]]:
    if not settings.ENABLE_AI_EXTRACTION:
        raise ValueError("AI extraction is disabled. Enable it in .env or upload a CSV/Excel file with standard columns.")

    if settings.OPENAI_API_KEY:
        response_text = _extract_with_openai(content, filename)
    elif settings.ANTHROPIC_API_KEY:
        response_text = _extract_with_anthropic(content, filename)
    else:
        raise ValueError("No AI API key configured. Set OPENAI_API_KEY or ANTHROPIC_API_KEY in .env")

    return _parse_response(response_text)


def extract_timesheet_from_text(text_content: str, filename: str) -> List[Dict[str, str]]:
    """AI extraction for CSV/Excel when headers don't match known aliases."""
    if not settings.ENABLE_AI_EXTRACTION:
        raise ValueError("AI extraction is disabled. Enable it in .env or upload a file with standard column headers.")

    if settings.ANTHROPIC_API_KEY:
        response_text = _extract_text_with_anthropic(text_content, filename)
    elif settings.OPENAI_API_KEY:
        response_text = _extract_text_with_openai(text_content, filename)
    else:
        raise ValueError("No AI API key configured. Set OPENAI_API_KEY or ANTHROPIC_API_KEY in .env")

    return _parse_response(response_text)


def _extract_with_anthropic(content: bytes, filename: str) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    msg_content = [
        {
            "type": "document",
            "source": {
                "type": "base64",
                "media_type": "application/pdf",
                "data": base64.standard_b64encode(content).decode("utf-8"),
            },
        },
        {"type": "text", "text": EXTRACTION_PROMPT},
    ]

    response = client.messages.create(
        model=settings.AI_MODEL or "claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[{"role": "user", "content": msg_content}],
    )
    return response.content[0].text.strip()


def _extract_with_openai(content: bytes, filename: str) -> str:
    from openai import OpenAI

    client = OpenAI(api_key=settings.OPENAI_API_KEY)
    file_b64 = base64.standard_b64encode(content).decode("utf-8")

    messages = [
        {
            "role": "user",
            "content": [
                {
                    "type": "file",
                    "file": {
                        "filename": filename,
                        "file_data": f"data:application/pdf;base64,{file_b64}",
                    },
                },
                {"type": "text", "text": EXTRACTION_PROMPT},
            ],
        }
    ]

    response = client.chat.completions.create(
        model=settings.AI_MODEL or "gpt-4o",
        messages=messages,
        max_tokens=4096,
    )
    return response.choices[0].message.content.strip()


def _parse_response(response_text: str) -> List[Dict[str, str]]:
    if response_text.startswith("```"):
        response_text = response_text.split("\n", 1)[1]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()

    items = json.loads(response_text)
    if not isinstance(items, list):
        return []

    rows = []
    for item in items:
        if not isinstance(item, dict):
            continue
        emp_code = str(item.get("employee_code") or "").strip()
        if not emp_code:
            continue

        total_hours = item.get("total_hours") or item.get("billable_hours") or 0
        work_date = item.get("work_date") or item.get("period_end") or ""

        rows.append({
            "EmployeeCode": emp_code,
            "EmployeeName": str(item.get("employee_name") or "").strip(),
            "WeekEnding": work_date,
            "ProjectCode": str(item.get("project_code") or "").strip(),
            "Hours": str(total_hours),
            "TaskDescription": str(item.get("task") or "").strip() or None,
        })

    return rows


def _extract_text_with_anthropic(text_content: str, filename: str) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    prompt = f"""Here is the content of a timesheet file named "{filename}":\n\n{text_content}\n\n{EXTRACTION_PROMPT}"""

    response = client.messages.create(
        model=settings.AI_MODEL or "claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text.strip()


def _extract_text_with_openai(text_content: str, filename: str) -> str:
    from openai import OpenAI

    client = OpenAI(api_key=settings.OPENAI_API_KEY)

    prompt = f"""Here is the content of a timesheet file named "{filename}":\n\n{text_content}\n\n{EXTRACTION_PROMPT}"""

    response = client.chat.completions.create(
        model=settings.AI_MODEL or "gpt-4o",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=4096,
    )
    return response.choices[0].message.content.strip()
