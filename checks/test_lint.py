"""lint.py 的单元测试：python3 -m unittest discover -s checks"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lint import check_post, validate_library, weighted_len  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


class Length(unittest.TestCase):
    def test_cjk_counts_double_url_counts_23(self):
        self.assertEqual(weighted_len("abc"), 3)
        self.assertEqual(weighted_len("你好"), 4)
        self.assertEqual(weighted_len("看 https://github.com/a/b"), 2 + 1 + 23)

    def test_real_samples_fit(self):
        # 样本库里完整收录的短帖都在 280 以内
        for line in (ROOT / "library" / "samples.jsonl").read_text().splitlines():
            s = json.loads(line)
            if s["id"] in ("s002", "s003", "s008", "s010"):
                self.assertLessEqual(weighted_len(s["text"]), 280, s["id"])


class Post(unittest.TestCase):
    def test_good_reply_post_passes(self):
        self.assertEqual(check_post("每周 1000 美元，只需在 X 上回复即可，你会接受这份工作吗？", "reply"), [])

    def test_reply_goal_needs_question(self):
        p = check_post("我的蓝V过两天就要到期了\n\n真烦", "reply")
        self.assertTrue(any("互动" in x for x in p), p)

    def test_ai_tells_flagged(self):
        p = check_post("Here's the thing: AI is a game-changer.", None)
        self.assertTrue(any("AI 腔" in x for x in p), p)
        p = check_post("综上所述，AI 赋能开发者", None)
        self.assertTrue(any("AI 腔" in x for x in p), p)

    def test_too_long_flagged(self):
        p = check_post("长" * 141, None)
        self.assertTrue(any("超长" in x for x in p), p)

    def test_long_first_line_flagged(self):
        p = check_post("这" * 31 + "\n短", None)
        self.assertTrue(any("首行" in x for x in p), p)

    def test_hashtag_spam_flagged(self):
        p = check_post("新工具上线 #AI #indie", None)
        self.assertTrue(any("话题标签" in x for x in p), p)


class Library(unittest.TestCase):
    def test_library_valid(self):
        self.assertEqual(validate_library(ROOT / "library" / "samples.jsonl"), [])


if __name__ == "__main__":
    unittest.main()
