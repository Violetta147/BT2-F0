> Notebook lịch sử chỉ trình bày AMDF. Bản chính hiện tại so sánh ba thuật toán: xem README ở thư mục gốc.

# Cách trình bày BT2 bằng notebook

## Chạy một file trên Google Colab

Dùng **`AMDF_Colab.ipynb`**. File này đã gói cả code, tám WAV/LAB chính thức và mô hình; không cần upload thêm thư mục dữ liệu hoặc kết nối Drive.

1. Vào `https://colab.research.google.com`, chọn **Upload notebook** và chọn file trên.
2. Chọn **Runtime → Run all** (Môi trường thời gian chạy → Chạy tất cả).
3. Sau khi chạy xong, trình bày các mục 1–6. Cell đầu giải nén gói có sẵn trong notebook; các cell tiếp theo tính lại từ WAV. Mô hình giữ nguyên.

Các hình/bảng cũng đã lưu sẵn để xem. Gói bên trong có SHA-256 để đối chiếu; code Python gốc có thể xem ở mục E. Notebook đã được kiểm tra chạy toàn bộ từ một thư mục trống trên máy; chưa kiểm tra trực tiếp bằng phiên Colab trực tuyến.

## Chạy trên máy cá nhân (tuỳ chọn)

Mở `AMDF_local.ipynb` bằng VS Code hoặc Jupyter. Chọn kernel **base**, vì bạn vừa chạy chương trình thành công trong môi trường này. Chạy **Run All** trước buổi báo cáo; notebook đã lưu output để xem khi mở. Mô hình được giữ nguyên, không train lại.

Nếu VS Code báo kernel thiếu ipykernel, mở PowerShell trong môi trường base và chạy `python -m pip install ipykernel`, rồi chọn lại kernel. Ba thư viện tính toán đã nằm trong `requirements.txt`.

## Trình bày chính: 6 mục, khoảng 8–10 phút

Thời lượng này là gợi ý; làm theo thời lượng thầy quy định nếu có.

| Mục trong notebook | Bạn cần nói | Thời gian gợi ý |
|---|---|---:|
| 1. Đầu vào và tham số | WAV thành các khung; AMDF tìm chu kỳ, logistic quyết định hữu thanh; 25 ms / 10 ms / 70–400 Hz | 1 phút |
| 2. Waveform và khung | Đâu là khung 25 ms, vì sao hai khung liên tiếp chồng nhau | 1 phút |
| 3. Hai ví dụ AMDF | Đáy thấp giúp tìm chu kỳ; v khoảng 120 Hz; uv vẫn có ứng viên nhưng F0 cuối không xác định | 2 phút |
| 4. Logistic và hậu xử lý | Hai đặc trưng, ngưỡng 0,605; trước/sau làm mượt và sửa octave | 1–2 phút |
| 5. Bốn contour test | Trục ngang là thời gian, trục dọc Hz; khung không giữ F0 được để trống | 1 phút |
| 6. Hai bảng MAPE | Ba APE mỗi file, trung bình cả tập; train 2,069191%, test 3,565654%; Sheets 2 và 4 | 1–2 phút |

Bạn có thể chạy Run All khi thầy yêu cầu tái lập. Khi trình bày, cuộn theo từng mục; code dài có thể thu gọn bằng chức năng của VS Code/Jupyter, mở lại khi thầy hỏi. Trình bày ý nghĩa kết quả trước, rồi chỉ dòng code tạo ra nó.

## Những phần mở khi thầy hỏi

- **Phụ lục A:** nhãn train cũ, phân bố độ tuần hoàn và đường F1 khi khảo sát ngưỡng. Đây là tính toán trên train với trọng số cuối, không phải kiểm tra chéo.
- **Phụ lục B:** kết quả kiểm tra chéo lịch sử đã lưu, ba file học/một file kiểm tra.
- **Phụ lục C:** đo một chu kỳ thủ công. Hai mốc mặc định là gợi ý; cần tự zoom, xác nhận, sửa lại trước khi nhận là số đo của mình.
- **Phụ lục D:** hàm/file để mở code theo câu hỏi của thầy.

## Cần nói rõ về số đã nộp và cách đánh giá

“Em đã nhầm train cập nhật nhãn là test. Bản đánh giá này dùng đúng hai thư mục và giữ nguyên mô hình. Em xin đính chính train 2%, test 4%.” Việc thầy cho sửa bài/điểm cần thầy xác nhận. Nói đúng AI đã hỗ trợ phần nào và phần nào bản thân đã hiểu.

Train chính thức là dự đoán trên tập đã dùng để học. Âm thanh test F2/M2 đã được tham khảo trong phát triển, nên không gọi là test mù. LAB mới chỉ có ba thống kê; F1 V/UV và sai số pitch từng khung không tính được từ các LAB này. Điểm quy đổi 9,6 không phải tỉ lệ 96,4% khung pitch đúng.

## Một việc chuẩn bị trước buổi báo cáo

Tự trình bày **mục 3** bằng lời của mình trong khoảng hai phút. Bạn phải chỉ được: hai trục của AMDF, đáy đang chọn, cách đổi độ trễ sang Hz, vì sao khung uv không được giữ F0. Làm xong phần này rồi mới tập các mục tiếp theo.
