# ancientbooks-fetch

> 🌐 **言語 / Languages**: [简体中文](../../README.md) | [English](./README.en.md) | **日本語** | [한국어](./README.ko.md)

[中華経典古籍庫（jingdian.ancientbooks.cn）](https://jingdian.ancientbooks.cn) から記事全文を取得し、独自カスタムフォントを正しく適用した状態で **HTML / PDF / TXT** としてエクスポートするツールです。コマンドライン（CLI）としてはもちろん、Claude Code の Skill としてもそのまま利用できます。

## 仕組み

サイト本体は Vue 製の SPA（Single-Page Application）であるため、`curl` や `wget` でページ URL を直接取得しても空の `<div id="app">` しか返されません。

1. **REST API とセッション認証**：実際の本文データは `/v1/` REST API から返却され、ログイン済みブラウザの `SESSION` Cookie による認証が必要です（未認証の場合は `hasPerm` が `false` となり、約 600 文字のプレビューのみ返されます）。
2. **カスタム `.woff` フォントによる文字難読化**：テキストの単純コピーを防ぐため、`data.txt` 内の文字は「キャリア文字（代替 Unicode コードポイント）」になっており、API リクエストごとに動的生成されるカスタム `.woff` フォント（`https://c.docj.cn/font/{folder}/{md5}/{pathId}.woff`）を適用して初めて正しい字形が表示されます。
3. **正確なレンダリングと出力**：[`fetch_article.py`](../../fetch_article.py) は記事本文・書籍メタデータ・フォント情報（`fonts.all` / `fonts.ext`）を取得し、`@font-face` を組み込んだ自己完結型 HTML、プレーンテキスト（TXT）、および Playwright（ヘッドレス Chromium）でレンダリングした A4 サイズ PDF を出力します。

## インストール

**Python 3.9 以上**が必要です。

```bash
pip install requests beautifulsoup4

# オプション：PDF エクスポートを行う場合
pip install playwright && playwright install chromium
```

## 使い方

### コマンドラインから実行

```bash
# 方法1：記事 URL を直接指定する
python3 fetch_article.py \
  --session "<SESSION>" \
  --url "https://jingdian.ancientbooks.cn/6/1506875?article=4775847"

# 方法2：各 ID を個別に指定する
python3 fetch_article.py \
  --session "<SESSION>" \
  --lib 6 --article 4775847 --book 1506875

# 出力先ディレクトリを指定する（デフォルトは ~/Desktop）
python3 fetch_article.py \
  --session "<SESSION>" \
  --url "https://jingdian.ancientbooks.cn/6/1506875?article=4775847" \
  --output ~/Documents

# PDF または TXT の生成をスキップする
python3 fetch_article.py \
  --session "<SESSION>" \
  --url "https://jingdian.ancientbooks.cn/6/1506875?article=4775847" \
  --no-pdf --no-txt
```

### コマンドライン引数一覧

| オプション | 必須 | デフォルト | 説明 |
|------------|------|------------|------|
| `--session` | はい | — | ログイン済みブラウザの `SESSION` Cookie 値（Base64 エンコードされた UUID） |
| `--url` | `--url` または `--lib` + `--article` | — | 記事の完全な URL（例：`https://jingdian.ancientbooks.cn/6/1506875?article=4775847`） |
| `--lib` | `--article` と併用 | — | データベース ID（URL の第 1 パスセグメント） |
| `--article` | `--lib` と併用 | — | 記事 ID（URL の `article` クエリパラメータ） |
| `--book` | いいえ | — | 書籍 ID（URL の第 2 パスセグメント。書名メタデータの取得に使用） |
| `--output` | いいえ | `~/Desktop` | エクスポート先ディレクトリ |
| `--no-pdf` | いいえ | `False` | PDF の生成をスキップ |
| `--no-txt` | いいえ | `False` | TXT の生成をスキップ |

### `SESSION` Cookie の取得方法

1. ブラウザで [https://jingdian.ancientbooks.cn](https://jingdian.ancientbooks.cn) にログインします。
2. 開発者ツール（DevTools）を開き、**Application** → **Cookies** → `jingdian.ancientbooks.cn` を選択します。
3. `SESSION` フィールドの値（Base64 エンコードされた UUID）をコピーします。

```bash
# 環境変数に保存しておくと便利です
export ANCIENTBOOKS_SESSION="ZThhM..."
python3 fetch_article.py --session "$ANCIENTBOOKS_SESSION" --url "..."
```

## 出力フォーマット

| 形式 | ファイル名 | 説明 |
|------|------------|------|
| `.html` | `{title}.html` | `@font-face` フォント定義と組版スタイルを含む自己完結型 HTML。ブラウザで開くと正しい字形で閲覧できます |
| `.txt` | `{title}.txt` | 書名・記事タイトル・著者・本文を抽出したプレーンテキスト（99% 以上判読可能。一部の希少な異体字・生僻字はフォント描画に依存します） |
| `.pdf` | `{title}.pdf` | Playwright でカスタムフォントを読み込んでレンダリングした A4 PDF（Playwright と Chromium のインストールが必要） |

## URL 構造と API 仕様

### URL 構造

```text
https://jingdian.ancientbooks.cn/{libId}/{bookId}?article={articleId}
```

- `libId` — データベース ID（第 1 パスセグメント）
- `bookId` — 書籍 ID（第 2 パスセグメント）
- `articleId` — 記事 ID（`article` クエリパラメータ）

### API エンドポイント

| エンドポイント | 説明 |
|----------------|------|
| `GET /v1/articles/{id}?libId={libId}` | 記事本文（`data.txt`）、メタデータ（`title` / `webTitle` / `author` / `hasPerm`）、フォント情報（`fonts.all` / `fonts.ext`）を取得 |
| `GET /v1/books/{id}?libId={libId}&isBook=true` | 書籍メタデータ（`title` / `webTitle` など）を取得 |

必須リクエストヘッダー：

```http
X-Requested-With: XMLHttpRequest
siteid: 1
Cookie: SESSION=<token>
```

> **フォント URL に関する注意**：フォント URL（`https://c.docj.cn/font/{folder}/{md5}/{pathId}.woff`）に含まれる `md5` と `pathId` は API 呼び出しごとに動的に変化します。セッションをまたいでフォントファイルをキャッシュせず、フォントが期限切れになった場合はスクリプトを再実行してください。

## Claude Code Skill としての利用

本リポジトリは Claude Code の Skill（[`SKILL.md`](../../SKILL.md)）としても構成されています。`~/.claude/skills/ancientbooks-fetch/` に配置するだけで自動的に読み込まれ、チャット内で中華経典古籍庫の URL やダウンロード・エクスポートを依頼した際に自動で呼び出されます。

```bash
mkdir -p ~/.claude/skills
git clone https://github.com/zhenghuiyu06/ancientbooks-fetch.git ~/.claude/skills/ancientbooks-fetch
```

## ディレクトリ構成

```text
ancientbooks-fetch/
├── fetch_article.py   # API 取得および HTML / TXT / PDF エクスポート用スクリプト
├── SKILL.md           # Claude Code Skill 定義・API リファレンス
└── README.md          # プロジェクトドキュメント
```

## よくある質問（FAQ）

- **`"command not found: python3"`** — Python 3.9 以上がインストールされ、`PATH` に通っていることを確認してください。
- **`"No permission to view full article"`** — `SESSION` Cookie の有効期限切れ、または閲覧権限がない状態です。ブラウザで再ログインし、新しい `SESSION` 値を取得してください。
- **HTML をブラウザで開くと文字化けする** — フォント配信 CDN（`c.docj.cn`）へのネットワーク接続が必要です。インターネット接続を確認し、古い一時フォント URL が失効している場合は記事を再取得してください。
- **PDF の生成に失敗・スキップされる** — Playwright と Chromium をインストールしてください：`pip install playwright && playwright install chromium`。
