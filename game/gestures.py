"""Camera-independent landmark analysis and timestamped gesture decoding."""
import math
from collections import deque
from statistics import median
from game.joystick import STICK

# default, minimum, maximum, step
LIMITS = {
    **STICK,
    'bend': (20,0,28,2), 'cross': (.14,.08,.45,.01),
    'step': (.15,.10,.20,.01), 'interval': (2.5,1.,4.,.1),
    'transition': (.30,.15,.5,.05), 'rearm': (.15,.15,.25,.01),
    'right_gap': (.25,.15,.35,.01), 'auto': (1,0,1,1),
    'curl': (118,85,135,2),
    'right': (1.,.7,1.4,.05), 'hold': (.14,.1,.2,.01),
    'motion': (.82,.45,1.6,.05), 'timeout': (4.,2.,6.,.1),
    'smooth': (.35,.1,.8,.05), 'angle': (142,120,165,2),
    'gap': (.18,.1,.25,.01), 'thumb': (.68,.42,1.1,.02),
    'pinch': (.31,.15,.48,.02),
}
DEFAULTS={k:v[0] for k,v in LIMITS.items()}
POSE_LABELS={'relaxed':'Thả lỏng','fist':'Nắm nhẹ','index':'Ngón trỏ','v':'Chữ V','open':'Xòe tay',
             'three':'Ba ngón','l':'Chữ L','pinch':'Chụm ngón',
             'claw':'Móng vuốt','ok':'OK'}
STEPS=(('fist',),('index',),('v',),('three','↔'),('pinch','↓'),('open','↔'),
       ('l','pinch'),('pinch','open'),('claw','open'),('open','↑'),('open','↓'),
       ('ok','v'),('ok','index','↓'),('ok','l','pinch','open'),
       ('ok','fist','open','fist'))
MOTION={'↔','↓','↑'}
# Fixed timing for Black Hole and Thunder Storm only.
POSE_PAIRS={7,11}
PAIR_HOLD=.15

def step_window(i,cfg):
    return 3. if i in POSE_PAIRS else cfg['interval']


PRESETS={
    'Thoải mái':dict(hold=.14,step=.15,interval=2.5,timeout=4.,bend=20,transition=.30,rearm=.15,smooth=.35),
    'Cân bằng':dict(hold=.13,step=.14,interval=2.,timeout=3.5,bend=14,transition=.25,rearm=.18,smooth=.4),
    'Phản hồi nhanh':dict(hold=.10,step=.12,interval=1.6,timeout=3.,bend=10,transition=.2,rearm=.15,smooth=.2),
}

def budget(i,cfg):
    if i in POSE_PAIRS:return 5.
    return cfg['timeout']*max(2,len(STEPS[i]))/2


class HandShape:
    def __init__(self,points,cfg=DEFAULTS,previous=None,dt=None):
        self.pose=None
        self.fingers=['?']*5
        self.features=None
        self.points=()
        if len(points)!=21 or not all(math.isfinite(v) for p in points for v in p):return
        unit=max(math.dist(points[0],points[9]),math.dist(points[5],points[17]))
        if unit<1e-6:return
        p=self.points=tuple(tuple((x-y)/unit for x,y in zip(q,points[0])) for q in points)
        old=getattr(previous,'fingers',())
        if dt and 0<dt<.12 and getattr(previous,'points',()):
            w=cfg['smooth']**(dt*45)
            p=self.points=tuple(tuple(a*w+b*(1-w) for a,b in zip(u,v))
                                for u,v in zip(previous.points,p))
        previous=getattr(previous,'pose',previous)
        width=max(.01,math.dist(p[17],p[5]))
        def across(a,b):
            return sum((x-y)*(u-v) for x,y,u,v in zip(p[a],p[b],p[17],p[5]))/width**2
        def d(a,b):return math.dist(p[a],p[b])
        def angle(a,b,c):
            ab,bc=d(a,b),d(b,c)
            if min(ab,bc)<.015:return None
            cos=(ab*ab+bc*bc-d(a,c)**2)/(2*ab*bc)
            return math.degrees(math.acos(max(-1,min(1,cos))))
        angles=[]
        ratios=[]
        reaches=[]
        spread=d(4,5)
        for j,b in enumerate((1,5,9,13,17)):
            a=angle(b,b+1,b+2)
            tip=angle(b+1,b+2,b+3)
            if a is None or tip is None:return
            bend=.7*a+.3*tip
            angles.append(bend)
            ratio=d(b,b+3)/max(1e-6,sum(d(i,i+1) for i in range(b,b+3)))
            threshold=cfg['angle']-(cfg['right']-1)*18
            old_f=old[j] if len(old)==5 else '?'
            if j==0:
                h_ext=.055 if previous in ('l','open') or old_f in ('duỗi','mở') else 0
                h_fold=.04 if old_f=='gập' else 0
                extended=spread>cfg['thumb']-h_ext and d(4,17)>(.95 if old_f=='duỗi' else 1) and bend>(101 if old_f=='duỗi' else 106)
                partial=spread>cfg['thumb']-.12-h_ext and d(4,17)>.85 and bend>96
                folded=spread<cfg['thumb']-.08+h_fold
                self.fingers[0]='duỗi' if extended else 'mở' if partial else 'gập' if folded else 'gập nhẹ'
            else:
                ratios.append(ratio)
                reach=d(0,b+3)-d(0,b+1)
                reaches.append(reach)
                h_up=4 if old_f in ('duỗi','mở') else 0
                h_fold=5 if old_f=='gập' else 0
                extended=bend>=threshold-h_up and ratio>(.77 if old_f=='duỗi' else .8) and reach>(.06 if old_f=='duỗi' else .09)
                partial=bend>=max(cfg['curl']+3,threshold-cfg['bend'])-h_up and ratio>.71 and reach>(.02 if old_f in ('duỗi','mở') else .04)
                folded=ratio<(.60 if old_f=='gập' else .57) or d(b,b+3)<(.42 if old_f=='gập' else .39) or d(0,b+3)<d(0,b)+(.02 if old_f=='gập' else 0)
                if extended:self.fingers[j]='duỗi'
                elif partial and not folded:self.fingers[j]='mở'
                elif folded:self.fingers[j]='gập'
                else:self.fingers[j]='gập nhẹ'
        cross=across(4,5)
        med_bend=median(angles[1:])
        med_reach=median(reaches)
        med_ratio=median(ratios)
        self.features=(spread,d(4,8),med_bend,cross,angles[1],angles[2])
        thumb_open=self.fingers[0] in ('duỗi','mở')
        up=[f in ('duỗi','mở') for f in self.fingers[1:]]
        mask=tuple(up)
        pinch_limit=cfg['pinch']*cfg['right']+(.045 if previous in ('pinch','ok') else 0)
        close=d(4,8)<pinch_limit
        ok_fingers=up[1] and up[2] and (up[3] or self.fingers[4]=='gập nhẹ')
        ok_close=close or (ok_fingers and min(d(4,8),d(4,7))<pinch_limit+.08
                           and d(4,8)<d(4,12) and d(0,8)<d(0,12)-.10)
        fist_guard=self.fingers[1]=='gập' and self.fingers[2:].count('gập')==3
        # Natural open palm: accept slightly curved fingers, close spacing, relaxed/adducted thumb, and mild tilt.
        open_all=all(up) and med_reach>(.08 if previous=='open' else .11)
        open_natural=(sum(up)==3 and not (up[:3]==[True,True,True] and (self.fingers[4]=='gập' or d(0,20)<d(0,16)-.25))
                      and not (not up[0] and min(d(4,8),d(4,7))<.55 and d(0,8)<d(0,12)-.2)
                      and all(a>=cfg['curl']-4 for a in angles[1:]) and med_bend>=124 and med_reach>.14)
        if (open_all or open_natural) and not ok_close:
            self.pose='open'
        elif ok_close and not fist_guard:
            self.pose='ok' if ok_fingers else 'pinch'
        elif not any(up) and (self.fingers[1:].count('gập')>=3 or (med_reach<0 and med_ratio<.59 and med_bend<cfg['curl']-6)):
            self.pose='fist'
        elif mask==(True,True,True,False):self.pose='three'
        elif mask==(True,True,False,False):self.pose='v'
        elif mask==(True,False,False,False):self.pose='l' if thumb_open else 'index'
        elif not any(up) and self.fingers[1:].count('gập nhẹ')>=3 and med_bend<cfg['curl']+(4 if previous=='claw' else 0) and med_reach>-.03:
            self.pose='claw'
        else:self.pose='relaxed'


def hand_pose(points):
    return HandShape(points).pose


class Identity:
    """Use labels plus continuity. Suppress ambiguous crossings and duplicate labels."""
    def __init__(self):
        self.tracks={}

    def resolve(self,rows,now):
        result={}
        if len(rows)>1 and math.dist(rows[0][2],rows[1][2])<.085:return {}
        for j,(label,score,point) in enumerate(rows):
            near=sorted((math.dist(point,p),key) for key,(p,t) in self.tracks.items() if now-t<.2)
            if near and near[0][0]<.10:
                if len(near)>1 and near[1][0]-near[0][0]<.035:continue
                if label!=near[0][1] and score>.86:continue
                label=near[0][1]
            elif score<.75:continue
            if label in result:return {}
            result[label]=j
        for key,j in result.items():self.tracks[key]=(rows[j][2],now)
        return {v:k for k,v in result.items()}


class GestureReader:
    def __init__(self,cfg=None):
        self.cfg=cfg or DEFAULTS
        self.pending=self.pose=self.ready=self.last=None
        self.chain=()
        self.path=deque(maxlen=360)
        self.units=deque(maxlen=360)
        self.times=deque(maxlen=360)
        self.expires={}
        self.pending_at=self.started=self.deadline=self.stability=0.
        self.state='Sẵn sàng'
        self.used=False
        self.missing=None
        self.completed=None
        self.restart_stroke=None
        self.anchor=None
        self.rearmed=False
        self.changed=None
        self.direction=0
        self.filtered=None
        self._glitch=None

    def reset(self,reason):
        self.__init__(self.cfg)
        self.state=reason

    def confirm(self,repeat=True):
        self.used=self.ready!=0 or not repeat or not self.cfg['auto']
        self.completed=self.ready
        self.anchor=None
        self.changed=None
        self.state='Thả lỏng hoặc đổi tư thế' if self.used else 'Giữ để lặp'
        self.ready=None
        self.chain=() if self.used else ('fist',)

    def motion_restart(self,pose,point,stamp,unit):
        # A fresh stroke may begin after a short stop, with the same hand shape.
        i=self.completed if self.completed is not None else self.restart_stroke
        recipe=STEPS[i] if i is not None else ()
        if len(recipe)!=2 or recipe[0]!=pose or recipe[1] not in MOTION:
            self.anchor=None
            return False
        if self.anchor is None or math.dist(self.anchor[0],point)>.07*unit:
            self.anchor=(point,stamp)
        return stamp-self.anchor[1]>=self.cfg['rearm']

    def candidates(self):
        if not self.chain:return []
        return [i for i,end in self.expires.items() if self.last<=end+1e-6]

    def _begin_pose(self,pose,now):
        self.rearmed=False
        self.filtered=None
        self.pending=pose
        self.pending_at=now
        self.path.clear()
        self.units.clear()
        self.times.clear()
        self.state='Đang nhận diện bàn tay'

    def _append_sample(self,point,now,unit):
        if self.filtered is not None and self.times:
            # Time-corrected EMA on the mirrored trajectory only, never smooth across poses.
            weight=self.cfg['smooth']**(max(.001,now-self.times[-1])*45)
            point=tuple(a*weight+b*(1-weight) for a,b in zip(self.filtered,point))
        self.filtered=point
        self.path.append(point)
        self.times.append(now)
        self.units.append(max(.025,unit))

    def feed(self,pose,point,now,unit=.17):
        cfg=self.cfg
        if pose not in POSE_LABELS:pose=None
        if self.last is not None:
            if now<=self.last:return None
            if now-self.last>cfg['right_gap']:self.reset('Mất dấu tay')
        self.last=now
        if self.chain and self.chain!=('fist',) and now>self.deadline+1e-6:
            # Once a swipe expires, a stationary hand can start a new stroke.
            stroke=next((i for i in self.expires if len(STEPS[i])==2 and STEPS[i][-1] in MOTION),None)
            self.reset('Hết thời gian chuỗi')
            self.restart_stroke=stroke
            self.used=True
            self.pose=pose
            return None
        if pose is None:
            self.anchor=None
            self.changed=None
            if self.missing is None:self.missing=now
            if now-self.missing>=cfg['right_gap']:self.reset('Mất dấu tay')
            return None
        if self.missing is not None:
            if now-self.missing>=cfg['right_gap']:self.reset('Mất dấu tay')
            elif self.pending!=self.pose:self.pending_at+=now-self.missing
        self.missing=None
        self.last=now
        if self.pending is None:
            self._glitch=None
            self._begin_pose(pose,now)
        elif pose!=self.pending:
            if self._glitch and self._glitch[0]==pose:
                self._glitch[1].append((point,now,unit))
            else:
                self._glitch=[pose,[(point,now,unit)]]
            pts=self._glitch[1]
            if len(pts)<2 and now-pts[0][1]<.055:
                return None
            self._glitch=None
            self._begin_pose(pose,pts[0][1])
            if (self.used or self.chain==('fist',) and self.ready is None) and pose!=self.pose and self.changed is None:
                self.changed=pts[0][1]
            if pose!='relaxed' and not self.used:
                for p0,t0,u0 in pts[:-1]:
                    self._append_sample(p0,t0,u0)
        else:
            self._glitch=None
        if self.used and self.motion_restart(pose,point,now,unit):
            self.reset('Sẵn sàng')
            return self.feed(pose,point,now,unit)
        if self.used or self.chain==('fist',) and self.ready is None:
            if pose==self.pose:
                self.changed=None
                if self.used:
                    self.state='Thả lỏng hoặc đổi tư thế'
                    return None
            else:
                if self.changed is None:self.changed=now
                if now-self.changed+1e-6<cfg['rearm']:return None
                self.rearmed=now-self.pending_at>=cfg['rearm']-1e-6
                self.used=False
                self.completed=self.restart_stroke=None
                self.pose=None
                self.chain=()
        if pose=='relaxed':
            self.stability=0.
            self.state='Đang chờ bước '+str(len(self.chain)+1) if self.chain else 'Sẵn sàng'
            return None
        self._append_sample(point,now,unit)
        trial=self.chain+(pose,)
        # A shared prefix must not extend the other skills' original time limits.
        pool=self.candidates() if self.chain else range(len(STEPS))
        matches=[i for i in pool if STEPS[i][:len(trial)]==trial]
        valid=bool(matches)
        multi=self.chain or any(len(s)>1 and s[0]==pose for s in STEPS)
        hold=cfg['step'] if multi else cfg['hold']
        if POSE_PAIRS.intersection(matches):
            hold=PAIR_HOLD if self.chain else min(hold,PAIR_HOLD)
        if self.chain and pose!=self.pose and not valid:hold=max(hold,cfg['transition'])
        self.stability=min(1,(now-self.pending_at)/hold)
        if self.stability<.999 or (len(self.path)<3 and not self.rearmed):return None
        if pose!=self.pose:
            if self.chain and not valid:
                self.reset('Sai thứ tự · thử lại')
                self.used=True
                self.pose=pose
                return None
            if not self.chain:self.started=self.pending_at
            self.pose=pose
            self.ready=None
            self.chain=trial
            self.expires={}
        # With a custom preset, the shared first pose may qualify at different times.
        if len(self.chain)==1 and self.started==self.pending_at and pose in ('ok','pinch'):
            matches=[i for i,s in enumerate(STEPS) if s[0]==pose
                     and now-self.started+1e-6 >= (PAIR_HOLD if i in POSE_PAIRS else cfg['step'])]
        for i in matches:
            self.expires.setdefault(i,min(now+step_window(i,cfg),self.started+budget(i,cfg)))
        if not self.expires:return None
        self.deadline=max(self.expires.values())
        if self.ready is not None:return self.ready
        self.state=f'Đang chờ bước {len(self.chain)+1}'
        for i in self.candidates():
            tail=STEPS[i][len(self.chain):]
            if not tail or (len(tail)==1 and tail[0] in MOTION and self.motion(tail[0])):
                self.state='Đã xác nhận'
                self.ready=i
                return i

    def motion(self,kind):
        if len(self.path)<4:return False
        span=self.times[-1]-self.times[0]
        if span<.11:return False
        size=median(self.units)*self.cfg['motion']/self.cfg['right']
        x0,y0=self.path[0]
        pts=[((x-x0)/size,(y-y0)/size) for x,y in self.path]
        xs,ys=zip(*pts)
        x,y=pts[-1]
        segments=[math.dist(a,b) for a,b in zip(pts,pts[1:])]
        # Accumulate sub-threshold travel so slow sweeps work at high frame rates.
        anchor=pts[0]
        moves=0
        for pt in pts[1:]:
            if math.dist(anchor,pt)>.04:
                moves+=1
                anchor=pt
        if moves<3 or max(segments)>.66*sum(segments):return False
        if kind=='↔':
            self.direction=1 if x>0 else -1
            return abs(x)>=1 and max(ys)-min(ys)<.7*abs(x)
        return (y if kind=='↓' else -y)>=1 and max(xs)-min(xs)<(.35 if self.pose=='pinch' else .62)*abs(y)

