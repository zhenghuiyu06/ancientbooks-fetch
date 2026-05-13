#!/usr/bin/env python3
"""
Fetch article content from jingdian.ancientbooks.cn and export as HTML/PDF/TXT.

Usage:
    python3 fetch_article.py --session <SESSION> --url <URL> [--output <DIR>]
    python3 fetch_article.py --session <SESSION> --lib <ID> --article <ID> [--book <ID>]

The SESSION cookie value is a base64-encoded UUID from the user's browser.
Find it in DevTools → Application → Cookies → jingdian.ancientbooks.cn → SESSION.
"""

import argparse
import base64
import json
import os
import re
import sys
import requests
from bs4 import BeautifulSoup

API_BASE = "https://jingdian.ancientbooks.cn/v1/"
FONT_BASE = "https://c.docj.cn/font"


def build_headers(session_token):
    return {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        "X-Requested-With": "XMLHttpRequest",
        "siteid": "1",
        "Cookie": f"SESSION={session_token}",
    }


def parse_url(url):
    """Extract libId, bookId, articleId from an ancientbooks.cn URL.

    Examples:
        https://jingdian.ancientbooks.cn/6/1506875?article=4775847
        → libId=6, bookId=1506875, articleId=4775847
    """
    m = re.match(r"https?://jingdian\.ancientbooks\.cn/(\d+)/(\d+)\?article=(\d+)", url)
    if not m:
        raise ValueError(f"Cannot parse URL: {url}")
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def fetch_article(article_id, lib_id, headers):
    """Fetch article data from the API."""
    resp = requests.get(
        f"{API_BASE}articles/{article_id}",
        params={"libId": lib_id},
        headers=headers,
        timeout=60,
    )
    resp.raise_for_status()
    data = resp.json()
    if not data.get("success"):
        raise RuntimeError(f"Article API error: {data.get('message')}")
    article = data["data"]
    if not article.get("hasPerm"):
        reason = article.get("noPermReason", "unknown")
        raise RuntimeError(
            f"No permission to view full article (reason={reason}). "
            "The SESSION cookie may be expired or invalid."
        )
    return article, data.get("fonts", {})


def fetch_book(book_id, lib_id, headers):
    """Fetch book metadata from the API."""
    resp = requests.get(
        f"{API_BASE}books/{book_id}",
        params={"libId": lib_id, "isBook": True},
        headers=headers,
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    if data.get("success"):
        return data.get("data", {})
    return {}


def build_html(article, fonts, book_info):
    """Build a self-contained HTML document with font references."""
    font_css = ""
    all_fams, ext_fams = [], []

    for key in ["all", "ext"]:
        if key not in fonts:
            continue
        fi = fonts[key]
        families = []
        for pid in fi.get("pathArray", []):
            url = f"{FONT_BASE}/{fi['folder']}/{fi['md5']}/{pid}.woff"
            family_name = f"Font{pid}"
            families.append(family_name)
            font_css += (
                f'@font-face{{font-family:"{family_name}";'
                f'src:url("{url}") format("woff");'
                f'font-display:block;}}\n'
            )
        if key == "all":
            all_fams = families
        else:
            ext_fams = families

    combined = ",".join(f'"{f}"' for f in ext_fams + all_fams)

    book_title = book_info.get("webTitle") or book_info.get("title") or ""
    article_title = article.get("webTitle") or article.get("title") or ""
    author = article.get("author", "").strip()

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{article_title} - {book_title}</title>
<style>
{font_css}
body{{
    font-family:{combined},"Songti SC","SimSun",serif;
    font-size:16px;line-height:2;max-width:780px;
    margin:0 auto;padding:30px 20px;color:#333;background:#fff;
}}
.book-title{{text-align:center;font-size:20px;font-weight:bold;margin-bottom:6px;}}
.article-title{{text-align:center;font-size:18px;font-weight:bold;margin-bottom:4px;}}
.author{{text-align:center;font-size:14px;color:#666;margin-bottom:24px;}}
.fontHuge{{font-size:20px;font-weight:bold;text-align:center;margin:16px 0;}}
.zhu{{font-size:14px;color:#555;}}
.pageTag{{color:#999;font-size:11px;font-style:normal;}}
</style>
</head>
<body>
<div class="book-title">{book_title}</div>
<div class="article-title">{article_title}</div>
<div class="author">{author}</div>
<hr>
<div class="content">{article['txt']}</div>
</body>
</html>"""


def extract_text(html_content):
    """Extract plain text from article HTML."""
    soup = BeautifulSoup(html_content, "html.parser")
    text = soup.get_text()
    # Collapse multiple blank lines
    lines = [l.strip() for l in text.split("\n")]
    return "\n".join(l for l in lines if l)


def render_pdf(html_content, output_path):
    """Render HTML to PDF using Playwright if available."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("  [skip] Playwright not installed. Install with: pip3 install playwright && playwright install chromium")
        return False

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.set_content(html_content, wait_until="domcontentloaded")
            page.wait_for_timeout(3000)
            page.pdf(
                path=output_path,
                format="A4",
                margin={"top": "2cm", "bottom": "2cm", "left": "2.5cm", "right": "2.5cm"},
            )
            browser.close()
        return True
    except Exception as e:
        print(f"  [skip] PDF rendering failed: {e}")
        return False


def safe_filename(title):
    """Remove problematic characters from filename."""
    title = title.strip().replace("/", "_").replace("\\", "_").replace(":", "_")
    title = re.sub(r'[\*\?"<>|]', '', title)
    return title or "article"


def main():
    parser = argparse.ArgumentParser(
        description="Fetch article from jingdian.ancientbooks.cn and export as HTML/PDF/TXT"
    )
    parser.add_argument("--session", required=True, help="SESSION cookie value (base64-encoded UUID)")
    parser.add_argument("--url", help="Full article URL (e.g. https://jingdian.ancientbooks.cn/6/1506875?article=4775847)")
    parser.add_argument("--lib", type=int, help="Library ID (first path segment in URL)")
    parser.add_argument("--article", type=int, help="Article ID (article query param)")
    parser.add_argument("--book", type=int, help="Book ID (second path segment in URL, optional)")
    parser.add_argument("--output", default=os.path.expanduser("~/Desktop"), help="Output directory (default: ~/Desktop)")
    parser.add_argument("--no-pdf", action="store_true", help="Skip PDF generation")
    parser.add_argument("--no-txt", action="store_true", help="Skip TXT generation")

    args = parser.parse_args()

    # Determine IDs from URL or explicit args
    if args.url:
        lib_id, book_id, article_id = parse_url(args.url)
    elif args.lib and args.article:
        lib_id = args.lib
        article_id = args.article
        book_id = args.book
    else:
        parser.error("Either --url or --lib and --article must be provided")

    headers = build_headers(args.session)
    output_dir = os.path.expanduser(args.output)
    os.makedirs(output_dir, exist_ok=True)

    # Fetch article
    print(f"Fetching article {article_id} (lib={lib_id})...")
    article, fonts = fetch_article(article_id, lib_id, headers)
    title = article.get("webTitle") or article.get("title") or "article"
    author = article.get("author", "").strip()
    txt_len = len(article.get("txt", ""))
    has_perm = article.get("hasPerm", False)
    print(f"  Title: {title}")
    print(f"  Author: {author}")
    print(f"  Content: {txt_len} chars (full access: {has_perm})")

    # Fetch book info
    book_info = {}
    if book_id:
        print(f"Fetching book {book_id}...")
        try:
            book_info = fetch_book(book_id, lib_id, headers)
            print(f"  Book: {book_info.get('webTitle') or book_info.get('title') or 'N/A'}")
        except Exception as e:
            print(f"  [warn] Could not fetch book info: {e}")

    # Build safe filename
    fname = safe_filename(title)
    base = os.path.join(output_dir, fname)

    # Generate HTML
    html_path = f"{base}.html"
    html_content = build_html(article, fonts, book_info)
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"HTML: {html_path} ({len(html_content)/1024:.0f} KB)")

    # Generate TXT
    if not args.no_txt:
        txt_path = f"{base}.txt"
        text_content = extract_text(article["txt"])
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(f"{book_info.get('webTitle') or book_info.get('title') or ''}\n")
            f.write(f"{title}\n")
            f.write(f"{author}\n")
            f.write("=" * 60 + "\n\n")
            f.write(text_content)
        print(f"TXT:  {txt_path} ({len(text_content)} chars)")

    # Generate PDF
    if not args.no_pdf:
        pdf_path = f"{base}.pdf"
        print("Rendering PDF...")
        if render_pdf(html_content, pdf_path):
            print(f"PDF:  {pdf_path}")
        else:
            print("  PDF generation skipped (install playwright for PDF support)")

    print("\nDone. Open the HTML file in a browser for correctly rendered text.")
    print("Note: Fonts load from a CDN (c.docj.cn) and require network access.")


if __name__ == "__main__":
    main()
