# FINDINGS · S2 — dự đoán vs đo · Amdahl · so sánh policy

> Bằng chứng: `submission/s2/predictions.yaml` (commit trước matrix), `results/s2/matrix.json`,
> `results/s2/scale_w1_processes.json`, `results/s2/autoscale_*_sim.json`, `results/s2.json`.

## 1 · Dự đoán của tôi so với số đo

n_workers tôi chọn: *(điền — và lý do chọn con số này từ `check local` gợi ý)*

| Ô | Dự đoán | Đo được | Sai vì sao |
|---|---|---|---|
| w1/threads    | *(điền)* | *(điền sau matrix)* | ... |
| w1/processes  | *(điền)* | *(điền sau matrix)* | ... |
| w1/async      | *(điền)* | *(điền sau matrix)* | ... |
| w2/threads    | *(điền)* | *(điền sau matrix)* | ... |
| w2/processes  | *(điền)* | *(điền sau matrix)* | ... |
| w2/async      | *(điền)* | *(điền sau matrix)* | ... |
| w3/threads    | *(điền)* | *(điền sau matrix)* | ... |
| w3/processes  | *(điền)* | *(điền sau matrix)* | ... |
| w3/async      | *(điền)* | *(điền sau matrix)* | ... |

*(Với mỗi ô đoán sai: giải thích tại sao dự đoán lệch — GIL giữ/nhả, spawn+pickle overhead, chi phí context switch...)*

## 2 · Amdahl từ đường scaling w1/processes

Đo trên máy tôi (`scale_w1_processes.json`, n = 1,2,4,8):

| n | giây | S(n) đo | S(n) Amdahl fit |
|---|---|---|---|
| 1 | 3.87 | 1.00 | 1.00 |
| 2 | 2.18 | 1.78 | 1.77 |
| 4 | 1.28 | 3.01 | 2.87 |
| 8 | 0.98 | 3.95 | 4.17 |

Fit `S(n) = 1/(s + (1−s)/n)` cho **s = 0.131** — phần tuần tự chiếm **13.1%** công việc W1 trên máy tôi.

Điều này nói gì về phần không song song được: *(bạn viết — phần đó là gì trong thí nghiệm W1:
pickle task sang process con, vòng đời spawn, gom kết quả...? Nếu s tăng gấp đôi thì S(8) còn bao nhiêu?)*

...

## 3 · Policy A (cpu) vs policy B (queue) — số của lần chạy của tôi

Cùng trace, cùng T_cold = 0.37 s (lấy từ `results/s1.json` của tôi):

| Chỉ số | cpu (kiểu HPA) | queue (của tôi) |
|---|---|---|
| p95 wait khách | **146.0 s** | **2.0 s** |
| worker-seconds | 229 | 385 |
| scale changes | 0 | *(điền từ autoscale_queue_sim.json)* |

- Vì sao CPU policy không phản ứng: *(bạn viết — worker IO-bound 100% bận chỉ dùng ~15% CPU, không bao giờ vượt target 60% của HPA)*

...
- Queue policy tính gì để scale: *(bạn viết — sustain ⌈rate/capacity⌉ + drain backlog trên horizon max(10s, 2×cold_s), đếm worker đang starting đúng một lần, cooldown scale-down 15s)*

...
- Đánh đổi tôi chấp nhận: tốn thêm worker-seconds (385 vs 229) để đổi p95 chờ 146 s → 2 s. *(bạn viết: với SLO 2 s thì cái nào đáng?)*

...
