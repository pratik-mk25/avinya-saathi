"""Safe, opt-in public web search fallback for Avinya Saathi.

Uses official, API-key-free public JSON endpoints (Wikipedia MediaWiki API +
DuckDuckGo Instant Answer JSON API) with strict SSRF URL validation, short
timeouts, zero anti-bot/CAPTCHA scraping, and lexical relevance filtering so
fictional or nonsensical queries still abstain cleanly.
"""

from __future__ import annotations

import html
import re
from typing import Any
from urllib.parse import quote

import httpx

from avinya.scraper import validate_public_url

USER_AGENT = "AvinyaSaathi/1.0 (+https://github.com/pratik-mk25/avinya-saathi)"

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "about", "by", "can", "could",
    "do", "does", "explain", "for", "from", "give", "how", "i", "in", "into",
    "is", "it", "me", "more", "of", "on", "or", "please", "tell", "that", "the",
    "their", "there", "these", "this", "to", "what", "when", "where", "which",
    "who", "why", "will", "with", "would", "you", "your",
}

_HTML_TAG_RE = re.compile(r"<[^>]+>")


def _clean_text(raw: str) -> str:
    txt = html.unescape(_HTML_TAG_RE.sub(" ", raw or ""))
    return re.sub(r"\s+", " ", txt).strip()


def _meaningful_tokens(text: str) -> list[str]:
    toks = re.findall(r"[^\W_]{2,}", (text or "").lower(), flags=re.UNICODE)
    return [t for t in toks if t not in _STOPWORDS]


def _is_relevant_result(query: str, title: str, snippet: str) -> bool:
    """Reject tangential hits so fictional queries still abstain instead of hallucinating."""
    q_toks = _meaningful_tokens(query)
    if not q_toks:
        return False
    title_low = (title or "").lower()
    blob = f"{title_low} {(snippet or '').lower()}"
    # Guard against fictional/future-year fabricated events (e.g., "... 2029" / "... 2030")
    future_years = re.findall(r"\b(202[7-9]|20[3-9]\d)\b", query or "")
    if future_years and not any(y in blob for y in future_years):
        return False
    # High-precision phrase match directly in the page title (e.g., "PID controller")
    if len(q_toks) >= 2:
        for i in range(len(q_toks) - 1):
            bigram = f"{q_toks[i]} {q_toks[i + 1]}"
            if bigram in title_low:
                return True
    hits = sum(1 for tok in set(q_toks) if tok in blob)
    unique_q = len(set(q_toks))
    if unique_q <= 2:
        return hits >= 1
    if unique_q <= 4:
        return hits >= 2
    return hits >= max(2, int(unique_q * 0.4))


def _search_duckduckgo_instant(
    client: httpx.Client,
    query: str,
) -> list[dict[str, str]]:
    url = f"https://api.duckduckgo.com/?q={quote(query)}&format=json&no_html=1&skip_disambig=1"
    if validate_public_url(url):
        return []
    try:
        resp = client.get(url)
        if resp.status_code not in (200, 202):
            return []
        data = resp.json()
    except Exception:
        return []

    results: list[dict[str, str]] = []
    abstract = _clean_text(str(data.get("AbstractText") or data.get("Abstract") or ""))
    heading = _clean_text(str(data.get("Heading") or query))
    abs_url = str(data.get("AbstractURL") or "").strip()
    if abstract and abs_url and not validate_public_url(abs_url):
        results.append(
            {
                "title": heading or query,
                "snippet": abstract[:600],
                "url": abs_url,
                "source": str(data.get("AbstractSource") or "DuckDuckGo Instant"),
            }
        )

    for topic in data.get("RelatedTopics") or []:
        if len(results) >= 2:
            break
        if isinstance(topic, dict) and topic.get("Text") and topic.get("FirstURL"):
            t_url = str(topic["FirstURL"]).strip()
            t_txt = _clean_text(str(topic["Text"]))
            if t_txt and not validate_public_url(t_url):
                title_part = t_txt.split(" - ")[0][:90] if " - " in t_txt else heading
                results.append(
                    {
                        "title": title_part or query,
                        "snippet": t_txt[:450],
                        "url": t_url,
                        "source": "DuckDuckGo Instant",
                    }
                )
    return results


def _search_wikipedia(
    client: httpx.Client,
    query: str,
    wiki_lang: str = "en",
    limit: int = 3,
) -> list[dict[str, str]]:
    api_url = (
        f"https://{wiki_lang}.wikipedia.org/w/api.php"
        f"?action=query&list=search&srsearch={quote(query)}&srlimit={limit}&format=json&utf8=1"
    )
    if validate_public_url(api_url):
        return []
    try:
        resp = client.get(api_url)
        if resp.status_code != 200:
            return []
        payload = resp.json()
        if payload.get("error"):
            return []
        hits = payload.get("query", {}).get("search", []) or []
    except Exception:
        return []

    if not hits:
        return []

    page_ids = [str(h["pageid"]) for h in hits if h.get("pageid")]
    extracts_by_id: dict[str, str] = {}
    if page_ids:
        ext_url = (
            f"https://{wiki_lang}.wikipedia.org/w/api.php"
            f"?action=query&prop=extracts&exintro=1&explaintext=1&exchars=650"
            f"&pageids={'|'.join(page_ids)}&format=json&utf8=1"
        )
        if not validate_public_url(ext_url):
            try:
                ext_resp = client.get(ext_url)
                if ext_resp.status_code == 200:
                    pages = ext_resp.json().get("query", {}).get("pages", {}) or {}
                    for pid, pinfo in pages.items():
                        ext = _clean_text(str(pinfo.get("extract") or ""))
                        if ext:
                            extracts_by_id[str(pid)] = ext
            except Exception:
                pass

    results: list[dict[str, str]] = []
    for h in hits:
        title = _clean_text(str(h.get("title") or ""))
        pid = str(h.get("pageid") or "")
        snippet = extracts_by_id.get(pid) or _clean_text(str(h.get("snippet") or ""))
        if not title or not snippet:
            continue
        page_url = f"https://{wiki_lang}.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}"
        if validate_public_url(page_url):
            continue
        results.append(
            {
                "title": title,
                "snippet": snippet[:650],
                "url": page_url,
                "source": f"Wikipedia ({wiki_lang.upper()})",
            }
        )
    return results


def search_public_web(
    query: str,
    language_code: str = "en-IN",
    max_results: int = 3,
    timeout_s: float = 4.5,
) -> list[dict[str, str]]:
    """Query safe public JSON web sources (Wikipedia + DuckDuckGo Instant) with SSRF & relevance guards."""
    cleaned_query = re.sub(r"\s+", " ", (query or "").strip())
    if len(cleaned_query) < 3:
        return []

    raw_results: list[dict[str, str]] = []
    q_toks = _meaningful_tokens(cleaned_query)
    kw_query = " ".join(q_toks[:5]) if q_toks else cleaned_query
    short_query = " ".join(q_toks[:2]) if len(q_toks) >= 3 else ""
    acronyms = [w for w in re.findall(r"\b[A-Z]{2,8}\b", cleaned_query) if w not in {"AI", "US", "UK", "OK"}]
    try:
        with httpx.Client(
            timeout=timeout_s,
            follow_redirects=True,
            headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        ) as client:
            if acronyms:
                raw_results.extend(_search_duckduckgo_instant(client, acronyms[0]))
                raw_results.extend(_search_wikipedia(client, acronyms[0], wiki_lang="en", limit=2))
            raw_results.extend(_search_duckduckgo_instant(client, kw_query))
            raw_results.extend(_search_wikipedia(client, kw_query, wiki_lang="en", limit=3))
            if len(raw_results) < 2 and short_query:
                raw_results.extend(_search_duckduckgo_instant(client, short_query))
                raw_results.extend(_search_wikipedia(client, short_query, wiki_lang="en", limit=3))
            if not raw_results and language_code in ("hi-IN", "mr-IN"):
                w_lang = "hi" if language_code == "hi-IN" else "mr"
                raw_results.extend(_search_wikipedia(client, kw_query, wiki_lang=w_lang, limit=2))
    except Exception:
        return []

    deduped: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    for item in raw_results:
        u = item.get("url", "").strip()
        if not u or u in seen_urls or validate_public_url(u):
            continue
        if not _is_relevant_result(cleaned_query, item.get("title", ""), item.get("snippet", "")):
            continue
        seen_urls.add(u)
        deduped.append(item)
        if len(deduped) >= max_results:
            break
    return deduped
