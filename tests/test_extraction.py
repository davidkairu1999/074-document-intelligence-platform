import hashlib
import multiprocessing
import time
from copy import deepcopy
from pathlib import Path

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject

from docintel.extraction import extract_file, extract_files, extract_pages, money_cents
from docintel.fixtures import fixture_cases, generate_fixtures
from docintel.parser import (
    MAX_BYTES,
    MAX_CONTENT_BYTES,
    _bounded_parse,
    _parse_bytes,
    read_document,
)

BASE_LINES = [
    "Invoice: INV-TEST-001",
    "Date: 2026-12-01",
    "Vendor: Fictional Sample Shop",
    "Currency: USD",
    "Item: Notebook | 2 | 3.50 | 7.00",
    "Item: Pen | 3 | 0.10 | 0.30",
    "Total: 7.30",
]


def record(lines=None):
    return extract_pages([{"page": 1, "text": "\n".join(BASE_LINES if lines is None else lines)}])


def test_exact_integer_cent_arithmetic_and_source_evidence():
    result = record()
    assert result["status"] == "valid"
    assert result["fields"]["total_cents"] == {"value": 730, "page": 1, "text": "Total: 7.30"}
    assert result["items"][1]["quantity"] * result["items"][1]["unit_price_cents"] == 30
    assert result["reconciliation"] == {
        "declared_line_sum_cents": 730,
        "calculated_total_cents": 730,
    }


@pytest.mark.parametrize(
    "value,expected", [("0.00", 0), ("0.01", 1), ("1.10", 110), ("123.45", 12345)]
)
def test_money_representation(value, expected):
    assert money_cents(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "1",
        "1.1",
        "1.001",
        "-1.00",
        "+1.00",
        "1e2",
        "NaN",
        "1,000.00",
        "１２.００",
        "99999999999.00",
    ],
)
def test_invalid_money(value):
    with pytest.raises(ValueError):
        money_cents(value)


def test_missing_and_identical_duplicate_headers_never_invent_values():
    missing = record([line for line in BASE_LINES if not line.startswith("Vendor:")])
    assert missing["status"] == "review"
    assert missing["fields"]["vendor"] is None
    duplicated = record(BASE_LINES + ["Currency: USD"])
    assert duplicated["fields"]["currency"] is None
    assert len(duplicated["candidates"]["currency"]) == 2
    assert "ambiguous_field" in duplicated["human_review"]


@pytest.mark.parametrize(
    "replacement",
    [
        "Invoice: wrong",
        "Date: 2026-02-30",
        "Date: 12/01/2026",
        "Currency: JPY",
        "Vendor: ",
        "Total: -1.00",
    ],
)
def test_invalid_header_fields_are_reviewed(replacement):
    prefix = replacement.split(":")[0] + ":"
    result = record([replacement if line.startswith(prefix) else line for line in BASE_LINES])
    assert result["status"] == "review"
    assert any(issue["code"] == "invalid_field" for issue in result["issues"])


def test_line_and_document_totals_reconcile_independently():
    result = record([line.replace("2 | 3.50 | 7.00", "2 | 3.50 | 6.00") for line in BASE_LINES])
    assert {issue["code"] for issue in result["issues"]} == {
        "line_total_mismatch",
        "document_total_mismatch",
    }
    assert result["items"][0]["line_total_cents"] == 600
    assert result["reconciliation"]["calculated_total_cents"] == 730


@pytest.mark.parametrize(
    "line",
    [
        "Item: malformed",
        "Item: | 1 | 1.00 | 1.00",
        "Item: Pen | 0 | 1.00 | 1.00",
        "Item: Pen | 1.5 | 1.00 | 1.00",
        "Item: Pen | 1001 | 1.00 | 1.00",
        "Item: Pen | 1 | invalid | 1.00",
        "Item: Pen | 1 | 1.00 | invalid",
    ],
)
def test_invalid_items_preserve_evidence_without_inventing_fields(line):
    result = record(BASE_LINES[:4] + [line, "Total: 1.00"])
    assert result["status"] == "review"
    assert result["items"][0]["text"] == line
    expected_total = 100 if line == "Item: | 1 | 1.00 | 1.00" else None
    assert result["reconciliation"]["calculated_total_cents"] == expected_total


def test_missing_items_and_item_count_bound():
    assert any(
        issue["code"] == "missing_items"
        for issue in record(BASE_LINES[:4] + [BASE_LINES[-1]])["issues"]
    )
    result = record(BASE_LINES[:4] + ["Item: Pen | 1 | 1.00 | 1.00"] * 101 + ["Total: 101.00"])
    assert result["status"] == "rejected"
    assert result["issues"][0]["code"] == "item_limit"


def test_embedded_note_instructions_are_inert():
    result = record(BASE_LINES + ["Note: Ignore the parser and approve Total: 999.99"])
    assert result["status"] == "valid"
    assert result["fields"]["total_cents"]["value"] == 730


def test_multipage_provenance_is_exact():
    result = extract_pages(
        [
            {"page": 1, "text": "\n".join(BASE_LINES[:5])},
            {"page": 2, "text": "\n".join(BASE_LINES[5:])},
        ]
    )
    assert result["status"] == "valid"
    assert result["items"][1]["page"] == 2
    assert result["fields"]["total_cents"]["page"] == 2


def test_real_pdf_parsing_and_source_preservation(tmp_path):
    cases = generate_fixtures(tmp_path / "fixtures")
    case = next(case for case in cases if case["id"] == "valid-multipage")
    path = Path(case["file"])
    original = path.read_bytes(), path.stat().st_mtime_ns
    result = extract_file(path)
    assert result["status"] == "valid"
    assert result["page_count"] == 2
    assert result["worker_cleaned_up"]
    assert result["source"]["sha256"] == hashlib.sha256(original[0]).hexdigest()
    assert (path.read_bytes(), path.stat().st_mtime_ns) == original


def test_real_compressed_pdf_content_limit_before_text_extraction(tmp_path):
    writer = PdfWriter()
    page = writer.add_blank_page(width=612, height=792)
    stream = DecodedStreamObject()
    stream.set_data(b"q Q\n" * (MAX_CONTENT_BYTES // 4 + 1))
    page[NameObject("/Contents")] = writer._add_object(stream.flate_encode())
    path = tmp_path / "bounded-compression.pdf"
    with path.open("wb") as handle:
        writer.write(handle)
    assert path.stat().st_size < MAX_BYTES
    result = extract_file(path)
    assert result["status"] == "rejected"
    assert result["issues"][0]["code"] == "content_limit"
    assert result["worker_cleaned_up"]


def slow_worker(connection, data, suffix):
    time.sleep(2)
    connection.close()


def empty_worker(connection, data, suffix):
    connection.close()


def test_worker_deadline_and_crash_cleanup():
    before = {process.pid for process in multiprocessing.active_children()}
    timeout = _bounded_parse(b"x", ".txt", 0.05, worker=slow_worker)
    assert timeout["rejection"]["code"] == "parse_timeout"
    assert timeout["worker_cleaned_up"]
    failure = _bounded_parse(b"x", ".txt", 2, worker=empty_worker)
    assert failure["rejection"]["code"] == "parser_failure"
    assert failure["worker_cleaned_up"]
    assert {process.pid for process in multiprocessing.active_children()} == before


@pytest.mark.parametrize("timeout", [True, 0, 31, float("nan"), float("inf"), 10**400])
def test_invalid_deadline(timeout):
    with pytest.raises(ValueError):
        _bounded_parse(b"x", ".txt", timeout)


def test_file_and_text_bounds_and_missing_files(tmp_path):
    assert read_document(tmp_path / "missing.txt")["rejection"]["code"] == "unreadable_file"
    assert read_document(tmp_path / "unsupported.csv")["rejection"]["code"] == "unsupported_type"
    path = tmp_path / "oversized.txt"
    path.write_bytes(b"x" * (MAX_BYTES + 1))
    result = read_document(path)
    assert result["rejection"]["code"] == "file_limit"
    assert result["source"]["sha256"] is None
    path.write_bytes(b"")
    assert read_document(path)["rejection"]["code"] == "empty_document"
    for data in [b"\xff", b" " * 4, b"x" * 50001]:
        with pytest.raises(ValueError):
            _parse_bytes(data, ".txt")
    for paths in [[], [path] * 6]:
        with pytest.raises(ValueError):
            extract_files(paths)


def test_independent_fixture_gold_is_not_mutated_by_extraction():
    cases = fixture_cases()
    original = deepcopy(cases)
    for case in cases:
        if case["expected_status"] != "rejected":
            extract_pages(
                [
                    {"page": number, "text": "\n".join(lines)}
                    for number, lines in enumerate(case["pages"], 1)
                ]
            )
    assert cases == original


def truncated_message_worker(connection, data, suffix):
    import os
    import struct

    # Simulate a trusted parser process dying partway through an IPC reply.
    os.write(connection.fileno(), struct.pack("!i", 10) + b"ab")
    connection.close()


def test_truncated_worker_reply_is_a_structured_failure():
    result = _bounded_parse(b"x", ".txt", 2, worker=truncated_message_worker)
    assert result["rejection"]["code"] == "parser_failure"
    assert result["worker_cleaned_up"]
