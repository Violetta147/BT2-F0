# Kết quả BT2 — ACF / AMDF / cepstrum

Trịnh Minh Đạt, Nguyễn Hữu Minh Quân. Đơn vị sai số: %.

Kết quả chính dùng cấu hình `selected`, chọn trên train.

## Kết quả TRAIN

| Thuật toán | APE mean trung bình | APE std trung bình | APE num trung bình | Average MAPE |
|---|---:|---:|---:|---:|
| ACF | 0.622924 | 1.700016 | 4.380542 | 2.234494 |
| AMDF | 0.651085 | 2.030159 | 2.686963 | 1.789402 |
| CEPSTRUM | 11.563689 | 44.618803 | 9.452503 | 21.878332 |

## Kết quả TEST

| Thuật toán | APE mean trung bình | APE std trung bình | APE num trung bình | Average MAPE |
|---|---:|---:|---:|---:|
| ACF | 1.044090 | 7.256865 | 5.953985 | 4.751647 |
| AMDF | 1.178232 | 6.202986 | 3.380722 | 3.587313 |
| CEPSTRUM | 5.078524 | 42.427149 | 16.815537 | 21.440404 |

Chi tiết từng file trong `results/comparison/per_file.csv`.
Bảng này đánh giá ba thống kê theo file, không đo độ đúng F0 từng khung.
Train là tập đã dùng học mô hình cuối. Test hiện có không phải phép thử mù.
