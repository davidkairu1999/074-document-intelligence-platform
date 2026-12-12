"""Objective extraction measurements against independently literal synthetic ground truth."""

import hashlib
import platform
import tempfile
import time
from importlib import metadata, resources
from pathlib import Path

from .extraction import FIELDS, extract_file
from .fixtures import fixture_cases, generate_fixtures
from .parser import (
    DEFAULT_TIMEOUT,
    MAX_BYTES,
    MAX_CONTENT_BYTES,
    MAX_FILES,
    MAX_PAGES,
    MAX_TEXT_CHARS,
)

ITEM_FIELDS = ("description", "quantity", "unit_price_cents", "line_total_cents")


def source_stamp(path: Path) -> dict:
    return {
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "mtime_ns": path.stat().st_mtime_ns,
    }


def scalar_record(result: dict) -> tuple[dict, list[dict]]:
    fields = {
        name: evidence["value"] if evidence else None for name, evidence in result["fields"].items()
    }
    items = [{name: row[name] for name in ITEM_FIELDS} for row in result["items"]]
    return fields, items


def _provenance_matches_fixture(case: dict, result: dict) -> bool:
    evidence = [entry for entry in result["fields"].values() if entry is not None] + result["items"]
    pages = case.get("pages", [])
    return all(
        1 <= entry["page"] <= len(pages) and entry["text"] in pages[entry["page"] - 1]
        for entry in evidence
    )


def evaluate() -> dict:
    started = time.perf_counter()
    records = []
    field_correct = field_total = record_correct = status_correct = 0
    rejection_counts = {
        "true_positive": 0,
        "false_positive": 0,
        "true_negative": 0,
        "false_negative": 0,
    }
    with tempfile.TemporaryDirectory(prefix="docintel-evaluation-", dir=Path.cwd()) as temporary:
        cases = generate_fixtures(Path(temporary))
        declarations = {case["id"]: case for case in fixture_cases()}
        for case in cases:
            path = Path(case["file"])
            before = source_stamp(path)
            result = extract_file(path)
            after = source_stamp(path)
            unchanged = before == after
            actual_fields, actual_items = scalar_record(result)
            expected_rejected = case["expected_status"] == "rejected"
            actual_rejected = result["status"] == "rejected"
            if expected_rejected:
                key = "true_positive" if actual_rejected else "false_negative"
            else:
                key = "false_positive" if actual_rejected else "true_negative"
            rejection_counts[key] += 1
            matches = result["status"] == case["expected_status"]
            status_correct += matches
            if not expected_rejected:
                for name in FIELDS.values():
                    field_total += 1
                    field_correct += (
                        not actual_rejected
                        and actual_fields.get(name) == case["expected_fields"][name]
                    )
                for position, expected in enumerate(case["expected_items"]):
                    for name in ITEM_FIELDS:
                        field_total += 1
                        field_correct += (
                            position < len(actual_items)
                            and actual_items[position][name] == expected[name]
                        )
            provenance = _provenance_matches_fixture(declarations[case["id"]], result)
            exact = (
                matches
                and actual_fields == case["expected_fields"]
                and actual_items == case["expected_items"]
                and provenance
            )
            record_correct += exact
            records.append(
                {
                    "id": case["id"],
                    "expected_status": case["expected_status"],
                    "expected_fields": case["expected_fields"],
                    "expected_items": case["expected_items"],
                    "actual": result,
                    "exact_record_match": exact,
                    "provenance_matches_source_page": provenance,
                    "source_bytes_and_mtime_preserved": unchanged,
                    "source_before": before,
                    "source_after": after,
                }
            )
    fixture_bytes = resources.files("docintel").joinpath("data/cases.json").read_bytes()
    return {
        "benchmark": "fictional-invoices-v1",
        "fixture_manifest_sha256": hashlib.sha256(fixture_bytes).hexdigest(),
        "runtime": {
            "python": platform.python_version(),
            "pypdf": metadata.version("pypdf"),
            "reportlab": metadata.version("reportlab"),
        },
        "limits": {
            "bytes_per_file": MAX_BYTES,
            "files_per_extract": MAX_FILES,
            "pages_per_pdf": MAX_PAGES,
            "text_characters": MAX_TEXT_CHARS,
            "decoded_content_bytes_per_page": MAX_CONTENT_BYTES,
            "worker_deadline_seconds": DEFAULT_TIMEOUT,
        },
        "metrics": {
            "field_accuracy": {
                "correct": field_correct,
                "denominator": field_total,
                "value": field_correct / field_total if field_total else 0.0,
                "scope": (
                    "five header slots plus four fields per expected item, including expected "
                    "null missing/ambiguous values; rejected fixtures excluded"
                ),
            },
            "record_accuracy": {
                "correct": record_correct,
                "denominator": len(records),
                "value": record_correct / len(records),
                "scope": (
                    "status, all extracted scalar fields/items and source-page provenance "
                    "exactly match independent ground truth"
                ),
            },
            "status_accuracy": {
                "correct": status_correct,
                "denominator": len(records),
                "value": status_correct / len(records),
            },
            "rejection_behavior": rejection_counts,
            "source_preservation": {
                "preserved": sum(record["source_bytes_and_mtime_preserved"] for record in records),
                "denominator": len(records),
            },
            "failed_case_ids": [
                record["id"] for record in records if not record["exact_record_match"]
            ],
        },
        "records": records,
        "observed_evaluation_seconds": time.perf_counter() - started,
        "cleanup": {
            "temporary_fixtures_removed": not Path(temporary).exists(),
            "all_workers_cleaned_up": all(
                record["actual"]["worker_cleaned_up"] for record in records
            ),
        },
    }
