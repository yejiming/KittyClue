from __future__ import annotations

import importlib.util
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path


SCRIPT_PATH = Path(__file__).resolve().parents[1] / "scripts" / "htx_fetch_pages.py"
SPEC = importlib.util.spec_from_file_location("htx_fetch_pages", SCRIPT_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class HtxFetchPagesTests(unittest.TestCase):
    def test_parse_list_datetime_same_year(self) -> None:
        now = datetime(2026, 3, 27, 0, 0, tzinfo=timezone.utc)
        parsed = MODULE.parse_list_datetime("03/26 10:00", now=now)
        self.assertEqual(parsed.isoformat(), "2026-03-26T10:00:00+00:00")

    def test_parse_list_datetime_rolls_back_year(self) -> None:
        now = datetime(2026, 1, 2, 0, 0, tzinfo=timezone.utc)
        parsed = MODULE.parse_list_datetime("12/31 23:59", now=now)
        self.assertEqual(parsed.isoformat(), "2025-12-31T23:59:00+00:00")

    def test_parse_list_datetime_full_year_format(self) -> None:
        parsed = MODULE.parse_list_datetime("2025/12/31 08:32")
        self.assertEqual(parsed.isoformat(), "2025-12-31T08:32:00+00:00")

    def test_extract_recent_articles_from_list_html(self) -> None:
        html = """
        <div class="van-list list">
          <div class="list-item van-cell">
            <a class="list-field1" href="/support/85028837382396">Recent Event</a>
            <div class="list-field3">03/26 10:00</div>
          </div>
          <div class="list-item van-cell">
            <a class="list-field1" href="/support/45023474252080">Older Event</a>
            <div class="list-field3">03/10 08:31</div>
          </div>
        </div>
        """
        now = datetime(2026, 3, 27, 0, 0, tzinfo=timezone.utc)
        records = MODULE.extract_recent_articles_from_list_html(
            html,
            {"id": "360000064001", "name": "Other"},
            days=7,
            now=now,
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["article_id"], "85028837382396")
        self.assertEqual(records[0]["title"], "Recent Event")


if __name__ == "__main__":
    unittest.main()
