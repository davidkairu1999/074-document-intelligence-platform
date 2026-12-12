import json

import pytest

from docintel.__main__ import main
from docintel.evaluation import _provenance_matches_fixture, evaluate
from docintel.extraction import extract_pages
from docintel.fixtures import fixture_cases


def test_actual_evaluation_has_independent_denominators_rejections_and_cleanup(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    report = evaluate()
    assert report["metrics"]["field_accuracy"]["correct"] == 125
    assert report["metrics"]["field_accuracy"]["denominator"] == 125
    assert report["metrics"]["record_accuracy"]["correct"] == 15
    assert report["metrics"]["record_accuracy"]["denominator"] == 15
    assert report["metrics"]["rejection_behavior"] == {
        "true_positive": 6,
        "true_negative": 9,
        "false_positive": 0,
        "false_negative": 0,
    }
    assert report["metrics"]["source_preservation"] == {"preserved": 15, "denominator": 15}
    assert report["cleanup"] == {"temporary_fixtures_removed": True, "all_workers_cleaned_up": True}
    assert not list(tmp_path.iterdir())


def test_provenance_grader_uses_literal_pages_and_rejects_wrong_page():
    declaration = fixture_cases()[0]
    result = extract_pages([{"page": 1, "text": "\n".join(declaration["pages"][0])}])
    assert _provenance_matches_fixture(declaration, result)
    result["fields"]["invoice_id"]["page"] = 2
    assert not _provenance_matches_fixture(declaration, result)


def test_cli_generate_extract_and_reject(tmp_path, capsys):
    directory = tmp_path / "fixtures"
    assert main(["generate", "--output", str(directory)]) == 0
    assert json.loads(capsys.readouterr().out)["cases"] == 15
    assert main(["extract", str(directory / "valid-plaintext.txt")]) == 0
    assert json.loads(capsys.readouterr().out)[0]["status"] == "valid"
    assert main(["extract", str(directory / "missing-vendor.txt")]) == 0
    assert json.loads(capsys.readouterr().out)[0]["status"] == "review"
    assert main(["extract", str(directory / "malformed.pdf")]) == 2
    assert json.loads(capsys.readouterr().out)[0]["status"] == "rejected"
    assert main(["extract", *[str(directory / "valid-plaintext.txt")] * 6]) == 2
    assert "1–5" in capsys.readouterr().err


def test_cli_report_and_demo_routes_without_repeating_runtime(tmp_path, monkeypatch, capsys):
    from docintel import demo, evaluation

    # CLI serialization/dispatch fixture; genuine extraction is verified above.
    report = {"kind": "CLI protocol fixture"}
    monkeypatch.setattr(evaluation, "evaluate", lambda: report)
    output = tmp_path / "report.json"
    assert main(["evaluate", "--output", str(output)]) == 0
    assert json.loads(output.read_text()) == report
    assert json.loads(capsys.readouterr().out) == report
    monkeypatch.setattr(demo, "run_demo", lambda: report)
    assert main(["demo"]) == 0
    assert json.loads(capsys.readouterr().out) == report


def test_help():
    with pytest.raises(SystemExit) as error:
        main(["--help"])
    assert error.value.code == 0
