# Document Intelligence Platform — Project 074

A local Python CLI extracts structured invoice data from generated fictional born-digital PDFs and plaintext. It records page/text provenance, validates typed fields, reconciles integer-cent totals and identifies records requiring human review. Unsupported or unreadable documents are rejected without inventing fields.

This MVP uses deterministic parsing with pypdf and a documented invoice layout. It does not use an LLM, pretrained model, OCR, cloud document service or commercial API key. Personal documentation review, source walkthrough and independent practice remain pending.

## Install

Use Python 3.12. Dependencies and build/test tools are pinned and hash-locked.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements-dev.txt
.venv/bin/python -m pip install --no-deps --no-build-isolation -e .
.venv/bin/docintel --help
```

pypdf 7.3.1 performs actual PDF text extraction. ReportLab 5.1.3 generates synthetic fixtures; pypdf's crypto extra supports creation of the encrypted rejection fixture. There are no model weights to download. See [architecture and limits](docs/architecture.md) and [fixture methodology](docs/fixtures.md).

## Generate, extract and evaluate

```sh
mkdir -p .scratch
.venv/bin/docintel generate --output .scratch/invoices
.venv/bin/docintel extract .scratch/invoices/valid-plaintext.txt
.venv/bin/docintel evaluate --output .scratch/evaluation.json
.venv/bin/docintel demo
```

Fixture generation requires a new or empty directory. Use the generated filenames returned by `generate` under the selected output directory; `valid-plaintext.txt` is the frozen valid plaintext case. `extract PATH [PATH...]` accepts at most five files and returns structured records with `valid`, `review` or `rejected` status and a human-review summary. `evaluate` exercises the independent generated fixture collection; `--output` writes an explicit report path you intend to replace.

The supported layout is documented in [layout.md](docs/layout.md). Inputs are limited to 2,000,000 bytes, five PDF pages and 50,000 extracted text characters, with a 5-second extraction-worker deadline and a 1,000,000-byte decoded PDF content-stream limit per page. These safeguards do not establish universal adversarial-PDF safety.

## Scope and evidence

Extracted data includes invoice identifier, date, fictional vendor, currency, line descriptions/quantities/unit prices/line totals and the document total. Monetary outputs use integer cents. Each supported value is associated with page and supporting-text evidence. A review flag is distinct from an unreadable-document rejection.

The frozen fixtures include valid plaintext/PDF and multi-page invoices, benign embedded instructions, missing or conflicting fields, invalid dates/totals and unsupported, encrypted, image-only, malformed or over-limit inputs. [Evaluation documentation](docs/evaluation.md) separates field accuracy, record accuracy and rejection behavior; actual failures remain in the recorded results.

Success on this generated layout does not establish general arbitrary-PDF accuracy or security. The parser does not repair source documents or execute document instructions. Image-only PDFs require the reserved OCR extension, which is unimplemented.

## Observed fixture results

The actual 15-case run matched 125/125 field labels and 15/15 exact records/statuses under the declared scoring rules. Results comprise four valid invoices, five correct review outcomes and six correct rejections, with no false/missed rejection. Three field labels intentionally expect null. All 15 source files retained their SHA-256 and modification time, and owned workers/temporary fixtures were cleaned up.

[Evaluation details](docs/evaluation.md) retain all cases and the initial scorer-metadata defect. The corrected provenance lookup did not change any extracted status, field or item. These known-layout synthetic results do not establish general invoice accuracy.

## Verify and learn

```sh
mkdir -p evidence .scratch/build-temp
.venv/bin/ruff check docintel tests scripts
.venv/bin/ruff format --check docintel tests scripts
.venv/bin/pytest --cov=docintel --cov-branch --cov-report=term-missing --cov-report=json:evidence/coverage.json --junitxml=evidence/tests.xml
.venv/bin/python -m pip check
.venv/bin/python -m pip_audit -r requirements-dev.txt --require-hashes --disable-pip --format json --output evidence/tooling-audit.json
TMPDIR="$PWD/.scratch/build-temp" .venv/bin/python -m build --no-isolation
.venv/bin/python scripts/verify_wheel.py
```

[Verification](docs/verification.md) records actual quality, packaging and source-preservation evidence. [The learning guide](docs/learning-guide.md) provides reading, prediction/debugging exercises and interview questions; [the project report](docs/project-report.md) records implementation decisions, limits and résumé evidence.

The reserved independent challenge is to add local OCR for generated scanned fixtures, including review flags and measured comparison with the born-digital baseline. It remains unimplemented.
