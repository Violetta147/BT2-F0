# BT2 — Ước lượng F0 tiếng nói bằng ACF, AMDF và cepstrum

Bài tập 2 môn Xử lý tiếng nói, phần thực hiện của **Trịnh Minh Đạt và Nguyễn Hữu Minh Quân**.
So sánh ba pipeline dùng khung 25 ms, bước dịch 10 ms, dải F0 70–400 Hz.

## Chạy nhanh

Cần Python 3.10 trở lên. Từ thư mục gốc dự án:

```powershell
python -m pip install -r requirements.txt
python f0_compare.py evaluate
```

Lệnh `evaluate` dùng ba mô hình đã lưu, chạy cả 4 train và 4 test,
xuất contour, CSV theo khung và bảng sai số trong `results/comparison`.
Không cần học lại hoặc tải dữ liệu. Trên Windows có thể dùng `CHAY_NGAY.bat`.

## Cấu trúc

```text
BT2_F0/
  f0_compare.py               Chương trình chính của bản ba thuật toán
  f0_methods.py               ACF, AMDF, real cepstrum và nội suy
  f0_project.py               Đọc WAV/LAB, chia khung, hàm dùng chung
  experiments_classifier.py   Đặc trưng, logistic và hậu xử lý
  f0_amdf.py                  Hàm tương thích và mô hình AMDF giai đoạn đầu
  evaluate_final.py           Đánh giá AMDF cũ, phục vụ notebook lịch sử
  data/                      WAV/LAB chính thức và nhãn thời gian cũ
  results/                   Mô hình, bảng điểm, contour và chẩn đoán
  presentation/              Một bản slide cuối; source/ chứa mã dựng slide
  docs/                      Kết quả, cách chạy, học và thuyết trình
  scripts/                   Xuất số liệu, chẩn đoán và đóng gói bài nộp
  tests/                     Kiểm tra thuật toán và cách tính điểm
  notebooks/legacy/          Hai notebook AMDF cũ, không phải bản ba thuật toán
  submission/                Hướng dẫn ghép bài nhóm và phần BT1 chờ bổ sung
```

Giữ các mô-đun Python ở thư mục gốc để các lệnh chạy và notebook dùng cùng
mã nguồn. `.dist/` là gói nộp được sinh ra, không đưa bản sao code lên Git.

## Kết quả chính

Cấu hình `selected`, đầu ra `final`. MAPE là trung bình APE của mean/std/num,
rồi trung bình bốn file với trọng số bằng nhau. Sai số thấp hơn tốt hơn.

| Thuật toán | MAPE train (%) | MAPE test (%) |
|---|---:|---:|
| ACF | 2,23 | 4,75 |
| AMDF | 1,79 | 3,59 |
| Cepstrum | 21,88 | 21,44 |

| File test | ACF (%) | AMDF (%) | Cepstrum (%) |
|---|---:|---:|---:|
| phone_F2 | 6,21 | 2,60 | 7,43 |
| phone_M2 | 8,49 | 7,55 | 70,13 |
| studio_F2 | 1,57 | 2,25 | 2,84 |
| studio_M2 | 2,74 | 1,95 | 5,36 |

Chi tiết: [kết quả](docs/KET_QUA.md), [CSV từng file](results/comparison/per_file.csv),
[hướng dẫn ba thuật toán](docs/SO_SANH_3_THUAT_TOAN.md).
Slide cuối: [BT2 ACF / AMDF / Cepstrum](presentation/BT2_ACF_AMDF_Cepstrum.pptx),
gồm 20 slide chính và 5 phụ lục, có công thức chỉnh sửa được và ghi chú giải thích.

## Dữ liệu và giới hạn đánh giá

- `data/exam_input/TinHieuHuanLuyen`: 4 WAV F1/M1, LAB mới có mean/std/num.
- `data/exam_input/TinHieuKiemThu`: 4 WAV F2/M2, LAB mới có mean/std/num.
- `data/TinHieuHuanLuyen`: train cũ có mốc V/UV/sil để tái lập hiệu chỉnh.
- `data/TinHieuKiemThu`: test cũ để đối chiếu lịch sử.
- `data/nhan_test_cu`: LAB thời gian và hash WAV dùng trong chẩn đoán lỗi.

Các WAV cũ/mới giống nhau, nhãn có mục đích khác nhau. Giữ hai phiên bản để
tái lập train và chẩn đoán mà không trộn ground truth. LAB mới không đủ đo
lỗi F0 từng khung hoặc F1 V/UV. Số V theo mốc cũ có thể khác F0num mới.
Train trong bảng là dự đoán lại tập đã fit. Test từng được tham khảo khi
phát triển, nên kết quả này không phải đánh giá mù độc lập.

Dữ liệu là bộ giảng viên cung cấp cho bài tập. Kho lưu trữ không cấp thêm
quyền sử dụng hoặc phân phối lại các bản ghi âm.

## Các lệnh khác

```powershell
# Học và chọn cấu hình bằng leave-one-file-out trên train, rồi đánh giá
python f0_compare.py all

# Dự đoán WAV mới, không cần LAB, dùng mô hình đã lưu
python f0_compare.py predict --input-dir "D:\du_lieu_wav"

# Số liệu trung gian và chẩn đoán lỗi trong slide, không học lại
python scripts/export_intermediates.py
python scripts/diagnose_errors.py

# Kiểm tra
python -m unittest discover -s tests -v

# Tạo thư mục bài nhóm và ZIP BT2 có đủ code, dữ liệu, mô hình, slide
python scripts/package_submission.py
```

Đầu ra đóng gói ở `.dist/Nhom_Dat_Quan_Danh/` và `.dist/BT2_Dat_Quan_NopBai.zip`.
Đặt bài BT1 của Danh trong `submission/BT1_Danh/` trước khi đóng gói lại nếu
muốn ghép đủ bài nhóm. Xem [hướng dẫn nộp nhóm](submission/README.md).

## Tài liệu

- [Cách đọc kết quả và trình bày](docs/THUYET_TRINH.md).
- [Học AMDF từ đầu](docs/HOC_AMDF.md), tài liệu giai đoạn chỉ dùng AMDF.
- [Notebook AMDF lịch sử](notebooks/legacy/HUONG_DAN.md).
- [Mã dựng slide](presentation/source/README.md), chỉ cần khi muốn dựng lại PPTX.

Notebook AMDF cũ đạt test 3,565654%, khác bản AMDF `selected` hiện tại
3,587313% vì cấu hình hậu xử lý khác. Dùng đúng phiên bản khi đối chiếu.

