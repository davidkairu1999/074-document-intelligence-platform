# Architecture

## Processing boundary

```text
Explicit synthetic PDF or plaintext input
  → bounded local file read and format validation
  → actual PDF text extraction or plaintext decoding
  → page-aware supporting text
  → supported invoice-layout parser
  → typed fields and exact integer-cent values
  → line/document reconciliation and review flags
  → structured JSON and human-review summary
```

PDF extraction uses pypdf. ReportLab generates fictional born-digital test documents with independently recorded ground truth. The application is deterministic structured parsing; it does not use a language model, pretrained weights, a tokenizer, external inference or OCR. This distinction matters when interpreting its accuracy: success on the supported fixture layout does not establish arbitrary document understanding.

pypdf documents that PDF text extraction can require substantial memory for decoded content streams and does not perform OCR. File-size checks alone therefore cannot establish a universal memory bound. See the upstream [text-extraction documentation](https://pypdf.readthedocs.io/en/stable/user/extract-text.html). The crypto extra supplies AES support for generating the encrypted rejection fixture; the application does not attempt to decrypt user inputs. See [encryption/decryption documentation](https://pypdf.readthedocs.io/en/stable/user/encryption-decryption.html).

## Data integrity and provenance

Each extracted field must be supported by source text and a page reference. Missing or ambiguous fields are not invented. A document can require review even when some fields were recovered correctly. Monetary values use integer cents so line multiplication and document summation do not rely on binary floating-point rounding.

Field validation and reconciliation are separate from PDF text extraction. A readable PDF can contain an invalid date, an inconsistent line total, a duplicate field or a mismatched document total. Those conditions must remain observable rather than being silently repaired.

## Trust and operational limits

Documents are untrusted content. Embedded requests to change behavior are retained or ignored as document text; they do not authorize code execution, external calls or policy changes. The application provides no shell, account, network or file-management tools to document content.

The supported scope is a documented textual invoice layout in generated born-digital PDFs and plaintext. Encrypted, image-only, malformed or unsupported inputs require explicit rejection rather than fictional fields. Input/page/text limits bound ordinary work, but do not make a general claim that every adversarial PDF is safe. Any parser subprocess deadline and cleanup guarantees are described with their implemented scope.

Source documents are read, not edited. Demonstration/evaluation evidence must compare input bytes and modification times before and after extraction, and must identify cleanup of only owned temporary resources. There is no public document upload service in this MVP.

The implemented boundary permits at most five files per command, 2,000,000 input bytes per file, five PDF pages, 50,000 extracted text characters and 100 line items. An owned extraction worker has a default five-second deadline; the parent terminates and cleans it up when it exceeds the deadline. A per-page decoded content-stream guard limits content to 1,000,000 bytes before normal text extraction. These checks reduce the scope of ordinary processing and do not form an OS sandbox.

`parser.py` handles bounded reads, format rejection, configured pypdf decoder limits and spawned-worker cleanup. `extraction.py` applies the anchored invoice grammar, typed field validation, provenance, missing/duplicate issues and exact reconciliation. `fixtures.py` and the packaged literal case file supply independent inputs/labels; evaluation and the CLI compose those components. Runtime timing must distinguish the worker-result wait from initial file I/O and cleanup.

## Evaluation design

Fixture generation and literal expected records are authored independently of parser output. Evaluation compares actual extraction with those frozen labels, retaining missing/ambiguous fields, review flags and rejection outcomes. Field-level correctness, whole-record correctness and rejection behavior use separate denominators. The software test suite verifies failure handling and boundary rules separately from this fixture-quality evaluation.

The reserved scanned-document/OCR extension is unimplemented. Its later evaluation must retain provenance and review flags while measuring any change in extraction quality against independently known scan fixtures.
