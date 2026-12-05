# DevMerit

開発者の貢献度を可視化する

## 現在の状態

アプリケーション本体のコードはまだ収録されていません。現時点で
入っているのは、Claude Code 用の設定一式（`.claude/`）と、フックの
回帰試験 `test_stop_reentry.py` です。

## 構成

```
README.md             このファイル
test_stop_reentry.py  フックの Stop 再入防止の回帰試験
.claude/
  hooks/              フック
  skills/             スキル
  settings.json       フックの登録などの設定
```

## 試験

`test_stop_reentry.py` は、`.claude/hooks/lang-check.sh` と
`.claude/skills/feedback-session/scripts/gate.sh` について、
`stop_hook_active` の判定を JSON として解釈し、書式の差（コロンの
前後の空白など）で再入防止が外れないことを確かめる unittest です。

```sh
python3 test_stop_reentry.py
```
