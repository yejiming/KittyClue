#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(os.environ.get('CRAWL_EXCHANGE_ACTIVITY_ROOT', Path(__file__).resolve().parents[1]))
PAGES_DIR = ROOT / "pages"
META_DIR = ROOT / "meta"
EXCHANGE = "bybit"
LIST_URL = "https://announcements.bybit.com/?category=latest_activities"
CATEGORY = "latest_activities"

HEADERS = [
    "-H",
    "User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
    "-H",
    "Accept-Language: en-US,en;q=0.9",
]

LANGUAGES = {
    "en": {"slug": "英语", "path": "en", "host": "announcements.bybit.com"},
    "zh": {"slug": "中文", "path": "zh-MY", "host": "announcements.bybit.com"},
    "ja": {"slug": "日文", "path": "ja-JP", "host": "announcements.bybit.com"},
    "ko": {"slug": "韩文", "path": "ko-KR", "host": "announcements.bybit.com"},
    "vi": {"slug": "越南文", "path": "vi-VN", "host": "announcements.bybit.com"},
    "es": {"slug": "西班牙文", "path": "es-ES", "host": "announcements.bybit.com"},
    "ru": {"slug": "俄文", "path": "ru-RU", "host": "announcements.bybit.com"},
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
    source: str | None = None
    final_url: str | None = None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch Bybit latest activities pages.")
    parser.add_argument("--languages", nargs="*", default=list(LANGUAGES))
    parser.add_argument("--days", type=int, default=7)
    return parser.parse_args()


def slugify(value: str) -> str:
    value = re.sub(r"[\\/:*?\"<>|]+", " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    value = value.replace("&", " and ")
    value = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af\u0400-\u04ff -]+", "", value)
    value = re.sub(r"\s+", "-", value).strip("-")
    return value[:120] or "untitled"


def curl_html(url: str) -> str:
    result = subprocess.run(
        ["curl", "-L", "-sS", *HEADERS, url],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def curl_headers(url: str) -> str:
    result = subprocess.run(
        ["curl", "-L", "-sS", "-I", *HEADERS, url],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def extract_next_data(html: str) -> dict:
    match = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', html, re.S)
    if not match:
        raise RuntimeError("next_data_not_found")
    return json.loads(match.group(1))


def extract_final_status_and_url(headers_text: str) -> tuple[int | None, str | None]:
    sections = [chunk.strip() for chunk in headers_text.split("\n\n") if chunk.strip()]
    final = sections[-1] if sections else headers_text
    status_match = re.search(r"HTTP/\S+\s+(\d{3})", final)
    status = int(status_match.group(1)) if status_match else None
    locations = re.findall(r"^location:\s*(.+)$", headers_text, re.I | re.M)
    final_url = locations[-1] if locations else None
    return status, final_url


def within_days(ts: int, days: int) -> bool:
    dt = datetime.fromtimestamp(ts, tz=timezone.utc).date()
    today = datetime.now(timezone.utc).date()
    return today - timedelta(days=days) <= dt <= today


def build_list_url(language_key: str, page: int) -> str:
    meta = LANGUAGES[language_key]
    return f"https://{meta['host']}/{meta['path']}/?category={CATEGORY}&page={page}"


def build_detail_url(language_key: str, article_path: str) -> str:
    meta = LANGUAGES[language_key]
    path = meta["path"]
    normalized = article_path if article_path.startswith("/") else f"/{article_path}"
    if normalized.startswith("/article/"):
        normalized = f"/{path}{normalized}"
    return f"https://{meta['host']}{normalized}"


def get_recent_articles(days: int) -> list[dict]:
    page = 1
    recent_articles: list[dict] = []

    while True:
        html = curl_html(build_list_url("en", page))
        next_data = extract_next_data(html)
        page_props = next_data["props"]["pageProps"]
        items = page_props.get("articleInitEntity", {}).get("list", [])
        if not items:
            break

        matched_in_page = 0
        for item in items:
            publish_time = int(item["publish_time"])
            if within_days(publish_time, days):
                matched_in_page += 1
                article_id = item["objectID"].split(".", 1)[-1]
                recent_articles.append(
                    {
                        "article_id": article_id,
                        "slug": item["url"].strip("/").split("/")[-1],
                        "title": item["title"],
                        "date": datetime.fromtimestamp(publish_time, tz=timezone.utc).date().isoformat(),
                        "publish_time": publish_time,
                        "url": item["url"],
                    }
                )

        oldest = min(int(item["publish_time"]) for item in items)
        if matched_in_page == 0 and datetime.fromtimestamp(oldest, tz=timezone.utc).date() < datetime.now(timezone.utc).date() - timedelta(days=days):
            break
        page += 1

    deduped: dict[str, dict] = {}
    for item in recent_articles:
        deduped[item["article_id"]] = item
    return sorted(deduped.values(), key=lambda item: (item["date"], item["title"]), reverse=True)


def save_html(path: Path, html: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html, encoding="utf-8")


def main() -> int:
    args = parse_args()
    requested_languages = [lang for lang in args.languages if lang in LANGUAGES]
    if not requested_languages:
        raise SystemExit("No valid languages were requested.")

    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    META_DIR.mkdir(parents=True, exist_ok=True)

    recent_articles = get_recent_articles(args.days)
    records: list[ArticleRecord] = []
    errors: list[dict] = []

    for language_key in requested_languages:
        language_meta = LANGUAGES[language_key]
        list_page_url = build_list_url(language_key, 1)
        for item in recent_articles:
            detail_url = build_detail_url(language_key, item["url"])
            html_path = PAGES_DIR / language_meta["slug"] / EXCHANGE / item["date"] / f"{slugify(item['title'])}.html"
            record = ArticleRecord(
                exchange=EXCHANGE,
                language=language_meta["slug"],
                language_code=language_key,
                article_id=item["article_id"],
                title=item["title"],
                date=item["date"],
                list_url=list_page_url,
                detail_url=detail_url,
                html_path=str(html_path.relative_to(ROOT)),
                source="next_data",
            )
            try:
                headers = curl_headers(detail_url)
                status, final_url = extract_final_status_and_url(headers)
                record.final_url = final_url or detail_url
                final_path = urlparse(record.final_url).path or ""
                expected_prefix = f"/{language_meta['path']}/article/"
                if status and status >= 400:
                    raise RuntimeError(f"http_status={status}")
                if language_key == "ko":
                    raise RuntimeError(f"unsupported_or_redirected_to={final_path}")
                if language_key == "zh" and not final_path.startswith("/zh-MY/article/"):
                    raise RuntimeError(f"unsupported_or_redirected_to={final_path}")
                if language_key != "ko" and language_key != "zh" and not final_path.startswith(expected_prefix):
                    raise RuntimeError(f"unsupported_or_redirected_to={final_path}")

                html = curl_html(detail_url)
                save_html(html_path, html)
            except Exception as exc:
                record.status = "failed"
                record.error = str(exc)
            records.append(record)

        if not recent_articles:
            errors.append(
                {
                    "exchange": EXCHANGE,
                    "language": language_key,
                    "stage": "listing",
                    "error": "No recent Bybit latest activities records found.",
                }
            )

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "exchange": EXCHANGE,
        "days": args.days,
        "languages_requested": requested_languages,
        "records": [asdict(record) for record in records],
        "errors": errors,
    }
    manifest_path = META_DIR / f"{EXCHANGE}_pages_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    saved_count = sum(1 for record in records if record.status == "saved")
    failed_count = sum(1 for record in records if record.status != "saved") + len(errors)
    print(
        json.dumps(
            {
                "exchange": EXCHANGE,
                "saved": saved_count,
                "failed": failed_count,
                "manifest": str(manifest_path.relative_to(ROOT)),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
