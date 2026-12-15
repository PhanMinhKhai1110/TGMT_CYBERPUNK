# Cyberpunk: Rebellion — Cân bằng và hiển thị

## Robot

Chỉ số ở màn 1. Tốc độ tính bằng đơn vị thế giới mỗi giây. Khoảng đánh là thời gian giữa hai lần gây sát thương khi tiếp xúc.

| Robot | Máu | Sát thương tiếp xúc | Tốc độ | Khoảng đánh (giây) |
|---|---:|---:|---:|---:|
| Sentinel | 53 → 64 | 14 → 16 | 75 → 83 | 0,8 → 0,64 |
| Runner | 30 → 34 | 10 → 11 | 100 → 123 | 0,8 → 0,7 |
| Titan | 76 → 101 | 18 → 20 | 52 → 54 | 0,8 → 0,76 |
| Scout Drone | 30 → 35 | 10 → 11 | 100 → 118 | 0,8 → 0,69 |
| Bomber | 53 → 62 | 14 → 18 | 75 → 84 | 0,8 → 0,72 |
| Laser Turret | 53 → 61 | 14 → 15 | 75 → 78 | 0,8 → 0,72 |
| Launcher | 76 → 90 | 18 → 20 | 52 → 56 | 0,8 → 0,72 |
| Phantom | 30 → 36 | 10 → 12 | 100 → 117 | 0,8 → 0,67 |
| Repair Unit | 53 → 67 | 14 → 15 | 75 → 81 | 0,8 → 0,71 |
| Executioner | 76 → 96 | 18 → 22 | 52 → 61 | 0,8 → 0,65 |

Máu, sát thương tiếp xúc và tốc độ vẫn tăng theo số màn như trước. Từ màn 2, mỗi màn cộng thêm lần lượt 22%, 15% và 5% chỉ số gốc.

| Robot | Sát thương mỗi viên | Thời gian giữa hai lần bắn (giây) |
|---|---:|---:|
| Laser Turret | 8 → 9 | 2,3 → 1,9 |
| Launcher | 12 → 14 | 3 → 2,6 |

Tốc độ đạn giữ nguyên. Bomber, Repair Unit, Phantom và Launcher không có sẵn hành vi tự nổ, sửa chữa, tự né hoặc gây sát thương diện rộng. Bản cập nhật chỉ điều chỉnh các thuộc tính đang có.

## Mật độ quái trong chế độ sinh tồn

| Màn | Quái mỗi phút lúc đầu | Quái mỗi phút lúc cuối | Giới hạn đầu màn | Giới hạn cuối màn |
|---|---:|---:|---:|---:|
| 1 | 15 → 18,75 | 150 → 33,75 | 8 → 10 | 22 → 29 |
| 2 | 20 → 25 | 200 → 45 | 11 → 14 | 31 → 40 |
| 3 | 25 → 31,25 | 250 → 56,25 | 14 → 18 | 39 → 51 |
| 4 | 30 → 37,5 | 300 → 67,5 | 16 → 21 | 45 → 58 |
| 5 | 35 → 43,75 | 350 → 78,75 | 18 → 23 | 50 → 56 |

Đây là tốc độ lý thuyết trước khi xét giới hạn số lượng, khoảng trống và vật cản. Bản cũ tăng tới 5 lần, sinh theo cặp từ 75% thời gian. Bản mới tăng tần suất cơ bản 25%, sinh từng robot, chuyển mượt giữa các hệ số 1, 1,15, 1,35, 1,6 và 1,8 quanh các mốc 25%, 50%, 75%, 90%. Vì vậy tốc độ cuối màn thấp hơn bản cũ dù cao hơn đầu màn. Giới hạn theo diện tích chỉ ngăn sinh thêm, không xóa quái đang sống. Nhịp sinh viện binh trong trận NEXUS không đổi.

## Tín hiệu cuối cùng – Năng lượng và kỹ năng

GHOST khởi đầu với 100 năng lượng. Sau một giây không dùng kỹ năng, GHOST hồi 5 điểm mỗi giây. Di chuyển không tốn năng lượng. Mỗi lần vào màn kế tiếp hoặc trận NEXUS được cộng tối đa 20 điểm. Tạm dừng, hội thoại và vòng quay đều dừng đồng hồ trong trận.

Các giá trị cũ dưới đây lấy từ phiên bản ngay trước khi thêm năng lượng. Nguồn cấu hình là [`game/balance.py`](../game/balance.py) và danh mục [`game/skills.py`](../game/skills.py). Không thay đổi chỉ số robot trong lần cập nhật này.

| Kỹ năng | Năng lượng | Sát thương gốc cũ → mới | Thời gian hồi cũ → mới (giây) |
|---|---:|---:|---:|
| Energy Blast | 4 | 18 → 16,2 | 0,28 → 0,28 |
| Laser Shot | 7 | 32 → 28,8 | 0,84 → 0,924 |
| Shock Pulse | 10 | 25 → 22,5 | 1,4 → 1,54 |
| Chain Lightning | 16 | 42 → 37,8 | 1,5 → 1,65 |
| Gravity Pull | 14 | 12 → 10,8 | 3 → 3,3 |
| Plasma Slash | 12 | 48 → 43,2 | 1,5 → 1,65 |
| System Override | 18 | 0 → 0 | 3,75 → 4,125 |
| Black Hole | 24 | 60 → 51 | 4 → 4,6 |
| EMP Overload | 22 | 55 → 46,75 | 4 → 4,6 |
| Reflect Shield | 22 | 0 → 0 | 4 → 4,6 |
| Time Freeze | 28 | 0 → 0 | 4,8 → 5,52 |
| Thunder Storm | 32 | 95 → 80,75 | 5,1 → 6,12 |
| Orbital Strike | 35 | 125 → 106,25 | 5,95 → 7,14 |
| AI Corruption | 30 | 85 → 72,25 | 5,95 → 7,14 |
| Neural Overload | 40 | 160 → 136 | 6,8 → 8,16 |

Sát thương trong bảng là giá trị cơ bản trước hệ số phòng thủ của NEXUS và vật phẩm tăng sát thương. Energy Shield chỉ là hiệu ứng có sẵn, không được thêm vào danh mục kỹ năng. System Override cần robot địch trong phạm vi 250 đơn vị.

### Vật phẩm

Tỷ lệ rơi chung vẫn là 60%, tăng lên 92% khi có hiệu ứng may mắn. Khi rơi, 75% lượt chọn từ nhóm cũ và 25% từ bảng bên dưới.

| Vật phẩm mới | Tỷ trọng trong nhóm | Công dụng |
|---|---:|---|
| Energy Cell | 65% | Hồi 15 điểm |
| Energy Pack | 25% | Hồi 30 điểm |
| Energy Booster | 8% | Hồi thêm 3 điểm mỗi giây trong 8 giây. Nhặt lại chỉ làm mới thời gian |
| Energy Reactor | 2% | Hồi 50 điểm |

Pin hồi máu và giảm thời gian hồi chiêu cũ vẫn thuộc nhóm cũ. Pin hồi năng lượng tức thì được giữ trên bản đồ nếu năng lượng đã đầy.

### Cốt truyện

Enter hoặc phím cách hiện hết chữ rồi chuyển trang. Phím S, Esc hoặc nút Bỏ qua hội thoại vào thẳng trận. Từ cuối màn 2, nhấn B để chọn ba kỹ năng đối đầu NEXUS hoặc N để đi tiếp nếu còn màn.

### Giới hạn hồi chiêu

Chip tăng tốc đưa thời gian còn lại về tối thiểu 0,05 giây, không kéo dài nếu đã thấp hơn. Reflect Shield và Time Freeze có khoảng nghỉ tối thiểu 0,4 giây sau hiệu lực riêng của kỹ năng, kể cả khi kết hợp vật phẩm.

## Màn hình

Vào **Cài đặt → Màn hình**, chọn độ phân giải, chế độ, tỷ lệ giao diện và giới hạn khung hình. Chọn **Áp dụng**, sau đó nhấn Enter để giữ hoặc Esc để hoàn tác. Nếu không xác nhận trong 15 giây, game khôi phục cấu hình trước đó. Trong `config/settings.json`, chiều rộng và chiều cao cùng bằng 0 nghĩa là tự tính kích thước ban đầu. Khi bạn xác nhận hoặc kéo thay đổi kích thước cửa sổ, game lưu kích thước thực tế.

Khung thiết kế 960 × 680 được căn giữa và giữ tỷ lệ. Có thể có dải trống hai bên khi dùng màn hình rộng. Tỷ lệ giao diện điều chỉnh kích thước các thành phần như nút, biểu tượng, bản đồ nhỏ và khung camera trong giới hạn bố cục. Không thay đổi tọa độ bản đồ hoặc vùng va chạm.

## Kiểm tra

Chạy `python -m unittest discover` để kiểm tra. Các phép thử màn hình dùng trình điều khiển giả lập SDL. Cần kiểm chứng riêng việc chuyển chế độ trên màn hình vật lý và nhận diện trực tiếp với webcam.
