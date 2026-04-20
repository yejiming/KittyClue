#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin

from bs4 import BeautifulSoup
from markdownify import markdownify as md


ROOT = Path(os.environ.get("CRAWL_EXCHANGE_ACTIVITY_ROOT", Path(__file__).resolve().parents[1]))
META_PATH = ROOT / "meta" / "htx_pages_manifest.json"
ANNOUNCEMENTS_DIR = ROOT / "announcements"
OUTPUT_INDEX = ROOT / "index.json"
EXCHANGE = "htx"


def slugify(value: str) -> str:
    value = re.sub(r"[\\/:*?\"<>|]+", " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    value = value.replace("&", " and ")
    value = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af\u0400-\u04ff -]+", "", value)
    value = re.sub(r"\s+", "-", value).strip("-")
    return value[:120] or "untitled"


def load_existing_index() -> list[dict]:
    if OUTPUT_INDEX.exists():
        return json.loads(OUTPUT_INDEX.read_text(encoding="utf-8"))
    return []


def merge_index(existing: list[dict], new_items: list[dict]) -> list[dict]:
    keyed = {(item["exchange"], item["language"], item["article_id"]): item for item in existing if item.get("exchange") != EXCHANGE}
    for item in new_items:
        keyed[(item["exchange"], item["language"], item["article_id"])] = item
    return sorted(keyed.values(), key=lambda item: (item["language"], item["date"], item["title"]))


def absolutize_content_urls(root: BeautifulSoup, base_url: str) -> None:
    for tag in root.select("[href]"):
        href = (tag.get("href") or "").strip()
        if href:
            tag["href"] = urljoin(base_url, href)
    for tag in root.select("[src]"):
        src = (tag.get("src") or "").strip()
        if src:
            tag["src"] = urljoin(base_url, src)
    for tag in root.select("[data-src]"):
        data_src = (tag.get("data-src") or "").strip()
        if data_src:
            absolute = urljoin(base_url, data_src)
            tag["data-src"] = absolute
            if not tag.get("src"):
                tag["src"] = absolute


def extract_article(html: str, base_url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one(".main-content") or soup.body
    if main is None:
        raise RuntimeError("main_content_not_found")

    title_node = main.select_one("h1.title")
    content_root = main.select_one(".content.detail-content-pc-box") or main.select_one(".content")
    if content_root is None:
        raise RuntimeError("article_content_not_found")

    for node in content_root.select("script, style, noscript"):
        node.decompose()
    absolutize_content_urls(content_root, base_url)

    images: list[str] = []
    for image in content_root.select("img"):
        src = (image.get("src") or image.get("data-src") or "").strip()
        if src and src not in images:
            images.append(src)

    category_tags = [
        " ".join(node.get_text(" ", strip=True).split())
        for node in main.select("dl.newLine span")
        if " ".join(node.get_text(" ", strip=True).split())
    ]
    published_at = ""
    published_node = main.select_one(".publier-date-logo .date-module")
    if published_node is not None:
        published_at = " ".join(published_node.get_text(" ", strip=True).split())

    markdown = md(str(content_root), heading_style="ATX").strip()
    markdown = re.sub(r"\n{3,}", "\n\n", markdown)

    return {
        "title": " ".join(title_node.get_text(" ", strip=True).split()) if title_node else "",
        "published_at": published_at,
        "categories": category_tags,
        "markdown": markdown,
        "images": images,
    }


def main() -> int:
    if not META_PATH.exists():
        raise SystemExit(f"Missing manifest: {META_PATH}")

    manifest = json.loads(META_PATH.read_text(encoding="utf-8"))
    built_index: list[dict] = []
    skipped: list[dict] = []

    for record in manifest.get("records", []):
        if record.get("status") != "saved":
            continue

        html_path = ROOT / record["html_path"]
        if not html_path.exists():
            continue

        try:
            article = extract_article(html_path.read_text(encoding="utf-8"), record["detail_url"])
        except Exception as exc:
            skipped.append(
                {
                    "article_id": record["article_id"],
                    "language_code": record["language_code"],
                    "html_path": record["html_path"],
                    "error": str(exc),
                }
            )
            continue
        title = article["title"] or record["title"]
        md_path = ANNOUNCEMENTS_DIR / record["language"] / EXCHANGE / record["date"] / f"{slugify(title)}.md"
        md_path.parent.mkdir(parents=True, exist_ok=True)

        image_block = ""
        if article["images"]:
            image_block = "\n\n## 配图\n\n" + "\n\n".join(f"![image_{idx + 1}]({src})" for idx, src in enumerate(article["images"]))

        category_line = ""
        if article["categories"]:
            category_line = f"- 栏目: {' / '.join(article['categories'])}\n"

        markdown = (
            f"# {title}\n\n"
            f"- 交易所: HTX\n"
            f"- 语言: {record['language']}\n"
            f"- 日期: {record['date']}\n"
            f"- 发布时间: {article['published_at']}\n"
            f"{category_line}"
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
                "title": title,
                "language": record["language"],
                "language_code": record["language_code"],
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
                "skipped": len(skipped),
                "index_path": str(OUTPUT_INDEX.relative_to(ROOT)),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
