#!/usr/bin/env python3
from __future__ import annotations

import html
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(os.environ.get("CRAWL_EXCHANGE_ACTIVITY_ROOT", Path(__file__).resolve().parents[1]))
PAGES_DIR = ROOT / "pages"
META_DIR = ROOT / "meta"
ANNOUNCEMENTS_DIR = ROOT / "announcements"
INDEX_PATH = ROOT / "index.json"
EXCHANGE = "mexc"
LIST_URL = "https://www.mexc.com/announcements/latest-events/ongoing"
SOURCE_NOTE = "Extracted from web-accessible mirrors because direct runtime access to MEXC was blocked."


def slugify(value: str) -> str:
    value = re.sub(r'[\\/:*?"<>|]+', " ", value)
    value = re.sub(r"\s+", " ", value).strip()
    value = value.replace("&", " and ")
    value = re.sub(r"[^0-9A-Za-z\u4e00-\u9fff -]+", "", value)
    value = re.sub(r"\s+", "-", value).strip("-")
    return value[:120] or "untitled"


ARTICLES = [
    {
        "article_id": "f1-japan-grand-prix-prediction-event-17827791534377",
        "title": "F1 Japan Grand Prix Prediction Event: Predict & Share 3,000 USDT Prize Pool!",
        "date": "2026-03-20",
        "detail_url": "https://www.mexc.com/announcements/article/f1-japan-grand-prix-prediction-event-17827791534377",
        "image": "https://mexc-rainbown-activityimages.s3.ap-northeast-1.amazonaws.com/banner/F20260320193133166xG8g6SyZlWJeo1.png",
        "body": """Get ready for the thrill of Formula 1. Users can earn points through event tasks and use them to vote for the driver they think will win the Japan Grand Prix.

## Event Period

Mar 20, 2026, 10:00 (UTC) – Mar 28, 2026, 02:00 (UTC)

## How to Participate

1. Complete designated tasks to earn points.
2. Use points to cast votes for the predicted winning driver.
3. Correct predictions share the 3,000 USDT prize pool based on valid votes.

## Reward Logic

Individual Reward = (Your Correct Votes / 1,500) x Total Prize Pool

## Key Rules

- Registration on the event page is required.
- Primary KYC must be completed before the event ends.
- Eligible deposit methods include on-chain, fiat, card, P2P, and third-party payments.
- Internal transfers do not count.
- Futures trades with zero fees are excluded from valid trading volume.
- Rewards are subject to MEXC risk review before distribution.
""",
    },
    {
        "article_id": "edge-fever-17827791534472",
        "title": "EDGE Fever: Compete for $200,000 in Limited-Time Rewards",
        "date": "2026-03-25",
        "detail_url": "https://www.mexc.com/announcements/article/edge-fever-17827791534472",
        "image": "https://mexc-rainbown-activityimages.s3.ap-northeast-1.amazonaws.com/banner/F202601121712214500JDOOFHINLjqmC.png",
        "body": """The EDGE Fever campaign lets users complete simple tasks, earn lucky draw chances, and compete for a share of 200,000 USDT in rewards.

## Event Period

Mar 25, 2026, 10:00 (UTC) – Apr 8, 2026, 10:00 (UTC)

## How to Participate

1. Register for the event.
2. Complete listed tasks to earn lucky draw chances.
3. Pull the treasure lever to win EDGE, BTC, USDT, and other rewards.

## New User Incentive

Users who make a net deposit of at least 100 USDT or 100 USDC and hold it for at least 24 hours can receive a 200 USD position airdrop plus more lucky draw chances. Rewards are capped at 1,000 eligible users on a first-come, first-served basis.

## Notes

- Offer applies to new users and selected users.
- Net deposits are total deposits minus withdrawals.
- Transfers between MEXC accounts are excluded.
""",
    },
    {
        "article_id": "fiat-flexible-savings-now-live-17827791534459",
        "title": "Fiat Flexible Savings Now Live: Stake PRL to Earn PRL with up to 300% APR!",
        "date": "2026-03-25",
        "detail_url": "https://www.mexc.com/announcements/article/fiat-flexible-savings-now-live-17827791534459",
        "image": "https://mexc-rainbown-activityimages.s3.ap-northeast-1.amazonaws.com/banner/F202601121712214500JDOOFHINLjqmC.png",
        "body": """MEXC launched a PRL staking event with tiered APR, plus a linked P2P limited-time offer.

## Event Period

Mar 24, 2026, 11:00 (UTC) – Apr 23, 2026, 11:00 (UTC)

## Staking Highlights

- 100 to 200 USDT range: 30 days, up to 300% APR
- 200 to 1,000 USDT range: 30 days, 10% APR
- 1,000 to 10,000 USDT range: 30 days, 5% APR

## Additional Offer

Users can buy USDT via P2P with limited-time discounts and claim up to 10 USDT in extra rewards.

## Key Rules

- KYC must be completed before the event ends.
- Staked assets remain frozen during the staking period.
- If the pool is fully subscribed, the event may end early.
- The source page for this article was only available through the listing mirror in this runtime; the direct article page returned a cache miss.
""",
    },
    {
        "article_id": "edge-launchpad-17827791534442",
        "title": "EDGE Launchpad: Share 100,000 EDGE",
        "date": "2026-03-24",
        "detail_url": "https://www.mexc.com/announcements/article/edge-launchpad-17827791534442",
        "image": "https://mexc-rainbown-activityimages.s3.ap-northeast-1.amazonaws.com/banner/F20260324182322918kKzreyhW5zrk32.png",
        "body": """MEXC opened a Launchpad event for EDGE with multiple subscription pools and referral rewards.

## Event Period

Mar 24, 2026, 10:00 (UTC) – Mar 31, 2026, TBD

## Pool Structure

## 1. USDT Pool for New Users

- 40,000 EDGE total supply
- Subscription price: 0.35 USDT after 50% discount
- Min 100 USDT, max 5,000 USDT

## 2. USDT Pool for All Users

- 40,000 EDGE total supply
- Subscription price: about 0.45 USDT after 30% discount
- Min 100 USDT, max 5,000 USDT

## 3. USD1 Pool for All Users

- 20,000 EDGE total supply
- Subscription price: about 0.45 USD1 after 30% discount
- Min 100 USD1, max 5,000 USD1

## Additional Incentives

- Referral rewards share a 1,000 USDT prize pool.
- Users can boost subscription limits through Futures trading volume tasks.
""",
    },
    {
        "article_id": "tap-party-17827791534436",
        "title": "TAP Party: 280,000 TAP Up for Grabs!",
        "date": "2026-03-24",
        "detail_url": "https://www.mexc.com/announcements/article/tap-party-17827791534436",
        "image": "https://mexc-rainbown-activityimages.s3.ap-northeast-1.amazonaws.com/banner/F20260324160553651D8pvuCWyV8IuuT.png",
        "body": """The TAP Party campaign offers 280,000 TAP in rewards across deposit and spot trading tasks.

## Event Period

Mar 24, 2026, 10:00 (UTC) – Apr 7, 2026, 10:00 (UTC)

## Event 1: Deposit to Share 80,000 TAP

New users who make a qualifying net deposit and maintain at least 100 USD equivalent in Spot holdings can receive 80 TAP. Rewards are limited to 1,000 users.

## Event 2: Trade to Share 200,000 TAP

- New users who trade at least 100 USDT in TAP/USDT Spot and hold at least 100 USDT in Spot assets can receive 200 TAP.
- All users who reach at least 1,000 USDT in TAP/USDT Spot volume can share 100,000 TAP proportionally.

## Rules

- Registration is required.
- Sub-accounts are not eligible.
- Rewards are first-come, first-served and distributed within 14 calendar days after the event ends.
""",
    },
    {
        "article_id": "power-parade-s4-event-extended-to-apr-3-with-more-tokens-added-17827791534421",
        "title": "Power Parade S4 Event Extended to Apr 3 with More Tokens Added",
        "date": "2026-03-23",
        "detail_url": "https://www.mexc.com/announcements/article/power-parade-s4-event-extended-to-apr-3-with-more-tokens-added-17827791534421",
        "image": "https://mexc-rainbown-activityimages.s3.ap-northeast-1.amazonaws.com/banner/F202603231841464608dLTLWdNQ9PArw.png",
        "body": """MEXC extended the Power Parade S4 campaign to Apr 3 and added LRC, HOOK, RDNT, SXP, FORTH, NTRN, and IDEX as eligible tokens.

## Updated Reward Structure

## Event 1

Trade Spot or Futures pairs and reach at least 20,000 USDT total volume to share 5,000 USDT.

## Event 2

Reach at least 300,000 USDT total volume to unlock and share another 15,000 USDT.

## Event 3

Reach at least 10,000,000 USDT total volume to unlock and share an extra 30,000 USDT.

## Notes

- Prize pools are distributed proportionally by user trading volume.
- Each user can receive up to 1% of each unlocked pool.
""",
    },
    {
        "article_id": "bsc-meme-pulse-17827791534417",
        "title": "BSC Meme Pulse: 200,000 USDT in Rewards Up for Grabs!",
        "date": "2026-03-23",
        "detail_url": "https://www.mexc.com/announcements/article/bsc-meme-pulse-17827791534417",
        "image": "",
        "body": """The BSC Meme Pulse campaign targets several meme tokens and offers 200,000 USDT in deposit, spot, and futures rewards.

## Event Period

Mar 23, 2026, 12:00 (UTC) – Apr 6, 2026, 10:00 (UTC)

## Eligible Tokens

SIREN, BANANAS31, TUT, TST, BROCCOLI, MUBARAK, GIGGLE, 4, 龙虾

## Event Structure

### Deposit

Make a qualifying net deposit to receive 10 USDT in Futures bonuses. Rewards are limited to 2,000 users.

### Spot

- New users who reach 100 USDT in Spot volume can receive 10 USDT.
- Users with at least 3,000 USDT in Spot volume can share 20,000 USDT proportionally.

### Futures

- New Futures users can receive 10 USDT after 1,000 USDT volume.
- Users with at least 100,000 USDT Futures volume can share 100,000 USDT proportionally.
""",
    },
    {
        "article_id": "super-x-game-season-134-17827791534412",
        "title": "Super X-Game Season 134 : Trade with 21x-500x Leverage for 100,000 USDT Weekly and up to 30,000 USDT in Exclusive Rewards",
        "date": "2026-03-23",
        "detail_url": "https://www.mexc.com/announcements/article/super-x-game-season-134-17827791534412",
        "image": "https://mexc-rainbown-activityimages.s3.ap-northeast-1.amazonaws.com/banner/F202601121712214500JDOOFHINLjqmC.png",
        "body": """Super X-Game Season 134 is MEXC's weekly high-leverage futures competition with milestone rewards and a dynamic ranking pool.

## Event Period

Mar 22, 2026, 16:00 (UTC) – Mar 29, 2026, 16:59 (UTC)

## Reward Tasks

- First Experience Task: 30,000 USDT volume at 21x or higher leverage to receive 5 USDT.
- Random Bonus Task: 4,500,000 USDT volume to receive a random 5 to 20 USDT bonus.
- Total Trading Task: 12,000,000 USDT volume to receive 20 USDT.

## Ranking Pool

Users with at least 10,000 USDT volume can enter the ranking pool. The total weekly pool scales up to 100,000 USDT depending on participant count.

## Important Rules

- Only trades with leverage at or above 21x and trading fees above zero count.
- Rewards for ranking are distributed within 3 days after the event ends.
- Suspicious wash trading or abusive activity can void rewards.
""",
    },
]


def load_existing_index() -> list[dict]:
    if INDEX_PATH.exists():
        return json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    return []


def merge_index(existing: list[dict], new_items: list[dict]) -> list[dict]:
    keyed = {(item["exchange"], item["language"], item["article_id"]): item for item in existing if item.get("exchange") != EXCHANGE}
    for item in new_items:
        keyed[(item["exchange"], item["language"], item["article_id"])] = item
    return sorted(keyed.values(), key=lambda item: (item["language"], item["date"], item["title"]))


def write_raw_page(path: Path, title: str, body: str, detail_url: str, image: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    image_html = f'<p><img src="{html.escape(image)}" alt="poster" /></p>' if image else ""
    rendered = (
        "<html><head><meta charset='utf-8'><title>"
        + html.escape(title)
        + "</title></head><body>"
        + f"<h1>{html.escape(title)}</h1>"
        + f"<p><strong>Original URL:</strong> <a href='{html.escape(detail_url)}'>{html.escape(detail_url)}</a></p>"
        + f"<p><strong>Note:</strong> {html.escape(SOURCE_NOTE)}</p>"
        + image_html
        + f"<pre>{html.escape(body)}</pre>"
        + "</body></html>"
    )
    path.write_text(rendered, encoding="utf-8")


def main() -> int:
    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    META_DIR.mkdir(parents=True, exist_ok=True)
    ANNOUNCEMENTS_DIR.mkdir(parents=True, exist_ok=True)

    built_index: list[dict] = []
    manifest_records: list[dict] = []

    for article in ARTICLES:
        slug = slugify(article["title"])
        html_path = PAGES_DIR / "英语" / EXCHANGE / article["date"] / f"{slug}.html"
        md_path = ANNOUNCEMENTS_DIR / "英语" / EXCHANGE / article["date"] / f"{slug}.md"

        write_raw_page(html_path, article["title"], article["body"], article["detail_url"], article["image"])

        image_block = f"\n## 配图\n\n![poster]({article['image']})\n" if article["image"] else ""
        markdown = (
            f"# {article['title']}\n\n"
            f"- 交易所: MEXC\n"
            f"- 语言: 英语\n"
            f"- 日期: {article['date']}\n"
            f"- 原文链接: {article['detail_url']}\n"
            f"- 列表链接: {LIST_URL}\n"
            f"- HTML文件: {html_path.relative_to(ROOT)}\n"
            f"- 采集说明: {SOURCE_NOTE}\n\n"
            f"## 正文\n\n"
            f"{article['body'].strip()}\n"
            f"{image_block}"
        )
        md_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.write_text(markdown, encoding="utf-8")

        manifest_records.append(
            {
                "exchange": EXCHANGE,
                "language": "英语",
                "language_code": "en",
                "article_id": article["article_id"],
                "title": article["title"],
                "date": article["date"],
                "list_url": LIST_URL,
                "detail_url": article["detail_url"],
                "html_path": str(html_path.relative_to(ROOT)),
                "status": "saved",
                "source": "web_mirror",
                "note": SOURCE_NOTE,
            }
        )
        built_index.append(
            {
                "exchange": EXCHANGE,
                "article_id": article["article_id"],
                "title": article["title"],
                "language": "英语",
                "language_code": "en",
                "date": article["date"],
                "html_path": str(html_path.relative_to(ROOT)),
                "announcement_path": str(md_path.relative_to(ROOT)),
                "detail_url": article["detail_url"],
                "images": [article["image"]] if article["image"] else [],
                "generated_at": datetime.now(timezone.utc).isoformat(),
            }
        )

    manifest = {
        "exchange": EXCHANGE,
        "category": "latest-events/ongoing",
        "days_window": {"start": "2026-03-20", "end": "2026-03-26"},
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "saved_count": len(manifest_records),
        "failed_count": 0,
        "records": manifest_records,
        "notes": [
            SOURCE_NOTE,
            "The PRL article body came from the listing mirror because the direct article page returned a cache miss in this runtime.",
        ],
    }
    manifest_path = META_DIR / "mexc_pages_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    merged = merge_index(load_existing_index(), built_index)
    INDEX_PATH.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({"exchange": EXCHANGE, "saved": len(manifest_records), "manifest": str(manifest_path.relative_to(ROOT))}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
