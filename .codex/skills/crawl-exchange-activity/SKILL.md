---
name: crawl-exchange-activity
description: Crawl and archive exchange marketing activity announcements, then extract them into markdown and index records. Use when the user asks to scrape exchange campaign or activity announcement pages, save raw HTML pages, build per-article markdown summaries, or reuse the bundled Binance, OKX, Bybit, Bitget, Gate, MEXC, KuCoin, HTX, and BitMart crawler scripts. The user can provide the exchange name and URLs directly; if URLs are omitted, use the default announcement URLs listed in this skill.
---

# Crawl Exchange Activity

## Overview

Use the bundled fetch script to save recent activity pages, then use the paired build script to convert saved HTML into markdown files and `index.json` records.

This skill currently bundles reusable scripts for `Binance`, `OKX`, `Bybit`, `Bitget`, `Gate`, `MEXC`, `KuCoin`, `HTX`, and `BitMart`. Do not claim support for other exchanges unless their scripts are added later.

When the user asks to present the crawled results as a website or webpage, read [references/web-showcase.md](references/web-showcase.md) and follow that reference in addition to the crawl workflow below.

## Inputs

Collect these inputs from the user request before running scripts:
- Target project root. Export it as `CRAWL_EXCHANGE_ACTIVITY_ROOT` before running any bundled script.
- Exchange name. Supported now: `binance`, `okx`, `bybit`, `bitget`, `gate`, `mexc`, `kucoin`, `htx`, `bitmart`.
- Activity announcement URLs. If the user omits them, use the default URLs in this skill.
- Optional language subset or day range. If omitted, use the script defaults.

Unless the user explicitly narrows the language subset, default to:
- `en`
- `zh`
- `ja`
- `ko`
- `vi`
- `es`
- `ru`

Important:
- This default means "try all seven languages".
- Some exchanges do not actually publish every article in every locale. Keep failed or missing locales explicit in the manifest instead of pretending they exist.

## Default URLs

Use these only when the user names an exchange but does not give its URLs.

- `Binance`:
  - `en`: `https://www.binance.com/en/support/announcement/list/93`
  - `zh`: `https://www.binance.com/zh-CN/support/announcement/list/93`
  - `ja`: `https://www.binance.com/ja/support/announcement/list/93`
  - `ko`: `https://www.binance.com/ko/support/announcement/list/93`
  - `vi`: `https://www.binance.com/vi/support/announcement/list/93`
  - `es`: `https://www.binance.com/es/support/announcement/list/93`
  - `ru`: `https://www.binance.com/ru/support/announcement/list/93`
- `OKX`:
  - `en`: `https://www.okx.com/en-sg/help/section/latest-events`
  - `zh`: `https://www.okx.com/zh-hans-sg/help/section/latest-events`
  - `ja`: `https://www.okx.com/ja/help/section/latest-events`
  - `ko`: `https://www.okx.com/ko/help/section/latest-events`
  - `vi`: `https://www.okx.com/vi/help/section/latest-events`
  - `es`: `https://www.okx.com/es-la/help/section/latest-events`
  - `ru`: `https://www.okx.com/ru/help/section/latest-events`
- `ByBit`:
  - `en`: `https://announcements.bybit.com/en/?category=latest_activities`
  - `zh`: `https://announcements.bybit.com/zh-MY/?category=latest_activities`
  - `ja`: `https://announcements.bybit.com/ja-JP/?category=latest_activities`
  - `ko`: `https://announcements.bybit.com/ko-KR/?category=latest_activities`
  - `vi`: `https://announcements.bybit.com/vi-VN/?category=latest_activities`
  - `es`: `https://announcements.bybit.com/es-ES/?category=latest_activities`
  - `ru`: `https://announcements.bybit.com/ru-RU/?category=latest_activities`
- `BitGet`:
  - `en`: `https://www.bitget.com/support/sections/4413154768537`
  - `zh`: no stable multilingual activity-section URL confirmed yet; auto-discover before writing scripts.
  - `ja`: no stable multilingual activity-section URL confirmed yet; auto-discover before writing scripts.
  - `ko`: no stable multilingual activity-section URL confirmed yet; auto-discover before writing scripts.
  - `vi`: no stable multilingual activity-section URL confirmed yet; auto-discover before writing scripts.
  - `es`: no stable multilingual activity-section URL confirmed yet; auto-discover before writing scripts.
  - `ru`: no stable multilingual activity-section URL confirmed yet; auto-discover before writing scripts.
- `Gate`:
  - `activity`
    - `en`: `https://miniapp.gate.com/en/announcements/activity`
    - `zh`: `https://miniapp.gate.com/zh/announcements/activity`
    - `ja`: `https://miniapp.gate.com/ja/announcements/activity`
    - `ko`: `https://miniapp.gate.com/ko/announcements/activity`
    - `vi`: `https://miniapp.gate.com/vi/announcements/activity`
    - `es`: `https://miniapp.gate.com/es/announcements/activity`
    - `ru`: `https://miniapp.gate.com/ru/announcements/activity`
  - `trade-match`
    - `en`: `https://miniapp.gate.com/en/announcements/trade-match`
    - `zh`: `https://miniapp.gate.com/zh/announcements/trade-match`
    - `ja`: `https://miniapp.gate.com/ja/announcements/trade-match`
    - `ko`: `https://miniapp.gate.com/ko/announcements/trade-match`
    - `vi`: `https://miniapp.gate.com/vi/announcements/trade-match`
    - `es`: `https://miniapp.gate.com/es/announcements/trade-match`
    - `ru`: `https://miniapp.gate.com/ru/announcements/trade-match`
  - `copy`
    - `en`: `https://miniapp.gate.com/en/announcements/copy`
    - `zh`: `https://miniapp.gate.com/zh/announcements/copy`
    - `ja`: `https://miniapp.gate.com/ja/announcements/copy`
    - `ko`: `https://miniapp.gate.com/ko/announcements/copy`
    - `vi`: `https://miniapp.gate.com/vi/announcements/copy`
    - `es`: `https://miniapp.gate.com/es/announcements/copy`
    - `ru`: `https://miniapp.gate.com/ru/announcements/copy`
  - `gtevents`
    - `en`: `https://miniapp.gate.com/en/announcements/gtevents`
    - `zh`: `https://miniapp.gate.com/zh/announcements/gtevents`
    - `ja`: `https://miniapp.gate.com/ja/announcements/gtevents`
    - `ko`: `https://miniapp.gate.com/ko/announcements/gtevents`
    - `vi`: `https://miniapp.gate.com/vi/announcements/gtevents`
    - `es`: `https://miniapp.gate.com/es/announcements/gtevents`
    - `ru`: `https://miniapp.gate.com/ru/announcements/gtevents`
  - `spotfuturesevents`
    - `en`: `https://miniapp.gate.com/en/announcements/spotfuturesevents`
    - `zh`: `https://miniapp.gate.com/zh/announcements/spotfuturesevents`
    - `ja`: `https://miniapp.gate.com/ja/announcements/spotfuturesevents`
    - `ko`: `https://miniapp.gate.com/ko/announcements/spotfuturesevents`
    - `vi`: `https://miniapp.gate.com/vi/announcements/spotfuturesevents`
    - `es`: `https://miniapp.gate.com/es/announcements/spotfuturesevents`
    - `ru`: `https://miniapp.gate.com/ru/announcements/spotfuturesevents`
  - `alpha`
    - `en`: `https://miniapp.gate.com/en/announcements/alpha`
    - `zh`: `https://miniapp.gate.com/zh/announcements/alpha`
    - `ja`: `https://miniapp.gate.com/ja/announcements/alpha`
    - `ko`: `https://miniapp.gate.com/ko/announcements/alpha`
    - `vi`: `https://miniapp.gate.com/vi/announcements/alpha`
    - `es`: `https://miniapp.gate.com/es/announcements/alpha`
    - `ru`: `https://miniapp.gate.com/ru/announcements/alpha`
- `MEXC`:
  - `en`: `https://www.mexc.com/announcements/latest-events/ongoing`
  - `zh`: `https://www.mexc.com/zh-CN/announcements/latest-events/ongoing`
  - `ja`: `https://www.mexc.com/ja-JP/announcements/latest-events/ongoing`
  - `ko`: `https://www.mexc.com/ko-KR/announcements/latest-events/ongoing`
  - `vi`: `https://www.mexc.com/vi-VN/announcements/latest-events/ongoing`
  - `es`: `https://www.mexc.com/es-ES/announcements/latest-events/ongoing`
  - `ru`: `https://www.mexc.com/ru-RU/announcements/latest-events/ongoing`
- `KuCoin`:
  - `en`: `https://www.kucoin.com/announcement/activities`
  - `zh`: `https://www.kucoin.com/zh-hant/announcement/activities`
  - `ja`: `https://www.kucoin.com/ja/announcement/activities`
  - `ko`: `https://www.kucoin.com/ko/announcement/activities`
  - `vi`: `https://www.kucoin.com/vi/announcement/activities`
  - `es`: `https://www.kucoin.com/es/announcement/activities`
  - `ru`: `https://www.kucoin.com/ru/announcement/activities`
- `HTX`:
  - `default`: `https://www.htx.com/support/`
  - `en`
    - `support-home`: `https://www.htx.com/support/`
    - `official`: `https://www.htx.com/support/list/900000179026`
    - `new-crypto`: `https://www.htx.com/support/list/64942173700817`
    - `trading-contest`: `https://www.htx.com/support/list/360000039962`
    - `affiliates-special`: `https://www.htx.com/support/list/34942173975022`
    - `svip-exclusive-events`: `https://www.htx.com/support/list/25007410925848`
    - `other`: `https://www.htx.com/support/list/360000064001`
  - `zh`
    - `support-home`: `https://www.htx.com/zh-cn/support/`
    - `official`: `https://www.htx.com/zh-cn/support/list/900000179026`
    - `new-crypto`: `https://www.htx.com/zh-cn/support/list/64942173700817`
    - `trading-contest`: `https://www.htx.com/zh-cn/support/list/360000039962`
    - `affiliates-special`: `https://www.htx.com/zh-cn/support/list/34942173975022`
    - `svip-exclusive-events`: `https://www.htx.com/zh-cn/support/list/25007410925848`
    - `other`: `https://www.htx.com/zh-cn/support/list/360000064001`
  - `ja`
    - `support-home`: `https://www.htx.com/ja-jp/support/`
    - `official`: `https://www.htx.com/ja-jp/support/list/900000179026`
    - `new-crypto`: `https://www.htx.com/ja-jp/support/list/64942173700817`
    - `trading-contest`: `https://www.htx.com/ja-jp/support/list/360000039962`
    - `affiliates-special`: `https://www.htx.com/ja-jp/support/list/34942173975022`
    - `svip-exclusive-events`: `https://www.htx.com/ja-jp/support/list/25007410925848`
    - `other`: `https://www.htx.com/ja-jp/support/list/360000064001`
  - `ko`
    - `support-home`: `https://www.htx.com/ko-kr/support/`
    - `official`: `https://www.htx.com/ko-kr/support/list/900000179026`
    - `new-crypto`: `https://www.htx.com/ko-kr/support/list/64942173700817`
    - `trading-contest`: `https://www.htx.com/ko-kr/support/list/360000039962`
    - `affiliates-special`: `https://www.htx.com/ko-kr/support/list/34942173975022`
    - `svip-exclusive-events`: `https://www.htx.com/ko-kr/support/list/25007410925848`
    - `other`: `https://www.htx.com/ko-kr/support/list/360000064001`
  - `vi`
    - `support-home`: `https://www.htx.com/vi-vi/support/`
    - `official`: `https://www.htx.com/vi-vi/support/list/900000179026`
    - `new-crypto`: `https://www.htx.com/vi-vi/support/list/64942173700817`
    - `trading-contest`: `https://www.htx.com/vi-vi/support/list/360000039962`
    - `affiliates-special`: `https://www.htx.com/vi-vi/support/list/34942173975022`
    - `svip-exclusive-events`: `https://www.htx.com/vi-vi/support/list/25007410925848`
    - `other`: `https://www.htx.com/vi-vi/support/list/360000064001`
  - `es`
    - `support-home`: `https://www.htx.com/es-es/support/`
    - `official`: `https://www.htx.com/es-es/support/list/900000179026`
    - `new-crypto`: `https://www.htx.com/es-es/support/list/64942173700817`
    - `trading-contest`: `https://www.htx.com/es-es/support/list/360000039962`
    - `affiliates-special`: `https://www.htx.com/es-es/support/list/34942173975022`
    - `svip-exclusive-events`: `https://www.htx.com/es-es/support/list/25007410925848`
    - `other`: `https://www.htx.com/es-es/support/list/360000064001`
  - `ru`
    - `support-home`: `https://www.htx.com/ru-ru/support/`
    - `official`: `https://www.htx.com/ru-ru/support/list/900000179026`
    - `new-crypto`: `https://www.htx.com/ru-ru/support/list/64942173700817`
    - `trading-contest`: `https://www.htx.com/ru-ru/support/list/360000039962`
    - `affiliates-special`: `https://www.htx.com/ru-ru/support/list/34942173975022`
    - `svip-exclusive-events`: `https://www.htx.com/ru-ru/support/list/25007410925848`
    - `other`: `https://www.htx.com/ru-ru/support/list/360000064001`
- `BitMart`:
  - `default`: `https://www.bitmart.com/events-center`
  - `en`: `https://www.bitmart.com/en-US/events-center`
  - `zh`: `https://www.bitmart.com/zh-CN/events-center`
  - `ja`: `https://www.bitmart.com/ja-JP/events-center`
  - `ko`: `https://www.bitmart.com/ko-KR/events-center`
  - `vi`: `https://www.bitmart.com/vi-VN/events-center`
  - `es`: `https://www.bitmart.com/es-ES/events-center`
  - `ru`: `https://www.bitmart.com/ru-RU/events-center`

Only `Binance`, `OKX`, `Bybit`, `Bitget`, `Gate`, `MEXC`, `KuCoin`, `HTX`, and `BitMart` are implemented in `scripts/` right now.

## Workflow

1. If `scripts/` does not yet contain an exchange-specific crawler for the requested exchange, analyze that exchange's links in `Default URLs` and write the needed fetch/build scripts first.
2. If `Default URLs` does not yet contain multilingual links for the requested exchange, automatically discover the English, Chinese, Japanese, Korean, Vietnamese, Spanish, and Russian activity-announcement list URLs first, then update the workflow inputs with those links.
3. Pick the exchange-specific script pair from `scripts/`.
4. Set the output root with `CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project`.
5. Run the fetch script first. This produces raw HTML under `pages/` and a manifest in `meta/`.
6. Run the paired build script second. This produces markdown under `announcements/` and merges records into `index.json`.
7. For `MEXC`, run the seed step first, then the fetch step, then the build step.
8. Report saved counts, failed counts, and any exchange-specific caveats from the manifest.
9. If the user also asks for web presentation, stop after the crawl/build outputs are ready, then switch to the website workflow in [references/web-showcase.md](references/web-showcase.md) and build the static site from local artifacts instead of re-crawling.

## Script Map

- `Binance`: `binance_fetch_pages.py` -> `binance_build_announcements.py`
- `OKX`: `okx_fetch_pages.py` -> `okx_build_announcements.py`
- `Bybit`: `bybit_fetch_pages.py` -> `bybit_build_announcements.py`
- `Bitget`: `bitget_fetch_pages.py` -> `bitget_build_announcements.py`
- `Gate`: `gate_fetch_pages.py` -> `gate_build_announcements.py`
- `MEXC`: `mexc_seed_recent_activity.py` -> `mexc_fetch_pages.sh` -> `mexc_build_announcements.py`
- `KuCoin`: `kucoin_fetch_pages.py` -> `kucoin_build_announcements.py`
- `HTX`: `htx_fetch_pages.py` -> `htx_build_announcements.py`
- `BitMart`: `bitmart_fetch_pages.py` -> `bitmart_build_announcements.py`

## Run Commands

Run scripts from the skill folder or any other directory, but always set `CRAWL_EXCHANGE_ACTIVITY_ROOT` to the target project root first.

### Binance

```bash
CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/binance_fetch_pages.py

CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/binance_build_announcements.py
```

### OKX

```bash
CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/okx_fetch_pages.py

CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/okx_build_announcements.py
```

### Bybit

```bash
CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/bybit_fetch_pages.py

CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/bybit_build_announcements.py
```

### Bitget

```bash
CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/bitget_fetch_pages.py

CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/bitget_build_announcements.py
```

### Gate

```bash
CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/gate_fetch_pages.py

CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/gate_build_announcements.py
```

### MEXC

```bash
CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/mexc_seed_recent_activity.py

CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
bash scripts/mexc_fetch_pages.sh

CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/mexc_build_announcements.py
```

### KuCoin

```bash
CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/kucoin_fetch_pages.py

CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/kucoin_build_announcements.py
```

### HTX

```bash
CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/htx_fetch_pages.py

CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/htx_build_announcements.py
```

### BitMart

```bash
CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/bitmart_fetch_pages.py

CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/bitmart_build_announcements.py
```

Examples for optional filters:

```bash
CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/okx_fetch_pages.py --languages en zh vi --days 7

CRAWL_EXCHANGE_ACTIVITY_ROOT=/path/to/project \
python3 scripts/bybit_fetch_pages.py --languages zh
```

## Exchange Notes

- `Binance`: multilingual support is broad, but actual article availability differs by locale.
- `OKX`: keep the manual-seed logic in `okx_fetch_pages.py`; it patches gaps from the public listing API.
- `Bybit`: use `zh-MY` for simplified Chinese in the bundled script. Not every article exists in every locale.
- `Bitget`: current script stores verified English activity snapshots and records other locales as failed when they cannot be stably verified from the runtime. Keep that limitation explicit.
- `Gate`: do not rely on `www.gate.com` listing pages for automation in this runtime. Use `https://miniapp.gate.com` and the article JSON endpoints under `/announcements/_next/data/...`.
- `Gate`: the bundled script currently targets `latest events` (`activity`) and uses a verified recent-article ID set plus multilingual article JSON pages to archive content.
- `Gate`: default language attempts are still `en zh ja ko vi es ru`, but Gate currently does not expose a working Korean locale path for these announcement pages. Record Korean as failed with an explicit error instead of fabricating content.
- `Gate`: even among supported locales, some articles can be missing in `ja`, `vi`, `es`, or `ru`. Keep those per-article misses explicit in the manifest.
- `MEXC`: direct runtime access to `https://www.mexc.com/announcements/latest-events/ongoing` can return `Access Denied` in this environment. The bundled MEXC flow uses `r.jina.ai` mirrors as the fetch source and keeps that provenance explicit in generated files and manifests.
- `MEXC`: the current bundled seed script captures the verified recent 7-day article set that was manually validated on `2026-03-26`. Use it as a bootstrap when direct listing automation is blocked.
- `MEXC`: the fetch step stores raw mirror text under `meta/mexc_mirror/<lang>/<date>/<article_id>.txt` rather than direct HTML. The build step wraps that mirror text into saved page files under `pages/` and markdown under `announcements/`.
- `MEXC`: locale coverage is partial even when the route exists. In the validated run, `44` records built and `12` failed. Typical failure modes were `markdown_content_not_found` and `missing_heading`. Keep those failures explicit in `mexc_multilingual_pages_manifest.json`.
- `MEXC`: in this Codex runtime, a top-level `curl -L -sS 'https://r.jina.ai/http://...'` command worked, but nested shells and some subprocess patterns intermittently failed DNS resolution for `r.jina.ai`. If `bash scripts/mexc_fetch_pages.sh` fails with `curl_failed`, rerun the fetch step with escalated network permissions or issue the `curl` downloads as top-level commands.
- `MEXC`: do not fabricate missing locale content. If a locale returns redirect loops, empty mirror text, or a non-article shell, preserve the failure record in the manifest and continue building the rest.
- `KuCoin`: use each locale's own activities list page as the source of truth for recent-article discovery. Do not expand multilingual detail URLs from the English detail page; that produced false multilingual results in validation.
- `KuCoin`: validated list URLs are `en`, `zh-hant`, `ja`, `ko`, `vi`, `es`, and `ru` under `/announcement/activities`.
- `KuCoin`: keep a per-locale path-prefix check in the fetch step. The validated prefixes are `/en-`, `/hk-`, `/jp-`, `/kr-`, `/vn-`, `/es-`, and `/ru-`. If a locale list page falls back to a different prefix, record that row as failed instead of saving misleading content.
- `KuCoin`: the local-language activity list page can expose localized titles while the article detail page still returns English summary/body fields in `__NEXT_DATA__`. Preserve the localized list-page title in filenames, markdown titles, and `index.json`, but do not claim the detail body itself is localized unless the source actually is.
- `HTX`: the live support site is SSR HTML under `https://www.htx.com/<locale>/support/...` with stable list pages at `/support/list/<category_id>` and localized detail pages at `/support/<article_id>`.
- `HTX`: the current crawler discovers recent articles from the English `Latest Activities` child sections (`Official`, `New Crypto`, `Trading Contest`, `Affiliates Special`, `SVIP Exclusive Events`, `Other`) and then attempts localized detail fetches for `en`, `zh-cn`, `ja-jp`, `ko-kr`, `vi-vi`, `es-es`, and `ru-ru`.
- `HTX`: locale coverage is partial in practice. Some locales expose stale activity list pages or missing localized detail pages. Keep those failures explicit in `htx_pages_manifest.json` rather than fabricating localized content.
- `BitMart`: validated multilingual `events-center` list URLs are `en-US`, `zh-CN`, `ja-JP`, `ko-KR`, `vi-VN`, `es-ES`, and `ru-RU` under `/events-center`.
- `BitMart`: the `events-center` page is SSR HTML and can be parsed directly for recent activity cards, dates, tags, titles, descriptions, and localized detail URLs.
- `BitMart`: the activity detail page HTML is only a shell plus SEO metadata. The full activity introduction is loaded by the frontend from `https://www.bitmart.com/gw-api/mission/activityUser/userIntoActivity?preview=false&activityCode=<code>&language=<locale>`.
- `BitMart`: the bundled fetch step stores the raw localized detail HTML under `pages/`, and also saves parsed `detail_sections` from the `userIntoActivity` API into `meta/bitmart_pages_manifest.json`.
- `BitMart`: the bundled build step renders those `detail_sections` into markdown under `announcements/`. Do not rely on the saved HTML alone when building markdown, or you will lose the detailed activity rules and terms.
- `BitMart`: locale pages exist broadly, but localized detail content is mixed in practice. Some locales expose localized titles while the activity API body still falls back to English. Preserve the locale-specific list title when available, but do not claim the detail body itself is localized unless the API response actually is.

## Validation

After changes to the skill:
- Run at least one fetch script and one build script with `CRAWL_EXCHANGE_ACTIVITY_ROOT` pointing at a scratch project directory.
- Run `quick_validate.py` on the skill folder.
- Verify that outputs land in the target project root, not inside the skill directory.
- For `MEXC`, validate both the seed step and the build step. If network is available, validate at least one mirror fetch as well.
