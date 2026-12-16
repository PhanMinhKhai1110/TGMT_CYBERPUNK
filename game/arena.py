"""Isolated practice sessions. Explicitly armed trials only count camera input."""
import csv
import json
import time
from statistics import mean
import pygame as pg
from pygame.math import Vector2 as V
from game.config import ROOT
from game.skills import SKILLS, SKILL_IDS, COLORS, ENERGY_COST
from game.balance import MAX_ENERGY
from game.gestures import GestureReader, budget
from game.joystick import offset
from game.world import ROBOT_STATS

CYAN=(0,229,255)
GOLD=(255,209,102)
GREEN=(54,230,160)
REACH={2:100,3:190,4:170,5:145,6:250,7:210,11:290,12:180,13:250,14:320}


def training_settings():
    bounds={
        'robot_health_fraction':(.2,.01,1.), 'robots':(3,1,6), 'max_robots':(5,1,6),
        'rotation_degrees_per_second':(14,1,30), 'neutral_seconds':(.2,.15,.8),
        'required_successes':(3,1,8), 'suggest_calibration_after':(3,1,10),
    }
    try:
        raw=json.loads((ROOT/'config'/'training.json').read_text(encoding='utf-8-sig'))
    except (OSError,ValueError):
        raw={}
    if not isinstance(raw,dict):raw={}
    options={}
    for key,(default,lo,hi) in bounds.items():
        value=raw.get(key)
        options[key]=value if type(value)==type(default) and lo<=value<=hi else default
    options['robots']=min(options['robots'],options['max_robots'])
    return options


TRAINING=training_settings()
OPTIONS=('Robot di chuyển','Hiện phạm vi','Số sát thương')
LESSONS=('Kiểm tra tín hiệu webcam','Giữ chấm xanh trong vòng vàng','Di chuyển ít nhất 80 đơn vị',
         'Mở tay phải tự nhiên · cổ tay thoải mái','Nắm nhẹ tay để dùng Energy Blast','Đi nhặt viên hồi máu',
         'Trong trận, ngừng dùng chiêu để hồi năng lượng','Đi về tâm vòng xanh','Chạm vào Neural Core','Nhấn Enter để hoàn tất')


class Arena:
    def enter_lab(self,tutorial=False,journey=False):
        self.reset()
        self.training=True
        self.lesson=0 if tutorial else None
        self.after_lesson=journey
        self.practice_id=0
        self.limit=10
        self.options=[False,False,True]
        self.robot_count=TRAINING['robots']
        self.trials=[]
        self.trial_start=None
        self.result_text='Thả lỏng tay rồi nhấn T để đo'
        self.inventory=list(SKILL_IDS) if not tutorial else [0]
        self.reset_lab()

    def reset_lab(self):
        self.hp=100
        self.energy=float(MAX_ENERGY)
        self.start_map()
        self.show_skill_page()
        self.buildings=[]
        self.trial_start=None
        self.spawn=float('inf')
        self.core_done=True
        self.targets()

    def targets(self):
        self.enemies=[]
        for j in range(self.robot_count):
            model=list(ROBOT_STATS)[j%len(ROBOT_STATS)]
            maximum=ROBOT_STATS[model][0]*TRAINING['robot_health_fraction']
            pos=self.p+V(86,0).rotate(j*360/self.robot_count)
            self.enemies.append(dict(p=pos,home=pos.copy(),model=model,kind=0,
                                     hp=maximum,maximum=maximum,hit=0,friendly=0))

    def train_robot(self,e,dt):
        if e['hp']<=0:
            self.fx.append([e['p'].copy(),32,.32,GOLD])
            e.update(hp=e['maximum'],p=e['home'].copy(),friendly=0,stun=0)
            e.pop('source',None)
            e.pop('hurt',None)
        e['moving']=self.options[0] and not (self.freeze or e['stun'])
        if e['moving']:
            e['p']=e['p'].rotate(TRAINING['rotation_degrees_per_second']*dt)
            e['dir']='left' if e['p'].y>0 else 'right'

    def reset_input(self,require_release=True):
        self.gestures=GestureReader(self.controls)
        self.move_after=time.monotonic()
        self.last_sample=0.
        with self.hands.lock:
            self.release_pose=self.hands.sample[0] if self.hands.sample else None
        self.release_required=require_release
        self.neutral_at=None
        self.gesture_hint='Thả lỏng hoặc đổi tư thế' if require_release else ''

    def wait_release(self,pose,stamp,point,unit):
        if not self.release_required:return False
        previous=getattr(self,'release_pose',None)
        if self.gestures.motion_restart(pose,point,stamp,unit):
            self.audio.play('gestures/rearm')
            self.release_required=False
            self.gestures=GestureReader(self.controls)
            return False
        if not self.hands.frame or pose==previous and pose not in (None,'relaxed'):
            self.neutral_at=None
            return True
        # Require a longer, continuous absence for compatibility with old controls.
        if self.neutral_at is None or self.release_candidate!=pose:
            self.neutral_at=stamp
            self.release_candidate=pose
        delay=max(.4,TRAINING['neutral_seconds']) if pose is None else self.controls['rearm']
        if stamp-self.neutral_at+1e-6<delay:return True
        self.release_required=False
        self.gestures=GestureReader(self.controls)
        self.audio.play('gestures/rearm')
        self.gesture_hint='Sẵn sàng cho lần tiếp theo'
        if pose and pose!='relaxed':
            self.gestures.pending=pose
            self.gestures.pending_at=self.neutral_at
            self.gestures.rearmed=True
        return False

    def leave_lab(self):
        start=self.after_lesson
        self.training=False
        self.paused=False
        self.reset()
        if start:self.begin_story()

    def practice_request(self,skill,ok,stamp):
        if self.lesson is not None:
            if self.lesson==4 and skill==0 and ok:
                self.lesson=5
                self.items=[[self.p+V(75,0),'HP']]
                self.hp=82
            return
        if ok:self.mastered(skill)
        if self.trial_start is None or stamp<self.trial_start:return
        self.finish_trial(skill,ok)

    def finish_trial(self,skill=None,ok=False):
        target=self.practice_id
        label='Không nhận diện' if skill is None else 'Đúng' if skill==target else 'Kích hoạt nhầm' if ok else 'Sai'
        ms=round(self.response_ms) if skill is not None else ''
        reason='Hết thời gian' if skill is None else '' if ok else self.rejection
        self.trials.append((target,skill,label,ok,ms,reason))
        self.trial_start=None
        n,correct,avg=self.summary(target)
        self.result_text=f'{label} · {correct}/{n} đúng · {avg} ms'
        if n%self.limit==0:
            self.record_trials(target,self.limit)
            self.overlay='results'

    def summary(self,i):
        rows=[r for r in self.trials if r[0]==i]
        delays=[r[4] for r in rows if r[4]!='']
        return len(rows),sum(r[2]=='Đúng' for r in rows),round(mean(delays)) if delays else '—'

    def export(self):
        if not self.trials:
            self.result_text='Chưa có lượt đo'
            return
        try:
            directory=ROOT/'reports'
            directory.mkdir(exist_ok=True)
            path=directory/f'gestures-{time.time_ns()}.csv'
            with path.open('x',newline='',encoding='utf-8-sig') as f:
                out=csv.writer(f)
                out.writerow(('Mục tiêu','Nhận diện','Kết quả','Đã kích hoạt','Phản hồi bước cuối (ms)','Lý do từ chối'))
                for i,j,*fields in self.trials:out.writerow([SKILLS[i][0],SKILLS[j][0] if j is not None else '',*fields])
            self.result_text='Đã lưu CSV trong reports'
        except OSError:self.result_text='Không thể ghi CSV'

    def lab_action(self,cmd,arg=None):
        if cmd=='exit':self.leave_lab()
        elif cmd=='complete' and self.lesson==9:
            self.finish_intro()
            self.leave_lab()
        elif cmd=='select' and self.trial_start is None:
            if arg not in SKILLS:return
            self.practice_id=arg
            self.skill_page=SKILL_IDS.index(arg)//4
            self.show_skill_page()
            self.result_text='Thả lỏng tay rồi nhấn T để đo'
            self.gestures=GestureReader(self.controls)
        elif cmd=='option':self.options[arg]=not self.options[arg]
        elif cmd=='targets':self.targets()
        elif cmd=='count':
            self.robot_count=min(TRAINING['max_robots'],max(1,self.robot_count+arg))
            self.targets()
        elif cmd=='reset':self.reset_lab()
        elif cmd=='measure' and self.trial_start is None:
            with self.hands.lock:
                live=bool(self.hands.frame) and time.monotonic()-self.hands.last<=self.controls['gap']
                pose=self.hands.sample[0]
            if not live:
                self.result_text='Cần tín hiệu webcam mới'
            elif self.release_required or pose not in (None,'relaxed'):self.result_text='Thả lỏng tay phải trước khi đo'
            else:
                self.trial_start=time.monotonic()
                self.result_text='Thực hiện ngay cử chỉ đã chọn'
                self.gestures=GestureReader(self.controls)
        elif cmd=='results' and self.trial_start is None:self.overlay='results'
        elif cmd=='csv':self.export()
        elif cmd=='limit' and self.trial_start is None:self.limit=30-self.limit
        elif cmd=='resume':self.overlay=None

    def lab_tick(self,dt):
        self.energy=float(MAX_ENERGY)
        if self.trial_start and time.monotonic()-self.trial_start>budget(self.practice_id,self.controls)+1.5:
            self.finish_trial()
        if self.lesson is None:return
        with self.hands.lock:
            left=self.hands.left_point
            aspect=self.hands.aspect
            stamp=self.hands.last
            shape=self.hands.shape
            valid=self.hands.frame and time.monotonic()-self.hands.last<self.controls['gap']
        if self.lesson==0 and valid:
            self.lesson=1
            self.neutral=[]
        elif self.lesson==1:
            center=self.controls['cx'],self.controls['cy']
            if not valid or not left or offset(left,center,aspect).length()>self.controls['dead']:
                self.neutral.clear()
            elif not self.neutral or self.neutral[-1][0]!=stamp:
                if self.neutral and offset(left,self.neutral[0][1],aspect).length()>.035:self.neutral.clear()
                self.neutral.append((stamp,left))
                if len(self.neutral)>=8 and self.neutral[-1][0]-self.neutral[0][0]>.5:
                    # Tutorial checks stability without overwriting a confirmed camera profile.
                    self.lesson=2
                    self.lesson_origin=self.p.copy()
        elif self.lesson==2 and self.p.distance_to(self.lesson_origin)>=80:
            self.lesson=3
            self.open_samples=[]
        elif self.lesson==3:
            if not valid or not shape or shape.pose!='open':self.open_samples.clear()
            elif not self.open_samples or self.open_samples[-1][0]!=stamp:
                self.open_samples.append((stamp,shape.features))
                if len(self.open_samples)>=7 and stamp-self.open_samples[0][0]>.35:
                    self.gestures=GestureReader(self.controls)
                    self.lesson=4
        elif self.lesson==5 and not self.items:
            self.lesson_time=self.elapsed
            self.lesson=6
        elif self.lesson==6 and self.elapsed-self.lesson_time>2:
            self.p=V(225,0)
            self.lesson=7
        elif self.lesson==7 and self.p.length()<120:
            self.core=[self.p+V(94,0),999]
            self.lesson=8
        elif self.lesson==8 and self.core and self.p.distance_to(self.core[0])<25:
            self.core=None
            self.lesson=9

    def lab_hud(self):
        if self.lesson is not None:
            self.label(f'Hướng dẫn  {self.lesson+1} / 10',480,14,CYAN,18,320,True,True)
            self.label(LESSONS[self.lesson],480,43,GOLD,16,336,True,True)
            self.button((303,86,350,36),'Hoàn thành' if self.lesson==9 else 'Bỏ qua hướng dẫn',
                        ('lab','complete' if self.lesson==9 else 'exit'))
            return
        i=self.practice_id
        n,hits,_=self.summary(i)
        self.label(f'PHÒNG LUYỆN TẬP    ·    Đúng {hits}/{n}',480,13,CYAN,16,320,True,True)
        self.label(SKILLS[i][4],480,41,GOLD,16,338,True,True)
        for pos,j in enumerate(SKILL_IDS):
            x,y=14+(pos%5)*48,123+(pos//5)*45
            c=COLORS[SKILLS[j][1]]
            self.button((x,y,43,41),'',('lab','select',j),c,i==j)
            self.draw_skill_icon(j,V(x+21,y+20),c,34)
        self.label(SKILLS[i][0],16,260,CYAN,18,239,True)
        for j,text in enumerate(OPTIONS):
            self.button((14,293+35*j,215,31),text,('lab','option',j),CYAN,self.options[j])
        self.label(f'Trong trận: {ENERGY_COST[i]} NL · Tập miễn phí',15,402,GREEN,15,214)
        self.button((14,432,215,34),'Đặt lại robot',('lab','targets'))
        for j,(name,cmd,arg) in enumerate([('−','count',-1),(f'{self.robot_count} robot','targets',0),('+','count',1)]):
            self.button((14+j*73,474,69,34),name,('lab',cmd,arg))
        self.button((14,512,215,32),'Đặt lại phòng · R',('lab','reset'))
        for j,(label,cmd) in enumerate([('Đo · T','measure'),(f'{self.limit} lượt','limit'),('Kết quả','results'),('Thoát','exit')]):
            self.button((290+j*96,85,91,35),label,('lab',cmd),GREEN if j==0 else CYAN,j==0)
        self.panel((295,125,370,29))
        info=self.result_text
        if self.trial_start is not None:info=f'Đang đo   ·   {max(0,budget(self.practice_id,self.controls)+1.5-time.monotonic()+self.trial_start):.1f} giây'
        self.label(info,480,128,GOLD,16,353,True,True)

    def results_view(self):
        self.label('Đánh giá cử chỉ',43,18,CYAN,28,bold=True)
        for x,text in zip((45,285,382,466,550,678,802),('Kỹ năng','Lượt','Đúng','Sai','Mất dấu','Dùng nhầm','Bước cuối')):
            self.label(text,x,77,GOLD,16,116)
        for pos,(i,s) in enumerate(SKILLS.items()):
            n,h,avg=self.summary(i)
            row=[s[0],n,h,*[sum(r[0]==i and r[2]==k for r in self.trials) for k in ('Sai','Không nhận diện','Kích hoạt nhầm')],f'{avg} ms']
            for x,v in zip((45,285,382,466,550,678,802),row):self.label(v,x,112+pos*31,size=16)
        self.label(self.result_text,46,608,GOLD,16,386)
        self.button((446,604,211,44),'Xuất CSV',('lab','csv'),GREEN,True)
        self.button((677,604,230,44),'Quay lại',('lab','resume'))

