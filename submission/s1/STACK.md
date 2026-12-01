# STACK · từ phần cứng đến framework của máy đo (điền từ `results/env.json` của tôi)

## Chuỗi stack máy tôi (Tesla T4 · Kaggle GPU session)

```
[Hardware]     Tesla T4 · 15360 MiB · compute capability 7.5 (sm_75)
                 → 2560 CUDA cores, có tensor core fp16, KHÔNG có bf16
[Driver]       NVIDIA 580.178.04   (nvidia-smi hiển thị CUDA Version: 13.0)
[CUDA runtime] 13.0 — nhúng sẵn trong wheel PyTorch (không cài riêng)
[cuDNN]        9.27.0
[Framework]    PyTorch 2.11.0+cu130 · torchvision
[Python]       3.13.16 · Linux 6.18.55 x86_64 · 4 vCPU
[Code]         lab/s1/pipeline.py — ResNet-18, input 64×64, fp32 → fp16 (tag amp/chlast)
```

Nguồn: `results/env.json` (sinh bởi `python run.py check env` ngay trước khi đo baseline).

## Câu 1 · Wheel PyTorch build cho CUDA mới hơn mức driver hỗ trợ

*(Gợi ý đọc hiểu — trả lời bằng lời của bạn ở dưới)*: lỗi nằm ở tầng nào — Python, framework hay driver↔runtime? Tên lỗi là gì, xuất hiện ở lệnh nào?

**Trả lời của tôi:**

...

## Câu 2 · Image chỉ build cho `sm_90` chạy trên GPU của tôi (T4, sm_75) thì sao?

*(Gợi ý đọc hiểu — SASS vs PTX, JIT một chiều từ arch thấp lên cao)*

**Trả lời của tôi:**

...

## Vấn đáp chốt

- Con số tôi phải giải thích được: baseline 690/1703 img/s → chlast 3329/5022 img/s; cold 0.4s (thường) vs 14.7s (compile); p95 12.54ms ở tag export.
