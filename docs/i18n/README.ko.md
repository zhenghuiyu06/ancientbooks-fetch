# ancientbooks-fetch

> 🌐 **언어 / Languages**: [简体中文](../../README.md) | [English](./README.en.md) | [日本語](./README.ja.md) | **한국어**

[중화경전고적고(中华经典古籍库, jingdian.ancientbooks.cn)](https://jingdian.ancientbooks.cn)에서 고문헌 기사 전문을 가져와 커스텀 폰트가 올바르게 렌더링된 **HTML / PDF / TXT** 파일로 내보내는 도구입니다. 단독 CLI 스크립트는 물론 Claude Code Skill로도 바로 사용할 수 있습니다.

## 작동 원리

해당 웹사이트는 Vue 기반 SPA(Single-Page Application)로 구현되어 있어, `curl`이나 `wget`으로 페이지 URL을 직접 요청하면 비어 있는 `<div id="app">` 껍데기만 반환됩니다.

1. **REST API 및 세션 인증**: 실제 본문 데이터는 `/v1/` REST API를 통해 제공되며, 로그인된 브라우저의 `SESSION` 쿠키 인증이 필요합니다(인증이 없으면 `hasPerm`이 `false`가 되어 약 600자 분량의 미리보기만 반환됩니다).
2. **커스텀 `.woff` 웹폰트 인코딩**: 텍스트 무단 복사를 방지하기 위해 `data.txt`의 문자는 대체 유니코드('캐리어 문자')로 인코딩되어 있으며, API 요청마다 동적으로 발급되는 `.woff` 폰트(`https://c.docj.cn/font/{folder}/{md5}/{pathId}.woff`)가 적용되어야만 실제 글자 모양(글리프)으로 표시됩니다.
3. **정확한 렌더링 및 내보내기**: [`fetch_article.py`](../../fetch_article.py)는 기사 본문과 도서 메타데이터, 동적 폰트 정보(`fonts.all`, `fonts.ext`)를 가져와 `@font-face` 규칙이 포함된 독립 실행형 HTML, 순수 텍스트(TXT), 그리고 Playwright(헤드리스 Chromium)로 렌더링한 A4 PDF를 생성합니다.

## 설치 방법

**Python 3.9 이상**이 필요합니다.

```bash
pip install requests beautifulsoup4

# 선택 사항: PDF 내보내기에 필요
pip install playwright && playwright install chromium
```

## 사용법

### CLI에서 실행하기

```bash
# 방법 1: 기사 전체 URL 직접 전달
python3 fetch_article.py \
  --session "<SESSION>" \
  --url "https://jingdian.ancientbooks.cn/6/1506875?article=4775847"

# 방법 2: ID 직접 지정
python3 fetch_article.py \
  --session "<SESSION>" \
  --lib 6 --article 4775847 --book 1506875

# 출력 디렉터리 지정 (기본값: ~/Desktop)
python3 fetch_article.py \
  --session "<SESSION>" \
  --url "https://jingdian.ancientbooks.cn/6/1506875?article=4775847" \
  --output ~/Documents

# PDF 또는 TXT 생성 건너뛰기
python3 fetch_article.py \
  --session "<SESSION>" \
  --url "https://jingdian.ancientbooks.cn/6/1506875?article=4775847" \
  --no-pdf --no-txt
```

### 명령줄 옵션

| 옵션 | 필수 여부 | 기본값 | 설명 |
|------|-----------|--------|------|
| `--session` | 필수 | — | 로그인된 브라우저의 `SESSION` 쿠키 값 (Base64로 인코딩된 UUID) |
| `--url` | `--url` 또는 `--lib` + `--article` 중 택일 | — | 전체 기사 URL (예: `https://jingdian.ancientbooks.cn/6/1506875?article=4775847`) |
| `--lib` | `--article`과 함께 사용 | — | 데이터베이스 ID (URL의 첫 번째 경로 세그먼트) |
| `--article` | `--lib`과 함께 사용 | — | 기사 ID (URL의 `article` 쿼리 파라미터) |
| `--book` | 선택 | — | 도서 ID (URL의 두 번째 경로 세그먼트, 도서명 메타데이터 조회용) |
| `--output` | 선택 | `~/Desktop` | 결과 파일이 저장될 출력 디렉터리 |
| `--no-pdf` | 선택 | `False` | PDF 생성 건너뛰기 |
| `--no-txt` | 선택 | `False` | TXT 생성 건너뛰기 |

### `SESSION` 쿠키 가져오는 방법

1. 브라우저에서 [https://jingdian.ancientbooks.cn](https://jingdian.ancientbooks.cn)에 로그인합니다.
2. 개발자 도구(**DevTools**) → **Application** → **Cookies** → `jingdian.ancientbooks.cn`으로 이동합니다.
3. `SESSION` 필드의 값(Base64 인코딩된 UUID)을 복사합니다.

```bash
# 환경 변수에 저장해 두면 편리하게 재사용할 수 있습니다
export ANCIENTBOOKS_SESSION="ZThhM..."
python3 fetch_article.py --session "$ANCIENTBOOKS_SESSION" --url "..."
```

## 출력 형식

| 형식 | 파일명 | 설명 |
|------|--------|------|
| `.html` | `{title}.html` | `@font-face` 폰트 참조와 조판 스타일이 포함된 단일 HTML 페이지. 브라우저에서 열면 정확한 글자로 렌더링됩니다 |
| `.txt` | `{title}.txt` | 도서명, 기사 제목, 저자, 본문을 추출한 순수 텍스트 (99% 이상 가독 가능하며, 일부 희귀 벽자는 웹폰트 렌더링에 의존합니다) |
| `.pdf` | `{title}.pdf` | Playwright를 통해 커스텀 폰트를 로드하여 렌더링한 A4 PDF (Playwright 및 Chromium 설치 필요) |

## URL 구조 및 API 명세

### URL 구조

```text
https://jingdian.ancientbooks.cn/{libId}/{bookId}?article={articleId}
```

- `libId` — 데이터베이스 ID (첫 번째 경로 세그먼트)
- `bookId` — 도서 ID (두 번째 경로 세그먼트)
- `articleId` — 기사 ID (`article` 쿼리 파라미터)

### API 엔드포인트

| 엔드포인트 | 설명 |
|------------|------|
| `GET /v1/articles/{id}?libId={libId}` | 기사 본문(`data.txt`), 메타데이터(`title`, `webTitle`, `author`, `hasPerm`) 및 커스텀 폰트 정보(`fonts.all`, `fonts.ext`) 조회 |
| `GET /v1/books/{id}?libId={libId}&isBook=true` | 도서 메타데이터(`title`, `webTitle` 등) 조회 |

필수 요청 헤더:

```http
X-Requested-With: XMLHttpRequest
siteid: 1
Cookie: SESSION=<token>
```

> **폰트 URL 주의사항**: 폰트 URL(`https://c.docj.cn/font/{folder}/{md5}/{pathId}.woff`)에는 요청마다 바뀌는 동적 `md5` 해시와 `pathId`가 포함됩니다. 세션 간에 폰트 파일을 캐시하지 마시고, 기존 HTML의 폰트 링크가 만료된 경우 스크립트를 다시 실행해 주세요.

## Claude Code Skill로 사용하기

이 저장소는 Claude Code Skill([`SKILL.md`](../../SKILL.md))을 함께 제공합니다. `~/.claude/skills/ancientbooks-fetch/` 경로에 배치하면 자동으로 로드되며, 대화 중 중화경전고적고 링크를 전달하거나 원문 다운로드·내보내기를 요청할 때 자동으로 실행됩니다.

```bash
mkdir -p ~/.claude/skills
git clone https://github.com/zhenghuiyu06/ancientbooks-fetch.git ~/.claude/skills/ancientbooks-fetch
```

## 프로젝트 구조

```text
ancientbooks-fetch/
├── fetch_article.py   # API 데이터 수집 및 HTML / TXT / PDF 내보내기 스크립트
├── SKILL.md           # Claude Code Skill 정의 및 API 레퍼런스
└── README.md          # 프로젝트 문서
```

## 자주 묻는 질문 (FAQ)

- **`"command not found: python3"`** — Python 3.9 이상이 설치되어 있고 `PATH`에 등록되어 있는지 확인하세요.
- **`"No permission to view full article"`** — `SESSION` 쿠키가 만료되었거나 열람 권한이 없는 계정입니다. 브라우저에서 다시 로그인한 뒤 새 `SESSION` 값을 복사해 주세요.
- **HTML 파일을 열었는데 글자가 깨져 보임** — 폰트 CDN(`c.docj.cn`)에서 웹폰트를 불러오려면 인터넷 연결이 필요합니다. 네트워크 상태를 확인하고, 동적 폰트 URL이 만료되었다면 스크립트를 다시 실행하세요.
- **PDF 생성 실패 또는 건너뜀** — Playwright와 Chromium을 설치하세요: `pip install playwright && playwright install chromium`.
