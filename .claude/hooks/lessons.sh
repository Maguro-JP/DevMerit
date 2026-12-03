#!/usr/bin/env bash
# 失敗の記録から「場面」と「次から」の行だけを差し込む。
# 全文を読ませると重いので、索引と次の一手だけにする。新しい 12 件だけにし、残りは件数で示す。
f=".claude/skills/lessons/LESSONS.md"
[ -f "$f" ] || exit 0
echo "失敗の記録（場面 → 次から。新しい 12 件）:"
awk -v max=12 '/^## [0-9][0-9][0-9][0-9]-[0-9][0-9]/{lesson=1; s=""; has=0; next} /^## /{lesson=0; s=""; has=0; next} lesson && /^場面:/{if(!has){k++; has=1} if(k<=max){s=$0; sub(/^場面: */,"",s)}} lesson && /^次から:/{if(has && k<=max){n=$0; sub(/^次から: */,"",n); print "- " s " → " n}} END{if(k>max) print "- ほか " k-max " 件は LESSONS.md にある"}' "$f"
