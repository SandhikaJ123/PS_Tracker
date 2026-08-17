import csv
import io
import logging
from typing import List, Dict

from app.core.config import settings

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = ["EmployeeCode", "MonthEnding", "ProjectCode", "Hours"]
ALL_COLUMNS = ["EmployeeCode", "MonthEnding", "ProjectCode", "Hours", "TaskDescription"]

COLUMN_ALIASES = {
    "employeecode": "EmployeeCode",
    "employee_code": "EmployeeCode",
    "emp_code": "EmployeeCode",
    "empcode": "EmployeeCode",
    "monthending": "MonthEnding",
    "month_ending": "MonthEnding",
    "weekending": "MonthEnding",
    "week_ending": "MonthEnding",
    "projectcode": "ProjectCode",
    "project_code": "ProjectCode",
    "project": "ProjectCode",
    "hours": "Hours",
    "taskdescription": "TaskDescription",
    "task_description": "TaskDescription",
    "description": "TaskDescription",
    "task": "TaskDescription",
}


def _normalize_header(header: str) -> str:
    return COLUMN_ALIASES.get(header.strip().lower().replace(" ", ""), header.strip())


def _normalize_headers(headers: List[str]) -> List[str]:
    return [_normalize_header(h) for h in headers]


def _can_match_headers(headers: List[str]) -> bool:
    normalized = set(_normalize_header(h) for h in headers)
    missing = set(REQUIRED_COLUMNS) - normalized
    return len(missing) == 0


def parse_timesheet_file(content: bytes, filename: str) -> List[Dict[str, str]]:
    ext = (filename.rsplit(".", 1)[-1] if "." in filename else "").lower()

    if ext == "pdf":
        from app.services.timesheet_ai_extractor import extract_timesheet_from_pdf
        return extract_timesheet_from_pdf(content, filename)

    if ext in ("xls", "xlsx"):
        headers = _peek_excel_headers(content)
    else:
        headers = _peek_csv_headers(content)

    if headers and _can_match_headers(headers):
        if ext in ("xls", "xlsx"):
            return _parse_excel(content)
        return _parse_csv(content)

    # Headers don't match — fall back to AI extraction
    if settings.ENABLE_AI_EXTRACTION:
        logger.info(f"Column headers not recognized in '{filename}', using AI extraction")
        return _extract_with_ai(content, filename, ext)

    # No AI available — raise descriptive error
    if headers:
        normalized = set(_normalize_header(h) for h in headers)
        missing = set(REQUIRED_COLUMNS) - normalized
        raise ValueError(f"Missing required columns: {', '.join(missing)}. Enable AI extraction for auto-detection.")
    raise ValueError("Empty or invalid file")


def _peek_csv_headers(content: bytes) -> List[str]:
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            return []

    reader = csv.reader(io.StringIO(text))
    first_row = next(reader, None)
    return first_row or []


def _peek_excel_headers(content: bytes) -> List[str]:
    import openpyxl

    try:
        wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
        ws = wb.active
        if ws is None:
            return []
        rows_iter = ws.iter_rows(values_only=True)
        header_row = next(rows_iter, None)
        wb.close()
        if not header_row:
            return []
        return [str(h) if h else "" for h in header_row]
    except Exception:
        return []


def _extract_with_ai(content: bytes, filename: str, ext: str) -> List[Dict[str, str]]:
    from app.services.timesheet_ai_extractor import extract_timesheet_from_text

    if ext in ("xls", "xlsx"):
        text_content = _excel_to_text(content)
    else:
        try:
            text_content = content.decode("utf-8")
        except UnicodeDecodeError:
            text_content = content.decode("utf-8-sig")

    return extract_timesheet_from_text(text_content, filename)


def _excel_to_text(content: bytes) -> str:
    import openpyxl

    wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    ws = wb.active
    if ws is None:
        wb.close()
        raise ValueError("Excel file has no active sheet")

    lines = []
    for row in ws.iter_rows(values_only=True):
        cells = [str(c) if c is not None else "" for c in row]
        lines.append(",".join(cells))
    wb.close()
    return "\n".join(lines)


def _parse_csv(content: bytes) -> List[Dict[str, str]]:
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValueError("File must be UTF-8 encoded CSV")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise ValueError("Empty or invalid CSV file")

    normalized_map = {orig: _normalize_header(orig) for orig in reader.fieldnames}

    rows = []
    for row in reader:
        normalized_row = {}
        for orig_key, value in row.items():
            norm_key = normalized_map.get(orig_key, orig_key)
            if norm_key in ALL_COLUMNS:
                normalized_row[norm_key] = value
        rows.append(normalized_row)
    return rows


def _parse_excel(content: bytes) -> List[Dict[str, str]]:
    import openpyxl

    wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    ws = wb.active
    if ws is None:
        raise ValueError("Excel file has no active sheet")

    rows_iter = ws.iter_rows(values_only=True)
    header_row = next(rows_iter, None)
    if not header_row:
        raise ValueError("Empty Excel file")

    headers = _normalize_headers([str(h) if h else "" for h in header_row])

    rows = []
    for row_values in rows_iter:
        if all(v is None for v in row_values):
            continue
        row_dict = {}
        for i, value in enumerate(row_values):
            if i < len(headers) and headers[i] in ALL_COLUMNS:
                row_dict[headers[i]] = str(value) if value is not None else ""
        rows.append(row_dict)

    wb.close()
    return rows


