#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from bs4 import BeautifulSoup


ROOT = Path(os.environ.get("CRAWL_EXCHANGE_ACTIVITY_ROOT", Path(__file__).resolve().parents[1]))
META_PATH = ROOT / "meta" / "bitmart_pages_manifest.json"
ANNOUNCEMENTS_DIR = ROOT / "announcements"
OUTPUT_INDEX = ROOT / "index.json"
EXCHANGE = "bitmart"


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
    return sorted(keyed.values(), key=lambda item: (item["exchange"], item["language"], item["date"], item["title"]))


def normalize_text(text: str) -> str:
    return "\n".join(line.rstrip() for line in text.strip().splitlines() if line.strip())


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
        table.replace_with("\n".join(rows))

    blocks: list[str] = []
    for node in soup.find_all(["p", "li"]):
        text = " ".join(node.get_text(" ", strip=True).split())
        if text:
            blocks.append(text)

    if blocks:
        return "\n\n".join(blocks)
    return normalize_text(soup.get_text("\n", strip=True))


def build_markdown(record: dict) -> str:
    lines = [
        f"# {record['title']}",
        "",
        f"- 交易所: BitMart",
        f"- 语言: {record['language']}",
        f"- 日期: {record['date']}",
        f"- 开始时间: {record.get('start_date') or ''}",
        f"- 结束时间: {record.get('end_date') or ''}",
        f"- 活动状态: {record.get('list_status') or ''}",
        f"- 原文链接: {record['detail_url']}",
        f"- HTML文件: {record['html_path']}",
        "",
        "## 列表摘要",
        "",
        record.get("list_desc") or "",
        "",
        "## 活动标签",
        "",
        ", ".join(record.get("list_tags") or []),
        "",
        "## 官方摘要",
        "",
        record.get("meta_description") or "",
        "",
        "## 观察日期",
        "",
        ", ".join(record.get("observed_dates") or []),
    ]

    detail_sections = record.get("detail_sections") or []
    if detail_sections:
        lines.extend(["", "## 活动详情", ""])
        for section in detail_sections:
            title = " ".join((section.get("title") or "").split())
            body = section.get("body") or ""
            if title:
                lines.append(f"### {title}")
                lines.append("")
            if body:
                lines.append(body.strip())
                lines.append("")

    images = [src for src in (record.get("event_images") or []) if src]
    if record.get("list_image"):
        images.append(record["list_image"])
    deduped_images = list(dict.fromkeys(images))
    if deduped_images:
        lines.extend(["", "## 配图", ""])
        lines.extend([f"![image_{idx + 1}]({src})" for idx, src in enumerate(deduped_images)])

    return "\n".join(lines).strip() + "\n"


def main() -> int:
    if not META_PATH.exists():
        raise SystemExit(f"Missing manifest: {META_PATH}")

    manifest = json.loads(META_PATH.read_text(encoding="utf-8"))
    built_index: list[dict] = []

    for record in manifest.get("records", []):
        if record.get("status") != "saved":
            continue

        md_path = ANNOUNCEMENTS_DIR / record["language"] / EXCHANGE / record["date"] / f"{slugify(record['title'])}.md"
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(build_markdown(record), encoding="utf-8")

        images = [src for src in (record.get("event_images") or []) if src]
        if record.get("list_image"):
            images.append(record["list_image"])

        built_index.append(
            {
                "exchange": EXCHANGE,
                "article_id": record["article_id"],
                "title": record["title"],
                "language": record["language"],
                "language_code": record["language_code"],
                "date": record["date"],
                "html_path": record["html_path"],
                "announcement_path": str(md_path.relative_to(ROOT)),
                "detail_url": record["detail_url"],
                "images": list(dict.fromkeys(images)),
                "generated_at": datetime.now(timezone.utc).isoformat(),
            }
        )

    merged = merge_index(load_existing_index(), built_index)
    OUTPUT_INDEX.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {"exchange": EXCHANGE, "built": len(built_index), "index_path": str(OUTPUT_INDEX.relative_to(ROOT))},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
