import hashlib
import json
from pathlib import Path

import pytest
from pypdf import PdfReader
from pypdf.errors import PdfReadError

import docintel.fixtures as module
from docintel.fixtures import FIXTURE_PASSWORD, fixture_cases, generate_fixtures


@pytest.fixture(scope="module")
def generated(tmp_path_factory):
    directory = tmp_path_factory.mktemp("fictional-invoices")
    cases = generate_fixtures(directory)
    return directory, {case["id"]: case for case in cases}


def test_frozen_cases_have_independent_literal_labels_and_unique_paths(generated):
    directory, cases = generated
    assert len(cases) == 15
    assert sum(case["expected_status"] == "valid" for case in cases.values()) == 4
    assert sum(case["expected_status"] == "review" for case in cases.values()) == 5
    assert sum(case["expected_status"] == "rejected" for case in cases.values()) == 6
    assert len({case["file"] for case in cases.values()}) == 15
    for case in cases.values():
        path = Path(case["file"])
        assert path.parent == directory
        assert path.is_file()
        assert hashlib.sha256(path.read_bytes()).hexdigest() == case["source_sha256"]
    assert cases["valid-plaintext"]["expected_fields"]["total_cents"] == 1200
    assert cases["valid-born-digital"]["expected_fields"]["total_cents"] == 2975
    assert cases["valid-multipage"]["expected_fields"]["total_cents"] == 2700
    assert cases["missing-vendor"]["expected_fields"]["vendor"] is None
    assert cases["ambiguous-currency"]["expected_fields"]["currency"] is None
    assert cases["invalid-calendar-date"]["expected_fields"]["date"] is None
    assert cases["line-total-mismatch"]["expected_items"][0]["line_total_cents"] == 701
    assert cases["document-total-mismatch"]["expected_fields"]["total_cents"] == 1300


def test_born_digital_documents_contain_the_actual_source_lines(generated):
    _, cases = generated
    for declaration in fixture_cases():
        if declaration["kind"] != "pdf":
            continue
        reader = PdfReader(cases[declaration["id"]]["file"], strict=True)
        assert len(reader.pages) == len(declaration["pages"])
        for page, expected_lines in zip(reader.pages, declaration["pages"], strict=True):
            text = page.extract_text()
            for line in expected_lines:
                assert line in text
    multipage = PdfReader(cases["valid-multipage"]["file"], strict=True)
    assert "Invoice: INV-074-003" in multipage.pages[0].extract_text()
    assert "Invoice:" not in multipage.pages[1].extract_text()
    assert "Item: Label pack | 2 | 2.50 | 5.00" in multipage.pages[1].extract_text()
    assert "Total: 27.00" in multipage.pages[1].extract_text()


def test_plaintext_sources_are_literal_ascii_and_not_generated_from_extractor(generated):
    _, cases = generated
    for declaration in fixture_cases():
        if declaration["kind"] == "text":
            expected = "\n".join(declaration["pages"][0]) + "\n"
            actual = Path(cases[declaration["id"]]["file"]).read_text(encoding="ascii")
            assert actual == expected
    assert "Date: 2026-02-30" in Path(cases["invalid-calendar-date"]["file"]).read_text()


def test_image_only_pdf_has_pixels_and_no_text_layer(generated):
    _, cases = generated
    reader = PdfReader(cases["image-only-pdf"]["file"], strict=True)
    assert len(reader.pages) == 1
    assert reader.pages[0].extract_text().strip() == ""
    assert len(reader.pages[0].images) == 1
    image = reader.pages[0].images[0].image
    assert image.size == (1224, 1584)


def test_encrypted_fixture_uses_actual_aes_256_and_known_synthetic_password(generated):
    _, cases = generated
    reader = PdfReader(cases["encrypted-pdf"]["file"], strict=True)
    assert reader.is_encrypted
    encryption = reader.trailer["/Encrypt"]
    assert encryption["/V"] == 5
    assert encryption["/Length"] == 256
    assert reader.decrypt("incorrect-fictional-password") == 0
    assert reader.decrypt(FIXTURE_PASSWORD) != 0
    assert "Invoice: INV-074-010" in reader.pages[0].extract_text()


def test_malformed_page_limit_and_byte_limit_fixtures_are_real(generated):
    _, cases = generated
    with pytest.raises(PdfReadError):
        PdfReader(cases["malformed-pdf"]["file"], strict=True)
    assert len(PdfReader(cases["page-limit"]["file"], strict=True).pages) == 6
    assert Path(cases["file-size-limit"]["file"]).stat().st_size == 2_000_001
    assert Path(cases["unsupported-extension"]["file"]).suffix == ".bin"


def test_fixture_reader_checks_leave_original_source_bytes_and_mtime_unchanged(generated):
    _, cases = generated
    before = {
        key: (
            Path(case["file"]).stat().st_mtime_ns,
            hashlib.sha256(Path(case["file"]).read_bytes()).hexdigest(),
        )
        for key, case in cases.items()
    }
    for declaration in fixture_cases():
        path = Path(cases[declaration["id"]]["file"])
        if declaration["kind"] == "pdf":
            for page in PdfReader(path, strict=True).pages:
                assert page.extract_text()
        else:
            path.read_bytes()
    after = {
        key: (
            Path(case["file"]).stat().st_mtime_ns,
            hashlib.sha256(Path(case["file"]).read_bytes()).hexdigest(),
        )
        for key, case in cases.items()
    }
    assert after == before


def test_existing_documents_are_never_overwritten(tmp_path):
    document = tmp_path / "personal-file.txt"
    document.write_text("Untouched sentinel; synthetic test only.")
    before = document.stat().st_mtime_ns
    with pytest.raises(ValueError, match="new or empty"):
        generate_fixtures(tmp_path)
    assert document.read_text() == "Untouched sentinel; synthetic test only."
    assert document.stat().st_mtime_ns == before
    assert list(tmp_path.iterdir()) == [document]


def test_regeneration_refuses_nonempty_output_and_preserves_every_fixture(generated):
    directory, cases = generated
    before = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in directory.iterdir()
    }
    with pytest.raises(ValueError, match="new or empty"):
        generate_fixtures(directory)
    assert before == {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in directory.iterdir()
    }
    assert len(cases) == 15


def test_symlink_destinations_and_ancestors_are_rejected_without_side_effects(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    link.symlink_to(real, target_is_directory=True)
    with pytest.raises(ValueError, match="symbolic links"):
        generate_fixtures(link)
    with pytest.raises(ValueError, match="symbolic links"):
        generate_fixtures(link / "child")
    assert list(real.iterdir()) == []


def test_packaged_gold_is_unchanged_when_caller_edits_returned_records():
    first = fixture_cases()
    first[0]["expected_fields"]["total_cents"] = -999
    assert fixture_cases()[0]["expected_fields"]["total_cents"] == 1200
    manifest = json.loads(
        Path(module.__file__).with_name("data").joinpath("cases.json").read_text()
    )
    assert manifest["fixture_password"] == FIXTURE_PASSWORD


@pytest.mark.parametrize("filename", ["../escape.pdf", "/absolute.pdf", ""])
def test_fixture_paths_cannot_escape_output_directory(tmp_path, monkeypatch, filename):
    case = dict(fixture_cases()[0], filename=filename)
    monkeypatch.setattr(module, "fixture_cases", lambda: [case])
    with pytest.raises(ValueError, match="confined"):
        generate_fixtures(tmp_path / "output")
    assert not (tmp_path / "output").exists()


def test_pdf_fixture_bytes_are_reproducible_except_randomized_encryption(tmp_path):
    left = generate_fixtures(tmp_path / "left")
    right = generate_fixtures(tmp_path / "right")
    for first, second in zip(left, right, strict=True):
        assert first["id"] == second["id"]
        assert first["expected_fields"] == second["expected_fields"]
        if first["id"] != "encrypted-pdf":
            assert first["source_sha256"] == second["source_sha256"]
