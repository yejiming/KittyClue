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
EXCHANGE = "okx"
LIST_URL = "https://www.okx.com/help/section/latest-events"
LATEST_TAG_ID = "H3WtXtNpsKyvz4Xb6IFvp"
MANUAL_SEED_URLS = [
    "https://www.okx.com/en-sg/help/okx-flash-earn-is-now-live-get-started-with-mon-monad-and-share-60-000-000",
]

LANGUAGES = {
    "en": {"slug": "英语", "path": "en-sg", "locale": "en_SG"},
    "zh": {"slug": "中文", "path": "zh-hans-sg", "locale": "zh_CN"},
    "ja": {"slug": "日文", "path": "ja", "locale": "ja_JP"},
    "ko": {"slug": "韩文", "path": "ko", "locale": "ko_KR"},
    "vi": {"slug": "越南文", "path": "vi", "locale": "vi_VN"},
    "es": {"slug": "西班牙文", "path": "es-la", "locale": "es_419"},
    "ru": {"slug": "俄文", "path": "ru", "locale": "ru_RU"},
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
    parser = argparse.ArgumentParser(description="Fetch OKX announcement pages.")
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


def curl_json(url: str) -> dict:
    result = subprocess.run(
        ["curl", "-L", "-sS", url],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def curl_html(url: str) -> str:
    result = subprocess.run(
        ["curl", "-L", "-sS", url],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def curl_headers(url: str) -> str:
    result = subprocess.run(
        ["curl", "-L", "-sS", "-I", url],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def parse_app_state(html: str) -> dict:
    match = re.search(
        r'<script[^>]+id="appState"[^>]*>\s*(\{.*?\})\s*</script>',
        html,
        re.S,
    )
    if not match:
        raise RuntimeError("appState_not_found")
    return json.loads(match.group(1))


def extract_final_status_and_url(headers_text: str) -> tuple[int | None, str | None]:
    sections = [chunk.strip() for chunk in headers_text.split("\n\n") if chunk.strip()]
    final = sections[-1] if sections else headers_text
    status_match = re.search(r"HTTP/\S+\s+(\d{3})", final)
    status = int(status_match.group(1)) if status_match else None
    locations = re.findall(r"^location:\s*(.+)$", headers_text, re.I | re.M)
    final_url = locations[-1] if locations else None
    return status, final_url


def within_days(ts_text: str, days: int) -> bool:
    ts = datetime.fromtimestamp(int(ts_text), tz=timezone.utc).date()
    today = datetime.now(timezone.utc).date()
    return today - timedelta(days=days) <= ts <= today


def normalize_listing_item(item: dict) -> dict:
    ts = int(item["publishTime"])
    date_text = datetime.fromtimestamp(ts, tz=timezone.utc).date().isoformat()
    article_id = item["slug"]
    return {
        "article_id": article_id,
        "slug": item["slug"],
        "title": item["title"],
        "date": date_text,
        "publish_time": item["publishTime"],
        "section_slug": item.get("sectionSlug"),
        "root_section_id": item.get("rootSectionId"),
        "url": item["url"],
    }


def extract_seed_article(seed_url: str, days: int) -> dict | None:
    html = curl_html(seed_url)
    app_state = parse_app_state(html)
    current_post = (
        app_state.get("appContext", {})
        .get("serverSideProps", {})
        .get("currentPost")
    )
    if not current_post:
        raise RuntimeError(f"currentPost_not_found:{seed_url}")

    section_slug = ((current_post.get("section") or {}).get("slug") or "").strip()
    if section_slug != "latest-events":
        return None

    publish_time = (current_post.get("publishTime") or "").strip()
    if not publish_time:
        raise RuntimeError(f"publishTime_not_found:{seed_url}")
    published_dt = datetime.fromisoformat(publish_time)
    published_date = published_dt.date()
    today = datetime.now(timezone.utc).date()
    if not (today - timedelta(days=days) <= published_date <= today):
        return None

    return {
        "article_id": current_post["slug"],
        "slug": current_post["slug"],
        "title": current_post["title"],
        "date": published_date.isoformat(),
        "publish_time": str(int(published_dt.timestamp())),
        "section_slug": section_slug,
        "root_section_id": (current_post.get("section") or {}).get("id"),
        "url": seed_url,
    }


def merge_articles(items: list[dict]) -> list[dict]:
    keyed: dict[str, dict] = {}
    for item in items:
        existing = keyed.get(item["article_id"])
        if existing is None:
            keyed[item["article_id"]] = item
            continue
        if existing.get("source_priority", 99) > item.get("source_priority", 99):
            keyed[item["article_id"]] = item
    merged = list(keyed.values())
    merged.sort(key=lambda item: (item["date"], item["title"]), reverse=True)
    for item in merged:
        item.pop("source_priority", None)
    return merged


def get_recent_articles(days: int) -> tuple[list[dict], list[str]]:
    latest_tag_url = (
        "https://www.okx.com/priapi/v1/assistant/service-center/search/articles"
        f"?sort=new&size=15&page=1&exclude=content&articleTagIds={LATEST_TAG_ID}&categories=announcements"
    )
    latest_tag = curl_json(latest_tag_url).get("data", {})
    latest_items = [normalize_listing_item(item) for item in latest_tag.get("list", [])]
    latest_recent = [item for item in latest_items if within_days(item["publish_time"], days)]
    for item in latest_recent:
        item["source_priority"] = 1

    page = 1
    broad_recent: list[dict] = []
    while True:
        broad_url = (
            "https://www.okx.com/priapi/v1/assistant/service-center/search/articles"
            f"?sort=new&size=15&page={page}&exclude=content&categories=announcements"
        )
        payload = curl_json(broad_url).get("data", {})
        items = [normalize_listing_item(item) for item in payload.get("list", [])]
        if not items:
            break
        for item in items:
            if within_days(item["publish_time"], days):
                item["source_priority"] = 2
                broad_recent.append(item)
        oldest = min(int(item["publish_time"]) for item in items)
        oldest_date = datetime.fromtimestamp(oldest, tz=timezone.utc).date()
        if oldest_date < datetime.now(timezone.utc).date() - timedelta(days=days):
            break
        page += 1

    seed_recent: list[dict] = []
    for seed_url in MANUAL_SEED_URLS:
        seed_item = extract_seed_article(seed_url, days)
        if seed_item:
            seed_item["source_priority"] = 0
            seed_recent.append(seed_item)

    merged = merge_articles(latest_recent + broad_recent + seed_recent)

    sources: list[str] = []
    if latest_recent:
        sources.append("articleTagIds")
    if broad_recent:
        sources.append("categories")
    if seed_recent:
        sources.append("manual_seeds")
    return merged, sources or ["none"]


def build_detail_url(language_key: str, slug: str) -> str:
    return f"https://www.okx.com/{LANGUAGES[language_key]['path']}/help/{slug}"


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

    records: list[ArticleRecord] = []
    errors: list[dict] = []

    recent_articles, sources = get_recent_articles(args.days)

    for language_key in requested_languages:
        language_meta = LANGUAGES[language_key]
        for item in recent_articles:
            detail_url = build_detail_url(language_key, item["slug"])
            slug = slugify(item["title"])
            html_path = PAGES_DIR / language_meta["slug"] / EXCHANGE / item["date"] / f"{slug}.html"
            record = ArticleRecord(
                exchange=EXCHANGE,
                language=language_meta["slug"],
                language_code=language_key,
                article_id=item["article_id"],
                title=item["title"],
                date=item["date"],
                list_url=LIST_URL,
                detail_url=detail_url,
                html_path=str(html_path.relative_to(ROOT)),
                source="+".join(sources),
            )
            try:
                headers = curl_headers(detail_url)
                status, final_url = extract_final_status_and_url(headers)
                record.final_url = final_url or detail_url
                parsed_final = urlparse(record.final_url)
                final_path = parsed_final.path or ""
                expected_prefix = f"/{language_meta['path']}/help/"

                if status and status >= 400:
                    raise RuntimeError(f"http_status={status}")
                if not final_path.startswith(expected_prefix):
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
                    "error": "No recent OKX announcement records found from fallback feeds.",
                }
            )

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "exchange": EXCHANGE,
        "days": args.days,
        "languages_requested": requested_languages,
        "source_used": sources,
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
                "source_used": sources,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
