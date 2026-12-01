# Chuẩn bị bài nộp nhóm

Nguồn chính nằm ở thư mục gốc dự án. Tạo bản nộp tự chạy được:

```powershell
python scripts/package_submission.py
```

Chương trình tạo `.dist/Nhom_Dat_Quan_Danh/` gồm `BT1_Danh`, `BT2_Dat_Quan`
và hướng dẫn nhóm. ZIP riêng BT2 ở `.dist/BT2_Dat_Quan_NopBai.zip`.

Đặt bài BT1 vào `submission/BT1_Danh/`, rồi chạy lại để ghép bài nhóm.
Phần BT1 hiện chỉ có file hướng dẫn chờ bổ sung.

Người nhận mở terminal trong `BT2_Dat_Quan`:

```powershell
python -m pip install -r requirements.txt
python f0_compare.py evaluate
```

Chỉ bước cài thư viện cần Internet. Gói có sẵn dữ liệu và mô hình đã học.
Các tệp trong `.dist` là bản sinh tự động. Sửa code tại thư mục gốc, sau đó
đóng gói lại để tránh hai bản mã nguồn khác nhau.
