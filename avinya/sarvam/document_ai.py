"""Sarvam Document AI Parse (/doc-ai/v1) integration for messy scans, circulars, and PDFs."""

from __future__ import annotations

import hashlib
import io
import shutil
import subprocess
import tempfile
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import httpx

from avinya.config import SUPPORTED_LANGUAGES, settings
from .client import SarvamServiceError, check_http_status, get_sarvam_client


TERMINAL_STATES = {"completed", "partially_completed", "failed", "rejected"}


@dataclass
class ParsedDocumentResult:
    filename: str
    language: str
    markdown: str
    job_id: Optional[str] = None
    status: str = "completed"
    used_live_ocr: bool = True
    from_cache: bool = False


class DocumentAIService:
    """Submits PDFs/images to Sarvam Document AI Parse and caches Markdown outputs on disk."""

    def __init__(self, poll_interval_s: float = 3.0, max_wait_s: float = 300.0):
        self.poll_interval_s = poll_interval_s
        self.max_wait_s = max_wait_s
        self.cache_dir = settings.storage_dir / "ocr_cache"

    def parse_file(
        self,
        file_bytes: bytes,
        filename: str,
        content_type: str = "application/pdf",
        language: str = "en-IN",
        use_cache: bool = True,
    ) -> ParsedDocumentResult:
        """Run Sarvam Document AI Parse on a PDF/scan/image and return structured Markdown."""
        lang_spec = SUPPORTED_LANGUAGES.get(language, SUPPORTED_LANGUAGES["en-IN"])

        # Plain text / markdown uploads skip OCR directly
        suffix = Path(filename).suffix.lower()
        if suffix in {".txt", ".md"}:
            return ParsedDocumentResult(
                filename=filename,
                language=lang_spec.doc_ai_code,
                markdown=file_bytes.decode("utf-8", errors="replace"),
                status="completed",
                used_live_ocr=False,
            )

        # Credit-saving disk cache keyed by SHA-256 of file bytes + language
        digest = hashlib.sha256(file_bytes + lang_spec.doc_ai_code.encode()).hexdigest()[:16]
        cache_file = self.cache_dir / f"{Path(filename).stem}_{digest}.md"
        if use_cache and cache_file.exists():
            return ParsedDocumentResult(
                filename=filename,
                language=lang_spec.doc_ai_code,
                markdown=cache_file.read_text(encoding="utf-8"),
                job_id=f"cached:{digest}",
                status="completed",
                used_live_ocr=True,
                from_cache=True,
            )

        # Auto-split oversized PDFs (>12 MB) into clean 25-page chunks so real users can upload 100+ page scans
        if suffix == ".pdf" and len(file_bytes) > 12 * 1024 * 1024 and shutil.which("pdfseparate") and shutil.which("pdfunite"):
            chunk_mds = self._parse_large_pdf_in_chunks(
                file_bytes=file_bytes,
                filename=filename,
                language=language,
                use_cache=use_cache,
            )
            if chunk_mds is not None:
                combined_md = "\n\n---\n\n".join(chunk_mds)
                if use_cache:
                    try:
                        self.cache_dir.mkdir(parents=True, exist_ok=True)
                        cache_file.write_text(combined_md, encoding="utf-8")
                    except OSError:
                        pass
                return ParsedDocumentResult(
                    filename=filename,
                    language=lang_spec.doc_ai_code,
                    markdown=combined_md,
                    job_id=f"chunked:{digest}",
                    status="completed",
                    used_live_ocr=True,
                    from_cache=False,
                )

        if not settings.is_live:
            raise SarvamServiceError(
                "SARVAM_API_KEY is required to run live Sarvam Document AI OCR on PDFs/scans.",
                status_code=401,
            )

        client = get_sarvam_client(timeout=120.0)
        job = client.doc_ai.parse(
            file=[(filename, io.BytesIO(file_bytes), content_type)],
            language=lang_spec.doc_ai_code,
            output_format="md",
        )
        job_id = job.job_id

        deadline = time.monotonic() + self.max_wait_s
        status_value = "pending"
        while time.monotonic() < deadline:
            st = client.doc_ai.get_status(job_id=job_id)
            status_value = getattr(st, "status", "pending")
            if status_value in TERMINAL_STATES:
                break
            time.sleep(self.poll_interval_s)

        if status_value not in ("completed", "partially_completed"):
            raise SarvamServiceError(
                f"Sarvam Document AI job {job_id} ended with status '{status_value}'.",
                retryable=False,
            )

        dl = client.doc_ai.get_download_url(job_id=job_id)
        with httpx.Client(timeout=90.0) as http:
            resp = http.get(dl.url)
            check_http_status(resp, "document-ai-download")
            zip_bytes = resp.content

        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
            md_names = [name for name in archive.namelist() if name.endswith(".md")]
            if not md_names:
                raise SarvamServiceError(
                    f"Document AI ZIP for job {job_id} did not contain a Markdown output file."
                )
            markdown = archive.read(md_names[0]).decode("utf-8", errors="replace")

        if use_cache:
            try:
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                cache_file.write_text(markdown, encoding="utf-8")
            except OSError:
                pass

        return ParsedDocumentResult(
            filename=filename,
            language=lang_spec.doc_ai_code,
            markdown=markdown,
            job_id=job_id,
            status=status_value,
            used_live_ocr=True,
            from_cache=False,
        )

    def _parse_large_pdf_in_chunks(
        self,
        file_bytes: bytes,
        filename: str,
        language: str,
        use_cache: bool,
        pages_per_chunk: int = 25,
    ) -> list[str] | None:
        """Split a large scanned PDF into <=25-page chunks and OCR each via Document AI."""
        with tempfile.TemporaryDirectory(prefix="avinya_pdf_") as tmp:
            tmp_dir = Path(tmp)
            src_pdf = tmp_dir / "input.pdf"
            src_pdf.write_bytes(file_bytes)

            # Separate into single pages
            res = subprocess.run(
                ["pdfseparate", str(src_pdf), str(tmp_dir / "page_%04d.pdf")],
                capture_output=True,
            )
            if res.returncode != 0:
                return None

            page_files = sorted(tmp_dir.glob("page_*.pdf"))
            if len(page_files) <= 1:
                return None

            chunk_mds: list[str] = []
            stem = Path(filename).stem
            for start in range(0, len(page_files), pages_per_chunk):
                batch = page_files[start : start + pages_per_chunk]
                chunk_idx = (start // pages_per_chunk) + 1
                chunk_pdf = tmp_dir / f"chunk_{chunk_idx:02d}.pdf"
                if len(batch) == 1:
                    chunk_bytes = batch[0].read_bytes()
                else:
                    u = subprocess.run(
                        ["pdfunite", *[str(p) for p in batch], str(chunk_pdf)],
                        capture_output=True,
                    )
                    if u.returncode != 0 or not chunk_pdf.exists():
                        continue
                    chunk_bytes = chunk_pdf.read_bytes()

                # If a 25-page scanned chunk is still >15 MB, downsample images cleanly via Ghostscript
                if len(chunk_bytes) > 15 * 1024 * 1024 and shutil.which("gs"):
                    opt_pdf = tmp_dir / f"chunk_{chunk_idx:02d}_opt.pdf"
                    gs_res = subprocess.run(
                        [
                            "gs",
                            "-sDEVICE=pdfwrite",
                            "-dCompatibilityLevel=1.4",
                            "-dPDFSETTINGS=/ebook",
                            "-dNOPAUSE",
                            "-dQUIET",
                            "-dBATCH",
                            f"-sOutputFile={opt_pdf}",
                            str(chunk_pdf if chunk_pdf.exists() else batch[0]),
                        ],
                        capture_output=True,
                    )
                    if gs_res.returncode == 0 and opt_pdf.exists() and opt_pdf.stat().st_size < len(chunk_bytes):
                        chunk_bytes = opt_pdf.read_bytes()

                part_res = self._parse_single_chunk(
                    file_bytes=chunk_bytes,
                    filename=f"{stem}_part{chunk_idx:02d}.pdf",
                    language=language,
                    use_cache=use_cache,
                )
                chunk_mds.append(part_res.markdown)
            return chunk_mds

    def _parse_single_chunk(
        self,
        file_bytes: bytes,
        filename: str,
        language: str,
        use_cache: bool,
    ) -> ParsedDocumentResult:
        """Send one already-sized PDF chunk to Sarvam Document AI (with per-chunk disk cache)."""
        lang_spec = SUPPORTED_LANGUAGES.get(language, SUPPORTED_LANGUAGES["en-IN"])
        digest = hashlib.sha256(file_bytes + lang_spec.doc_ai_code.encode()).hexdigest()[:16]
        cache_file = self.cache_dir / f"{Path(filename).stem}_{digest}.md"
        if use_cache and cache_file.exists():
            return ParsedDocumentResult(
                filename=filename,
                language=lang_spec.doc_ai_code,
                markdown=cache_file.read_text(encoding="utf-8"),
                job_id=f"cached:{digest}",
                status="completed",
                used_live_ocr=True,
                from_cache=True,
            )

        client = get_sarvam_client(timeout=180.0)
        job = client.doc_ai.parse(
            file=[(filename, io.BytesIO(file_bytes), "application/pdf")],
            language=lang_spec.doc_ai_code,
            output_format="md",
        )
        job_id = job.job_id
        deadline = time.monotonic() + self.max_wait_s
        status_value = "pending"
        while time.monotonic() < deadline:
            st = client.doc_ai.get_status(job_id=job_id)
            status_value = getattr(st, "status", "pending")
            if status_value in TERMINAL_STATES:
                break
            time.sleep(self.poll_interval_s)

        if status_value not in ("completed", "partially_completed"):
            raise SarvamServiceError(
                f"Sarvam Document AI chunk job {job_id} ended with status '{status_value}'.",
                retryable=False,
            )

        dl = client.doc_ai.get_download_url(job_id=job_id)
        with httpx.Client(timeout=90.0) as http:
            resp = http.get(dl.url)
            check_http_status(resp, "document-ai-download")
            zip_bytes = resp.content

        with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
            md_names = [name for name in archive.namelist() if name.endswith(".md")]
            if not md_names:
                raise SarvamServiceError(
                    f"Document AI ZIP for job {job_id} did not contain a Markdown output file."
                )
            markdown = archive.read(md_names[0]).decode("utf-8", errors="replace")

        if use_cache:
            try:
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                cache_file.write_text(markdown, encoding="utf-8")
            except OSError:
                pass

        return ParsedDocumentResult(
            filename=filename,
            language=lang_spec.doc_ai_code,
            markdown=markdown,
            job_id=job_id,
            status=status_value,
            used_live_ocr=True,
            from_cache=False,
        )
