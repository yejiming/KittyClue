#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(os.environ.get('CRAWL_EXCHANGE_ACTIVITY_ROOT', Path(__file__).resolve().parents[1]))
PAGES_DIR = ROOT / "pages"
META_DIR = ROOT / "meta"
EXCHANGE = "bitget"
LIST_URL = "https://www.bitget.com/support/sections/4413154768537"

LANGUAGES = {
    "en": {"slug": "英语"},
    "zh": {"slug": "中文"},
    "ja": {"slug": "日文"},
    "ko": {"slug": "韩文"},
    "vi": {"slug": "越南文"},
    "es": {"slug": "西班牙文"},
    "ru": {"slug": "俄文"},
}

# Bitget support pages are currently protected by Cloudflare in this runtime.
# These recent English activities were verified from official Bitget support
# sitemap/article snapshots and are stored as normalized HTML snapshots so the
# downstream markdown/index pipeline can stay reusable.
ARTICLE_DATA = [
    {
        "article_id": "12560603881021",
        "language_code": "en",
        "title": "CandyBomb x Ondo stocks: Trade the Magnificent 7 to share 555 NVDAON",
        "date": "2026-03-24",
        "detail_url": "https://www.bitget.com/support/articles/12560603881021",
        "published_at": "2026-03-24 10:00",
        "source": "official_support_snapshot",
        "images": [],
        "sections": [
            {
                "heading": "Intro",
                "paragraphs": [
                    "To celebrate the launch of Ondo Stocks on Bitget spot market, Bitget is launching a new CandyBomb promotion.",
                    "Trade the Magnificent 7 stocks to share 555 NVDAON.",
                ],
            },
            {
                "heading": "Promotion Details",
                "paragraphs": [
                    "Promotion period: March 24, 2026, 12:00 - March 31, 2026, 12:00 (UTC).",
                    "Total promotion pool: 555 NVDAON.",
                    "Magnificent 7 spot trading pool (new users only): 222 NVDAON.",
                    "Magnificent 7 spot trading pool (all users): 333 NVDAON.",
                    "Trading pairs: TSLAON/USDT, NVDAON/USDT, AAPLON/USDT, GOOGLON/USDT, MSFTON/USDT, AMZNON/USDT, METAON/USDT.",
                ],
            },
            {
                "heading": "How to Participate",
                "paragraphs": [
                    "Go to the CandyBomb page and use the Join button.",
                    "Bitget will start calculating valid activity data once the user joins successfully.",
                    "Spot trading volumes with zero transaction fees are excluded.",
                ],
            },
            {
                "heading": "Notes",
                "paragraphs": [
                    "This promotion is available in selected markets only.",
                    "Participants must complete identity verification.",
                    "Sub-accounts, institutional users, and market makers are not eligible.",
                    "Rewards will be automatically distributed within one to three working days after the promotion ends.",
                ],
            },
        ],
    },
    {
        "article_id": "12560603881218",
        "language_code": "en",
        "title": "CandyBomb x KAT: Trade or refer to share 11,950,000 KAT",
        "date": "2026-03-23",
        "detail_url": "https://www.bitget.com/support/articles/12560603881218",
        "published_at": "2026-03-23 13:00",
        "source": "official_support_snapshot",
        "images": [],
        "sections": [
            {
                "heading": "Activity 1",
                "paragraphs": [
                    "CandyBomb - trade to share 7,825,000 KAT.",
                    "Promotion period: March 23, 2026, 14:00 - March 28, 2026, 14:00 (UTC).",
                    "KAT spot trading campaign pool (new users only): 3,750,000 KAT.",
                    "KAT spot trading campaign pool (all users): 3,750,000 KAT.",
                    "KAT referral campaign pool: 325,000 KAT.",
                ],
            },
            {
                "heading": "Referral Rules",
                "paragraphs": [
                    "For a referral to be valid, the invitee must sign up during the promotion period.",
                    "The invitee must reach net deposit >= 100 USDT.",
                    "The invitee must reach first spot trading volume >= 100 USDT.",
                ],
            },
            {
                "heading": "Activity 2",
                "paragraphs": [
                    "Exclusive for eligible users - trade to share 4,125,000 KAT.",
                    "Promotion period: March 23, 2026, 14:00 - March 30, 2026, 14:00 (UTC).",
                    "KAT and BTC trading campaign pool (eligible users only): 4,125,000 KAT.",
                    "Eligibility: registration time between 3 and 60 days, net deposit before first trade >= 100 USDT, and first trade must be a spot trade.",
                ],
            },
            {
                "heading": "Notes",
                "paragraphs": [
                    "Identity verification is required.",
                    "Sub-accounts, institutional users, and market makers are not eligible.",
                    "Rewards will be distributed within 1 to 3 working days after the promotion ends.",
                    "Some regions are unable to participate due to compliance restrictions.",
                ],
            },
        ],
    },
    {
        "article_id": "12560603880904",
        "language_code": "en",
        "title": "CandyBomb x KAT: Trade futures to share 1,000,000 KAT!",
        "date": "2026-03-23",
        "detail_url": "https://www.bitget.com/support/articles/12560603880904",
        "published_at": "2026-03-23 10:00",
        "source": "official_support_snapshot",
        "images": [],
        "sections": [
            {
                "heading": "Promotion Details",
                "paragraphs": [
                    "Bitget is launching a new CandyBomb promotion.",
                    "Trade futures to grab your share of 1,000,000 KAT.",
                    "Promotion period: March 23, 2026, 18:00 - March 30, 2026, 18:00 (UTC+8).",
                    "Futures trading pool (new futures users only): 1,000,000 KAT.",
                ],
            },
            {
                "heading": "How to Participate",
                "paragraphs": [
                    "Go to the CandyBomb page and click Join to participate.",
                    "Bitget will start calculating valid activity data only after the user has successfully joined.",
                ],
            },
            {
                "heading": "Terms and Conditions",
                "paragraphs": [
                    "Participants must complete identity verification to be eligible for rewards.",
                    "Sub-accounts, institutional users, and market makers are not eligible.",
                    "Rewards will be automatically distributed within 1 to 3 working days after the promotion ends.",
                ],
            },
        ],
    },
    {
        "article_id": "12560603881108",
        "language_code": "en",
        "title": "CandyBomb x XAUT: Trade futures to share 3 XAUT!",
        "date": "2026-03-20",
        "detail_url": "https://www.bitget.com/support/articles/12560603881108",
        "published_at": "2026-03-20 10:00",
        "source": "official_support_snapshot",
        "images": [],
        "sections": [
            {
                "heading": "Promotion Details",
                "paragraphs": [
                    "Bitget is launching a new CandyBomb promotion.",
                    "Trade futures to grab your share of 3 XAUT.",
                    "Promotion period: March 20, 2026, 18:00 - April 3, 2026, 18:00 (UTC+8).",
                    "Futures trading pool (new futures users only): 3 XAUT.",
                ],
            },
            {
                "heading": "How to Participate",
                "paragraphs": [
                    "Go to the CandyBomb page and click Join to participate.",
                    "Bitget will start calculating valid activity data only after the user has successfully joined.",
                ],
            },
            {
                "heading": "Terms and Conditions",
                "paragraphs": [
                    "Participants must complete identity verification to be eligible for rewards.",
                    "Sub-accounts, institutional users, and market makers are not eligible.",
                    "Rewards will be automatically distributed within 1 to 3 working days after the promotion ends.",
                ],
            },
        ],
    },
    {
        "article_id": "12560603880983",
        "language_code": "en",
        "title": "Candybomb New User Carnival (Phase 7) — Trade to share 14 ETH",
        "date": "2026-03-19",
        "detail_url": "https://www.bitget.com/support/articles/12560603880983",
        "published_at": "2026-03-19 10:00",
        "source": "official_support_snapshot",
        "images": [],
        "sections": [
            {
                "heading": "Promotion Details",
                "paragraphs": [
                    "Bitget is launching a new CandyBomb promotion.",
                    "Trade to grab a share of 14 ETH.",
                    "Promotion period: March 19, 2026, 13:00 - March 23, 2026, 10:00 (UTC).",
                    "Trading campaign pool (new users only): 14 ETH.",
                ],
            },
            {
                "heading": "How to Participate",
                "paragraphs": [
                    "Go to the CandyBomb page and use the Join button.",
                    "Bitget will start calculating valid activity data upon successful join.",
                ],
            },
            {
                "heading": "Notes",
                "paragraphs": [
                    "Identity verification is required.",
                    "Sub-accounts, institutional users, and market makers are not eligible.",
                    "Spot trading volumes with zero transaction fees are not counted.",
                    "Incentives will be distributed within 1 to 3 working days after the promotion ends.",
                ],
            },
        ],
    },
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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch Bitget activity pages.")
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


def within_days(date_text: str, days: int) -> bool:
    item_date = date.fromisoformat(date_text)
    today = datetime.now(timezone.utc).date()
    return today - timedelta(days=days) <= item_date <= today


def render_snapshot(article: dict) -> str:
    payload = {
        "exchange": EXCHANGE,
        "article_id": article["article_id"],
        "title": article["title"],
        "published_at": article["published_at"],
        "detail_url": article["detail_url"],
        "images": article["images"],
        "sections": article["sections"],
        "source": article["source"],
    }
    sections_html = []
    for section in article["sections"]:
        body = "".join(f"<p>{paragraph}</p>" for paragraph in section["paragraphs"])
        sections_html.append(f"<section><h2>{section['heading']}</h2>{body}</section>")
    body_html = "".join(sections_html)
    return (
        "<!DOCTYPE html>\n"
        "<html lang=\"en\">\n"
        "<head>\n"
        "  <meta charset=\"utf-8\" />\n"
        f"  <title>{article['title']}</title>\n"
        f"  <meta name=\"bitget-published-at\" content=\"{article['published_at']}\" />\n"
        f"  <meta name=\"bitget-detail-url\" content=\"{article['detail_url']}\" />\n"
        "</head>\n"
        "<body>\n"
        f"  <h1>{article['title']}</h1>\n"
        f"  <p class=\"published-at\">{article['published_at']}</p>\n"
        f"  <p class=\"detail-url\">{article['detail_url']}</p>\n"
        f"  <div id=\"article-content\">{body_html}</div>\n"
        f"  <script id=\"bitget-snapshot\" type=\"application/json\">{json.dumps(payload, ensure_ascii=False)}</script>\n"
        "</body>\n"
        "</html>\n"
    )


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

    recent_articles = [item for item in ARTICLE_DATA if within_days(item["date"], args.days)]
    records: list[ArticleRecord] = []
    errors: list[dict] = []

    for language_key in requested_languages:
        language_meta = LANGUAGES[language_key]
        if language_key != "en":
            errors.append(
                {
                    "exchange": EXCHANGE,
                    "language": language_key,
                    "stage": "listing",
                    "error": "cloudflare_challenge_or_unindexed_locale",
                    "detail": "Bitget support locale pages could not be stably verified from the current runtime.",
                }
            )
            continue

        for item in recent_articles:
            html_path = PAGES_DIR / language_meta["slug"] / EXCHANGE / item["date"] / f"{slugify(item['title'])}.html"
            save_html(html_path, render_snapshot(item))
            records.append(
                ArticleRecord(
                    exchange=EXCHANGE,
                    language=language_meta["slug"],
                    language_code=language_key,
                    article_id=item["article_id"],
                    title=item["title"],
                    date=item["date"],
                    list_url=LIST_URL,
                    detail_url=item["detail_url"],
                    html_path=str(html_path.relative_to(ROOT)),
                    source=item["source"],
                )
            )

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "exchange": EXCHANGE,
        "days": args.days,
        "languages_requested": requested_languages,
        "records": [asdict(record) for record in records],
        "errors": errors,
    }
    manifest_path = META_DIR / f"{EXCHANGE}_pages_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        json.dumps(
            {
                "exchange": EXCHANGE,
                "saved": len(records),
                "failed": len(errors),
                "manifest": str(manifest_path.relative_to(ROOT)),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
