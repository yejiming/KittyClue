#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from bs4 import BeautifulSoup
from markdownify import markdownify as md


ROOT = Path(os.environ.get('CRAWL_EXCHANGE_ACTIVITY_ROOT', Path(__file__).resolve().parents[1]))
META_PATH = ROOT / "meta" / "binance_pages_manifest.json"
ANNOUNCEMENTS_DIR = ROOT / "announcements"
OUTPUT_INDEX = ROOT / "index.json"
EXCHANGE = "binance"


def slugify(value: str) -> str:
    value = re.sub(r"[\\/:*?\"<>|]+", " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    value = value.replace("&", " and ")
    value = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af\u0400-\u04ff -]+", "", value)
    value = re.sub(r"\s+", "-", value).strip("-")
    return value[:120] or "untitled"


def normalize_src(src: str) -> str:
    if src.startswith("//"):
        return f"https:{src}"
    return src


def extract_article(html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    title = soup.select_one("h1")
    published = soup.select_one("#support_article")
    header_date = soup.find(string=re.compile(r"Published on "))
    article_root = soup.select_one("#support_article")
    content_root = article_root if article_root else soup.body

    for node in content_root.select("script, style, noscript"):
        node.decompose()

    images = []
    for img in content_root.select("img"):
        src = img.get("src") or img.get("data-src") or ""
        src = normalize_src(src.strip())
        if src:
            images.append(src)

    content_html = str(content_root)
    markdown = md(content_html, heading_style="ATX")
    markdown = re.sub(r"\n{3,}", "\n\n", markdown).strip()

    date_match = re.search(r"Published on ([0-9-]{10}(?: [0-9:]{5})?)", header_date or "")
    return {
        "title": title.get_text(" ", strip=True) if title else "",
        "published_at": date_match.group(1) if date_match else "",
        "markdown": markdown,
        "images": list(dict.fromkeys(images)),
    }


def infer_language_code(language_name: str) -> str:
    mapping = {
        "英语": "en",
        "中文": "zh",
        "日文": "ja",
        "韩文": "ko",
        "越南文": "vi",
        "西班牙文": "es",
        "俄文": "ru",
    }
    return mapping.get(language_name, "")


def load_existing_index() -> list[dict]:
    if OUTPUT_INDEX.exists():
        return json.loads(OUTPUT_INDEX.read_text(encoding="utf-8"))
    return []


def merge_index(existing: list[dict], new_items: list[dict]) -> list[dict]:
    keyed = {
        (item["exchange"], item["language"], item["article_id"]): item
        for item in existing
        if item.get("exchange") != EXCHANGE
    }
    for item in new_items:
        keyed[(item["exchange"], item["language"], item["article_id"])] = item
    return sorted(keyed.values(), key=lambda item: (item["language"], item["date"], item["title"]))


def main() -> int:
    if not META_PATH.exists():
        raise SystemExit(f"Missing manifest: {META_PATH}")

    manifest = json.loads(META_PATH.read_text(encoding="utf-8"))
    built_index: list[dict] = []

    for record in manifest.get("records", []):
        if record.get("status") != "saved":
            continue

        html_path = ROOT / record["html_path"]
        if not html_path.exists():
            continue

        article = extract_article(html_path.read_text(encoding="utf-8"))
        slug = slugify(record["title"])
        md_path = ANNOUNCEMENTS_DIR / record["language"] / EXCHANGE / record["date"] / f"{slug}.md"
        md_path.parent.mkdir(parents=True, exist_ok=True)

        image_block = ""
        if article["images"]:
            image_lines = [f"![image_{idx + 1}]({src})" for idx, src in enumerate(article["images"])]
            image_block = "\n\n## 配图\n\n" + "\n\n".join(image_lines)

        markdown = (
            f"# {article['title'] or record['title']}\n\n"
            f"- 交易所: Binance\n"
            f"- 语言: {record['language']}\n"
            f"- 日期: {record['date']}\n"
            f"- 发布时间: {article['published_at']}\n"
            f"- 原文链接: {record['detail_url']}\n"
            f"- HTML文件: {record['html_path']}\n\n"
            f"## 正文\n\n"
            f"{article['markdown']}"
            f"{image_block}\n"
        )
        md_path.write_text(markdown, encoding="utf-8")

        built_index.append(
            {
                "exchange": EXCHANGE,
                "article_id": record["article_id"],
                "title": record["title"],
                "language": record["language"],
                "language_code": infer_language_code(record["language"]),
                "date": record["date"],
                "html_path": record["html_path"],
                "announcement_path": str(md_path.relative_to(ROOT)),
                "detail_url": record["detail_url"],
                "images": article["images"],
                "generated_at": datetime.now(timezone.utc).isoformat(),
            }
        )

    merged = merge_index(load_existing_index(), built_index)
    OUTPUT_INDEX.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "exchange": EXCHANGE,
                "built": len(built_index),
                "index_path": str(OUTPUT_INDEX.relative_to(ROOT)),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
