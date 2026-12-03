"""lessons.sh の回帰試験。

欠陥: `場面:` の無い節で前の節の場面が残り、無関係な組が差し込まれた。
      また、教訓以外の節の見出しまで件数に混ざっていた。
"""
import subprocess
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[3] / "hooks" / "lessons.sh"

HEADER = "失敗の記録（場面 → 次から。新しい 12 件）:"


def lesson(num, with_scene=True):
    lines = [f"## 2026-01-{num:02d} 教訓{num}"]
    if with_scene:
        lines.append(f"場面: 場面{num}")
    lines += ["起きたこと: x", "判定の誤り: x", f"次から: 対策{num}", ""]
    return lines


def run_hook(body):
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        target = root / ".claude" / "skills" / "lessons"
        target.mkdir(parents=True)
        (target / "LESSONS.md").write_text(body, encoding="utf-8")
        proc = subprocess.run(
            ["bash", str(HOOK)], cwd=root, capture_output=True, text=True
        )
        assert proc.returncode == 0, proc.stderr
        return proc.stdout


class TestLessonsHook(unittest.TestCase):
    def test_scene_does_not_leak_into_next_section(self):
        body = "\n".join(
            ["# 失敗の記録", ""]
            + lesson(1)
            + [
                "## 2026-01-02 場面の無い節",
                "起きたこと: x",
                "判定の誤り: x",
                "次から: 対策X",
                "",
            ]
            + lesson(2)
        )
        out = run_hook(body)
        self.assertNotIn("対策X", out)
        self.assertNotIn("場面1 → 対策X", out)
        self.assertIn("- 場面1 → 対策1", out)
        self.assertIn("- 場面2 → 対策2", out)

    def test_non_lesson_sections_do_not_count(self):
        lines = ["# 失敗の記録", "", "## 使い方", "教訓ではない節。", ""]
        for num in range(1, 15):
            if num == 2:
                lines += [
                    "## 2026-01-02 場面の無い節",
                    "起きたこと: x",
                    "判定の誤り: x",
                    "次から: 対策X",
                    "",
                ]
            lines += lesson(num)
        lines += ["## メモ", "教訓ではない末尾の節。", ""]
        out = run_hook("\n".join(lines)).splitlines()
        self.assertEqual(out[0], HEADER)
        pairs = [ln for ln in out if ln.startswith("- ") and " → " in ln]
        self.assertEqual(
            pairs, [f"- 場面{n} → 対策{n}" for n in range(1, 13)]
        )
        self.assertEqual(out[-1], "- ほか 2 件は LESSONS.md にある")

    def test_non_lesson_section_with_example_pair_is_ignored(self):
        body = "\n".join(
            ["# 失敗の記録", ""]
            + [
                "## 使い方",
                "書き方の例:",
                "場面: 例の場面",
                "次から: 例の対策",
                "",
            ]
            + lesson(1)
            + lesson(2)
        )
        out = run_hook(body)
        self.assertNotIn("例の場面", out)
        self.assertNotIn("例の対策", out)
        self.assertIn("- 場面1 → 対策1", out)
        self.assertIn("- 場面2 → 対策2", out)
        self.assertNotIn("ほか", out)

    def test_non_lesson_example_pair_does_not_shift_count(self):
        lines = [
            "# 失敗の記録",
            "",
            "## 使い方",
            "場面: 例の場面",
            "次から: 例の対策",
            "",
        ]
        for num in range(1, 15):
            lines += lesson(num)
        out = run_hook("\n".join(lines)).splitlines()
        pairs = [ln for ln in out if ln.startswith("- ") and " → " in ln]
        self.assertEqual(
            pairs, [f"- 場面{n} → 対策{n}" for n in range(1, 13)]
        )
        self.assertEqual(out[-1], "- ほか 2 件は LESSONS.md にある")

    def test_no_overflow_line_when_within_max(self):
        body = "\n".join(
            ["# 失敗の記録", "", "## 使い方", "教訓ではない節。", ""]
            + lesson(1)
            + lesson(2)
        )
        out = run_hook(body)
        self.assertIn("- 場面1 → 対策1", out)
        self.assertIn("- 場面2 → 対策2", out)
        self.assertNotIn("ほか", out)


if __name__ == "__main__":
    unittest.main()
