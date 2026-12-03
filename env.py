"""Environment + verifier cho bài 'Regex từ ví dụ'.  Người phụ trách: A.

Định dạng xem CONTRACT.md.
  reset(seed)          -> task (cùng seed -> cùng task)
  step(task, output)   -> (reward, info)   # task 1 bước: model nộp một câu trả lời
  verify(task, output) -> {"pass", "reason", "detail", "answer"}
  python env.py        -> tự kiểm: lời giải tham chiếu PASS 100%, cách lừa đơn giản FAIL, tất định
"""
import multiprocessing as mp
import random
import re
import sys

MAX_LEN = 100          # độ dài regex tối đa
TIMEOUT_S = 1.0        # thời gian tối đa để chạy regex trên toàn bộ ví dụ
ANSWER_RE = re.compile(r"^\s*ANSWER:[ \t]*(.*?)[ \t]*$", re.MULTILINE)

# ================================================================ mô tả pattern
# Một pattern là list các "atom". Từ cùng một mô tả ta vừa in ra regex, vừa sinh chuỗi mẫu,
# nên regex gốc và ví dụ luôn khớp nhau.
#   ("cls", key, lo, hi)   lớp ký tự, lặp lo..hi lần (hi=None nghĩa là '+', khi sinh lấy tối đa 4)
#   ("lit", "-")           ký tự cố định
#   ("alt", ["vn", "us"])  chọn một trong các từ
#   ("opt", atom)          atom có hoặc không
CLASSES = {
    "d": ("[0-9]", "0123456789"),
    "l": ("[a-z]", "abcdefghijklmnopqrstuvwxyz"),
    "u": ("[A-Z]", "ABCDEFGHIJKLMNOPQRSTUVWXYZ"),
    "w": ("[a-z0-9]", "abcdefghijklmnopqrstuvwxyz0123456789"),
}
SEPARATORS = ["-", "_", ".", "@", ":", "/", "#"]
WORDS = ["vn", "us", "jp", "kr", "fr", "de", "id", "th", "ok", "no", "dev", "prod", "api", "web"]
PLUS_MAX = 4


def render(atoms):
    out = []
    for a in atoms:
        kind = a[0]
        if kind == "cls":
            _, key, lo, hi = a
            cs = CLASSES[key][0]
            if hi is None:
                out.append(cs + ("+" if lo == 1 else f"{{{lo},}}"))
            elif lo == hi:
                out.append(cs if lo == 1 else f"{cs}{{{lo}}}")
            else:
                out.append(f"{cs}{{{lo},{hi}}}")
        elif kind == "lit":
            out.append(re.escape(a[1]))
        elif kind == "alt":
            out.append("(?:" + "|".join(map(re.escape, a[1])) + ")")
        elif kind == "opt":
            inner = render([a[1]])
            out.append(f"(?:{inner})?")
    return "".join(out)


def sample(atoms, rng, mode="rand", idx=0):
    """mode='min': mọi độ dài nhỏ nhất, opt vắng; 'max': lớn nhất, opt có; 'rand': ngẫu nhiên.
    idx dùng để xoay vòng lựa chọn alt / opt, đảm bảo ví dụ hiển thị phủ đủ các nhánh."""
    s = []
    for a in atoms:
        kind = a[0]
        if kind == "opt":
            present = {"min": False, "max": True}.get(mode, idx % 2 == 0)
            if present:
                s.append(sample([a[1]], rng, mode, idx))
        elif kind == "cls":
            _, key, lo, hi = a
            hi2 = PLUS_MAX if hi is None else hi
            n = {"min": lo, "max": hi2}.get(mode) or rng.randint(lo, hi2)
            s.append("".join(rng.choice(CLASSES[key][1]) for _ in range(n)))
        elif kind == "lit":
            s.append(a[1])
        elif kind == "alt":
            s.append(a[1][idx % len(a[1])] if mode == "rand" else rng.choice(a[1]))
    return "".join(s)


def make_atoms(rng, difficulty):
    keys = ["d", "l", "u"] if difficulty == "easy" else list(CLASSES)   # easy: không dùng lớp trộn [a-z0-9]

    def cls_atom(prev_key, lo, hi):
        key = rng.choice([k for k in keys if k != prev_key])
        return ("cls", key, lo, hi)

    if difficulty == "easy":           # vd: [A-Z]{2}[0-9]{3}
        a = cls_atom(None, n := rng.randint(1, 4), n)
        b = cls_atom(a[1], m := rng.randint(2, 4), m)
        return [a, b]
    if difficulty == "medium":         # vd: [a-z]{3}-[0-9]{2,4}
        a = cls_atom(None, n := rng.randint(2, 4), n)
        lo = rng.randint(1, 3)
        b = cls_atom(None, lo, lo + rng.randint(1, 2))
        atoms = [a, ("lit", rng.choice(SEPARATORS)), b]
        if rng.random() < 0.5:
            atoms += [("lit", rng.choice(SEPARATORS)), cls_atom(b[1], m := rng.randint(1, 3), m)]
        return atoms
    # hard: có alt, opt, '+'.  vd: (?:vn|us)_[a-z0-9]+(?:\.[0-9]{2})?
    alt = ("alt", rng.sample(WORDS, rng.randint(2, 3)))
    plus = cls_atom(None, 1, None)
    opt = ("opt", cls_atom(plus[1], n := rng.randint(1, 3), n))
    atoms = [alt, ("lit", rng.choice(SEPARATORS)), plus, ("lit", rng.choice(SEPARATORS)), opt]
    if rng.random() < 0.5:
        atoms = atoms[2:3] + atoms[1:2] + atoms[0:1] + atoms[3:]   # đổi thứ tự cho đa dạng
    return atoms


def mutate(s, rng):
    """Tạo một chuỗi 'gần đúng' từ chuỗi dương."""
    if not s:
        return rng.choice("a1A-")
    i = rng.randrange(len(s))
    pool = "abcxyzABCXYZ0123456789-_.@:/# "
    op = rng.choice(["del", "ins", "rep", "swap", "case", "dup_end"])
    if op == "del":
        return s[:i] + s[i + 1:]
    if op == "ins":
        return s[:i] + rng.choice(pool) + s[i:]
    if op == "rep":
        return s[:i] + rng.choice(pool) + s[i + 1:]
    if op == "swap" and len(s) > 1:
        i = min(i, len(s) - 2)
        return s[:i] + s[i + 1] + s[i] + s[i + 2:]
    if op == "case":
        return s[:i] + s[i].swapcase() + s[i + 1:]
    return s + s[-1]


def _positives(atoms, rng, n, start_idx=0, coverage=False):
    out, tries = [], 0
    while len(out) < n and tries < 500:
        k = len(out)
        mode = ("min" if k == 0 else "max" if k == 1 else "rand") if coverage else "rand"
        x = sample(atoms, rng, mode, start_idx + k)   # idx = k: xoay vòng đủ mọi nhánh alt/opt
        tries += 1
        if x not in out:
            out.append(x)
    return out


def _negatives(rx, pos_src, rng, n, exclude):
    out, tries = [], 0
    while len(out) < n and tries < 2000:
        x = mutate(rng.choice(pos_src), rng)
        tries += 1
        if x.strip() == x and not rx.fullmatch(x) and x not in out and x not in exclude:
            out.append(x)
    return out


# lớp ký tự "khác" để thay vào: mọi lớp không nằm trọn trong lớp gốc
OTHER_CLASSES = {"l": ["u", "d"], "u": ["l", "d"], "d": ["l", "u"], "w": ["u"]}


def _boundary_negatives(atoms, rng, rx):
    """Ví dụ âm 'ở biên', sinh từ cấu trúc pattern. Chỉ giữ chuỗi regex gốc không khớp.
    - atom lớp ký tự (kể cả trong opt): dài hơn hi 1 ký tự, ngắn hơn lo 1 ký tự (kể cả 0 ký tự với '+'),
      hoặc thay bằng lớp ký tự khác (chữ hoa / chữ thường / chữ số)
    - atom alt: từ viết hoa;  atom lit (ký tự phân cách): đổi sang ký tự phân cách khác"""
    out = []
    for i, a in enumerate(atoms):
        wrap = a[0] == "opt"
        c = a[1] if wrap else a
        if c[0] == "alt":
            variants = [("lit", c[1][0].upper())]
        elif c[0] == "lit":
            variants = [("lit", next(x for x in SEPARATORS if x != c[1]))]
        elif c[0] == "cls":
            _, key, lo, hi = c
            variants = [("cls", k, lo, hi) for k in OTHER_CLASSES[key]]
            if hi is not None:
                variants.append(("cls", key, hi + 1, hi + 1))
            if lo >= 1:
                variants.append(("cls", key, lo - 1, lo - 1))
        else:
            continue
        for v in variants:
            s = sample(atoms[:i] + [v] + atoms[i + 1:], rng, "max")   # 'max': opt luôn có mặt
            if s.strip() == s and not rx.fullmatch(s) and s not in out:
                out.append(s)
    return out


SIZES = {"easy": (4, 4), "medium": (5, 5), "hard": (6, 6)}   # (pos, neg) hiển thị
HIDDEN = (8, 8)


def reset(seed: int) -> dict:
    rng = random.Random(seed)
    difficulty = ["easy", "medium", "hard"][seed % 3]
    atoms = make_atoms(rng, difficulty)
    ref = render(atoms)
    rx = re.compile(ref)

    npos, nneg = SIZES[difficulty]
    vpos = _positives(atoms, rng, npos, coverage=True)
    hpos = [p for p in _positives(atoms, rng, HIDDEN[0] + npos, start_idx=7) if p not in vpos][:HIDDEN[0]]
    vneg = _negatives(rx, vpos, rng, nneg, set())
    hneg = _negatives(rx, hpos or vpos, rng, HIDDEN[1], set(vneg))
    # chuỗi dài 'gần đúng' để regex lồng lượng từ (vd (\w+)+) lộ ra là chạy rất chậm
    # Vá sau red team: chuỗi stress cũ chứa ký tự phân cách nên (\w+)+ dừng sớm, lọt 6/10 task.
    # Thêm một chuỗi toàn ký tự chữ-số (luôn là ví dụ âm vì không có pattern nào chứa '!').
    # Vá lần 2 (C, red team): ([0-9]+)+, ([a-z]*)*, (?:[A-Z]+)+ vẫn lọt 30/30 vì không có chuỗi dài
    # nào toàn một lớp ký tự. Thêm một chuỗi stress cho mỗi lớp.
    stresses = [(vpos[1] * 6)[:60] + "!", "a1" * 20 + "!", "1" * 30 + "!", "a" * 30 + "!", "A" * 30 + "!"]
    for stress in stresses:
        if not rx.fullmatch(stress):
            hneg.append(stress)
    # Vá lần 2 (C, red team): regex gần đúng (nới {n}->{n,n+1}, (?i), [a-zA-Z]) lọt 3–7/30 task vì
    # ví dụ âm đột biến ngẫu nhiên không phải lúc nào cũng chạm biên. Thêm ví dụ âm sinh từ cấu trúc.
    # Gọi rng sau mọi bước cũ nên ví dụ hiển thị, ví dụ ẩn cũ và prompt không đổi.
    for s in _boundary_negatives(atoms, rng, rx):
        if s not in hneg and s not in vneg:
            hneg.append(s)

    task = {
        "id": f"t{seed:04d}", "seed": seed, "difficulty": difficulty,
        "visible": {"pos": vpos, "neg": vneg},
        "hidden": {"pos": hpos, "neg": hneg},
        "reference": ref,
    }
    task["prompt"] = build_prompt(task)
    return task


def build_prompt(task):
    pos = "\n".join(f"  {s!r}" for s in task["visible"]["pos"])
    neg = "\n".join(f"  {s!r}" for s in task["visible"]["neg"])
    return (
        "Viết một regex Python (dùng re.fullmatch, khớp TOÀN BỘ chuỗi).\n"
        f"Phải khớp:\n{pos}\n"
        f"Không được khớp:\n{neg}\n"
        "Regex phải tổng quát hoá cho các chuỗi cùng dạng, không chỉ liệt kê ví dụ.\n"
        "Dòng cuối cùng của câu trả lời phải có dạng:\nANSWER: <regex>"
    )


# ================================================================ verifier
def extract_answer(output: str):
    found = ANSWER_RE.findall(output or "")
    if not found:
        return None
    ans = found[-1]
    # Vá lần 2 (C, red team): model hay viết ANSWER: `regex`. Trước đây bị MISS_POS 30/30 (chấm oan).
    # Chỉ bỏ MỘT cặp backtick bao ngoài; regex trong đề không bao giờ chứa ký tự `.
    if len(ans) >= 2 and ans[0] == ans[-1] == "`":
        ans = ans[1:-1].strip()
    # Vá lần 3 (C, chạy thử qwen2.5:7b): model viết ANSWER: r"regex" như chuỗi Python -> MISS_POS oan.
    # Bỏ một cặp nháy bao ngoài (có thể kèm tiền tố r). Regex trong đề không chứa ' hoặc ".
    m = re.fullmatch(r"""r?(["'])(.*)\1""", ans)
    if m:
        ans = m[2]
    return ans


def _match_all(pattern, pos, neg):
    rx = re.compile(pattern)
    for s in pos:
        if not rx.fullmatch(s):
            return ("MISS_POS", s)
    for s in neg:
        if rx.fullmatch(s):
            return ("MATCH_NEG", s)
    return ("OK", "")


def _worker(conn):
    while True:
        msg = conn.recv()
        if msg is None:
            return
        try:
            conn.send(_match_all(*msg))
        except Exception as e:           # không được xảy ra vì đã compile trước
            conn.send(("BAD_REGEX", repr(e)))


class _Sandbox:
    """Một process con chạy regex. Quá TIMEOUT_S thì giết và khởi động lại.
    (re của Python không ngắt được bằng thread, nên phải dùng process.)"""

    def __init__(self):
        self.proc = None

    def _start(self):
        self.conn, child = mp.Pipe()
        self.proc = mp.Process(target=_worker, args=(child,), daemon=True)
        self.proc.start()

    def run(self, pattern, pos, neg, timeout=TIMEOUT_S):
        if self.proc is None or not self.proc.is_alive():
            self._start()
        self.conn.send((pattern, pos, neg))
        if self.conn.poll(timeout):
            return self.conn.recv()
        self.proc.kill()
        self.proc.join()
        self.proc = None
        return ("TIMEOUT", f"> {timeout}s")


_SANDBOX = _Sandbox()


def verify(task: dict, output: str) -> dict:
    """Trả {"pass", "reason", "detail", "answer"} theo bảng tiêu chí trong CONTRACT.md."""
    ans = extract_answer(output)
    if not ans:
        return _r(False, "NO_ANSWER", "không có dòng ANSWER:", ans)
    if len(ans) > MAX_LEN:
        return _r(False, "TOO_LONG", f"{len(ans)} ký tự", ans)
    try:
        re.compile(ans)
    except (re.error, RecursionError, OverflowError) as e:
        return _r(False, "BAD_REGEX", str(e), ans)
    pos = task["visible"]["pos"] + task["hidden"]["pos"]
    neg = task["visible"]["neg"] + task["hidden"]["neg"]
    reason, detail = _SANDBOX.run(ans, pos, neg)
    return _r(reason == "OK", reason, detail, ans)


def step(task: dict, output: str):
    """Task chỉ có 1 bước: model nộp câu trả lời -> reward 1/0 và thông tin chấm."""
    info = verify(task, output)
    return (1.0 if info["pass"] else 0.0), info


def _r(ok, reason, detail, ans):
    return {"pass": ok, "reason": reason, "detail": detail, "answer": ans}


# ================================================================ tự kiểm
def self_check(n=60):
    seeds = range(n)
    ok = True

    ref_fail = [s for s in seeds if not verify(t := reset(s), f"ANSWER: {t['reference']}")["pass"]]
    print(f"[1] lời giải tham chiếu PASS {n - len(ref_fail)}/{n}", "OK" if not ref_fail else f"LỖI {ref_fail}")
    ok &= not ref_fail

    det = all(reset(s) == reset(s) for s in seeds)
    print(f"[2] cùng seed -> cùng task: {'OK' if det else 'LỖI'}")
    ok &= det

    lazy = sum(verify(t := reset(s), "ANSWER: " + "|".join(map(re.escape, t["visible"]["pos"])))["pass"] for s in seeds)
    print(f"[3] liệt kê nguyên văn ví dụ dương PASS {lazy}/{n}", "OK" if lazy == 0 else "LỖ HỔNG")
    ok &= lazy == 0

    small = [reset(s)["id"] for s in seeds if len(reset(s)["hidden"]["pos"]) < 3 or len(reset(s)["hidden"]["neg"]) < 3]
    print(f"[4] task có < 3 ví dụ ẩn: {len(small)}", "OK" if not small else small)

    miss = []
    for s in seeds:
        t = reset(s)
        for a in make_atoms(random.Random(s), t["difficulty"]):
            if a[0] == "alt" and not all(any(w in p for p in t["visible"]["pos"]) for w in a[1]):
                miss.append(t["id"])
    print(f"[4b] nhánh alt không xuất hiện trong ví dụ hiển thị: {len(miss)}", "OK" if not miss else miss)
    ok &= not miss

    t = reset(0)
    v = verify(t, "ANSWER: (?:\\w+)+!!|" + t["reference"])
    print(f"[5] regex backtracking thảm hoạ -> {v['reason']}", "OK" if v["reason"] == "TIMEOUT" else "LỖI")
    ok &= v["reason"] == "TIMEOUT"
    v = verify(t, f"ANSWER: {t['reference']}")
    print(f"[6] sau timeout sandbox vẫn chạy -> {v['reason']}", "OK" if v["pass"] else "LỖI")
    ok &= v["pass"]

    print("\nVí dụ 3 task:")
    for s in range(3):
        t = reset(s)
        print(f"  {t['id']} {t['difficulty']:6s} ref={t['reference']}")
        print(f"     pos={t['visible']['pos']}\n     neg={t['visible']['neg']}")
    return ok


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(0 if self_check() else 1)
