# Cyberpunk: Rebellion — Tín hiệu cuối cùng

Neo City, năm 2077. Điều khiển GHOST bằng bàn phím hoặc cử chỉ tay, sống sót trong vòng phong tỏa và hạ NEXUS.

![Menu trò chơi](docs/screens/menu-gesture.png)

[Survival](docs/screens/survival-960x540.png) · [Neural Core](docs/screens/core-1366x768.png) · [Robot](docs/screens/robots-1600x900.png) · [Hoàn thành màn](docs/screens/journey-1920x1080.png) · [NEXUS](docs/screens/nexus-2560x1440.png)

Trong trận, nhấn **C** để ẩn hoặc hiện camera. Nhấp vào khung nhận diện để đổi kích thước. Trong **Cài đặt → Đồ họa**, tắt chuyển động chi tiết và nháy sáng nếu cần. Khi chạy từ `play.bat` hoặc `main.py`, lỗi camera và ngoại lệ chưa xử lý được ghi vào `game.log`.

## Âm thanh Neo City

Mỗi màn Survival có hai bản nhạc. Khi đạt 75% thời lượng, game chuyển sang bản cao trào. NEXUS có ba phần nhạc **The Final Rebellion**. Từ sảnh, mở [Cài đặt → Âm thanh](docs/screens/audio.png) để nghe thử tám nhóm âm lượng, tắt nhạc cao trào hoặc phản hồi cử chỉ. Muốn tắt riêng cảnh báo, đặt thanh Cảnh báo về 0%.

Xem [danh mục âm thanh và cách tạo lại tài nguyên](docs/audio.md). Game đã kèm các tệp OGG và WAV.

## Chạy trên Windows

1. Cài Python 3.12 bản 64 bit. Chạy `setup.bat` lần đầu hoặc sau khi `requirements.txt` thay đổi. Bộ cài dùng Internet để tạo môi trường riêng trong `.venv` và cài các thư viện.
2. Mở `play.bat`. Chọn **Hướng dẫn** để xem hình kỹ năng, robot và cách ra chiêu.
3. Muốn chơi hoàn toàn bằng bàn phím, chạy `play.bat --no-camera` trong Command Prompt. Để chỉ định camera, dùng `play.bat --camera 1` hoặc vào **Cài đặt → Camera**.

Nếu mở game từ PowerShell, dùng `.` cùng dấu gạch chéo ngược trước tên tệp, ví dụ `.\play.bat --no-camera`.

## Luyện tập kỹ năng tùy chọn

Game thêm kỹ năng vào kho ngay khi vòng quay Neural Core dừng hoặc bạn nhận thưởng qua màn. Bạn có thể dùng ngay bằng phím 1–4 hoặc cử chỉ. Không cần webcam để nhận thưởng.

- **Tab** hoặc **Esc** bỏ qua hướng dẫn và tiếp tục. Bạn vẫn giữ kỹ năng dù đang tập dở hoặc camera mất kết nối.
- **Enter** trên thẻ thưởng mở bài luyện tập. Thực hiện đúng ba lần liên tiếp để ghi nhận hoàn thành. Nhấn Enter khi đã hoàn thành hoặc Tab để rời bài bất cứ lúc nào.
- **I** mở kho trong Survival hoặc Commander Hunt. Chọn kỹ năng rồi nhấn **Luyện tập** hoặc Enter. Khi quay lại kho, nhấn I hoặc Esc để trở về trận. Trong sảnh, chọn **Danh sách kỹ năng** để tập cả chiêu chưa sở hữu.

[Thẻ nhận kỹ năng](docs/screens/optional-reward.png) · [Bài luyện tập](docs/screens/verification.png) · [Kho kỹ năng](docs/screens/optional-inventory.png) · [Hướng dẫn cử chỉ](docs/gestures.md)

## Cử chỉ 3.0 và phòng tập

- [Điều chỉnh joystick](docs/screens/joystick.png) tại **Cài đặt → Điều khiển**. Chọn **Hiệu chỉnh tay trái**, giữ yên khoảng 1,3 giây rồi xác nhận. Chấm xanh trong vòng vàng giúp GHOST đứng yên. Di chuyển đến vòng cyan để đạt tốc độ tối đa.

- Mở [Cài đặt → Cử chỉ](docs/screens/natural.png). Chế độ **Thoải mái** mặc định chờ 2,5 giây giữa hai bước, với hai ngoại lệ bên dưới. Chuyển bước ngay khi biểu tượng sáng xanh. Trong trận, chỉ Energy Blast cho phép giữ để lặp.
- **Black Hole (16 năng lượng)** — Chụm ngón → Xòe tay tự nhiên. Giữ cổ tay tại chỗ để tránh kéo xuống thành Gravity Pull.
- **Thunder Storm (20 năng lượng)** — OK → Hai ngón chữ V. Chờ OK sáng xanh trước khi chuyển sang chữ V.
- Hai chiêu này giữ mỗi bước 150 ms, chờ bước tiếp theo tối đa 3 giây, tổng tối đa 5 giây. Thả lỏng hoặc đổi tư thế để làm lại ngay trong khung hình.
- Chọn **Hiệu chỉnh tay phải** để đo 7 tư thế tay phải tự nhiên (xòe tay, chụm ngón, nắm nhẹ, trỏ, chữ V, móng vuốt, thả lỏng). Có thể chọn **Cả hai tay** để đo thêm tâm joystick. Nhấn **MENU ADMIN** (hoặc **F4**) để chọn bất kỳ màn chơi, đấu trùm NEXUS hoặc lấy kỹ năng tùy thích.
- Trong hướng dẫn và phòng tập, năng lượng luôn đầy, kỹ năng không có hồi chiêu. Mở **Phòng luyện tập**, chọn biểu tượng kỹ năng, chọn 10 hoặc 20 lượt. Thả tay phải về trung tính rồi nhấn **T** cho từng lượt. **Kết quả → Xuất CSV** lưu trong `reports/`. Nhấn **R** để đặt lại phòng, **Esc** để rời phòng.
- **F2** bật bảng phản hồi. **F3** bật chẩn đoán chi tiết. **C** chỉ ẩn hình xem trước, camera vẫn nhận cử chỉ.
- **Học cách chơi** mở lại bài hướng dẫn. Có thể bỏ qua nếu chơi bằng bàn phím. **Hồ sơ Neo City** lưu thành tựu, thống kê và mở hồ sơ sau khi vượt qua từng khu vực.

[Xem bảng 15 kỹ năng và quy trình đánh giá](docs/gestures.md) · [Phòng luyện tập](docs/screens/training.png) · [Hồ sơ](docs/screens/archive.png)

## Cách chơi

| Tình huống | Thao tác |
|---|---|
| Sảnh | Enter chọn mục, H mở hướng dẫn, T vào phòng tập, G học cách chơi, J mở hồ sơ |
| Phòng tập | [ và ] đổi chiêu, T bắt đầu một lượt đo, R đặt lại phòng, P tạm dừng, Esc rời phòng |
| Hội thoại | Enter hoặc phím cách hiện hết chữ và chuyển trang. S hoặc Esc bỏ qua |
| Di chuyển | WASD, phím mũi tên hoặc tay trái quanh vòng tròn camera |
| Dùng kỹ năng | Phím 1–4 hoặc cử chỉ tay phải. Tab đổi nhóm khi sinh tồn |
| Trong trận | P hoặc Esc tạm dừng. C bật hoặc ẩn hình camera |
| Nhận lõi kỹ năng | Chờ vòng quay dừng để nhận chiêu. Tab tiếp tục, Enter luyện tập |
| Hoàn thành màn | N đi tiếp. Từ cuối màn 2, nhấn B để chuẩn bị đấu NEXUS |
| Chọn bộ kỹ năng | Dùng chuột hoặc ↑ ↓ và phím cách. Chọn đúng 3 kỹ năng rồi nhấn Enter |

Ở trong vòng bo tới hết giờ để qua màn. Hai màn đầu mở thêm hai kỹ năng phổ thông. Các màn 3–5 giúp bạn chuẩn bị thêm trước khi đấu NEXUS. Hạ NEXUS khi GHOST còn sống để thắng.

Tổng thời gian sinh tồn là 5 phút (300 giây). Ba kỹ năng phổ thông đều tốn 2 năng lượng mỗi lần dùng. Phòng luyện tập và hướng dẫn không trừ năng lượng. Sau hai màn (75 giây), bạn có thể đấu NEXUS. Mỗi màn có một Neural Core xuất hiện ở 20–40% thời lượng. Lõi tồn tại lần lượt 17, 16, 15, 14 và 12 giây. Vòng đếm ngược chuyển vàng khi còn 5 giây, chuyển đỏ và phát một tiếng báo nhẹ khi còn 3 giây. Nhặt trước khi hết giờ vì lõi không xuất hiện lại. Xem [chi phí 15 kỹ năng và sát thương robot](docs/balance.md).

<!-- sync:start -->
## Thông số hiện tại

- 5 màn sinh tồn kéo dài lần lượt 30, 45, 60, 75, 90 giây.
- 15 kỹ năng, 10 loại robot và 4 vật phẩm năng lượng.
- GHOST có 100 năng lượng. Sau 0,8 giây ngừng ra chiêu, hồi 5 điểm mỗi giây. Sang màn mới được cộng tối đa 20 điểm.
- Môi trường cài đặt dùng `pygame==2.6.1`, `numpy==1.26.4`, `opencv-contrib-python==4.11.0.86`, `mediapipe==0.10.21`.
<!-- sync:end -->

## Cài đặt và dữ liệu

- **Cài đặt → Màn hình** cho phép đổi độ phân giải, chế độ cửa sổ, tỷ lệ giao diện và giới hạn khung hình. Sau khi áp dụng, nhấn Enter để giữ hoặc Esc để hoàn tác. Game tự khôi phục sau 15 giây nếu chưa xác nhận.
- Game lưu tùy chọn cá nhân vào `config/settings.json`. Các mục mới chưa có trong tệp sẽ dùng mặc định. Để đặt lại toàn bộ, đóng game, đổi tên tệp cá nhân thành `settings.backup.json` rồi mở lại.
- [Cấu hình mẫu](config/settings.example.json) dùng khi chia sẻ dự án. Không cần gửi cấu hình cá nhân, thư mục `.venv` hay bộ nhớ đệm.
- Khi camera không hoạt động, kiểm tra quyền camera trên Windows và đóng các ứng dụng đang dùng thiết bị. Trong game, chọn **Quét camera** rồi **Thử lại camera**.

## Cấu trúc dự án

| Đường dẫn | Nội dung |
|---|---|
| `main.py` | Điểm chạy game, vòng lặp, xử lý trận đấu và luồng camera |
| `game/` | Giao diện, cấu hình, bản đồ, kỹ năng, cân bằng và cốt truyện |
| `assets/` | Nhân vật, [robot](assets/enemies/README.md), [kỹ năng](assets/skills/README.md), vật phẩm và [năng lượng](assets/energy/README.md) |
| `config/` | Cấu hình mẫu và tùy chọn cá nhân |
| `docs/` | [Bảng cân bằng](docs/balance.md), ảnh menu và yêu cầu thiết kế gốc |
| `tests/` | Kiểm thử tự động bằng unittest |
| `tools/` | Đồng bộ tài liệu và kiểm tra cấu hình mẫu |

## Bảo trì

Chạy từ thư mục chứa `main.py`. Nếu đã chạy bộ cài, có thể thay `python` bằng `.venv\Scripts\python.exe`.

```powershell
python -B -m tools.sync
python -B -m tools.sync --check
python -B -m unittest discover -v
```

Lệnh đầu đồng bộ số liệu và cấu hình mẫu. Lệnh thứ hai chỉ kiểm tra. Các phiên bản thư viện được khai báo tại [requirements.txt](requirements.txt). Khi nâng thư viện, cập nhật tệp này rồi chạy lại bộ cài và kiểm thử. Chỉ dùng một gói OpenCV cung cấp `cv2` trong môi trường game.
