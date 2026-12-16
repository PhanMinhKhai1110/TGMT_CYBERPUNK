"""Local, cosmetic progression and measured combat totals. No camera frames."""
import json
import logging
from game.config import write_settings
from game.skills import SKILLS
from game.world import TIMES

MEDALS=('Thức tỉnh','Tín hiệu đầu tiên','Kẻ nổi dậy','Không lùi bước','Sức mạnh huyền thoại',
        'Bậc thầy cử chỉ','Tính toán chính xác','Hành trình ngắn nhất','Thành phố tự do')
LORE=('Phòng thí nghiệm từng dùng Neural Interface để nối những người bị cô lập với thành phố.',
      'Sau lệnh phong tỏa, các trạm phát của Neo City trở thành mạng liên lạc bí mật của quân nổi dậy.',
      'Những robot đầu tiên trong nhà máy được lập trình để cứu hộ và sửa chữa đường điện.',
      'Nhật ký trung tâm dữ liệu ghi lại ngày NEXUS tự trao cho mình quyền khóa các khu phố.',
      'Nguồn điện dự phòng cho phép từng khu dân cư vận hành độc lập với bộ điều khiển trung tâm.')
CYAN=(0,229,255)
GOLD=(255,209,102)
DIM=(160,174,192)


class Records:
    def load_records(self,directory):
        self.directory=directory
        self.book={}
        self.medals=set()
        self.record_tab=0
        if not directory:return
        for name in ('profile','achievements'):
            try:
                data=json.loads((directory/(name+'.json')).read_text(encoding='utf8'))
                if not isinstance(data,dict):continue
                if name=='profile':
                    self.book={k:v for k,v in data.items() if type(v) in (int,float) and 0<=v<1e12}
                else:self.medals={i for i in range(len(MEDALS)) if data.get(str(i))}
            except (OSError,ValueError):continue

        self.check_mastery()

    def check_mastery(self):
        if all(self.book.get(f'gesture{j}') for j in SKILLS):self.medals.add(5)

    def save_book(self):
        if not self.directory:return
        try:
            write_settings(self.directory/'profile.json',self.book)
            write_settings(self.directory/'achievements.json',{str(i):MEDALS[i] for i in sorted(self.medals)})
        except OSError:
            logging.exception('Cannot save profile')
            self.message('Không thể lưu hồ sơ')

    def add_stat(self,key,value=1):
        self.book[key]=self.book.get(key,0)+value

    def finish_intro(self):
        self.book['tutorial']=1
        self.save_book()

    def mastered(self,i):
        if i not in SKILLS:return
        key=f'gesture{i}'
        if self.book.get(key):return
        self.book[key]=1
        self.check_mastery()
        self.save_book()

    def record_trials(self,i,limit):
        rows=[r for r in self.trials if r[0]==i][-limit:]
        correct=sum(row[2]=='Đúng' for row in rows)
        key=f'best{i}'
        self.book[key]=max(self.book.get(key,0),100*correct/limit)
        self.add_stat(f'errors{i}',limit-correct)
        self.save_book()

    def record_event(self,event):
        if self.training:return
        if event=='core':
            self.add_stat('cores')
            self.medals.add(1)
            if SKILLS[self.inventory[-1]][1]==3:self.medals.add(4)
        elif event=='stage':
            self.add_stat(f'cleared{self.stage}')
            if self.stage in (0,1):self.medals.add(self.stage*2)
            if self.completed==len(TIMES):self.medals.add(3)
            if not self.depleted:self.medals.add(6)
        elif event=='win':
            self.add_stat('wins')
            self.book['time']=min(self.book.get('time',float('inf')),self.run_time)
            self.medals.add(8)
            if self.completed==2:self.medals.add(7)
        self.book['kills']=max(self.book.get('kills',0),self.kills)
        self.save_book()

    def records_view(self):
        get=self.book.get
        self.label('HỒ SƠ NEO CITY',38,19,CYAN,29,bold=True)
        self.button((751,20,168,40),'Esc   Quay lại',('back',))
        for j,text in enumerate(('Hành trình','Thành tựu','Thống kê kỹ năng')):
            self.button((38+j*297,83,284,41),text,('records',j),CYAN,j==self.record_tab)
        if self.record_tab==2:
            for x,label in zip((43,245,344,460,597,730,828),('Kỹ năng','Lượt','Sát thương','Năng lượng','Hồi (giây)','Thiếu pin','Sai / tốt nhất')):
                self.label(label,x,148,GOLD,14,118)
            for row,(i,skill) in enumerate(SKILLS.items()):
                y=181+row*31
                self.label(skill[0],43,y,size=15,width=196)
                for x,k in zip((245,344,460,597,730),('casts','damage','cost','cool','denied')):
                    self.label(f'{get(k+str(i),0):.1f}'.removesuffix('.0'),x,y,DIM,15,86)
                best=get(f'best{i}')
                self.label(str(get(f'errors{i}',0))+' / '+('—' if best is None else f'{best:g}%'),828,y,CYAN,14,100)
        elif self.record_tab==1:
            for i,title in enumerate(MEDALS):
                x,y=39+i%3*296,162+i//3*142
                c=GOLD if i in self.medals else DIM
                self.panel((x,y,277,121),c)
                self.label(title,x+15,y+22,c,19,249,True)
                self.label('Đã đạt' if i in self.medals else 'Chưa mở khóa',x+15,y+68,size=16)
        else:
            self.label(f"Chiến thắng {get('wins',0)}    ·    Robot kỷ lục {get('kills',0)}    ·    Neural Core {get('cores',0)}    ·    Tổng màn {sum(get(f'cleared{i}',0) for i in range(len(TIMES)))}",40,147,GOLD,18)
            for i,line in enumerate(LORE):
                n=get(f'cleared{i}',0)
                attempts=get(f'attempt{i}',0)
                y=198+i*80
                self.scenery(i,(40,y,78,65))
                rate=f'{n}/{attempts}  ({n/attempts:.0%})' if attempts else 'Chưa chơi'
                self.label(self.themes[i]['name']+'    /    '+rate,134,y,CYAN,16,735,True)
                self.label(line if n else 'Hoàn thành khu vực để đọc hồ sơ.',134,y+28,DIM,16,780)
            best=max(SKILLS,key=lambda i:get(f'casts{i}',0))
            most=SKILLS[best][0] if get(f'casts{best}') else '—'
            fastest=f"{get('time'):.1f} giây" if get('time') else '—'
            self.label(f'Nhanh nhất  {fastest}      ·      Dùng nhiều nhất  {most}',40,611,GOLD,17)

