"""Anchored field extraction with exact cents, retained evidence and human review."""

import re
from datetime import date
from pathlib import Path

from .parser import DEFAULT_TIMEOUT, MAX_FILES, read_document

MAX_ITEMS = 100
FIELDS = {
    "Invoice": "invoice_id",
    "Date": "date",
    "Vendor": "vendor",
    "Currency": "currency",
    "Total": "total_cents",
}


def money_cents(value: str) -> int:
    if not re.fullmatch(r"[0-9]{1,10}\.[0-9]{2}", value):
        raise ValueError("money must be unsigned with exactly two decimal places")
    whole, fraction = value.split(".")
    return int(whole) * 100 + int(fraction)


def _field_value(field: str, value: str):
    if field == "invoice_id":
        if not re.fullmatch(r"INV-[A-Z0-9-]{1,30}", value):
            raise ValueError(
                "invoice ID must start INV- and contain bounded uppercase letters/digits"
            )
    elif field == "date":
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("date must use YYYY-MM-DD")
        date.fromisoformat(value)
    elif field == "vendor":
        if not value or len(value) > 100:
            raise ValueError("vendor must contain 1–100 characters")
    elif field == "currency":
        if value not in {"USD", "EUR", "GBP"}:
            raise ValueError("supported two-decimal currencies are USD, EUR and GBP")
    elif field == "total_cents":
        return money_cents(value)
    return value


def extract_pages(pages: list[dict]) -> dict:
    candidates = {field: [] for field in FIELDS.values()}
    item_lines = []
    for page in pages:
        for raw_line in page["text"].splitlines():
            stripped = raw_line.strip()
            header = re.fullmatch(r"(Invoice|Date|Vendor|Currency|Total):\s*(.*)", stripped)
            if header:
                field = FIELDS[header.group(1)]
                candidates[field].append(
                    {"value": header.group(2), "page": page["page"], "text": raw_line}
                )
            elif stripped.startswith("Item:"):
                item_lines.append(
                    {"value": stripped[5:].strip(), "page": page["page"], "text": raw_line}
                )
    issues = []

    def issue(code, field, message):
        issues.append({"code": code, "field": field, "message": message})

    fields = {}
    for field, matches in candidates.items():
        fields[field] = None
        if not matches:
            issue("missing_field", field, "No unambiguous supporting field was found.")
        elif len(matches) > 1:
            issue(
                "ambiguous_field",
                field,
                "Multiple field lines require human review, even if identical.",
            )
        else:
            evidence = matches[0]
            try:
                value = _field_value(field, evidence["value"])
                fields[field] = {"value": value, "page": evidence["page"], "text": evidence["text"]}
            except ValueError as error:
                issue("invalid_field", field, str(error))
    items = []
    if len(item_lines) > MAX_ITEMS:
        return {
            "status": "rejected",
            "fields": {},
            "items": [],
            "issues": [
                {
                    "code": "item_limit",
                    "field": "document",
                    "message": "Invoice exceeds 100 item lines.",
                }
            ],
            "human_review": "Rejected: invoice exceeds the item limit.",
            "page_count": len(pages),
            "candidates": {},
        }
    for position, evidence in enumerate(item_lines):
        row = {
            "description": None,
            "quantity": None,
            "unit_price_cents": None,
            "line_total_cents": None,
            "page": evidence["page"],
            "text": evidence["text"],
        }
        parts = [part.strip() for part in evidence["value"].split("|")]
        if len(parts) != 4:
            issue(
                "invalid_item",
                f"items[{position}]",
                "Item must contain description | quantity | unit price | line total.",
            )
        else:
            description, quantity, unit_price, line_total = parts
            if description and len(description) <= 100:
                row["description"] = description
            else:
                issue(
                    "invalid_item",
                    f"items[{position}].description",
                    "Item description must contain 1–100 characters.",
                )
            if re.fullmatch(r"[0-9]{1,4}", quantity) and 1 <= int(quantity) <= 1000:
                row["quantity"] = int(quantity)
            else:
                issue(
                    "invalid_item",
                    f"items[{position}].quantity",
                    "Quantity must be an integer in [1, 1000].",
                )
            for field, value in [
                ("unit_price_cents", unit_price),
                ("line_total_cents", line_total),
            ]:
                try:
                    row[field] = money_cents(value)
                except ValueError as error:
                    issue("invalid_item", f"items[{position}].{field}", str(error))
            if (
                all(
                    row[field] is not None
                    for field in ("quantity", "unit_price_cents", "line_total_cents")
                )
                and row["quantity"] * row["unit_price_cents"] != row["line_total_cents"]
            ):
                issue(
                    "line_total_mismatch",
                    f"items[{position}]",
                    "Quantity times unit price differs from the declared line total.",
                )
        items.append(row)
    if not items:
        issue("missing_items", "items", "No structured item lines were found.")
    numeric_complete = bool(items) and all(
        all(
            row[field] is not None for field in ("quantity", "unit_price_cents", "line_total_cents")
        )
        for row in items
    )
    declared_sum = sum(row["line_total_cents"] for row in items) if numeric_complete else None
    calculated = (
        sum(row["quantity"] * row["unit_price_cents"] for row in items)
        if numeric_complete
        else None
    )
    if (
        fields["total_cents"] is not None
        and declared_sum is not None
        and fields["total_cents"]["value"] != declared_sum
    ):
        issue(
            "document_total_mismatch",
            "total_cents",
            "Document total differs from the sum of declared line totals.",
        )
    status = "review" if issues else "valid"
    summary = "Validated invoice: all required fields and exact-cent totals reconcile."
    if issues:
        summary = (
            "Human review required: "
            + "; ".join(f"{item['field']}: {item['code']}" for item in issues)
            + "."
        )
    return {
        "status": status,
        "fields": fields,
        "items": items,
        "issues": issues,
        "candidates": candidates,
        "page_count": len(pages),
        "human_review": summary,
        "reconciliation": {
            "declared_line_sum_cents": declared_sum,
            "calculated_total_cents": calculated,
        },
    }


def extract_file(path: Path, timeout: float = DEFAULT_TIMEOUT) -> dict:
    parsed = read_document(path, timeout)
    if "rejection" in parsed:
        rejection = parsed["rejection"]
        result = {
            "status": "rejected",
            "fields": {},
            "items": [],
            "issues": [
                {"code": rejection["code"], "field": "document", "message": rejection["message"]}
            ],
            "human_review": "Rejected: " + rejection["message"],
            "page_count": None,
            "candidates": {},
        }
    else:
        result = extract_pages(parsed["pages"])
    result["source"] = parsed["source"]
    result["worker_cleaned_up"] = parsed["worker_cleaned_up"]
    return result


def extract_files(paths: list[Path], timeout: float = DEFAULT_TIMEOUT) -> list[dict]:
    if not isinstance(paths, list) or not 1 <= len(paths) <= MAX_FILES:
        raise ValueError("supply 1–5 input files per invocation")
    return [extract_file(path, timeout) for path in paths]
