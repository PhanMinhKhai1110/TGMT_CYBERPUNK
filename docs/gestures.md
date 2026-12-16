# Cử chỉ 3.0

## Luyện tập tự chọn

Ngay khi vòng quay dừng, kỹ năng thuộc về bạn trong hành trình hiện tại. Phần thưởng qua màn cũng áp dụng quy tắc này. Chọn **Bỏ qua và tiếp tục** hoặc nhấn Tab để chơi ngay. Trong bài tập, **Bỏ qua hướng dẫn** kết thúc buổi tập và giữ nguyên phần thưởng. Khi mở bài từ kho, bạn sẽ quay về kho.

Nhấn **I** trong trận để xem trạng thái sở hữu và tiến độ luyện tập riêng cho từng kỹ năng. Tập chiêu chưa sở hữu không cấp chiêu. Kết quả hoàn thành được lưu trong hồ sơ. Nếu rời giữa chừng, chuỗi ba lần bắt đầu lại ở buổi sau.

Game xác nhận bằng mẫu tay phải mới. Chọn Camera hoặc Hiệu chỉnh cử chỉ từ màn kiểm tra để xử lý lỗi thiết bị mà không đổi phần thưởng. Thả lỏng hoặc đổi tư thế ngay trong khung hình. Có thể bắt đầu chuỗi mới khi đã thấy kết quả. Trình nhận diện dùng thời hạn riêng cho từng chuỗi, không giới hạn thời lượng của cả bài kiểm tra. Mất dấu ngắn không trừ các lần đã đạt. Dùng sai chiêu hoặc sai thứ tự phải bắt đầu lại chuỗi thành công. Nút Thử lại cũng đặt lại số lần liên tiếp.

Ba lần đúng liên tiếp đánh dấu hoàn thành bài tập. Để ước lượng tỷ lệ đúng, dùng chức năng đo 10 hoặc 20 lượt riêng trong Phòng luyện tập. Xuất CSV trong màn xác nhận tạo tệp `reports/verification-*.csv` cho bài hiện tại, gồm kết quả, bước, số lần liên tiếp, chiêu nhận nhầm và thời gian phản hồi. Xuất trước khi rời màn. Không lưu ảnh webcam. Kết quả tổng hợp và chữ ký cử chỉ nằm trong `config/profile.json`. Thay đổi độ nhạy tay trái không làm mất xác nhận tay phải.

[Thông số phòng tập](../config/training.json) có hiệu lực khi khởi động lại. Mặc định robot có 20% máu cơ bản, phòng tập có 3 robot và tối đa 5. Nhấn Đặt lại robot để tạo lại mục tiêu mà vẫn giữ kết quả. Robot không gây sát thương. Bài hướng dẫn dùng một vòng minh họa an toàn. Các lựa chọn này không sửa thông số Survival hay Commander Hunt.

## Joystick tay trái

Mở **Cài đặt → Điều khiển** hoặc chọn **Hiệu chỉnh tay trái** tại màn hình camera. Giữ lòng bàn tay ở vị trí nghỉ thoải mái khoảng 1,3 giây. Đưa tay xa mép nếu thấy cảnh báo. Kiểm tra vòng đề xuất rồi chọn **Xác nhận**, **Đo lại** hoặc **Hủy**. Tâm không tự dịch chuyển trong trận.

Game lấy trung bình các khớp 0, 5, 9, 13, 17 sau khi lật hình một lần. Tâm mặc định là (28%, 56%) tính từ góc trên trái. Vòng vàng bán kính 5% cạnh ngắn cho tốc độ 0. Tốc độ tăng tới 100% tại vòng cyan bán kính 15%. Chấm xanh và đường nối biểu thị vị trí lòng tay và hướng điều khiển. Độ nhạy thay đổi đường cong tốc độ giữa hai vòng. Chuyển động chéo có cùng tốc độ tối đa.

Các thông số nằm trong mục `joysticks` của `config/gestures.json`, theo chỉ số camera. Nếu Windows đổi thứ tự thiết bị, hãy chọn đúng camera và kiểm tra tâm. Thiết lập cũ dùng một khớp ngón giữa nên khi chưa có hồ sơ mới, trò chơi sử dụng tâm mặc định. Tùy chọn hiển thị vòng không ảnh hưởng nhận diện. Mức làm mượt tay trái và tay phải được lưu riêng.

## Đo bằng webcam thật

1. Chạy `play.bat`. Vào Cài đặt → Camera để chọn thiết bị. Hình được lật ngang đúng một lần trước MediaPipe. Khi chỉ đưa tay phải vào hình, kiểm tra dòng Phải. Nếu driver cũng lật hình, hãy tắt chế độ phản chiếu của driver.
2. Vào **Cài đặt → Điều khiển → Cử chỉ tay phải**. Chọn **Hiệu chỉnh tay phải**. Mở tự nhiên, chụm ngón, nắm nhẹ, giơ trỏ, tạo chữ V, làm móng vuốt rồi thả lỏng (7 tư thế tay phải). Nhấn Đo ở từng bước, giữ ít nhất 550 ms và 9 mẫu. Tùy chọn **Cả hai tay** đo tâm trái trước và hỏi xác nhận sau cùng. Cấu hình tay phải lưu chung cho người chơi trên máy. Khôi phục mặc định trong mục Cử chỉ giữ nguyên joystick.
3. Mở phòng tập, chọn chiêu, bật F3 để kiểm tra khớp, ngón và trạng thái. Năng lượng luôn đầy và hồi chiêu bằng 0 trong cả hướng dẫn lẫn phòng tập. Giữ nguyên tư thế chỉ được tính một lần, kể cả Energy Blast. Với System Override, đặt lại robot trong tầm. Phím 1–4 chỉ giúp kiểm tra hoạt ảnh và gameplay.
4. Thả lỏng tay phải trong hình cho tới khi sẵn sàng. Chọn 10 hoặc 20 lượt rồi nhấn T trước **mỗi** lần thử. Thực hiện cử chỉ ngay sau khi nhấn. Mỗi lượt chỉ lấy yêu cầu đầu tiên, hết thời hạn chuỗi cộng 1,5 giây thì ghi không nhận diện. Khi tạm dừng hoặc đặt lại phòng, lượt đang chờ bị hủy. Không có dữ liệu webcam mới thì không mở lượt đo.
5. Kết quả được cộng theo chiêu trong phiên. Xuất CSV trước khi thoát phòng. Đúng nghĩa là nhận đúng tên chiêu dù gameplay có thể từ chối. Sai là nhận ra chiêu khác nhưng bị từ chối. Kích hoạt nhầm là chiêu khác đã chạy. Cột Đã kích hoạt độc lập với phân loại. Thời gian tính từ mẫu đầu của tư thế cuối đến lúc xử lý yêu cầu, bao gồm thời gian vẽ đường nếu có. Đây không phải độ trễ tính từ lúc người chơi hoàn tất động tác. Tỷ lệ đúng = lượt nhận đúng / tất cả lượt đã đo.
6. Lặp mỗi chiêu ở khoảng cách gần và xa, tay xoay nhẹ, thao tác nhanh và chậm, giữ rồi nhả, mất dấu ngắn và dài, hai tay giao nhau. Thử riêng các cặp nắm/chụm, L/trỏ, xòe/bốn ngón, chụm kéo xuống/chụm rồi xòe, chuỗi thiếu bước. Khi đánh giá sai kích hoạt, tách các thử nghiệm cố ý làm sai khỏi lượt đo đúng. Ghi thiết bị, điều kiện sáng, khoảng cách và cấu hình. Mục tiêu cơ bản 95%, chuỗi 85–90%, trễ sau thao tác dưới 250 ms chưa được kiểm chứng. Không dùng tỷ lệ thử logic để suy ra kết quả người thật.

## Thay đổi trong phiên bản 3.0

| Điều kiện | Trước | Thoải mái |
|---|---|---|
| Xòe tay | Bốn ngón dài duỗi và cái cách gốc trỏ trên 0,68, cách gốc út trên 1, góc trên 106° | Xét độ mở chung của lòng tay. Ngón hơi cong tự nhiên, khép nhẹ, ngón cái thoải mái hoặc bàn tay nghiêng nhẹ vẫn nhận. |
| Bốn ngón → Xòe + kéo xuống | Time Freeze dùng Bốn ngón (giữ 0,8s), dễ trùng với Xòe tay tự nhiên | Đổi Time Freeze sang **Xòe tay + kéo xuống** (`open → ↓`) để loại bỏ hoàn toàn xung đột với Xòe tay và không bắt duỗi căng ngón cái. |
| Trạng thái ngón tay | Duỗi, mở, cong, gập (chủ yếu 2 ngưỡng cứng) | 5 trạng thái (`duỗi`, `mở`, `gập nhẹ`, `gập`, `?`) kèm hysteresis ở ranh giới góc/tỷ lệ/độ vươn để chống nhảy trạng thái. |
| Lọc nhiễu khung hình | Một khung nhiễu xóa ngay đường đi và reset bộ đếm giữ tư thế | Bộ đệm chống nhiễu ngắn (~55 ms / 2 mẫu) giữ nguyên đường vẽ và chuỗi khi xuất hiện 1 khung hình lệch tạm thời. |
| Ngón dài | Góc 142°, tỷ lệ chiều dài trên 0,80, độ vươn trên 0,09 | Góc mặc định 142°, dung sai cong 20° (tới 122° với tỷ lệ > 0,71 và độ vươn > 0,04). Biên giữ trạng thái 4–6°. |
| Xác nhận đơn / bước chuỗi | 140 / tối đa 130 ms | 140 / 150 ms. Không còn bước giữ 800 ms gây mỏi tay. |
| Thời hạn | 2,4 giây chung từ khi xác nhận | Chờ mỗi bước tối đa 2,5 giây. Tổng 4 / 6 / 8 giây cho 2 / 3 / 4 bước tính từ mẫu đầu. |
| Nhiễu / mất dấu phải | Mất dấu 180 ms | Tư thế sai phải ổn định 300 ms. Mất dấu ngắn dưới 250 ms giữ bước đã xác nhận. |
| Dùng lại | Phòng tập chờ trạng thái trống 200 ms | Đổi tư thế hoặc thả lỏng 150 ms. Vuốt lại cùng tư thế sau khi dừng tay. Mất dấu thoáng qua không tính là thả lỏng. |

Các giá trị trên là mặc định. Góc cá nhân cũ được giữ lại. Với góc 135° và ngưỡng móng vuốt mặc định, mức mở một phần bắt đầu từ 122°. Hiệu chỉnh thay đổi góc, độ chụm, độ gập cái và ranh giới móng vuốt. Bộ lọc trung bình mũ theo thời gian dùng hệ số 0,35 cho khớp chuẩn hóa và đường đi. Tay trái vẫn dùng thông số riêng. Độ rộng lòng tay tính từ gốc trỏ đến gốc út. Các khoảng cách khác chia cho giá trị lớn hơn giữa độ rộng này và chiều dài từ cổ tay đến gốc ngón giữa.

**Black Hole và Thunder Storm** dùng thời gian riêng ở mọi cấu hình. Giữ mỗi tư thế 150 ms. Bước thứ hai cần được xác nhận trong 3 giây sau bước đầu và trong 5 giây từ mẫu đầu. Có thể thả lỏng tay giữa hai bước. Tư thế trung gian thoáng qua được bỏ qua. Không cần duỗi căng tay hoặc đưa tay ra khỏi camera. Sau khi chiêu kích hoạt, thả lỏng hoặc chuyển sang tư thế đầu để lặp lại.

Chọn **Cân bằng** để giữ đơn 130 ms, từng bước 140 ms, chờ 2 giây. **Phản hồi nhanh** tương ứng 100 ms, 120 ms và 1,6 giây. Tùy chỉnh tổng hai bước tự động đặt tổng ba và bốn bước theo tỷ lệ 1,5 và 2. Giới hạn là thời gian tối đa. Không cần chờ hết. Bước đã nhận sáng xanh. Giữ hình tay trong lúc vẽ chuyển động, có thể đổi hình tay giữa các bước tĩnh.

## Kiểm tra 15 kỹ năng

Mỗi động tác vuốt dùng mốc D bằng 0,82 lần kích thước tay trung vị chia cho độ nhạy phải. Đường đi cần ít nhất 4 mẫu và 110 ms. Mỗi tư thế chuỗi cần 150 ms. Cột thời gian ghi tổng giới hạn theo số bước hoặc thời gian giữ chiêu đơn. Các bước sau OK chỉ được xét trong chuỗi đó.

| Kỹ năng | Điều kiện theo thứ tự | Bước | Thời gian | Dùng lại | Dễ nhầm | Thay đổi | Logic |
|---|---|---:|---|---|---|---|---|
| Energy Blast | Nắm nhẹ | 1 | 140 ms | Giữ tùy chọn | Chụm | Kiểm tra mẫu mới, hồi chiêu và năng lượng | Đạt |
| Laser Shot | Giơ trỏ | 1 | 140 ms | Đổi tư thế | L | Kiểm tra ngón gập | Đạt |
| Shock Pulse | Chữ V | 1 | 140 ms | Đổi tư thế | Ba ngón | Kiểm tra hai ngón cuối | Đạt |
| Chain Lightning | Ba ngón → ngang ≥ D | 2 | 4 s | Vuốt lại | V | Tích lũy đoạn ngắn | Đạt |
| Gravity Pull | Chụm → xuống ≥ D | 2 | 4 s | Kéo lại | Black Hole | Cho phép kéo chậm | Đạt |
| Plasma Slash | Xòe → ngang ≥ D | 2 | 4 s | Vuốt lại | Bốn ngón | Chấp nhận xòe tự nhiên | Đạt |
| System Override | L → chụm | 2 | 4 s | Lặp chuỗi | Trỏ | Giữ bước L khi đổi tư thế | Đạt |
| Black Hole | Chụm ngón → Xòe tay tự nhiên | 2 | 5 s | Lặp chuỗi | Gravity Pull / EMP Overload | Giữ cổ tay tại chỗ | Đạt |
| EMP Overload | Móng vuốt → xòe | 2 | 4 s | Lặp chuỗi | Thả lỏng | Hiệu chỉnh độ cong | Đạt |
| Reflect Shield | Xòe → lên ≥ D | 2 | 4 s | Đẩy lại | Vuốt ngang | Dung sai ngón hơi cong | Đạt |
| Time Freeze | Xòe → xuống ≥ D | 2 | 4 s | Kéo lại | Plasma Slash / Reflect Shield | Thay Bốn ngón bằng Xòe + kéo xuống, hết trùng Xòe tay | Đạt |
| Thunder Storm | OK → Hai ngón chữ V | 2 | 5 s | Lặp chuỗi | Shock Pulse | Xác nhận OK trước chữ V | Đạt |
| Orbital Strike | OK → trỏ → xuống ≥ D | 3 | 6 s | Lặp chuỗi | Laser Shot | Khóa chiêu đơn trong chuỗi | Đạt |
| AI Corruption | OK → L → chụm → xòe | 4 | 8 s | Lặp chuỗi | System Override | Nhớ ba bước trước xòe | Đạt |
| Neural Overload | OK → nắm → xòe → nắm | 4 | 8 s | Lặp chuỗi | Energy Blast | Khóa bắn lặp khi đang nối bước | Đạt |

Chạy `python -B -m unittest discover` để kiểm tra khớp tổng hợp, chuỗi, thao tác trong phòng tập và tác động khi xác nhận. Đã kiểm tra logic ở 33 và 80 ms mỗi mẫu với hai kích thước tay. Chưa đo độ chính xác trên webcam thật. Góc che khuất ngón cái, ánh sáng và nhãn tay của MediaPipe vẫn có thể gây nhầm. Đổi cấu hình khi đang tập có thể đặt lại chuỗi hiện tại. Trận đấu không tự mở lại bài luyện tập.

- Ngày trước, một số lần từ chối xóa thông báo, một số lại tự thử lại sau hồi chiêu. Kiểm tra sở hữu, trang bị khi đấu NEXUS, hồi chiêu, mục tiêu và năng lượng đều diễn ra trước khi trừ năng lượng. Khi sinh tồn, tay phải dùng được mọi chiêu đã sở hữu. Bàn phím dùng nhóm đang hiện.
- Thống kê sát thương chỉ cộng máu thực mất, gồm đạn, trường tác động, phản đòn và robot bị điều khiển. Thời gian hồi cộng theo đồng hồ chơi, không tính tạm dừng. Thiếu năng lượng tính một lần mỗi đợt thiếu theo chiêu. Cột sai trong hồ sơ tổng hợp các lượt chưa đúng của các nhóm đã đo xong. Không suy diễn ý định người chơi trong Survival.
- Repair Unit hồi tối đa 3 máu cho một đồng minh bị thương trong 110 đơn vị mỗi 5 giây. Không đổi sát thương, hồi chiêu, chi phí kỹ năng hoặc xác suất lõi. Chưa có dữ liệu người chơi để kết luận về cân bằng mới.

## Dữ liệu và khôi phục

Cấu hình cử chỉ nằm ở `config/gestures.json`. Dữ liệu hành trình và thành tựu ở `config/profile.json` và `config/achievements.json`. Game không lưu ảnh, video hay chuỗi khớp. `gestures.log` ghi thay đổi và yêu cầu, luân phiên ở 500 KB. `game.log` ghi lỗi Python và camera, `crash.log` nhận bản ghi faulthandler khi khả dụng. Tắt xem trước camera chỉ ẩn hình. Chọn Tắt camera để ngừng thiết bị.

Các điểm khôi phục trong `restore/` là ZIP mã nguồn, cấu hình và tài liệu tại từng mốc. Muốn quay lại bản gốc, giải nén `00-original.zip` vào một thư mục mới, chép thư mục `assets` từ dự án và chạy setup.bat. Giữ bản gốc cục bộ nếu không muốn chia sẻ cấu hình cá nhân. Các mốc không chứa môi trường Python hoặc sprite.
