#!/usr/bin/env python3
"""Stop 再入防止の回帰試験。

stop_hook_active の判定が生文字列一致だと、JSON の書式差（コロンの前後の空白など）で
再入防止が外れ、フックが自分で止めた直後にまた止めてしまう。
JSON としてパースして判定すれば書式に依らないことを確かめる。
"""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LANG_CHECK = ROOT / ".claude" / "hooks" / "lang-check.sh"
GATE = ROOT / ".claude" / "skills" / "feedback-session" / "scripts" / "gate.sh"


def write_transcript(path, assistant_text):
    rows = [
        {"type": "user", "message": {"content": "お願い"}},
        {"type": "assistant", "message": {"content": [{"type": "text", "text": assistant_text}]}},
    ]
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")


def spaced_payload(transcript_path, active):
    # json.dumps の既定書式ではなく、コロンの前後に空白を入れた書式で送る
    v = "true" if active else "false"
    return '{ "transcript_path" : "%s", "stop_hook_active" : %s }' % (transcript_path, v)


class LangCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.t = Path(self.tmp.name) / "t.jsonl"
        write_transcript(self.t, "안녕하세요")  # ハングル入り: 通常は exit 2 で止まる素材

    def tearDown(self):
        self.tmp.cleanup()

    def run_hook(self, payload):
        env = dict(os.environ, LANG_RULE_STATE=str(Path(self.tmp.name) / "state"))
        r = subprocess.run(["bash", str(LANG_CHECK)], input=payload, capture_output=True, text=True, env=env)
        return r.returncode

    def test_spaced_true_passes(self):
        self.assertEqual(self.run_hook(spaced_payload(self.t, True)), 0)

    def test_newline_true_passes(self):
        payload = json.dumps({"transcript_path": str(self.t), "stop_hook_active": True}, indent=2)
        self.assertEqual(self.run_hook(payload), 0)

    def test_compact_true_passes(self):
        payload = '{"transcript_path":"%s","stop_hook_active":true}' % self.t
        self.assertEqual(self.run_hook(payload), 0)

    def test_false_still_blocks(self):
        self.assertEqual(self.run_hook(spaced_payload(self.t, False)), 2)


class Gate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / ".claude").mkdir()
        (self.dir / ".claude" / "feedback-session").write_text("トピック\n", encoding="utf-8")
        self.t = self.dir / "t.jsonl"
        write_transcript(self.t, "了解しました")  # 記号で始まらない行: 通常は exit 2 で止まる素材

    def tearDown(self):
        self.tmp.cleanup()

    def run_hook(self, payload):
        r = subprocess.run(["bash", str(GATE)], input=payload, capture_output=True, text=True, cwd=self.dir)
        return r.returncode

    def test_spaced_true_passes(self):
        self.assertEqual(self.run_hook(spaced_payload(self.t, True)), 0)

    def test_newline_true_passes(self):
        payload = json.dumps({"transcript_path": str(self.t), "stop_hook_active": True}, indent=2)
        self.assertEqual(self.run_hook(payload), 0)

    def test_compact_true_passes(self):
        payload = '{"transcript_path":"%s","stop_hook_active":true}' % self.t
        self.assertEqual(self.run_hook(payload), 0)

    def test_false_still_blocks(self):
        self.assertEqual(self.run_hook(spaced_payload(self.t, False)), 2)


if __name__ == "__main__":
    unittest.main()
