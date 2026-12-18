# 8 Ball Pool – Ultimate Analyzer

Ứng dụng Python/Streamlit phân tích hình học cú đánh bi-a 2D.

## Tính năng
- Bàn 2:1, 6 lỗ và tọa độ chuẩn hóa.
- Ghost Ball, điểm tiếp xúc và góc cắt.
- Hướng đi bi mục tiêu và hướng tiếp tuyến bi cái sau va chạm.
- Mô phỏng quỹ đạo theo góc bắn, lực, xoáy; va chạm bi và phản xạ băng gần đúng.
- Tính điểm chạm băng một lần bằng phương pháp ảnh gương.
- Tải ảnh tham chiếu bàn đấu.

## Cài đặt
Khuyến nghị Python 3.11 trở lên.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

Mở địa chỉ localhost mà Streamlit hiển thị trong terminal.

## Quy ước tọa độ
- Bàn có chiều rộng X = 2.0 và chiều cao Y = 1.0.
- Gốc tọa độ ở góc dưới bên trái.
- Sáu lỗ: (0,0), (1,0), (2,0), (0,1), (1,1), (2,1).
- Bán kính bi mặc định: 0.028 đơn vị.

## Cách sử dụng
1. Nhập tọa độ tâm bi cái và bi mục tiêu.
2. Chọn lỗ cần đánh.
3. Điều chỉnh lực và xoáy ở thanh bên.
4. Quan sát đường ngắm, bi ảo, đường bi mục tiêu và quỹ đạo bi cái.
5. Chọn băng để tính điểm phản xạ lý tưởng.

## Giới hạn quan trọng
Đây là mô hình hình học/vật lý gần đúng, không phải bản sao engine của Miniclip. Các hệ số lực, xoáy, độ bật băng phải được hiệu chỉnh bằng thử nghiệm trong game. Ảnh tải lên hiện chỉ dùng làm tham chiếu, chưa có nhận diện bi tự động.

## Nhận diện cơ (thử nghiệm)
- Tải ảnh màn hình có tên cơ và các thanh Force/Aim/Spin/Time.
- Nếu đã cài `pytesseract` và Tesseract OCR, ứng dụng đọc chữ và gợi ý chỉ số.
- Xác nhận/chỉnh lại các chỉ số bằng thanh trượt trước khi mô phỏng.
- Cơ chế quy đổi Force/Spin trong bản này là hệ số mô phỏng ban đầu, chưa phải công thức chính thức của Miniclip.
- Aim/Time được lưu làm thông tin cơ; không được dùng để giả định thay đổi lực vật lý.

## Danh mục cơ tham khảo
- `cue_catalog.json` chứa 112 tên cơ thu thập từ danh mục Miniclip.
- Các trường Force/Aim/Spin/Time để trống có chủ đích vì stat thay đổi theo cấp nâng cấp và không được nguồn danh mục công khai xác nhận cho từng cơ.
- Trong ứng dụng có thể tra cứu tên cơ; nhập/xác nhận stat theo ảnh giao diện trong game.


## Giao diện client thích ứng điện thoại / iPad
- Lần đầu mở ứng dụng, màn hình chào sẽ hỏi người dùng đang sử dụng điện thoại hay iPad/máy tính bảng.
- Chọn **Điện thoại** để chuyển các cụm điều khiển và cột nội dung thành bố cục một cột, nút và chữ dễ chạm.
- Chọn **iPad / Máy tính bảng** để bố cục hai cột tận dụng màn hình rộng hơn.
- Có thể đổi hồ sơ thiết bị trong thanh bên tại **Cài đặt giao diện**; ứng dụng sẽ tải lại với bố cục tương ứng.
- Giao diện dùng nền tối, điểm nhấn tím/xanh và các khối bo góc theo ảnh tham khảo.
- Đây là giao diện Streamlit chạy trong trình duyệt/WebView; lựa chọn thiết bị là hồ sơ bố cục do người dùng chọn, không phải phép nhận diện phần cứng tuyệt đối.


### Hỗ trợ thiết bị Android
Màn hình chọn thiết bị có hai hồ sơ: **Android điện thoại** và **Android Pad / Máy tính bảng**. Cả hai dùng chung ứng dụng; hồ sơ chỉ điều chỉnh cách sắp xếp giao diện cho kích thước màn hình. Trên Android, có thể mở Streamlit client bằng Chrome hoặc WebView có kết nối tới máy chạy ứng dụng.
