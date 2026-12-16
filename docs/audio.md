# Nhạc nền và hiệu ứng Neo City

## Nguồn và phạm vi sử dụng

Toàn bộ 93 tệp trong `assets/audio` được tổng hợp cho dự án bằng [tools/compose.py](../tools/compose.py). Các bè nhạc, tiết tấu, âm sắc, tiếng động và tín hiệu đều được tạo bằng mã. Không dùng bản ghi, mẫu âm thanh hay giai điệu lấy từ thư viện bên ngoài. Không có giấy phép bản ghi của bên thứ ba cần ghi công. Tài nguyên được bàn giao cùng dự án, chưa gán giấy phép phân phối độc lập.

## Nhạc nền

Thư mục `assets/audio/music` có 20 bản OGG Vorbis stereo 24 kHz. Trong Survival, mỗi cặp tệp dùng mẫu tên `map_01_normal.ogg` và `map_01_critical.ogg`, thay 01 bằng số màn.

| Màn | Phong cách | BPM thường / cao trào | Chuyển sau |
|---|---|---|---|
| 01 · Phòng thí nghiệm bỏ hoang | Dark synthwave, âm máy móc | 96 / 116 | 45 giây |
| 02 · Neo City | Điện tử, âm synth sáng | 109 / 126 | 67,5 giây |
| 03 · Nhà máy robot | Techno công nghiệp, tiếng kim loại | 122 / 138 | 90 giây |
| 04 · Trung tâm dữ liệu AI | Glitch, cụm nốt ngắt | 112 / 141 | 112,5 giây |
| 05 · Trung tâm năng lượng | Dark techno, trống dồn | 128 / 150 | 135 giây |

[AudioManager](../game/audio.py) lấy mốc 75% từ thời lượng trong game. Neural Core phát một lần âm `alerts/expire` ở 55% âm lượng kênh cảnh báo khi còn 3 giây. Mỗi màn có một tín hiệu lúc còn lần lượt 5, 7, 10, 10 và 10 giây. Vòng quay và bài kiểm tra không tăng đồng hồ Survival. Trở lại màn sẽ chọn đúng bản theo tiến độ, bắt đầu lại vòng nhạc nếu kênh cũ đã tắt. Hệ thống không lưu vị trí mẫu âm thanh.

| Tệp OGG | Ngữ cảnh |
|---|---|
| lobby | Sảnh và các trang phụ |
| training | Hướng dẫn thực hành, phòng tập, hiệu chỉnh, xác nhận kỹ năng |
| story | Cốt truyện và giới thiệu chương |
| boss_phase_01, boss_phase_02, boss_phase_03 | The Final Rebellion, ba pha theo trạng thái thật của NEXUS |
| neural_roulette | Vòng quay Neural Core |
| mission_complete | Hoàn thành màn và chọn trang bị |
| victory, game_over | Chiến thắng và thất bại |

## Môi trường và hiệu ứng

| Thư mục | Số tệp | Nội dung |
|---|---:|---|
| environment | 6 OGG | zone_01 đến zone_06 cho năm bản đồ và NEXUS |
| skills | 16 WAV | skill_00 đến skill_14 theo [danh mục kỹ năng](gestures.md), end khi hết đóng băng |
| enemies | 4 WAV | impact, hurt, shield, break |
| items | 14 WAV | hp, cd, atk, armor, spd, mag, saver, luck, energy, revive, energy_cell, energy_pack, energy_booster, energy_reactor |
| gestures | 6 WAV | pose, first, step, complete, rearm, sync |
| alerts | 6 WAV | outside, low_energy, low_hp, ten, expire, phase |
| interface | 9 WAV | hover, click, menu, inventory, select, deselect, dialog, apply, ready |
| rewards | 12 WAV | absorb, core, tick, rarity0 đến rarity3, unlock, clear, boss, win, lose |

## Vận hành

Game nạp trước âm thanh một lần khi chạy. Hai kênh nhạc và hai kênh môi trường chuyển âm lượng đồng thời trong 1,45 giây, 1 giây khi vào pha boss hoặc 0,75 giây khi qua vòng quay. 19 kênh còn lại dành cho hiệu ứng và nghe thử. Phần thưởng dùng thanh Giao diện. Tiếng va chạm dùng thanh Kỹ năng. Tạm dừng giảm nhạc và môi trường xuống 36%. Khi có hội thoại hoặc tín hiệu ưu tiên, hệ số nhạc tạm giảm xuống 48%. Các hệ số này không ghi đè thiết lập. Tệp thiếu được ghi cảnh báo một lần và bỏ qua.

Chạy `python -B -m unittest tests.test_audio` để thử bằng thiết bị SDL mô phỏng. Để tạo lại tài nguyên, dùng môi trường Python riêng có NumPy và SoundFile 0.13.1, chạy `python -m tools.compose` tại thư mục gốc. Lệnh này ghi lại các tệp đã tạo. Game chỉ cần Pygame để phát chúng.

