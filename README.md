# darkwar-auto

Bot tự động thao tác Dark War bản PC trên Windows. Bot nhận diện nút bằng ảnh mẫu trong `templates/` trước khi bấm.

> Game có thể cấm phần mềm tự động. Dùng tài khoản phụ và tự kiểm tra điều khoản của game trước khi chạy.

## Yêu cầu

- Windows 10/11
- Python 3.10 trở lên
- Dark War bản PC, chạy toàn màn hình ở 1920x1080

## Cài đặt

1. Cài Python từ [python.org](https://www.python.org/downloads/windows/), bật tùy chọn **Add Python to PATH**.
2. Tải mã nguồn bằng nút **Code → Download ZIP** rồi giải nén, hoặc chạy:

   ```powershell
   git clone https://github.com/anduongnguyen/darkwar-auto.git
   cd darkwar-auto
   ```

3. Cài thư viện:

   ```powershell
   py -m pip install -r requirements.txt
   ```

4. Mở Dark War, đặt game ở màn hình chính và giữ cửa sổ game ở trước.
5. Chạy `auto.bat` để mở giao diện, hoặc `auto-cli.bat` để chọn chế độ dòng lệnh.

Nếu lệnh `py` không hoạt động, cài lại Python và bật **Add Python to PATH**.

## Chế độ chạy

- `auto.bat`: giao diện để chọn chăm sóc tài khoản, đánh zombie hoặc đánh mục tiêu một lần.
- `auto-cli.bat`: chọn chỉ chăm sóc tài khoản hoặc chăm sóc và đánh zombie.
- `python bot.py --no-rally`: chỉ chăm sóc tài khoản.
- `python bot.py --max 7`: dừng sau tối đa 7 lần tập kết.
- Nhấn **F10** để dừng bot.

### Đánh mục tiêu một lần

Trong giao diện, tích **Auto đánh mục tiêu 1 lần rồi Trở về** và nhập tọa độ mục tiêu trên màn hình game 1920×1080. Bot bấm mục tiêu, **Công**, **Hành Quân**, chờ 0,30 giây rồi bấm **Trở về** một lần. Thời gian này dựa trên hành trình 0,50 giây và thao tác trước khi tới 0,20 giây. Chế độ này dùng đội hình đang chọn trong game; hãy kiểm tra lại tọa độ, mục tiêu và đội hình trước khi bấm **BẮT ĐẦU**. Nhấn **DỪNG** hoặc **Esc** để hủy.

Bot chỉ được thiết kế cho độ phân giải 1920x1080 và Windows scaling 125%. Cửa sổ game cần ở phía trước; khi chuyển sang ứng dụng khác bot sẽ tạm dừng.

## Ghi thao tác

`ghi.bat` mở công cụ ghi màn hình và thao tác chuột/bàn phím. Nhấn **F9** để đánh dấu từng bước, **F10** để dừng. Bản ghi được lưu cục bộ trong `recordings/`; không chia sẻ bản ghi nếu chưa xem lại vì có thể chứa thông tin tài khoản trên màn hình.

## Tệp được tạo khi chạy

- `bot_logs/`: nhật ký và ảnh chụp lỗi.
- `recordings/`: phiên ghi thao tác.

Các thư mục này bị Git bỏ qua để tránh tải dữ liệu cá nhân lên repo.

