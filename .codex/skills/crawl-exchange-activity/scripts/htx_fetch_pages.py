#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup


ROOT = Path(os.environ.get("CRAWL_EXCHANGE_ACTIVITY_ROOT", Path(__file__).resolve().parents[1]))
PAGES_DIR = ROOT / "pages"
META_DIR = ROOT / "meta"
EXCHANGE = "htx"
HOME_URL = "https://www.htx.com/support/"
LISTING_SNAPSHOT_PATH = META_DIR / "htx_activity_listing.json"
MANIFEST_PATH = META_DIR / "htx_pages_manifest.json"

HEADERS = [
    "-H",
    "User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
    "-H",
    "Accept-Language: en-US,en;q=0.9",
]

CURL_CONNECT_TIMEOUT_SECONDS = 15
CURL_MAX_TIME_SECONDS = 45

LANGUAGES = {
    "en": {"slug": "英语", "path": "", "locale": "en-us"},
    "zh": {"slug": "中文", "path": "zh-cn", "locale": "zh-cn"},
    "ja": {"slug": "日文", "path": "ja-jp", "locale": "ja-jp"},
    "ko": {"slug": "韩文", "path": "ko-kr", "locale": "ko-kr"},
    "vi": {"slug": "越南文", "path": "vi-vi", "locale": "vi-vi"},
    "es": {"slug": "西班牙文", "path": "es-es", "locale": "es-es"},
    "ru": {"slug": "俄文", "path": "ru-ru", "locale": "ru-ru"},
}

ACTIVITY_CATEGORIES = [
    {"id": "900000179026", "name": "Official"},
    {"id": "64942173700817", "name": "New Crypto"},
    {"id": "360000039962", "name": "Trading Contest"},
    {"id": "34942173975022", "name": "Affiliates Special"},
    {"id": "25007410925848", "name": "SVIP Exclusive Events"},
    {"id": "360000064001", "name": "Other"},
]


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
    category_id: str
    category_name: str
    status: str = "saved"
    error: str | None = None
    source: str | None = None
    final_url: str | None = None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch HTX latest activity pages.")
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


def curl_html_with_meta(url: str, retries: int = 3, backoff_seconds: float = 2.0) -> tuple[str, int | None, str]:
    marker_url = "__CURL_EFFECTIVE_URL__:"
    marker_code = "__CURL_HTTP_CODE__:"
    last_error: Exception | None = None

    for attempt in range(retries):
        try:
            result = subprocess.run(
                [
                    "curl",
                    "-L",
                    "-sS",
                    "--connect-timeout",
                    str(CURL_CONNECT_TIMEOUT_SECONDS),
                    "--max-time",
                    str(CURL_MAX_TIME_SECONDS),
                    *HEADERS,
                    "-w",
                    f"\n{marker_url}%{{url_effective}}\n{marker_code}%{{http_code}}\n",
                    url,
                ],
                check=True,
                capture_output=True,
                text=True,
            )
        except subprocess.CalledProcessError as exc:
            last_error = exc
            if attempt < retries - 1:
                time.sleep(backoff_seconds * (attempt + 1))
                continue
            raise

        output = result.stdout
        if marker_url not in output or marker_code not in output:
            return output, None, url

        body, _, tail = output.rpartition(f"\n{marker_url}")
        effective_line, _, code_line = tail.partition(f"\n{marker_code}")
        try:
            status_code = int(code_line.strip())
        except ValueError:
            status_code = None

        if status_code == 429 and attempt < retries - 1:
            time.sleep(backoff_seconds * (attempt + 1))
            continue
        return body, status_code, effective_line.strip() or url

    if last_error is not None:
        raise last_error
    raise RuntimeError(f"request_failed:{url}")


def save_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def build_list_url(language_key: str, category_id: str) -> str:
    meta = LANGUAGES[language_key]
    if meta["path"]:
        return f"https://www.htx.com/{meta['path']}/support/list/{category_id}"
    return f"https://www.htx.com/support/list/{category_id}"


def build_detail_url(language_key: str, article_id: str) -> str:
    meta = LANGUAGES[language_key]
    if meta["path"]:
        return f"https://www.htx.com/{meta['path']}/support/{article_id}"
    return f"https://www.htx.com/support/{article_id}"


def parse_list_datetime(date_text: str, now: datetime | None = None) -> datetime:
    now = now or datetime.now(timezone.utc)
    cleaned = " ".join(date_text.split())
    full_match = re.fullmatch(r"(\d{4})/(\d{2})/(\d{2})\s+(\d{2}):(\d{2})", cleaned)
    if full_match:
        year, month, day, hour, minute = map(int, full_match.groups())
        return datetime(year, month, day, hour, minute, tzinfo=timezone.utc)

    short_match = re.fullmatch(r"(\d{2})/(\d{2})\s+(\d{2}):(\d{2})", cleaned)
    if short_match:
        month, day, hour, minute = map(int, short_match.groups())
        year = now.year
        candidate = datetime(year, month, day, hour, minute, tzinfo=timezone.utc)
        if candidate - now > timedelta(days=31):
            candidate = candidate.replace(year=year - 1)
        return candidate

    raise RuntimeError(f"unrecognized_list_date:{date_text}")


def extract_recent_articles_from_list_html(
    html: str,
    category: dict,
    days: int,
    now: datetime | None = None,
) -> list[dict]:
    now = now or datetime.now(timezone.utc)
    soup = BeautifulSoup(html, "html.parser")
    recent_articles: list[dict] = []
    cutoff = now - timedelta(days=days)

    for item in soup.select(".van-list.list .list-item"):
        link = item.select_one("a.list-field1[href]")
        date_node = item.select_one(".list-field3")
        if link is None or date_node is None:
            continue

        href = (link.get("href") or "").strip()
        title = " ".join(link.get_text(" ", strip=True).split())
        if not href or not title:
            continue

        article_match = re.search(r"/support/(\d+)", href)
        if not article_match:
            continue

        published_dt = parse_list_datetime(date_node.get_text(" ", strip=True), now=now)
        if not (cutoff.date() <= published_dt.date() <= now.date()):
            continue

        recent_articles.append(
            {
                "article_id": article_match.group(1),
                "title": title,
                "date": published_dt.date().isoformat(),
                "published_at": published_dt.isoformat(),
                "detail_path": f"/support/{article_match.group(1)}",
                "category_id": category["id"],
                "category_name": category["name"],
            }
        )

    recent_articles.sort(key=lambda item: (item["date"], item["title"]), reverse=True)
    return recent_articles


def get_recent_articles(days: int) -> tuple[list[dict], dict]:
    listing_snapshot: dict[str, object] = {
        "exchange": EXCHANGE,
        "list_source_language": "en",
        "list_source_url": HOME_URL,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "window_days": days,
        "categories": [],
    }

    deduped: dict[str, dict] = {}
    for category in ACTIVITY_CATEGORIES:
        list_url = build_list_url("en", category["id"])
        html, status_code, effective_url = curl_html_with_meta(list_url)
        if status_code and status_code >= 400:
            raise RuntimeError(f"list_http_status={status_code}:{list_url}")

        category_articles = extract_recent_articles_from_list_html(html, category, days=days)
        listing_snapshot["categories"].append(
            {
                "category_id": category["id"],
                "category_name": category["name"],
                "list_url": list_url,
                "final_url": effective_url,
                "recent_record_count": len(category_articles),
                "records": category_articles,
            }
        )

        for article in category_articles:
            existing = deduped.get(article["article_id"])
            if existing is None:
                deduped[article["article_id"]] = article
                continue

            merged_category_names = sorted(set(existing["category_name"].split(" | ")) | {article["category_name"]})
            merged_category_ids = sorted(set(existing["category_id"].split("|")) | {article["category_id"]})
            existing["category_name"] = " | ".join(merged_category_names)
            existing["category_id"] = "|".join(merged_category_ids)

    recent_articles = sorted(deduped.values(), key=lambda item: (item["date"], item["title"]), reverse=True)
    listing_snapshot["recent_record_count"] = len(recent_articles)
    return recent_articles, listing_snapshot


def validate_locale(language_key: str, html: str, final_url: str) -> None:
    expected_locale = LANGUAGES[language_key]["locale"]
    soup = BeautifulSoup(html, "html.parser")
    html_tag = soup.find("html")
    actual_locale = (html_tag.get("lang") or html_tag.get("class", [""])[0] if html_tag else "").strip()
    final_path = urlparse(final_url).path or ""

    if language_key == "en":
        if not final_path.startswith("/support/"):
            raise RuntimeError(f"unexpected_final_path:{final_path}")
    else:
        expected_prefix = f"/{expected_locale}/support/"
        if not final_path.startswith(expected_prefix):
            raise RuntimeError(f"unexpected_final_path:{final_path}")

    if actual_locale and actual_locale != expected_locale:
        raise RuntimeError(f"unexpected_html_locale:{actual_locale}")

    main_content = soup.select_one(".main-content")
    article_content = None
    if main_content is not None:
        article_content = main_content.select_one(".content.detail-content-pc-box") or main_content.select_one(".content")
    if main_content is None or article_content is None:
        raise RuntimeError("article_structure_not_found")


def main() -> int:
    args = parse_args()
    requested_languages = [lang for lang in args.languages if lang in LANGUAGES]
    if not requested_languages:
        raise SystemExit("No valid languages were requested.")

    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    META_DIR.mkdir(parents=True, exist_ok=True)

    recent_articles, listing_snapshot = get_recent_articles(args.days)
    LISTING_SNAPSHOT_PATH.write_text(json.dumps(listing_snapshot, ensure_ascii=False, indent=2), encoding="utf-8")

    records: list[ArticleRecord] = []
    errors: list[dict] = []
    locale_summary: dict[str, dict] = {}

    for language_key in requested_languages:
        language_meta = LANGUAGES[language_key]
        locale_summary[language_key] = {"saved": 0, "failed": 0}

        for item in recent_articles:
            detail_url = build_detail_url(language_key, item["article_id"])
            list_url = build_list_url("en", item["category_id"].split("|")[0])
            html_path = PAGES_DIR / language_meta["slug"] / EXCHANGE / item["date"] / f"{slugify(item['title'])}.html"
            record = ArticleRecord(
                exchange=EXCHANGE,
                language=language_meta["slug"],
                language_code=language_key,
                article_id=item["article_id"],
                title=item["title"],
                date=item["date"],
                list_url=list_url,
                detail_url=detail_url,
                html_path=str(html_path.relative_to(ROOT)),
                category_id=item["category_id"],
                category_name=item["category_name"],
                source="english_latest_activities_lists",
            )

            try:
                html, status_code, final_url = curl_html_with_meta(detail_url)
                record.final_url = final_url
                if status_code and status_code >= 400:
                    raise RuntimeError(f"http_status={status_code}")
                validate_locale(language_key, html, final_url)
                save_text(html_path, html)
                locale_summary[language_key]["saved"] += 1
            except Exception as exc:  # pragma: no cover
                record.status = "failed"
                record.error = str(exc)
                locale_summary[language_key]["failed"] += 1
                errors.append(
                    {
                        "article_id": item["article_id"],
                        "language_code": language_key,
                        "detail_url": detail_url,
                        "error": str(exc),
                    }
                )
            records.append(record)

    manifest = {
        "exchange": EXCHANGE,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "window_days": args.days,
        "listing_snapshot_path": str(LISTING_SNAPSHOT_PATH.relative_to(ROOT)),
        "recent_article_count": len(recent_articles),
        "saved_count": sum(1 for record in records if record.status == "saved"),
        "failed_count": sum(1 for record in records if record.status != "saved"),
        "locale_summary": locale_summary,
        "errors": errors,
        "records": [asdict(record) for record in records],
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "exchange": EXCHANGE,
                "recent_articles": len(recent_articles),
                "saved": manifest["saved_count"],
                "failed": manifest["failed_count"],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
