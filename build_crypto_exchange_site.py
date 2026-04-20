#!/usr/bin/env python3
from __future__ import annotations

import html
import json
import re
from pathlib import Path


SITE_ROOT = Path("/Users/kc/Desktop/个人资料/个人项目/KittyClue")
INDEX_PATH = SITE_ROOT / "index.json"
OUTPUT_DATA_PATH = SITE_ROOT / "site-data.js"


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def strip_markdown_links(text: str) -> str:
    text = re.sub(r"!\[([^\]]*)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[*_`>#-]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_inline(text: str) -> str:
    escaped = html.escape(text, quote=False)
    escaped = re.sub(
        r"!\[([^\]]*)\]\(([^)]+)\)",
        lambda m: f'<img src="{html.escape(m.group(2), quote=True)}" alt="{html.escape(m.group(1), quote=True)}" loading="lazy">',
        escaped,
    )
    escaped = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda m: f'<a href="{html.escape(m.group(2), quote=True)}" target="_blank" rel="noreferrer">{m.group(1)}</a>',
        escaped,
    )
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    return escaped


def render_table(rows: list[list[str]]) -> str:
    if not rows:
        return ""
    header = rows[0]
    body = rows[1:]
    head_html = "".join(f"<th>{parse_inline(cell)}</th>" for cell in header)
    body_html = []
    for row in body:
        body_html.append("<tr>" + "".join(f"<td>{parse_inline(cell)}</td>" for cell in row) + "</tr>")
    return (
        '<div class="table-wrap"><table>'
        f"<thead><tr>{head_html}</tr></thead>"
        f"<tbody>{''.join(body_html)}</tbody>"
        "</table></div>"
    )


def flush_paragraph(buffer: list[str], chunks: list[str]) -> None:
    if not buffer:
        return
    text = " ".join(part.strip() for part in buffer if part.strip())
    if text:
        chunks.append(f"<p>{parse_inline(text)}</p>")
    buffer.clear()


def flush_list(items: list[str], ordered: bool, chunks: list[str]) -> None:
    if not items:
        return
    tag = "ol" if ordered else "ul"
    inner = "".join(f"<li>{parse_inline(item)}</li>" for item in items)
    chunks.append(f"<{tag}>{inner}</{tag}>")
    items.clear()


def extract_body(markdown_text: str) -> str:
    lines = markdown_text.splitlines()
    preferred_headers = {"## 正文", "## 活动详情", "## Details", "## Activity Details"}
    skip_headers = {"## 列表摘要", "## 活动标签", "## 官方摘要", "## 观察日期"}
    body_started = False
    collected: list[str] = []
    for line in lines:
        stripped = line.rstrip()
        if stripped in preferred_headers:
            body_started = True
            continue
        if not body_started and stripped.startswith("## ") and stripped not in skip_headers:
            body_started = True
        if stripped.startswith("## 配图"):
            break
        if not body_started:
            continue
        collected.append(stripped)
    return "\n".join(collected).strip()


def markdown_to_html(markdown_text: str) -> str:
    body = extract_body(markdown_text)
    if not body:
        return "<p>No content available.</p>"

    chunks: list[str] = []
    paragraph: list[str] = []
    list_items: list[str] = []
    list_ordered = False
    table_rows: list[list[str]] = []

    def flush_structures() -> None:
        nonlocal table_rows
        flush_paragraph(paragraph, chunks)
        flush_list(list_items, list_ordered, chunks)
        if table_rows:
            chunks.append(render_table(table_rows))
            table_rows = []

    for raw_line in body.splitlines():
        stripped = raw_line.strip()

        if not stripped:
            flush_paragraph(paragraph, chunks)
            flush_list(list_items, list_ordered, chunks)
            if table_rows:
                chunks.append(render_table(table_rows))
                table_rows = []
            continue

        if stripped.startswith("|") and stripped.endswith("|"):
            flush_paragraph(paragraph, chunks)
            flush_list(list_items, list_ordered, chunks)
            cells = [cell.strip() for cell in stripped.strip("|").split("|")]
            if all(re.fullmatch(r"[:\-\s]+", cell) for cell in cells):
                continue
            table_rows.append(cells)
            continue

        if table_rows:
            chunks.append(render_table(table_rows))
            table_rows = []

        heading_match = re.fullmatch(r"(#{2,6})\s+(.*)", stripped)
        if heading_match:
            flush_paragraph(paragraph, chunks)
            flush_list(list_items, list_ordered, chunks)
            level = min(len(heading_match.group(1)), 4)
            chunks.append(f"<h{level}>{parse_inline(heading_match.group(2))}</h{level}>")
            continue

        ordered_match = re.fullmatch(r"\d+\.\s+(.*)", stripped)
        unordered_match = re.fullmatch(r"[*+-]\s+(.*)", stripped)
        if ordered_match or unordered_match:
            flush_paragraph(paragraph, chunks)
            ordered = bool(ordered_match)
            item_text = (ordered_match or unordered_match).group(1)
            if list_items and list_ordered != ordered:
                flush_list(list_items, list_ordered, chunks)
            list_ordered = ordered
            list_items.append(item_text)
            continue

        if list_items:
            flush_list(list_items, list_ordered, chunks)

        if re.fullmatch(r"!\[[^\]]*\]\([^)]+\)", stripped):
            flush_paragraph(paragraph, chunks)
            chunks.append(f'<p class="content-image">{parse_inline(stripped)}</p>')
            continue

        paragraph.append(stripped)

    flush_structures()
    return "\n".join(chunks)


def build_excerpt(markdown_text: str) -> str:
    body = extract_body(markdown_text)
    for line in body.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#") or stripped.startswith("!") or stripped.startswith("|"):
            continue
        if stripped.startswith("*这是一般性公告"):
            continue
        if "This is a general announcement" in stripped:
            continue
        if "Products and services referred to here may not be available in your region" in stripped:
            continue
        if "marketing communication" in stripped:
            continue
        if stripped.startswith("**亲爱的用户"):
            continue
        cleaned = strip_markdown_links(stripped).strip(":")
        if cleaned:
            return cleaned[:180]
    return "No summary available."


def build_record(item: dict) -> dict:
    markdown_path = SITE_ROOT / item["announcement_path"]
    markdown_text = markdown_path.read_text(encoding="utf-8")
    return {
        "id": item["article_id"],
        "exchange": item["exchange"],
        "title": item["title"],
        "language": item["language"],
        "language_code": item["language_code"],
        "date": item["date"],
        "detail_url": item["detail_url"],
        "html_path": item["html_path"],
        "announcement_path": item["announcement_path"],
        "images": item.get("images", []),
        "generated_at": item.get("generated_at", ""),
        "excerpt": build_excerpt(markdown_text),
        "body_html": markdown_to_html(markdown_text),
        "slug": slugify(f"{item['exchange']}-{item['article_id']}-{item['title']}"),
    }


def main() -> None:
    items = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    records = [build_record(item) for item in items]
    payload = {
        "generated_on": "2026-04-19",
        "source_root": str(SITE_ROOT),
        "record_count": len(records),
        "records": records,
    }
    OUTPUT_DATA_PATH.write_text(
        "window.CRYPTO_EXCHANGE_DATA = " + json.dumps(payload, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUTPUT_DATA_PATH} with {len(records)} records")


if __name__ == "__main__":
    main()
