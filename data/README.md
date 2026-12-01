# Hai phiên bản nhãn của cùng bộ âm thanh

| Thư mục | Vai trò | LAB |
|---|---|---|
| `exam_input/TinHieuHuanLuyen` | Train chính thức, F1/M1 | Ba thống kê mới |
| `exam_input/TinHieuKiemThu` | Test chính thức, F2/M2 | Ba thống kê mới |
| `TinHieuHuanLuyen` | Nhãn train cũ để học logistic | Mốc V/UV/sil |
| `TinHieuKiemThu` | Đối chiếu test cũ | Mốc V/UV/sil |
| `nhan_test_cu` | Chẩn đoán kiểm tra hash | LAB và hash WAV |

Giữ tên và đường dẫn này để tái lập mã nguồn, mô hình và notebook lịch sử.
WAV giữa phiên bản cũ/mới giống nhau. Không dùng số V theo mốc cũ để thay
F0num trong nhãn mới. Mốc test cũ phục vụ giải thích lỗi, không dùng học mô hình.

Dữ liệu do giảng viên cung cấp cho bài tập. Không có giấy phép phân phối
lại được cung cấp kèm bộ dữ liệu trong dự án này.
