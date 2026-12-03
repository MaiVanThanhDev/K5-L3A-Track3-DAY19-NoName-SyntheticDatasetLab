# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm: `NoName`
- Lớp: `L3A`
- Nơi nộp: repo https://github.com/MaiVanThanhDev/K5-L3A-Track3-DAY19-NoName-SyntheticDatasetLab (báo cáo chính: [README.md](README.md))
- Task nhóm chọn: **Regex từ ví dụ**: model nhận các chuỗi phải khớp và không được khớp, rồi viết regex Python (`re.fullmatch`). Verifier chấm trên cả ví dụ hiển thị lẫn ví dụ ẩn.

## Thành viên

| STT | Họ và tên       | MSSV        | Vai |
| --: | --------------- | ----------- | --- |
|   1 | Mai Văn Thanh   | 2A202603696 | Leader · **Environment + Verifier** (A) |
|   2 | Lê Quang Trường | 2A202603663 | **Dataset**: model, sinh, chấm, lọc (B) |
|   3 | Lục Tuấn Anh    | 2A202603634 | **Red team verifier + README** (C) |

Phân vai và định dạng chung được chốt trong [CONTRACT.md](CONTRACT.md).

## Cá nhân

## MaiVanThanh-2A202603696

### Phần việc phụ trách

Phần 1 (environment + verifier) và khung chung của nhóm: [env.py](env.py), [CONTRACT.md](CONTRACT.md), khung đầu tiên của [generate.py](generate.py) và [redteam.py](redteam.py).

### Đóng góp cụ thể

- **Hợp đồng nhóm:** chọn đề, chốt định dạng task, định dạng output (`ANSWER: <regex>` ở dòng cuối), bảng 6 bước PASS/FAIL, định dạng `.jsonl` và phân vai.
- **Environment (`reset(seed)`, `step`):** sinh task từ mô tả pattern theo seed (cùng seed thì ra cùng task), 3 mức easy/medium/hard xoay vòng theo `seed % 3`. Ví dụ hiển thị luôn có chuỗi ngắn nhất, chuỗi dài nhất và đủ mọi nhánh alt. Ví dụ âm là chuỗi đột biến "gần đúng". Có **ví dụ ẩn** để chặn kiểu liệt kê nguyên văn ví dụ.
- **Verifier:** kiểm `NO_ANSWER` → `TOO_LONG` → `BAD_REGEX` → `TIMEOUT` (chạy regex trong process con, quá 1 giây thì giết) → `MISS_POS` → `MATCH_NEG`.
- **Ca đã thử lừa:** `ANSWER: (?:\w+)+!!|<regex đúng>` (đúng trên ví dụ nhưng chạy theo hàm mũ) lọt **6/10** task, vì chuỗi stress có ký tự phân cách làm `\w+` dừng sớm. Vá bằng cách thêm ví dụ âm ẩn `"a1"*20 + "!"`, sau đó lọt **0/10** (`TIMEOUT`). Cách liệt kê nguyên văn ví dụ dương lọt 0/60.
- Dùng Claude Code (AI coding assistant) để viết code environment, verifier và khung code. Đã ghi trong README.

### Bằng chứng

- Commit `df7e845` (env.py, CONTRACT.md, khung generate.py và redteam.py).
- Chạy lại: `python env.py` sẽ in ra: lời giải tham chiếu PASS 60/60, cùng seed ra cùng task, liệt kê nguyên văn ví dụ PASS 0/60, regex backtracking → `TIMEOUT`.

## LeQuangTruong-2A202603663

### Phần việc phụ trách

Phần 2 (sinh, chấm, lọc): [generate.py](generate.py) (thêm `--sleep`, đọc `.env`, gọi Gemini), [.env.example](.env.example), dữ liệu trong [data/](data/) và [data/archive/](data/archive/README.md).

### Đóng góp cụ thể

- Chọn model: thử Ollama local `qwen2.5` 1.5b/3b (0/36 ở pilot), rồi chuyển sang `gemini-3.5-flash-lite` qua Gemini API free tier (endpoint tương thích OpenAI).
- Pilot: không nghỉ giữa các lượt thì 18/36 lượt bị lỗi HTTP 429. Thêm `--sleep 5` thì hết lỗi, p = 19/36 = 0.53. Cả hai lần chạy được lưu ở `data/archive/`.
- Dataset chính thức: 30 task × 4 lượt = **120 lượt**, giữ **50**, loại **70** (`MATCH_NEG` 48, `MISS_POS` 22). p = **0.417**. Theo task: 9 toàn PASS, 13 toàn FAIL, 8 có cả PASS lẫn FAIL.
- Lý do loại chủ yếu: model nới rộng regex quá mức (ví dụ `+` thay cho `{1,3}`, `*` thay cho `+`), nên bị ví dụ âm ẩn bắt.
- Dùng Claude Code (AI coding assistant) để viết phần `--sleep`, đọc `.env` và gọi Gemini trong `generate.py`. Số liệu đều do script tính, không sửa tay. Đã ghi trong README.

### Bằng chứng

- Commit `63e92f9`.
- Cấu hình nằm trong `data/stats.json`, log từng lượt ở `data/generate.log`.
- Sinh lại: `python generate.py --backend openai --model gemini-3.5-flash-lite --n 30 --k 4 --sleep 5` (cần key trong `.env`).

## LucTuanAnh-2A202603634

### Phần việc phụ trách

Red team verifier, các bản vá trong verifier, đếm lại số liệu và README: [redteam.py](redteam.py), [compare_patch.py](compare_patch.py), các bản vá trong [env.py](env.py), [README.md](README.md), [ASSIGNMENT.md](ASSIGNMENT.md).

### Đóng góp cụ thể

- **38 cách thử** trong `redteam.py`, mỗi cách chạy trên 30 seed. Mỗi cách có kỳ vọng FAIL (thử *lỗ hổng*), PASS (thử *chấm oan*) hoặc INFO.
- **Lỗ hổng tìm ra và đã vá:**
  - `([0-9]+)+!!|…` lọt **30/30** → 0/30. Vá bằng chuỗi stress riêng cho từng lớp ký tự.
  - `(?i)<regex gốc>` lọt 3/30. Nới lượng từ `{n}` lọt 3/26 và 7/26. `[a-z]`→`[a-zA-Z]` lọt 4/26. Vá bằng ví dụ âm "ở biên" sinh từ cấu trúc regex gốc.
  - Đáp án bọc trong backtick hoặc `r"…"` bị **chấm oan** 0/30 PASS → 30/30. Vá parser.
- **Red team vòng 2** trên seed 100–399 (chưa dùng khi vá): tìm thêm `[a-z]`→`[a-z0-9]` lọt 127/171 và `+`→`*` lọt 84/100, rồi vá về 0. `compare_patch.py` xác nhận 300/300 task giữ nguyên prompt và ví dụ hiển thị.
- **Đếm lại độc lập** từ `runs.jsonl`: khớp mọi chỉ số trong `stats.json`. Chấm lại 120 output bằng verifier mới: 0 lượt đổi kết quả. Verifier trước khi vá sẽ chấm PASS sai 19 lượt.
- Thử `qwen2.5:7b` local: được 3/60, lưu ở `data/archive/qwen2.5-7b_run_by_C/`.
- Dùng Claude Code để viết code red team, các bản vá và bản nháp README. Đã ghi trong README.

### Bằng chứng

- Commit `0c69a88`, `d74f8d9`.
- Chạy lại: `python redteam.py --recount --rescore` (không cần key) và `python compare_patch.py`. Kết quả nằm ở `data/redteam.json`, `data/redteam_before_patch.json`, `data/recount.json`, `data/compare_patch.json`.
