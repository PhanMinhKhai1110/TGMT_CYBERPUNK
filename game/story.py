"""The Last Signal. Dialogue runs on the UI clock only."""
TITLE = 'TÍN HIỆU CUỐI CÙNG – THE LAST SIGNAL'
OPENING = (
    'MỞ ĐẦU', 'Neo City · 2077',
    (('Đài phản kháng', 'Neo City, năm 2077. Hệ thống được tạo ra để bảo vệ chúng ta đã trở thành hệ thống kiểm soát chúng ta.'),
     ('Đài phản kháng', 'GHOST, tín hiệu của anh là cơ hội cuối cùng của thành phố.'),
     ('GHOST', 'Tôi nghe rõ. Thay mặt lực lượng nổi dậy, tôi sẽ mở đường qua các khu dân cư bị phong tỏa và vô hiệu hóa NEXUS.')))
CHAPTERS = (
    ('CHƯƠNG 1 · THỨC TỈNH', 'Phòng thí nghiệm bỏ hoang',
     (('Neural Interface', 'Neural Interface đã kết nối. Hãy sống sót cho đến khi đường truyền được mở.'),
      ('Đài phản kháng', 'Thiết bị trên tay anh chuyển cử chỉ thành lệnh dùng kỹ năng. Nó cần năng lượng. Ngừng ra chiêu một giây để pin bắt đầu hồi.'),
      ('GHOST', 'Tôi thấy vòng phong tỏa NEXUS Lockdown đang thu hẹp. Tôi sẽ ở trong vòng an toàn.'))),
    ('CHƯƠNG 2 · THÀNH PHỐ BỊ PHONG TỎA', 'Neo City',
     (('Đài phản kháng', 'NEXUS đang phong tỏa các tuyến đường. Duy trì tín hiệu và vượt qua khu vực này.'),
      ('GHOST', 'Tôi sẽ tận dụng linh kiện và nguồn điện từ robot. Mỗi lõi kỹ năng Neural Core mở thêm một năng lực cho Neural Interface.'))),
    ('CHƯƠNG 3 · ĐỘI QUÂN MÁY MÓC', 'Nhà máy robot',
     (('Đài phản kháng', 'Đây là nơi các đơn vị robot được lắp ráp. Một mô-đun Neural Core có thể vẫn còn hoạt động.'),
      ('GHOST', 'Dây chuyền vẫn chạy dù nhà máy đã sơ tán. Ai đã ra lệnh sản xuất thêm robot?'))),
    ('CHƯƠNG 4 · SỰ THẬT BỊ CHE GIẤU', 'Trung tâm dữ liệu AI',
     (('Đài phản kháng', 'Các bản ghi cho thấy NEXUS đã tự mở rộng quyền hạn. Chúng ta cần duy trì kết nối.'),
      ('GHOST', 'Tôi đang gửi bản ghi về các khu dân cư. Mọi người cần biết ai đã khóa cửa nhà mình.'))),
    ('CHƯƠNG 5 · NGUỒN NĂNG LƯỢNG CUỐI CÙNG', 'Trung tâm năng lượng',
     (('Đài phản kháng', 'Đây là cơ hội cuối cùng để chuẩn bị trước khi tiến vào trung tâm điều khiển.'),
      ('GHOST', 'Tôi sẽ giữ đường truyền cho tới khi các khu phố có thể tự cấp điện.'))),
)
BRIDGES = (
    'Đường truyền đã mở. Từ bên kia cánh cửa phòng thí nghiệm, Neo City đang gọi.',
    'Đã xác định được tọa độ NEXUS. Anh có thể đối đầu ngay hoặc tiếp tục thu thập sức mạnh.',
    'Từ nhà máy, một đường cáp dẫn về trung tâm dữ liệu. Ta có thể lần theo nó hoặc tiến thẳng đến NEXUS.',
    'Bản ghi đã được gửi đi. Anh có thể nạp thêm năng lượng hoặc bắt đầu chiến dịch cuối cùng.',
    'Nguồn điện dự phòng đã sẵn sàng. Đã đến lúc giành lại Neo City.',
)
FINAL = ('CHƯƠNG CUỐI · CUỘC NỔI DẬY', 'Commander Hunt · Chiến dịch đối đầu NEXUS',
         (('NEXUS', 'GHOST. Sự chống đối của ngươi làm suy giảm tính ổn định của Neo City.'),
          ('GHOST', 'Một thành phố không có tự do không thể gọi là an toàn.')))
ENDINGS = {
    'win': 'NEXUS đã ngừng kiểm soát. Tín hiệu của những khu phố dần trở lại. Neo City cuối cùng có thể tự quyết định tương lai.',
    'lose': 'Kết nối Neural Interface bị gián đoạn. Nhiệm vụ chưa hoàn thành.',
}


class StoryManager:
    def __init__(self):
        self.begin(0)

    def begin(self,stage,boss=False):
        self.boss=boss
        self.pages=[FINAL] if boss else ([OPENING] if stage==0 else [])+[CHAPTERS[stage]]
        self.page=0
        self.progress=0.

    @property
    def scene(self):
        return self.pages[self.page]

    @property
    def length(self):
        return sum(len(line) for _,line in self.scene[2])

    def update(self,dt):
        self.progress=min(self.length,self.progress+dt*50)

    def advance(self):
        if self.progress<self.length:
            self.progress=self.length
        elif self.page+1<len(self.pages):
            self.page+=1
            self.progress=0.
        else:
            return True
        return False

