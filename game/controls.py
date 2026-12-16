"""Local camera preferences, calibration and read-only recognition feedback."""
import json
import logging
import time
from statistics import median
import pygame as pg
from game.config import ROOT, write_settings
from game.gestures import PRESETS, DEFAULTS, LIMITS, POSE_LABELS, STEPS, GestureReader
from game.skills import SKILLS
from game.joystick import Calibration, STICK, has_room, offset

CYAN=(0,229,255)
GOLD=(255,209,102)
GREEN=(54,230,160)
RED=(255,71,87)
MUTED=(160,174,192)
CONTROL_FILE=ROOT/'config'/'gestures.json'
LABELS={'right':'Độ nhạy tay phải','bend':'Dung sai cong (°)','hold':'Giữ đơn (s)',
        'step':'Giữ mỗi bước (s)','interval':'Chờ bước kế (s)','timeout':'Tổng 2 bước (s)',
        'transition':'Bỏ qua nhiễu (s)','rearm':'Đổi tư thế (s)','smooth':'Làm mượt',
        'motion':'Vuốt / lòng tay','angle':'Góc duỗi (°)','right_gap':'Mất dấu (s)',
        'thumb':'Cái mở · chữ L','pinch':'Chụm ngón'}
CALIBRATE=('Đặt tay trái tại vị trí nghỉ','Mở tay tự nhiên, cổ tay thoải mái',
           'Chụm ngón cái và trỏ','Nắm nhẹ tay phải',
           'Giơ ngón trỏ','Giơ hai ngón chữ V','Cong tay kiểu móng vuốt','Thả lỏng các ngón')


class Controls:
    def control_init(self):
        self.controls=DEFAULTS.copy()
        try:values=json.loads(CONTROL_FILE.read_text(encoding='utf8'))
        except (OSError,ValueError):values={}
        if not isinstance(values,dict):values={}
        profiles=values.get('joysticks',{})
        self.stick_profiles=profiles if isinstance(profiles,dict) else {}
        self.stick_cal=None
        self.stick_message=''
        self.select_stick(self.cfg['camera'])
        for k,(_,lo,hi,_) in LIMITS.items():
            if k in STICK:continue
            if 'step' not in values and k=='timeout':continue
            v=values.get(k)
            if type(v) in (float,int) and lo<=v<=hi:self.controls[k]=v
        self.feedback=values.get('feedback',True) is True
        self.debug=values.get('debug',False) is True
        self.hands.options=self.controls.copy()
        self.trace_key=None
        self.cal_step=None
        self.cal_message=''
        self.raw_request=None
        self.response_ms=0
        self.training=False

    def select_stick(self,index):
        self.stick_index=str(index)
        saved=self.stick_profiles.get(self.stick_index,{})
        if not isinstance(saved,dict):saved={}
        for k,(default,lo,hi,_) in STICK.items():
            val=saved.get(k)
            self.controls[k]=val if type(val) in (int,float) and lo<=val<=hi else default
        if self.controls['dead']>=self.controls['radius']:
            self.controls.update(dead=.05,radius=.15)
        self.guides=saved.get('guides',True) is True
        self.stick_cal=None
        self.stick_message=''

    def persist_controls(self,stick_only=False):
        with self.hands.lock:
            self.hands.options=self.controls.copy()
            self.hands.move=pg.Vector2()
        if not stick_only:self.gestures=GestureReader(self.controls)
        self.stick_profiles[self.stick_index]=dict({k:self.controls[k] for k in STICK},guides=self.guides)
        values={k:v for k,v in self.controls.items() if k not in STICK}
        values.update(feedback=self.feedback,debug=self.debug,joysticks=self.stick_profiles)
        try:write_settings(CONTROL_FILE,values)
        except OSError:self.stick_message=self.cal_message='Không thể lưu hiệu chỉnh'

    def stick_action(self,command,step=0):
        self.stick_message=''
        if command=='start':
            self.stick_cal=Calibration()
            self.buttons=[]
            return
        if command=='cancel':
            self.stick_cal=None
            self.buttons=[]
            return
        if command=='save':
            if not self.stick_cal or not self.stick_cal.proposal:return
            self.controls['cx'],self.controls['cy']=self.stick_cal.proposal
            self.stick_cal=None
            self.buttons=[]
            self.stick_message='Đã lưu tâm cho camera này'
        elif command=='reset':
            self.controls.update({k:v[0] for k,v in STICK.items()})
            self.guides=True
        elif command=='guides':self.guides=not self.guides
        else:
            _,lo,hi,inc=STICK[command]
            c=self.controls.copy()
            c[command]=round(max(lo,min(hi,c[command]+inc*step)),4)
            if c['radius']-c['dead']<.0199:
                self.stick_message='Phạm vi phải lớn hơn vùng nghỉ ít nhất 2%'
                return
            if not has_room((c['cx'],c['cy']),c['radius']+.02,self.hands.aspect):
                self.stick_message='Tâm quá sát mép · giảm phạm vi hoặc đo lại'
                return
            self.controls.update(c)
        self.persist_controls(stick_only=True)

    def stick_view(self):
        self.label(f'Camera {self.stick_index}   /   Joystick tay trái',223,86,CYAN,22,bold=True)
        self.panel((221,141,376,344),CYAN)
        self.webcam((229,149,360,270))
        self.label(self.hands.status,235,428,MUTED,15,348)
        self.label(self.stick_message or 'Vàng · đứng yên     Cyan · tốc độ tối đa',235,453,GOLD,14,348)
        labels=('Tâm ngang','Tâm dọc','Vùng trung tính','Phạm vi tối đa','Độ nhạy','Làm mượt')
        for j,(key,label) in enumerate(zip(STICK,labels)):
            y=145+j*49
            value=self.controls[key]
            self.label(label,613,y+6,size=16,width=154)
            self.button((770,y,34,34),'−',('stick',key,-1))
            self.label(f'{value:.2f}×' if key=='left' else f'{round(value*100,1):g}%',844,y+6,CYAN,15,72,True,True)
            self.button((884,y,34,34),'+',('stick',key,1))
        self.button((612,445,305,39),'Hiện vòng và hướng di chuyển',('stick','guides'),CYAN,self.guides)
        self.button((222,497,374,44),'HIỆU CHỈNH TAY TRÁI',('stick','start'),CYAN,True)
        self.button((612,497,305,44),'Khôi phục mặc định',('stick','reset'),GOLD)
        self.label('WASD / mũi tên   Di chuyển     ·     1–4   Dùng kỹ năng     ·     Tab   Đổi nhóm     ·     P / Esc   Tạm dừng',222,552,MUTED,15,700)
        self.label('C   Khung camera     ·     N / B   Màn tiếp / NEXUS     ·     Space / Enter   Chọn / xác nhận',222,576,MUTED,15,700)
        self.button((612,610,305,40),'CỬ CHỈ TAY PHẢI',('tab',5),CYAN,True)
        self.button((222,610,374,40),'XEM CỬ CHỈ VÀ CÁCH DÙNG',('guide',1))

    def stick_dialog(self):
        cal=self.stick_cal
        with self.hands.lock:
            point,stamp,aspect=self.hands.left_point,self.hands.last,self.hands.aspect
            live=self.hands.frame is not None and time.monotonic()-stamp<self.controls['gap']
        if live:cal.feed(point,stamp,aspect,self.controls['radius'])
        elif not cal.proposal:
            cal.samples.clear()
            cal.progress=0.
            cal.message='Chưa có tín hiệu · kiểm tra camera'
        self.label('Hiệu chỉnh tay trái',480,21,CYAN,30,655,True,True)
        self.label('Đặt tay trái ở vị trí thoải mái, chừa khoảng trống để di chuyển cả bốn phía.',480,73,MUTED,17,834,False,True)
        self.panel((232,109,496,376),CYAN)
        self.webcam((240,117,480,360),proposal=cal.proposal)
        self.bar((240,500,480,6),cal.progress,CYAN)
        self.label(cal.message,480,522,GOLD,18,796,True,True)
        for j,(label,cmd) in enumerate((('Hủy','cancel'),('Đo lại','start'),('Xác nhận','save'))):
            self.button((160+j*218,578,204,51),label,('stick',cmd),CYAN,j==2,j<2 or bool(cal.proposal))

    def trace(self,skill):
        r=self.gestures
        key=(r.pose,r.chain,skill,self.gesture_hint.split(' · ')[-1].split(' hồi')[0])
        if key!=self.trace_key:
            logging.getLogger('gestures').info('%.3f %s %s %s %s',time.monotonic(),r.pose,r.chain,skill,self.gesture_hint)
            self.trace_key=key
        if skill is not None:
            self.raw_request=skill
            self.response_ms=1000*(self.last_sample-r.pending_at+max(0,time.monotonic()-self.last_sample))

    def on_request(self,skill,ok,stamp):
        if self.training:self.practice_request(skill,ok,stamp)

    def control_action(self,op,args):
        if op=='preset':
            self.controls.update(PRESETS[args[0]])
        elif op=='auto':self.controls['auto']=1-self.controls['auto']
        elif op=='control':
            k,direction=args
            _,lo,hi,step=LIMITS[k]
            self.controls[k]=round(max(lo,min(hi,self.controls[k]+direction*step)),4)
        elif op=='calibrate':
            self.cal_step=0 if args and args[0]=='both' else 1
            self.samples=[]
            self.measurements=[] if self.cal_step==0 else [None]
            self.cal_message=''
            self.recording=False
            return
        elif op=='sample':
            self.samples=[]
            self.recording=True
            self.cal_message='Giữ yên tay trong khung hình'
            return
        elif op=='control_reset':
            self.controls.update({k:v for k,v in DEFAULTS.items() if k not in STICK})
            self.cal_step=None
            self.cal_message='Đã khôi phục mặc định'
        elif op=='debug':self.debug=not self.debug
        elif op=='feedback':self.feedback=not self.feedback
        self.persist_controls()

    def capture_calibration(self,shape,left,stamp):
        j=self.cal_step
        if self.stick_cal or j is None or self.overlay!='settings' or self.tab!=5 or not self.recording:return
        values=left if not j else shape.features if shape else None
        if not values:
            self.samples.clear()
            self.cal_message='Không thấy đúng tay · đặt lại trong khung'
            return
        if not j:
            if not has_room(left,self.controls['radius']+.02,self.hands.aspect):
                self.samples.clear()
                self.cal_message='Quá sát mép · đưa tay vào trong'
                return
            if self.samples and offset(left,self.samples[0][1],self.hands.aspect).length()>.035:self.samples.clear()
        if self.samples and stamp-self.samples[-1][0]>.22:self.samples.clear()
        self.samples.append((stamp,values))
        if len(self.samples)<9 or stamp-self.samples[0][0]<(1.3 if j==0 else .55):return
        data=tuple(map(median,zip(*(v for _,v in self.samples))))
        self.recording=False
        if j:
            valid=(data[2]>112, data[1]<.48, data[2]<140,
                   data[4]>112 and data[5]<140, min(data[4:6])>112,
                   65<data[2]<155, data[2]>65)
            if not valid[j-1]:
                self.cal_message='Tư thế chưa rõ, hãy thử lại'
                return
        self.measurements.append(data)
        self.cal_step+=1
        self.cal_message=''
        if self.cal_step<len(CALIBRATE):return
        neutral,opened,pinch,fist,index,v,claw,rest=self.measurements
        self.cal_step=None
        natural=min(opened[2],index[4],*v[4:6])
        angle=min(145,max(fist[2]+30,natural-8))
        bend=max(12,min(24,round((angle-opened[2]+10)/2)*2))
        for k,val in dict(pinch=pinch[1]+.16,angle=angle,bend=bend,
                          curl=(claw[2]+max(claw[2]+8,rest[2]))/2).items():
            _,lo,hi,_=LIMITS[k]
            self.controls[k]=round(max(lo,min(val,hi)),4)
        if neutral:
            self.stick_cal=Calibration()
            self.stick_cal.proposal=neutral
            self.stick_cal.progress=1.
            self.stick_cal.message='Xác nhận tâm tay trái hoặc đo lại'
        self.cal_message='Đã lưu hiệu chỉnh tay phải'
        self.persist_controls()

    def controls_view(self):
        for j,(title,preset) in enumerate(PRESETS.items()):
            self.button((224+j*235,132,229,34),title,('preset',title),CYAN,
                        all(self.controls[k]==v for k,v in preset.items()))
        for j,(k,title) in enumerate(LABELS.items()):
            y=173+j*30
            self.label(title,225,y+5,MUTED,15,158)
            self.label(f'{self.controls[k]:g}',453,y+4,CYAN,16,56,True,True)
            for x,sign in [(391,-1),(493,1)]:
                self.button((x,y,30,28),'−' if sign<0 else '+',('control',k,sign))
        self.panel((544,173,384,417),CYAN)
        self.webcam((554,180,364,235))
        self.label(self.hands.status,559,422,MUTED,15,350)
        if self.cal_step is None:
            self.button((560,450,214,39),'Hiệu chỉnh tay phải',('calibrate',),CYAN,True)
            self.button((782,450,128,39),'Cả hai tay',('calibrate','both'))
            self.button((560,496,350,37),'Giữ để lặp Energy Blast',('auto',),CYAN,bool(self.controls['auto']))
        else:
            self.label(CALIBRATE[self.cal_step],560,448,GOLD,15,305)
            icon=(None,5,4,0,1,2,8,None)[self.cal_step]
            if icon is not None:self.draw_gesture_steps(icon,874,460,CYAN,0,first_only=True)
            self.button((560,474,350,38),f'Đo bước {self.cal_step} / 7' if self.cal_step else 'Đo tâm tay trái',('sample',),CYAN,True)
        self.label(self.cal_message,560,538,GOLD,14,350)
        self.label(f'Tổng 3 / 4 bước   {self.controls["timeout"]*1.5:g} / {self.controls["timeout"]*2:g} giây',560,563,MUTED,14,350)
        self.button((222,602,210,41),'Phản hồi tay · F2',('feedback',),CYAN,self.feedback)
        self.button((445,602,210,41),'Chẩn đoán · F3',('debug',),CYAN,self.debug)
        self.button((668,602,258,41),'Khôi phục mặc định',('control_reset',),GOLD)

    def feedback_view(self):
        if not (self.debug or self.feedback and (self.hands.running or self.training)):return
        r=self.gestures
        with self.hands.lock:
            raw,_,stamp=self.hands.sample
            shape=self.hands.shape
            fps,delay=self.hands.fps,self.hands.latency
        if time.monotonic()-stamp>self.controls['right_gap']:shape=raw=None
        ids=r.candidates()
        i=self.practice_id if self.training else ids[0] if ids else self.raw_request
        if not self.training and len(ids)>1:
            # Prefer the branch matching the incoming pose over a competing swipe.
            i=next((n for n in ids if STEPS[n][len(r.chain):len(r.chain)+1]==(raw,)),i)
        x=655
        y=252
        self.panel((x,y,297,239 if self.debug else 127),CYAN)
        pose_txt='Đã nhận diện xòe tay' if raw=='open' else POSE_LABELS.get(raw,'Đang nhận diện bàn tay' if shape else 'Chưa rõ')
        self.label(f'{pose_txt}  ·  Ổn định {r.stability*100 if raw else 0:.0f}%',x+11,y+7,CYAN,15,275,True)
        title=' / '.join(SKILLS[n][0] for n in ids) if ids and not self.training else SKILLS[i][0] if i is not None else 'Tay phải'
        self.label(title,x+11,y+31,size=15,width=274)
        if i is not None:
            progress=len(r.chain) if i in ids else 0
            if r.used and self.raw_request==i and self.gesture_hint.startswith('Đã dùng'):progress=10
            self.draw_gesture_steps(i,x+21,y+75,CYAN,progress)
        self.label('Thả lỏng hoặc đổi tư thế' if self.release_required else r.state,x+161,y+60,GOLD,14,126)
        reason=self.gesture_hint
        reason_col=MUTED
        if ids and not r.used and r.state!='Giữ để lặp':
            blk=self.blocked(i) if i is not None else ''
            reason=blk or 'Đã sẵn sàng cho lần tiếp theo'
            reason_col=GOLD if blk else GREEN
        if ids and r.chain!=('fist',):
            blk=self.blocked(i) if len(ids)==1 and i is not None else ''
            reason=f'Đã xác nhận bước {len(r.chain)} · {blk}' if blk else f'Đã xác nhận bước {len(r.chain)} · còn {max(0,r.expires.get(i,r.deadline)-stamp):.1f}s'
            reason_col=GOLD if blk else CYAN
        elif reason.startswith(('Sai','Hết','Mất')):
            reason_col=RED
        elif reason.startswith('Đã dùng'):
            reason_col=GREEN
        elif 'Không đủ năng lượng' in reason or 'Đang hồi' in reason:
            reason_col=GOLD
        if self.release_required:
            reason='Hãy thả lỏng hoặc đổi tư thế trong khung'
            reason_col=GOLD
        self.label(reason,x+11,y+98,reason_col,14,274)
        if not self.debug:return
        if self.raw_request is not None:
            self.label(SKILLS[self.raw_request][0],x+8,y+214,CYAN,12,98)
        if shape:
            self.label(' · '.join(shape.fingers),x+10,y+124,CYAN,13,275)
            for point in shape.points:
                pg.draw.circle(self.screen,CYAN,(x+53+int(point[0]*26),y+192+int(point[1]*24)),2)
        for j,line in enumerate((f'{POSE_LABELS.get(raw,"—")} → {POSE_LABELS.get(r.pose,"—")}',f'{fps:.1f} hình/giây · {delay:.0f} ms',
                                 f'Chuỗi {max(0,stamp-r.started) if r.chain else 0:.2f} giây',
                                 f'Phản hồi {self.response_ms:.0f} ms')):
            self.label(line,x+111,y+145+j*21,MUTED,14,176)

