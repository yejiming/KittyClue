#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from bs4 import BeautifulSoup


ROOT = Path(os.environ.get('CRAWL_EXCHANGE_ACTIVITY_ROOT', Path(__file__).resolve().parents[1]))
META_PATH = ROOT / "meta" / "bybit_pages_manifest.json"
ANNOUNCEMENTS_DIR = ROOT / "announcements"
OUTPUT_INDEX = ROOT / "index.json"
EXCHANGE = "bybit"


def slugify(value: str) -> str:
    value = re.sub(r"[\\/:*?\"<>|]+", " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    value = value.replace("&", " and ")
    value = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af\u0400-\u04ff -]+", "", value)
    value = re.sub(r"\s+", "-", value).strip("-")
    return value[:120] or "untitled"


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
    keyed = {(item["exchange"], item["language"], item["article_id"]): item for item in existing if item.get("exchange") != EXCHANGE}
    for item in new_items:
        keyed[(item["exchange"], item["language"], item["article_id"])] = item
    return sorted(keyed.values(), key=lambda item: (item["language"], item["date"], item["title"]))


def extract_next_data(html: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    node = soup.select_one("#__NEXT_DATA__")
    if not node or not node.string:
        raise RuntimeError("next_data_not_found")
    return json.loads(node.string)


def render_text_nodes(nodes: list[dict]) -> str:
    parts: list[str] = []
    for node in nodes:
        if "text" in node:
            text = node.get("text", "")
            if node.get("bold"):
                text = f"**{text}**"
            if node.get("italic"):
                text = f"*{text}*"
            if node.get("underline"):
                text = f"<u>{text}</u>"
            parts.append(text)
        elif node.get("children"):
            parts.append(render_text_nodes(node["children"]))
    return "".join(parts)


def render_rich_text(doc: dict) -> str:
    blocks: list[str] = []
    for node in doc.get("children", []):
        node_type = node.get("type")
        text = render_text_nodes(node.get("children", []))
        text = text.strip()

        if node_type == "p":
            blocks.append(text)
        elif node_type in {"h1", "h2", "h3", "h4", "h5", "h6"}:
            level = int(node_type[1])
            blocks.append(f"{'#' * level} {text}".rstrip())
        elif node_type in {"ul", "ol"}:
            for idx, child in enumerate(node.get("children", []), start=1):
                child_text = render_text_nodes(child.get("children", [])).strip()
                marker = "-" if node_type == "ul" else f"{idx}."
                blocks.append(f"{marker} {child_text}".rstrip())
        elif text:
            blocks.append(text)

    cleaned = [block for block in blocks if block is not None]
    return re.sub(r"\n{3,}", "\n\n", "\n\n".join(cleaned)).strip()


def extract_article(html: str) -> dict:
    next_data = extract_next_data(html)
    page_props = next_data["props"]["pageProps"]
    article = page_props.get("articleDetail") or {}
    if not article:
        raise RuntimeError("article_detail_not_found")
    content_doc = article.get("content", {}).get("json") or article.get("entryKey") or {}
    thumbnail_edges = article.get("thumbnailConnection", {}).get("edges", [])
    images = []
    for edge in thumbnail_edges:
        url = (((edge or {}).get("node") or {}).get("url") or "").strip()
        if url and url not in images:
            images.append(url)

    published_at = (article.get("publish_time") or "").strip()
    published_date = ""
    if published_at:
        published_date = datetime.fromisoformat(published_at.replace("Z", "+00:00")).date().isoformat()

    return {
        "title": article.get("title", ""),
        "published_at": published_date,
        "markdown": render_rich_text(content_doc),
        "images": images,
    }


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
        md_path = ANNOUNCEMENTS_DIR / record["language"] / EXCHANGE / record["date"] / f"{slugify(record['title'])}.md"
        md_path.parent.mkdir(parents=True, exist_ok=True)

        image_block = ""
        if article["images"]:
            image_block = "\n\n## 配图\n\n" + "\n\n".join(f"![image_{idx + 1}]({src})" for idx, src in enumerate(article["images"]))

        markdown = (
            f"# {article['title'] or record['title']}\n\n"
            f"- 交易所: Bybit\n"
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
    print(json.dumps({"exchange": EXCHANGE, "built": len(built_index), "index_path": str(OUTPUT_INDEX.relative_to(ROOT))}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
