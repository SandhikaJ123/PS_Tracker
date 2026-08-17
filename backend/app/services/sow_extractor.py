import json
import base64
import mimetypes
from datetime import datetime
from pathlib import Path
from typing import List

from app.core.config import settings

EXTRACTION_PROMPT = """You are extracting structured line item data from a Statement of Work (SOW) document.

SOW documents vary in format. They may contain:
- Only roles/positions (e.g. "Senior Developer", "QA Lead")
- Only person names (e.g. "John Smith", "Priya Sharma")
- Both names and roles (e.g. "John Smith - Senior Developer")

First, identify the currency used in the document (look for currency symbols, codes, or text like "INR", "USD", "EUR", "GBP", "₹", "$", "€", "£").

Then extract EVERY billable resource line from the document. For each line, extract:
- role_name: The role/position title. If the document only has a person's name without a role, set this to the person's name.
- person_name: The person's name if mentioned (null if only a role is listed with no name)
- delivery_type: One of "ONSHORE", "OFFSHORE", or "NEARSHORE" (infer from location, country, or rate level if not explicit)
- rate: The numeric rate value (just the number, no currency symbol)
- rate_unit: One of "HOUR", "DAY", or "MONTH"
- cap_hours: Maximum budgeted hours for this line (null if not specified)
- cap_amount: Maximum budgeted dollar amount for this line (null if not specified)
- effective_from: Start date for this line item in YYYY-MM-DD format (null if not specified)
- effective_to: End date for this line item in YYYY-MM-DD format (null if not specified)

Return a JSON object with "currency" and "lines" fields. Currency should be the 3-letter code (USD, INR, EUR, GBP, etc.).
If you cannot find any line items, return empty lines array.
Only return the JSON object, no other text.

Example output:

{
  "currency": "INR",
  "lines": [
    {"role_name": "Senior Developer", "person_name": null, "delivery_type": "OFFSHORE", "rate": 45.00, "rate_unit": "HOUR", "cap_hours": 2000, "cap_amount": null, "effective_from": "2026-01-01", "effective_to": "2026-12-31"}
  ]
}"""


def extract_line_items_from_file(file_path: str) -> dict:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Document not found: {file_path}")

    try:
        if settings.OPENAI_API_KEY:
            response_text = _extract_with_openai(path)
        elif settings.ANTHROPIC_API_KEY:
            response_text = _extract_with_anthropic(path)
        else:
            raise ValueError("No AI API key configured. Set OPENAI_API_KEY or ANTHROPIC_API_KEY in .env")
    except PermissionError:
        raise ValueError(f"Cannot read file '{path.name}'. Please close it if it's open in another program (PDF reader, browser, etc.)")

    return _parse_response(response_text)


def _extract_with_anthropic(path: Path) -> str:
    import anthropic

    file_bytes = path.read_bytes()
    mime_type = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

    if mime_type == "application/pdf":
        content = [
            {
                "type": "document",
                "source": {
                    "type": "base64",
                    "media_type": "application/pdf",
                    "data": base64.standard_b64encode(file_bytes).decode("utf-8"),
                },
            },
            {"type": "text", "text": EXTRACTION_PROMPT},
        ]
    else:
        text_content = file_bytes.decode("utf-8", errors="replace")
        content = [
            {"type": "text", "text": f"Document content:\n\n{text_content}\n\n{EXTRACTION_PROMPT}"},
        ]

    response = client.messages.create(
        model=settings.AI_MODEL or "claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[{"role": "user", "content": content}],
    )
    # Handle ThinkingBlock and TextBlock
    for block in response.content:
        if hasattr(block, 'text'):
            return block.text.strip()
    return ""


def _extract_with_openai(path: Path) -> str:
    from openai import OpenAI

    file_bytes = path.read_bytes()
    mime_type = mimetypes.guess_type(str(path))[0] or "application/octet-stream"
    client = OpenAI(api_key=settings.OPENAI_API_KEY)

    if mime_type == "application/pdf":
        file_b64 = base64.standard_b64encode(file_bytes).decode("utf-8")
        messages = [
            {
                "role": "user",
                "content": [
                    {
                        "type": "file",
                        "file": {
                            "filename": path.name,
                            "file_data": f"data:application/pdf;base64,{file_b64}",
                        },
                    },
                    {"type": "text", "text": EXTRACTION_PROMPT},
                ],
            }
        ]
    else:
        text_content = file_bytes.decode("utf-8", errors="replace")
        messages = [
            {
                "role": "user",
                "content": f"Document content:\n\n{text_content}\n\n{EXTRACTION_PROMPT}",
            }
        ]

    response = client.chat.completions.create(
        model=settings.AI_MODEL or "gpt-4o",
        messages=messages,
        max_tokens=4096,
    )
    return response.choices[0].message.content.strip()


def _parse_response(response_text: str) -> dict:
    if response_text.startswith("```"):
        response_text = response_text.split("\n", 1)[1]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()

    data = json.loads(response_text)

    # Handle both old format (array) and new format (object with currency and lines)
    if isinstance(data, list):
        # Old format - just lines, no currency
        items = data
        currency = "USD"
    elif isinstance(data, dict) and "lines" in data:
        # New format - object with currency and lines
        items = data.get("lines", [])
        currency = data.get("currency", "USD")
    else:
        return {"currency": "USD", "lines": []}

    valid_items = []
    for item in items:
        if not isinstance(item, dict):
            continue
        if not item.get("role_name") or not item.get("rate"):
            continue
        # Parse dates if present
        effective_from = None
        effective_to = None
        if item.get("effective_from"):
            try:
                effective_from = datetime.strptime(item["effective_from"], "%Y-%m-%d").date()
            except (ValueError, TypeError):
                pass
        if item.get("effective_to"):
            try:
                effective_to = datetime.strptime(item["effective_to"], "%Y-%m-%d").date()
            except (ValueError, TypeError):
                pass

        valid_items.append({
            "role_name": str(item["role_name"]),
            "person_name": str(item["person_name"]) if item.get("person_name") else None,
            "delivery_type": item.get("delivery_type", "OFFSHORE") if item.get("delivery_type") in ("ONSHORE", "OFFSHORE", "NEARSHORE") else "OFFSHORE",
            "rate": float(item["rate"]),
            "rate_unit": item.get("rate_unit", "HOUR") if item.get("rate_unit") in ("HOUR", "DAY", "MONTH") else "HOUR",
            "cap_hours": float(item["cap_hours"]) if item.get("cap_hours") else None,
            "cap_amount": float(item["cap_amount"]) if item.get("cap_amount") else None,
            "effective_from": effective_from,
            "effective_to": effective_to,
        })

    return {"currency": currency, "lines": valid_items}
