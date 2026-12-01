# Học và tự giải thích dự án BT2: tìm F0 bằng AMDF

Tài liệu dành cho người bắt đầu, đối chiếu với phiên bản chương trình đã kiểm tra ngày 05/10/2026. Mục tiêu: hiểu, tự chạy, giải thích quyết định và giới hạn của chương trình. Không cần thuộc toàn bộ mã nguồn hoặc giả vờ đã tự viết những phần được AI hỗ trợ.

## 1. Trước hết: sửa cách hiểu về kết quả đã nộp

Mô hình không bị mất khả năng chạy vì nhầm tập dữ liệu. Sai sót nằm ở việc gọi tập train được cập nhật nhãn là tập test cuối, rồi ghi kết quả không đúng vai trò train/test. Trước đó trợ lý cũng hướng dẫn nhầm; cần đính chính bằng kết quả có thể tái lập, không chỉ đổi tên cột.

Hai tập chính thức hiện nằm ở:

- `data/exam_input/TinHieuHuanLuyen`: phone_F1, phone_M1, studio_F1, studio_M1.
- `data/exam_input/TinHieuKiemThu`: phone_F2, phone_M2, studio_F2, studio_M2.

Mỗi LAB mới chỉ có F0mean, F0std và F0num. Chương trình học trước đây dùng nhãn theo thời gian v/uv/sil trong bộ cũ. Khi sửa kết quả, mô hình lưu được giữ nguyên, không huấn luyện lại. Đã đối chiếu nội dung WAV: tám file WAV mới trùng với tám file tương ứng trong dữ liệu cũ; phần nhãn đã thay đổi. Tập test mới vì vậy không phải âm thanh chưa từng được xem trong quá trình phát triển.

| Tập chính thức | Average MAPE đầy đủ (%) | Ghi Sheets, 0 số thập phân |
|---|---:|---:|
| Train | 2.0691908489 | 2 |
| Test | 3.5656543367 | 4 |

Theo công thức mẫu của thầy, điểm quy đổi từ TEST là `(100 - 3.5656543367)/10 = 9.6434345663`, làm tròn một số thập phân là **9.6**. Đây là điểm tính theo công thức, chưa phải điểm thầy đã xác nhận.

Có thể trao đổi với thầy bằng lời thật: “Em đã nhầm thư mục train được cập nhật nhãn là test, nên kết quả test em nhập trước đó dùng sai tập. Em đã chạy lại đúng hai thư mục, giữ nguyên mô hình và có code để tái lập. Em xin đính chính train 2%, test 4%. Em có dùng AI hỗ trợ code và đang học để giải thích được quy trình, các tham số và giới hạn.” Chỉ nói mình hiểu phần nào khi đã tự kiểm tra được phần đó. Việc thầy cho sửa bài và chấm thế nào cần thầy quyết định.

## 2. Bài toán thật sự cần làm gì?

Đầu vào: một file WAV chứa lời nói. Đầu ra: ở nhiều thời điểm, ước lượng tần số cơ bản F0 nếu tiếng nói hữu thanh; đánh dấu không xác định nếu không có chu kỳ đủ tin cậy. Sau đó tóm tắt các F0 hợp lệ thành trung bình, độ lệch chuẩn và số lượng.

Quy trình của dự án:

`WAV → tiền xử lý → khung 25 ms, dịch 10 ms → AMDF → chu kỳ ứng viên → F0 ứng viên + độ tuần hoàn + năng lượng → phân loại hữu thanh → sửa nhầm chu kỳ, làm mượt → F0 contour → mean/std/num → MAPE`

Hai việc phải tách trong đầu: (1) nếu khung tuần hoàn thì chu kỳ nào hợp lý; (2) khung có thực sự tuần hoàn để báo F0 không? Thuật toán vẫn có thể tìm một cực tiểu ở nhiễu, nhưng cực tiểu đó không tự chứng minh có tiếng nói hữu thanh.

## 3. Tiếng nói, chu kỳ, Hz và lấy mẫu

**Hữu thanh (voiced, v):** dây thanh rung, tín hiệu thường gần tuần hoàn trong một khoảng ngắn; nguyên âm kéo dài như “a” là ví dụ dễ nghe và nhìn. **Vô thanh (unvoiced, uv):** chẳng hạn đoạn âm xát “s” thường không có chu kỳ dây thanh ổn định. **Silence (sil):** khoảng lặng. Đây là các ví dụ, không phải quy tắc gán nhãn chỉ dựa vào chữ viết.

**T0** là thời gian một chu kỳ. **F0** là số chu kỳ trong một giây:

`F0 (Hz) = 1 / T0 (giây) = 1000 / T0 (ms)`.

Ví dụ T0 = 5 ms → F0 = 200 Hz. T0 = 8.3 ms → F0 ≈ 120.48 Hz. Chu kỳ dài hơn tương ứng tần số thấp hơn. Không nhầm F0 với âm lượng: âm lượng liên quan biên độ/năng lượng, còn F0 liên quan nhịp lặp.

WAV là một dãy số biên độ `x[0], x[1], ...`, không phải một hình vẽ có sẵn. Tần số lấy mẫu `fs = 16000 Hz` nghĩa là mỗi giây ghi 16000 mẫu, một mẫu cách mẫu kế tiếp 1/16000 giây. `fs` không phải F0. Nếu một chu kỳ dài 80 mẫu thì `T0 = 80/16000 = 0.005 s`, `F0 = 16000/80 = 200 Hz`.

Các mẫu Python tối thiểu để đọc code:

- `x[i]`: mẫu thứ i; chỉ số bắt đầu từ 0.
- `x[a:b]`: từ a đến trước b; không lấy b.
- `x[:-tau]` và `x[tau:]`: hai đoạn cùng chiều dài, lệch nhau tau mẫu.
- `np.abs(...)`: lấy trị tuyệt đối từng phần tử.
- `np.mean(...)`: trung bình; `np.std(...)`: độ lệch chuẩn.
- `def ...`: định nghĩa một hàm; `return`: trả kết quả.
- `np.nan`: không có giá trị hợp lệ; không phải F0 = 0 Hz.
- `np.isfinite(f)`: chọn những phần tử thực sự có số hữu hạn để thống kê.

## 4. Vì sao chia khung?

Giọng nói thay đổi theo âm tiết, ngữ điệu và thời gian. Một file không có một chu kỳ chung cho mọi thời điểm. Trong khung ngắn, ta giả sử tín hiệu tương đối ổn định để tìm chu kỳ cục bộ.

Frame length 25 ms là chiều dài một khung. Frame shift/hop 10 ms là khoảng cách giữa điểm bắt đầu hai khung liên tiếp. Hai khung chồng lên nhau 15 ms. Điều này không có nghĩa khung dài 10 ms, cũng không có nghĩa một khung là một chu kỳ.

Ở fs = 16000 Hz:

- N = 0.025 × 16000 = 400 mẫu mỗi khung.
- H = 0.010 × 16000 = 160 mẫu mỗi bước dịch.
- Khung đầu lấy mẫu 0…399; khung kế lấy 160…559.
- Thời điểm đại diện là tâm khung, đầu tiên khoảng 12.5 ms.
- Nếu L là số mẫu của file, số khung đầy đủ là `floor((L-N)/H)+1`; code không đệm thêm khung cuối.

Khoảng 100 vị trí ước lượng mỗi giây, nhưng không phải tất cả đều hữu thanh. Các khung chồng lấn cũng không phải 100 quan sát hoàn toàn độc lập.

Độ dài khung là đánh đổi: dài hơn chứa nhiều chu kỳ, nhưng dễ trộn nhiều trạng thái và làm mất chi tiết thời gian. Ngắn hơn bám thay đổi nhanh, nhưng khó ước lượng giọng trầm. Ở 70 Hz, 25 ms chỉ chứa khoảng 1.75 chu kỳ. Trong dự án này dùng 25/10 ms theo yêu cầu hiện tại, không thay đổi chỉ để khớp số đếm của từng file.

## 5. ACF và AMDF: hiểu bằng thao tác dịch

Lấy cùng một sóng, dịch một bản đi tau mẫu, so sánh vùng chồng nhau.

**ACF:** đo độ giống nhau bằng tổng tích. Khi dịch đúng một chu kỳ, hai đoạn giống nhau nên thường có đỉnh tương quan cao. **AMDF:** đo độ khác nhau bằng trung bình chênh lệch tuyệt đối. Khi dịch đúng một chu kỳ, chênh lệch nhỏ nên có đáy thấp. Đồ thị là cách nhìn kết quả phép tính, không phải mục tiêu duy nhất của thuật toán.

AMDF cơ bản trong một khung x dài N mẫu:

`D_raw(tau) = mean(|x[n] - x[n+tau]|), n = 0…N-tau-1`.

Ví dụ sóng lý tưởng `[1, 0, -1, 0, 1, 0, -1, 0]` có chu kỳ 4 mẫu. Dịch 4 mẫu thì hai nửa trùng nhau, chênh lệch bằng 0. Dịch 2 mẫu thì nhiều mẫu đối dấu, chênh lệch lớn. Dịch 0 luôn bằng 0 nhưng không phải chu kỳ cần tìm; vì vậy không chọn lag 0.

Code chọn AMDF chuẩn hóa theo biên độ vùng chồng:

`D(tau) = mean(|left-right|) / [0.5 × (mean(|left|)+mean(|right|)) + 1e-12]`.

`left = x[:-tau]`, `right = x[tau:]`. `1e-12` là số rất nhỏ để tránh chia cho 0. Khi tăng/giảm âm lượng chung, tử và mẫu cùng thay đổi nên D ít phụ thuộc âm lượng hơn. Cách chuẩn hóa này không có nghĩa mọi giá trị D nằm trong [0,1]; về toán học có thể gần 2. Độ tuần hoàn dùng về sau là `s = clip(1-D(lag_chọn), 0, 1)` và s mới nằm trong [0,1].

Khung nhiễu vẫn có đáy thấp ngẫu nhiên, nhất là khi vùng chồng ngắn. Cần thêm độ tin cậy, năng lượng và thông tin khung lân cận để loại các ứng viên không hợp lý.

## 6. Thu hẹp tìm kiếm và chọn chu kỳ

Phạm vi bài này là F0 70–400 Hz. Vì `F0 = fs/tau`, miền lag tìm kiếm tương ứng khoảng `fs/400…fs/70`. Ở 16000 Hz, code tìm lag nguyên 40…228. Đây là xấp xỉ rời rạc của miền tần số; không phải quy luật mọi giọng người luôn nằm trong 70–400 Hz.

Code trong `f0_project.frame_features`:

1. Tính D trên các lag.
2. Dùng `find_peaks(-D)` để tìm các đáy cục bộ: đổi dấu thì đáy trở thành đỉnh.
3. Chọn đáy đầu tiên có D < 0.35. Nếu không có đáy đạt điều kiện, chọn đáy sâu nhất; nếu không có cực tiểu cục bộ thì dùng điểm thấp nhất trong miền tìm kiếm.
4. Nội suy parabol bằng ba điểm quanh đáy để ước lượng lag có phần thập phân, giới hạn dịch nội suy ±0.5 mẫu.
5. Tính `F0_candidate = fs / lag`.

Tại sao không luôn chọn đáy sâu nhất? D có thể thấp tại T0, 2T0, 3T0. Chọn 2T0 sẽ làm F0 bị chia đôi. Ưu tiên đáy đủ sâu đầu tiên giúp giảm dạng lỗi đó, nhưng vẫn có thể gặp lỗi hài làm chu kỳ quá ngắn.

**0.35 là ngưỡng chọn đáy AMDF, không phải ngưỡng kết luận voiced.** Nội suy không tạo nhãn mới, không dùng đáp án: nó chỉ làm mịn ước lượng từ đường cong đã tính.

ACF, AMDF, YIN là các phương án đã khảo sát. YIN dùng một hàm sai khác và chuẩn hóa khác; không gọi YIN là đúng cùng công thức AMDF tuyệt đối ở trên. Phương án nộp chính là AMDF kết hợp bộ phân loại và hậu xử lý. Không có cơ sở để nói đây là thuật toán tốt nhất thế giới; đây là phương án được chọn trong các thử nghiệm của dự án.

## 7. Tiền xử lý đang làm gì?

`f0_project.read_wav` đọc WAV bằng SciPy, đổi sang số thực, lấy trung bình các kênh nếu stereo, chuẩn hóa biên độ của WAV nguyên và lọc thông cao Butterworth bậc 2 ở 60 Hz. Lọc tiến-lùi bằng `sosfiltfilt` là xử lý offline: dùng cả dữ liệu phía sau, không phải hệ realtime không độ trễ.

Mỗi khung được trừ trung bình để giảm thành phần DC. RMS được lấy từ khung sau trừ DC, trước cửa sổ. RMS là căn bậc hai trung bình bình phương biên độ, dùng như đặc trưng năng lượng.

Trong hàm chung có cả cửa sổ Hanning, nhưng nhánh cuối cùng `method="amdf"` dùng `raw` chưa nhân Hanning. Nhánh ACF và YIN dùng cửa sổ; đừng nói mọi nhánh đều có Hanning chỉ vì thấy dòng code đó.

## 8. Train cái gì khi AMDF là công thức cố định?

AMDF không học lại phép trị tuyệt đối. Phần học chính là **hồi quy logistic phân loại voiced/non-voiced** với hai đầu vào:

- s: độ tuần hoàn từ đáy AMDF, làm mượt trung bình 5 khung.
- e: năng lượng RMS tương đối của khung, lấy log10 sau chia cho phân vị 95% RMS của file, rồi làm mượt 3 khung.

Chuẩn hóa hai đặc trưng theo trung bình và độ lệch chuẩn của dữ liệu train, thành z_s và z_e. Trong mô hình đang lưu:

`g = 3.71453086 × z_s + 2.61608671 × z_e + 0.58870884`

`P(voiced) = 1 / (1 + exp(-g))`.

Ngưỡng xác suất hiện tại là 0.605. Đây là xác suất ước lượng từ bộ phân loại, không có bảo đảm đã hiệu chỉnh xác suất hoàn hảo. `P >= 0.605` tạo nhãn voiced sơ bộ. **Không phải s >= 0.605.** Cùng độ tuần hoàn nhưng năng lượng khác có thể có quyết định khác nhau.

Nhãn học lấy từ tâm khung và các khoảng v/uv/sil của LAB cũ. y = 1 nếu v; y = 0 nếu uv hoặc sil. Tối ưu sai số binary cross-entropy bằng BFGS, thêm L2 = 0.001 để hạn chế trọng số quá lớn. Sau đó thử 141 ngưỡng xác suất từ 0.15 đến 0.85 và chọn ngưỡng có F1 tốt nhất trên các khung dùng để fit trong lần đó.

Có kiểm tra chéo **leave-one-file-out** để so sánh cấu hình: dùng 3 file train để học, dự đoán file còn lại, lặp 4 lượt. Cuối cùng fit mô hình trên cả 4 file train cũ và lưu `results/development/model.json`. Kiểm tra chéo cấp file tốt hơn chia ngẫu nhiên các khung chồng lấn của cùng file; tuy nhiên 4 file vẫn là dữ liệu ít, thử nhiều cấu hình vẫn có nguy cơ chọn quá phù hợp tập nhỏ.

Hàm Gaussian `fit_threshold` còn trong `f0_project.py` thuộc phương án cơ sở trước đó. AMDF hiện tại gọi `experiments_classifier.fit/predict`, dùng logistic; không gọi Gaussian đó. Không dùng histogram làm bộ phân loại cuối cùng. Có hàm trong repo không có nghĩa đường chạy hiện tại dùng hàm đó.

## 9. Vì sao LAB mới không có v/uv/sil vẫn chấm được?

**Train:** cần biết khung nào đúng là voiced để học quan hệ đặc trưng–nhãn. **Run:** dùng trọng số và ngưỡng đã học, suy ra F0 từ WAV, không cần LAB để sinh dự đoán. **Evaluate:** đọc LAB để so dự đoán với chuẩn.

Ba số F0mean/std/num đủ đánh giá ba thống kê. Chúng không cho biết khung nào hữu thanh, nên không đủ để tính TP/FP/FN hoặc F1 voiced. Chúng cũng không cho F0 thật từng khung, nên không thể tính sai số pitch theo từng thời điểm hay vẽ đường F0 chuẩn theo thời gian từ ba số đó.

Một hướng nghiên cứu riêng có thể tối ưu tham số theo thống kê cấp file, nhưng đó không phải việc cần làm khi cập nhật nhãn để chấm. Ở dự án hiện tại, không cần train lại vì WAV không đổi và mô hình đã được học từ nhãn chi tiết cũ. Đánh giá mới vẫn dùng đúng trọng số cũ.

## 10. Hậu xử lý: khung gần nhau hỗ trợ nhau

Quy trình `experiments_classifier.predict` sau khi có xác suất:

1. Lọc trung vị nhãn voiced trong cửa sổ 5 khung, giảm các quyết định đơn lẻ. Bước này có thể đổi số khung voiced.
2. Khung được giữ có F0 ứng viên, khung không giữ có NaN.
3. So F0 với trung vị lân cận 5 khung. Nếu chênh quá lớn theo tỉ lệ 1.6, thử sửa các lỗi gấp/chia chu kỳ trong phạm vi 70–400 Hz. Nhánh sửa toàn file được tắt.
4. Viterbi thử các ứng viên 0.5F0, F0, 2F0 trong miền cho phép. Chọn đường đi có tổng chi phí thấp: phạt đổi khỏi ứng viên gốc và phạt nhảy F0 lớn giữa các khung. Khoảng cách qua khung vô thanh làm yếu phạt chuyển tiếp. Đây là tìm đường động, không phải mạng thần kinh và không tạo lại quyết định V/UV.
5. Trung vị F0 trong 3 khung để giảm điểm nhảy lẻ, không điền F0 vào khung NaN.

Ví dụ ứng viên `[200, 202, 101, 201]` có thể chứa một lỗi chia đôi, sửa 101 thành 202 làm đường đi hợp lý hơn. Nhưng nếu người nói đổi cao độ thật đột ngột, làm mượt quá mạnh có thể sửa nhầm. Hậu xử lý là một giả định về tính liên tục, không phải bằng chứng đáp án đúng.

Một lần sửa nhãn có thể làm thay đổi cả mean/std/num. Một lần sửa F0 thường tác động mean/std nhưng không đổi num. F0std giảm sau làm mượt không tự có nghĩa thuật toán tốt hơn; cần so với F0std chuẩn.

## 11. Ba chỉ số chuẩn và cách chấm

Lấy M giá trị F0 hữu hạn sau toàn bộ xử lý, gọi f_1…f_M:

- `F0num = M`: số khung có F0 hợp lệ. Không phải số đỉnh sóng, số mẫu âm thanh hay Hz.
- `F0mean = sum(f_i)/M`, đơn vị Hz.
- `F0std = sqrt(sum((f_i-F0mean)^2)/M)`, đơn vị Hz. Code dùng `np.std` mặc định ddof = 0; không dùng mẫu số M-1.

Không lấy NaN/khung vô thanh thành 0 để tính mean/std. Ví dụ F0 hợp lệ `[100,110,120]`: mean = 110 Hz, std ≈ 8.165 Hz, num = 3. Thêm một khung vô thanh không đổi ba thống kê nếu vẫn loại khung đó.

Với từng chỉ số, sai số phần trăm tuyệt đối:

`APE = 100 × abs(pred - ref) / abs(ref)`.

Trong mỗi file: `MAPE_file = (APE_mean + APE_std + APE_num)/3`. Trên 4 file: `MAPE_set = sum(MAPE_file)/4`. Thầy gọi các cột là MAPE, nhưng từng ô chỉ số của một file là APE; trung bình các ô mới thành MAPE. Trọng số các file bằng nhau, không gộp tất cả F0 vào một mean/std chung để chấm.

Ví dụ phone_F2:

| Chỉ số | Dự đoán (làm tròn để đọc) | Chuẩn | APE (%) |
|---|---:|---:|---:|
| F0mean | 152.816743 | 150.2 | 1.742173 |
| F0std | 28.317127 | 30.7 | 7.761801 |
| F0num | 220 | 219 | 0.456621 |

MAPE file ≈ 3.320198%. Lấy dữ liệu đủ độ chính xác để tính, chỉ làm tròn kết quả cuối khi điền Sheets. Không lấy các giá trị đã in một chữ số thập phân để tính lại điểm chính xác.

| File | MAPE train chính thức (%) | File | MAPE test chính thức (%) |
|---|---:|---|---:|
| phone_F1 | 0.855533 | phone_F2 | 3.320198 |
| phone_M1 | 2.238294 | phone_M2 | 6.353411 |
| studio_F1 | 1.349492 | studio_F2 | 2.564676 |
| studio_M1 | 3.833444 | studio_M2 | 2.024333 |
| **Trung bình** | **2.069191** | **Trung bình** | **3.565654** |

Trong TEST theo thước đo mới, phone_M2 có MAPE lớn nhất: F0std lệch 11.142790%, F0num lệch 7.317073%. Trước đó phone_F2 có khó khăn theo nhãn V/UV cũ; hai đánh giá không cùng thước đo, không nên gán nguyên kết luận cũ vào bảng mới.

**100 − MAPE là điểm quy đổi, không phải tỉ lệ khung đúng.** Hai đường F0 có thể cùng mean/std/num nhưng đặt sai ở các thời điểm khác nhau. Đếm đúng số voiced cũng có thể là bỏ sót 5 và báo dư 5, chứ không phải mọi khung đều đúng. Sai số này có thể lớn hơn 100%; không tự chặn điểm về 0 nếu thầy chưa có quy định.

F1 V/UV cũ tính `2TP/(2TP+FP+FN)`, kiểm tra khung có F0 hay không, không kiểm tra tần số tại khung đó có đúng không. Macro F1 kiểm tra chéo lưu trong mô hình khoảng 0.9597; không gọi đó là F1 trên tập test chính thức có LAB ba số.

## 12. Các kết quả cũ và mới không đánh tráo cho nhau

Train chính thức 2.069191% là dự đoán trên chính tập đã dùng để học mô hình (in-sample). Kiểm tra chéo cũ là mỗi file được dự đoán bằng mô hình học từ ba file khác. Nhãn mean/std cũng đã đổi. Vì vậy số cũ và số mới khác nhau không chứng minh đã retrain hoặc cải thiện mô hình.

Test F2/M2 đã được tham khảo khi phát triển trước đó. Khi báo cáo, cần nói rõ giới hạn này. Chấm theo nhãn mới được, nhưng không khẳng định đây là kết quả khái quát hóa trên dữ liệu âm thanh hoàn toàn chưa được xem. Với dữ liệu mới của người nói, thiết bị hay nhiễu khác, độ chính xác có thể thay đổi (domain shift).

Không thể suy ra thứ hạng chính thức từ ảnh một phần lớp: chưa chắc mọi người dùng đúng dữ liệu, cùng công thức và làm tròn đúng; thầy còn xác thực. MAPE thấp hơn là tốt hơn theo thước đo này, nhưng không phải bằng chứng phương pháp mạnh nhất trên mọi dữ liệu.

## 13. Đọc mã nguồn theo đúng đường chạy

Đừng đọc toàn bộ repo từ đầu đến cuối. Đi theo đường sau:

1. `evaluate_final.py`: tìm `main`, biết tập nào được đọc, `score` tính APE và MAPE thế nào. Đây là lệnh để tái lập hai bảng chính thức; không fit mô hình.
2. `f0_amdf.py`: đọc CONFIG, `deserialize_fit`, `estimate`, `run`. Đây là chương trình chính cho AMDF, gọi các helper ở hai file khác.
3. `f0_project.py`: đọc `read_wav`, `read_lab`, `frame_features`, `plot_contour`. Chỉ đọc nhánh AMDF trước. File này còn đường chạy cơ sở ACF/YIN/Gaussian; chạy trực tiếp file này không phải chạy chương trình AMDF cuối cùng.
4. `experiments_classifier.py`: đọc `features`, `predict`, `octave_correct`, `viterbi_octaves`. Khi hiểu dự đoán mới đọc `fit` và `evaluate` để hiểu học và kiểm tra chéo.
5. `results/development/model.json`: cấu hình, trọng số, thống kê chuẩn hóa, ngưỡng đã lưu; không phải chứa đáp án test để tra tên file.
6. `results/official_evaluation/mape_train_test.json`: các dự đoán, chuẩn và phép tính đủ độ chính xác. Đây là nơi kiểm tra số đã nhập.

Ở đường đánh giá, dự đoán lấy từ âm thanh và mô hình, còn LAB được đọc để đối chiếu thống kê. Đừng nói “thuật toán dùng LAB để suy ra F0” hoặc “vì có mean/std nên nội suy ra F0 từng khung”.

Các thư viện: NumPy xử lý mảng; SciPy đọc WAV, lọc, tìm cực trị và tối ưu; Matplotlib vẽ hình. Không cần GPU cho chương trình này. Cảnh báo WAV “Chunk (non-data) not understood, skipping it” thường là bỏ qua metadata không hiểu; việc đã đọc được mẫu âm thanh và chạy ra kết quả không phải thất bại do cảnh báo đó.

## 14. Tự chạy để báo cáo

Tại thư mục gốc dự án trong PowerShell:

```powershell
python -m pip install -r requirements.txt
python evaluate_final.py --output-dir .\results\official_evaluation
```

Lệnh thứ hai dùng mô hình đã lưu, xuất kết quả cho cả train và test với LAB ba số. Nếu chạy bản nộp tối giản thì mở thư mục đó và chạy `python evaluate_final.py`, hoặc dùng `CHAY_NGAY.bat`. Bộ tối giản nằm trong `deliverables/MSSV-HoTen`; cần đặt tên đúng MSSV-HoTen khi nộp. Không tự chạy `train` hay `all` ngay trước báo cáo vì không cần thay mô hình.

Khi dự đoán một tập âm thanh khác:

```powershell
python f0_amdf.py run --test-dir "C:\duong-dan\thu-muc-WAV"
```

Kiểm tra các WAV và LAB cùng tên. Khi không có LAB, vẫn có thể dự đoán và vẽ, nhưng không có số chuẩn để chấm. Khi LAB chỉ có ba số, vẫn có ba sai số thống kê nhưng không có F1 V/UV.

Nên chuẩn bị trước: bản code và model chạy được, dataset đúng, JSON/CSV kết quả, 4 hình test, file KQ_Train_Test.docx, slide đã sửa. Nếu máy thầy chưa cài thư viện thì cần cài requirements; không hứa chạy được trên mọi máy chỉ bằng mở một file. Kết quả lưu sẵn giúp trình bày khi gặp vấn đề môi trường, không thay thế yêu cầu tái lập bằng chương trình.

Slide hiện có: `deliverables/Slide_BT2_F0_AMDF_ChinhThuc.pptx`. Báo cáo bảng chính thức: `deliverables/MSSV-HoTen/KQ_Train_Test.docx`. Bản cũ được giữ trong archive, không nhầm lại với bản chính thức.

## 15. Đo T0 thủ công để thật sự hiểu

Chọn một đoạn hữu thanh rõ, zoom waveform. Tìm hai điểm cùng pha liên tiếp, ví dụ hai đỉnh tương ứng của hai chu kỳ gần nhau. Không chọn hai đỉnh nhỏ khác nhau trong cùng một chu kỳ. Ghi t1, t2 và lấy T0 = t2 - t1, báo đến 0.1 ms theo đề.

Ví dụ t1 = 1.0216 s và t2 = 1.0299 s → T0 = 8.3 ms → F0 ≈ 120.5 Hz. Đây là ví dụ minh họa đã chuẩn bị, bạn cần tự mở tín hiệu để xác nhận các mốc trước khi nói mình đã đo. F0 của một chu kỳ ở một thời điểm không nhất thiết bằng F0mean cả file. Đo nhiều chu kỳ rồi chia số chu kỳ có thể là kiểm tra phụ giúp giảm sai số, nhưng vẫn trình bày rõ cách đo một chu kỳ theo yêu cầu.

## 16. Cách trình bày và câu hỏi có thể gặp

Một bài trình bày khoảng 7–10 phút nếu thầy không quy định khác:

1. Nêu đầu vào/đầu ra, T0 và F0 (1 phút).
2. Hình một khung voiced và một khung unvoiced, giải thích dịch sóng/đáy AMDF (2 phút).
3. Quy trình code, 25/10 ms, 70–400 Hz, phân loại logistic và hậu xử lý (2 phút).
4. Dữ liệu cũ học mô hình, nhãn mới chấm ba thống kê; thừa nhận nhầm thư mục đã nộp (1 phút).
5. Hai bảng chính thức, cách tính MAPE và kết quả 2/4; xem contour test, giới hạn (1–2 phút).
6. Chạy một lệnh cho thầy kiểm tra (thời gian tùy máy).

Các câu hỏi và ý trả lời để luyện, không phải bài đọc thuộc:

| Thầy hỏi | Ý phải giải thích được |
|---|---|
| Tìm F0 bằng gì? | Tìm chu kỳ bằng đáy AMDF, đổi lag sang Hz, chỉ giữ khung voiced. |
| AMDF khác ACF? | Chênh lệch tuyệt đối → đáy; tổng tích → đỉnh. |
| Tại sao bỏ lag 0? | Dịch 0 luôn trùng chính nó, không thể suy ra chu kỳ hữu hạn. |
| 16000 Hz có phải F0? | Đó là fs, số mẫu/giây; F0 là số chu kỳ/giây. |
| 25 ms và 10 ms là gì? | Độ dài khung và bước dịch; chồng 15 ms. |
| Tại sao giới hạn 70–400? | Theo bài để loại ứng viên ngoài phạm vi; chuyển sang miền lag. |
| 0.35 và 0.605 khác nhau? | Chọn đáy AMDF và ngưỡng xác suất logistic. |
| Có phải chỉ dùng Gaussian? | Không; Gaussian là baseline cũ, bản cuối dùng logistic hai đặc trưng. |
| Train học cái gì? | Trọng số và ngưỡng V/non-V, nhãn tại tâm khung; AMDF vẫn là công thức cố định. |
| Nhãn LAB ba số train lại được như trước không? | Không đủ nhãn từng khung cho classifier đang dùng; chỉ chấm thống kê. |
| Vì sao không có F1 mới? | Không có mốc V/UV để tính TP/FP/FN. |
| Vì sao sửa octave? | D chọn bội chu kỳ/hài gây F0/2 hoặc 2F0; lân cận hỗ trợ chọn đường đi. |
| Có làm mượt quá mức? | Có nguy cơ xóa biến động thật, giảm std; cần thừa nhận giới hạn. |
| F0num = 220 là 220 chu kỳ? | Không, là 220 khung có F0 hợp lệ. |
| 9.6 là độ chính xác 96%? | Là quy đổi ba sai số thống kê, không phải tỉ lệ khung pitch đúng. |
| Có tối ưu trên test? | Âm thanh test cũ đã được tham khảo trong phát triển; không gọi là test mù. |
| Bạn dùng AI bao nhiêu? | Nói đúng AI hỗ trợ phần nào; chứng minh phần hiện hiểu bằng chạy và giải thích. |
| Sao kết quả nộp trước khác? | Nhầm train cập nhật là test, nay dùng đúng F2/M2 và nhãn mới, model không đổi. |

Nếu chưa biết: nói “Phần này em chưa hiểu chắc, em xin chỉ đúng hàm xử lý và trình bày phần em đã kiểm tra.” Không bịa lời giải vì sợ bị hỏi tiếp.

## 17. Kế hoạch học trong một tuần

**Ngày 1:** đọc mục 2–4; tự tính T0/F0/fs/N/H bằng giấy. Nghe và xem một đoạn voiced/unvoiced. Giải thích không nhìn tài liệu: một khung khác một chu kỳ thế nào.

**Ngày 2:** đọc mục 5–6; tự tính AMDF cho dãy tám mẫu. Dùng minh họa dịch sóng, thử một chu kỳ và hai chu kỳ; giải thích lỗi octave. Đọc nhánh AMDF trong frame_features.

**Ngày 3:** đọc mục 7–9; hiểu hai đặc trưng, P(voiced), model.json, train/run/evaluate. Vẽ sơ đồ bằng giấy, chỉ ra nơi có và không dùng LAB.

**Ngày 4:** đọc mục 10–12; tự tính mean/std/num và một hàng MAPE. Nhận ra F1, MAPE, điểm quy đổi đo các việc khác nhau. Đọc predict và score.

**Ngày 5:** tự chạy evaluate_final, mở JSON và hình test, kiểm tra bảng khớp. Zoom và đo một T0 thủ công. Ghi chỗ nào còn không hiểu để hỏi.

**Ngày 6:** tập nói 7–10 phút với slide đã sửa; không đọc đoạn mã hoặc đọc slide. Nhờ người khác hỏi ngẫu nhiên 5 câu trong mục 16.

**Ngày 7:** diễn tập chạy từ thư mục nộp, chuẩn bị file đúng phiên bản, ghi số chính xác, chuẩn bị lời đính chính. Không thêm thuật toán hoặc thay tham số sát giờ nếu chưa kiểm chứng.

## 18. Bài tự kiểm tra, có đáp án để đối chiếu

Đừng nhìn đáp án ngay. Bạn chỉ cần làm đúng sáu bài này trước khi chuyển sang câu hỏi sâu.

1. fs = 16000 Hz, lag = 100 mẫu. T0 và F0 bằng bao nhiêu?
2. F0 = 250 Hz, T0 bằng bao nhiêu ms? Khung 25 ms chứa khoảng bao nhiêu chu kỳ?
3. Một file có 1000 khung, chỉ 300 khung giữ F0. F0num bằng bao nhiêu? Có phải có 300 chu kỳ trong file không?
4. F0 = `[100,110,120,NaN]`. Mean, std ddof=0 và num bằng bao nhiêu?
5. Chuẩn mean=200 Hz, dự đoán=210 Hz; chuẩn std=20 Hz, dự đoán=18 Hz; chuẩn num=100, dự đoán=110. MAPE file bằng bao nhiêu?
6. LAB chỉ có mean/std/num. Có thể tính F1 voiced và sai số F0 mỗi khung không?

Đáp án: (1) 6.25 ms, 160 Hz. (2) 4 ms, 6.25 chu kỳ. (3) 300 khung hữu thanh, không phải số chu kỳ. (4) 110 Hz, khoảng 8.165 Hz, 3. (5) Các APE là 5%,10%,10%, trung bình 8.333333%. (6) Không có đủ nhãn chi tiết để tính hai đánh giá đó; vẫn chấm được ba thống kê.

## 19. Nguồn đọc thêm

Đọc code thực tế là ưu tiên để báo cáo dự án này; không dùng tài liệu tổng quát để gán cho code các bước không có.

- Praat, Pitch: https://www.fon.hum.uva.nl/praat/manual/Pitch.html — khung theo thời gian và các ứng viên chu kỳ.
- SciPy, find_peaks: https://docs.scipy.org/doc/scipy-1.17.0/reference/generated/scipy.signal.find_peaks.html — tìm cực đại cục bộ; đổi dấu để tìm cực tiểu.
- Paul Boersma (1993), Accurate short-term analysis of the fundamental frequency and the harmonics-to-noise ratio: https://fon.hum.uva.nl/paul/papers/Proceedings_1993.pdf — nền tảng chu kỳ, tương quan và các lỗi ứng viên.

Các kết quả số trong tài liệu lấy từ `results/official_evaluation/mape_train_test.json`, cấu hình và trọng số từ `results/development/model.json`, không lấy từ ảnh điểm của lớp.
