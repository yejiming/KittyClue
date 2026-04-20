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


ROOT = Path(os.environ.get("CRAWL_EXCHANGE_ACTIVITY_ROOT", Path(__file__).resolve().parents[1]))
PAGES_DIR = ROOT / "pages"
META_DIR = ROOT / "meta"
EXCHANGE = "gate"
MINIAPP_HOST = "https://miniapp.gate.com"
CATEGORY = "activity"

# Extracted from live page 1 and page 2 of Gate latest events on 2026-03-26.
# Page 2 already reaches 6 days ago, so this covers the current 7-day window.
RECENT_ACTIVITY_IDS = [
    50432, 50425, 50423, 50422, 50421, 50419, 50415, 50398, 50396, 50392,
    50389, 50388, 50379, 50378, 50374, 50371, 50370, 50368, 50367, 50362,
    50355, 50354, 50350, 50342, 50341, 50337, 50336, 50335, 50334, 50330,
]

LANGUAGES = {
    "en": {"slug": "英语", "path": "en", "supported": True},
    "zh": {"slug": "中文", "path": "zh", "supported": True},
    "ja": {"slug": "日文", "path": "ja", "supported": True},
    "ko": {"slug": "韩文", "path": "ko", "supported": False},
    "vi": {"slug": "越南文", "path": "vi", "supported": True},
    "es": {"slug": "西班牙文", "path": "es", "supported": True},
    "ru": {"slug": "俄文", "path": "ru", "supported": True},
}

HEADERS = [
    "-H",
    "User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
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
    json_url: str | None = None
    json_path: str | None = None
    published_at: str | None = None
    content_lang: str | None = None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch Gate latest events announcement pages.")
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


def curl_text(url: str) -> str:
    result = subprocess.run(
        ["curl", "-L", "-sS", *HEADERS, url],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def fetch_build_id() -> str:
    html = curl_text(f"{MINIAPP_HOST}/en/announcements/{CATEGORY}")
    match = re.search(r'"buildId":"([^"]+)"', html)
    if not match:
        raise RuntimeError("gate_build_id_not_found")
    return match.group(1)


def build_list_url(language_key: str) -> str:
    return f"{MINIAPP_HOST}/{LANGUAGES[language_key]['path']}/announcements/{CATEGORY}"


def build_detail_url(language_key: str, article_id: int) -> str:
    return f"{MINIAPP_HOST}/{LANGUAGES[language_key]['path']}/announcements/article/{article_id}"


def build_json_url(build_id: str, language_key: str, article_id: int) -> str:
    return (
        f"{MINIAPP_HOST}/announcements/_next/data/{build_id}/"
        f"{LANGUAGES[language_key]['path']}/announcements/article/{article_id}.json?slug={article_id}"
    )


def save_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    args = parse_args()
    requested_languages = [lang for lang in args.languages if lang in LANGUAGES]
    if not requested_languages:
        raise SystemExit("No valid languages were requested.")

    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    META_DIR.mkdir(parents=True, exist_ok=True)

    build_id = fetch_build_id()
    list_url = build_list_url("en")
    records: list[ArticleRecord] = []
    errors: list[dict] = []
    cutoff = datetime.now(timezone.utc).date() - timedelta(days=args.days)

    for language_key in requested_languages:
        language_meta = LANGUAGES[language_key]
        if not language_meta["supported"]:
            for article_id in RECENT_ACTIVITY_IDS:
                record = ArticleRecord(
                    exchange=EXCHANGE,
                    language=language_meta["slug"],
                    language_code=language_key,
                    article_id=str(article_id),
                    title="",
                    date="",
                    list_url=list_url,
                    detail_url=build_detail_url(language_key, article_id),
                    html_path="",
                    status="failed",
                    error="unsupported_locale_on_gate",
                    source="miniapp_locale_check",
                )
                records.append(record)
                errors.append(
                    {
                        "language_code": language_key,
                        "article_id": str(article_id),
                        "error": record.error,
                        "detail_url": record.detail_url,
                    }
                )
            continue

        for article_id in RECENT_ACTIVITY_IDS:
            json_url = build_json_url(build_id, language_key, article_id)
            detail_url = build_detail_url(language_key, article_id)
            record = ArticleRecord(
                exchange=EXCHANGE,
                language=language_meta["slug"],
                language_code=language_key,
                article_id=str(article_id),
                title="",
                date="",
                list_url=list_url,
                detail_url=detail_url,
                html_path="",
                source="miniapp_next_data",
                json_url=json_url,
            )
            try:
                payload = json.loads(curl_text(json_url))
                detail = payload["pageProps"]["detail"]
                published_at = detail["date"]
                article_date = published_at.split(" ", 1)[0]
                if datetime.fromisoformat(article_date).date() < cutoff:
                    continue

                title = detail["title"]
                slug = slugify(title)
                html_path = PAGES_DIR / language_meta["slug"] / EXCHANGE / article_date / f"{slug}.html"
                json_path = META_DIR / "gate_json" / language_meta["slug"] / f"{article_id}.json"
                html = curl_text(detail_url)

                save_text(html_path, html)
                save_text(json_path, json.dumps(payload, ensure_ascii=False, indent=2))

                record.title = title
                record.date = article_date
                record.html_path = str(html_path.relative_to(ROOT))
                record.json_path = str(json_path.relative_to(ROOT))
                record.published_at = published_at
                record.content_lang = detail.get("content_lang") or language_key
            except Exception as exc:  # noqa: BLE001
                record.status = "failed"
                record.error = str(exc)
                errors.append(
                    {
                        "language_code": language_key,
                        "article_id": str(article_id),
                        "error": record.error,
                        "detail_url": detail_url,
                        "json_url": json_url,
                    }
                )
            records.append(record)

    manifest = {
        "exchange": EXCHANGE,
        "category": CATEGORY,
        "days": args.days,
        "build_id": build_id,
        "list_url": list_url,
        "article_ids": RECENT_ACTIVITY_IDS,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "saved_count": sum(1 for record in records if record.status == "saved"),
        "failed_count": sum(1 for record in records if record.status != "saved"),
        "records": [asdict(record) for record in records],
        "errors": errors,
    }
    manifest_path = META_DIR / "gate_pages_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "exchange": EXCHANGE,
                "saved": manifest["saved_count"],
                "failed": manifest["failed_count"],
                "manifest": str(manifest_path.relative_to(ROOT)),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
