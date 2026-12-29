"""Ethical University Portal Web Scraper for Avinya Feeder (Admin Studio).

Fetches public HTML pages, respects robots.txt, detects anti-bot/Cloudflare gates cleanly
without attempting to bypass them, extracts structured Markdown text, and discovers
official regulatory PDF links for selective Sarvam Document AI OCR ingestion.
"""

from __future__ import annotations

import ipaddress
import re
import socket
from dataclasses import dataclass, field
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup


USER_AGENT = "AvinyaAcademicIndexer/1.0 (+https://github.com/pratik-mk25/avinya-saathi)"

BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata.goog",
    "169.254.169.254",
}

ANTIBOT_MARKERS = (
    "attention required! | cloudflare",
    "cf-challenge",
    "just a moment...",
    "verify you are human",
    "g-recaptcha",
    "hcaptcha",
    "turnstile",
)


def validate_public_url(url: str) -> str | None:
    """Return an error string if URL fails SSRF/scheme validation, else None."""
    parsed = urlparse((url or "").strip())
    if parsed.scheme not in ("http", "https"):
        return "Only http:// and https:// public URLs are allowed."
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host:
        return "URL must include a valid hostname."
    if host in BLOCKED_HOSTNAMES or host.endswith((".local", ".internal", ".localhost")):
        return f"Blocked internal/private hostname for SSRF protection: {host}"

    def _is_forbidden_ip(ip_str: str) -> bool:
        try:
            ip = ipaddress.ip_address(ip_str)
            return bool(
                ip.is_private
                or ip.is_loopback
                or ip.is_link_local
                or ip.is_multicast
                or ip.is_reserved
                or ip.is_unspecified
            )
        except ValueError:
            return False

    # Direct IP literal check
    if _is_forbidden_ip(host):
        return f"Blocked private/loopback/link-local IP address for SSRF protection: {host}"

    # DNS resolution check (blocks DNS rebinding to RFC1918/loopback/IMDS)
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
        for info in infos:
            addr = info[4][0]
            if _is_forbidden_ip(addr):
                return f"Blocked URL resolving to private/internal IP ({addr}) for SSRF protection."
    except socket.gaierror:
        # Let normal network layer report DNS failure if offline/invalid domain
        pass
    return None


@dataclass
class ScrapedPage:
    url: str
    title: str
    text: str
    discovered_pdfs: list[dict[str, str]] = field(default_factory=list)
    blocked_reason: str | None = None


class PortalScraperService:
    """Clean HTML scraper with robots.txt compliance and transparent anti-bot detection."""

    def __init__(self, timeout_s: float = 18.0):
        self.timeout_s = timeout_s
        self._robots_cache: dict[str, RobotFileParser | None] = {}

    def _is_allowed_by_robots(self, url: str) -> bool:
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._robots_cache:
            rp = RobotFileParser()
            robots_url = f"{origin}/robots.txt"
            try:
                with httpx.Client(timeout=6.0, follow_redirects=True, headers={"User-Agent": USER_AGENT}) as c:
                    r = c.get(robots_url)
                    if r.status_code == 200 and not self._looks_antibot(r.text):
                        rp.parse(r.text.splitlines())
                        self._robots_cache[origin] = rp
                    else:
                        self._robots_cache[origin] = None
            except Exception:
                self._robots_cache[origin] = None
        rp = self._robots_cache.get(origin)
        return True if rp is None else rp.can_fetch(USER_AGENT, url)

    @staticmethod
    def _looks_antibot(html: str) -> bool:
        low = html[:4000].lower()
        return any(marker in low for marker in ANTIBOT_MARKERS)

    def scrape_url(self, url: str) -> ScrapedPage:
        """Fetch and extract clean regulatory text + PDF links from a public university URL."""
        ssrf_err = validate_public_url(url)
        if ssrf_err:
            return ScrapedPage(url=url, title="", text="", blocked_reason=ssrf_err)

        if not self._is_allowed_by_robots(url):
            return ScrapedPage(
                url=url,
                title="",
                text="",
                blocked_reason="Disallowed by site robots.txt. Download publicly authorized documents manually and upload via Feeder.",
            )

        headers = {"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"}
        try:
            with httpx.Client(timeout=self.timeout_s, follow_redirects=True, headers=headers) as client:
                resp = client.get(url)
                final_err = validate_public_url(str(resp.url))
                if final_err:
                    return ScrapedPage(url=url, title="", text="", blocked_reason=final_err)
        except Exception as exc:
            return ScrapedPage(url=url, title="", text="", blocked_reason=f"Network error: {exc}")

        if resp.status_code in (401, 403, 429) or self._looks_antibot(resp.text):
            return ScrapedPage(
                url=url,
                title="",
                text="",
                blocked_reason=(
                    f"Blocked by anti-bot / Cloudflare verification (HTTP {resp.status_code}). "
                    "Avinya never bypasses anti-bot gates — download the official PDF or page in your browser and upload it directly in Avinya Feeder."
                ),
            )

        if resp.status_code >= 400:
            return ScrapedPage(url=url, title="", text="", blocked_reason=f"HTTP {resp.status_code} error.")

        soup = BeautifulSoup(resp.text, "html.parser")
        title = (soup.title.string or url).strip() if soup.title else url

        # Discover linked PDF documents before stripping elements
        pdfs: list[dict[str, str]] = []
        seen_pdfs: set[str] = set()
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if ".pdf" in href.lower():
                full_url = urljoin(url, href)
                if full_url not in seen_pdfs:
                    seen_pdfs.add(full_url)
                    pdfs.append({"label": a.get_text(" ", strip=True)[:100] or full_url.split("/")[-1], "url": full_url})

        # Strip boilerplate tags for crisp regulatory text
        for tag in soup(["script", "style", "noscript", "svg", "iframe", "nav", "footer", "header"]):
            tag.decompose()

        main_root = soup.find("main") or soup.find(id=re.compile(r"content|main", re.I)) or soup.body or soup
        lines = []
        for el in main_root.find_all(["h1", "h2", "h3", "h4", "p", "li", "tr"]):
            txt = re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip()
            if len(txt) < 12:
                continue
            if el.name in ("h1", "h2", "h3"):
                lines.append(f"\n## {txt}")
            else:
                lines.append(txt)

        # Deduplicate adjacent repeated lines
        deduped: list[str] = []
        for ln in lines:
            if not deduped or deduped[-1] != ln:
                deduped.append(ln)

        clean_text = "\n".join(deduped).strip()
        if len(clean_text) < 150:
            return ScrapedPage(
                url=url,
                title=title,
                text=clean_text,
                discovered_pdfs=pdfs,
                blocked_reason=(
                    "Page returned minimal static text (likely a client-rendered JS app or protected portal). "
                    "Upload the PDF/circular directly in Avinya Feeder."
                ),
            )

        return ScrapedPage(
            url=url,
            title=title,
            text=clean_text,
            discovered_pdfs=pdfs[:25],
        )
