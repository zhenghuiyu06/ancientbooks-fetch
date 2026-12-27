# ancientbooks-fetch

> 🌐 **语言 / Languages**: **简体中文** | [English](./docs/i18n/README.en.md) | [日本語](./docs/i18n/README.ja.md) | [한국어](./docs/i18n/README.ko.md)

从 [中华经典古籍库](https://jingdian.ancientbooks.cn) 下载文章全文，正确还原自定义字体渲染并导出为 **HTML / PDF / TXT**，同时支持作为 Claude Code Skill 开箱即用。

## 原理

网站是 Vue SPA（单页应用），直接用 `curl` 或 `wget` 请求页面 URL 只能拿到空的 `<div id="app">`。

1. **鉴权 REST API**：真实内容通过 `/v1/` REST API 返回，需要登录后的 `SESSION` cookie 鉴权（未鉴权时 `hasPerm` 为 `false`，仅返回约 600 字预览）。
2. **自定义 `.woff` 字体编码**：为防止直接复制，`data.txt` 中的字符采用了“载体字符”（Unicode 映射码位 → 定制 `.woff` 字体渲染 → 正确字形），且每次 API 请求返回的字体地址（`https://c.docj.cn/font/{folder}/{md5}/{pathId}.woff`）均包含动态 `md5` 与 `pathId`。
3. **自包含排版与多格式导出**：[`fetch_article.py`](./fetch_article.py) 会自动拉取文章正文、图书元数据与字体映射（`fonts.all` 与 `fonts.ext`），生成内联 `@font-face` 的 HTML 页面、提取纯文本 TXT，并可通过 Playwright 无头浏览器直接渲染出字形完全正确的 A4 PDF。

## 安装

需要 **Python 3.9+**。

```bash
pip install requests beautifulsoup4

# 可选：PDF 导出需要
pip install playwright && playwright install chromium
```

## 使用

### 命令行调用

```bash
# 方式一：直接给文章 URL
python3 fetch_article.py \
  --session "<SESSION>" \
  --url "https://jingdian.ancientbooks.cn/6/1506875?article=4775847"

# 方式二：指定 ID
python3 fetch_article.py \
  --session "<SESSION>" \
  --lib 6 --article 4775847 --book 1506875

# 自定义输出目录（默认输出到 ~/Desktop）
python3 fetch_article.py \
  --session "<SESSION>" \
  --url "https://jingdian.ancientbooks.cn/6/1506875?article=4775847" \
  --output ~/Documents

# 按需跳过 PDF 或 TXT 生成
python3 fetch_article.py \
  --session "<SESSION>" \
  --url "https://jingdian.ancientbooks.cn/6/1506875?article=4775847" \
  --no-pdf --no-txt
```

### 命令行参数说明

| 参数 | 必填 | 默认值 | 说明 |
|------|------|--------|------|
| `--session` | 是 | — | 浏览器登录后的 `SESSION` Cookie 值（base64 编码的 UUID） |
| `--url` | 与 `--lib` + `--article` 二选一 | — | 完整文章 URL（例如 `https://jingdian.ancientbooks.cn/6/1506875?article=4775847`） |
| `--lib` | 与 `--article` 配合 | — | 数据库 ID（URL 第一个路径段） |
| `--article` | 与 `--lib` 配合 | — | 文章 ID（URL 中的 `article` 查询参数） |
| `--book` | 否 | — | 图书 ID（URL 第二个路径段，用于获取书名元数据） |
| `--output` | 否 | `~/Desktop` | 导出文件保存目录 |
| `--no-pdf` | 否 | `False` | 跳过 PDF 生成 |
| `--no-txt` | 否 | `False` | 跳过 TXT 生成 |

### 获取 `SESSION` Cookie

1. 浏览器登录 [https://jingdian.ancientbooks.cn](https://jingdian.ancientbooks.cn)
2. 打开 **DevTools** → **Application** → **Cookies** → `jingdian.ancientbooks.cn`
3. 复制 `SESSION` 字段的值（base64 编码的 UUID）

```bash
# 也可存入环境变量方便复用
export ANCIENTBOOKS_SESSION="ZThhM..."
python3 fetch_article.py --session "$ANCIENTBOOKS_SESSION" --url "..."
```

## 输出

| 格式 | 文件名 | 说明 |
|------|--------|------|
| `.html` | `{title}.html` | 自包含页面，含 `@font-face` 字体引用与排版样式，浏览器打开即可看到正确渲染的文字 |
| `.txt` | `{title}.txt` | 纯文本提取（含书名、标题、作者与正文，99%+ 可读，少数生僻载体字依赖字体渲染） |
| `.pdf` | `{title}.pdf` | Playwright 加载定制字体后渲染的 A4 PDF（需安装 Playwright 及 Chromium） |

## URL 结构与 API 端点

### URL 结构

```text
https://jingdian.ancientbooks.cn/{libId}/{bookId}?article={articleId}
```

- `libId` — 数据库 ID（第一个路径段）
- `bookId` — 图书 ID（第二个路径段）
- `articleId` — 文章 ID（`article` 查询参数）

### API 端点

| 端点 | 说明 |
|------|------|
| `GET /v1/articles/{id}?libId={libId}` | 获取文章正文（`data.txt`）、元数据（`title` / `webTitle` / `author` / `hasPerm`）和字体信息（`fonts.all` / `fonts.ext`） |
| `GET /v1/books/{id}?libId={libId}&isBook=true` | 获取图书元数据（`title` / `webTitle` 等） |

必需请求头：

```http
X-Requested-With: XMLHttpRequest
siteid: 1
Cookie: SESSION=<token>
```

> **字体缓存说明**：字体 URL（`https://c.docj.cn/font/{folder}/{md5}/{pathId}.woff`）中的 `md5` 和 `pathId` 为单次 API 请求动态生成，请勿跨会话缓存字体文件；若历史 HTML 字体失效，重新运行脚本获取即可。

## 作为 Claude Code Skill 使用

此仓库也是一个 Claude Code Skill（见 [`SKILL.md`](./SKILL.md)），放在 `~/.claude/skills/ancientbooks-fetch/` 下即可自动加载。对话中提到中华经典古籍库链接或下载导出需求时会自动触发。

```bash
mkdir -p ~/.claude/skills
git clone https://github.com/zhenghuiyu06/ancientbooks-fetch.git ~/.claude/skills/ancientbooks-fetch
```

## 目录结构

```text
ancientbooks-fetch/
├── fetch_article.py   # 核心 API 抓取与 HTML / TXT / PDF 导出脚本
├── SKILL.md           # Claude Code Skill 技能定义与 API 规范
└── README.md          # 项目说明文档
```

## 常见问题

- **`"command not found: python3"`** — 确保 Python 3.9+ 已安装并加入 `PATH`。
- **`"No permission to view full article"`** — `SESSION` cookie 已过期或账号无全文权限，请重新从已登录的浏览器获取。
- **HTML 打开后文字乱码** — 字体 CDN（`c.docj.cn`）需要网络连接，请确保浏览器能正常联网；若单次请求的动态字体链接已过期，重新执行脚本即可。
- **PDF 生成失败或跳过** — 安装 Playwright 及浏览器内核：`pip install playwright && playwright install chromium`。
