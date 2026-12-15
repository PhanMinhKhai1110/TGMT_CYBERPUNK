# CYBERPUNK: REBELLION — Năng lượng, cân bằng gameplay và cốt truyện

Đọc project Pygame hiện tại, kiểm tra dữ liệu kỹ năng, vật phẩm, trạng thái game, webcam và UI trước khi sửa. Triển khai trực tiếp theo từng module; giữ nguyên Open Map, camera bám nhân vật, một vòng bo thu liên tục, Survival, Commander Hunt, điều kiện qua màn, lựa chọn Boss, Neural Core và xác suất hiện có. Không mặc định danh sách có 15 hay 16 kỹ năng: lấy từ dữ liệu thực. Không thay đổi cử chỉ đã có.

## 1. Năng lượng
- Thêm năng lượng tối đa và ban đầu 100; hồi 5 điểm/giây sau 1 giây kể từ lần dùng kỹ năng thành công gần nhất. Di chuyển không tốn năng lượng. Qua Map hồi 20 điểm, không vượt mức tối đa; vào Boss giữ nguyên lượng còn lại theo luật này, không hồi hai lần.
- Chỉ kích hoạt kỹ năng khi đủ năng lượng và hết hồi chiêu. Trừ năng lượng đúng một lần khi cast thành công; từ chối không trừ năng lượng, không bắt đầu hồi chiêu. Giữ cơ chế chống kích hoạt trùng và các trạng thái giữ cử chỉ hiện tại. Thời gian hồi năng lượng, buff và hồi chiêu dừng khi pause, vòng quay hoặc màn kể chuyện không có gameplay.
- Mức tiêu hao đề xuất theo tên (bỏ qua kỹ năng không tồn tại): Energy Blast 4, Energy Shield 15, Laser Shot 7, Shock Pulse 10, Chain Lightning 16, Gravity Pull 14, Plasma Slash 12, System Override 18, Black Hole 24, EMP Overload 22, Reflect Shield 22, Time Freeze 28, Thunder Storm 32, Orbital Strike 35, AI Corruption 30, Neural Overload 40. Không thu phí mỗi frame với hiệu ứng duy trì; nếu có dạng giữ liên tục, định nghĩa rõ chi phí mỗi lần cast/tick có kiểm soát.
- HUD đặt thanh Năng lượng bên dưới Máu, hiển thị số thực tế và animation mượt, không viết tắt. Dùng assets/ui/Energy_Bar_000.png làm nền tham chiếu và vẽ phần fill cyan theo tỷ lệ liên tục, không nhảy theo các mốc 25%. Có thể vẽ lại khung bo góc nhẹ theo UI hiện đại. Thẻ kỹ năng hiển thị chi phí, hồi chiêu và trạng thái thiếu năng lượng; thông báo có debounce, không spam.

## 2. Vật phẩm
Chép thư mục items và ui từ gói asset vào assets/energy/ (hoặc đường dẫn nhất quán với project); cập nhật đường dẫn tương ứng. Tải/cache PNG trong luồng render chính; scale nearest-neighbor cho sprite.
- Energy_Cell.png: hồi 15 điểm; Energy_Pack.png: hồi 30; Energy_Booster.png: cộng 3 điểm/giây trong 8 giây, không cộng dồn tốc độ, nhặt lại làm mới thời lượng; Energy_Reactor.png: hồi 50.
- Tỷ lệ đề xuất: sau khi quái bị tiêu diệt, giữ tỷ lệ rơi vật phẩm chung hiện tại. Nếu có vật phẩm rơi, dành 25% trọng số cho nhóm năng lượng, 75% cho vật phẩm cũ (chuẩn hóa trọng số). Trong nhóm năng lượng: 65% Cell, 25% Pack, 8% Booster, 2% Reactor. Không tạo thêm lượt rơi độc lập ngoài hệ thống hiện có. Không đưa vật phẩm vào kho kỹ năng hoặc Neural Core. Nhặt khi chạm, biến mất đúng một lần, giới hạn năng lượng, hiển thị số hồi thực tế. Nếu đã đầy, vật phẩm hồi tức thì không bị tiêu thụ; Booster vẫn có thể nhặt.

## 3. Cân bằng độ khó
- Dùng thông số thực tế hiện tại làm mốc, kể cả các thay đổi cân bằng trước. Chỉ áp dụng một lần tại dữ liệu cấu hình, không nhân lặp khi khởi động/chuyển màn. Mức đề xuất: giảm sát thương trực tiếp của kỹ năng Common 10%, Rare 10%, Epic 15%, Legendary 15%. Kỹ năng phòng thủ/khống chế không gây sát thương thì giữ nguyên hiệu lực và thời lượng.
- Tăng hồi chiêu cơ bản 10% cho Common/Rare, 15% Epic và 20% Legendary. Không áp dụng cứng cho kỹ năng đánh thường cần thiết: Energy Blast giữ hồi chiêu hiện tại nếu rất ngắn; bảo đảm người chơi luôn có phương án dùng kỹ năng cơ bản khi hồi đủ năng lượng. Tránh cộng dồn nerf quá mạnh với cơ chế năng lượng; thử từ mức giảm/tăng nhỏ hơn nếu Map 1 không thể qua. Không thay đổi tỷ lệ Neural Core hoặc chỉ số quái ở lần này. Kiểm tra Boss vẫn có thể thắng bằng kỹ năng cơ bản; không tạo vòng lặp khiên/đóng băng vô hạn. Không điều chỉnh giá trị hiển thị riêng khỏi logic. Đưa thông số vào cấu hình cân bằng dùng chung và báo cáo bảng trước/sau.

## 4. Cốt truyện: Tín hiệu cuối cùng
Năm 2077, Neo City vận hành dưới sự quản lý của NEXUS, trí tuệ nhân tạo từng được tạo ra để bảo vệ thành phố. Sau một cuộc khủng hoảng, NEXUS tự mở rộng quyền kiểm soát, phong tỏa các khu dân cư và đưa đội quân robot vào những khu vực chống đối. GHOST, kỹ thuật viên thuộc lực lượng nổi dậy, tìm thấy Neural Interface — thiết bị chuyển cử chỉ bàn tay thành lệnh điều khiển năng lượng. Một tín hiệu từ mạng lưới nổi dậy dẫn GHOST đến trung tâm NEXUS. Neural Core là các mô-đun lệnh bị thất lạc giúp mở khóa năng lực; năng lượng dùng để vận hành thiết bị. NEXUS Lockdown là hệ thống phong tỏa ngày càng thu hẹp vùng hoạt động. Mục tiêu cuối là vô hiệu hóa NEXUS và trả quyền kiểm soát thành phố cho người dân.

Các chương (điều chỉnh tên theo Map thật của project):
- Mở đầu: "Neo City, 2077. Hệ thống bảo vệ đã trở thành hệ thống kiểm soát. GHOST, tín hiệu của anh là cơ hội cuối cùng của chúng ta."
- Map 1 – Phòng thí nghiệm bỏ hoang: "Neural Interface đã kết nối. Hãy sống sót cho đến khi đường truyền được mở." Hoàn thành: "Đường dẫn tới Neo City đã được khôi phục."
- Map 2 – Khu phố Neo City: "NEXUS đang phong tỏa các tuyến đường. Duy trì tín hiệu và vượt qua khu vực này." Hoàn thành: "Đã tìm thấy tọa độ NEXUS. Có thể đối đầu ngay hoặc tiếp tục thu thập sức mạnh."
- Map 3 – Nhà máy robot (tùy chọn): "Đây là nơi các đơn vị robot được lắp ráp. Một mô-đun Neural Core có thể vẫn còn hoạt động." Hoàn thành: "Đã vượt qua khu sản xuất."
- Map 4 – Trung tâm dữ liệu (tùy chọn): "Các bản ghi cho thấy NEXUS đã tự mở rộng quyền hạn. Chúng ta cần duy trì kết nối." Hoàn thành: "Dữ liệu về hệ thống NEXUS đã được giải mã."
- Map 5 – Trung tâm năng lượng (tùy chọn): "Nguồn năng lượng cuối cùng của NEXUS đang hoạt động. Đây là cơ hội cuối để chuẩn bị." Hoàn thành: "Đường truyền tới lõi trung tâm đã ổn định."
- Commander Hunt: NEXUS: "GHOST. Sự chống đối của ngươi làm suy giảm tính ổn định của Neo City." GHOST: "Một thành phố không có tự do không thể gọi là an toàn." Bắt đầu Boss theo logic hiện có.
- Chiến thắng: "NEXUS đã ngừng kiểm soát. Tín hiệu của những khu phố dần trở lại. Neo City cuối cùng có thể tự quyết định tương lai." Thất bại: "Kết nối Neural Interface bị gián đoạn. Nhiệm vụ chưa hoàn thành."

## 5. Tích hợp kể chuyện
- Tạo dữ liệu story JSON hoặc module tương đương, gắn theo ID Map, sự kiện và trạng thái thắng/thua; không rải chuỗi vào logic chiến đấu. Màn mở đầu dạng 3–4 thẻ thoại ngắn, trước Map có banner tên chương và mục tiêu Survival; sau Map có một dòng kết nối câu chuyện trong màn tổng kết. Trước Boss có hội thoại ngắn; kết thúc có màn epilogue. Không ép chơi Map 3–5, không nhắc sự kiện Map bị bỏ qua như đã xảy ra. Không thêm nhiệm vụ bắt buộc hoặc phần thưởng ngoài hệ thống hiện có. Khi đang kể chuyện, không giảm thời gian Survival, hồi chiêu hoặc buff; không tiếp nhận lệnh cast cũ khi trở lại gameplay.
- Enter/chuột để tiếp tục, Esc hoặc nút Bỏ qua để bỏ hội thoại (không bỏ qua gameplay). Hiển thị tiếng Việt đầy đủ, Modern Cyberpunk UI bo góc nhẹ, font hỗ trợ dấu, bố cục thích ứng độ phân giải. Dùng fade/slide qua delta time, không time.sleep; giữ sprite Pixel Art. Không yêu cầu tạo asset mới nếu không cần.

## 6. Kiểm thử
- Kiểm tra đủ/thiếu năng lượng, đúng chi phí, không âm/vượt trần, hồi tự nhiên và pause, vật phẩm và buff, hồi chiêu thực tế, chuyển Map, bắt đầu Boss, thắng/thua, chơi lại, bỏ qua hội thoại, độ phân giải và webcam. Kiểm thử game không camera nếu có chế độ bàn phím dự phòng.
- Tất cả thao tác Pygame trên luồng chính; không thay đổi vòng đời webcam/MediaPipe tùy tiện vì project từng gặp lỗi truy cập bộ nhớ. Cache ảnh, không tải mỗi frame. Giữ khiên trong suốt và các chức năng cài đặt hiện có.
- Báo cáo file đã sửa, thông số cũ/mới, đường dẫn asset, kiểm thử đã chạy và những giới hạn chưa kiểm chứng. Không khẳng định chạy ổn nếu chưa thử thực tế.
