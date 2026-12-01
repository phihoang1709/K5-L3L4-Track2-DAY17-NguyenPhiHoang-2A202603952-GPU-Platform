# Báo cáo cá nhân · Lab 17

> Đổi tên file theo `MSSV_HoTen.md`, điền thông tin thật và thay các đoạn hướng dẫn bên dưới bằng phần trình bày của bạn. Không dùng AI viết báo cáo thay mình. Các link có sẵn trỏ đến nơi bạn sẽ tạo bằng chứng; kiểm tra lại trước khi nộp.

## 1. Thông tin học viên

- Họ và tên: Nguyễn Phi Hoàng
- MSSV: 2A202603952
- Lớp: Track2 H202
- Email: 26ai.hoangnp2@vinuni.edu.vn
- Link repo bài nộp: https://github.com/phihoang1709/K5-L3L4-Track2-DAY17-NguyenPhiHoang-2A202603952-GPU-Platform.git
- Ngày học Day17 theo lịch lớp: 01/12/2026
 Kaggle notebook, GPU **Tesla T4**, driver 580.178.04, CUDA 13.0,
  torch 2.11.0+cu130, Python 3.13.16 (`results/env.json`).
- Môi trường S2/S3: Windows, Python 3.15.2, CPU 8 core (`results/local.json`).
- Nguồn S1: T4 2x

## 2. Tóm tắt cách làm

- CP1: tạo student.txt trước khi đo; check local đạt (spawn, IO server); check env trên GPU.
- S1: clone repo cá nhân trên Kaggle; đo baseline TRƯỚC khi sửa (`bench_baseline.json`:
  690 train / 1703 infer img/s); profile cho thấy chờ dữ liệu 5.9 ms vs tính 16.2 ms
  mỗi step; chạy 6 vòng tối ưu, mỗi vòng đúng 1 thay đổi + guard loss/agreement;
  tag tốt nhất `chlast` export vào `results/s1.json` (5022 img/s, p95 12.54 ms, T_cold 0.37 s).
- S2: điền predictions.yaml (n_workers=4) + commit TRƯỚC matrix (commit ca406f9);
  sửa demo_spawn (main-guard), executors (hàm pickle-được thay lambda, run_async với
  semaphore), shard (sha256 + full-id key); matrix 12/12; scale 1,2,4,8 → fit Amdahl
  s=0.131; viết policy_queue (sustain + drain theo cold_s); autoscale hai policy với
  T_cold thật từ s1.json; export s2.json sau cùng.
- S3: chọn app LogiX-VN parcel classification (tái dùng ResNet-18 của S1); giả định
  λ=500 rps, SLO 200 ms, T4 $0.35/h; tính 2 tầng; 3 manifest; 19/19 checks.
- Tổng: `python run.py grade` → **67/67 scripted**; status 14/14; FROZEN 15 file intact.

## 3. Kết quả và bằng chứng

- S1: bench_*.json 7 tag (baseline, workers, syncfix, batch256, amp, chlast, compile);
  profile_baseline/workers_summary; commit từng tag 037ab78 → 70605a9 (sha commit khớp
  sha trong từng bench JSON — bằng chứng code-tương-ứng-số-đo).
- S2: predictions.yaml + commit ca406f9 (trước matrix.json); matrix.json 12/12;
  scale_w1_processes.json; shard.json (0 trùng/mất, imbalance 1.03);
  autoscale_cpu_sim.json (p95 146 s) vs autoscale_queue_sim.json (p95 2.0 s).
- S3: design.yaml, DESIGN.md, manifests/ 3 file; results/s1.json + s2.json đối chiếu.


## 4. Quyết định kỹ thuật

1. **1703 → 5022 img/s (2.95×)**: đo bench_baseline vs bench_chlast trên cùng T4;
   đơn vị ảnh/giây, batch 256. Đổi điều kiện: nếu SLO 200 ms thì p95 12.54 ms vẫn dư dả.
2. **cold 0.4 → 14.7 s (×37) của torch.compile**: đo bench_compile; vì đó serving không
   lấy compile — cold start là chi phí phải trả mỗi lần scale pod.
3. **Amdahl s = 0.131**: fit từ scale_w1_processes.json (S(8)=3.95); 13.1% phần tuần tự
   = spawn + pickle + gom kết quả của W1.
4. **policy queue 2.0 s vs cpu 146 s p95 wait**: replay cùng trace, cùng T_cold=0.37 s
   từ s1.json của chính mình; worker IO-bound 100% bận chỉ dùng ~15% CPU → HPA theo
   CPU không bao giờ vượt target 60%.
5. **replicas GPU = ⌈500/(5022×0.7)⌉ = 1 (+1 N+1)**: từ λ=500 tự chọn + X_gpu đo được.
   Đổi λ ×3 → queue dài, KEDA floor 2 + headroom λ·T_cold = 500×0.37 ≈ 185 request.

## 5. Khó khăn và cách xử lý

- Colab web: đo xong baseline thì VM bị tái cấp phát → mất toàn bộ results trên VM;
  bài học: đẩy bằng chứng về repo Windows ngay sau mỗi vòng.
- %%writefile cell magic liên tục lỗi (CWD reset về /content, host không resolve);
  notebook cell-magic khó dùng với người quen terminal.
- Colab free hết GPU quota buổi chiều (picker chỉ còn CPU) → chuyển sang Kaggle:
  ban đầu clone fail "Could not resolve host: github.com" vì Kaggle tắt Internet
  mặc định → bật Internet trong Settings mới chạy được.
- Lỗi tự động hóa của chính agent (khai báo trung thực): run_s1.sh truyền BATCH=256
  vào vòng workers/syncfix → vòng 1 gộp 2 yếu tố thay vì 1; đã fix commit 12db3b2 và
  khai rõ trong OPTIMISE.md.
- policy_queue: bản đầu (backlog/1-interval) fail 3/6 reference ở cold=10 → đo nhiều
  variant, chốt sustain + drain(2×cold_s) đạt 6/6 — ví dụ "đo trước, sửa sau" cả trong
  việc viết policy.

## 6. Tự đánh giá

- Giải thích khái niệm (GIL, spawn/pickle, AMP, tensor core, Amdahl, KEDA, cache...).
- Gợi ý code TRONG PHẠM VI FILE ĐƯỢC PHÉP SỬA (executors, demo_spawn, shard,
  policy_queue) theo bằng chứng lỗi thật; hướng dẫn pipeline S1 từng tag —
  bạn xem diff, bạn chạy lệnh đo chính thức, số đo do lệnh của lab sinh ra, không AI bịa.
- Dựng script tự động hóa đo S1 (s1_variants/) + replay commit từng tag khớp sha.
- Điền SỐ ĐO vào khung bảng phân tích (OPTIMISE/FINDINGS/DESIGN); phần lý do bằng
  lời là phần học viên tự viết.
- Tính sizing S3 từ giả định HỌC VIÊN chọn (λ=500, SLO 200 ms, $0.35/h).
- Học viên TỰ làm: mọi lệnh đo trên GPU, predictions.yaml (9 con số + lý do, commit
  trước matrix), chọn giả định S3, phần chữ phân tích + báo cáo.

## 7. Tài liệu tham khảo

- CP1 ✓ (env.json, local.json, student.txt trước khi đo).
- CP2 ✓ script 25/25 (số đo thật, ≥3 vòng hợp lệ, 1 vòng không giúp ích: syncfix + compile).
  Lưu ý: vòng workers gộp 2 yếu tố do lỗi script (đã khai báo) — nêu rõ ở đây.
- CP3 ✓ predictions đúng lịch (sai số w2/threads dự đoán 1.5 đo 3.91× — giải thích được
  tại sao: hashlib nhả GIL với block lớn hơn dự kiến), matrix 12/12, Amdahl s=0.131.
- CP4 ✓ shard 0/0/1.03; policy_queue thắng reference 6/6.
- CP5 ✓ 19/19 checks; LƯU Ý: phần chữ J trong các file phân tích còn trống —
  tự khai rõ trong tự đánh giá, đừng giấu.
- Điểm ước tính 67/67 là phần SCRIPT công khai; điểm TA (33) chưa chấm và phụ thuộc
  phần chữ + vấn đáp (nếu lớp có).
