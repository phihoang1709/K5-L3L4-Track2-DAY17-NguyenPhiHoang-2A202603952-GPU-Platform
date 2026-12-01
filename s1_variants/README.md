# s1_variants — S1 measurement automation

Bộ tiện ích chạy đúng chuỗi lệnh chính thức của lab trên máy GPU (Colab VM
qua VS Code extension hoặc notebook), mỗi vòng đúng MỘT thay đổi trong
`lab/s1/pipeline.py` (file được phép sửa):

| Tag | Thay đổi |
|---|---|
| baseline | không đổi (đo mốc) |
| workers | DataLoader: 2 worker + pin_memory + persistent |
| syncfix | bỏ `.item()` mỗi step, một sync cuối epoch |
| batch256 | BATCH_SIZE/INFER_BATCH 16 → 256 (fallback: batch128) |
| amp | autocast fp16 + GradScaler (T4 tensor core) |
| chlast | channels_last (NHWC) cho fp16 |
| compile | torch.compile — demo cold start (bước "không đáng giá") |

## Chạy trên máy GPU (một lệnh)

```bash
git clone <repo-ca-nhan> lab17 && cd lab17
bash s1_variants/run_s1.sh
```

Script đo baseline trước, mỗi vòng in guard (loss ≤ 1.15×baseline,
agreement ≥ 0.98), tự fallback batch256→128 nếu guard loss fail, in report,
export tag tốt nhất vào `results/s1.json` và zip bằng chứng vào
`/content/results_s1.zip`.

Chạy **một lần mỗi VM mới**; script tự giữ baseline nếu đã đo. Kết quả zip
mang về repo Windows, agent replay commit từng tag theo thứ tự đã đo.

## Dùng tay từng vòng (nếu muốn tự chạy từng bước)

```bash
bash s1_variants/apply.sh <tag> [BATCH_SIZE]
python run.py s1 bench --tag <tag>
python s1_variants/guard.py <tag>
```
