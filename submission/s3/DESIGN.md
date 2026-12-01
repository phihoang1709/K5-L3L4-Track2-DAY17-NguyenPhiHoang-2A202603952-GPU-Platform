# DESIGN · LogiX-VN parcel classification × 100

> *(DESIGN.md — khung 8 câu hỏi; số đã tính sẵn từ giả định tôi chọn + số đo ①② của tôi.
> Chữ "vì sao" ở mỗi phần là phần tôi tự viết, TA vấn đáp ngay tại đây.)*

## 1 · Ứng dụng và tải

- Ứng dụng: trạm phân loại kiện hàng LogiX-VN chụp ảnh mỗi kiện; model ResNet-18 (đúng workload ①) gán tuyến.
- 100× tải: 100 trạm thay vì 1 trạm.
- **λ peak = 500 rps** (giả định của tôi: 1 trạm ~5 kiện/s × 100), cao điểm = 3× trung bình.
- **SLO p95 = 200 ms** end-to-end.
- Vì sao tôi tin giả định này: *(bạn viết — nguồn 5 kiện/s từ đâu: quan sát băng chuyền? hợp đồng SLA trạm?)*

...

## 2 · Nút thắt

- Tầng GPU: **1 T4 đo được 5022 img/s ở batch 256** (`results/s1.json` — X_gpu) → 500 rps chỉ chiếm **10%** capacity một GPU ở ρ=0.7.
- Tầng preprocess: CPU thuần — đường scaling ② cho **Amdahl s = 0.131** (86.9% song song được) → thêm process gần như tuyến tính tới 8 worker.
- IO/queue: bài học ② — policy CPU để khách chờ **p95 146 s** vì worker IO-bound chỉ dùng 15% CPU; policy queue của tôi hạ còn **2.0 s**.

*(bạn viết câu chốt: hệ thống này bottleneck nằm ở đâu trước khi vỡ?)*

...

## 3 · Sizing (đầy đủ trong `design.yaml`, checker tính lại)

| Tầng | X (1 replica) | ρ | replicas peak | L = λW | cold start |
|---|---|---|---|---|---|
| preprocess | 2000 rps (từ ①: loader 2 worker sustaining >2000 img/s) | 0.7 | ⌈500/1400⌉ = **1** (min 2) | 5 | ~30 s pod |
| gpu-inference | 5021.9 rps (đo được, batch 256) | 0.7 | ⌈500/3515⌉ = **1** (min 2 = N+1) | 6.25 | ~60 s pod (T_cold tiến trình 0.37 s đo ở ①) |

Headroom cold start: burst làm queue dài; λ·T_cold = 500 × 0.37 ≈ **185 request** tích lũy trong 1 cold start tiến trình — queue hấp thụ; pod-level 60 s thì phải giữ N+1 + KEDA floor 2.
*(bạn viết: nếu 5 phút tới tải ×3 thì cái gì vỡ trước?)*

...

## 4 · Kiến trúc

```
[100 trạm camera] → API Gateway → Redis queue → preprocess (CPU, KEDA/queue)
                                   ↓ parcels-normalized
                            Redis queue → gpu-inference (T4, KEDA/queue-depth, batch 256) → kết quả → DB
Prometheus + DCGM exporter → alert/Grafana
```

- Tầng nào là Deployment: cả preprocess và gpu-inference (stateless, model load từ PVC).
- Scale theo tín hiệu nào: **queue-depth cho cả hai** qua KEDA — KHÔNG theo CPU cho tầng GPU (bài học ②).
- Vì sao không CPU: *(bạn viết, dẫn 146 s vs 2.0 s)*

...

## 5 · GPU

- T4 × 1/replia, dedicated (chưa cần time-slicing/MPS/MIG): 1 model duy nhất, utilization dự kiến ~10% ở λ=500 → *(bạn viết đánh đổi: dedicated vs chia sẻ khi sau này nhiều model dùng chung cụm — Kueue/quota)*

...

## 6 · Manifests (3 file trong `manifests/`)

- `gpu-inference.yaml` — Deployment + Service: GPU request nguyên số `nvidia.com/gpu: 1`, readinessProbe `/healthz` chỉ Ready sau khi model load.
- `keda-gpu-scaling.yaml` — ScaledObject: queue depth, floor 2, cooldown 300 s (đừng trả cold start vì scale-down vội — bài học ②).
- `preprocess.yaml` — Deployment + HPA theo CPU (tầng này CPU-bound THẬT, CPU là tín hiệu hợp lệ — khác với GPU tier).

*(bạn viết: tại sao hai tín hiệu scale khác nhau cho hai tầng?)*

...

## 7 · Khi nó hỏng (3 tình huống riêng của app — đủ trong design.yaml)

1. GPU pod CUDA/XID lỗi khi batch ảnh hỏng → DCGM metric + pod restart, KEDA giữ capacity.
2. Client gửi ảnh 4K nguyên (contract đổi) → preprocess queue tăng + p95 preprocess ×3 → scale + alert xác minh client.
3. Model drift khi loại kiện mới → shadow-eval 1% + PSI lệch → rollback blue-green, retrain.
*(bạn viết: mỗi cái phát hiện sớm nhờ metric nào, giảm tác động ra sao)*

...

## 8 · Chi phí

- T4 $0.35/h (giá minh họa GCP on-demand — *(bạn ghi lại nguồn bạn dùng)*).
- Min: 1 replica qua đêm = **24 GPU-h/ngày** ($8.4) · Peak: N+1 = 2 replica = **48 GPU-h/ngày** ($16.8).
- **$0.39 / 1.000 request** ở peak (2×$0.35/h ÷ 500 rps).
- Phương án rẻ hơn: *(bàn viết — ví dụ: scale-to-zero qua đêm + cold start 60 s chấp nhận được vì trạm đóng cửa; hoặc batch lớn hơn → đổi p95)*

...
