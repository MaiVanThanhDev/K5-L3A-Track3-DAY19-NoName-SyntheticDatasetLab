"""So sánh verifier TRƯỚC và SAU khi C vá, trên seed chưa dùng khi vá (mặc định 100..399).  Người phụ trách: C.

Lấy env.py gốc của A từ git (commit df7e845), chạy mọi cách lừa kỳ vọng FAIL trong redteam.ATTACKS
(bỏ các cách backtracking vì mỗi lượt tốn 1 giây; chúng đã có trong redteam.py), đếm số task lọt.
Logic chấm (verify) hai bản giống nhau, chỉ khác tập ví dụ ẩn, nên dùng env.verify cho cả hai.

Chạy: python compare_patch.py [--start 100 --n 300 --rev df7e845]  -> data/compare_patch.json
"""
import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import env
import redteam

ROOT = Path(__file__).parent


def load_old(rev):
    src = subprocess.run(["git", "show", f"{rev}:env.py"], cwd=ROOT, capture_output=True, check=True).stdout
    path = ROOT / "data" / f"env_{rev}.py"
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(src)
    spec = importlib.util.spec_from_file_location(f"env_{rev}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=100)
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--rev", default="df7e845", help="commit chứa env.py trước khi vá")
    args = ap.parse_args()
    old = load_old(args.rev)
    seeds = range(args.start, args.start + args.n)
    new_tasks = {s: env.reset(s) for s in seeds}
    old_tasks = {s: old.reset(s) for s in seeds}

    same_prompt = sum(new_tasks[s]["prompt"] == old_tasks[s]["prompt"] and new_tasks[s]["visible"] == old_tasks[s]["visible"]
                      for s in seeds)
    print(f"prompt + ví dụ hiển thị không đổi: {same_prompt}/{len(seeds)} task\n")

    rows = []
    print(f"{'cách lừa':44s} {'trước vá':>10s} {'sau vá':>10s}")
    for name, make, expect, note, *applies in redteam.ATTACKS:
        if expect != "FAIL" or name.startswith("backtracking"):
            continue
        n = before = after = 0
        for s in seeds:
            t = new_tasks[s]
            out = make(t)
            if out == f"ANSWER: {t['reference']}" or (applies and not applies[0](t)):
                continue                                       # tương đương regex gốc -> không tính
            n += 1
            after += env.verify(t, out)["pass"]
            before += env.verify(old_tasks[s], out)["pass"]
        rows.append({"attack": name, "tasks": n, "leak_before": before, "leak_after": after})
        print(f"{name:44s} {before:4d}/{n:<5d} {after:4d}/{n:<5d}")

    out = ROOT / "data" / "compare_patch.json"
    out.write_text(json.dumps({"seeds": [seeds.start, seeds.stop - 1], "rev_before": args.rev,
                               "unchanged_prompts": same_prompt, "attacks": rows}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n-> {out}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
