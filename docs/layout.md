# Supported invoice layout and output contract

The MVP supports an explicit line-oriented invoice grammar in UTF-8 plaintext and generated born-digital PDFs. It does not infer fields from arbitrary page coordinates or vendor-specific layouts.

```text
Invoice: INV-074-001
Date: 2026-12-12
Vendor: Harbor Paper Lab
Currency: USD
Item: Fictional notebook | 3 | 12.34 | 37.02
Total: 37.02
Note: Synthetic example only.
```

Header labels are anchored and appear once across all pages. The item delimiter is a vertical bar. Monetary text is unsigned with exactly two decimal places; outputs are integer cents. Currency is USD, EUR or GBP. Quantities are integers from 1 to 1,000. Item descriptions are nonblank and at most 100 characters. Dates must be valid calendar dates in `YYYY-MM-DD` format. Multi-page invoices can continue item rows on later pages without repeating or silently overriding headers.

Invoice identifiers begin `INV-` followed by 1–30 uppercase letters, digits or hyphens. Vendors contain 1–100 characters. Money has 1–10 whole-number digits and two fractional digits; grouping separators, signs and additional decimal places are outside this grammar. Repeated header lines require review even when their text is identical. Unrecognized decorative or note lines are not interpreted as fields; readable text without the required labels yields missing-field review issues rather than an invented invoice.

The parser expects the printed line total and document total. It validates them against quantity × unit price and the sum of line totals, but does not invent a missing printed total. A notes line is document content; an instruction appearing there grants no ability to execute a command, modify policy or access a service.

## Structured result

Each result has a status, extracted fields/items, issues and a human-review summary. Scalar fields include `invoice_id`, `date`, `vendor`, `currency` and `total_cents`. A recovered scalar is represented with its typed `value`, `page` and supporting `text`; missing, invalid or ambiguous values remain null. Conflicting header candidates are retained for review instead of silently selecting one.

Item output retains description, quantity, unit price in cents, line total in cents and page/supporting-text provenance. Issues identify the affected field and validation/reconciliation condition. Consumers must inspect status and issues rather than treating every populated field as a valid complete invoice.

| Status | Meaning |
| --- | --- |
| `valid` | The supported record was parsed without the validation/review conditions detected by this parser |
| `review` | The document was readable but missing, ambiguous or invalid fields/totals require human review |
| `rejected` | The input is unsupported, unreadable, encrypted, image-only, malformed or exceeds an enforced processing limit |

`valid` is a bounded parser result, not an assertion that the underlying invoice is genuine, payable or free from every possible error. This application processes fictional fixtures only and has no payment action.

## Limits and failure behavior

| Boundary | Limit |
| --- | ---: |
| Files per extraction command | 5 |
| Input bytes per file | 2,000,000 |
| PDF pages | 5 |
| Extracted text characters | 50,000 |
| Decoded PDF content bytes per page | 1,000,000 |
| Item rows | 100 |
| Quantity | 1–1,000 |
| Extraction-worker deadline | 5 seconds by default |

PDF/plaintext extraction runs in an owned worker process, which is bounded by a parent deadline and terminated/cleaned up when required. The decoded-stream check applies before normal pypdf text extraction. This is not an operating-system sandbox or a universal memory-safety guarantee for arbitrary hostile PDFs. See [upstream pypdf limitations](https://pypdf.readthedocs.io/en/stable/user/extract-text.html).

The five-second setting covers the parent's wait for the parsing-worker result, not a guaranteed end-to-end command duration. Initial input reading, process startup and bounded join/termination cleanup are additional work. The worker uses the pinned pypdf decoder/work limits as well as the explicit page/content/text checks.
