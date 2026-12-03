#!/usr/bin/env python3
"""terms_check.py の this_turn_texts を、作った transcript で確かめる。

通知・Stop 差し戻しは人の発言ではない。それでターンを区切ると、その前に書いた文が照合から漏れる。
"""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parent.parent / "hooks" / "terms_check.py"
spec = importlib.util.spec_from_file_location("terms_check", HOOK)
terms_check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(terms_check)


def row(t, content):
    return {"type": t, "message": {"content": content}}


class ThisTurnTexts(unittest.TestCase):
    def run_rows(self, rows):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "t.jsonl"
            p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
            return terms_check.this_turn_texts(str(p))

    def test_notification_does_not_reset_turn(self):
        for notice in ("Stop hook feedback:\nユーザーの語と違う言い方がある",
                       "<task-notification>\n<status>completed</status>\n</task-notification>",
                       "[SYSTEM NOTIFICATION - NOT USER INPUT] 裏の仕事が終わった"):
            rows = [row("user", "直して"), row("assistant", [{"type": "text", "text": "前の文"}]),
                    row("user", notice), row("assistant", [{"type": "text", "text": "後の文"}])]
            self.assertEqual(self.run_rows(rows), ["前の文", "後の文"], notice)

    def test_real_user_message_still_resets_turn(self):
        rows = [row("user", "直して"), row("assistant", [{"type": "text", "text": "前の文"}]),
                row("user", "別の話"), row("assistant", [{"type": "text", "text": "後の文"}])]
        self.assertEqual(self.run_rows(rows), ["後の文"])


if __name__ == "__main__":
    unittest.main()
