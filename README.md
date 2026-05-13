# ancientbooks-fetch

从 [中华经典古籍库](https://jingdian.ancientbooks.cn) 下载文章全文，导出为 HTML / PDF / TXT。

## 原理

网站是 Vue SPA，直接用 curl 只能拿到空的 `<div id="app">`。真实内容通过 `/v1/` REST API 返回，需要登录后的 SESSION cookie 鉴权。文本使用自定义 .woff 字体编码（载体字符 → 定制字体渲染 → 正确字形），因此需要在浏览器中加载字体才能看到正确文字。

## 安装

```bash
pip install requests beautifulsoup4

# 可选：PDF 导出需要
pip install playwright && playwright install chromium
```

## 使用

```bash
# 方式一：直接给文章 URL
python3 fetch_article.py \
  --session "<SESSION>" \
  --url "https://jingdian.ancientbooks.cn/6/1506875?article=4775847"

# 方式二：指定 ID
python3 fetch_article.py \
  --session "<SESSION>" \
  --lib 6 --article 4775847 --book 1506875

# 自定义输出目录
python3 fetch_article.py \
  --session "<SESSION>" \
  --url "..." \
  --output ~/Documents
```

### 获取 SESSION Cookie

1. 浏览器登录 https://jingdian.ancientbooks.cn
2. 打开 DevTools → Application → Cookies → jingdian.ancientbooks.cn
3. 复制 `SESSION` 字段的值（base64 编码的 UUID）

```bash
# 也支持从环境变量读取
export ANCIENTBOOKS_SESSION="ZThhM..."
python3 fetch_article.py --session "$ANCIENTBOOKS_SESSION" --url "..."
```

## 输出

| 格式 | 说明 |
|------|------|
| `.html` | 自包含页面，含字体引用，浏览器打开即可看到正确渲染的文字 |
| `.txt`  | 纯文本提取（99%+ 可读，少数生僻字依赖字体渲染） |
| `.pdf`  | Playwright 渲染的 PDF（需安装 Playwright） |

## URL 结构

```
https://jingdian.ancientbooks.cn/{libId}/{bookId}?article={articleId}
```

- `libId` — 数据库 ID（第一个路径段）
- `bookId` — 图书 ID（第二个路径段）
- `articleId` — 文章 ID（article 查询参数）

## API 端点

| 端点 | 说明 |
|------|------|
| `GET /v1/articles/{id}?libId={libId}` | 获取文章内容和字体信息 |
| `GET /v1/books/{id}?libId={libId}&isBook=true` | 获取图书元数据 |

必需请求头：
```
X-Requested-With: XMLHttpRequest
siteid: 1
Cookie: SESSION=<token>
```

## 常见问题

**"command not found: python3"** — 确保 Python 3.9+ 已安装。

**"No permission to view full article"** — SESSION cookie 过期，重新从浏览器获取。

**HTML 打开后文字乱码** — 字体 CDN (c.docj.cn) 需要网络连接，确保浏览器能访问外网。

**PDF 生成失败** — 安装 Playwright: `pip install playwright && playwright install chromium`

## 作为 Claude Code Skill 使用

此仓库也是一个 Claude Code skill，放在 `~/.claude/skills/ancientbooks-fetch/` 下即可自动加载。对话中提到古籍库链接或下载需求时会自动触发。
