# Verification scope

## Separate evidence categories

- Deterministic software tests cover schema parsing, exact monetary arithmetic, missing/ambiguous fields, reconciliation, input limits and failure handling.
- Actual runtime checks exercise generated PDF bytes through pypdf and actual plaintext through the supported parser, including multi-page provenance, rejection behavior, source preservation and owned-resource cleanup.
- Fixture-quality evaluation compares those actual outputs with independently authored literal expected fields and records. No pretrained model inference is involved.

The release runner records real test counts, statement and branch coverage, Ruff results, dependency consistency, vulnerability audit, source/wheel builds and clean installed-package verification. None is inferred from a successful extraction example.

## Reproduce

After the README installation commands:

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

The installed-wheel verifier checks imports in a clean environment, runs the real synthetic demonstration and removes the environment. Runtime evidence should record any parser subprocess deadline and cleanup separately from Python statement/branch coverage. Audit findings are limited to the recorded dependency inventory and advisory database.

The batch release checkpoint verifies actual public ownership, exact published source SHA, successful matching CI and published files. Personal documentation review, code walkthrough and independent learning remain pending.

## Actual parsing, source preservation and cleanup

The frozen 15-case run matched 125/125 expected field labels, 15/15 exact records and 15/15 statuses, with rejection TP=6, TN=9, FP=0 and FN=0. All source SHA-256/mtime pairs are explicitly retained before and after extraction in [evaluation.json](evaluation.json), and all 15 pairs match. Owned temporary fixtures were removed and all workers cleaned up. [runtime-observation.json](runtime-observation.json) preserves the separate actual demonstration receipt with born-digital, multi-page, ambiguous-currency and image-only examples.

The initial evaluator receipt is preserved as [evaluation-initial.json](evaluation-initial.json); the provenance-metadata lookup correction is explained in [evaluation.md](evaluation.md). The extraction outputs and independent labels did not change.

## Representative PDF visual inspection

The release parent rendered and directly inspected four pages using Poppler pdftoppm 26.11.0: the valid single-page invoice, both pages of the multi-page invoice and the image-only invoice. Text, amounts, continuation and page numbers were legible, with no observed clipping, overlap or missing glyphs. [visual-qa.json](visual-qa.json) records source/render hashes and the exact scope. Project-local Fontconfig/font resources were used; no global font configuration changed. This inspection covers those representative fixtures, not arbitrary layouts; separate tests establish that the image-only PDF lacks a text layer.

## Recorded authoring verification — 2026-12-12 (America/New_York)

The full quality runner passed: Ruff lint and format, pytest, dependency consistency, hash-locked dependency audit, source/wheel builds, and a clean installed-wheel demonstration.

- Tests: 65 collected, 0 failures, 0 errors, 0 skipped.
- Statements: 411/457 (89.93%).
- Branches: 135/162 (83.33%).
- Combined coverage: 88.21%.
- Dependency audit: 45 distributions, 0 known findings at audit time.
- Installed wheel: verified package import from isolated environment; real synthetic demo passed; temporary wheel environment removed.

Machine-readable measurements: [quality.json](quality.json). Actual captured demonstration: [demo.txt](demo.txt). This authoring evidence is distinct from Linux GitHub Actions; the batch release checkpoint records the matching published SHA and successful CI run. Dependency audit coverage does not constitute a complete native-library or container image security assessment. Personal documentation review, code walkthrough and independent practice remain pending.
