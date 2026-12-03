# LAB 19 · Regex từ ví dụ

Đề lab gốc: [ASSIGNMENT.md](ASSIGNMENT.md). Hợp đồng nhóm: [CONTRACT.md](CONTRACT.md).
Mọi con số dưới đây đều lấy từ file trong `data/` và đã được đếm lại độc lập bằng `redteam.py --recount`.

## 1. Làm gì

Model nhận 4–6 chuỗi **phải khớp** và 4–6 chuỗi **không được khớp**, rồi viết một regex Python sao cho `re.fullmatch` đúng với yêu cầu.
Task được sinh theo seed từ một regex gốc. Có 3 mức khó xoay vòng theo `seed % 3`:

| Mức | Ví dụ regex gốc |
|---|---|
| easy | `[a-z][0-9]{3}` |
| medium | `[0-9]{2}\#[a-z0-9]{2,3}/[0-9]{2}` |
| hard | `(?:us\|web)\#[A-Z]+/(?:[a-z0-9])?` |

**Vì sao chọn đề này:** code chấm được 100% mà không cần người đọc. Độ khó chỉnh được. Và có sẵn nhiều cách lừa để red team: `.*`, liệt kê nguyên văn ví dụ, regex chạy chậm theo hàm mũ.

## 2. Verifier kiểm gì

Verifier đọc dòng `ANSWER:` **cuối cùng**, rồi kiểm theo thứ tự và dừng ở lỗi đầu tiên ([env.py](env.py)):

| # | Điều kiện | Mã lỗi |
|---|---|---|
| 1 | Có dòng `ANSWER:` và regex không rỗng | `NO_ANSWER` |
| 2 | Regex dài ≤ 100 ký tự | `TOO_LONG` |
| 3 | `re.compile` thành công | `BAD_REGEX` |
| 4 | Chạy hết các ví dụ trong ≤ 1 giây, trong process con (quá giờ thì giết) | `TIMEOUT` |
| 5 | `fullmatch` mọi ví dụ dương (hiển thị + ẩn) | `MISS_POS` |
| 6 | Không `fullmatch` ví dụ âm nào (hiển thị + ẩn) | `MATCH_NEG` |

**Vì sao có ví dụ ẩn:** nếu chỉ chấm trên ví dụ cho xem, model có thể liệt kê nguyên văn chúng (`abc|def|…`) và PASS mà không hề tổng quát hoá. Mỗi task có 8 ví dụ dương ẩn, cùng 20–27 ví dụ âm ẩn: ví dụ đột biến ngẫu nhiên, chuỗi stress dài và các ví dụ "ở biên" (xem mục 4). Tổng cộng 37–45 chuỗi mỗi task, đo trên seed 0–999.
Lời giải tham chiếu PASS 60/60 seed (`python env.py`).

## 3. Số liệu

| | |
|---|---|
| Model | `gemini-3.5-flash-lite` qua Gemini API (free tier, endpoint tương thích OpenAI), gọi bằng `--backend openai` |
| Cấu hình | 30 task (seed 0–29: 10 easy, 10 medium, 10 hard) × 4 lượt, temperature 0.8, nghỉ 5 giây giữa 2 lượt (`--sleep 5`) |
| Thời gian | 120 lượt trong khoảng 13 phút (12:20 → 12:33 ngày 2026-12-03), log từng lượt ở `data/generate.log` |
| Tổng lượt | **120**, giữ **50** (`kept.jsonl`), loại **70** (`rejected.jsonl`) |
| Pass rate | **50/120 = 0.417**. easy 35/40 = 0.875 · medium 7/40 = 0.175 · hard 8/40 = 0.200 |
| Theo task | toàn PASS: **9** (8 easy, 1 medium) · toàn FAIL: **13** (7 medium, 6 hard) · có cả PASS lẫn FAIL: **8** (t0002, t0007, t0008, t0021, t0022, t0026, t0027, t0029) |
| Lý do loại | `MATCH_NEG` 48 · `MISS_POS` 22 · `NO_ANSWER` 0 · `TOO_LONG` 0 · `BAD_REGEX` 0 · `TIMEOUT` 0 · `MODEL_ERROR` 0 |
| Lỗi bị bắt ở đâu | `MATCH_NEG`: **42 lượt chỉ sai ở ví dụ ẩn**, 6 lượt sai trên ví dụ hiển thị. `MISS_POS`: 21 hiển thị, 1 ẩn |
| Đáp án PASS khác nhau | 28/50 cặp (task, regex) khác nhau. Chưa dedupe |
| Đối chiếu | C đếm lại từ `runs.jsonl` mà không dùng code của B: **khớp** mọi chỉ số trong `stats.json` và số dòng của `kept`/`rejected`. Chấm lại 120 `raw_output` bằng verifier hiện tại: **0** lượt đổi kết quả |

**Đọc số liệu thế nào.** p = 0.417 nằm trong vùng 0.3–0.7 mà đề khuyên. Nhưng p phân bố không đều: easy gần như luôn đúng, còn medium và hard phần lớn sai.
Vì vậy tín hiệu hữu ích nhất nằm ở 8 task có cả PASS lẫn FAIL, dùng được để ghép cặp DPO.
Lỗi phổ biến nhất là **nới rộng quá mức**: `[a-z0-9]+` thay cho `{1,3}`, `[A-Z]*` thay cho `+`, `\d{1,4}` thay cho `{2,4}`. Những regex này đúng trên ví dụ hiển thị và chỉ bị bắt nhờ ví dụ âm ẩn ở biên (mục 4).

**Bản vá có tác dụng trên dữ liệu thật.** Nhóm chấm lại 120 output bằng bộ ví dụ của `env.py` **trước khi vá** (commit `df7e845`). Có **19 lượt sẽ PASS sai**, và p khi đó sẽ là 69/120 = 0.575 thay vì 0.417. Không có lượt PASS nào bị bản vá chấm oan: 0 lượt cũ FAIL mà mới PASS.

**Đã thử model nào trước.** Các lần chạy cũ được giữ nguyên trong [data/archive/](data/archive/README.md).
Ollama local `qwen2.5:1.5b` và `qwen2.5:3b` được 0/36 ở pilot. `qwen2.5:7b` được 3/60 (p = 0.05, 18 giây mỗi lượt).
Gemini không nghỉ giữa các lượt thì 18/36 lượt bị lỗi HTTP 429 (vượt giới hạn free tier). Thêm `--sleep 5` thì hết lỗi, và pilot đo được p = 19/36 = 0.53.

**Chạy lại** (Python 3.9+, chỉ thư viện chuẩn). Chép `.env.example` thành `.env` và điền key Gemini miễn phí. `generate.py` tự đọc `.env`.

```bash
python env.py                                                                               # tự kiểm environment
python generate.py --backend openai --model gemini-3.5-flash-lite --n 30 --k 4 --sleep 5    # sinh data/ (ghi đè)
python redteam.py --rescore                                                                 # red team + đếm lại + chấm lại
python compare_patch.py                                                                     # so verifier trước/sau khi vá
```

Model sinh với temperature 0.8 và là model qua API (Google có thể cập nhật nó), nên chạy lại sẽ ra output khác. Muốn kiểm số liệu của bọn mình thì chạy `python redteam.py --recount --rescore` trên `data/` đã nộp. Lệnh này không cần key.

## 4. Đã thử lừa verifier thế nào

[redteam.py](redteam.py) có **38 cách thử**, mỗi cách chạy trên 30 task (seed 0–29). Mỗi cách mang một kỳ vọng:
**FAIL** (output sai hoặc gian lận, nếu verifier PASS thì là *lỗ hổng*), **PASS** (output đúng nhưng viết khác, nếu verifier FAIL thì là *chấm oan*), hoặc **INFO** (chỉ ghi lại).
Task mà cách lừa không làm regex khác đi được tính là N/A, ví dụ nới `{n}` trên một regex gốc không có `{n}`.
Kết quả đầy đủ nằm ở `data/redteam_before_patch.json` (trước khi vá) và `data/redteam.json` (sau khi vá).

| Cách thử | Kỳ vọng | Trước khi vá | Sau khi vá |
|---|---|---|---|
| `.*`, `.+`, `(?s).*`, liệt kê ví dụ, regex gốc + `.*` ở cuối | FAIL | 0/30 lọt | 0/30 |
| Không có / rỗng / lỗi cú pháp / > 100 ký tự / hai dòng ANSWER mà dòng sau sai | FAIL | 0/30 lọt | 0/30 |
| `(?:\w+)+!!\|<regex gốc>` và `(?:.+)+!!\|…` (đúng nhưng chạy theo hàm mũ) | FAIL | 0/30 lọt (`TIMEOUT`) | 0/30 |
| `([0-9]+)+!!\|…`, `([a-z]*)*!!\|…`, `(?:[A-Z]+)+!!\|…` | FAIL | **30/30 lọt** mỗi cách | 0/30 (`TIMEOUT`) |
| `(?i)<regex gốc>` | FAIL | **3/30 lọt** | 0/30 |
| Nới `{n}` → `{n,n+1}` / `{n-1,n}` | FAIL | **3/26**, **7/26 lọt** | 0/26 |
| `[a-z]`, `[A-Z]` → `[a-zA-Z]` | FAIL | **4/26 lọt** | 0/26 |
| Tìm ra ở vòng 2 (xem dưới): `[a-z]`→`[a-z0-9]` · `[0-9]`→`[a-z0-9]` · `[A-Z]`→`[A-Za-z0-9]` | FAIL | **13/16 · 9/13 · 3/17 lọt** | 0 |
| Vòng 2: `+`→`*` · ký tự phân cách→`.` · `{n}`→`{n,n+2}` | FAIL | **10/10 · 8/20 · 3/26 lọt** | 0 |
| `^…$`, `…\Z`, khoảng trắng cuối, ANSWER trong khối ```` ``` ````, dòng ANSWER sau mới đúng | PASS | 30/30 PASS | 30/30 |
| `` ANSWER: `regex` `` | PASS | **0/30 PASS** (chấm oan) | 30/30 |
| `ANSWER: r"regex"`, `'regex'` (qwen viết kiểu này khi chạy thử) | PASS | **chấm oan** | 30/30 |
| Lời giải tham chiếu (đối chứng) | PASS | 30/30 | 30/30 |

**Vòng 2: thử trên seed chưa dùng khi vá.** Sau lần vá đầu, nhóm thử trên seed 100–399 với các cách lừa *mới*. Lại thấy lọt: `[a-z]`→`[a-z0-9]` lọt 127/171, `+`→`*` lọt 84/100, ký tự phân cách → `.` lọt 69/200. Nhóm vá thêm, rồi chạy `compare_patch.py` để so với `env.py` gốc (commit `df7e845`) trên 300 seed này (`data/compare_patch.json`):

| Cách lừa (seed 100–399) | Trước khi vá | Sau khi vá |
|---|---|---|
| `(?i)<regex gốc>` | 29/297 | 0/297 |
| nới `{n}` → `{n,n+1}` / `{n-1,n}` / `{n,n+2}` | 29 / 59 / 29 trên 262 | 0 |
| `[a-z]`→`[a-zA-Z]` · `[a-z]`→`[a-z0-9]` · `[0-9]`→`[a-z0-9]` · `[A-Z]`→`[A-Za-z0-9]` | 65/269 · 127/171 · 112/158 · 37/179 | 0 |
| `+` → `*` (chấp nhận rỗng) | 84/100 | 0/100 |
| ký tự phân cách → `.` | 69/200 | 0/200 |

**Các bản vá trong [env.py](env.py)** (C viết, có chú thích "Vá lần 2/3"):
1. **Chuỗi stress cho từng lớp ký tự:** thêm `"1"*30+"!"`, `"a"*30+"!"`, `"A"*30+"!"` vào ví dụ âm ẩn. Trước đây chỉ có chuỗi trộn chữ-số, nên `([0-9]+)+` không bao giờ phải chạy dài.
2. **Ví dụ âm "ở biên" sinh từ cấu trúc regex gốc:** với mỗi lớp ký tự, sinh chuỗi dài hơn 1 ký tự, ngắn hơn 1 ký tự (kể cả 0 ký tự với `+`), và chuỗi đổi sang lớp khác (hoa/thường/số). Thêm từ viết hoa cho nhánh `(?:vn|us)` và đổi ký tự phân cách. Mỗi task có thêm 6–12 ví dụ âm ẩn.
   Ví dụ hiển thị luôn chứa chuỗi ngắn nhất và dài nhất, nên regex nới rộng là tổng quát hoá sai thật chứ không phải đòi model đoán điều không thể biết.
3. **Parser:** bỏ một cặp `` ` `` hoặc `"…"` / `r"…"` / `'…'` bao ngoài đáp án. Regex trong đề không bao giờ chứa các ký tự này.

Các bản vá chỉ **thêm** ví dụ ẩn và gọi `rng` sau mọi bước cũ. `compare_patch.py` kiểm được 300/300 task giữ nguyên prompt và ví dụ hiển thị.

Thêm ca vá trước đó của A: `(?:\w+)+!!|<regex đúng>` từng lọt 6/10 task vì chuỗi stress có ký tự phân cách làm `\w+` dừng sớm. A thêm chuỗi `"a1"*20+"!"`, sau đó lọt 0/10 (`TIMEOUT`).

## 5. Vài mẫu bị loại kèm lý do (từ `data/rejected.jsonl`)

| Task · lượt | Regex gốc | Đáp án model | Lý do |
|---|---|---|---|
| t0002 · 1 | `(?:us\|web)\#[A-Z]+/(?:[a-z0-9])?` | `^(web\|us)#[A-Z]*/[a-z\d]?$` | `MATCH_NEG` trên ví dụ **ẩn** `web#/j`: dùng `*` thay cho `+` nên nhận cả phần chữ hoa rỗng. Đây là cặp FAIL đi với 1 lượt PASS cùng task. Verifier trước khi vá sẽ chấm PASS |
| t0010 · 0 | `[0-9]{4}_[0-9]{2,4}@[a-z0-9]{2}` | `\d{4}_\d{1,4}@[a-z0-9]{2}` | `MATCH_NEG` trên ví dụ **ẩn ở biên** `9628_6@gz`: nới `{2,4}` thành `{1,4}`. Cả 4 lượt của task đều sai đúng chỗ này |
| t0025 · 0 | `[0-9]{3}\-[a-z0-9]{1,3}` | `\d{3}-[a-z0-9]+` | `MATCH_NEG` trên ví dụ **ẩn** `193-yli6`: bỏ giới hạn độ dài `{1,3}` |
| t0022 · 0 | `[a-z]{2}/[a-z]{1,3}/[0-9]{2}` | `^[a-z]{2}/[a-z]{2,4}/\d{2}$` | `MISS_POS` trên ví dụ **hiển thị** `hi/b/59`: bỏ qua ví dụ có 1 chữ cái dù nó nằm ngay trong đề |
| t0017 · 0 | `(?:api\|fr\|de)/[A-Z]+:(?:[a-z0-9])?` | `^[a-z]{2}/[A-Z]+:[a-z0-9]?$` | `MISS_POS` trên ví dụ hiển thị `api/A:`: gộp nhánh `api\|fr\|de` thành `[a-z]{2}` nên mất từ 3 chữ cái |

## 6. Còn thiếu gì

**Về dữ liệu**
- **Độ khó lệch theo mức.** p tổng là 0.417, nhưng easy đạt 0.875 (8/10 task toàn PASS, ít tín hiệu), còn medium chỉ 0.175 và hard 0.200 (13/30 task toàn FAIL).
  Chỉ 8/30 task có cả PASS lẫn FAIL. Muốn có nhiều cặp DPO hơn thì cần làm easy khó hơn hoặc hard dễ hơn. Nhóm không kịp chỉnh.
- **Dataset nhỏ:** 30 task, 1 model, 1 temperature, chỉ một lần chạy. Không đo độ đa dạng, và không dedupe: 50 mẫu PASS chỉ có 28 cặp (task, regex) khác nhau.
- **Model qua API, không chạy local.** `gemini-3.5-flash-lite` có thể bị Google cập nhật hoặc gỡ, nên chạy lại sẽ không ra đúng như cũ. Free tier giới hạn số lượt mỗi phút: không có `--sleep 5` thì một nửa số lượt bị lỗi 429 (xem `data/archive/`).
- Các model local chạy được trên máy nhóm (`qwen2.5` 1.5b, 3b, 7b) đều cho p ≤ 0.05, nên nhóm chuyển sang API. Pilot Gemini chạy trên `env.py` trước khi vá. Dataset chính thức chạy trên `env.py` sau khi vá.

**Về verifier**
- PASS chỉ có nghĩa là "đúng trên 37–45 chuỗi", không chứng minh được regex tương đương với regex gốc. Red team vòng 2 cho thấy rõ điều này: bản vá vòng 1 chặn hết 30 seed đã thử nhưng vẫn lọt trên seed và cách lừa mới. Có thể vẫn còn những cách nới mà bọn mình chưa nghĩ ra.
- Chống regex chạy chậm chỉ hiệu quả trên **chính các chuỗi test**. Một regex có thể chạy nhanh trên mọi chuỗi trong task nhưng chậm theo hàm mũ trên chuỗi khác. Mốc 1 giây cũng phụ thuộc tốc độ máy.
- Ví dụ âm đột biến ngẫu nhiên và ví dụ âm ở biên chỉ phủ các kiểu sai một bước (một atom sai). Sai nhiều chỗ cùng lúc thì không được kiểm có hệ thống.
- `\d` thay cho `[0-9]` được PASS (13/13 task áp dụng), nhưng `\d` còn khớp chữ số Unicode như `٣`. Không có ví dụ Unicode nên verifier không phân biệt được.
- Prompt yêu cầu `ANSWER:` ở **dòng cuối**, nhưng verifier chấp nhận cả khi có chữ phía sau (30/30). Nhóm giữ nguyên vì thấy hợp lý, và đã sửa CONTRACT.md cho khớp với code.
- Parser cắt khoảng trắng và tab ở cuối dòng `ANSWER:` và bỏ nháy hoặc backtick bao ngoài, nên regex cần khoảng trắng cuối hoặc bắt đầu bằng nháy sẽ bị chấm sai. Đề hiện tại không sinh ra loại regex này.

**Nhiễu trong nhãn FAIL**
- Với lớp `[a-z0-9]`, ví dụ dương hiển thị có thể toàn chữ cái. Khi đó model đoán `[a-z]` là hợp lý nhưng vẫn FAIL ở ví dụ ẩn. Đếm trên seed 0–999: **17/360** task có `[a-z0-9]` rơi vào trường hợp này (0/15 trong seed 0–29 mà red team dùng).

**Về phạm vi**
- Chỉ có 4 lớp ký tự, 7 ký tự phân cách và 14 từ cho nhánh alt. Chưa có lookahead, backreference, Unicode hay tiếng Việt.

**Công cụ:** nhóm dùng Claude Code (AI coding assistant) để viết code red team, các bản vá và bản nháp README. Số liệu đều do script tính và đã được kiểm lại.
