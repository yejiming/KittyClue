#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable
from urllib.parse import urljoin


ROOT = Path(os.environ.get('CRAWL_EXCHANGE_ACTIVITY_ROOT', Path(__file__).resolve().parents[1]))
PAGES_DIR = ROOT / "pages"
META_DIR = ROOT / "meta"
EXCHANGE = "binance"
LIST_PATH = "/support/announcement/list/93"
LANGUAGES = {
    "en": {"slug": "英语", "path": "en"},
    "zh": {"slug": "中文", "path": "zh-CN"},
    "ja": {"slug": "日文", "path": "ja"},
    "ko": {"slug": "韩文", "path": "ko"},
    "vi": {"slug": "越南文", "path": "vi"},
    "es": {"slug": "西班牙文", "path": "es"},
    "ru": {"slug": "俄文", "path": "ru"},
}


@dataclass
class ArticleRecord:
    exchange: str
    language: str
    language_code: str
    article_id: str
    title: str
    date: str
    list_url: str
    detail_url: str
    html_path: str
    status: str = "saved"
    error: str | None = None


def slugify(value: str) -> str:
    value = re.sub(r"[\\/:*?\"<>|]+", " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    value = value.replace("&", " and ")
    value = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af\u0400-\u04ff -]+", "", value)
    value = re.sub(r"\s+", "-", value).strip("-")
    return value[:120] or "untitled"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch Binance announcement pages.")
    parser.add_argument(
        "--languages",
        nargs="*",
        default=list(LANGUAGES),
        help="Language keys to fetch. Default: all supported language keys.",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=7,
        help="Fetch announcements published within the last N days. Default: 7.",
    )
    parser.add_argument(
        "--headless",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Run browser in headless mode. Default: true.",
    )
    return parser.parse_args()


def within_days(date_str: str, days: int) -> bool:
    published = datetime.strptime(date_str, "%Y-%m-%d").date()
    today = datetime.now(timezone.utc).date()
    return today - timedelta(days=days) <= published <= today


def list_url_for(language_key: str) -> str:
    locale_path = LANGUAGES[language_key]["path"]
    return f"https://www.binance.com/{locale_path}{LIST_PATH}"


def extract_list(page) -> list[dict]:
    return page.evaluate(
        """
        () => Array.from(document.querySelectorAll('a[href*="/support/announcement/detail/"]'))
          .map((anchor) => {
            const href = anchor.getAttribute('href') || '';
            const heading = anchor.querySelector('h3');
            const title = (heading?.innerText || anchor.innerText || '').trim();
            const container = anchor.closest('div');
            const dateMatch = container?.innerText?.match(/\\b\\d{4}-\\d{2}-\\d{2}\\b/);
            return {
              href,
              title,
              date: dateMatch ? dateMatch[0] : ''
            };
          })
        """
    )


def extract_article_id(detail_url: str) -> str:
    return detail_url.rstrip("/").split("/")[-1]


def save_html(path: Path, html: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")


def dedupe_entries(items: Iterable[dict]) -> list[dict]:
    seen: set[str] = set()
    results: list[dict] = []
    for item in items:
        key = item.get("href", "")
        if not key or key in seen:
            continue
        seen.add(key)
        results.append(item)
    return results


def run_playwright(args: list[str]) -> str:
    proc = subprocess.run(
        ["playwright-cli", *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return proc.stdout


def extract_json_block(stdout: str) -> object:
    match = re.search(r"### Result\s*(.+?)\s*### Ran Playwright code", stdout, re.S)
    if not match:
        raise ValueError(f"Could not parse Playwright output: {stdout[:400]}")
    return json.loads(match.group(1).strip())


def open_browser(url: str) -> None:
    run_playwright(["open", url])
    time.sleep(2)


def goto(url: str) -> None:
    run_playwright(["goto", url])
    time.sleep(2)


def evaluate(expression: str) -> object:
    return extract_json_block(run_playwright(["eval", expression]))


def extract_list_via_cli() -> list[dict]:
    for _ in range(3):
        results = evaluate(
            """() => Array.from(document.querySelectorAll('a[href*="/support/announcement/detail/"]'))
              .map((anchor) => {
                const href = anchor.getAttribute('href') || '';
                const heading = anchor.querySelector('h3');
                const title = (heading?.innerText || anchor.innerText || '').trim();
                const texts = [];
                let current = anchor.parentElement;
                for (let i = 0; i < 4 && current; i += 1, current = current.parentElement) {
                  texts.push(current.innerText || '');
                }
                const dateMatch = texts.join('\\n').match(/\\b\\d{4}-\\d{2}-\\d{2}\\b/);
                return { href, title, date: dateMatch ? dateMatch[0] : '' };
              })"""
        )
        if results:
            return results
        time.sleep(2)
    return []


def extract_detail_html() -> str:
    for _ in range(3):
        result = evaluate(
            """() => ({
              title: document.title,
              html: document.documentElement.outerHTML,
              hasArticle: !!document.querySelector('#support_article')
            })"""
        )
        if isinstance(result, dict) and result.get("hasArticle"):
            return "<!DOCTYPE html>\n" + result["html"]
        time.sleep(2)
    raise RuntimeError(f"Binance detail page did not expose #support_article: {result}")


def main() -> int:
    args = parse_args()
    requested_languages = [lang for lang in args.languages if lang in LANGUAGES]
    if not requested_languages:
        raise SystemExit("No valid languages were requested.")

    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    META_DIR.mkdir(parents=True, exist_ok=True)

    all_records: list[ArticleRecord] = []
    errors: list[dict] = []

    for language_key in requested_languages:
        language_meta = LANGUAGES[language_key]
        source_url = list_url_for(language_key)
        try:
            open_browser(source_url)
            entries = [
                item
                for item in dedupe_entries(extract_list_via_cli())
                if item.get("title") and item.get("date") and within_days(item["date"], args.days)
            ]
        except Exception as exc:  # pragma: no cover - browser/network variability
            errors.append(
                {
                    "exchange": EXCHANGE,
                    "language": language_key,
                    "stage": "list",
                    "url": source_url,
                    "error": str(exc),
                }
            )
            continue

        for entry in entries:
            detail_url = urljoin("https://www.binance.com", entry["href"])
            article_id = extract_article_id(detail_url)
            slug = slugify(entry["title"])
            html_path = (
                PAGES_DIR
                / language_meta["slug"]
                / EXCHANGE
                / entry["date"]
                / f"{slug}.html"
            )
            record = ArticleRecord(
                exchange=EXCHANGE,
                language=language_meta["slug"],
                language_code=language_key,
                article_id=article_id,
                title=entry["title"],
                date=entry["date"],
                list_url=source_url,
                detail_url=detail_url,
                html_path=str(html_path.relative_to(ROOT)),
            )
            try:
                goto(detail_url)
                html = extract_detail_html()
                save_html(html_path, html)
            except Exception as exc:  # pragma: no cover - browser/network variability
                record.status = "failed"
                record.error = str(exc)
            all_records.append(record)

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "exchange": EXCHANGE,
        "days": args.days,
        "languages_requested": requested_languages,
        "records": [asdict(record) for record in all_records],
        "errors": errors,
    }
    (META_DIR / f"{EXCHANGE}_pages_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    saved_count = sum(1 for record in all_records if record.status == "saved")
    failed_count = sum(1 for record in all_records if record.status != "saved") + len(errors)
    print(
        json.dumps(
            {
                "exchange": EXCHANGE,
                "saved": saved_count,
                "failed": failed_count,
                "manifest": str((META_DIR / f"{EXCHANGE}_pages_manifest.json").relative_to(ROOT)),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
