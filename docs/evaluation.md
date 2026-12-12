# Extraction evaluation methodology

The evaluation uses stable synthetic fixture IDs and independently authored literal ground truth. It runs the real PDF/plaintext extraction path, then compares actual structured output with expected fields, items and status. The extractor does not generate its own expected answers and no language model grades the results.

Three quantities must remain separate:

1. **Field-level correctness:** exact agreement of scored scalar and item fields, including null when a value is missing, invalid or ambiguous. Monetary values are compared as integer cents.
2. **Record-level correctness:** whole-record agreement under the declared scoring rule. Recovering several correct fields does not make a wrong or incomplete record fully correct.
3. **Rejection behavior:** expected malformed, unsupported, encrypted, image-only or over-limit cases are rejected; rejection labels are not treated as successfully extracted invoices.

The actual evaluator's numerator/denominator definitions and every case outcome are recorded with measured results. Review-required documents are retained. Date validation, line multiplication and document-total reconciliation remain explicit even when their printed source values are extractable.

For the frozen fixture set, the field denominator is 125 expected cells from nine non-rejected documents: five scalar header/total slots per document plus four fields for each of 20 expected item rows. Three scalar slots expect null. Unexpected extra output does not enlarge this field denominator; the exact-record check catches extra or differing fields/items.

The exact-record rule compares status, the complete scalar field map, item rows and source-page provenance of extracted non-null fields/items. It does not require byte-identical prose in the human-review summary or compare every diagnostic JSON key. Rejection confusion counts classify `rejected` versus non-rejected; per-case issue codes remain in the actual receipt so the observed reason can also be inspected. Four expected-valid, five expected-review and six expected-rejected cases are included in the 15-record denominator.

## Provenance and preservation

An extracted value requires a page reference and supporting source text. Evaluation evidence must distinguish field agreement from provenance validation. Inputs are fingerprinted before/after processing using both SHA-256 and modification time; unchanged source files and cleanup of owned temporary resources are recorded separately from extraction accuracy.

## Limits

This is deterministic parsing of generated known-layout fixtures. No pretrained model, tokenizer, quantization or model inference applies. Accuracy does not establish layout-independent document intelligence, safe handling of every adversarial PDF, or OCR quality. Every observed failure must remain in the report; neither fixtures nor expected labels should be changed to make a result appear successful.

## Actual extraction result — 2026-12-12

The corrected evaluator exercised all 15 real generated inputs using Python 3.12.2, pypdf 7.3.1 and ReportLab 5.1.3. [evaluation.json](evaluation.json) retains every expected record, actual field/item/provenance record, issue code, status and before/after input fingerprint. The frozen literal-ground-truth hash remains unchanged.

| Measure | Actual numerator / denominator | Value |
| --- | ---: | ---: |
| Field-label agreement (nine non-rejected documents) | 125 / 125 | 1.0 |
| Exact-record agreement under the declared rule | 15 / 15 | 1.0 |
| Status agreement | 15 / 15 | 1.0 |
| Source SHA-256 and modification time preserved | 15 / 15 | 1.0 |

Field agreement includes 122 present-value labels and three expected null labels. This does not mean all 15 inputs are valid invoices: four are valid, five correctly require review and six are correctly rejected. No current fixture case fails the declared scoring rule.

| Rejection classification | Count |
| --- | ---: |
| Expected rejection, actually rejected (true positive) | 6 |
| Expected non-rejection, actually non-rejected (true negative) | 9 |
| Unexpected rejection (false positive) | 0 |
| Missed rejection (false negative) | 0 |

Review and rejection outcomes remain explicit:

| Case | Observed status | Issue code |
| --- | --- | --- |
| `missing-vendor` | `review` | `missing_field` |
| `ambiguous-currency` | `review` | `ambiguous_field` |
| `line-total-mismatch` | `review` | `line_total_mismatch` |
| `document-total-mismatch` | `review` | `document_total_mismatch` |
| `invalid-calendar-date` | `review` | `invalid_field` |
| `malformed-pdf` | `rejected` | `malformed_document` |
| `encrypted-pdf` | `rejected` | `encrypted_document` |
| `image-only-pdf` | `rejected` | `image_only` |
| `unsupported-extension` | `rejected` | `unsupported_type` |
| `page-limit` | `rejected` | `page_limit` |
| `file-size-limit` | `rejected` | `file_limit` |

Observed evaluation duration was 1.1358475000597537 seconds for fixture generation, extraction, scoring, source checks and cleanup; CLI/interpreter startup is excluded. This is a small-run elapsed observation, not throughput or a production latency guarantee. Owned temporary fixtures were removed and every extraction worker reported cleanup.

## Preserved evaluator correction

The first actual run is retained in [evaluation-initial.json](evaluation-initial.json). It already matched 125/125 fields and 15/15 statuses, with correct rejection behavior. Its exact-record count was 6/15 because the provenance scorer looked for page lines in generated metadata that did not include them. The scorer now looks up the independently packaged literal page declarations by stable case ID. The same gold hash is retained, and every actual status, field and item value is identical between the initial and corrected receipts. Correcting this metadata lookup changed the grading result, not extraction behavior.
