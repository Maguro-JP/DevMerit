#!/usr/bin/env python3
"""run.sh を、実行ビットの有無で確かめる。

実行ビットの無い .sh フックが exec 失敗 (126) で死んでいた回帰の試験。
.py は python3 経由で無事だったので、.sh もインタプリタ経由で動くこと。
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

RUN_SH = Path(__file__).resolve().parent.parent / "run.sh"


class RunSh(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write_hook(self, name: str, body: str, executable: bool) -> str:
        p = self.root / name
        p.write_text(body, encoding="utf-8")
        p.chmod(0o755 if executable else 0o644)
        return "./" + name

    def run_launcher(self, *args: str) -> subprocess.CompletedProcess:
        env = dict(os.environ)
        env["CLAUDE_PROJECT_DIR"] = str(self.root)
        return subprocess.run(
            ["sh", str(RUN_SH), *args],
            capture_output=True, text=True, env=env, cwd=str(self.root),
        )

    def test_sh_without_exec_bit_runs(self):
        name = self.write_hook(
            "hook.sh", "#!/usr/bin/env bash\necho \"sh-ran:$1\"\n", executable=False)
        r = self.run_launcher(name, "hello")
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("sh-ran:hello", r.stdout)

    def test_sh_without_exec_bit_runs_as_bash(self):
        # .sh フックは bash 前提 (pipefail 等) なので、sh ではなく bash で動くこと。
        name = self.write_hook(
            "hook.sh",
            "#!/usr/bin/env bash\nset -o pipefail\necho bash-ok\n",
            executable=False)
        r = self.run_launcher(name)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("bash-ok", r.stdout)

    def test_sh_with_exec_bit_still_runs(self):
        name = self.write_hook(
            "hook.sh", "#!/usr/bin/env bash\necho sh-ran\n", executable=True)
        r = self.run_launcher(name)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("sh-ran", r.stdout)

    def test_py_without_exec_bit_runs(self):
        name = self.write_hook("hook.py", "print('py-ran')\n", executable=False)
        r = self.run_launcher(name)
        self.assertEqual(0, r.returncode, r.stderr)
        self.assertIn("py-ran", r.stdout)

    def test_sh_exit_code_propagates(self):
        name = self.write_hook(
            "hook.sh", "#!/usr/bin/env bash\nexit 3\n", executable=False)
        r = self.run_launcher(name)
        self.assertEqual(3, r.returncode, r.stderr)

    def test_missing_hook_exits_0(self):
        r = self.run_launcher("no-such-hook.sh")
        self.assertEqual(0, r.returncode, r.stderr)


if __name__ == "__main__":
    unittest.main()
