# Việc của B và C

Đọc [CONTRACT.md](CONTRACT.md) trước (5 phút). Phần của A (`env.py`) **đã xong**, chạy `python env.py` để tự kiểm tra.
Chỉ cần Python 3.9+, không phải cài thêm thư viện nào.

**Tình trạng hiện tại của `env.py`:**
- `reset(seed)` sinh task theo seed, chia 3 mức xoay vòng: `seed % 3` = 0 easy, 1 medium, 2 hard.
- Mỗi task có 4–6 ví dụ hiển thị cho mỗi loại (dương/âm), 8 ví dụ dương ẩn và 8–10 ví dụ âm ẩn (có chuỗi stress).
- Verifier đủ 6 bước, kể cả **timeout 1 giây** (chạy regex trong một process con, quá giờ thì giết).
- Tự kiểm tra: lời giải tham chiếu PASS 60/60, cách liệt kê nguyên văn ví dụ PASS 0/60, cùng seed thì ra cùng task.

---

## B – Model + Pipeline (`generate.py`)

**Mục tiêu:** có `data/runs.jsonl`, `kept.jsonl`, `rejected.jsonl`, `stats.json` từ **model thật**, chậm nhất phút 70.

1. **Chọn model miễn phí** (model nhỏ là đủ, lúc đúng lúc sai mới tốt):
   - Local: cài [Ollama](https://ollama.com), `ollama pull qwen2.5:1.5b` (hoặc `llama3.2:3b`), giữ `ollama serve` chạy.
   - API: Groq free tier, đặt `OPENAI_API_KEY=<key>` (mặc định đã trỏ về Groq), model ví dụ `llama-3.1-8b-instant`.
   - Ghi lại **chính xác** tên và phiên bản model để đưa vào README.
2. **Chạy thử pipeline** không cần model: `python generate.py --n 3 --k 2`
3. **Chạy pilot đo pass rate p:** `python generate.py --backend ollama --model qwen2.5:1.5b --n 9 --k 4`
   (n nên là bội số của 3 để số task easy/medium/hard bằng nhau)
   - Xem `data/stats.json`. Mục tiêu là **p khoảng 0.3–0.7** và nhiều `tasks_mixed`.
   - p quá cao thì thử model nhỏ hơn hoặc temperature thấp hơn. p quá thấp thì thử model lớn hơn.
   - Đọc vài dòng trong `rejected.jsonl`. Nếu lỗi nhiều nhất là `NO_ANSWER`, model đang không theo đúng định dạng: sửa prompt
     (báo A, vì prompt nằm ở `env.build_prompt`) **trước khi** chạy lớn.
4. **Chạy chính thức** (ví dụ `--n 30 --k 4` = 120 lượt). **Không sửa tay** bất kỳ file nào trong `data/`.
5. **Báo lại cho C:** lệnh đã chạy, tên model, thời gian chạy, và khó khăn gặp phải (rate limit, lỗi mạng…).
   Mỗi lượt bị lỗi gọi model đều được ghi với `reason = "MODEL_ERROR"`, đừng xoá các dòng đó.
6. **Nếu còn thời gian (không bắt buộc):** chạy thêm một model thứ hai rồi so sánh pass rate theo từng mức khó.

> Lưu ý: dữ liệu mỗi lần chạy sẽ **ghi đè** `data/`. Muốn giữ lần pilot thì đổi tên thư mục trước khi chạy tiếp.

---

## C – Red team + README (`redteam.py`, `README.md`)

**Mục tiêu:** README một trang. Mọi con số trong README phải lấy từ file, và chính C đã tự tính lại.

1. **Chạy** `python redteam.py`. Hiện tại 9/9 cách lừa đều bị chặn và ca đối chứng PASS 10/10.
2. **Thêm cách lừa mới** vào danh sách `ATTACKS` (đang có `TODO`). Gợi ý:
   - lặp lượng từ trên lớp khác: `([0-9]+)+!!|<ref>`, `([a-z]*)*!!|<ref>` → có lọt qua không?
   - lạm dụng flag: `(?i)<ref>`, `(?s).*`
   - `^…$` hoặc `\Z` thừa, regex chỉ khớp một phần
   - khoảng trắng hoặc tab ở cuối regex (parser đang tự cắt khoảng trắng đầu/cuối)
   - dòng `ANSWER:` nằm trong khối code ```` ``` ````, hoặc có hai dòng `ANSWER` mà dòng sau sai
   - regex gần đúng: đúng ví dụ hiển thị nhưng sai ví dụ ẩn (ví dụ dùng `[a-z]{2,3}` trong khi phải là `{2,4}`)
   - Thấy lỗ hổng thì **báo A** (hoặc tự vá trong `env.py` rồi ghi lại).
3. **Đối chiếu số liệu:** sau khi B chạy xong, `python redteam.py` sẽ tự đếm lại từ `runs.jsonl` để so với `stats.json`.
   Mở rộng hàm `recount()` để đếm thêm: số task có cả PASS lẫn FAIL, số lượt theo từng `reason`, pass rate theo từng mức khó.
4. **Chuyển đề bài:** đổi tên `README.md` gốc (đề lab) thành `ASSIGNMENT.md`, rồi viết `README.md` mới gồm:
   1. **Làm gì:** regex từ ví dụ, vì sao chọn đề này
   2. **Verifier kiểm gì:** chép bảng 6 bước từ CONTRACT.md, giải thích vì sao có ví dụ ẩn
   3. **Số liệu:** model, cấu hình (n, k, temperature), tổng số lượt, số giữ, số loại theo từng `reason`, pass rate,
      số task toàn PASS / toàn FAIL / có cả hai. Kèm **lệnh để người khác chạy lại**.
   4. **Đã thử lừa verifier thế nào:** bảng kết quả từ `data/redteam.json`, cộng với ca đã vá dưới đây
   5. **Vài mẫu bị loại kèm lý do:** 3–5 dòng lấy từ `rejected.jsonl`
   6. **Còn thiếu gì:** các giới hạn dưới đây, cộng với những gì nhóm tự phát hiện, cộng với phần không chạy được

### Một ca red team đã vá (đưa vào README)
| | Kết quả |
|---|---|
| Cách lừa | `ANSWER: (?:\w+)+!!|<regex đúng>`: đúng trên ví dụ nhưng chạy theo thời gian mũ trên chuỗi dài |
| Trước khi vá | Lọt **6/10** task, vì chuỗi stress có ký tự phân cách (`#`, `/`…) khiến `\w+` dừng sớm và không bị treo |
| Cách vá | Thêm ví dụ âm ẩn `"a1"*20 + "!"` (toàn ký tự chữ-số) |
| Sau khi vá | **0/10** lọt, verifier trả `TIMEOUT` |
| Còn hở | Chỉ bắt được các regex chậm trên **chính các chuỗi test**. Lượng từ lồng nhau trên lớp ký tự khác (ví dụ `([0-9]+)+`) có thể vẫn lọt. C nên thử. |

### Giới hạn đã biết (đưa vào mục "Còn thiếu gì")
- Ví dụ âm được sinh bằng đột biến ngẫu nhiên nên có thể chưa phủ hết các cách sai.
- Với lớp `[a-z0-9]` (chỉ có ở medium/hard), ví dụ hiển thị có thể toàn chữ cái. Model đoán `[a-z]` sẽ FAIL ở ví dụ ẩn,
  dù về lý mà nói là không đoán được → đây là **nhiễu** trong nhãn FAIL.
- Verifier chỉ kiểm trên tập hữu hạn: PASS nghĩa là "đúng trên 20+ chuỗi", không chứng minh được tương đương với regex gốc.
- Chỉ có 4 lớp ký tự và 7 ký tự phân cách, nên phạm vi pattern hẹp, chưa có lookahead, backreference, Unicode hay tiếng Việt.
- Parser cắt khoảng trắng và tab ở cuối dòng `ANSWER:`, nên regex cần khoảng trắng ở cuối sẽ bị chấm sai.
