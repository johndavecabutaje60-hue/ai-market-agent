"""Fetch a web page and extract its readable text.

Usage:
    .venv\\Scripts\\python.exe tools\\fetch_page.py <url> --project <slug> [--max-chars 15000]

Saves the full cleaned text to .tmp/research/<slug>/pages/<name>.txt and prints
the first --max-chars characters. Exits with code 1 and a clear message on failure.
"""

import argparse
import hashlib
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
# Some sites (e.g. carmudi.com.ph) block non-browser agents; others (e.g. Wikipedia)
# block generic browser agents from scripts. Try the browser one first, then fall back.
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
    "ResearchAgent/1.0 (python-requests)",
]
DROP_TAGS = ["script", "style", "noscript", "svg", "iframe", "nav", "form", "button"]
BLOCK_TAGS = ["p", "div", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article",
              "header", "footer", "blockquote", "pre", "table", "ul", "ol", "dd", "dt"]


def extract_text(html: bytes) -> tuple[str, str]:
    # Pass raw bytes: BeautifulSoup reads the page's <meta charset>. requests falls back to
    # ISO-8859-1 when the header has no charset, which garbles UTF-8 (e.g. ₱ -> â±).
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else ""
    for tag in soup(DROP_TAGS):
        tag.decompose()
    root = soup.find("main") or soup.find("article") or soup.body or soup
    # Line breaks only after block elements, so inline links/bold text stay in their sentence.
    for block in root.find_all(BLOCK_TAGS):
        block.append("\n")
    for br in root.find_all("br"):
        br.replace_with("\n")
    lines = (re.sub(r"\s+", " ", line).strip() for line in root.get_text().splitlines())
    return title, "\n".join(line for line in lines if line)


def page_filename(url: str) -> str:
    parsed = urlparse(url)
    stem = re.sub(r"[^a-zA-Z0-9]+", "-", f"{parsed.netloc}{parsed.path}").strip("-")[:80]
    return f"{stem}-{hashlib.sha1(url.encode()).hexdigest()[:8]}.txt"


def get(url: str) -> requests.Response:
    resp = None
    for ua in USER_AGENTS:
        resp = requests.get(url, headers={"User-Agent": ua, "Accept-Language": "en-US,en;q=0.9"}, timeout=25)
        if resp.status_code not in (403, 429):
            break
    resp.raise_for_status()
    return resp


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--project", required=True, help="research slug, e.g. competitor-prices-qc")
    parser.add_argument("--max-chars", type=int, default=15000)
    args = parser.parse_args()

    try:
        resp = get(args.url)
    except requests.RequestException as exc:
        sys.exit(f"FETCH FAILED: {args.url}\n{exc}")

    ctype = resp.headers.get("Content-Type", "")
    if "html" in ctype:
        title, text = extract_text(resp.content)
    elif ctype.startswith("text/") or "json" in ctype:
        title, text = "", resp.text
    else:
        sys.exit(f"UNSUPPORTED CONTENT TYPE: {ctype} ({args.url})")

    if len(text) < 200:
        print("WARNING: very little text extracted; page probably needs JavaScript or login.")

    out_dir = ROOT / ".tmp" / "research" / args.project / "pages"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / page_filename(args.url)
    out_file.write_text(f"URL: {args.url}\nTITLE: {title}\n\n{text}", encoding="utf-8")

    print(f"URL: {args.url}\nTITLE: {title}\nSAVED: {out_file} ({len(text)} chars)\n")
    print(text[: args.max_chars])
    if len(text) > args.max_chars:
        print(f"\n[... truncated; full text in {out_file}]")


if __name__ == "__main__":
    main()
