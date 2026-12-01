# Mã nguồn slide cuối

`../BT2_ACF_AMDF_Cepstrum.pptx` là bản đã kiểm tra và dùng để nộp.
Không cần chạy mã dựng slide để đánh giá thuật toán.

- `build_slides.mjs`: bố cục, bảng và biểu đồ chỉnh sửa được.
- `evidence.json`: snapshot số liệu dùng dựng slide.
- `notes.json`: ghi chú thuyết trình của 25 slide.
- `patch_math.ps1`: Equation Office với cận tổng xếp trên/dưới.
- `render_powerpoint.ps1`: mở PowerPoint và xuất PNG kiểm tra.
- `validation_original.json`: biên bản của bản PPTX cuối trước khi dọn thư mục.

Quá trình dựng dùng `@oai/artifact-tool` trong runtime Presentations của Codex,
Node.js và PowerPoint/Microsoft Office trên Windows. Những công cụ này không
thuộc các thư viện Python cần để chạy bài tập. Cấu hình các biến môi trường:

- `CODEX_PRESENTATION_SKILL`: đường dẫn skill Presentations đã cài.
- `RUNTIME_PYTHON`: Python trong runtime của skill.
- `RUNTIME_NODE_MODULES`: các gói Node đi kèm runtime.
- `BT2_SLIDE_REVISION`: tên phiên bản mới, tránh ghi đè bản đã kiểm tra.

Khi Node đã nạp được `@oai/artifact-tool`:

```powershell
node presentation/source/build_slides.mjs
```

File trung gian ở `.build/presentation`, bản xuất mới ở
`presentation/BT2_rebuilt_<version>.pptx`. Cần render và xem lại trước khi
thay slide cuối. Việc dọn thư mục không thay nội dung PPTX đã nộp.
