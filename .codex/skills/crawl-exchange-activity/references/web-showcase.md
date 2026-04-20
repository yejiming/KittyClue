# Web Showcase Sub-Capability

Use this reference when the user wants the crawled exchange activity content presented as a website or webpage, including requests such as:

- "完成网页展示"
- "制作网页"
- "生成 index.html"
- "build a website from the crawled announcements"
- "show the crawled activities as web pages"

## Purpose

Transform the existing crawl output under `CRAWL_EXCHANGE_ACTIVITY_ROOT` into a static website that can be opened directly or served with a simple local HTTP server.

The website should reuse the crawl artifacts that already exist:

- `index.json`
- `announcements/<language>/<exchange>/<date>/*.md`
- `pages/<language>/<exchange>/<date>/*.html`
- `meta/*.json`

Do not re-crawl when the user is only asking for web presentation. Build the website from the local crawl results first.

## Required Outputs

Unless the user specifies a different location, place the website files in `CRAWL_EXCHANGE_ACTIVITY_ROOT`.

Required outputs:

- `index.html`
- `activity_detail.html`
- `site-data.js`
- `site-assets/app.js`
- `site-assets/styles.css`
- a rebuild script such as `build_crypto_exchange_site.py`

If the user asks for a different output location, adapt all paths consistently and keep the generated site self-contained.

## Default Site Pattern

### Homepage

The homepage should normally include:

- top banner
- site title, often `Crypto Exchange Activities` if the user does not provide another title
- language selector for site UI
- horizontal exchange menu
- invite/referral links panel
- date filter panel
- activity summary card list

Recommended behavior:

- filter activity cards by selected exchange and selected date
- support an `All` exchange option when helpful
- support multilingual UI text when the user asks for multiple languages
- when the site language changes, filter announcements to the same language unless the user explicitly asks for fallback behavior

### Detail Page

The detail page should normally include:

- centered activity title
- exchange badge/date/language metadata
- referral or invite link directly below the title if the user asks for it
- original announcement link
- left-aligned body content

## Content Preparation Rules

1. Read `index.json` as the primary activity index.
2. Read each announcement markdown file from `announcement_path`.
3. Convert markdown to browser-renderable HTML before embedding it into `site-data.js` or per-page output.
4. Extract a short summary from the markdown body for card previews.
5. Preserve tables, lists, headings, links, and images as much as possible.
6. Support multiple markdown body section styles, not only `## 正文`.

Minimum body section support:

- `## 正文`
- `## 活动详情`
- `## Details`
- `## Activity Details`

If a file lacks those exact headers, fall back to the first meaningful content section after metadata while skipping obvious summary/meta-only blocks such as:

- `## 列表摘要`
- `## 活动标签`
- `## 官方摘要`
- `## 观察日期`

## Implementation Guidance

Recommended approach:

1. Build a small Python script that reads `index.json` and referenced markdown files.
2. Emit a single `site-data.js` containing structured records for the frontend.
3. Keep `index.html` and `activity_detail.html` as lightweight shells.
4. Put interaction logic in `site-assets/app.js`.
5. Put all styling in `site-assets/styles.css`.

This pattern avoids browser `fetch` issues against local files when the site is opened from disk.

## Path Rules

When the user specifies an output directory outside the crawl root, all generated file references must be updated consistently.

Examples:

- if `index.html` is written to the crawl root, use `./site-data.js` and `./site-assets/app.js`
- if the site is written elsewhere, update relative paths accordingly

Do not hardcode the previous workspace path from earlier runs. Always derive paths from the current `CRAWL_EXCHANGE_ACTIVITY_ROOT` and the user's explicit output request.

## Verification

Before claiming completion:

1. run the build script
2. verify the script succeeds
3. syntax-check any generated JS
4. if practical, open the site with a simple local server such as `python3 -m http.server`
5. verify homepage rendering and at least one detail page
6. confirm language filtering and detail content rendering on a real record

## Suggested User-Facing Notes

When reporting completion, include:

- the output entry page path
- the rebuild command
- any important behavior such as language filtering, `All` exchange support, or fallback rules
