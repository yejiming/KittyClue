#!/usr/bin/env python3
from __future__ import annotations

from bitmart_build_announcements import build_markdown


def main() -> int:
    record = {
        "title": "Capital Surge",
        "language": "英语",
        "date": "2026-03-25",
        "start_date": "2026-03-25",
        "end_date": "2026-04-08",
        "list_status": "Upcoming",
        "detail_url": "https://www.bitmart.com/en-US/activity/CapitalSurge",
        "html_path": "pages/英语/bitmart/2026-03-25/Capital-Surge.html",
        "list_desc": "Deposit · Save · Rank Share 50,000 USDT Rewards",
        "list_tags": ["Earn"],
        "meta_description": "SEO summary only",
        "observed_dates": ["2026-03-27"],
        "detail_sections": [
            {
                "title": "Event 1: Unlock Rewards with Your First Deposit",
                "body": "Rules: During the campaign period, new users whose first deposit reaches 50 USDT or more will be eligible.",
            }
        ],
        "event_images": [],
    }

    markdown = build_markdown(record)
    assert "## 活动详情" in markdown, markdown
    assert "Event 1: Unlock Rewards with Your First Deposit" in markdown, markdown
    assert "first deposit reaches 50 USDT" in markdown, markdown
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
