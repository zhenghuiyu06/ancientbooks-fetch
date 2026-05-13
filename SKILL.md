---
name: ancientbooks-fetch
description: Use when the user wants to download, scrape, or export article content from jingdian.ancientbooks.cn (中华经典古籍库) — especially when they provide a URL like jingdian.ancientbooks.cn/6/1506875?article=4775847, say "下载古籍内容", "导出为docx/pdf", or report that curl/wget returns empty SPA shell or garbled text
---

# AncientBooks Fetch

## Overview

Download full article text from jingdian.ancientbooks.cn (中华经典古籍库) by calling its internal REST API, then export as HTML/PDF/TXT with correct font rendering. The site is a Vue SPA — direct curl on the page URL returns an empty `<div id="app">`. All content comes via `/v1/` API endpoints protected by a SESSION cookie.

## Quick Reference

| Step | Action |
|------|--------|
| 1. Get SESSION cookie | Ask user to provide it (or extract from browser) |
| 2. Parse URL | Extract `libId` (first path segment) and `articleId` (query param) |
| 3. Fetch article | `GET /v1/articles/{articleId}?libId={libId}` |
| 4. Fetch book info | `GET /v1/books/{bookId}?libId={libId}&isBook=true` |
| 5. Generate HTML | Inline font @font-face rules + article HTML content |
| 6. Export | HTML (browser), PDF (Playwright), or TXT (raw) |

## Required Headers

Every API request needs these headers:

```python
HEADERS = {
    "User-Agent": "Mozilla/5.0",
    "X-Requested-With": "XMLHttpRequest",
    "siteid": "1",
    "Cookie": f"SESSION={session_token}",
}
```

The SESSION cookie value is a **base64-encoded UUID** that the user must provide from their logged-in browser session. Without it, `hasPerm` will be `false` and only a ~600-char preview is returned.

## URL Parsing

From `https://jingdian.ancientbooks.cn/6/1506875?article=4775847`:

```
libId     = 6        (first path segment after domain)
bookId    = 1506875  (second path segment)
articleId = 4775847  (article query parameter)
```

## API Responses

### Article endpoint: `GET /v1/articles/{articleId}?libId={libId}`

Key response fields:
- `data.txt` — HTML string with article body
- `data.title` / `data.webTitle` — article title
- `data.author` — author string
- `data.hasPerm` — `true` when authenticated
- `data.isDelayed` — `true` means font-based rendering needed
- `fonts.all` / `fonts.ext` — font file references for decoding

### Book endpoint: `GET /v1/books/{bookId}?libId={libId}&isBook=true`

Returns `data.title`, `data.webTitle`, and other metadata.

## Font Encoding

The site uses custom .woff fonts to protect text from copying. Characters in `data.txt` are "carrier" code points — Unicode CJK characters that display as DIFFERENT glyphs when rendered with the custom font. The correct glyphs only appear when the browser applies the font family.

**Critical:** Font URLs include per-request md5 hashes and path IDs that change with every API call. Do NOT cache font files across sessions.

Font URL pattern:
```
https://c.docj.cn/font/{folder}/{md5}/{pathId}.woff
```

To produce readable output, generate an HTML file with:
1. `@font-face` rules for all 8 font files (4 from `fonts.all` + 4 from `fonts.ext`)
2. The article's `data.txt` HTML content inside a `<div>` with the font family applied
3. Open in browser → fonts load → text renders correctly

## Implementation

Use the reusable script: `fetch_article.py` (in this skill directory).

```bash
python3 ~/.claude/skills/ancientbooks-fetch/fetch_article.py \
  --session "ZThhMzZjYzYtMGI2Yy00MzAwLTk5ZTEtOGVlMDhjNDE1ZWFm" \
  --url "https://jingdian.ancientbooks.cn/6/1506875?article=4775847" \
  --output ~/Desktop
```

Or invoke with article params directly:
```bash
python3 ~/.claude/skills/ancientbooks-fetch/fetch_article.py \
  --session "..." \
  --lib 6 --article 4775847 --book 1506875 \
  --output ~/Desktop
```

The script generates:
- `{title}.html` — self-contained HTML with inline fonts (for browser viewing)
- `{title}.txt` — plain text extraction (carrier chars visible, 99%+ readable)
- `{title}.pdf` — PDF rendered via Playwright (if available, with correct fonts)

## Common Mistakes

| Mistake | Fix |
|---------|-----|
| Forgetting `/v1/` prefix | API is at `/v1/articles/{id}`, not `/articles/{id}` |
| Missing headers | `X-Requested-With: XMLHttpRequest` and `siteid: 1` are required |
| Using wrong libId | Extract from URL: `jingdian.ancientbooks.cn/{libId}/{bookId}?article={articleId}` |
| Font CDN timeout | Fonts are per-request; re-fetch article API for fresh font URLs |
| Trying to decode carrier chars | Don't — let the browser render fonts. Font glyph comparison is unreliable |
| Embedding .woff in HTML fails | Use external font URLs from the most recent API response |

## When NOT to Use

- User doesn't have a valid SESSION cookie → direct them to log in first
- Site is a different古籍 platform (e.g., ctext.org, shidianguji.com) → different API structure
- User only needs a screenshot → simpler to use Playwright directly on the page URL
