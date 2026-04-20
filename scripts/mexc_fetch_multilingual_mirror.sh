#!/bin/bash
set -euo pipefail

ROOT="${CRAWL_EXCHANGE_ACTIVITY_ROOT:-/Users/kc/Desktop/个人资料/个人项目/爬取线索}"
META_PATH="$ROOT/meta/mexc_pages_manifest.json"
OUT_DIR="$ROOT/meta/mexc_mirror"

mkdir -p "$OUT_DIR"

python3 - "$META_PATH" <<'PY' | while IFS=$'\t' read -r article_id date detail_url; do
import json
import sys
from pathlib import Path

meta = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
for item in meta.get("records", []):
    if item.get("language_code") == "en":
        print(f"{item['article_id']}\t{item['date']}\t{item['detail_url']}")
PY
  for lang in en zh ja ko vi es ru; do
    case "$lang" in
      en) base="www.mexc.com" ;;
      zh) base="www.mexc.com/zh-CN" ;;
      ja) base="www.mexc.com/ja-JP" ;;
      ko) base="www.mexc.com/ko-KR" ;;
      vi) base="www.mexc.com/vi-VN" ;;
      es) base="www.mexc.com/es-ES" ;;
      ru) base="www.mexc.com/ru-RU" ;;
      *) echo "unsupported language: $lang" >&2; exit 1 ;;
    esac

    lang_dir="$OUT_DIR/$lang/$date"
    mkdir -p "$lang_dir"
    out_path="$lang_dir/$article_id.txt"
    url="https://r.jina.ai/http://$base/announcements/article/$article_id"

    if ! curl --globoff -L -sS "$url" > "$out_path"; then
      printf '{"error":"curl_failed","url":"%s"}\n' "$url" > "$out_path"
    fi
  done
done
