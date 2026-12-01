# OPTIMISE · mỗi tag: nút thắt mình thấy → mình đổi gì → số trước/sau → vì sao

> Bằng chứng: `results/s1/bench_<tag>.json` + `profile_<tag>_summary.json`, commit git ứng từng tag.
> Số đo thật trên Tesla T4 (Kaggle), cùng một phiên chạy `bash s1_variants/run_s1.sh`.

## Baseline (mốc)

- Số: **train 690 img/s · infer 1703 img/s · p95 4.3 ms · cold 0.2 s · agreement 1.000**
- Profile mỗi step: **chờ dữ liệu 5.9 ms · tính 16.2 ms**; profiler thấy GEMM chạy `volta_sgemm` = CUDA core fp32.
- Nút thắt tôi thấy: *(bạn viết — dựa vào hai dòng profile trên)*

...

## tag `workers` — DataLoader 2 worker + pin_memory + persistent

- Nút thắt: batch kế tiếp chuẩn bị tuần tự trên CPU trong cùng process (NUM_WORKERS=0).
- Đổi: loader dùng 2 worker process + pinned memory + persistent_workers.
- Số: train 690 → **2038 img/s (2.95×)** · infer 1703 → 2477 · profile **chờ dữ liệu 5.9 → 0.3 ms**.
- **Khai báo trung thực:** do lỗi script tự động, vòng này chạy với `BATCH_SIZE=256` thay vì 16
  (lỗi đã sửa ở commit `12db3b2`, cấu hình thật ghi trong `bench_workers.json` → config).
  So với baseline vòng này gộp 2 yếu tố (loader + train batch); nút thắt data được chứng minh
  **độc lập** bằng profile, các vòng sau mỗi vòng đúng MỘT thay đổi so với vòng trước.
- Vì sao nó nhanh lên: *(bạn viết)*

...

## tag `syncfix` — bỏ `.item()` mỗi step

- Đổi: giữ loss là tensor trên GPU, `torch.stack(...).tolist()` MỘT lần cuối epoch; `.item()` chỉ còn khi in log mỗi 100 step.
- Số: train 2038 → **2035 img/s (≈0%)** · infer 2470 (≈0%).
- Vì sao KHÔNG giúp: *(bạn viết — gợi ý: khi loader đã chồng lấn, GPU có việc làm trong lúc CPU đợi; sync từng step không còn nằm trên đường tới)*

...

## tag `batch256` — INFER_BATCH 16 → 256

- Số: infer 2470 → **4412 img/s (1.79×)** · train giữ nguyên (batch 256 từ vòng trước) · **p95 6.4 → 27.4 ms**.
- Trade-off: *(bạn viết — throughput tăng nhưng p95 mỗi batch tăng; với SLO 200 ms ở ③ chọn batch bao nhiêu?)*

...

## tag `amp` — autocast fp16 + GradScaler

- Đổi: train + infer chạy fp16 (T4 có tensor core fp16; bf16 không có trên sm_75).
- Số: train 1977 → **3074 (1.56×)** · infer 4412 → **5020 (2.95× so baseline)** · agreement 1.000 → **0.999** (guard ≥0.98 đạt) · loss 2.03 ≤ guard.
- Vì sao: *(bạn viết — tensor core fp16 ~2× flops của fp32 trên T4)*

...

## tag `chlast` — channels_last (NHWC)

- Số: train 3074 → **3329** · infer 5020 → **5022** · p95 10.2 → 12.5 ms · cold 0.4 s.
- Nhận xét: *(bạn viết — gần như không thêm gì cho infer, train +8%; chỉ có lợi khi đã fp16)*

...

## tag `compile` — torch.compile (bước KHÔNG đáng giá)

- Số: train 3329 → 3369 (+1%) · **infer 5022 → 4576 (GIẢM)** · **cold 0.4 → 14.7 s (×37)**.
- Vì sao tôi loại nó cho serving: *(bạn viết — đây là thay đổi không giúp ích bắt buộc của lab:
  cold start gấp ~40 lần để đổi lấy throughput KHÔNG tăng; con số cold này chính là T_cold mà ②/③ bàn)*

...

## Chốt

- Tag export: **`chlast`** → `results/s1.json`: **X_gpu 5022 img/s · p95 12.54 ms · T_cold 0.37 s**.
- Nếu chỉ được sửa MỘT thứ: *(bạn viết, dựa trên profile baseline — và nói vì sao)*

...
