"""Sinh dữ liệu: N task x k lượt -> data/*.jsonl + stats.json.  Người phụ trách: B.

Backend model (chọn bằng --backend):
  dummy   : không cần mạng, trả lời ngẫu nhiên đúng/sai - để test pipeline
  ollama  : model local, ví dụ --model llama3.2:3b  (cần chạy `ollama serve`)
  openai  : mọi API tương thích OpenAI (Gemini, Groq, OpenRouter, LM Studio...)
            đặt OPENAI_BASE_URL và OPENAI_API_KEY trong biến môi trường hoặc file .env (xem .env.example)

Ví dụ:
  python generate.py --n 10 --k 4                                  # dummy
  python generate.py --backend ollama --model qwen2.5:1.5b --n 10 --k 4
  python generate.py --backend openai --model gemini-3.5-flash-lite --n 30 --k 4 --sleep 5   # dataset đã nộp
"""
import argparse
import datetime as dt
import json
import sys
import os
import random
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

import env

sys.stdout.reconfigure(encoding="utf-8")  # console Windows

DATA = Path(__file__).parent / "data"


def load_dotenv(path=Path(__file__).parent / ".env"):
    """Đọc file .env (KEY=VALUE, bỏ dòng trống và dòng #). Biến đã đặt sẵn trong môi trường được giữ nguyên."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


# ---------------------------------------------------------------- model backends
def call_dummy(task, temperature, rng):
    # Lúc đúng lúc sai, để test pipeline & thống kê
    choice = rng.random()
    if choice < 0.4:
        return f"Dễ thôi.\nANSWER: {task['reference']}"
    if choice < 0.7:
        return "ANSWER: .*"
    if choice < 0.85:
        return "ANSWER: " + "|".join(task["visible"]["pos"])
    return "Tôi không chắc."


def _post(url, payload, headers):
    req = urllib.request.Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json", **headers})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


def call_ollama(task, temperature, model):
    out = _post("http://localhost:11434/api/chat", {
        "model": model, "stream": False, "options": {"temperature": temperature},
        "messages": [{"role": "user", "content": task["prompt"]}],
    }, {})
    return out["message"]["content"]


def call_openai(task, temperature, model):
    base = os.environ.get("OPENAI_BASE_URL", "https://api.groq.com/openai/v1")
    out = _post(f"{base}/chat/completions", {
        "model": model, "temperature": temperature,
        "messages": [{"role": "user", "content": task["prompt"]}],
    }, {"Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}"})
    return out["choices"][0]["message"]["content"]


# ---------------------------------------------------------------- pipeline
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", default="dummy", choices=["dummy", "ollama", "openai"])
    ap.add_argument("--model", default="dummy")
    ap.add_argument("--n", type=int, default=10, help="số task (seed 0..n-1)")
    ap.add_argument("--k", type=int, default=4, help="số lượt mỗi task")
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--seed-offset", type=int, default=0)
    ap.add_argument("--sleep", type=float, default=0.0,
                    help="số giây nghỉ giữa 2 lượt gọi model (tránh lỗi 429 của free tier)")
    args = ap.parse_args()
    load_dotenv()

    DATA.mkdir(exist_ok=True)
    rng = random.Random(12345)
    runs = []
    for i in range(args.n):
        task = env.reset(args.seed_offset + i)
        for run in range(args.k):
            if args.sleep and runs:  # nghỉ giữa các lượt gọi, không nghỉ trước lượt đầu tiên
                time.sleep(args.sleep)
            try:
                if args.backend == "dummy":
                    raw = call_dummy(task, args.temperature, rng)
                elif args.backend == "ollama":
                    raw = call_ollama(task, args.temperature, args.model)
                else:
                    raw = call_openai(task, args.temperature, args.model)
                v = env.verify(task, raw)
            except Exception as e:  # lỗi gọi model cũng được ghi lại, không bỏ qua im lặng
                raw, v = "", {"pass": False, "reason": "MODEL_ERROR", "detail": repr(e), "answer": None}
            rec = {
                "task_id": task["id"], "run": run, "model": args.model, "temperature": args.temperature,
                "prompt": task["prompt"], "raw_output": raw, **v,
                "time": dt.datetime.now().isoformat(timespec="seconds"),
            }
            runs.append(rec)
            print(f"{task['id']} run{run} {'PASS' if v['pass'] else 'FAIL'} {v['reason']}")

    write_jsonl(DATA / "runs.jsonl", runs)
    write_jsonl(DATA / "kept.jsonl", [r for r in runs if r["pass"]])
    write_jsonl(DATA / "rejected.jsonl", [r for r in runs if not r["pass"]])
    stats = compute_stats(runs)
    stats["config"] = vars(args)
    (DATA / "stats.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(stats, indent=2, ensure_ascii=False))


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def compute_stats(runs):
    """Tính lại được từ runs.jsonl. C sẽ tự tính độc lập để đối chiếu."""
    by_task = defaultdict(list)
    reasons = defaultdict(int)
    for r in runs:
        by_task[r["task_id"]].append(r["pass"])
        reasons[r["reason"]] += 1
    n_pass = sum(r["pass"] for r in runs)
    return {
        "total_runs": len(runs),
        "kept": n_pass,
        "rejected": len(runs) - n_pass,
        "pass_rate": round(n_pass / len(runs), 4) if runs else 0,
        "tasks": len(by_task),
        "tasks_all_pass": sum(all(v) for v in by_task.values()),
        "tasks_all_fail": sum(not any(v) for v in by_task.values()),
        "tasks_mixed": sum(any(v) and not all(v) for v in by_task.values()),
        "reasons": dict(sorted(reasons.items())),
    }


if __name__ == "__main__":
    main()
