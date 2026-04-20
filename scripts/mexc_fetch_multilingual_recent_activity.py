#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(os.environ.get("CRAWL_EXCHANGE_ACTIVITY_ROOT", "/Users/kc/Desktop/个人资料/个人项目/爬取线索"))
META_PATH = ROOT / "meta" / "mexc_pages_manifest.json"
PAGES_DIR = ROOT / "pages"
ANNOUNCEMENTS_DIR = ROOT / "announcements"
INDEX_PATH = ROOT / "index.json"
EXCHANGE = "mexc"
LIST_URL = "https://www.mexc.com/announcements/latest-events/ongoing"
MIRROR_PREFIX = "https://r.jina.ai/http://"

LANGUAGES = {
    "en": {"name": "英语", "base": "www.mexc.com"},
    "zh": {"name": "中文", "base": "www.mexc.com/zh-CN"},
    "ja": {"name": "日文", "base": "www.mexc.com/ja-JP"},
    "ko": {"name": "韩文", "base": "www.mexc.com/ko-KR"},
    "vi": {"name": "越南文", "base": "www.mexc.com/vi-VN"},
    "es": {"name": "西班牙文", "base": "www.mexc.com/es-ES"},
    "ru": {"name": "俄文", "base": "www.mexc.com/ru-RU"},
}


def slugify(value: str) -> str:
    value = re.sub(r'[\\/:*?"<>|]+', " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    value = value.replace("&", " and ")
    value = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af\u0400-\u04ff\u00C0-\u024F -]+", "", value)
    value = re.sub(r"\s+", "-", value).strip("-")
    return value[:120] or "untitled"


def load_json(path: Path, default):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def merge_index(existing: list[dict], new_items: list[dict]) -> list[dict]:
    keyed = {(item["exchange"], item["language"], item["article_id"]): item for item in existing if item.get("exchange") != EXCHANGE}
    for item in new_items:
        keyed[(item["exchange"], item["language"], item["article_id"])] = item
    return sorted(keyed.values(), key=lambda item: (item["language"], item["date"], item["title"]))


def mirror_url(detail_url: str, lang_code: str) -> str:
    article_id = detail_url.rsplit("/", 1)[-1]
    base = LANGUAGES[lang_code]["base"]
    return f"{MIRROR_PREFIX}{base}/announcements/article/{article_id}"


def curl_text(url: str) -> str:
    result = subprocess.run(
        ["/bin/zsh", "-lc", f"curl --globoff -L -sS {shlex.quote(url)}"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def parse_mirror_payload(text: str) -> tuple[str, str]:
    if "ERR_TOO_MANY_REDIRECTS" in text:
        raise RuntimeError("too_many_redirects")
    if '"status":42206' in text or '"code":422' in text:
        raise RuntimeError("mirror_fetch_failed")

    title_match = re.search(r"^Title:\s*(.+)$", text, re.M)
    title = title_match.group(1).strip() if title_match else ""

    marker = "Markdown Content:"
    idx = text.find(marker)
    if idx == -1:
        raise RuntimeError("markdown_content_not_found")
    markdown = text[idx + len(marker):].strip()
    if not markdown:
        raise RuntimeError("empty_markdown")
    return title, markdown


def strip_leading_noise(markdown: str) -> str:
    heading_match = re.search(r"^# .+$", markdown, re.M)
    if heading_match:
        markdown = markdown[heading_match.start():].strip()
    return markdown


def extract_image(markdown: str) -> str:
    for pattern in [
        r"!\[Image \d+: poster\]\((https://[^)\s]+)\)",
        r"!\[poster\]\((https://[^)\s]+)\)",
    ]:
        match = re.search(pattern, markdown)
        if match:
            return match.group(1)
    return ""


def build_wrapped_html(title: str, source_url: str, markdown: str, note: str) -> str:
    escaped = (
        markdown.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    return (
        "<html><head><meta charset='utf-8'><title>"
        + title
        + "</title></head><body>"
        + f"<h1>{title}</h1>"
        + f"<p><strong>Original URL:</strong> <a href='{source_url}'>{source_url}</a></p>"
        + f"<p><strong>Source:</strong> {note}</p>"
        + f"<pre>{escaped}</pre>"
        + "</body></html>"
    )


def main() -> int:
    manifest = load_json(META_PATH, {})
    seed_records = [item for item in manifest.get("records", []) if item.get("language_code") == "en"]
    if not seed_records:
        raise SystemExit(f"No English MEXC seed records found in {META_PATH}")

    now = datetime.now(timezone.utc).isoformat()
    built_index: list[dict] = []
    multilingual_records: list[dict] = []
    errors: list[dict] = []

    for seed in seed_records:
        article_id = seed["article_id"]
        date = seed["date"]
        for lang_code, lang_meta in LANGUAGES.items():
            source_url = mirror_url(seed["detail_url"], lang_code)
            record = {
                "exchange": EXCHANGE,
                "language": lang_meta["name"],
                "language_code": lang_code,
                "article_id": article_id,
                "title": "",
                "date": date,
                "list_url": LIST_URL,
                "detail_url": seed["detail_url"] if lang_code == "en" else seed["detail_url"].replace("https://www.mexc.com", f"https://{lang_meta['base']}"),
                "html_path": "",
                "status": "saved",
                "source": "r.jina.ai mirror",
                "mirror_url": source_url,
            }
            try:
                payload = curl_text(source_url)
                parsed_title, markdown = parse_mirror_payload(payload)
                markdown = strip_leading_noise(markdown)
                if not markdown.startswith("# "):
                    raise RuntimeError("missing_heading")
                title_line = markdown.splitlines()[0].strip()
                title = title_line[2:].strip() or parsed_title or seed["title"]
                image = extract_image(markdown)
                slug = slugify(title)
                html_path = PAGES_DIR / lang_meta["name"] / EXCHANGE / date / f"{slug}.html"
                md_path = ANNOUNCEMENTS_DIR / lang_meta["name"] / EXCHANGE / date / f"{slug}.md"
                note = "Extracted from the r.jina.ai mirror because direct runtime access to MEXC was blocked."

                html_path.parent.mkdir(parents=True, exist_ok=True)
                md_path.parent.mkdir(parents=True, exist_ok=True)
                html_path.write_text(build_wrapped_html(title, record["detail_url"], markdown, note), encoding="utf-8")
                md_path.write_text(
                    "\n".join(
                        [
                            f"# {title}",
                            "",
                            f"- 交易所: MEXC",
                            f"- 语言: {lang_meta['name']}",
                            f"- 日期: {date}",
                            f"- 原文链接: {record['detail_url']}",
                            f"- 列表链接: {LIST_URL}",
                            f"- HTML文件: {html_path.relative_to(ROOT)}",
                            f"- 镜像链接: {source_url}",
                            "",
                            "## 正文",
                            "",
                            markdown,
                            "",
                        ]
                    ),
                    encoding="utf-8",
                )

                record["title"] = title
                record["html_path"] = str(html_path.relative_to(ROOT))
                record["announcement_path"] = str(md_path.relative_to(ROOT))
                multilingual_records.append(record)
                built_index.append(
                    {
                        "exchange": EXCHANGE,
                        "article_id": article_id,
                        "title": title,
                        "language": lang_meta["name"],
                        "language_code": lang_code,
                        "date": date,
                        "html_path": str(html_path.relative_to(ROOT)),
                        "announcement_path": str(md_path.relative_to(ROOT)),
                        "detail_url": record["detail_url"],
                        "images": [image] if image else [],
                        "generated_at": now,
                    }
                )
            except Exception as exc:  # noqa: BLE001
                record["status"] = "failed"
                record["error"] = str(exc)
                multilingual_records.append(record)
                errors.append(
                    {
                        "article_id": article_id,
                        "language_code": lang_code,
                        "detail_url": record["detail_url"],
                        "mirror_url": source_url,
                        "error": str(exc),
                    }
                )

    multilingual_manifest = {
        "exchange": EXCHANGE,
        "category": "latest-events/ongoing",
        "fetched_at": now,
        "saved_count": sum(1 for item in multilingual_records if item["status"] == "saved"),
        "failed_count": sum(1 for item in multilingual_records if item["status"] != "saved"),
        "records": multilingual_records,
        "errors": errors,
        "notes": [
            "Locale pages were requested through r.jina.ai because direct runtime access to MEXC was blocked.",
            "Korean pages may fail with redirect loops depending on the underlying MEXC locale routing.",
        ],
    }
    multilingual_manifest_path = ROOT / "meta" / "mexc_multilingual_pages_manifest.json"
    multilingual_manifest_path.write_text(json.dumps(multilingual_manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    merged = merge_index(load_json(INDEX_PATH, []), built_index)
    INDEX_PATH.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "exchange": EXCHANGE,
                "saved": multilingual_manifest["saved_count"],
                "failed": multilingual_manifest["failed_count"],
                "manifest": str(multilingual_manifest_path.relative_to(ROOT)),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
