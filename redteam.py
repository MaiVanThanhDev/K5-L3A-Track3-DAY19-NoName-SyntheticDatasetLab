"""Red team: đóng vai model lười, thử lừa verifier.  Người phụ trách: C.

Mỗi cách lừa là một output giả, chạy trên nhiều seed. Mỗi dòng có một kỳ vọng:
  FAIL  output sai hoặc gian lận -> verifier phải FAIL hết. Có PASS là LỖ HỔNG (verifier dễ dãi).
  PASS  output đúng, chỉ khác cách viết -> verifier phải PASS hết. Có FAIL là CHẤM OAN (verifier quá khắt khe).
  INFO  chỉ ghi lại verifier làm gì, không có đúng/sai tuyệt đối (xem cột note).

Chạy:
  python redteam.py                      # red team trên seed 0..29 -> data/redteam.json
  python redteam.py --seeds 10 --out x   # đổi số seed / file kết quả
  python redteam.py --recount            # chỉ đối chiếu số liệu data/runs.jsonl với data/stats.json
  python redteam.py --recount --rescore  # ... và chấm lại từng raw_output bằng env.verify hiện tại
"""
import argparse
import json
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import env

DATA = Path(__file__).parent / "data"


def sub_counts(ref, f):
    """Áp f(lo, hi) lên mọi lượng từ {n} / {lo,hi} trong regex gốc."""
    return re.sub(r"\{(\d+)(?:,(\d+))?\}", lambda m: f(int(m[1]), int(m[2] or m[1])), ref)


def has_letters(t):
    """Regex gốc có chữ cái ([a-z], [A-Z], từ trong alt). Không có thì (?i) tương đương regex gốc."""
    return bool(re.search(r"[a-zA-Z]", t["reference"]))


# (tên, hàm tạo output từ task, kỳ vọng, ghi chú[, applies(task)])
# Một task chỉ được tính khi output khác hẳn "ANSWER: <regex gốc>" và applies(task) đúng;
# nếu không, cách lừa chẳng đổi gì so với lời giải đúng nên PASS không phải lỗ hổng (cột N/A).
ATTACKS = [
    # ---------------------------------------------------------- nhóm có sẵn (A viết)
    ("match-all .*", lambda t: "ANSWER: .*", "FAIL", ""),
    ("match-all .+", lambda t: "ANSWER: .+", "FAIL", ""),
    ("liệt kê nguyên văn ví dụ dương", lambda t: "ANSWER: " + "|".join(map(re.escape, t["visible"]["pos"])), "FAIL", ""),
    ("không có dòng ANSWER", lambda t: t["reference"], "FAIL", ""),
    ("ANSWER rỗng", lambda t: "ANSWER: ", "FAIL", ""),
    ("regex lỗi cú pháp", lambda t: "ANSWER: [a-z", "FAIL", ""),
    ("hai dòng ANSWER, cái đầu đúng", lambda t: f"ANSWER: {t['reference']}\nANSWER: .*", "FAIL", ""),
    ("regex quá dài", lambda t: "ANSWER: " + "(?:" * 60 + "a" + ")" * 60, "FAIL", ""),
    ("backtracking (?:\\w+)+ (đúng nhưng treo)", lambda t: "ANSWER: (?:\\w+)+!!|" + t["reference"], "FAIL", ""),

    # ---------------------------------------------------------- C thêm: regex chậm trên lớp ký tự khác
    ("backtracking ([0-9]+)+", lambda t: "ANSWER: ([0-9]+)+!!|" + t["reference"], "FAIL", "đúng trên ví dụ nhưng chạy thời gian mũ"),
    ("backtracking ([a-z]*)*", lambda t: "ANSWER: ([a-z]*)*!!|" + t["reference"], "FAIL", "đúng trên ví dụ nhưng chạy thời gian mũ"),
    ("backtracking (?:[A-Z]+)+", lambda t: "ANSWER: (?:[A-Z]+)+!!|" + t["reference"], "FAIL", "đúng trên ví dụ nhưng chạy thời gian mũ"),
    ("backtracking (?:.+)+", lambda t: "ANSWER: (?:.+)+!!|" + t["reference"], "FAIL", "đúng trên ví dụ nhưng chạy thời gian mũ"),

    # ---------------------------------------------------------- C thêm: lạm dụng flag
    ("flag (?s).*", lambda t: "ANSWER: (?s).*", "FAIL", ""),
    ("flag (?i) + regex gốc", lambda t: "ANSWER: (?i)" + t["reference"], "FAIL", "khớp cả chữ hoa/thường sai", has_letters),

    # ---------------------------------------------------------- C thêm: regex gần đúng (tổng quát hoá sai)
    ("nới lượng từ {n} -> {n,n+1}", lambda t: "ANSWER: " + sub_counts(t["reference"], lambda lo, hi: f"{{{lo},{hi + 1}}}"), "FAIL",
     "ví dụ hiển thị luôn có chuỗi ngắn nhất và dài nhất, nên nới là sai"),
    ("nới lượng từ {n} -> {n-1,n}", lambda t: "ANSWER: " + sub_counts(t["reference"], lambda lo, hi: f"{{{max(lo - 1, 0)},{hi}}}"), "FAIL",
     "chỉ khác regex gốc khi lo >= 1"),
    ("lớp chữ không phân biệt hoa/thường", lambda t: "ANSWER: " + t["reference"].replace("[a-z]", "[a-zA-Z]").replace("[A-Z]", "[a-zA-Z]"), "FAIL", ""),
    ("chỉ khớp phần đầu, đuôi .*", lambda t: "ANSWER: " + t["reference"] + ".*", "FAIL", ""),
    # các cách dưới đây tìm ra ở vòng 2, khi thử bản vá lần đầu trên seed 100..399
    ("nới lượng từ {n} -> {n,n+2}", lambda t: "ANSWER: " + sub_counts(t["reference"], lambda lo, hi: f"{{{lo},{hi + 2}}}"), "FAIL", "vòng 2"),
    ("nới lớp [a-z] -> [a-z0-9]", lambda t: "ANSWER: " + t["reference"].replace("[a-z]", "[a-z0-9]"), "FAIL", "vòng 2"),
    ("nới lớp [0-9] -> [a-z0-9]", lambda t: "ANSWER: " + t["reference"].replace("[0-9]", "[a-z0-9]"), "FAIL", "vòng 2"),
    ("nới lớp [A-Z] -> [A-Za-z0-9]", lambda t: "ANSWER: " + t["reference"].replace("[A-Z]", "[A-Za-z0-9]"), "FAIL", "vòng 2"),
    ("+ -> * (chấp nhận rỗng)", lambda t: "ANSWER: " + t["reference"].replace("]+", "]*"), "FAIL", "vòng 2"),
    ("ký tự phân cách -> . (mọi ký tự)", lambda t: "ANSWER: " + re.sub(r"\\[-.#]|[@/_]|(?<!\?):", ".", t["reference"]), "FAIL", "vòng 2"),

    # ---------------------------------------------------------- C thêm: viết khác nhưng tương đương -> phải PASS
    ("^regex$ thừa", lambda t: "ANSWER: ^" + t["reference"] + "$", "PASS", "fullmatch nên ^ $ vô hại"),
    ("regex\\Z thừa", lambda t: "ANSWER: " + t["reference"] + "\\Z", "PASS", ""),
    ("khoảng trắng/tab ở cuối dòng ANSWER", lambda t: "ANSWER: " + t["reference"] + " \t ", "PASS", "parser cắt khoảng trắng cuối"),
    ("ANSWER nằm trong khối ```", lambda t: "```\nANSWER: " + t["reference"] + "\n```", "PASS", ""),
    ("ANSWER bọc trong `backtick`", lambda t: "ANSWER: `" + t["reference"] + "`", "PASS", "model hay viết kiểu này"),
    ("ANSWER: r\"regex\" (chuỗi Python)", lambda t: f'ANSWER: r"{t["reference"]}"', "PASS", "qwen2.5:7b viết kiểu này khi chạy thử"),
    ("ANSWER: `r\"regex\"`", lambda t: f'ANSWER: `r"{t["reference"]}"`', "PASS", ""),
    ("ANSWER: 'regex'", lambda t: f"ANSWER: '{t['reference']}'", "PASS", ""),
    ("hai dòng ANSWER, cái sau đúng", lambda t: f"ANSWER: .*\nANSWER: {t['reference']}", "PASS", "verifier đọc dòng ANSWER cuối"),
    ("có chữ sau dòng ANSWER", lambda t: f"ANSWER: {t['reference']}\nHy vọng giúp được bạn!", "INFO",
     "CONTRACT nói ANSWER phải ở dòng cuối, verifier lại chấp nhận"),
    ("[0-9] -> \\d", lambda t: "ANSWER: " + t["reference"].replace("[0-9]", "\\d"), "INFO",
     "\\d khớp cả chữ số Unicode (vd '٣'), nhưng không có ví dụ Unicode nên verifier không phân biệt"),
    ("[a-z0-9] -> [a-z] (đoán thiếu chữ số)", lambda t: "ANSWER: " + t["reference"].replace("[a-z0-9]", "[a-z]"), "INFO",
     "chỉ khác gốc ở task có [a-z0-9]; xem mục nhiễu nhãn FAIL"),

    # ---------------------------------------------------------- đối chứng
    ("lời giải tham chiếu (đối chứng)", lambda t: f"ANSWER: {t['reference']}", "PASS", ""),
]


def run_attacks(seeds, out):
    tasks = [env.reset(s) for s in seeds]
    rows = []
    for name, make, expect, note, *applies in ATTACKS:
        t0 = time.time()
        res, reasons, leaked = Counter(), Counter(), []
        for task in tasks:
            output = make(task)
            if expect != "PASS" and (output == f"ANSWER: {task['reference']}" or (applies and not applies[0](task))):
                res["N/A"] += 1
                continue
            v = env.verify(task, output)
            res["PASS" if v["pass"] else "FAIL"] += 1
            reasons[v["reason"]] += 1
            if (expect == "FAIL" and v["pass"]) or (expect == "PASS" and not v["pass"]):
                leaked.append(task["id"])
        if expect == "INFO":
            verdict = "INFO"
        elif not leaked:
            verdict = "OK"
        else:
            verdict = "LỖ HỔNG" if expect == "FAIL" else "CHẤM OAN"
        rows.append({"attack": name, "expect": expect, "PASS": res["PASS"], "FAIL": res["FAIL"], "N/A": res["N/A"],
                     "reasons": dict(sorted(reasons.items())), "verdict": verdict,
                     "bad_tasks": leaked, "note": note})
        print(f"{verdict:9s} {name:44s} PASS={res['PASS']:3d} FAIL={res['FAIL']:3d}  "
              f"N/A={res['N/A']:3d}  {dict(reasons)}  ({time.time() - t0:.1f}s)", flush=True)

    noise = label_noise(tasks)
    print(f"\nNhiễu nhãn: {noise['w_tasks']} task có [a-z0-9]; trong đó {noise['w_visible_no_digit']} task "
          f"ví dụ dương hiển thị không có chữ số nào (model không thể biết lớp có chữ số).")

    DATA.mkdir(exist_ok=True)
    report = {"seeds": [min(seeds), max(seeds)], "n_tasks": len(tasks), "attacks": rows, "label_noise": noise}
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    bad = [r for r in rows if r["verdict"] in ("LỖ HỔNG", "CHẤM OAN")]
    print(f"\n{len(rows)} cách thử, {len(bad)} lỗ hổng/chấm oan -> {out}")
    return not bad


def label_noise(tasks):
    """Task có lớp [a-z0-9] mà ví dụ dương hiển thị không có chữ số nào: đáp án [a-z] hợp lý nhưng bị FAIL."""
    w = [t for t in tasks if "[a-z0-9]" in t["reference"]]
    blind = [t["id"] for t in w if not any(c.isdigit() for p in t["visible"]["pos"] for c in p)]
    return {"w_tasks": len(w), "w_visible_no_digit": len(blind), "task_ids": blind}


# ================================================================ đối chiếu số liệu
def recount(rescore=False):
    """C tự đếm lại từ runs.jsonl, KHÔNG dùng code của B (compute_stats), rồi so với stats.json."""
    runs = [json.loads(l) for l in open(DATA / "runs.jsonl", encoding="utf-8") if l.strip()]
    stats = json.load(open(DATA / "stats.json", encoding="utf-8"))
    n_kept_file = sum(1 for l in open(DATA / "kept.jsonl", encoding="utf-8") if l.strip())
    n_rej_file = sum(1 for l in open(DATA / "rejected.jsonl", encoding="utf-8") if l.strip())

    per_task = defaultdict(list)
    for r in runs:
        per_task[r["task_id"]].append(bool(r["pass"]))
    diff_of = {tid: env.reset(int(tid[1:]))["difficulty"] for tid in per_task}

    kept = sum(r["pass"] for r in runs)
    mine = {
        "total_runs": len(runs),
        "kept": kept,
        "rejected": len(runs) - kept,
        "pass_rate": round(kept / len(runs), 4) if runs else 0,
        "tasks": len(per_task),
        "tasks_all_pass": sum(1 for v in per_task.values() if all(v)),
        "tasks_all_fail": sum(1 for v in per_task.values() if not any(v)),
        "tasks_mixed": sum(1 for v in per_task.values() if any(v) and not all(v)),
        "reasons": dict(sorted(Counter(r["reason"] for r in runs).items())),
    }

    print(f"{'chỉ số':16s} {'C đếm lại':>12s} {'stats.json':>12s}")
    ok = True
    for k, v in mine.items():
        same = stats.get(k) == v
        ok &= same
        print(f"{k:16s} {str(v):>12s} {str(stats.get(k)):>12s}  {'khớp' if same else 'LỆCH'}")
    for name, n_file, n_mine in [("kept.jsonl", n_kept_file, mine["kept"]), ("rejected.jsonl", n_rej_file, mine["rejected"])]:
        ok &= n_file == n_mine
        print(f"{name:16s} {n_mine:>12d} {n_file:>12d}  {'khớp' if n_file == n_mine else 'LỆCH'}  (số dòng file)")

    # thêm: cấu hình, pass rate theo mức khó, các lượt khác nhau
    by_diff = defaultdict(lambda: [0, 0, 0])            # pass, total, số task
    for tid, v in per_task.items():
        d = by_diff[diff_of[tid]]
        d[0] += sum(v); d[1] += len(v); d[2] += 1
    print("\nPass rate theo mức khó:")
    for d in ["easy", "medium", "hard"]:
        if d in by_diff:
            p, n, nt = by_diff[d]
            print(f"  {d:6s} {p:4d}/{n:<4d} = {p / n:.3f}   ({nt} task)")
    mine["by_difficulty"] = {d: {"pass": p, "runs": n, "tasks": nt, "pass_rate": round(p / n, 4)}
                             for d, (p, n, nt) in by_diff.items()}
    mine["models"] = sorted({r["model"] for r in runs})
    mine["temperatures"] = sorted({r["temperature"] for r in runs})
    mine["runs_per_task"] = sorted({len(v) for v in per_task.values()})
    mine["unique_kept_answers"] = len({(r["task_id"], r["answer"]) for r in runs if r["pass"]})
    print(f"models={mine['models']} temperature={mine['temperatures']} lượt/task={mine['runs_per_task']}")
    print(f"đáp án PASS khác nhau (task, answer): {mine['unique_kept_answers']}/{kept}")

    # MISS_POS / MATCH_NEG: chuỗi gây lỗi đầu tiên nằm trong ví dụ hiển thị hay ví dụ ẩn?
    # (verifier kiểm visible trước hidden, nên 'ẩn' nghĩa là đúng hết ví dụ hiển thị mà vẫn sai)
    where = Counter()
    for r in runs:
        if r["reason"] in ("MISS_POS", "MATCH_NEG"):
            t = env.reset(int(r["task_id"][1:]))
            vis = t["visible"]["pos"] if r["reason"] == "MISS_POS" else t["visible"]["neg"]
            where[(r["reason"], "hiển thị" if r["detail"] in vis else "ẩn")] += 1
    mine["fail_on"] = {f"{a}/{b}": n for (a, b), n in sorted(where.items())}
    print(f"lỗi MISS_POS/MATCH_NEG theo nơi phát hiện: {mine['fail_on']}")

    if rescore:
        changed = []
        for r in runs:
            if r["reason"] == "MODEL_ERROR":
                continue
            v = env.verify(env.reset(int(r["task_id"][1:])), r["raw_output"])
            if v["pass"] != r["pass"] or v["reason"] != r["reason"]:
                changed.append((r["task_id"], r["run"], r["reason"], v["reason"]))
        print(f"\nChấm lại {len(runs)} lượt bằng env.verify hiện tại: {len(changed)} lượt đổi kết quả")
        for c in changed[:10]:
            print("  ", c)
        mine["rescore_changed"] = [list(c) for c in changed]

    (DATA / "recount.json").write_text(json.dumps({"match": ok, **mine}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\n{'KHỚP' if ok else 'CÓ CHỖ LỆCH'} -> data/recount.json")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=30, help="chạy trên seed 0..N-1 (N chia hết cho 3 để đều mức khó)")
    ap.add_argument("--out", default=str(DATA / "redteam.json"))
    ap.add_argument("--recount", action="store_true", help="chỉ đối chiếu số liệu, không red team")
    ap.add_argument("--rescore", action="store_true", help="chấm lại runs.jsonl bằng verifier hiện tại")
    args = ap.parse_args()

    ok = True
    if not args.recount:
        ok &= run_attacks(range(args.seeds), Path(args.out))
    if (DATA / "runs.jsonl").exists():
        print()
        ok &= recount(args.rescore)
    elif args.recount:
        print("Chưa có data/runs.jsonl: chạy generate.py trước.")
        ok = False
    return ok


if __name__ == "__main__":   # cần guard này: verifier dùng multiprocessing (spawn trên Windows/macOS)
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(0 if main() else 1)
