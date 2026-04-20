#!/usr/bin/env python3
from __future__ import annotations

import argparse
import html
import json
import os
import re
import subprocess
import sys
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, urljoin, urlparse

from bs4 import BeautifulSoup


ROOT = Path(os.environ.get("CRAWL_EXCHANGE_ACTIVITY_ROOT", Path(__file__).resolve().parents[1]))
PAGES_DIR = ROOT / "pages"
META_DIR = ROOT / "meta"
EXCHANGE = "bitmart"
LISTING_SNAPSHOT_PATH = META_DIR / "bitmart_activity_listing.json"
MANIFEST_PATH = META_DIR / "bitmart_pages_manifest.json"

HEADERS = [
    "-H",
    "User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.0.0 Safari/537.36",
    "-H",
    "Accept-Language: en-US,en;q=0.9",
]

CURL_CONNECT_TIMEOUT_SECONDS = 15
CURL_MAX_TIME_SECONDS = 45

LANGUAGES = {
    "en": {"slug": "英语", "locale": "en-US", "api_language": "en_US", "list_url": "https://www.bitmart.com/en-US/events-center"},
    "zh": {"slug": "中文", "locale": "zh-CN", "api_language": "zh_CN", "list_url": "https://www.bitmart.com/zh-CN/events-center"},
    "ja": {"slug": "日文", "locale": "ja-JP", "api_language": "ja_JP", "list_url": "https://www.bitmart.com/ja-JP/events-center"},
    "ko": {"slug": "韩文", "locale": "ko-KR", "api_language": "ko_KR", "list_url": "https://www.bitmart.com/ko-KR/events-center"},
    "vi": {"slug": "越南文", "locale": "vi-VN", "api_language": "vi_VN", "list_url": "https://www.bitmart.com/vi-VN/events-center"},
    "es": {"slug": "西班牙文", "locale": "es-ES", "api_language": "es_ES", "list_url": "https://www.bitmart.com/es-ES/events-center"},
    "ru": {"slug": "俄文", "locale": "ru-RU", "api_language": "ru_RU", "list_url": "https://www.bitmart.com/ru-RU/events-center"},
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
    list_title: str | None = None
    list_desc: str | None = None
    list_tags: list[str] | None = None
    list_status: str | None = None
    list_image: str | None = None
    observed_dates: list[str] | None = None
    start_date: str | None = None
    end_date: str | None = None
    meta_description: str | None = None
    event_name: str | None = None
    event_images: list[str] | None = None
    activity_code: str | None = None
    detail_sections: list[dict] | None = None
    detail_api_url: str | None = None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch BitMart events-center activity pages.")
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
        [
            "curl",
            "-L",
            "-sS",
            "--connect-timeout",
            str(CURL_CONNECT_TIMEOUT_SECONDS),
            "--max-time",
            str(CURL_MAX_TIME_SECONDS),
            *HEADERS,
            url,
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def curl_json(url: str) -> dict:
    return json.loads(curl_html(url))


def save_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def normalize_href(href: str) -> str:
    parsed = urlparse(href)
    path = parsed.path or href
    path = re.sub(r"^/(?:[a-z]{2}-[A-Z]{2}|en|zh|ja|ko|vi|es|ru)(?=/)", "", path)
    if not path.startswith("/"):
        path = f"/{path}"
    return path


def build_detail_url(language_key: str, normalized_path: str) -> str:
    locale = LANGUAGES[language_key]["locale"]
    if normalized_path.startswith(f"/{locale}/"):
        return f"https://www.bitmart.com{normalized_path}"
    return f"https://www.bitmart.com/{locale}{normalized_path}"


def extract_event_ld_json(html: str) -> dict | None:
    soup = BeautifulSoup(html, "html.parser")
    for node in soup.select('script[type="application/ld+json"]'):
        text = node.get_text(strip=True)
        if not text:
            continue
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict) and payload.get("@type") == "Event":
            return payload
    return None


def extract_meta_description(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    meta = soup.select_one('meta[name="description"]')
    if meta is None:
        return ""
    return " ".join((meta.get("content") or "").split())


def parse_iso_date(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return None


def within_window(date_text: str, days: int) -> bool:
    target = datetime.fromisoformat(date_text).date()
    today = datetime.now(timezone.utc).date()
    return today - timedelta(days=days) <= target <= today


def extract_list_entries(language_key: str) -> tuple[dict[str, dict], dict]:
    list_url = LANGUAGES[language_key]["list_url"]
    html = curl_html(list_url)
    soup = BeautifulSoup(html, "html.parser")
    lang = (soup.html.get("lang") or "") if soup.html else ""
    title = soup.title.get_text(strip=True) if soup.title else ""

    deduped: dict[str, dict] = {}
    current_date = None

    for wrapper in soup.select("div.item-wrapper"):
        timeline = wrapper.select_one(".time-line .text")
        if timeline is not None:
            timeline_text = " ".join(timeline.get_text(" ", strip=True).split())
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", timeline_text):
                current_date = timeline_text

        link = wrapper.select_one("a.item[href]")
        title_node = wrapper.select_one(".item-title span")
        desc_node = wrapper.select_one(".item-desc")
        if link is None or title_node is None or desc_node is None or not current_date:
            continue

        href = (link.get("href") or "").strip()
        raw_title = " ".join(title_node.get_text(" ", strip=True).split())
        raw_desc = " ".join(desc_node.get_text(" ", strip=True).split())
        if not href or not raw_title or not raw_desc:
            continue

        normalized_path = normalize_href(urljoin(list_url, href))
        if normalized_path in {"/events-center"}:
            continue

        tags = [" ".join(node.get_text(" ", strip=True).split()) for node in link.select(".item-tags") if node.get_text(" ", strip=True)]
        status_node = link.select_one(".item-title .tag")
        status_text = " ".join(status_node.get_text(" ", strip=True).split()) if status_node else ""
        image_node = link.select_one(".item-img img")
        image_src = urljoin(list_url, image_node.get("src")) if image_node and image_node.get("src") else ""

        entry = deduped.get(normalized_path)
        if entry is None:
            deduped[normalized_path] = {
                "normalized_path": normalized_path,
                "detail_url": build_detail_url(language_key, normalized_path),
                "title": raw_title,
                "description": raw_desc,
                "tags": tags,
                "status": status_text,
                "image": image_src,
                "observed_dates": [current_date],
            }
            continue

        if current_date not in entry["observed_dates"]:
            entry["observed_dates"].append(current_date)

    for entry in deduped.values():
        entry["observed_dates"].sort()

    snapshot = {
        "language_code": language_key,
        "language": LANGUAGES[language_key]["slug"],
        "locale": lang,
        "title": title,
        "list_url": list_url,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "unique_item_count": len(deduped),
        "records": sorted(deduped.values(), key=lambda item: (item["observed_dates"][-1], item["title"]), reverse=True),
    }
    return deduped, snapshot


def build_article_id(normalized_path: str) -> str:
    return slugify(normalized_path.strip("/").replace("/", "-"))


def extract_activity_code(normalized_path: str) -> str:
    return normalized_path.rstrip("/").split("/")[-1]


def build_detail_api_url(language_key: str, activity_code: str) -> str:
    api_language = LANGUAGES[language_key]["api_language"]
    return (
        "https://www.bitmart.com/gw-api/mission/activityUser/userIntoActivity"
        f"?preview=false&activityCode={quote(activity_code)}&language={quote(api_language)}"
    )


def html_fragment_to_text(fragment: str) -> str:
    if not fragment:
        return ""

    soup = BeautifulSoup(fragment, "html.parser")
    for br in soup.find_all("br"):
        br.replace_with("\n")

    for table in soup.find_all("table"):
        rows: list[str] = []
        for tr in table.find_all("tr"):
            cells = [" ".join(cell.get_text(" ", strip=True).split()) for cell in tr.find_all(["th", "td"])]
            if cells:
                rows.append(" | ".join(cells))
        replacement = "\n".join(rows).strip()
        table.replace_with(replacement or "")

    blocks: list[str] = []
    for node in soup.find_all(["p", "li"]):
        text = " ".join(node.get_text(" ", strip=True).split())
        if text:
            blocks.append(html.unescape(text))

    if not blocks:
        text = " ".join(soup.get_text("\n", strip=True).split())
        return html.unescape(text)

    return "\n\n".join(blocks)


def extract_detail_sections(payload: dict) -> list[dict]:
    modules = ((payload.get("data") or {}).get("modules") or [])
    sections: list[dict] = []

    for module in modules:
        module_type = module.get("type")
        ext = module.get("ext") or {}

        if module_type == 1:
            intro_parts = []
            for key in ("headTitleTxt", "subTitleTxt"):
                text = html_fragment_to_text(ext.get(key) or "")
                if text:
                    intro_parts.append(text)
            if intro_parts:
                sections.append({"title": "活动简介", "body": "\n\n".join(intro_parts)})
            continue

        if module_type == 5:
            title = (ext.get("title") or "").strip() or "活动详情"
            body = html_fragment_to_text(ext.get("content") or "")
            if body:
                sections.append({"title": title, "body": body})
            continue

        if module_type == 10:
            card_lines: list[str] = []
            for sub_module in module.get("subModules") or []:
                sub_ext = sub_module.get("ext") or {}
                title = " ".join((sub_ext.get("title") or "").split())
                subtitle = html_fragment_to_text(sub_ext.get("subTitle") or "")
                description = html_fragment_to_text(sub_ext.get("description") or "")
                button_name = " ".join((sub_ext.get("linkButtonName") or "").split())
                url = (sub_ext.get("url") or "").strip()

                pieces = [piece for piece in [title, subtitle, description] if piece]
                if button_name and url:
                    pieces.append(f"{button_name}: {url}")
                elif url:
                    pieces.append(url)
                if pieces:
                    card_lines.append("\n".join(pieces))

            if card_lines:
                sections.append({"title": "活动项目", "body": "\n\n".join(card_lines)})

    return sections


def main() -> int:
    args = parse_args()
    requested_languages = [lang for lang in args.languages if lang in LANGUAGES]
    if not requested_languages:
        raise SystemExit("No valid languages were requested.")

    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    META_DIR.mkdir(parents=True, exist_ok=True)

    listing_snapshots: dict[str, dict] = {}
    localized_maps: dict[str, dict[str, dict]] = {}
    for language_key in requested_languages:
        localized_maps[language_key], listing_snapshots[language_key] = extract_list_entries(language_key)

    english_records = localized_maps.get("en")
    if not english_records:
        raise SystemExit("English BitMart events-center listing is required.")

    recent_candidates: list[dict] = []
    candidate_errors: list[dict] = []

    for normalized_path, entry in english_records.items():
        detail_url = build_detail_url("en", normalized_path)
        try:
            detail_html = curl_html(detail_url)
            event = extract_event_ld_json(detail_html)
            start_date = parse_iso_date(event.get("startDate") if event else None)
            end_date = parse_iso_date(event.get("endDate") if event else None)
            reference_date = start_date or entry["observed_dates"][-1]
            if not within_window(reference_date, args.days):
                continue
            recent_candidates.append(
                {
                    "normalized_path": normalized_path,
                    "article_id": build_article_id(normalized_path),
                    "reference_date": reference_date,
                    "start_date": start_date,
                    "end_date": end_date,
                    "detail_url": detail_url,
                    "activity_code": extract_activity_code(normalized_path),
                    "event_name": event.get("name") if event else "",
                    "meta_description": extract_meta_description(detail_html),
                    "event_images": (event.get("image") or []) if event else [],
                }
            )
        except Exception as exc:  # pragma: no cover
            candidate_errors.append({"normalized_path": normalized_path, "detail_url": detail_url, "error": str(exc)})

    recent_candidates.sort(key=lambda item: (item["reference_date"], item["article_id"]), reverse=True)

    records: list[ArticleRecord] = []
    errors: list[dict] = list(candidate_errors)
    locale_summary: dict[str, dict] = {language_key: {"saved": 0, "failed": 0} for language_key in requested_languages}

    for language_key in requested_languages:
        language_meta = LANGUAGES[language_key]
        localized_records = localized_maps.get(language_key, {})

        for candidate in recent_candidates:
            localized_entry = localized_records.get(candidate["normalized_path"])
            detail_url = build_detail_url(language_key, candidate["normalized_path"])
            title = (
                localized_entry["title"]
                if localized_entry is not None
                else english_records[candidate["normalized_path"]]["title"]
            )
            html_path = PAGES_DIR / language_meta["slug"] / EXCHANGE / candidate["reference_date"] / f"{slugify(title)}.html"
            record = ArticleRecord(
                exchange=EXCHANGE,
                language=language_meta["slug"],
                language_code=language_key,
                article_id=candidate["article_id"],
                title=title,
                date=candidate["reference_date"],
                list_url=language_meta["list_url"],
                detail_url=detail_url,
                html_path=str(html_path.relative_to(ROOT)),
                source="bitmart_events_center",
                list_title=title,
                list_desc=(localized_entry or english_records[candidate["normalized_path"]]).get("description"),
                list_tags=(localized_entry or english_records[candidate["normalized_path"]]).get("tags"),
                list_status=(localized_entry or english_records[candidate["normalized_path"]]).get("status"),
                list_image=(localized_entry or english_records[candidate["normalized_path"]]).get("image"),
                observed_dates=(localized_entry or english_records[candidate["normalized_path"]]).get("observed_dates"),
                start_date=candidate["start_date"],
                end_date=candidate["end_date"],
                event_name=candidate["event_name"] or None,
                meta_description=candidate["meta_description"] or None,
                event_images=candidate["event_images"] or [],
                activity_code=candidate["activity_code"],
            )

            try:
                detail_html = curl_html(detail_url)
                detail_api_url = build_detail_api_url(language_key, candidate["activity_code"])
                detail_payload = curl_json(detail_api_url)
                event = extract_event_ld_json(detail_html)
                record.final_url = detail_url
                record.detail_api_url = detail_api_url
                record.meta_description = extract_meta_description(detail_html) or record.meta_description
                record.detail_sections = extract_detail_sections(detail_payload)
                if event:
                    record.event_name = event.get("name") or record.event_name
                    record.start_date = parse_iso_date(event.get("startDate")) or record.start_date
                    record.end_date = parse_iso_date(event.get("endDate")) or record.end_date
                    record.event_images = event.get("image") or record.event_images
                save_text(html_path, detail_html)
                locale_summary[language_key]["saved"] += 1
            except Exception as exc:  # pragma: no cover
                record.status = "failed"
                record.error = str(exc)
                locale_summary[language_key]["failed"] += 1
                errors.append(
                    {
                        "article_id": candidate["article_id"],
                        "language_code": language_key,
                        "detail_url": detail_url,
                        "error": str(exc),
                    }
                )
            records.append(record)

    LISTING_SNAPSHOT_PATH.write_text(
        json.dumps(
            {
                "exchange": EXCHANGE,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "window_days": args.days,
                "recent_candidate_count": len(recent_candidates),
                "candidate_errors": candidate_errors,
                "locales": listing_snapshots,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    manifest = {
        "exchange": EXCHANGE,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "window_days": args.days,
        "listing_snapshot_path": str(LISTING_SNAPSHOT_PATH.relative_to(ROOT)),
        "recent_candidate_count": len(recent_candidates),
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
                "recent_candidates": len(recent_candidates),
                "saved": manifest["saved_count"],
                "failed": manifest["failed_count"],
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
