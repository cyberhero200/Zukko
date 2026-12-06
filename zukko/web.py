"""Tiny web research tools (no API keys, stdlib only).

search(query)  -> [{"title", "url", "snippet"}]   via DuckDuckGo's HTML page
read(url)      -> readable text of a web page (scripts/styles removed, ~5000 chars)
Everything returned is untrusted data for the agent, never instructions.
"""

from __future__ import annotations

import html
import re
import urllib.parse
import urllib.request

from .net import urlopen

UA = "Mozilla/5.0 (Zukko assistant; +https://github.com/cyberhero200/zukko)"


def _get(url: str, limit: int = 600_000, timeout: int = 12) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "uz,en;q=0.8,ru;q=0.6"})
    with urlopen(req, timeout=timeout) as r:
        raw = r.read(limit)
        charset = r.headers.get_content_charset() or "utf-8"
    return raw.decode(charset, errors="replace")


def _clean(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def search(query: str, n: int = 5):
    page = _get("https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(query))
    links = re.findall(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', page, re.S)
    snippets = re.findall(r'class="result__snippet"[^>]*>(.*?)</a>', page, re.S)
    out = []
    for i, (href, title) in enumerate(links):
        if "uddg=" in href:
            href = urllib.parse.unquote(href.split("uddg=")[1].split("&")[0])
        if href.startswith("//"):
            href = "https:" + href
        if "duckduckgo.com/y.js" in href:  # ads
            continue
        out.append({"title": _clean(title), "url": href, "snippet": _clean(snippets[i]) if i < len(snippets) else ""})
        if len(out) >= n:
            break
    return out


def read(url: str, max_chars: int = 5000) -> str:
    if not re.match(r"^https?://", url):
        url = "https://" + url
    page = _get(url)
    page = re.sub(r"(?is)<(script|style|noscript|svg|header|footer|nav)[^>]*>.*?</\1>", " ", page)
    title = re.search(r"(?is)<title[^>]*>(.*?)</title>", page)
    text = re.sub(r"(?i)<(br|p|div|li|h[1-6]|tr)[^>]*>", "\n", page)
    text = _clean(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text).strip()
    head = (_clean(title.group(1)) + "\n") if title else ""
    return (head + text)[:max_chars]
