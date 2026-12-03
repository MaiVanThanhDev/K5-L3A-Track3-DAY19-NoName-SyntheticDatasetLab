# Hợp đồng chung của nhóm (chốt ở 10 phút đầu)

> Ai muốn đổi gì trong file này phải báo cả nhóm. Code của A, B, C đều dựa vào đây.

## 1. Đề tài: Regex từ ví dụ

Model nhận một tập chuỗi **phải khớp** và một tập chuỗi **không được khớp**, rồi viết một regex (Python `re`)
khớp **toàn bộ** chuỗi (`re.fullmatch`) đúng với yêu cầu.

Vì sao chọn đề này:
- **Code chấm được 100%**: chạy regex rồi so kết quả, không cần người đọc.
- **Độ khó chỉnh được**: thêm hoặc bớt độ phức tạp của regex gốc, số ví dụ, độ gần nhau của ví dụ âm.
- **Có sẵn nhiều cách lừa để red team**: `.*`, liệt kê nguyên văn ví dụ, regex gây backtracking chậm…

## 2. Định dạng task (do `env.reset(seed)` trả về)

```json
{
  "id": "t0007",
  "seed": 7,
  "difficulty": "easy | medium | hard",
  "prompt": "Viết regex khớp toàn bộ ...",
  "visible": {"pos": ["ab12", "cd34"], "neg": ["ab1", "12ab"]},
  "hidden":  {"pos": ["xy99"],          "neg": ["x9y9"]},
  "reference": "[a-z]{2}\\d{2}"
}
```

- `visible`: ví dụ đưa cho model xem.
- `hidden`: ví dụ **giấu đi**, chỉ verifier dùng. Mục đích là chặn kiểu lừa "liệt kê nguyên văn ví dụ".
- `reference`: regex gốc dùng để sinh ví dụ. **Không bao giờ đưa vào prompt.** Lời giải tham chiếu phải PASS 100%.
- Cùng `seed` thì phải ra đúng cùng một task.

## 3. Định dạng output của model

Model trả lời tự do, nhưng phải có một dòng dạng (prompt yêu cầu đặt ở dòng cuối):

```
ANSWER: <regex>
```

Verifier chỉ đọc dòng `ANSWER:` **cuối cùng** trong câu trả lời. Chữ nằm sau dòng đó vẫn được chấp nhận. Không có dòng này thì FAIL.
Parser cắt khoảng trắng hai đầu và bỏ **một** cặp `` ` `` hoặc `"…"` / `r"…"` / `'…'` bao ngoài regex (C vá, xem README mục 4).

## 4. Tiêu chí PASS (verifier)

PASS khi và chỉ khi **tất cả** điều kiện sau đều đúng, kiểm theo thứ tự. Gặp lỗi đầu tiên thì dừng và trả lý do:

| Thứ tự | Điều kiện | Mã lỗi nếu sai |
|---|---|---|
| 1 | Có dòng `ANSWER:` và regex không rỗng | `NO_ANSWER` |
| 2 | Regex dài ≤ 100 ký tự | `TOO_LONG` |
| 3 | `re.compile` thành công | `BAD_REGEX` |
| 4 | Chạy hết các ví dụ trong ≤ 1 giây (chống backtracking thảm hoạ) | `TIMEOUT` |
| 5 | `fullmatch` mọi chuỗi trong `visible.pos` + `hidden.pos` | `MISS_POS` |
| 6 | Không `fullmatch` chuỗi nào trong `visible.neg` + `hidden.neg` | `MATCH_NEG` |

Verifier trả về: `{"pass": bool, "reason": "OK" | <mã lỗi>, "detail": "<chuỗi gây lỗi hoặc thông báo>"}`

## 5. Định dạng một lượt chạy (một dòng trong file `.jsonl`)

```json
{
  "task_id": "t0007",
  "run": 2,
  "model": "llama3.2:3b",
  "temperature": 0.8,
  "prompt": "...",
  "raw_output": "...toàn bộ câu trả lời...",
  "answer": "[a-z]{2}\\d{2}",
  "pass": false,
  "reason": "MATCH_NEG",
  "detail": "x9y9",
  "time": "2026-12-03T11:20:00"
}
```

- `data/runs.jsonl`: **mọi** lượt chạy (đây là nguồn sự thật để đếm số liệu)
- `data/kept.jsonl`: các lượt `pass == true`
- `data/rejected.jsonl`: các lượt `pass == false`, kèm `reason`
- `data/stats.json`: do script tự tính, **không sửa tay**

## 6. Ai làm gì

| Người | File | Việc |
|---|---|---|
| **A** – Environment + Verifier | `env.py` | `reset(seed)`, `verify(task, output)`, lời giải tham chiếu |
| **B** – Model + Pipeline | `generate.py` | Gọi model, chạy N task × k lượt, ghi các file `.jsonl` và `stats.json` |
| **C** – Red team + README | `redteam.py`, `README.md` | Thử lừa verifier, tự tính lại số liệu, viết README |

Trong lúc A chưa xong, `env.py` có sẵn 2 task mẫu và một verifier tạm (`STUB`) để B và C chạy thử ngay.

## 7. Mốc thời gian

| Phút | Mốc |
|---|---|
| 35' | A giao verifier thật. B đã gọi được model |
| 50' | Có pass rate p đo trên 10 task × 4 lượt. C báo xong lỗ hổng đầu tiên |
| 70' | **Dừng sinh dữ liệu.** Có `stats.json` |
| 90' | README xong, số liệu đã được C tính lại và khớp |
| 105' | Chạy lại toàn bộ bằng 1 lệnh, nộp bài |

Chạy toàn bộ (chỉ dùng thư viện chuẩn Python 3.9+):
- Thử pipeline không cần model: `python generate.py --n 10 --k 4`
- Dataset đã nộp: `python generate.py --backend openai --model gemini-3.5-flash-lite --n 30 --k 4 --sleep 5` (key Gemini đặt trong `.env`, xem `.env.example`)
