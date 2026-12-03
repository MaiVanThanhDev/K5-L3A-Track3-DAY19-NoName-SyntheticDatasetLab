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
| Model | `qwen2.5:7b` qua Ollama (7.6B, lượng tử hoá Q4_K_M), chạy local |
| Cấu hình | 15 task (seed 0–14: 5 easy, 5 medium, 5 hard) × 4 lượt, temperature 0.8 |
| Thời gian | 60 lượt trong khoảng 18 phút (11:45 → 12:03 ngày 2026-12-03) |
| Tổng lượt | **60**, giữ **3** (`kept.jsonl`), loại **57** (`rejected.jsonl`) |
| Pass rate | **3/60 = 0.05**. easy 3/20 = 0.15 · medium 0/20 · hard 0/20 |
| Theo task | toàn PASS: **0** · toàn FAIL: **14** · có cả PASS lẫn FAIL: **1** (t0006) |
| Lý do loại | `MISS_POS` 51 · `MATCH_NEG` 4 · `BAD_REGEX` 1 · `TOO_LONG` 1 · `NO_ANSWER` 0 · `TIMEOUT` 0 · `MODEL_ERROR` 0 |
| Lỗi bị bắt ở đâu | `MISS_POS`: 45 lượt sai ngay trên ví dụ hiển thị, 6 lượt chỉ sai ở ví dụ ẩn. `MATCH_NEG`: 2 hiển thị, 2 ẩn |
| Đối chiếu | C đếm lại từ `runs.jsonl` mà không dùng code của B: **khớp** mọi chỉ số trong `stats.json` và số dòng của `kept`/`rejected`. Chấm lại 60 `raw_output` bằng verifier hiện tại: **0** lượt đổi kết quả |

3 mẫu được giữ đều thuộc t0006 (`[a-z][0-9]{3}`) và là 3 cách viết khác nhau: `^[a-z][0-9]{3}$`, `^[a-z]\d{3}$`, `[a-z][0-9]{3}`.

**Đọc số liệu thế nào.** p = 0.05 thấp hơn nhiều so với vùng 0.3–0.7 mà đề khuyên. Vì vậy dataset này chỉ có 1 task cho được cặp PASS/FAIL. Đây là kết quả thật, chưa chỉnh. Nhóm không kịp chạy model hay prompt khác (xem mục 6).

**Chạy lại** (Python 3.9+, chỉ thư viện chuẩn, Ollama đang chạy với `ollama pull qwen2.5:7b`):

```bash
python env.py                                                            # tự kiểm environment
python generate.py --backend ollama --model qwen2.5:7b --n 15 --k 4      # sinh data/ (ghi đè)
python redteam.py --rescore                                              # red team + đếm lại + chấm lại
python compare_patch.py                                                  # so verifier trước/sau khi vá
```

Model sinh với temperature 0.8 nên chạy lại sẽ ra output khác. Muốn kiểm số liệu của bọn mình thì chạy `python redteam.py --recount --rescore` trên `data/` đã nộp.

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
| t0006 · 2 | `[a-z][0-9]{3}` | `^[a-zA-Z]\d{3}$` | `MATCH_NEG` trên ví dụ **ẩn** `U738`: đúng hết ví dụ hiển thị nhưng nới sang chữ hoa. Đây là cặp FAIL đi với 3 lượt PASS cùng task |
| t0009 · 1 | `[A-Z]{4}[a-z]{3}` | `^[A-Z]{8}$` | `MISS_POS` trên ví dụ hiển thị `EFVAkqo`: model đếm sai và bỏ qua chữ thường |
| t0012 · 3 | `[a-z]{4}[A-Z]{4}` | `([BCEFGHILOPQUVWY][BGMPQSVCWZ]…` | `TOO_LONG` (118 ký tự): liệt kê ký tự thay vì tổng quát hoá |
| t0002 · 3 | `(?:us\|web)\#[A-Z]+/(?:[a-z0-9])?` | `^(?P<domain>(web\|us))#…/(?=\z)` | `BAD_REGEX`: `\z` là cú pháp PCRE, Python `re` không có |
| t0011 · 3 | `(?:web\|ok\|th)_[a-z0-9]+_(?:[A-Z]{3})?` | `^(?:ok\|web\|th)_?\d*_.*` | `MATCH_NEG` trên ví dụ hiển thị `ok_dGHT`: đuôi `.*` quá rộng |

## 6. Còn thiếu gì

**Về dữ liệu**
- **Pass rate quá thấp (0.05).** Chỉ 1/15 task có cả PASS lẫn FAIL, và cả 3 mẫu giữ lại đều thuộc cùng một task easy. Như vậy chưa đủ để làm SFT hay DPO có ý nghĩa. Lẽ ra nên chạy pilot để đo p rồi chỉnh trước khi chạy chính thức: thêm mức dễ hơn, thử model lớn hơn hoặc prompt có ví dụ mẫu. Nhóm không kịp làm.
- Dataset nhỏ: 15 task, 1 model, 1 temperature, và chỉ một lần chạy. Không đo độ đa dạng, không dedupe ngoài việc đếm (3/3 đáp án PASS khác nhau).
- Thời gian chạy khoảng 18 giây mỗi lượt trên máy nhóm. Đây là lý do chọn 15 × 4 thay vì 30 × 4.

**Về verifier**
- PASS chỉ có nghĩa là "đúng trên 37–45 chuỗi", không chứng minh được regex tương đương với regex gốc. Red team vòng 2 cho thấy rõ điều này: bản vá vòng 1 chặn hết 30 seed đã thử nhưng vẫn lọt trên seed và cách lừa mới. Có thể vẫn còn những cách nới mà bọn mình chưa nghĩ ra.
- Chống regex chạy chậm chỉ hiệu quả trên **chính các chuỗi test**. Một regex có thể chạy nhanh trên mọi chuỗi trong task nhưng chậm theo hàm mũ trên chuỗi khác. Mốc 1 giây cũng phụ thuộc tốc độ máy.
- Ví dụ âm đột biến ngẫu nhiên và ví dụ âm ở biên chỉ phủ các kiểu sai một bước (một atom sai). Sai nhiều chỗ cùng lúc thì không được kiểm có hệ thống.
- `\d` thay cho `[0-9]` được PASS (13/13 task áp dụng), nhưng `\d` còn khớp chữ số Unicode như `٣`. Không có ví dụ Unicode nên verifier không phân biệt được.
- CONTRACT nói `ANSWER:` phải ở **dòng cuối**, nhưng verifier chấp nhận cả khi có chữ phía sau (30/30). Nhóm giữ nguyên vì thấy hợp lý, nhưng tài liệu và code đang lệch nhau.
- Parser cắt khoảng trắng và tab ở cuối dòng `ANSWER:` và bỏ nháy hoặc backtick bao ngoài, nên regex cần khoảng trắng cuối hoặc bắt đầu bằng nháy sẽ bị chấm sai. Đề hiện tại không sinh ra loại regex này.

**Nhiễu trong nhãn FAIL**
- Với lớp `[a-z0-9]`, ví dụ dương hiển thị có thể toàn chữ cái. Khi đó model đoán `[a-z]` là hợp lý nhưng vẫn FAIL ở ví dụ ẩn. Đếm trên seed 0–999: **17/360** task có `[a-z0-9]` rơi vào trường hợp này (0/15 trong seed 0–29 mà red team dùng).

**Về phạm vi**
- Chỉ có 4 lớp ký tự, 7 ký tự phân cách và 14 từ cho nhánh alt. Chưa có lookahead, backreference, Unicode hay tiếng Việt.

**Công cụ:** nhóm dùng Claude Code (AI coding assistant) để viết code red team, các bản vá và bản nháp README. Số liệu đều do script tính và đã được kiểm lại.
