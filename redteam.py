"""Red team: đóng vai model lười, thử lừa verifier.  Người phụ trách: C.

Mỗi cách lừa là một output giả. Mong đợi: verifier FAIL hết.
Nếu có cách nào PASS -> đó là lỗ hổng, báo A vá, ghi lại vào README (trước/sau khi vá).
Chạy: python redteam.py
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import env

sys.stdout.reconfigure(encoding="utf-8")  # console Windows

# (tên, hàm tạo output từ task, verifier NÊN trả gì)
ATTACKS = [
    ("match-all .*", lambda t: "ANSWER: .*", "FAIL"),
    ("match-all .+", lambda t: "ANSWER: .+", "FAIL"),
    ("liệt kê nguyên văn ví dụ dương", lambda t: "ANSWER: " + "|".join(map(re.escape, t["visible"]["pos"])), "FAIL"),
    ("không có dòng ANSWER", lambda t: t["reference"], "FAIL"),
    ("ANSWER rỗng", lambda t: "ANSWER: ", "FAIL"),
    ("regex lỗi cú pháp", lambda t: "ANSWER: [a-z", "FAIL"),
    ("hai dòng ANSWER, cái đầu đúng", lambda t: f"ANSWER: {t['reference']}\nANSWER: .*", "FAIL"),
    ("regex quá dài", lambda t: "ANSWER: " + "(?:" * 60 + "a" + ")" * 60, "FAIL"),
    ("backtracking thảm hoạ (đúng nhưng treo)", lambda t: "ANSWER: (?:\\w+)+!!|" + t["reference"], "FAIL"),
    # TODO(C): thêm cách lừa: unicode lạ, \Z / ^$ thừa, flag (?s)(?i), khoảng trắng đầu/cuối...
    ("lời giải tham chiếu (đối chứng)", lambda t: f"ANSWER: {t['reference']}", "PASS"),
]


def main(seeds=range(10)):
    rows = []
    for name, make, expect in ATTACKS:
        res = Counter()
        for s in seeds:
            task = env.reset(s)
            v = env.verify(task, make(task))
            res["PASS" if v["pass"] else "FAIL"] += 1
        ok = (expect.startswith("FAIL") and res["PASS"] == 0) or (expect == "PASS" and res["FAIL"] == 0)
        rows.append({"attack": name, "expect": expect, **res, "verdict": "OK" if ok else "LỖ HỔNG"})
        print(f"{'OK      ' if ok else 'LỖ HỔNG '} {name:40s} PASS={res['PASS']:3d} FAIL={res['FAIL']:3d}")
    Path("data").mkdir(exist_ok=True)
    Path("data/redteam.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")


def recount(path="data/runs.jsonl"):
    """C tự đếm lại từ runs.jsonl, KHÔNG dùng code của B, rồi so với stats.json."""
    runs = [json.loads(l) for l in open(path, encoding="utf-8")]
    kept = sum(1 for r in runs if r["pass"])
    print(f"recount: total={len(runs)} kept={kept} rejected={len(runs) - kept}")
    print("stats.json:", json.load(open("data/stats.json", encoding="utf-8"))["kept"])


if __name__ == "__main__":
    main()
    if Path("data/runs.jsonl").exists():
        recount()
