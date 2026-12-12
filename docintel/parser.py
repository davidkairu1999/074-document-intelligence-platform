"""Resource-limited parsing in a short-lived process; never execute document instructions."""

import hashlib
import io
import math
import multiprocessing
from pathlib import Path

MAX_BYTES = 2_000_000
MAX_PAGES = 5
MAX_FILES = 5
MAX_TEXT_CHARS = 50_000
MAX_CONTENT_BYTES = 1_000_000
DEFAULT_TIMEOUT = 5.0


class DocumentRejected(ValueError):
    def __init__(self, code: str, message: str):
        self.code = code
        super().__init__(message)


def _parse_bytes(data: bytes, suffix: str) -> list[dict]:
    if suffix == ".txt":
        try:
            text = data.decode("utf-8")
        except UnicodeError as error:
            raise DocumentRejected("invalid_text", "Plaintext must use UTF-8.") from error
        if not text.strip():
            raise DocumentRejected("empty_document", "Document contains no readable text.")
        if len(text) > MAX_TEXT_CHARS:
            raise DocumentRejected("text_limit", "Extracted text exceeds 50,000 characters.")
        return [{"page": 1, "text": text}]
    from pypdf import PdfReader, apply_configuration
    from pypdf.errors import LimitReachedError

    # These pinned pypdf decoder limits apply before any compressed stream expansion.
    with apply_configuration(
        maximum_declared_stream_length=MAX_BYTES,
        array_based_stream_maximum_output_length=MAX_CONTENT_BYTES,
        zlib_maximum_output_length=MAX_CONTENT_BYTES,
        zlib_maximum_recovery_input_length=MAX_BYTES,
        lzw_maximum_output_length=MAX_CONTENT_BYTES,
        run_length_maximum_output_length=MAX_CONTENT_BYTES,
        brotli_maximum_output_length=MAX_CONTENT_BYTES,
        jbig2_maximum_output_length=MAX_CONTENT_BYTES,
        image_maximum_buffer_size=MAX_CONTENT_BYTES,
        stream_decoding_work_maximum_length=MAX_PAGES * MAX_CONTENT_BYTES,
        stream_parsing_work_maximum_count=100000,
        array_maximum_element_count=10000,
        dictionary_maximum_element_count=10000,
        page_tree_maximum_entries=100,
        page_tree_maximum_page_entries=100,
        page_tree_maximum_depth=20,
        xform_maximum_invocations_per_extraction=100,
        stream_filters_maximum_length=4,
        flate_maximum_row_length=MAX_CONTENT_BYTES,
    ):
        try:
            reader = PdfReader(io.BytesIO(data), strict=True)
            if reader.is_encrypted:
                raise DocumentRejected("encrypted_document", "Encrypted PDFs are unsupported.")
            if not 1 <= len(reader.pages) <= MAX_PAGES:
                raise DocumentRejected("page_limit", "PDF must contain 1–5 pages.")
            pages, total_chars = [], 0
            for number, page in enumerate(reader.pages, 1):
                content = page.get_contents()
                if content is not None and len(content.get_data()) > MAX_CONTENT_BYTES:
                    raise DocumentRejected(
                        "content_limit", "Decoded PDF content exceeds the limit."
                    )
                text = page.extract_text()
                if not text.strip():
                    raise DocumentRejected(
                        "image_only", "A PDF page has no extractable text; OCR is not implemented."
                    )
                total_chars += len(text)
                if total_chars > MAX_TEXT_CHARS:
                    raise DocumentRejected(
                        "text_limit", "Extracted text exceeds 50,000 characters."
                    )
                pages.append({"page": number, "text": text})
            return pages
        except LimitReachedError as error:
            raise DocumentRejected(
                "content_limit", "PDF resource or decoded-content limit reached."
            ) from error


def _parse_worker(connection, data: bytes, suffix: str) -> None:
    try:
        pages = _parse_bytes(data, suffix)
        connection.send({"pages": pages})
    except DocumentRejected as error:
        connection.send({"rejection": {"code": error.code, "message": str(error)}})
    except Exception:
        # Parser exception details may contain untrusted source fragments.
        connection.send(
            {
                "rejection": {
                    "code": "malformed_document",
                    "message": "Document cannot be parsed as supported PDF/plaintext.",
                }
            }
        )
    finally:
        connection.close()


def _bounded_parse(data: bytes, suffix: str, timeout: float, worker=None) -> dict:
    if type(timeout) not in (int, float) or not 0.01 <= timeout <= 30 or not math.isfinite(timeout):
        raise ValueError("timeout must be a finite number in [0.01, 30] seconds")
    context = multiprocessing.get_context("spawn")
    receive, send = context.Pipe(duplex=False)
    process = context.Process(target=worker or _parse_worker, args=(send, data, suffix))
    result = {
        "rejection": {
            "code": "parser_failure",
            "message": "Parsing worker did not return a result.",
        }
    }
    started = False
    try:
        process.start()
        started = True
        send.close()
        if receive.poll(timeout):
            try:
                result = receive.recv()
            except (EOFError, OSError):
                pass
        else:
            result = {
                "rejection": {
                    "code": "parse_timeout",
                    "message": "Document parsing exceeded its deadline.",
                }
            }
    finally:
        send.close()
        receive.close()
        if started:
            process.join(timeout=0.2)
            if process.is_alive():
                process.terminate()
                process.join(timeout=1)
            if process.is_alive():
                process.kill()
                process.join(timeout=1)
            result["worker_cleaned_up"] = not process.is_alive()
            process.close()
    return result


def read_document(path: Path, timeout: float = DEFAULT_TIMEOUT) -> dict:
    path = Path(path)
    source = {"name": path.name}
    if path.suffix.lower() not in {".txt", ".pdf"}:
        return {
            "source": source,
            "rejection": {
                "code": "unsupported_type",
                "message": "Only .txt and born-digital .pdf files are supported.",
            },
            "worker_cleaned_up": True,
        }
    try:
        with path.open("rb") as handle:
            data = handle.read(MAX_BYTES + 1)
    except OSError:
        return {
            "source": source,
            "rejection": {"code": "unreadable_file", "message": "Input file cannot be read."},
            "worker_cleaned_up": True,
        }
    if len(data) > MAX_BYTES:
        source.update(size_bytes=None, minimum_size_bytes=len(data), sha256=None)
        return {
            "source": source,
            "rejection": {"code": "file_limit", "message": "Input exceeds 2,000,000 bytes."},
            "worker_cleaned_up": True,
        }
    source.update(size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    if not data:
        return {
            "source": source,
            "rejection": {"code": "empty_document", "message": "Input file is empty."},
            "worker_cleaned_up": True,
        }
    parsed = _bounded_parse(data, path.suffix.lower(), timeout)
    parsed["source"] = source
    return parsed
