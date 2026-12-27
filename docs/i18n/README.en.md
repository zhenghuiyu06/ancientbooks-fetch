# ancientbooks-fetch

> 🌐 **Languages**: [简体中文](../../README.md) | **English** | [日本語](./README.ja.md) | [한국어](./README.ko.md)

Fetch full-text articles from [Zhonghua Classic Ancient Books Database (中华经典古籍库)](https://jingdian.ancientbooks.cn) and export them as **HTML / PDF / TXT** with proper custom font rendering. Also works out of the box as a Claude Code Skill.

## How It Works

`jingdian.ancientbooks.cn` is a Vue Single-Page Application (SPA), so fetching a page URL directly with `curl` or `wget` only returns an empty `<div id="app">` shell.

1. **Authenticated REST API**: Real article content is served via `/v1/` REST API endpoints and requires a valid `SESSION` cookie from a logged-in browser session (without authentication, `hasPerm` is `false` and only a ~600-character preview is returned).
2. **Custom `.woff` Font Obfuscation**: To prevent plain-text copying, characters in the returned `data.txt` are Unicode "carrier" code points that only display their true glyphs when rendered with per-request custom `.woff` fonts (`https://c.docj.cn/font/{folder}/{md5}/{pathId}.woff`).
3. **Accurate Rendering & Export**: [`fetch_article.py`](../../fetch_article.py) retrieves the article body, book metadata, and dynamic font descriptors (`fonts.all` and `fonts.ext`), generates a self-contained HTML page with `@font-face` rules, extracts clean plain text, and optionally renders an A4 PDF via headless Chromium (Playwright).

## Installation

Requires **Python 3.9+**.

```bash
pip install requests beautifulsoup4

# Optional: required for PDF export
pip install playwright && playwright install chromium
```

## Usage

### Fetch Articles via CLI

```bash
# Option 1: Pass the full article URL directly
python3 fetch_article.py \
  --session "<SESSION>" \
  --url "https://jingdian.ancientbooks.cn/6/1506875?article=4775847"

# Option 2: Specify IDs explicitly
python3 fetch_article.py \
  --session "<SESSION>" \
  --lib 6 --article 4775847 --book 1506875

# Specify a custom output directory (defaults to ~/Desktop)
python3 fetch_article.py \
  --session "<SESSION>" \
  --url "https://jingdian.ancientbooks.cn/6/1506875?article=4775847" \
  --output ~/Documents

# Skip PDF or TXT generation if not needed
python3 fetch_article.py \
  --session "<SESSION>" \
  --url "https://jingdian.ancientbooks.cn/6/1506875?article=4775847" \
  --no-pdf --no-txt
```

### CLI Options

| Option | Required | Default | Description |
|--------|----------|---------|-------------|
| `--session` | Yes | — | `SESSION` cookie value (base64-encoded UUID) from your logged-in browser |
| `--url` | Either `--url` or `--lib` + `--article` | — | Full article URL (e.g. `https://jingdian.ancientbooks.cn/6/1506875?article=4775847`) |
| `--lib` | With `--article` | — | Library / database ID (first path segment in the URL) |
| `--article` | With `--lib` | — | Article ID (`article` query parameter in the URL) |
| `--book` | No | — | Book ID (second path segment in the URL, used to fetch book title metadata) |
| `--output` | No | `~/Desktop` | Directory where exported files are saved |
| `--no-pdf` | No | `False` | Skip PDF generation |
| `--no-txt` | No | `False` | Skip TXT generation |

### Getting the `SESSION` Cookie

1. Log in to [https://jingdian.ancientbooks.cn](https://jingdian.ancientbooks.cn) in your browser.
2. Open **DevTools** → **Application** → **Cookies** → `jingdian.ancientbooks.cn`.
3. Copy the value of the `SESSION` cookie (a base64-encoded UUID).

```bash
# Tip: store it in an environment variable for convenience
export ANCIENTBOOKS_SESSION="ZThhM..."
python3 fetch_article.py --session "$ANCIENTBOOKS_SESSION" --url "..."
```

## Output Formats

| Format | Filename | Description |
|--------|----------|-------------|
| `.html` | `{title}.html` | Self-contained HTML page with `@font-face` rules and clean typography; open in a browser to view accurately rendered text |
| `.txt` | `{title}.txt` | Plain-text extraction including book title, article title, author, and body (99%+ readable; a few rare carrier glyphs rely on font rendering) |
| `.pdf` | `{title}.pdf` | A4 PDF rendered via Playwright with custom web fonts loaded (requires Playwright + Chromium) |

## URL Structure & API Reference

### URL Pattern

```text
https://jingdian.ancientbooks.cn/{libId}/{bookId}?article={articleId}
```

- `libId` — Database / library ID (first path segment)
- `bookId` — Book ID (second path segment)
- `articleId` — Article ID (`article` query parameter)

### API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /v1/articles/{id}?libId={libId}` | Fetch article body (`data.txt`), metadata (`title`, `webTitle`, `author`, `hasPerm`), and custom font mappings (`fonts.all`, `fonts.ext`) |
| `GET /v1/books/{id}?libId={libId}&isBook=true` | Fetch book metadata (`title`, `webTitle`, etc.) |

Required HTTP headers:

```http
X-Requested-With: XMLHttpRequest
siteid: 1
Cookie: SESSION=<token>
```

> **Note on Font URLs**: Font URLs (`https://c.docj.cn/font/{folder}/{md5}/{pathId}.woff`) contain per-request `md5` hashes and path IDs that change across API calls. Do not cache `.woff` files across sessions; re-run the script if old font links expire.

## Use as a Claude Code Skill

This repository also serves as a Claude Code skill (defined in [`SKILL.md`](../../SKILL.md)). Place the repository under `~/.claude/skills/ancientbooks-fetch/` and Claude Code will automatically load and trigger it whenever you share an `ancientbooks.cn` URL or ask to download/export classical Chinese texts from the database.

```bash
mkdir -p ~/.claude/skills
git clone https://github.com/zhenghuiyu06/ancientbooks-fetch.git ~/.claude/skills/ancientbooks-fetch
```

## Project Structure

```text
ancientbooks-fetch/
├── fetch_article.py   # CLI tool for API fetching and HTML / TXT / PDF export
├── SKILL.md           # Claude Code Skill specification & API reference
└── README.md          # Project documentation
```

## Troubleshooting

- **`"command not found: python3"`** — Ensure Python 3.9+ is installed and available in your `PATH`.
- **`"No permission to view full article"`** — Your `SESSION` cookie has expired or your account lacks access; log in again in your browser and copy a fresh `SESSION` value.
- **Garbled text when opening the `.html` file** — Custom fonts are loaded from the CDN (`c.docj.cn`), which requires internet access. Make sure your browser is online; if the per-request font URLs have expired, re-fetch the article.
- **PDF generation skipped or failed** — Install Playwright and Chromium: `pip install playwright && playwright install chromium`.
