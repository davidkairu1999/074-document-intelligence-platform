"""Actual generated PDF/plaintext parsing and ground-truth evaluation."""

from .evaluation import evaluate


def run_demo() -> dict:
    report = evaluate()
    selected = []
    for case in report["records"]:
        if case["id"] in {
            "valid-born-digital",
            "valid-multipage",
            "ambiguous-currency",
            "image-only-pdf",
        }:
            actual = case["actual"]
            selected.append(
                {
                    "id": case["id"],
                    "status": actual["status"],
                    "fields": actual["fields"],
                    "items": actual["items"],
                    "page_count": actual["page_count"],
                    "issues": actual["issues"],
                    "human_review": actual["human_review"],
                    "source_bytes_and_mtime_preserved": case["source_bytes_and_mtime_preserved"],
                }
            )
    return {
        "kind": "actual PDF/plaintext parsing; exact cents; independent synthetic ground truth",
        "runtime": report["runtime"],
        "limits": report["limits"],
        "fixture_manifest_sha256": report["fixture_manifest_sha256"],
        "metrics": report["metrics"],
        "examples": selected,
        "observed_evaluation_seconds": report["observed_evaluation_seconds"],
        "cleanup": report["cleanup"],
    }
