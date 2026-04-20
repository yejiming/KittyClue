import importlib.util
from pathlib import Path
import unittest


MODULE_PATH = Path("/Users/kc/Desktop/个人资料/个人项目/爬取线索/build_crypto_exchange_site.py")
BITMART_MD = Path("/Users/kc/Desktop/个人资料/个人项目/爬取线索/announcements/中文/bitmart/2026-03-23/Deposit-Fiat-and-Activate-Your-Card-to-Earn-Up-to-35U.md")


spec = importlib.util.spec_from_file_location("build_crypto_exchange_site", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(module)


class BuildSiteTests(unittest.TestCase):
    def test_bitmart_activity_detail_is_extracted_as_body(self):
      markdown_text = BITMART_MD.read_text(encoding="utf-8")
      body = module.extract_body(markdown_text)
      self.assertIn("Deposit Fiat and Activate Your Card to Earn Up to 35 USDT", body)


if __name__ == "__main__":
    unittest.main()
