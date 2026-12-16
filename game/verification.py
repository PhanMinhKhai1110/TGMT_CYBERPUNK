"""Optional practice runs in a separate scene while the journey stays frozen."""
import copy
import csv
import json
import logging
import time
import zlib
from dataclasses import dataclass, field
import pygame as pg
from pygame.math import Vector2 as V

from game.arena import TRAINING
from game.config import ROOT
from game.gestures import STEPS, MOTION, POSE_LABELS, step_window
from game.skills import SKILLS, COLORS, ENERGY_COST, RARITY_NAMES
from game.modern import ease

SKILL_VERIFICATION='skill_verification'
SKILL_RECEIVED='skill_received'
CYAN=(0,229,255)
GREEN=(54,230,160)
GOLD=(255,209,102)
DIM=(168,187,208)
REQUIRED=TRAINING['required_successes']


@dataclass
class Check:
    skill: int
    source: str
    previous: str
    scene: object
    signature: int
    streak: int=0
    attempts: int=0
    errors: int=0
    awaiting_hit: bool=False
    note: str='Thực hiện cử chỉ bằng tay phải'
    last_success: float=-1.
    response: int=0
    step: int=0
    unknown_at: float | None=None
    unknown_recorded: bool=False
    events: list=field(default_factory=list)

    @property
    def done(self):
        return self.streak>=REQUIRED


class Verification:
    def signature(self,i):
        steps=STEPS[i]
        keys={'angle','right','right_gap','bend','rearm','smooth','curl'}
        if len(steps)==1:keys.add('hold')
        if len(steps)>1:keys.update(('timeout','interval','step','transition'))
        if any(k in MOTION for k in steps):keys.update(('motion','smooth'))
        if any(k in steps for k in ('open','l','index')):keys.add('thumb')
        if any(k in steps for k in ('pinch','ok','fist')):keys.add('pinch')
        data=[SKILLS[i][0],steps,REQUIRED,{k:float(self.controls[k]) for k in keys}]
        return zlib.crc32(json.dumps(data,sort_keys=True).encode())

    def verified(self,i):
        return f'confirmed{i}' in self.book

    def practice_status(self,i):
        v=self.verification
        if v and v.skill==i and not v.done:return 'Đang luyện tập'
        return 'Đã hoàn thành luyện tập' if self.verified(i) else 'Chưa luyện tập'

    def reward(self,i,source):
        if i not in SKILLS or self.verification or self.received or i in self.inventory:return
        self.unlock_skill(i)
        if source=='core':
            self.totalcores+=1
            self.record_event('core')
        self.cue(f'rarity{SKILLS[i][1]}')
        self.received=(i,source)
        self.state=SKILL_RECEIVED
        self.buttons=[]
        self.reset_input()

    def choose_training(self,practice):
        if self.state!=SKILL_RECEIVED or not self.received:return
        i,source=self.received
        self.received=None
        self.wheel_result=None
        self.state='play' if source=='core' else 'choice'
        if source=='stage':self.release_next_map=True
        if practice:self.begin_check(i,source)
        else:self.resume_input()

    def resume_input(self):
        self.buttons=[]
        keys=pg.key.get_pressed()
        self.held_keys={k for k in (pg.K_1,pg.K_2,pg.K_3,pg.K_4) if keys[k]}
        self.reset_input()

    def begin_check(self,i,source):
        if i not in SKILLS:return
        if self.verification is not None:return
        # Share loaded art only. start_map replaces combat containers and timers.
        scene=copy.copy(self)
        scene.screen=pg.Surface((960,680))
        scene.sandbox=scene.training=True
        scene.overlay=None
        scene.inventory=[i]
        scene.used=set()
        scene.skill_page=0
        scene.lesson=None
        scene.stage=0
        scene.practice_id=i
        scene.robot_count=2
        scene.options=[False,True,True]
        scene.trial_start=None
        scene.reset_lab()
        self.verification=Check(i,source,self.state,scene,self.signature(i))
        self.overlay=None
        self.state=SKILL_VERIFICATION
        self.reset_input()
        self.buttons=[]

    def finish_check(self,skip=False):
        v=self.verification
        if not v or self.overlay or not (skip or v.done):return
        self.verification=None
        self.state=v.previous
        if v.source=='practice':self.overlay='inventory'
        self.resume_input()

    def check_action(self,command):
        v=self.verification
        if not v:return
        if command=='export' and v.events:
            try:
                directory=ROOT/'reports'
                directory.mkdir(exist_ok=True)
                with (directory/f'verification-{time.time_ns()}.csv').open('x',encoding='utf-8-sig',newline='') as stream:
                    out=csv.writer(stream)
                    out.writerow(('Kỹ năng','Lượt','Liên tiếp','Kết quả','Bước','Nhận nhầm','Phản hồi bước cuối (ms)'))
                    out.writerows(v.events)
                v.note='Đã xuất CSV vào reports'
            except OSError:v.note='Không thể ghi CSV'
            return
        if command=='continue':
            self.finish_check()
            return
        elif command=='skip':
            self.finish_check(skip=True)
            return
        elif command=='retry' and not v.done:
            v.streak=0
            v.awaiting_hit=False
            v.scene.reset_lab()
            v.note='Thả lỏng rồi thực hiện lại từ đầu'
        elif command in ('camera','calibrate'):
            self.tab=2 if command=='camera' else 5
            self.overlay='settings'
            if command=='calibrate':self.control_action('calibrate',[])
        elif command=='connect' and self.pending_cam is None:self.switch_camera(self.cfg['camera'])
        if self.verification and not v.done:self.reset_input()
        self.buttons=[]

    def outcome(self,success,note,wrong=None,unknown=False,break_streak=True):
        v=self.verification
        if not v or v.done:return
        v.awaiting_hit=False
        v.attempts+=1
        key=f'check{v.skill}_'
        self.add_stat(key+'attempts')
        if v.response:
            self.add_stat(key+'response_ms',v.response)
            self.add_stat(key+'timed')
        if success:
            v.streak+=1
            v.last_success=self.menu_t
            self.add_stat(key+'correct')
            if v.done:self.audio.play('gestures/sync',important=True)
            else:self.cue('unlock')
        else:
            if break_streak:v.streak=0
            v.errors+=1
            self.add_stat(key+('unknown' if unknown else 'wrong'))
            self.add_stat(key+f'step{v.step+1}')
            if wrong is not None:self.add_stat(key+f'confused{wrong}')
        v.events.append((SKILLS[v.skill][0],v.attempts,v.streak,note,v.step+1,
                         SKILLS[wrong][0] if wrong is not None else '',v.response or ''))
        v.note=note
        logging.getLogger('gestures').info('verification skill=%d step=%d result=%s other=%s ms=%d',
                                            v.skill,v.step+1,success,wrong,v.response)
        if v.done:
            self.book[f'confirmed{v.skill}']=v.signature
            self.save_book()
        final=self.gestures.pose
        self.reset_input()
        if success:
            self.release_pose=final
            self.gestures.pose=final
            self.gestures.completed=v.skill

    def evaluate_effect(self):
        v=self.verification
        s=v.scene
        i=v.skill
        # Each attempt starts with fresh actors, so no old effect can satisfy a check.
        hit=bool(s.impacts)
        if i==9:valid=s.shield>0 and s.reflect
        elif i==10:valid=s.freeze>0 and bool(s.enemies)
        elif i==6:valid=any(e['friendly']>0 and e.get('source')==6 for e in s.enemies)
        elif i==2:valid=hit and any(e.get('stun',0)>0 for e in s.enemies)
        elif i==4:valid=hit and any(e['home']!=e['p'] for e in s.enemies)
        elif i==13:valid=hit and s.disrupt>0 and any(e['friendly']>0 and e.get('source')==13 for e in s.enemies)
        else:valid=hit
        if valid:self.outcome(True,'Đã kích hoạt đúng kỹ năng')
        elif not (s.fields or s.shots) or s.elapsed>2:
            self.outcome(False,'Chưa có tác động lên mục tiêu')

    def check_tick(self,dt):
        v=self.verification
        if not v or self.overlay:return
        if not v.done and v.signature!=self.signature(v.skill):
            v.signature=self.signature(v.skill)
            v.streak=0
            v.awaiting_hit=False
            v.note='Cấu hình đã đổi · thực hiện lại'
            self.reset_input()
        v.scene.update(dt)
        if v.awaiting_hit:
            self.evaluate_effect()
            return
        if v.done:return
        with self.hands.lock:
            pose,point,stamp=self.hands.sample
            shape,unit=self.hands.shape,self.hands.unit
            active=self.hands.frame is not None
        now=time.monotonic()
        if not active or now-stamp>self.controls['right_gap']:
            v.unknown_at=None
            self.neutral_at=None
            self.gestures.reset('Mất tín hiệu camera')
            return
        if stamp<=max(self.last_sample,self.move_after):return
        if stamp-self.last_sample>self.controls['right_gap']:
            self.neutral_at=None
            self.gestures.reset('Đang tìm tay phải')
        self.last_sample=stamp
        if self.wait_release(pose if shape and shape.pose==pose else None,stamp,point,unit):
            v.unknown_at=None
            return
        reader=self.gestures
        before=reader.chain
        if shape is None or shape.pose!=pose or pose is None:
            reader.feed(None,point,stamp,unit)
            # Only a tracked, unclassified hand counts as unknown. Never penalize absence.
            if shape is None:
                v.unknown_at=None
                v.unknown_recorded=False
            elif v.unknown_recorded:return
            elif v.unknown_at is None:v.unknown_at=stamp
            elif stamp-v.unknown_at>=.65:
                v.unknown_at=None
                v.unknown_recorded=True
                v.response=0
                self.outcome(False,'Chưa rõ tư thế · đưa tay vào giữa hình',unknown=True,break_streak=False)
            return
        v.unknown_at=None
        v.unknown_recorded=False
        skill=reader.feed(pose,point,stamp,unit)
        self.audio.gesture(reader,before,skill)
        v.response=round(1000*max(0,now-reader.pending_at))
        v.step=min(len(before),len(STEPS[v.skill])-1)
        if reader.state.startswith(('Sai','Hết')):
            self.outcome(False,'Sai thứ tự · làm lại từ bước 1' if reader.state.startswith('Sai')
                         else 'Hết thời hạn chuỗi · làm lại',unknown=reader.state.startswith('Hết'))
        elif skill is not None:
            if skill!=v.skill:
                self.outcome(False,'Đã nhận '+SKILLS[skill][0]+' · thử lại',skill)
                return
            v.scene.reset_lab()
            if not v.scene.cast(skill,reader.direction if skill==5 else 0):
                self.outcome(False,v.scene.rejection)
                return
            v.awaiting_hit=True
            v.note='Đang kiểm tra tác động'
            self.evaluate_effect()
        elif reader.chain:
            # Restarting the recipe without its required next step breaks the streak.
            restarted=before and reader.chain!=before and reader.chain[:len(before)]!=before
            if restarted or (before and reader.chain!=before and v.skill not in reader.candidates()):
                self.outcome(False,'Sai bước · thực hiện lại từ đầu')

    def draw_check(self):
        v=self.verification
        i=v.skill
        name,tier,cd,damage,pose,_,desc=SKILLS[i]
        c=COLORS[tier]
        r=self.gestures
        self.label('NEURAL INTERFACE    /    LUYỆN TẬP KỸ NĂNG',27,11,CYAN,21,461,True)
        subtitle={'core':'Neural Core  ·  Đã sở hữu kỹ năng','stage':'Thưởng qua màn  ·  Đã sở hữu kỹ năng',
                  'practice':'Kho kỹ năng  ·  '+self.practice_status(i)}
        self.label(subtitle[v.source],28,42,DIM,14,461)
        self.button((502,15,125,38),'Xuất CSV',('check','export'),enabled=bool(v.events))
        self.button((639,15,128,38),'Camera',('check','camera'))
        self.button((778,15,157,38),'Về kho' if v.source=='practice' else 'Thoát bài tập',('check','skip'))
        self.panel((23,72,257,405),c)
        self.light((151,145),c,109)
        self.draw_skill_icon(i,V(151,145),c,102)
        self.label(name,151,204,c,22,232,True,True)
        self.label(RARITY_NAMES[tier],151,238,DIM,16,221,True,True)
        self.reward_text(desc,38,272,225)
        self.label(f'Sát thương cơ bản   {damage:g}',38,353,size=16,width=223)
        self.label(f'{ENERGY_COST[i]} năng lượng   ·   Hồi {cd:g} giây',38,382,CYAN,15,225)
        self.draw_gesture_steps(i,58,440,c)
        scene=v.scene
        scene.menu_t=self.menu_t
        scene.draw_world()
        self.panel((290,72,372,405),c)
        self.screen.blit(scene.screen,(297,80),(301,104,358,342))
        self.label('GHOST    /    KHU MÔ PHỎNG',476,93,CYAN,15,326,True,True)
        self.label('Năng lượng không giới hạn  ·  Không hồi chiêu',476,389,DIM,15,337,False,True)
        self.label(v.note,476,436,GREEN if self.menu_t-v.last_success<1 else GOLD,16,340,True,True)
        if v.streak and self.menu_t-v.last_success<.45 and self.cfg['fx']:
            self.light((476,252),GREEN,120)
            pg.draw.circle(self.screen,GREEN,(476,252),round(34+90*ease((self.menu_t-v.last_success)/.45)),2)
        self.panel((672,72,264,405),CYAN)
        with self.hands.lock:
            frame=self.hands.frame
            raw,_,stamp=self.hands.sample
            shape=self.hands.shape
        live=frame is not None and time.monotonic()-stamp<=self.controls['right_gap']
        if live:self.webcam((684,84,240,180),frame)
        else:
            self.label('Camera chưa có tín hiệu',804,120,GOLD,17,230,True,True)
            self.button((688,166,232,44),'Kết nối lại camera',('check','connect'),enabled=self.pending_cam is None)
        self.label('Tay phải  ·  '+(POSE_LABELS.get(raw,'Chưa rõ') if live and shape else 'Đang tìm'),804,274,CYAN,16,234,True,True)
        self.label(name,804,301,size=17,width=232,bold=True,center=True)
        self.label(pose,804,329,DIM,15,235,False,True)
        step=len(STEPS[i]) if v.done else len(r.chain) if i in r.candidates() else 0
        self.draw_gesture_steps(i,710,386,c,step)
        status='Đã xác nhận' if v.done else 'Thả lỏng hoặc đổi tư thế' if self.release_required else r.state
        if not live and not v.done:status='Đang tìm tín hiệu'
        self.label(status,804,416,GREEN if v.done else CYAN,15,237,True,True)
        if r.chain and not v.done:
            remaining=max(0,r.expires.get(i,stamp)-stamp)
            self.bar((694,452,151,5),remaining/step_window(i,self.controls),CYAN)
            self.label(f'{remaining:.1f} giây',850,441,DIM,13,75)
        self.label('ĐÃ HOÀN THÀNH LUYỆN TẬP' if v.done else f'{v.streak} / {REQUIRED} liên tiếp    ·    {v.attempts} lượt thử',
                   480,487,GREEN if v.done else CYAN,20,797,True,True)
        for j in range(REQUIRED):
            w=min(108,800//REQUIRED)
            x=480+(j-REQUIRED/2)*w
            active=j<v.streak
            self.panel((x+4,522,w-8,38),GREEN if active else DIM)
            self.label(f'Lần {j+1}',x+w/2,530,GREEN if active else DIM,15,w-28,True,True)
            if active:
                t=ease((self.menu_t-v.last_success)/.25) if j==v.streak-1 and self.cfg['fx'] else 1
                pg.draw.lines(self.screen,GREEN,False,[(x+11,541),(x+15,545),(x+15+t*8,545-t*10)],2)
        tip='Neural Interface đã đồng bộ với kỹ năng mới.' if v.done else (
            'Hãy hiệu chỉnh lại tay phải rồi thử tiếp.' if v.errors>=TRAINING['suggest_calibration_after'] else
            'Đổi tư thế trong khung hình. Khi bước sáng lên, chuyển sang bước tiếp theo.')
        self.label(tip,480,570,DIM,16,889,False,True)
        self.button((24,607,277,51),'Hiệu chỉnh cử chỉ',('check','calibrate'))
        self.button((314,607,248,51),'Thử lại',('check','retry'),enabled=not v.done)
        if v.done:
            self.button((575,607,360,51),'Về kho kỹ năng' if v.source=='practice' else 'Tiếp tục hành trình',
                        ('check','continue'),GREEN,True)
        else:
            self.button((575,607,360,51),'BỎ QUA HƯỚNG DẪN  ·  Tab',('check','skip'),DIM)
