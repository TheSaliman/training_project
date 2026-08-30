"""HTML -> compact plain text for LLM consumption.

Keeps high-signal head metadata (title, og:*) plus visible body text with
block-level line breaks; strips scripts, styles, and site chrome. Truncation
happens at a word boundary so the model never sees a cut-off token.
"""

import re

from bs4 import BeautifulSoup

_STRIP_TAGS = ("script", "style", "noscript", "iframe", "svg", "canvas", "template", "select")
_CHROME_TAGS = ("nav", "footer", "aside", "form")
_META_HINTS = ("og:title", "og:description", "og:image", "og:site_name")

_WS_RE = re.compile(r"[ \t]+")
_BLANK_RE = re.compile(r"\n{3,}")


def _meta_lines(soup: BeautifulSoup) -> list[str]:
    lines = []
    if soup.title:
        t = soup.title.get_text(" ", strip=True)
        if t:
            lines.append(f"<page-title> {t}")
    for name in _META_HINTS:
        tag = soup.find("meta", attrs={"property": name}) or soup.find("meta", attrs={"name": name})
        if tag and tag.get("content"):
            content = tag["content"].strip()
            if content:
                lines.append(f"<meta {name}> {content}")
    return lines


def html_to_text(html: str, max_chars: int = 12000) -> str:
    soup = BeautifulSoup(html, "lxml")

    for tag_name in _STRIP_TAGS:
        for el in soup.find_all(tag_name):
            el.decompose()

    head_lines = _meta_lines(soup)

    root = soup.body or soup
    for tag_name in _CHROME_TAGS:
        for el in root.find_all(tag_name):
            el.decompose()
    # hidden containers (display:none blocks) still yield text via get_text
    for el in root.find_all(attrs={"style": re.compile(r"display\s*:\s*none", re.I)}):
        el.decompose()
    for el in root.find_all(attrs={"hidden": True}):
        el.decompose()

    body = root.get_text("\n", strip=True)
    lines = [ln.strip() for ln in body.splitlines()]
    lines = [ln for ln in lines if ln]
    text = "\n".join(lines)
    text = _WS_RE.sub(" ", text)
    text = _BLANK_RE.sub("\n\n", text).strip()

    full = "\n".join([*head_lines, "", text]) if head_lines else text

    if len(full) <= max_chars:
        return full
    cut = full[:max_chars]
    # back off to the last whitespace so words/tokens aren't severed
    sp = cut.rfind(" ")
    return cut[:sp] if sp > max_chars // 2 else cut
