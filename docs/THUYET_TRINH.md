# BT2 — Tìm F0 bằng ACF, AMDF và cepstrum

**Thành viên phần BT2:** Trịnh Minh Đạt, Nguyễn Hữu Minh Quân.

## Chạy ngay

Cần Python 3.10 trở lên. Mở terminal trong thư mục này, dùng môi trường Python
đã cài các thư viện bên dưới. Với Anaconda, có thể dùng Anaconda Prompt.

```powershell
python -m pip install -r requirements.txt
python f0_compare.py evaluate
```

Trên Windows, có thể chạy `CAI_THU_VIEN.bat` một lần, rồi `CHAY_NGAY.bat`.
Chỉ bước cài thư viện cần Internet. Sau khi cài xong, dữ liệu, mô hình và slide
đều có sẵn trong thư mục, không cần Colab hoặc Google Drive.

Lệnh `evaluate` nạp ba mô hình đã lưu, dự đoán cả train và test, xuất lại kết quả.
Lệnh không học lại và không cần mã nguồn nằm ngoài thư mục này.

## Nội dung

- `presentation/BT2_ACF_AMDF_Cepstrum.pptx`: 20 slide chính và 5 slide phụ lục,
  có ghi chú trình bày. Phần chính tập thử khoảng 12–14 phút.
- `KET_QUA.md`: hai bảng tổng hợp train/test của ba thuật toán.
- `f0_compare.py`: chương trình chạy chính. Bốn file Python còn lại là các mô-đun
  thuật toán, bộ phân loại và phần xử lý dùng chung, cần giữ nguyên cùng thư mục.
- `data/exam_input/TinHieuHuanLuyen`: 4 WAV train và LAB mới mean/std/num.
- `data/exam_input/TinHieuKiemThu`: 4 WAV test và LAB mới mean/std/num.
- `data/TinHieuHuanLuyen`: train cũ có nhãn v/uv/sil để tái lập học mô hình.
  WAV ở đây giống train mới; nhãn thời gian cũ phục vụ mục đích khác với LAB mới.
- `results/comparison/models`: mô hình riêng cho ACF, AMDF, cepstrum.
- `results/comparison/summary.csv`, `per_file.csv`, `comparison.json`: kết quả
  tổng hợp và từng file, gồm dự đoán, chuẩn, sai số.
- `results/comparison/train` và `test`: contour và CSV theo khung.
- `results/comparison/examples`: hai khung v/uv, ba hàm và quyết định F0.
- `results/comparison/training`, `train_cv_trials.csv`: phân bố đặc trưng,
  khảo sát ngưỡng và lịch sử kiểm tra chéo.
- `tests`: các kiểm tra tính toán.

## Cách đọc kết quả

`selected` là cấu hình mỗi thuật toán chọn bằng kiểm tra chéo trên train,
cùng ngân sách 128 cấu hình. Đây là kết quả so sánh chính trong slide.
`controlled` giữ bộ tham số hậu xử lý chung ban đầu, với mô hình phân loại riêng.
Cột `stage=final` là đầu ra sau hậu xử lý; `before_post` là trước hậu xử lý.

Mean/std lấy các F0 hữu hạn, std dùng ddof=0. Num là số khung có F0.
APE = 100 × abs(dự đoán − chuẩn)/abs(chuẩn). MAPE mỗi file lấy trung bình
ba APE; MAPE mỗi tập lấy trung bình bốn file với trọng số bằng nhau.

Train trong bảng cuối là kết quả dự đoán lại tập đã học mô hình cuối.
Âm thanh test từng được tham khảo trong giai đoạn phát triển trước đây.
LAB mới chỉ có ba số nên không đủ tính F1 V/UV hoặc lỗi F0 từng khung.
Chẩn đoán bằng mốc test cũ được trình bày riêng trong slide, không thay MAPE.

## Tái lập cả quá trình hiệu chỉnh

```powershell
python f0_compare.py all
```

Lệnh dùng nhãn train cũ để học logistic, LAB train mới để chọn cấu hình qua
kiểm tra chéo, rồi chấm test. Lệnh ghi lại mô hình và kết quả trong bản sao này.
Không gộp test vào train.

## Chạy WAV khác, không có LAB

```powershell
python f0_compare.py predict --input-dir "DUONG_DAN_THU_MUC_WAV"
```

Kết quả nằm trong `results/comparison/prediction`, không tính MAPE vì không đọc LAB.

## Kiểm tra tính toán

```powershell
python -m unittest discover -s tests -v
```

## Trình bày và kiểm tra số liệu trong slide

Slide 1–20 là phần chính, slide 21–25 là phụ lục. Mở phần Notes/Ghi chú
của PowerPoint để xem lời giải thích và nguồn của từng slide.

- Slide 2–4: nhãn, MAPE, luồng tám bước, chia khung và tiền xử lý.
- Slide 5–6: ACF, AMDF và real cepstrum.
- Slide 7: công thức strength riêng từng nhánh, cách đọc và giới hạn.
- Slide 8: RMS, năng lượng tương đối, làm mượt, chuẩn hóa và logistic.
- Slide 9–10: học ngưỡng, chọn cấu hình và cách từng bước hậu xử lý hoạt động.
- Slide 11–12: so sánh train/test và MAPE của bốn file.
- Slide 13–15: nguyên nhân cepstrum lệch trên phone_M2 và ví dụ khung UV.
- Slide 16–17: F0num của phone_F2 và lý do ACF thắng trên studio_F2.
- Slide 18–20: tác động cộng dồn, giới hạn và kết luận.
- Slide 21–25: tham số, ví dụ logistic, contour, nội suy và thống kê F0.

Công thức là Equation gốc, chỉnh sửa được trong PowerPoint. Các bảng và
biểu đồ số liệu chỉnh sửa được. Hình waveform/contour và phân bố đã có trong
dự án được nhúng nguyên ảnh. Các đường cong còn thiếu được tính từ tín hiệu thật.

Tính lại số liệu trung gian, không học lại:

```powershell
python scripts/export_intermediates.py
python scripts/diagnose_errors.py
```

Đầu ra lần lượt ở `results/trung_gian/so_lieu_trung_gian.json` và
`results/phan_tich_sai_so/error_analysis.json`.

`data/nhan_test_cu` chỉ chứa bốn LAB thời gian cũ và SHA-256 của WAV gốc.
Script kiểm tra hash trước khi dùng các mốc này trên WAV test chính thức.
Các phép đếm TP/FP/FN theo LAB cũ chỉ phục vụ chẩn đoán. MAPE chính thức
vẫn dùng đúng ba thống kê trong LAB mới. Không dùng nhãn cũ để sửa mặt nạ
dự đoán và không dùng chẩn đoán test để học lại mô hình.

Số V theo mốc cũ có thể khác F0num mới. Không có F0 ground truth theo từng
khung trong LAB mới để kết luận pitch đúng chỉ từ MAPE thống kê.
