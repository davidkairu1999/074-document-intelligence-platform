# Project 074 — Document Intelligence Platform

## Implemented scope

An independent local Python CLI parses fictional born-digital PDF and plaintext invoices into typed structured fields with page/text provenance. Exact integer-cent arithmetic checks line totals and reconciles the document total. Missing or conflicting values remain observable, records can require human review, and unsupported/unreadable documents are rejected without invented values.

The implementation uses pypdf 7.3.1 for actual PDF text extraction and ReportLab 5.1.3 for reproducible synthetic fixtures. This is deterministic layout-specific parsing, not a pretrained or generative AI model. No weights, tokenizer, quantization, external inference service, OCR or cross-repository runtime dependency applies.

## Architecture and decisions

Bounded local input passes through format/text extraction, page-aware field parsing and strict validation before reconciliation produces JSON and a review summary. Parsing preserves printed source facts; validation does not silently rewrite inconsistent totals. Document instructions are data rather than executable operations.

The fixture generator and literal expected records are authored independently of the extractor. Evaluation separates field agreement, record agreement and expected rejection, retains review-required/error cases, and records source SHA-256/mtime preservation plus cleanup of only owned resources.

## Verification evidence

[Evaluation](evaluation.md) records actual fixture results and explicit denominators. [Verification](verification.md) records actual automated tests, measured coverage, dependency audit, source/wheel packaging, installed-package execution and cleanup when the release runner completes those gates. Actual publication SHA and successful matching CI are bound by the consolidated batch checkpoint, not inferred from this prose.

## Limitations

- The supported invoice layout and generated fixtures do not represent arbitrary vendor layouts, languages, scanned material or handwriting.
- PDF readability alone does not establish valid accounting fields or totals; review flags remain necessary.
- Input and parser-execution limits bound the implemented work, without claiming complete protection against every adversarial PDF.
- No OCR is implemented. Encrypted and image-only inputs are rejected, and missing fields are not guessed.
- Fixture accuracy is a bounded synthetic measurement, not production document-processing accuracy.

## Résumé evidence draft

Built a local PDF/plaintext invoice extraction CLI with typed fields, page/text provenance, integer-cent reconciliation and explicit review/rejection behavior; evaluated real generated documents against independent ground truth while preserving source bytes and modification times.

## Pending personal learning

Documentation review, personal code walkthrough and independently implemented practice remain pending. The reserved challenge is to add local OCR for generated scanned fixtures with review flags and measured extraction comparisons; it is unimplemented. Do not mark this project personally Completed from generated implementation or automated evidence.

## Recorded extraction and runtime evidence

The actual 15-case benchmark matched 125/125 field labels (including three expected nulls), 15/15 exact records and 15/15 statuses. It returned four valid, five review and six rejected results; rejection TP=6, TN=9, FP=0 and FN=0. Every source SHA-256 and modification time was preserved, all owned extraction workers cleaned up and temporary fixtures were removed. The complete cases and source fingerprints are retained in the evaluation receipt.

A provenance-scorer metadata defect initially produced 6/15 exact-record agreement while fields and statuses already matched. Both receipts are retained; the corrected lookup changed grading, not any extracted status, field/item value or gold label. Representative single-page, multi-page and image-only fixtures were also rendered and visually inspected, with the scope/hashes recorded separately.
