# Kết quả lưu trong dự án

- `comparison/models`: ba mô hình và lịch sử 128 cấu hình mỗi nhánh.
- `comparison/comparison.json`, `summary.csv`, `per_file.csv`: kết quả chính.
- `comparison/train`, `test`: contour và CSV theo khung của hai tập.
- `comparison/training`, `examples`: phân bố, ngưỡng và khung minh họa.
- `development/model.json`: AMDF cũ để đối chiếu notebook.
- `trung_gian`: snapshot số liệu trung gian của slide.
- `phan_tich_sai_so`: chẩn đoán bằng mốc thời gian cũ.

`selected/final` là kết quả so sánh chính. `controlled` dùng cấu hình hậu xử lý
chung ban đầu. Chạy `python f0_compare.py evaluate` sẽ tính lại kết quả mà
không đổi mô hình. Thời gian chạy trong JSON có thể khác giữa các máy.

Train là dự đoán lại tập đã fit. Test từng được xem khi phát triển.
Các hạn chế đánh giá được trình bày đầy đủ trong README và slide.
