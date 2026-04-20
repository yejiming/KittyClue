#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PAGES_DIR = ROOT / "pages"
META_DIR = ROOT / "meta"
EXCHANGE = "kucoin"
LIST_URL = "https://www.kucoin.com/announcement/activities"
LISTING_SNAPSHOT_PATH = META_DIR / "kucoin_activity_listing.json"
MANIFEST_PATH = META_DIR / "kucoin_pages_manifest.json"

LANGUAGES = {
    "en": {"slug": "英语", "list_url": "https://www.kucoin.com/announcement/activities", "path_prefix": "/en-"},
    "zh": {"slug": "中文", "list_url": "https://www.kucoin.com/zh-hant/announcement/activities", "path_prefix": "/hk-"},
    "ja": {"slug": "日文", "list_url": "https://www.kucoin.com/ja/announcement/activities", "path_prefix": "/jp-"},
    "ko": {"slug": "韩文", "list_url": "https://www.kucoin.com/ko/announcement/activities", "path_prefix": "/kr-"},
    "vi": {"slug": "越南文", "list_url": "https://www.kucoin.com/vi/announcement/activities", "path_prefix": "/vn-"},
    "es": {"slug": "西班牙文", "list_url": "https://www.kucoin.com/es/announcement/activities", "path_prefix": "/es-"},
    "ru": {"slug": "俄文", "list_url": "https://www.kucoin.com/ru/announcement/activities", "path_prefix": "/ru-"},
}

HEADERS = [
    "-H",
    "User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
    "-H",
    "Accept-Language: en-US,en;q=0.9",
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
    status: str = "saved"
    error: str | None = None
    source: str | None = None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch KuCoin latest activity pages.")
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


def extract_next_data(html: str) -> dict:
    match = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', html, re.S)
    if not match:
        raise RuntimeError("next_data_not_found")
    return json.loads(match.group(1))


def within_days(ts: int, days: int) -> bool:
    date_value = datetime.fromtimestamp(ts, tz=timezone.utc).date()
    today = datetime.now(timezone.utc).date()
    return today - timedelta(days=days) <= date_value <= today


def build_detail_url(path: str) -> str:
    normalized = path if path.startswith("/") else f"/{path}"
    return f"https://www.kucoin.com/announcement{normalized}"


def get_recent_articles(language_key: str, days: int) -> tuple[list[dict], dict]:
    list_url = LANGUAGES[language_key]["list_url"]
    html = curl_html(list_url)
    next_data = extract_next_data(html)
    announcement = next_data["props"]["pageProps"]["initialDvaState"]["announcement"]
    records = announcement.get("records") or []

    recent_articles: list[dict] = []
    for item in records:
        publish_ts = int(item["publish_ts"])
        if not within_days(publish_ts, days):
            continue
        recent_articles.append(
            {
                "article_id": str(item["id"]),
                "title": item["title"],
                "summary": item.get("summary") or "",
                "date": datetime.fromtimestamp(publish_ts, tz=timezone.utc).date().isoformat(),
                "publish_at": item.get("publish_at") or "",
                "publish_ts": publish_ts,
                "path": item["path"],
                "detail_url": build_detail_url(item["path"]),
                "images": item.get("images") or [],
                "categories": item.get("categories") or [],
            }
        )

    recent_articles.sort(key=lambda item: (item["publish_ts"], item["title"]), reverse=True)
    listing_snapshot = {
        "exchange": EXCHANGE,
        "language_code": language_key,
        "language": LANGUAGES[language_key]["slug"],
        "list_url": list_url,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "window_days": days,
        "listing_record_count": len(records),
        "recent_record_count": len(recent_articles),
        "pagination": announcement.get("pagination") or {},
        "records": recent_articles,
    }
    return recent_articles, listing_snapshot


def save_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main() -> int:
    args = parse_args()
    requested_languages = [lang for lang in args.languages if lang in LANGUAGES]
    if not requested_languages:
        raise SystemExit("No valid languages were requested.")

    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    META_DIR.mkdir(parents=True, exist_ok=True)

    records: list[ArticleRecord] = []
    errors: list[dict] = []
    listing_snapshots: dict[str, dict] = {}

    for language_key in requested_languages:
        language_meta = LANGUAGES[language_key]
        recent_articles, listing_snapshot = get_recent_articles(language_key, args.days)
        listing_snapshots[language_key] = listing_snapshot

        for item in recent_articles:
            html_path = PAGES_DIR / language_meta["slug"] / EXCHANGE / item["date"] / f"{slugify(item['title'])}.html"
            record = ArticleRecord(
                exchange=EXCHANGE,
                language=language_meta["slug"],
                language_code=language_key,
                article_id=item["article_id"],
                title=item["title"],
                date=item["date"],
                list_url=language_meta["list_url"],
                detail_url=item["detail_url"],
                html_path=str(html_path.relative_to(ROOT)),
                source="localized_list_page",
            )

            if not item["path"].startswith(language_meta["path_prefix"]):
                record.status = "failed"
                record.error = f"list_path_prefix_mismatch:{item['path']}"
                errors.append({"article_id": item["article_id"], "language_code": language_key, "detail_url": item["detail_url"], "error": record.error})
                records.append(record)
                continue

            try:
                detail_html = curl_html(item["detail_url"])
                save_text(html_path, detail_html)
            except Exception as exc:  # pragma: no cover
                record.status = "failed"
                record.error = str(exc)
                errors.append({"article_id": item["article_id"], "language_code": language_key, "detail_url": item["detail_url"], "error": str(exc)})
            records.append(record)

    LISTING_SNAPSHOT_PATH.write_text(json.dumps(listing_snapshots, ensure_ascii=False, indent=2), encoding="utf-8")

    manifest = {
        "exchange": EXCHANGE,
        "list_url": LIST_URL,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "window_days": args.days,
        "listing_snapshot_path": str(LISTING_SNAPSHOT_PATH.relative_to(ROOT)),
        "saved_count": sum(1 for record in records if record.status == "saved"),
        "failed_count": sum(1 for record in records if record.status != "saved"),
        "errors": errors,
        "records": [asdict(record) for record in records],
    }
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"exchange": EXCHANGE, "saved": manifest["saved_count"], "failed": manifest["failed_count"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
