# Các lần chạy trước (giữ nguyên, không sửa tay)

Dataset chính thức nằm ở `data/` (thư mục cha). Các thư mục dưới đây là những lần chạy trước. Nhóm giữ lại để người đọc kiểm được quá trình chọn model.
Số liệu trong mọi file ở đây đều do `generate.py` ghi ra, không ai sửa tay.

| Thư mục | Model | Cấu hình | Verifier | Kết quả (`stats.json`) | Vì sao không dùng |
|---|---|---|---|---|---|
| `qwen2.5-7b_run_by_C/` | `qwen2.5:7b` (Ollama, local) | 15 task × 4 lượt, temp 0.8 | `env.py` sau khi vá (commit `0c69a88`) | 3/60 PASS, p = 0.05, 1 task có cả PASS lẫn FAIL | p quá thấp so với vùng 0.3–0.7 |
| `pilot_gemini_nosleep_oldenv/` | `gemini-3.5-flash-lite` (Gemini API, free tier) | 9 task × 4 lượt, temp 0.8, không nghỉ | `env.py` trước khi vá (commit `df7e845`) | 9/36 PASS, **18/36 `MODEL_ERROR`** (HTTP 429) | gọi quá nhanh, vượt giới hạn free tier |
| `pilot_gemini_sleep5_oldenv/` | `gemini-3.5-flash-lite` | 9 task × 4 lượt, temp 0.8, `--sleep 5` | `env.py` trước khi vá (commit `df7e845`) | 19/36 PASS, p = 0.53, 5 task có cả PASS lẫn FAIL, 0 lỗi 429 | pilot đo p. Verifier sau đó đã được vá nên phải chạy lại |

Ngoài ra, B còn chạy thử pilot 9 × 4 với Ollama `qwen2.5:1.5b` và `qwen2.5:3b` trên `env.py` trước khi vá: cả hai được **0/36 PASS**.
Thư mục của hai lần này đã bị xoá khi dọn máy nên không còn file để kiểm. Nhóm chỉ ghi lại ở đây cho đầy đủ.
