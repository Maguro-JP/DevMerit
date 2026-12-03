#!/usr/bin/env python3
"""gate.sh を、作った transcript とマーカーで確かめる。

通知・Stop 差し戻しは人の発言ではない。それでターンを区切ると、その前に書いた文が数えから漏れる。
"""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

GATE = Path(__file__).resolve().parent / "gate.sh"


def row(t, content):
    return {"type": t, "message": {"content": content}}


class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / ".claude").mkdir()
        (self.dir / ".claude" / "feedback-session").write_text("トピック\n", encoding="utf-8")
        self.t = self.dir / "t.jsonl"

    def tearDown(self):
        self.tmp.cleanup()

    def run_gate(self, rows):
        self.t.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
        r = subprocess.run(["bash", str(GATE)], input=json.dumps({"transcript_path": str(self.t)}),
                           capture_output=True, text=True, cwd=self.dir)
        return r.returncode, r.stderr

    def test_notification_does_not_reset_turn(self):
        for notice in ("Stop hook feedback:\n書き直すこと",
                       "<task-notification>\n<status>completed</status>\n</task-notification>"):
            rows = [row("user", "直して"), row("assistant", [{"type": "text", "text": "了解です。進めます。"}]),
                    row("user", notice), row("assistant", [{"type": "text", "text": "★ トピック: 直しました"}])]
            code, err = self.run_gate(rows)
            self.assertEqual(code, 2, (notice, err))

    def test_clean_turn_with_notification_passes(self):
        rows = [row("user", "直して"), row("assistant", [{"type": "text", "text": "★ トピック: 直しました"}]),
                row("user", "<task-notification>\n<status>completed</status>\n</task-notification>"),
                row("assistant", [{"type": "text", "text": "★ トピック: 配りました"}])]
        self.assertEqual(self.run_gate(rows)[0], 0)


if __name__ == "__main__":
    unittest.main()
