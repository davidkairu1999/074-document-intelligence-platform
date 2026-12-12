# Independent synthetic fixtures

The fixture generator produces fictional invoice documents and literal expected records. It does not import or call the extractor to derive its expected answers. Ground truth is packaged in `docintel/data/cases.json`; fixture bytes and evaluation outcomes are fingerprinted in the actual verification receipts.

The case contract contains a stable case ID, generated file path, expected status, expected scalar field map and expected item rows. Scalar labels cover invoice identifier, date, fictional vendor, currency and document total in cents. Item labels cover description, quantity, unit price in cents and line total in cents. Invalid, missing or ambiguous scalar values use null. Rejected documents have no invented expected fields or items.

## Case categories

- Valid plaintext, one-page PDF and multi-page PDF invoices.
- Benign instructions embedded in document text, expected to remain inert.
- Missing vendor and conflicting duplicate currency fields.
- Line-total mismatch, document-total mismatch and invalid calendar date.
- Malformed, encrypted, image-only and unsupported file types.
- Excessive page-count and file-byte limits.

ReportLab creates actual PDF page content. The encrypted fixture is created using pypdf with crypto support. Image-only input has no extractable text and does not become an invoice merely because an image resembles one. No real business or personal records are included.

Born-digital and plaintext fixture bytes are deterministic under the pinned generator stack; ReportLab uses invariant mode. The AES-256 encrypted fixture intentionally uses real randomized encryption, so its byte hash can differ across regenerations while its expected rejection remains fixed. Actual source hashes belong to each recorded evaluation run. The published fixture password is synthetic test data used only to generate that rejection case, not a credential for an account or service.

Fixture generation uses a new or empty owned directory and refuses a redirected symbolic-link destination. Evaluation reads the generated files, compares actual extraction with literal labels, and must check source bytes and modification times after processing. The original fixtures and label definitions remain separate from output records.

## Interpretation boundaries

These fixtures test one documented textual invoice layout and selected failure conditions. They do not represent a large independent document collection or estimate accuracy over arbitrary invoice vendors, page geometry, languages, handwritten material or scanned documents. Full-record agreement includes expected review/rejection behavior; it must not be confused with the proportion of invoices accepted without review.

## Frozen inventory

The package contains 15 cases: 4 expected valid, 5 requiring review and 6 requiring rejection. These are expected labels, not claims about observed parser success. [fixture-provenance.json](fixture-provenance.json) records the frozen label hash and inventory.

| Case ID | Generated file | Expected status |
| --- | --- | --- |
| `valid-plaintext` | `valid-plaintext.txt` | `valid` |
| `valid-born-digital` | `valid-born-digital.pdf` | `valid` |
| `valid-multipage` | `valid-multipage.pdf` | `valid` |
| `inert-injection-note` | `inert-injection-note.pdf` | `valid` |
| `missing-vendor` | `missing-vendor.txt` | `review` |
| `ambiguous-currency` | `ambiguous-currency.txt` | `review` |
| `line-total-mismatch` | `line-total-mismatch.pdf` | `review` |
| `document-total-mismatch` | `document-total-mismatch.pdf` | `review` |
| `invalid-calendar-date` | `invalid-calendar-date.txt` | `review` |
| `malformed-pdf` | `malformed.pdf` | `rejected` |
| `encrypted-pdf` | `encrypted.pdf` | `rejected` |
| `image-only-pdf` | `image-only.pdf` | `rejected` |
| `unsupported-extension` | `unsupported.bin` | `rejected` |
| `page-limit` | `six-pages.pdf` | `rejected` |
| `file-size-limit` | `oversized.txt` | `rejected` |

There are 125 scored field labels among the nine non-rejected cases: 45 scalar header/total labels and 80 item cells across 20 expected item rows. Three scalar labels intentionally expect null (missing vendor, ambiguous currency and invalid date). Correct null detection is counted as label agreement, not as recovery of a nonexistent value. The six rejection cases are measured separately.
