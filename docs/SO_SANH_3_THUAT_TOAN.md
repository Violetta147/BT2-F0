# Chạy so sánh ACF / AMDF / cepstrum

## Chạy kết quả ngay

Trong thư mục dự án, với môi trường Python đã dùng trước đây:

```powershell
python -m pip install -r requirements.txt
python f0_compare.py evaluate
```

Lệnh này nạp ba mô hình đã lưu và chạy lại cả train/test, **không học lại**.
Kết quả ở `results/comparison`. Các notebook, slide, thư mục nộp và mô hình
AMDF cũ không bị cập nhật bởi chương trình này.

Muốn tái lập cả quá trình hiệu chỉnh và đánh giá:

```powershell
python f0_compare.py all
```

Hoặc chỉ hiệu chỉnh, chưa mở test:

```powershell
python f0_compare.py train
```

## Xem những file nào?

| Đường dẫn trong `results/comparison` | Nội dung |
|---|---|
| `summary.csv` | Bảng tổng hợp train/test, ba APE trung bình và MAPE |
| `per_file.csv` | Dự đoán, chuẩn, sai số mean/std/num của từng file |
| `comparison.json` | Kết quả đầy đủ, quy trình, SHA-256, thời gian chạy |
| `mape_comparison.png` | Biểu đồ so sánh MAPE |
| `test/selected/*.png` | Bốn hình: waveform và ba contour cùng trục thời gian |
| `train/selected/*.png` | Các hình tương tự cho train |
| `test/controlled/*.png` | Contour với bộ tham số hậu xử lý cố định |
| `examples/curves_v.png`, `curves_uv.png` | Waveform, ACF, AMDF, cepstrum của cùng một khung |
| `examples/curves_v_selected.png`, `curves_uv_selected.png` | Các ví dụ theo cấu hình đã chọn trên train |
| `examples/predictions_*.csv` | Nhãn cũ, F0 ứng viên, P(V) và F0 cuối của hai khung minh hoạ |
| `train/frames/*.csv`, `test/frames/*.csv` | F0 ứng viên, đặc trưng, P(V), F0 trước/sau hậu xử lý theo khung |
| `training/*_distribution.png` | Phân bố đặc trưng và P(V) trên nhãn train cũ |
| `training/*_threshold_survey.csv` | F1 khi quét ngưỡng trên train với mô hình cuối |
| `train_cv_trials.csv` | Mọi cấu hình đã thử và kết quả kiểm tra chéo train |
| `models/acf.json`, `amdf.json`, `cepstrum.json` | Trọng số, ngưỡng, tham số, các fold và nguồn dữ liệu |

CSV dùng UTF-8 BOM, mở được trong Excel. Mỗi file WAV có một CSV dùng chung
thời điểm tâm khung cho cả ba phương pháp. Ô F0 trống là không có F0 hợp lệ.

## Hai cách so sánh được xuất đồng thời

**`controlled`**: cùng các tham số logistic/hậu xử lý ban đầu của AMDF cho cả
ba nhánh; mỗi nhánh học trọng số, chuẩn hóa và ngưỡng riêng. Đây là so sánh
với một bộ tham số chung, không bảo đảm phù hợp như nhau với ba phương pháp.
ACF dùng Hann và đỉnh cao nhất; AMDF dùng cửa sổ chữ nhật và ngưỡng đáy 0,35;
cepstrum dùng Hann và FFT đệm đến khoảng bốn lần độ dài khung.

**`selected`**: mỗi phương pháp có cùng ngân sách **128 cấu hình**:
bốn biến thể tìm ứng viên × 32 bộ tham số hậu xử lý/đặc trưng. Chọn MAPE
trung bình thấp nhất trên bốn fold train; F1 phân loại dùng để phá hòa.
Lựa chọn được hoàn thành trước khi đọc test.

Các biến thể tìm ứng viên:

- ACF: Hann/chữ nhật; đỉnh cao nhất/đỉnh đầu đạt ít nhất 90% đỉnh cao nhất.
- AMDF: chữ nhật/Hann; ngưỡng chọn đáy 0,35/0,25.
- Cepstrum: Hann/Hamming; FFT đệm khoảng 4N/đệm đến lũy thừa hai gần nhất.

32 bộ tham số gồm: trung bình đặc trưng 3/5 khung, trung vị nhãn 3/5 khung,
trung vị F0 1/3 khung, sửa octave cục bộ tắt/bật, Viterbi tắt/bật. Các thông số
còn lại giữ cố định. Đây là tìm kiếm hữu hạn trên train, không phải bảo đảm
đã tìm được phương pháp/cấu hình tốt nhất có thể.

## Dữ liệu và quy trình hiệu chỉnh

- Mốc `v/uv/sil`: `data/TinHieuHuanLuyen/*.lab` cũ.
- Mean/std/num chuẩn train: `data/exam_input/TinHieuHuanLuyen/*.lab` mới.
- Mean/std/num chuẩn test: `data/exam_input/TinHieuKiemThu/*.lab` mới.
- Kiểm tra SHA-256 để bảo đảm WAV train cũ và mới giống nhau trước khi
  chuyển mốc nhãn. WAV trùng giữa train và test bị từ chối khi đánh giá.
- Trong mỗi fold: ba file học logistic và chọn ngưỡng theo F1; file còn lại
  tính MAPE theo LAB mới. Lặp bốn lần cho mỗi cấu hình.
- Sau khi chọn cấu hình, học mô hình cuối trên cả bốn file train.
  Chương trình không gộp tám file để học.
- Kiểm tra chéo này phục vụ chọn tham số; không phải đánh giá nested CV.
  MAPE trong bảng TRAIN chính thức là dự đoán từ mô hình đã học toàn bộ train.
- Test F2/M2 đã được tham khảo khi phát triển dự án trước đây, nên không gọi
  đây là phép thử mù trên âm thanh chưa từng thấy.

## Các phép tính dùng chung

Đọc WAV, đổi về mono/số thực, lọc thông cao 60 Hz, chia khung 25 ms, dịch
10 ms, trừ trung bình khung; cùng dải F0 70–400 Hz. Khung không đủ 25 ms
cuối file không được đệm để tính thêm F0.

- ACF chuẩn hóa: tìm đỉnh tự tương quan trong miền lag cho phép.
- AMDF chuẩn hóa: trung bình `abs(left-right)` chia cho trung bình biên độ
  tuyệt đối của hai đoạn; tìm đáy đầu đủ thấp, nếu không có thì đáy sâu nhất.
- Real cepstrum: `irfft(log(max(abs(rfft(frame * window)), floor)))`.
  `floor` tương đối là 1e-6 mức phổ lớn nhất. Tìm đỉnh ở quefrency 2,5–14,286 ms.
  Đặc trưng độ nổi bật = `(đỉnh - median miền tìm)/std miền tìm`, chặn dưới 0;
  đặc trưng này không có cùng thang đo với ACF/AMDF.
- Nội suy parabol quanh điểm chọn; F0 = fs/lag. Cửa sổ/quy tắc ứng viên
  được lưu riêng cho mỗi nhánh và mỗi chế độ.
- Logistic dùng hai đặc trưng: độ tuần hoàn đã làm mượt và log RMS tương đối
  với phân vị 95% RMS của chính WAV. Mỗi nhánh có chuẩn hóa/trọng số/ngưỡng riêng.
- Hậu xử lý: trung vị nhãn → sửa octave cục bộ → Viterbi → trung vị F0.
  Tín hiệu im lặng số học (RMS ≤ 1e-12) không được báo F0.

So sánh này đánh giá **các chuỗi xử lý hoàn chỉnh**, gồm bộ tìm ứng viên và
bộ phân loại riêng; không phải thí nghiệm chỉ thay bộ tìm pitch với mặt nạ V
chuẩn giống hệt nhau. Các cột `before_post` giúp tách ảnh hưởng hậu xử lý.

F0mean/std chỉ tính các giá trị hữu hạn; std dùng ddof=0; F0num là số khung
có F0. APE = 100 × abs(dự đoán − chuẩn)/abs(chuẩn); MAPE mỗi file là trung bình
ba APE; MAPE mỗi tập là trung bình bốn file. Nếu không có F0 hợp lệ, MAPE
được để trống/null và không âm thầm loại file khỏi trung bình.

LAB ba số không đủ chấm pitch từng khung. Mean/std/num gần chuẩn không bảo
đảm contour đúng từng thời điểm. Cepstrum ở khung 25 ms có thể gặp khó ở F0 thấp;
kết quả được giữ đúng theo phép tính, không dùng chuẩn test để sửa contour.
Thời gian lưu trong JSON là một lượt đo có chi phí tính cả đầu ra trước/sau
hậu xử lý, không phải benchmark đã kiểm soát.

## Chạy WAV mới, không cần LAB

```powershell
python f0_compare.py predict --input-dir "C:\duong_dan\cac_file_wav"
```

Đầu ra ở `results/comparison/prediction`: contour, CSV theo khung, JSON thống kê
cả ba phương pháp. Chế độ này không đọc LAB và không tính MAPE.
`--output-dir` vừa là nơi lấy mô hình trong `models/`, vừa là nơi ghi kết quả;
giữ mặc định để dùng các mô hình đã chuẩn bị.

## Kiểm tra cài đặt

```powershell
python -m unittest discover -s tests -v
```

Các kiểm tra gồm tín hiệu tuần hoàn có F0 biết trước, bất biến theo biên độ,
khớp hình minh hoạ với ứng viên thực tế, giữ cách tính ACF/AMDF cũ, dải F0,
im lặng, đếm khung/std và công thức MAPE.

Nguồn định nghĩa real cepstrum:
https://www.mathworks.com/help/signal/ug/cepstrum-analysis.html
