import logging
import os, math, random, time, threading, argparse
import pygame as pg
from pygame.math import Vector2 as V
from game.world import *
from game.balance import (MAX_ENERGY, REGEN, REGEN_DELAY, STAGE_BONUS, BOOST_DURATION,
                     BOOST_RATE, ENERGY_ITEMS, roll_item)
from game.story import StoryManager, TITLE
from game.interface import Interface, resized, CYAN, GOLD, LINE, DARK, font
from game.modern import mix, wash, side_art
from game.skills import ENERGY_COST, DEFENSIVE_DURATION, DEFENSIVE_GAP, SKILLS, COLORS, RARITY_NAMES, GestureReader
from game.config import ASSETS, ROOT
from game.arena import REACH
from game.joystick import movement, palm_center
from game.verification import SKILL_VERIFICATION, SKILL_RECEIVED
from game.gestures import HandShape, Identity, DEFAULTS, STEPS, POSE_LABELS
ANIM_DIRS=('Idle','Walk','Walk_Down','Walk_Left','Walk_Right','Walk_Up','Walk_Front_Alternate','Attack','Skill','Hurt','Defeat')
ITEM_INFO={
    'HP':('Health_Capsule.png','Viên hồi máu · Hồi 18 máu',(255,90,115)),
    'CD':('Cooldown_Chip.png','Chip tăng tốc · Rút ngắn thời gian hồi chiêu',(170,120,255)),
    'ATK':('Damage_Core.png','Tăng 25% sát thương tấn công trong 12 giây',(255,95,95)),
    'ARMOR':('Armor_Module.png','Mô-đun giáp · Khiên bảo vệ trong 3 giây',(85,185,255)),
    'SPD':('Speed_Booster.png','Tăng 35% tốc độ di chuyển trong 10 giây',(95,225,255)),
    'MAG':('Magnet_Core.png','Lõi Nam Châm (Hút vật phẩm)',(255,110,185)),
    'SAVER':('Energy_Saver.png','Tiết kiệm năng lượng · Giảm tới 40% thời gian hồi chiêu',(110,245,130)),
    'LUCK':('Lucky_Chip.png','Chip may mắn · Tăng tỷ lệ rơi vật phẩm',(255,215,75)),
    'REVIVE':('Revive_Core.png','Lõi Hồi Sinh (+1 Mạng)',(120,255,155)),
    'ENERGY':('Energy_Cell.png','Hồi 8 máu · Giảm tới 50% thời gian hồi chiêu còn lại',(65,235,255)),
}
MAP_THEMES=[
    {'name':'PHÒNG THÍ NGHIỆM BỎ HOANG','bg':(18,28,39),'alt':4,'grid':(34,52,66),'accent':(45,155,175),'accent2':(70,105,130),'spark':None},
    {'name':'NEO CITY','bg':(18,26,46),'alt':5,'grid':(36,54,88),'accent':(55,195,255),'accent2':(115,105,245),'spark':(80,210,255)},
    {'name':'NHÀ MÁY ROBOT','bg':(15,32,38),'alt':5,'grid':(30,68,72),'accent':(55,235,175),'accent2':(255,195,75),'spark':(80,245,190)},
    {'name':'TRUNG TÂM DỮ LIỆU AI','bg':(24,20,48),'alt':6,'grid':(52,42,96),'accent':(220,85,235),'accent2':(65,225,255),'spark':(235,110,255)},
    {'name':'TRUNG TÂM NĂNG LƯỢNG','bg':(30,18,36),'alt':6,'grid':(68,38,76),'accent':(255,200,75),'accent2':(255,75,120),'spark':(255,210,90)},
]
BOSS_THEME={'name':'THÁNH ĐỊA NEXUS','bg':(26,14,30),'alt':5,'grid':(64,26,52),'accent':(255,60,105),'accent2':(210,70,220),'spark':(255,80,120)}

def load_item_sprites(folder, size=30, hud_size=18):
    sprites,hud={},{}
    item_dir=ASSETS / folder
    if not os.path.isdir(item_dir):return sprites,hud
    for key,(fname,_,_) in ITEM_INFO.items():
        path=os.path.join(item_dir,fname)
        if not os.path.isfile(path):continue
        img=pg.image.load(path).convert_alpha()
        sprites[key]=pg.transform.scale(img,(size,size))
        hud[key]=pg.transform.scale(img,(hud_size,hud_size))
    core_path=os.path.join(item_dir,'Energy_Cell.png')
    if os.path.isfile(core_path):
        sprites['CORE']=pg.transform.scale(pg.image.load(core_path).convert_alpha(),(38,38))
    return sprites,hud

def load_character_sprites(folder, target_h):
    sprites={}
    char_dir=ASSETS / folder
    if not os.path.isdir(char_dir):return sprites
    for anim in ANIM_DIRS:
        anim_dir=os.path.join(char_dir,anim)
        if not os.path.isdir(anim_dir):continue
        files=[f for f in sorted(os.listdir(anim_dir)) if f.lower().endswith('.png') and 'strip' not in f.lower() and 'sheet' not in f.lower()]
        frames=[]
        for fname in files:
            img=pg.image.load(os.path.join(anim_dir,fname)).convert_alpha()
            h=target_h if img.get_width()==img.get_height() else round(target_h*1.09)
            w=max(1,round(h*img.get_width()/img.get_height()))
            frames.append(pg.transform.scale(img,(w,h)))
        if frames:
            sprites[anim]={'right':frames,'left':[pg.transform.flip(f,True,False) for f in frames]}
    return sprites
def load_skill_art():
    root = ASSETS / 'skills'
    art = {}
    for folder in ('icons', 'effects', 'status'):
        path = os.path.join(root, folder)
        art[folder] = {}
        if not os.path.isdir(path):
            continue
        for file in os.scandir(path):
            stem, extension = os.path.splitext(file.name)
            if not file.is_file() or extension.lower() != '.png':
                continue
            name = stem if folder == 'status' else stem.partition('_')[2].replace('_', ' ')
            image = pg.image.load(file.path).convert_alpha()
            bounds = image.get_bounding_rect(16)
            if bounds:
                art[folder][name] = image.subsurface(bounds).copy()
    return art


W,H=960,680; VH=550; FIELD=pg.Rect(0,0,W,VH); CENTER=V(0,0)
START_BUTTON = pg.Rect(38, 548, 270, 48)
GUIDE_BACK = pg.Rect(38, 582, 175, 38)
GUIDE_PREV = pg.Rect(224, 582, 160, 38)
GUIDE_NEXT = pg.Rect(756, 582, 166, 38)
GUIDE_TABS = ('Cách chơi', 'Chiêu 1–5', 'Chiêu 6–10', 'Chiêu 11–15', 'Robot', 'NEXUS')
GUIDE_RECTS = [pg.Rect(38+i*149, 75, 139, 35) for i in range(len(GUIDE_TABS))]

class Hands:
    def __init__(self,enabled=True,index=0):
        self.lock=threading.Lock()
        self.options=DEFAULTS.copy()
        self.shape=self.left_point=None
        self.fps=self.latency=0.
        self.unit=.17
        self.aspect=4/3
        self.move=V()
        self.sample=(None, (0, 0), 0)
        self.status='Đang bật webcam...' if enabled else 'Chế độ bàn phím'
        self.running=enabled
        self.frame=None
        self.last=0
        self.index=index
        self.thread=threading.Thread(target=self.run,daemon=True)
        if enabled:self.thread.start()
    def run(self):
        cap=None
        try:
            import cv2, mediapipe as mp
            backends = (cv2.CAP_DSHOW, cv2.CAP_MSMF) if os.name == 'nt' else (cv2.CAP_ANY,)
            for backend in backends:
                if not self.running:return
                cap = cv2.VideoCapture(self.index, backend)
                if cap.isOpened():
                    cap.set(3, 640)
                    cap.set(4, 480)
                    ok, im = cap.read()
                    if ok:
                        break
                cap.release()
                cap=None
            else:
                raise RuntimeError('Không đọc được camera')
            if not self.running:return
            with mp.solutions.hands.Hands(max_num_hands=2, model_complexity=0,
                                          min_detection_confidence=.5,
                                          min_tracking_confidence=.5) as model:
                tracker=Identity()
                last_shape=None
                shape_stamp=0.
                while self.running:
                    stamp=time.monotonic()
                    cfg=self.options
                    im=cv2.flip(im,1)
                    aspect=im.shape[1]/im.shape[0]
                    result=model.process(cv2.cvtColor(im,cv2.COLOR_BGR2RGB))
                    detected=list(zip(result.multi_hand_landmarks or [],result.multi_handedness or []))
                    rows=[(h.classification[0].label,h.classification[0].score,
                           (m.landmark[9].x,m.landmark[9].y)) for m,h in detected]
                    roles=tracker.resolve(rows,stamp)
                    move=V()
                    left_point=shape=pose=None
                    point=(0,0)
                    unit=.17
                    for index,role in roles.items():
                        landmarks=detected[index][0]
                        l=landmarks.landmark
                        if role=='Left':
                            left_point=palm_center(l)
                            with self.lock:
                                move=movement(left_point,aspect,cfg,self.move,stamp-self.last)
                        else:
                            world=result.multi_hand_world_landmarks
                            points=([(p.x,p.y,p.z) for p in world[index].landmark] if world and index<len(world)
                                    else [(p.x*aspect,p.y,p.z*aspect) for p in l])
                            shape=HandShape(points,cfg,last_shape if stamp-shape_stamp<cfg['right_gap'] else None,stamp-shape_stamp)
                            pose=shape.pose
                            point=(l[9].x*aspect,l[9].y)
                            unit=max(math.dist(point,(l[0].x*aspect,l[0].y)),
                                     math.dist((l[5].x*aspect,l[5].y),(l[17].x*aspect,l[17].y)))
                        mp.solutions.drawing_utils.draw_landmarks(im,landmarks,mp.solutions.hands.HAND_CONNECTIONS)
                    left=left_point is not None
                    right=shape is not None
                    if shape is not None:
                        last_shape=shape
                        shape_stamp=stamp
                    label=POSE_LABELS.get(pose, 'Chưa rõ' if right else '--')
                    frame=cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2RGB), (480,360)).tobytes()
                    with self.lock:
                        self.aspect=aspect
                        self.move=move if cfg is self.options else V()
                        self.left_point,self.shape,self.unit=left_point,shape,unit
                        self.latency=(time.monotonic()-stamp)*1000
                        if self.last and stamp>self.last:self.fps=.8*self.fps+.2/(stamp-self.last)
                        self.last=stamp
                        self.sample=(pose,point,stamp)
                        self.status=f'Webcam: Trái {"OK" if left else "--"} / Phải {label}'
                        self.frame=frame
                    if not self.running:
                        break
                    ok, im = cap.read()
                    if not ok:
                        raise RuntimeError('Lỗi đọc camera')
        except Exception as e:
            logging.getLogger(__name__).exception('Camera %s',self.index)
            with self.lock:
                self.status=f'Tắt webcam: {e}'
                self.move=V()
                self.sample=(None,(0,0),0)
                self.last=0
        finally:
            if cap is not None:cap.release()
            with self.lock:
                self.move=V()
                self.left_point=None
                self.last=0
                self.running=False
                self.frame=None

ENEMY_TYPES = (
    ('02_Runner', '04_Scout_Drone', '08_Phantom'),
    ('01_Sentinel', '05_Bomber', '06_Laser_Turret', '09_Repair_Unit'),
    ('03_Titan', '07_Launcher', '10_Executioner'),
)

SHOT_COLOR = (255, 85, 48)


def load_enemy_frames():
    frames = {}
    for group in ENEMY_TYPES:
        for name in group:
            folder = ASSETS / 'enemies' / 'sprites' / name
            sheet = pg.image.load(os.path.join(folder, 'walk_sheet.png')).convert_alpha()
            for row, direction in enumerate(('down', 'up', 'left', 'right')):
                idle = pg.image.load(os.path.join(folder, direction + '.png')).convert_alpha()
                walk = [sheet.subsurface((i*48, row*48, 48, 48)) for i in range(3)]
                frames[name, direction] = [idle, *walk]
    return frames


class Game(Interface):
    themes=MAP_THEMES
    hand_type=Hands
    pages=len(GUIDE_TABS)
    def __init__(self,camera=True,index=None,profile=None):
        pg.mixer.pre_init(24000,-16,2,512)
        pg.init()
        desktop_w, desktop_h = pg.display.get_desktop_sizes()[0]
        scale = min(1.5, desktop_w * .94 / W, desktop_h * .88 / H)
        pg.display.set_mode((round(W * scale), round(H * scale)), pg.RESIZABLE)
        self.screen = pg.Surface((W,H)).convert()
        self.screen_cache = None
        self.enemy_frames = load_enemy_frames()
        self.skill_art = load_skill_art()
        self.icon_cache = {}
        self.gesture_hint = ""
        self.story=StoryManager()
        pg.display.set_caption('CYBERPUNK: REBELLION | CUỘC NỔI DẬY V0.2')
        self.clock=pg.time.Clock()
        self.camera_enabled=camera
        self.init_ui(camera,index)
        self.control_init()
        self.load_records(profile)
        self.font=font(16,False)
        self.big=font(30,True)
        self.paused=False
        self.ghost_sprites=load_character_sprites('characters/ghost',64)
        self.nexus_sprites=load_character_sprites('characters/nexus',112)
        self.item_sprites,self.item_hud=load_item_sprites('items')
        for name in ENERGY_ITEMS:
            filename=name.replace(' ','_')+'.png'
            path=ASSETS / 'energy' / 'items' / filename
            source=pg.image.load(path).convert_alpha()
            source=source.subsurface(source.get_bounding_rect())
            for store,size in ((self.item_sprites,34),(self.item_hud,18)):
                ratio=size/max(source.get_size())
                store[name]=pg.transform.scale(source,tuple(round(v*ratio) for v in source.get_size()))
            ITEM_INFO[name]=(filename,name,(56,217,245))
        self._glows={}
        self.sparks=[(random.uniform(0,W),random.uniform(0,VH),random.uniform(12,32),random.uniform(0,math.tau),random.uniform(1.5,3.2)) for _ in range(36)]
        self.menu_t=0.
        self.end_t=0.
        self.reset()
    def reset(self):
        self.training=False
        self.verification=None
        self.sandbox=False
        self.received=None
        self.wheel_result=None
        self.release_next_map=False
        self.paused=False
        self.raw_request=None
        self.used=set()
        self.overlay=None
        self.focus=0
        self.failure=''
        self.last_damage='Hết máu'
        self.completed=0
        self.run_time=0.
        self.stage=0
        self.hp=100.
        self.energy=float(MAX_ENERGY)
        self.energy_stage=None
        self.admin_armor=False
        self.admin_energy=False
        self.story.begin(0)
        self.inventory=[0]
        self.slots=[0]
        self.skill_page=0
        self.guide_page=0
        self.kills=0
        self.totalcores=0
        self.revives=0
        self.selected=[]
        self.cursor=0
        self.loadout_msg=''
        self.start_map()
        self.state='menu'
    def start_map(self,boss=False):
        self.depleted=False
        self.attempted=boss
        self.denied=set()
        self.impacts=[]
        self.target_mark=None
        if not self.sandbox:self.audio.reset_map()
        if boss:self.cue('boss')
        destination=(self.stage,boss)
        if self.energy_stage is not None and self.energy_stage!=destination:
            self.energy=min(MAX_ENERGY,self.energy+STAGE_BONUS)
        self.energy_stage=destination
        if self.admin_energy:self.energy=float(MAX_ENERGY)
        self.energy_delay=0.
        self.energy_boost=0.
        self.energy_flash=-10.
        self.energy_warning=-10.
        self.energy_message=''
        self.before_kills,self.before_cores,self.before_skills=self.kills,self.totalcores,len(self.inventory)
        self.trailing=self.hp
        self.phase,self.phase_at=1,0
        self.flash_at={}
        self.cast_time=-2
        self.cast_name=''
        self.cd_max=[skill[2] for skill in SKILLS]
        self.shake_end=0
        self.move_after=time.monotonic()
        self.gesture_hint = ""
        self.skill_visuals = []
        self.state='boss' if boss else 'play'
        self.buildings=[pg.Rect(rect) for rect in map_buildings(self.stage,boss)]
        self.p=V()
        self.cam=V(*camera_origin(self.p,W,VH))
        self.enemies=[]
        self.shots=[]
        self.items=[]
        self.fx=[]
        self.beams=[]
        self.fields=[]
        self.elapsed=0.
        self.spawn=.5
        self.rush_notified=False
        self.stage_reward=None
        self.core=None
        self.core_duration=CORE_LIFE[self.stage] if not boss else 0
        self.core_done=boss
        self.core_at=float('inf') if self.training else core_spawn_time(self.stage)
        self.cd=[0.]*len(SKILLS)
        self.shield=3. if self.admin_armor else 0.
        self.shield_hit_until=0.
        self.shield_burst=None
        self.shield_surface=pg.Surface((80,80),pg.SRCALPHA)
        self.defense_until={}
        self.reflect=False
        self.freeze=0.
        self.boost=0.
        self.speed_boost=0.
        self.magnet=0.
        self.energy_saver=0.
        self.luck=0.
        self.boss_hp=900.
        self.boss_max=900.
        self.boss_p=V(0,-180)
        self.boss_fire=2.
        self.notice=''
        self.notice_t=0.
        self.gestures=GestureReader(self.controls)
        self.last_sample=0.
        with self.hands.lock:
            self.release_pose=self.hands.sample[0] if self.hands.sample else None
        self.release_required=self.release_next_map
        self.release_next_map=False
        self.neutral_at=None
        self.held_keys=set()
        self.emp=0.
        self.disrupt=0.
        self.paused=False
        self.anim_t=0.
        self.p_dir='down'
        self.p_face=1
        self.p_moving=False
        self.p_action=None
        self.p_action_t=0.
        self.p_action_dur=.32
        self.boss_face=1
        self.boss_action=None
        self.boss_action_t=0.
        self.boss_action_dur=.35
        self.end_t=0.
    def text(self,s,x,y,c=(220,235,245),big=False):self.screen.blit((self.big if big else self.font).render(str(s),True,c),(int(x),int(y)))
    def message(self,s):self.notice=s;self.notice_t=3
    def r(self):return (120 if self.lesson==7 else 600) if self.training else radius(self.stage,self.elapsed)
    def screenpos(self,p):return V(p)-self.cam
    def visible(self,p,pad=60):
        q=self.screenpos(p);return -pad<=q.x<=W+pad and -pad<=q.y<=VH+pad
    def clear_position(self, point, padding):
        return all(not rect.inflate(padding*2,padding*2).collidepoint(point) for rect in self.buildings)

    def move_actor(self, position, delta, padding):
        # Axis-separated movement allows sliding along walls and avoids tunneling.
        steps=max(1,math.ceil(delta.length()/8))
        point=position.copy()
        for _ in range(steps):
            for axis in (0,1):
                candidate=point.copy()
                candidate[axis]+=delta[axis]/steps
                if self.clear_position(candidate,padding):point=candidate
        return point

    def robot_hp(self,model):
        return ROBOT_STATS[model][0]*(1+self.stage*.22)

    def contact_damage(self,model):
        return ROBOT_STATS[model][1]*(1+self.stage*.15)*ENEMY_DAMAGE_MULTIPLIER

    def spawn_enemy(self):
        progress=min(1.,self.elapsed/TIMES[self.stage]) if self.state=='play' else .5
        distance=max(205,min(500,self.r()*.86)) if self.state=='play' else 500
        for _ in range(10):
            p=self.p+V(random.uniform(distance,distance+130),0).rotate(random.random()*360)
            if not self.clear_position(p,15):continue
            if any(p.distance_squared_to(e['p'])<48**2 for e in self.enemies):continue
            kind=random.choices([0,1,2],[60,30+int(progress*15),10+self.stage*5+int(progress*15)])[0]
            model=random.choice(ENEMY_TYPES[kind])
            self.enemies.append(dict(p=p,model=model,hp=self.robot_hp(model),kind=kind,hit=0.,friendly=0.))
            return

    def shorten_cooldowns(self,factor):
        for i,remaining in enumerate(self.cd):
            if remaining>0:
                floor=max(.05,self.defense_until.get(i,0)-self.elapsed)
                self.cd[i]=min(remaining,max(floor,remaining*factor))

    def impact(self,p,damage,skill):
        if damage<=0:return
        if skill is not None and not self.training:self.add_stat(f'damage{skill}',damage)
        if damage>0:self.audio.play('enemies/impact',.14)
        self.impacts.append((p.copy(),damage,self.elapsed))
        self.impacts=self.impacts[-48:]

    def damage(self,e,d,skill=None):
        old=e['hp']
        e['hp']-=d*(1.25 if self.boost else 1)
        e['hurt']=self.elapsed
        self.impact(e['p'],min(old,old-e['hp']),skill)

    def best_target(self,i,nearest,targets):
        if i not in (1,7,12):return nearest
        points=[e['p'] for e in targets]
        if self.state=='boss':points.append(self.boss_p)
        limit=660 if i==1 else 550
        def score(p):
            if i!=1:return sum(p.distance_squared_to(q)<=REACH[i]**2 for q in points)
            delta=p-self.p
            if not delta.length_squared():return 0
            end=self.p+delta.normalize()*660
            return sum(self.near_beam(q,self.p,end,43 if q is self.boss_p else 20) for q in points)
        return max((q for q in points if self.p.distance_to(q)<=limit),key=score,default=nearest)

    def spacing(self,dt):
        cells={}
        for j,e in enumerate(self.enemies):
            if e['hp']<=0:continue
            p=e['p']
            x,y=int(p.x//30),int(p.y//30)
            for a in range(x-1,x+2):
                for b in range(y-1,y+2):
                    for other in cells.get((a,b),()):
                        delta=p-other['p']
                        dist=delta.length()
                        if dist>=28 or e.get('stun'):continue
                        unit=delta/dist if dist else V(1,0).rotate(j*137)
                        p=self.move_actor(p,unit*min(38*dt,28-dist),12)
            e['p']=p
            cells.setdefault((x,y),[]).append(e)
            if e.get('model')!='09_Repair_Unit' or e['friendly'] or e.get('stun') or self.emp:continue
            if self.elapsed<e.setdefault('repair_at',self.elapsed+5):continue
            e['repair_at']=self.elapsed+5
            allies=[q for q in self.enemies if q is not e and not q['friendly'] and q.get('model')
                    and 0<q['hp']<self.robot_hp(q['model']) and q['p'].distance_to(p)<110]
            if allies:
                q=min(allies,key=lambda q:q['hp'])
                q['hp']=min(self.robot_hp(q['model']),q['hp']+3)
                q['healed']=self.elapsed
                self.beams.append((p.copy(),q['p'].copy(),.18,(54,230,160)))
    def set_player_action(self,anim,dur,force=True):
        if force or not self.p_action:self.p_action=anim;self.p_action_t=dur;self.p_action_dur=dur
    def set_boss_action(self,anim,dur,force=True):
        if force or not self.boss_action:self.boss_action=anim;self.boss_action_t=dur;self.boss_action_dur=dur
    def hit_boss(self,d,skill=None):
        if self.state!='boss':return
        old=self.boss_hp
        armor=.65 if old>540 and not self.emp and not self.disrupt else 1
        self.boss_hp=max(0,old-d*armor*(1.25 if self.boost else 1))
        self.impact(self.boss_p,old-self.boss_hp,skill)
        self.set_boss_action('Hurt',.24,force=False)

    def show_skill_page(self):
        self.slots=self.inventory[4*self.skill_page:4*self.skill_page+4]

    def unlock_skill(self, skill):
        # Put new skills on the visible keyboard page without resetting other cooldowns.
        if skill in self.inventory:return
        self.inventory.append(skill)
        self.skill_page=(len(self.inventory)-1)//4
        self.show_skill_page()
        self.message('Mở khóa: '+SKILLS[skill][0])

    def open_core_wheel(self):
        if self.state!='play' or self.training or self.verification:return
        # Resolve the weighted reward once; rotation only presents the result.
        pools=[[i for i, skill in enumerate(SKILLS) if skill[1]==tier and i not in self.inventory]
               for tier in (1,2,3)]
        self.wheel_result=roll_core_skill(self.stage,pools)
        self.wheel_tick=None
        if self.wheel_result is not None:
            self.wheel_time=0.
            self.state='wheel'
            self.cue('absorb')

    def settle_core(self):
        if self.state!='wheel' or self.wheel_time<2.4:return
        if self.wheel_result is None or self.wheel_result in self.inventory:
            self.state='play'
            self.wheel_result=None
            self.resume_input()
            return
        self.reward(self.wheel_result,'core')

    def confirm_core_wheel(self):
        self.settle_core()
        self.choose_training(True)

    def blocked(self,i):
        if not isinstance(i,int) or not 0<=i<len(SKILLS):return 'Kỹ năng không hợp lệ'
        if self.paused or self.overlay or self.state not in ('play','boss'):return 'Tạm dừng'
        if i not in self.inventory:return 'Chưa sở hữu'
        if self.state=='boss' and i not in self.slots:return 'Chưa trang bị'
        if self.cd[i]>0:return f'Đang hồi {self.cd[i]:.1f} giây'
        if i==6 and not any(e['friendly']<=0 and e['hp']>0 and self.p.distance_to(e['p'])<=250
                            for e in self.enemies):return 'Không có robot hợp lệ trong 250 đơn vị'
        if not self.admin_energy and self.energy+1e-9<ENERGY_COST[i]:return 'Không đủ năng lượng'
        return ''

    def cast(self,i,swipe=0):
        self.rejection=self.blocked(i)
        if self.rejection:
            if self.rejection=='Không đủ năng lượng' and i not in self.denied and not self.training:
                self.add_stat(f'denied{i}')
                self.denied.add(i)
            if self.rejection=='Không đủ năng lượng' and self.elapsed-self.energy_warning>=1.6:
                self.energy_warning=self.elapsed
            return False
        cost=ENERGY_COST[i]
        name,rarity,cd,d,*_=SKILLS[i]
        self.energy_warning=-10.
        if not self.training and not self.admin_energy:self.energy=max(0.,self.energy-cost)
        if not self.training:
            self.add_stat(f'casts{i}')
            self.add_stat(f'cost{i}',cost)
            self.depleted |= self.energy<=1e-9
        self.energy_delay=REGEN_DELAY
        self.cd[i]=cd*(.6 if self.energy_saver>0 else 1)
        if i in DEFENSIVE_DURATION:
            minimum=DEFENSIVE_DURATION[i]+DEFENSIVE_GAP
            self.cd[i]=max(minimum,self.cd[i])
            self.defense_until[i]=self.elapsed+minimum
        self.used.add(i)
        self.flash_at[i]=self.elapsed
        self.cd_max[i]=self.cd[i]
        if self.training:self.cd[i]=0
        self.audio.play(f'skills/skill_{i:02}',.06)
        self.cast_name=name
        self.cast_time=self.elapsed
        col=COLORS[rarity]
        targets=sorted([e for e in self.enemies if e['friendly']<=0 and e['hp']>0],
                       key=lambda e:self.p.distance_squared_to(e['p']))
        target=targets[0]['p'] if targets else self.p+V(0,-100)
        if self.state=='boss' and (not targets or self.p.distance_to(self.boss_p)<self.p.distance_to(target)):
            target=self.boss_p
        target=self.best_target(i,target,targets)
        if i==6 and targets:target=targets[0]['p']
        if i in (0,1,3,5,6,7,12) and (targets or self.state=='boss') and not swipe:
            self.target_mark=(target.copy(),self.elapsed+.38)
        if rarity==3:self.shake_end=self.elapsed+.13
        direction=target-self.p
        if abs(direction.x)>2:self.p_face=1 if direction.x>=0 else -1
        attack=i in (0,1,5)
        self.set_player_action('Attack' if attack else 'Skill',.32 if attack else .36)
        if i==1:
            # Hit all hostile targets along a single instant laser beam.
            end=self.p+(direction.normalize() if direction.length_squared() else V(0,-1))*660
            self.beams.append((self.p.copy(),end,.22,col))
            self.add_skill_visual(i, self.p, 22, .22, end-self.p)
            for enemy in targets:
                if self.near_beam(enemy['p'],self.p,end,20):self.damage(enemy,d,i)
            if self.state=='boss' and self.near_beam(self.boss_p,self.p,end,43):self.hit_boss(d,i)
            return True
        if i==0:
            velocity=(direction.normalize() if direction.length_squared() else V(0,-1))*540
            self.shots.append({'p':self.p.copy(),'v':velocity,'d':d,'life':1.6,'enemy':False,
                               'col':(255,150,55),'pierce':False,'hits':set(),'fire':True,'skill':0})
            return True
        if i==9:
            self.shield=max(self.shield,DEFENSIVE_DURATION[i])
            self.reflect=True
            self.fx.append([self.p.copy(),55,.45,col])
            return True
        if i==10:
            self.freeze=DEFENSIVE_DURATION[i]
            self.add_skill_visual(i, self.p, 210, .9)
            self.fx.append([self.p.copy(),320,.65,col])
            return True
        if i==6:
            if targets and self.p.distance_to(targets[0]['p'])<=250:
                targets[0]['friendly']=7
                targets[0]['source']=6
                self.add_skill_visual(i, targets[0]['p'], 75, .55)
                self.fx.append([targets[0]['p'].copy(),35,.45,col])
            return True
        if i==3:
            # Chain hops originate at the previous victim; each victim is hit once.
            origin=self.p
            candidates=targets.copy()
            if self.state=='boss':
                candidates.append({'p':self.boss_p,'boss':True})
            for _ in range(4):
                if not candidates:break
                victim=min(candidates,key=lambda e:origin.distance_squared_to(e['p']))
                if origin.distance_to(victim['p'])>190:break
                candidates.remove(victim)
                self.beams.append((origin.copy(),victim['p'].copy(),.28,col))
                self.add_skill_visual(i, origin, 26, .28, victim['p']-origin)
                if victim.get('boss'):self.hit_boss(d,i)
                else:self.damage(victim,d,i)
                origin=victim['p']
            if origin is self.p:
                self.add_skill_visual(i, self.p, 80, .35)
            return True

        reach=REACH[i]
        origin=target.copy() if i in (7,12) and direction.length()<=550 else self.p.copy()
        facing=direction.normalize() if direction.length_squared() else V(0,-1)
        if i==5:
            if swipe:facing=V(swipe,0)
            end=self.p+facing*145
            self.beams.append((self.p.copy(),end,.3,col))
            self.add_skill_visual(i, self.p+facing*70, 145, .36, facing)
            for enemy in targets:
                if self.near_beam(enemy['p'],self.p,end,42):self.damage(enemy,d,i)
            if self.state=='boss' and self.near_beam(self.boss_p,self.p,end,55):self.hit_boss(d,i)
            return True
        if i in (4,7,11):
            # Timed fields keep applying pull or damage as targets enter.
            self.fields.append({'skill':i,'p':origin,'radius':reach,'ticks':3,
                                'next':0.,'damage':d/3,'color':col})
            return True
        if i==12:
            self.beams.append((origin-V(0,600),origin,.5,col))
        if i==8:self.emp=1.5
        if i==13:self.disrupt=2.5
        self.fx.append([origin,reach,.45,col])
        self.add_skill_visual(i, origin, round(reach*1.65), .56)
        for enemy in targets:
            if origin.distance_to(enemy['p'])<=reach:
                self.damage(enemy,d,i)
                if i==2:
                    push=enemy['p']-origin
                    if push.length_squared():enemy['p']=self.move_actor(enemy['p'],push.normalize()*45,12)
                    enemy['stun']=.65
                if i==13:enemy['friendly']=5;enemy['source']=13
        if self.state=='boss' and origin.distance_to(self.boss_p)<=reach+35:self.hit_boss(d,i)
        return True

    @staticmethod
    def near_beam(point, start, end, width):
        line=end-start
        progress=max(0,min(1,(point-start).dot(line)/line.length_squared()))
        return point.distance_squared_to(start+line*progress)<=width*width

    def update_fields(self, dt):
        # Field ticks use simulation time, including during cooldowns and pauses.
        for field in self.fields[:]:
            field['next']-=dt
            if field['next']>0:continue
            origin,reach=field['p'],field['radius']
            self.fx.append([origin,reach,.38,field['color']])
            self.add_skill_visual(field['skill'], origin, round(reach*1.5), .42)
            for enemy in self.enemies:
                if enemy['hp']>0 and enemy['friendly']<=0 and origin.distance_to(enemy['p'])<=reach:
                    self.damage(enemy,field['damage'],field['skill'])
                    if field['skill'] in (4,7):enemy['p']=self.move_actor(enemy['p'],(origin-enemy['p'])*.34,12)
            if self.state=='boss' and origin.distance_to(self.boss_p)<=reach+35:
                self.hit_boss(field['damage'],field['skill'])
            field['ticks']-=1
            field['next']+=.4
            if field['ticks']==0:self.fields.remove(field)
        self.beams=[(a,b,t-dt,col) for a,b,t,col in self.beams if t>dt]
        self.skill_visuals = [(name, p, size, left-dt, life, direction)
                              for name,p,size,left,life,direction in self.skill_visuals if left>dt]

    def add_skill_visual(self, skill, point, size, duration, direction=None):
        self.skill_visuals.append((SKILLS[skill][0], point.copy(), size, duration, duration, direction))

    def blit_art(self, image, point, size, angle=0, opacity=255):
        if image is None:
            return
        if isinstance(size, int):
            ratio = size/max(image.get_size())
            size = tuple(max(1, round(side*ratio)) for side in image.get_size())
        frame = pg.transform.scale(image, size)
        if angle:
            frame = pg.transform.rotate(frame, angle)
        if opacity < 255:
            frame.set_alpha(opacity)
        self.screen.blit(frame,frame.get_rect(center=point))

    def draw_skill_visuals(self):
        for name, point, size, left, life, direction in self.skill_visuals:
            image = self.skill_art['effects'].get(name)
            opacity = min(255, round(510*left/life))
            if name in ('Laser Shot', 'Chain Lightning') and direction is not None:
                self.blit_art(image, self.screenpos(point + direction/2),
                              (max(1, round(direction.length())), size),
                              -direction.as_polar()[1], opacity)
            else:
                angle = -direction.as_polar()[1] if direction is not None else 0
                self.blit_art(image, self.screenpos(point), round(size*(1.08-.16*left/life)),
                              angle, opacity)

    def open_guide(self):
        self.action(('guide',0))

    def read_gesture(self):
        with self.hands.lock:
            pose,point,stamp=self.hands.sample
            unit=self.hands.unit
            shape=self.hands.shape
            left=self.hands.left_point
        now=time.monotonic()
        if stamp<=self.move_after or now-stamp>self.controls['right_gap']:
            self.neutral_at=None
            if self.gestures.last is not None:
                self.gestures.reset('Mất dấu tay')
                self.gesture_hint='Mất nhận diện tay phải'
            return
        if stamp<=self.last_sample:return
        if stamp-self.last_sample>self.controls['right_gap']:self.neutral_at=None
        self.last_sample=stamp
        self.capture_calibration(shape,left,stamp)
        if self.overlay=='settings' and self.tab==5:return
        if not self.overlay and self.wait_release(pose,stamp,point,unit):return
        if self.training and self.lesson==4 and pose=='open':return
        reader=self.gestures
        before=reader.chain
        was_used=reader.used
        skill=reader.feed(pose,point,stamp,unit)
        if was_used and not reader.used and pose and reader.state!='Mất dấu tay':
            self.audio.play('gestures/rearm')
            self.gesture_hint='Đã sẵn sàng cho lần tiếp theo'
        self.audio.gesture(reader,before,skill)
        if skill is None:
            if reader.state=='Mất dấu tay':self.gesture_hint='Mất nhận diện tay phải'
            elif reader.state.startswith(('Sai','Hết')):self.gesture_hint=reader.state
            self.trace(None)
            return
        if skill==0 and reader.completed==0 and (reason:=self.blocked(0)):
            self.gesture_hint=f'Energy Blast · {reason}'
            reader.state='Giữ để lặp'
            reader.ready=None
            return
        name=SKILLS[skill][0]
        if self.overlay:
            self.gesture_hint=f'Đã nhận {name}'
            self.trace(skill)
        else:
            ok=self.cast(skill,reader.direction if skill==5 else 0)
            self.gesture_hint=f'Đã dùng {name}' if ok else f'{name} · {self.rejection}'
            self.trace(skill)
            self.on_request(skill,ok,stamp)
        reader.confirm(repeat=not self.training and not self.overlay)
        if self.training and not self.overlay:
            self.release_required=True
            self.neutral_at=None
            self.release_pose=pose
            reader.state='Hãy thả lỏng bàn tay'

    def regenerate(self,dt):
        if self.admin_energy:
            self.energy=float(MAX_ENERGY)
            self.energy_delay=0.
            self.energy_boost=max(0.,self.energy_boost-dt)
            self.energy_warning=-10.
            return
        # Integrate only the part of this frame after the delay and before boost expiry.
        active=max(0.,dt-self.energy_delay)
        boosted=max(0.,min(dt,self.energy_boost)-self.energy_delay)
        self.energy_delay=max(0.,self.energy_delay-dt)
        self.energy_boost=max(0.,self.energy_boost-dt)
        self.energy=min(MAX_ENERGY,self.energy+REGEN*active+BOOST_RATE*boosted)
        if MAX_ENERGY-self.energy<1e-8:self.energy=float(MAX_ENERGY)

    def collect_energy(self,name):
        value=ENERGY_ITEMS[name][0]
        if value:
            gained=min(MAX_ENERGY-self.energy,value)
            if gained<=0:return False
            self.energy+=gained
            self.energy_warning=-10.
            amount=f'{gained:.4g}'
            self.energy_message=f'{name} · +{amount} năng lượng'
        else:
            self.energy_boost=BOOST_DURATION
            self.energy_message=f'{name} · Hồi thêm {BOOST_RATE} năng lượng mỗi giây trong {BOOST_DURATION} giây'
        self.energy_flash=self.elapsed
        return True

    def update(self,dt):
        if self.state==SKILL_VERIFICATION:
            self.check_tick(dt)
            return
        if self.paused or self.overlay or self.state not in ('play','boss'):return
        if self.training:
            self.lab_tick(dt)
            if self.overlay:return
        else:
            if not self.attempted:
                self.add_stat(f'attempt{self.stage}')
                self.attempted=True
            for i,t in enumerate(self.cd):
                if t>0:self.add_stat(f'cool{i}',min(t,dt))
                if self.energy>=ENERGY_COST[i]:self.denied.discard(i)
        self.regenerate(dt)
        previous_hp=self.hp
        previous_freeze=self.freeze
        previous_shield=self.shield
        previous_cd=self.cd.copy()
        self.run_time+=dt
        self.emp=max(0,self.emp-dt)
        self.disrupt=max(0,self.disrupt-dt)
        self.elapsed+=dt;self.anim_t+=dt;self.notice_t-=dt;self.shield=max(0,self.shield-dt)
        if self.admin_armor:self.shield=max(self.shield,3.)
        self.freeze=max(0,self.freeze-dt);self.boost=max(0,self.boost-dt);self.speed_boost=max(0,self.speed_boost-dt);self.magnet=max(0,self.magnet-dt);self.energy_saver=max(0,self.energy_saver-dt);self.luck=max(0,self.luck-dt);self.cd=[c-dt if c>dt+1e-9 else 0. for c in self.cd]
        if previous_freeze and not self.freeze:self.audio.play('skills/end')
        if previous_shield and not self.shield:
            self.cue('break')
            self.shield_burst=(self.p.copy(),self.elapsed,self.reflect)
        if not self.shield:
            self.reflect=False
            self.shield_hit_until=0
        if self.p_action_t>0:
            self.p_action_t=max(0.,self.p_action_t-dt)
            if self.p_action_t==0:self.p_action=None
        if self.boss_action_t>0:
            self.boss_action_t=max(0.,self.boss_action_t-dt)
            if self.boss_action_t==0:self.boss_action=None
        if not self.sandbox:
            keys=pg.key.get_pressed();move=V(int(keys[pg.K_d] or keys[pg.K_RIGHT])-int(keys[pg.K_a] or keys[pg.K_LEFT]),int(keys[pg.K_s] or keys[pg.K_DOWN])-int(keys[pg.K_w] or keys[pg.K_UP]))
            with self.hands.lock:
                if not move.length_squared() and self.hands.running and self.hands.last>self.move_after and time.monotonic()-self.hands.last<self.controls["gap"]:move=self.hands.move.copy()
            if move.length()>1:move.normalize_ip()
            self.p_moving=move.length_squared()>0
            if self.p_moving:
                if abs(move.x)>=abs(move.y):self.p_dir='right' if move.x>0 else 'left';self.p_face=1 if move.x>0 else -1
                else:self.p_dir='down' if move.y>0 else 'up'
            self.p=self.move_actor(self.p,move*(220*(1.35 if self.speed_boost>0 else 1))*dt,14)
            # No screen-edge clamp in Survival. The world is independent of the camera.
            if self.training and self.p.length()>440 and self.lesson is None:self.p.scale_to_length(440)
            if self.state=='boss' and self.p.length()>470:self.p.scale_to_length(470)
            self.cam=V(*camera_origin(self.p,W,VH))
            self.read_gesture()
            for skill,key in zip(self.slots,(pg.K_1,pg.K_2,pg.K_3,pg.K_4)):
                if keys[key] and key not in self.held_keys:self.cast(skill)
            if self.training:self.held_keys={k for k in (pg.K_1,pg.K_2,pg.K_3,pg.K_4) if keys[k]}
            elif self.held_keys:self.held_keys={k for k in self.held_keys if keys[k]}
        self.spawn-=dt
        if self.spawn<=0:
            if self.state=='boss':
                cap=8+min(8,int(self.elapsed/10))
                if len(self.enemies)<cap:self.spawn_enemy()
                self.spawn=max(1.3,3.2-self.elapsed*.03)
            else:
                cap=enemy_cap(self.stage,self.elapsed)
                if len(self.enemies)<cap:self.spawn_enemy()
                self.spawn+=spawn_interval(self.stage,self.elapsed)
        if not self.training and self.state=='play':
            if not self.rush_notified and self.elapsed>=TIMES[self.stage]*.75:
                self.rush_notified=True;self.message('Áp lực gia tăng · Còn một phần tư thời gian')
            if outside(self.stage,self.elapsed,self.p) and not self.admin_armor:self.last_damage='Ngoài vòng bo';self.hp-=(2+self.stage)*dt
            stage_left=max(0.,TIMES[self.stage]-self.elapsed)
            if self.core:
                self.core[1]=min(stage_left,self.core[1]-dt)
            elif not self.core_done and self.core_at<=self.elapsed<TIMES[self.stage] and any(
                    i not in self.inventory for i in range(3,len(SKILLS))):
                self.cue('core')
                walls=[rect.inflate(28,28) for rect in self.buildings]
                point=core_position(self.stage,self.elapsed,self.p,
                                    clear=lambda p:self.clear_position(p,28),
                                    direct=lambda p:all(not wall.clipline(self.p,p) for wall in walls))
                # Count only the portion of the spawn frame after the core appeared.
                age=min(dt,self.elapsed-self.core_at)
                self.core_duration=min(CORE_LIFE[self.stage],stage_left+age)
                self.core=[V(point),min(stage_left,self.core_duration-age)]
                self.core_done=True
                self.message('LÕI KỸ NĂNG XUẤT HIỆN')
            if self.core:
                if core_seconds(self.core[1])==0:self.core=None;self.message('Lõi kỹ năng đã biến mất')
                elif self.hp>0 and self.p.distance_to(self.core[0])<25:
                    self.core=None
                    self.open_core_wheel()
                    if self.state=='wheel':return
        elif self.state=='boss':
            self.boss_face=1 if self.p.x>=self.boss_p.x else -1
            self.boss_fire-=dt*(0 if self.freeze or self.emp else .45 if self.disrupt else 1)
            if self.boss_fire<=0:
                phase=1 if self.boss_hp>540 else 2 if self.boss_hp>270 else 3;self.boss_fire=2.5/phase;self.set_boss_action('Skill' if phase==3 else 'Attack',.40)
                for j in range(5+phase*3):
                    a=j*math.tau/(5+phase*3)+self.elapsed*.3;self.shots.append({'p':self.boss_p.copy(),'v':V(math.cos(a),math.sin(a))*190,'d':12+phase*3,'life':5,'enemy':True,'col':(255,75,90),'pierce':False,'hits':set()})
        for e in self.enemies[:]:
            e['stun']=max(0,e.get('stun',0)-dt)
            e['hit']=max(0,e['hit']-dt);e['friendly']=max(0,e['friendly']-dt)
            if self.training:
                self.train_robot(e,dt)
                continue
            if e['hp']<=0:
                self.fx.append([e['p'].copy(),32,.35,(255,107,80)])
                self.enemies.remove(e);self.kills+=1
                item=roll_item(self.luck>0)
                if item:self.items.append([e['p'].copy(),item])
                continue
            # Recycle distant enemies rather than wasting the enemy cap far off-screen.
            if e['p'].distance_to(self.p)>1200 and e['friendly']<=0:self.enemies.remove(e);continue
            target=self.p;foe=None
            if e['friendly']>0:
                foes=[x for x in self.enemies if x is not e and x['friendly']<=0 and x['hp']>0];foe=min(foes,key=lambda x:e['p'].distance_to(x['p'])) if foes else None;target=foe['p'] if foe else self.boss_p if self.state=='boss' else self.p
                if not self.freeze and not e['stun'] and e['p'].distance_to(target)<23 and e['hit']==0:
                    if foe:self.damage(foe,15,e.get('source'))
                    elif self.state=='boss':self.hit_boss(12,e.get('source'))
                    e['hit']=.7
            delta=target-e['p']
            model = e.get('model', ENEMY_TYPES[e['kind']][0])
            speed=ROBOT_STATS[model][2]*(1+self.stage*.05)*(0 if self.freeze or e['stun'] else .25 if self.emp else 1)
            distance = delta.length()
            if speed and distance:
                if abs(delta.x) > abs(delta.y):
                    e['dir'] = 'right' if delta.x > 0 else 'left'
                else:
                    e['dir'] = 'down' if delta.y > 0 else 'up'
            old = e['p'].copy()
            e['charging'] = False
            can_shoot = (model in RANGED and not e['friendly'] and 45 < distance <= 300
                         and not any(r.clipline(old, target) for r in self.buildings))
            if can_shoot and speed:
                velocity, damage, interval = RANGED[model]
                e['fire'] = e.get('fire', .9) - dt
                e['charging'] = e['fire'] <= .45
                if e['fire'] <= 0:
                    self.shots.append({'p':old, 'v':delta.normalize()*velocity, 'd':damage,
                                       'life':4., 'enemy':True, 'col':SHOT_COLOR, 'robot':True,
                                       'pierce':False, 'hits':set()})
                    e['fire'] = interval
                    e['charging'] = False
            elif not can_shoot:
                e['fire'] = max(.9, e.get('fire', 0))
            if speed and distance > (215 if can_shoot else 15):
                e['p'] = self.move_actor(old, delta.normalize()*speed*dt, 12)
            e['moving'] = old != e['p']
            if not self.freeze and not e['stun'] and e['friendly']<=0 and e['p'].distance_to(self.p)<22 and e['hit']==0:
                if self.shield<=0:self.last_damage='Robot áp sát';self.hp-=self.contact_damage(model);self.set_player_action('Hurt',.26,force=False)
                else:
                    self.shield_hit_until=self.elapsed+.14
                    if self.reflect:self.damage(e,15,9)
                e['hit']=ROBOT_STATS[model][3]
        if not self.training and not self.freeze:self.spacing(dt)
        for s in self.shots[:]:
            if s['enemy'] and self.freeze:continue
            if s.get('robot') and any(r.clipline(s['p'], s['p']+s['v']*dt) for r in self.buildings):
                self.shots.remove(s)
                continue
            s['p']+=s['v']*dt;s['life']-=dt
            if s['enemy']:
                if s['p'].distance_to(self.p)<17:
                    if self.shield<=0:self.last_damage='Đạn robot' if s.get('robot') else 'Đạn NEXUS';self.hp-=s['d'];self.set_player_action('Hurt',.26,force=False)
                    else:
                        self.shield_hit_until=self.elapsed+.14
                    if self.shield>0 and self.reflect:
                        direction=-s['v'] if s.get('robot') else self.boss_p-self.p
                        velocity=direction.normalize()*520 if direction.length_squared() else -s['v']
                        self.shots.append({'p':self.p.copy(),'v':velocity,'d':s['d'],'life':2,
                                           'enemy':False,'col':(78,235,255),'skill':9,'pierce':False,'hits':set()})
                    s['life']=0
            else:
                for e in self.enemies:
                    if e['hp']>0 and e['friendly']<=0 and id(e) not in s['hits'] and s['p'].distance_to(e['p'])<20:
                        self.damage(e,s['d'],s.get('skill'));s['hits'].add(id(e))
                        if not s['pierce']:s['life']=0;break
                if self.state=='boss' and s['life']>0 and s['p'].distance_to(self.boss_p)<43:self.hit_boss(s['d'],s.get('skill'));s['life']=0
            if s['life']<=0:self.shots.remove(s)
        for it in self.items[:]:
            if self.magnet>0:
                delta=self.p-it[0]
                if 1<delta.length()<420:it[0]+=delta.normalize()*360*dt
            if self.p.distance_to(it[0])<25:
                k=it[1]
                if k in ENERGY_ITEMS:
                    if self.collect_energy(k):
                        self.items.remove(it)
                        self.fx.append([self.p.copy(),40,.39,CYAN])
                        self.audio.play('items/'+k.lower().replace(' ','_'),0)
                    continue
                if k=='HP':self.hp=min(100,self.hp+18)
                elif k=='CD':self.shorten_cooldowns(0)
                elif k=='ATK':self.boost=12.
                elif k=='ARMOR':self.shield=max(self.shield,3.)
                elif k=='SPD':self.speed_boost=10.
                elif k=='MAG':self.magnet=12.
                elif k=='SAVER':self.energy_saver=12.
                elif k=='LUCK':self.luck=15.
                elif k=='ENERGY':self.hp=min(100,self.hp+8);self.shorten_cooldowns(.5)
                elif k=='REVIVE':self.revives=min(2,self.revives+1)
                self.message(ITEM_INFO[k][1])
                self.items.remove(it)
                self.fx.append([self.p.copy(),40,.39,GOLD])
                self.audio.play('items/'+k.lower().replace(' ','_'),0)
        self.update_fields(dt)
        for f in self.fx[:]:
            f[2]-=dt
            if f[2]<=0:self.fx.remove(f)
        if self.hp<previous_hp:
            self.shake_end=self.elapsed+.12
            self.cue('hurt')
        if self.shield_hit_until==self.elapsed+.14:self.cue('shield')
        self.trailing=max(self.hp,self.trailing-55*dt)
        for i,cd in enumerate(previous_cd):
            if cd and not self.cd[i]:
                self.flash_at[i]=self.elapsed
                if i in self.slots:self.audio.play('interface/ready',.35)
        if self.training:return
        if self.hp<=0:
            if self.revives>0:
                self.revives-=1;self.hp=60.;self.shield=2.5;self.fx.append([self.p.copy(),180,.5,(110,255,165)]);self.message('LÕI HỒI SINH ĐÃ KÍCH HOẠT!')
            else:
                self.failure=('NEXUS' if self.state=='boss' else f'MÀN {self.stage+1}')+'   /   '+self.last_damage
                self.state='lose';self.end_t=0.
                self.record_event('lose')
                self.cue('lose')
        elif self.state=='boss' and self.boss_hp<=0:
            self.state='win'
            self.end_t=0.
            self.record_event('win')
            self.cue('win')
        elif self.state=='play' and self.elapsed>=TIMES[self.stage]:
            self.completed+=1
            self.record_event('stage')
            self.cue('clear')
            # Briefing grants the two missing Common skills; special skills are core-only.
            pool=[i for i in range(3) if i not in self.inventory]
            if pool:
                self.stage_reward=random.choice(pool)
                self.reward(self.stage_reward,'stage')
            else:self.state='choice'
            self.cursor=0
    def glow_surf(self,r,col,alpha=70):
        key=(r,col,alpha)
        if key not in self._glows:
            s=pg.Surface((r*2,r*2),pg.SRCALPHA)
            pg.draw.circle(s,(*col,alpha//3),(r,r),r)
            pg.draw.circle(s,(*col,alpha),(r,r),max(1,int(r*.62)))
            self._glows[key]=s
        return self._glows[key]
    def draw_map_background(self):
        theme=BOSS_THEME if self.state=='boss' else MAP_THEMES[self.stage]
        stage=5 if self.state=='boss' else self.stage
        bg,alt_v,grid,acc,acc2=theme['bg'],theme['alt'],theme['grid'],theme['accent'],theme['accent2']
        size=48;ix=math.floor(self.cam.x/size);iy=math.floor(self.cam.y/size)
        pulse=.5+.5*math.sin(self.anim_t*2.8)
        self.screen.fill(bg)
        for gx in range(ix,ix+W//size+2):
            for gy in range(iy,iy+VH//size+2):
                x=int(gx*size-self.cam.x);y=int(gy*size-self.cam.y);alt=(gx+gy)%2*alt_v
                tile_col=tuple(min(255,v+alt) for v in bg)
                pg.draw.rect(self.screen,tile_col,(x,y,size-1,size-1))
                if stage==0:
                    if gy%4==0:
                        for offset in (9,15):
                            pg.draw.line(self.screen,grid,(x,y+offset),(x+48,y+offset),2)
                        if gx%3==1:pg.draw.rect(self.screen,grid,(x+19,y+6,7,13))
                    if gx%4==0:
                        pg.draw.line(self.screen,grid,(x+3,y),(x+3,y+48),2)
                    for dx in (5,41):
                        pg.draw.rect(self.screen,grid,(x+dx,y+41,2,2))
                elif stage==1 and gx%6 in (1,5):
                    dx=3 if gx%6==1 else 40
                    pg.draw.rect(self.screen,grid,(x+dx,y+4,4,25))
                elif stage==2 and gy%4==2:
                    for dx in (6,22,38):
                        pg.draw.line(self.screen,grid,(x+dx-5,y+12),(x+dx+5,y+25),5)
                elif stage==3 and gx%3==1:
                    pg.draw.lines(self.screen,grid,False,[(x+8,y),(x+8,y+14),(x+34,y+34),(x+34,y+48)],2)
                    pg.draw.circle(self.screen,grid,(x+34,y+34),4)
                elif stage==4 and gy%4==1:
                    for dy in (17,30):
                        pg.draw.line(self.screen,grid,(x,y+dy),(x+48,y+dy),5)
                    pg.draw.rect(self.screen,grid,(x+15,y+10,7,28))
                # Industrial plates and micro-details
                h=(gx*73856093^gy*19349663)&0xffffffff
                if stage>=1 and (gx%6==0 or gy%6==0):
                    # Transit avenues / energy conduits
                    lane=tuple(min(255,v+10) for v in bg)
                    pg.draw.rect(self.screen,lane,(x+1,y+1,size-3,size-3))
                    if gx%6==0:pg.draw.line(self.screen,grid,(x+size//2,y),(x+size//2,y+size),2)
                    if gy%6==0:pg.draw.line(self.screen,grid,(x,y+size//2),(x+size,y+size//2),2)
                if stage>=2 and (gx%6==0 and gy%6==0):
                    # Neon intersection hub
                    glow_r=18 if stage<4 else 24
                    g=self.glow_surf(glow_r,acc,45+stage*6)
                    self.screen.blit(g,(x+size//2-glow_r,y+size//2-glow_r))
                    pg.draw.circle(self.screen,acc,(x+size//2,y+size//2),8 if stage<4 else 11,1)
                    if stage>=3:pg.draw.circle(self.screen,acc2,(x+size//2,y+size//2),3+int(pulse*2))
                elif gx%5==0 and gy%5==0:
                    pg.draw.rect(self.screen,grid,(x+5,y+5,37,37),1 if stage==0 else 2)
                    pg.draw.rect(self.screen,acc,(x+9,y+9,12,3))
                    if stage>=1:pg.draw.rect(self.screen,acc2,(x+29,y+32,8,3))
                    if stage>=3:pg.draw.circle(self.screen,acc,(x+24,y+24),4,1)
                elif h%29==0:
                    # Decorative cyber props: vents, crystal planters, or holo-nodes
                    if stage==0:
                        pg.draw.rect(self.screen,grid,(x+16,y+16,14,14),1)
                        pg.draw.rect(self.screen,acc,(x+20,y+20,6,6))
                    elif stage==1:
                        pg.draw.rect(self.screen,grid,(x+12,y+12,24,24),1)
                        pg.draw.line(self.screen,acc,(x+16,y+24),(x+32,y+24),2)
                    elif stage==2:
                        # Synth-bio glowing flora / crystal cluster
                        g=self.glow_surf(16,acc,50)
                        self.screen.blit(g,(x+24-16,y+24-16))
                        pg.draw.polygon(self.screen,acc,[(x+24,y+12),(x+32,y+24),(x+24,y+34),(x+16,y+24)])
                        pg.draw.polygon(self.screen,acc2,[(x+24,y+17),(x+28,y+24),(x+24,y+30),(x+20,y+24)])
                    elif stage==3:
                        # Quantum circuit node
                        g=self.glow_surf(18,acc2,55)
                        self.screen.blit(g,(x+24-18,y+24-18))
                        pg.draw.rect(self.screen,acc,(x+14,y+14,20,20),1)
                        pg.draw.polygon(self.screen,acc2,[(x+24,y+14),(x+34,y+24),(x+24,y+34),(x+14,y+24)],2)
                    else:
                        # Citadel / Sanctum rune pylon
                        g=self.glow_surf(22,acc,65)
                        self.screen.blit(g,(x+24-22,y+24-22))
                        pg.draw.rect(self.screen,grid,(x+12,y+12,24,24))
                        pg.draw.rect(self.screen,acc,(x+12,y+12,24,24),2)
                        pg.draw.circle(self.screen,acc2,(x+24,y+24),5+int(pulse*2))
                elif stage>=4 and h%19==0:
                    pg.draw.line(self.screen,grid,(x+8,y+24),(x+40,y+24),1)
                    pg.draw.line(self.screen,grid,(x+24,y+8),(x+24,y+40),1)
                elif h%17==0 and stage>=1:
                    pg.draw.rect(self.screen,grid,(x+21,y+21,6,6))
        # Central landmark at (0, 0)
        center=self.screenpos(CENTER)
        if -160<=center.x<=W+160 and -160<=center.y<=VH+160:
            cx,cy=round(center.x),round(center.y)
            lr=40+stage*12
            self.screen.blit(self.glow_surf(lr,acc,55+stage*8),(cx-lr,cy-lr))
            pg.draw.circle(self.screen,acc,(cx,cy),28+stage*5,2)
            if stage>=2:pg.draw.circle(self.screen,acc2,(cx,cy),16+stage*3,1)
            if stage>=3:
                for k in range(4 if stage<5 else 8):
                    a=k*math.tau/(4 if stage<5 else 8)+self.anim_t*.4
                    pg.draw.line(self.screen,acc,(cx+math.cos(a)*14,cy+math.sin(a)*14),(cx+math.cos(a)*(34+stage*5),cy+math.sin(a)*(34+stage*5)),2)
        if self.state=='boss':
            cx,cy=round(center.x),round(center.y)
            for rr in (160,315):pg.draw.circle(self.screen,grid,(cx,cy),rr,2)
            for k in range(12):
                a=k*math.tau/12+self.anim_t*.12
                px,py=round(cx+math.cos(a)*470),round(cy+math.sin(a)*470)
                if -20<=px<=W+20 and -20<=py<=VH+20:
                    self.screen.blit(self.glow_surf(16,acc,75),(px-16,py-16))
                    pg.draw.circle(self.screen,acc,(px,py),5)
        # Ambient floating sparks on Map 2..5 & Boss
        spark_col=theme['spark']
        if spark_col and self.cfg['fx']:
            count={1:10,2:16,3:24,4:36,5:36}.get(stage,0)
            for sx,sy,spd,ph,sz in self.sparks[:count]:
                px=(sx-self.cam.x*.35+math.sin(self.anim_t*1.2+ph)*18)%W
                py=(sy-self.cam.y*.35-self.anim_t*spd)%VH
                a_col=(*spark_col,110+int(60*math.sin(self.anim_t*3+ph)))
                sp=pg.Surface((6,6),pg.SRCALPHA)
                pg.draw.circle(sp,a_col,(3,3),max(1,int(sz)))
                self.screen.blit(sp,(round(px),round(py)))
    def draw_world(self):
        self.draw_map_background()
        if self.training and self.lesson==7:self.arrow(V(),CYAN,'Vào vòng')
        if self.training and self.options[1]:
            i=self.practice_id
            reach=REACH.get(i)
            targets=[e for e in self.enemies if not e['friendly'] and e['hp']>0]
            nearest=min((e['p'] for e in targets),key=self.p.distance_squared_to,default=self.p+V(0,-100))
            target=self.best_target(i,nearest,targets)
            origin=target if i in (7,12) and self.p.distance_to(target)<=550 else self.p
            if i in (0,1,5):
                delta=target-self.p
                ray=delta.normalize() if delta.length_squared() else V(0,-1)
                for offset in (-1,1):
                    a=self.screenpos(self.p)+ray.rotate(90)*offset*{0:20,1:20,5:42}[i]
                    pg.draw.line(self.screen,CYAN,a,a+ray*{0:864,1:660,5:145}[i])
            elif reach:pg.draw.circle(self.screen,CYAN,self.screenpos(origin),reach,1)
        if self.state=='play':
            self.lockdown()
        else:
            center=self.screenpos(CENTER);pg.draw.circle(self.screen,(255,65,105),(round(center.x),round(center.y)),470,4)
        # Solid structures occupy the same world rectangles used for collision.
        theme=BOSS_THEME if self.state=='boss' else MAP_THEMES[self.stage]
        for rect in self.buildings:
            view=rect.move(-round(self.cam.x),-round(self.cam.y))
            if not FIELD.colliderect(view):continue
            pg.draw.rect(self.screen,(8,13,24),view.move(6,7),border_radius=4)
            pg.draw.rect(self.screen,theme['grid'],view,border_radius=4)
            pg.draw.rect(self.screen,theme['accent2'],view,2,border_radius=4)
            for x in range(view.left+12,view.right-8,16):
                pg.draw.line(self.screen,theme['accent'],(x,view.top+8),(x+6,view.top+8),2)
            self.decorate(view,5 if self.state=='boss' else self.stage,theme['accent'])
        if self.state=='boss':self.boss_warning()
        for p,kind in self.items:
            if self.visible(p):
                q=self.screenpos(p);bob=math.sin(self.anim_t*4.5+p.x*.05)*3;col=ITEM_INFO.get(kind,('','',(200,220,255)))[2]
                self.screen.blit(self.glow_surf(20,col,75),(round(q.x)-20,round(q.y+bob)-20))
                spr=self.item_sprites.get(kind)
                if spr:self.screen.blit(spr,spr.get_rect(center=(round(q.x),round(q.y+bob))))
                else:pg.draw.rect(self.screen,col,(int(q.x)-5,int(q.y)-5,10,10))
        if self.core and self.visible(self.core[0]):
            p,t=self.core;q=self.screenpos(p);x,y=q;bob=math.sin(self.anim_t*4)*4
            color=self.core_color()
            center=(round(x),round(y+bob))
            self.screen.blit(self.glow_surf(32,color[:3],95),(center[0]-32,center[1]-32))
            pg.draw.ellipse(self.screen,color,(x-21,y+23,42,8),2)
            self.particles(q,color,9,36)
            core_spr=self.item_sprites.get('CORE')
            if core_spr:self.screen.blit(core_spr,core_spr.get_rect(center=center))
            else:pg.draw.polygon(self.screen,color,[(x,y-13),(x+10,y),(x,y+13),(x-10,y)])
            ring=pg.Rect(0,0,56,56)
            ring.center=center
            pg.draw.circle(self.screen,DARK,center,28,5)
            end=math.pi/2+math.tau*min(1,t/self.core_duration)
            pg.draw.arc(self.screen,color,ring,math.pi/2,end,3)
            self.label(f'Lõi kỹ năng · {core_seconds(t)} giây',x,y-55,color,15,196,True,True)
        for e in self.enemies:
            if self.visible(e['p']):self.draw_enemy(e)
        if self.state=='boss' and self.visible(self.boss_p,pad=100):
            boss = self.screenpos(self.boss_p)
            self.draw_nexus(boss)
            if self.freeze:
                self.draw_ice(boss-V(0,22), 52)
        for s in self.shots:
            if not self.visible(s['p']):
                continue
            point = self.screenpos(s['p'])
            if s.get('fire'):
                fire = self.skill_art['effects'].get('Energy Blast')
                if fire is not None:
                    if self.cfg['fx']:
                        tail=-s['v'].normalize()
                        for k in range(3):
                            spark=point+tail.rotate(12*math.sin(20*self.anim_t+k*2))*(23+k*6)
                            pg.draw.rect(self.screen,GOLD,(spark.x,spark.y,3,3))
                    self.blit_art(fire, point, 51, -s['v'].as_polar()[1])
                    continue
                tail = -s['v'].normalize()
                pg.draw.line(self.screen, (199,65,24), point, point + tail*32, 7)
                for offset in (-20, 0, 20):
                    pg.draw.circle(self.screen, s['col'], point + tail.rotate(offset)*24, 2)
                pg.draw.circle(self.screen, (255,243,170), point, 6)
            else:
                color = (127,217,255) if self.freeze and s['enemy'] else s['col']
                if s.get('robot'):
                    pg.draw.line(self.screen, color, point, point-s['v'].normalize()*14, 5)
                    pg.draw.circle(self.screen, (74,20,35), point, 8)
                    pg.draw.circle(self.screen, color, point, 7)
                    color = (255,245,185)
                pg.draw.circle(self.screen, color, point, 5 if s['enemy'] else 7)
        for start,end,remaining,col in self.beams:
            pg.draw.line(self.screen, (51,100,160), self.screenpos(start), self.screenpos(end), 6+int(remaining*23))
            pg.draw.line(self.screen,col,self.screenpos(start),self.screenpos(end),5)
            pg.draw.line(self.screen,(224,245,255),self.screenpos(start),self.screenpos(end),2)
        for p,r,t,col in self.fx:pg.draw.circle(self.screen,col,self.screenpos(p),max(1,int(r*(1-t/.6))),3)
        self.draw_skill_visuals()
        if self.target_mark and self.elapsed<self.target_mark[1]:
            q=self.screenpos(self.target_mark[0])
            pg.draw.circle(self.screen,GOLD,q,28,1)
        for p,d,stamp in self.impacts:
            age=self.elapsed-stamp
            if age>.57 or not self.visible(p):continue
            q=self.screenpos(p)
            if self.cfg['fx'] and age<.2:
                for k in range(5):
                    spark=q+V(12+age*90,0).rotate(72*k)
                    pg.draw.rect(self.screen,GOLD,(*spark,3,3))
            if not self.training or self.options[2]:
                self.label(f'−{d:.1f}'.removesuffix('.0'),q.x,q.y-40-age*55,GOLD,16,95,True,True)
        q=self.screenpos(self.p);self.draw_ghost(q)
        if self.freeze:
            center = q - V(0, 57)
            for angle in range(0,360,60):
                ray = V(0,-22).rotate(angle)
                pg.draw.line(self.screen,(166,232,255),center,center+ray,2)
                for turn in (-45,45):
                    pg.draw.line(self.screen,(166,232,255),center+ray*.72,
                                 center+ray*.72+ray.rotate(turn)*.25,2)
        if self.cfg['fx'] and 0<=self.elapsed-self.energy_flash<.45:
            t=(self.elapsed-self.energy_flash)/.45
            for j in range(12):
                pos=q+V(50*(1-t)+8,0).rotate(j*30+65*t)
                pg.draw.rect(self.screen,CYAN,(pos.x,pos.y,3,3))
        self.draw_shield(q)

    def draw_shield(self,center):
        if self.shield_burst and not self.shield and self.cfg['fx']:
            origin,start,reflected=self.shield_burst
            t=(self.elapsed-start)/.32
            if 0<=t<1:
                color=(111,179,255) if reflected else CYAN
                for i in range(14):
                    p=self.screenpos(origin)+V(36+(14+i%4*4)*t,0).rotate(i*360/14+t*9)
                    size=math.ceil(3*(1-t))
                    pg.draw.rect(self.screen,color,(p.x,p.y,size,size))
        if self.shield<=0:return
        ring=self.shield_surface
        ring.fill((0,0,0,0))
        bright=self.cfg['flash'] and self.elapsed<self.shield_hit_until
        color=(193,252,255) if bright else (76,168,255) if self.reflect else (0,217,245)
        pg.draw.circle(ring,(*color,78),(40,40),38,1)
        pg.draw.circle(ring,color,(40,40),36,4 if bright else 3)
        for i in range(6 if self.reflect else 3):
            start=self.anim_t*1.7+i*math.tau/(6 if self.reflect else 3)
            pg.draw.arc(ring,(165,246,255),(4,4,72,72),start,start+.33,2)
        pulse=1. if bright else .89+.08*math.sin(self.anim_t*4)
        ring.set_alpha(round(255*pulse*min(1,self.shield/.48)))
        self.screen.blit(ring,ring.get_rect(center=center))

    def draw_ice(self, point, radius):
        self.blit_art(self.skill_art['status'].get('Ice_Ground'), point+V(0,radius*.65), round(radius*1.8))
        self.blit_art(self.skill_art['status'].get('Frozen_Snowflake'), point-V(0,radius*.9), 18)
        corners = [point + V(0,-radius).rotate(angle) for angle in range(0,360,60)]
        pg.draw.polygon(self.screen, (118,218,255), corners, 2)
        for corner in corners[::2]:
            pg.draw.line(self.screen, (184,243,255), corner, corner.lerp(point,.35), 2)

    def draw_enemy(self, enemy):
        point = self.screenpos(enemy['p'])
        kind = enemy['kind']
        model = enemy.get('model', ENEMY_TYPES[kind][0])
        frames = self.enemy_frames[model, enemy.get('dir', 'down')]
        frame = frames[1 + int(self.anim_t*9)%3] if enemy.get('moving') else frames[0]
        pg.draw.ellipse(self.screen, (9,14,24), (point.x-18, point.y+12, 36, 9))
        if enemy['friendly']:
            pg.draw.circle(self.screen, (81,232,155), point, 24, 2)
        elif enemy.get('charging'):
            pg.draw.circle(self.screen, SHOT_COLOR, point, 24 + int(16*enemy['fire']), 2)
        hurt=self.elapsed-enemy.get('hurt',-10)
        if self.cfg['flash'] and hurt<.09:
            frame=frame.copy()
            frame.fill((88,76,54),special_flags=pg.BLEND_RGB_ADD)
        self.screen.blit(frame,frame.get_rect(center=point))
        if hurt<2 or self.training:
            maximum=enemy.get('maximum') or self.robot_hp(model)
            self.bar((point.x-20,point.y-31,40,4),max(0,enemy['hp']/maximum),SHOT_COLOR)
        if self.elapsed-enemy.get('healed',-10)<.65:self.label('+',point.x,point.y-57,(54,230,160),21,40,True)
        if self.emp:pg.draw.lines(self.screen,CYAN,False,[point+V(x,y) for x,y in ((-18,8),(0,-9),(-2,1),(20,-6))],2)
        if enemy['friendly']:
            self.label('⌁' if enemy.get('source')==13 else '◆',point.x,point.y-55,CYAN,17,25,True,True)
        if any(f['skill'] in (4,7) and enemy['friendly']<=0 and f['p'].distance_to(enemy['p'])<=f['radius'] for f in self.fields):
            pg.draw.ellipse(self.screen,(177,99,255),(point.x-21,point.y+11,42,12),2)
        if self.freeze:
            self.draw_ice(point,26)
            if self.training:
                base=point+V(0,25)
                for j in range(6):
                    ray=V(10,0).rotate(60*j)
                    pg.draw.line(self.screen,CYAN,base,base+ray,2)
                    for angle in (-42,42):
                        pg.draw.line(self.screen,CYAN,base+ray*.54,base+ray*.54+ray.rotate(angle)*.4,1)

    def arrow(self,target,col,label):
        delta=V(target)-self.p
        if delta.length()<1:return
        q=self.screenpos(target)
        if FIELD.inflate(-100,-100).collidepoint(q.x,q.y):return
        direction=delta.normalize();edge=min((W/2-110)/max(.001,abs(direction.x)),(VH/2-85)/max(.001,abs(direction.y)));pos=V(W/2,VH/2)+direction*edge;perp=V(-direction.y,direction.x)
        pg.draw.polygon(self.screen,col,[pos+direction*12,pos-direction*7+perp*7,pos-direction*7-perp*7]);self.label(f'{label} · {delta.length():.0f}',min(812,max(148,pos.x)),pos.y+13,col,15,283,True,True)
    def minimap(self):
        # The minimap always includes the entire safe zone and the player's location.
        side=round(132*self.cfg['scale']/100)
        x,y=W-side-10,10;c=V(x+side/2,y+side/2);r=self.r() if self.state=='play' else 470
        extent=max(r*1.12,self.p.length()*1.15,300);scale=(side/2-8)/extent
        def point(p):return c+V(p)*scale
        self.panel((x,y,side,side+36),CYAN,DARK)
        pg.draw.circle(self.screen,(43,69,75),c,max(1,int(r*scale)));pg.draw.circle(self.screen,(255,85,105),c,max(1,int(r*scale)),1)
        for k in (1,2,3):
            pg.draw.circle(self.screen,(55,91,102),c,round((side-14)*k/6),1)
        if self.cfg['fx']:
            for k in range(8):
                end=c+V(side/2-8,0).rotate(self.menu_t*74-k*2)
                pg.draw.line(self.screen,mix((38,65,78),CYAN,.55/(k+1)),c,end)
        # Viewport rectangle in world coordinates.
        top=point(self.cam);rect=pg.Rect(round(top.x),round(top.y),max(1,round(W*scale)),max(1,round(VH*scale)));old=self.screen.get_clip();self.screen.set_clip(pg.Rect(x+2,y+2,side-4,side-4));pg.draw.rect(self.screen,(115,150,165),rect,1)
        for wall in self.buildings:
            corner=point(wall.topleft)
            pg.draw.rect(self.screen,(83,104,125),(corner.x,corner.y,max(1,wall.w*scale),max(1,wall.h*scale)))
        for e in self.enemies:
            q=point(e['p']);pg.draw.circle(self.screen,(255,90,100),q,2)
        if self.core:pg.draw.circle(self.screen,self.core_color(),point(self.core[0]),4)
        if self.state=='boss':pg.draw.circle(self.screen,(255,75,100),point(self.boss_p),5)
        pg.draw.circle(self.screen,(230,240,255),c,6,1)
        pg.draw.circle(self.screen,(85,235,255),point(self.p),4);self.screen.set_clip(old)

        self.label(f'Bán kính {r:.0f}',x,y+side+3,CYAN,14,side)
        self.label(f'Cách tâm {self.p.length():.0f}',x,y+side+19,CYAN,14,side)

    def draw_lobby(self):
        chapter,location,dialogue=self.story.scene
        if chapter=='MỞ ĐẦU':self.city()
        else:self.scenery(len(TIMES) if self.story.boss else self.stage,(0,0,960,680))
        self.screen.blit(wash(),(0,0))
        self.light((783,365),GOLD if self.story.boss else CYAN,213)
        self.panel((30,25,900,105),LINE,DARK)
        self.label(TITLE,55,41,CYAN,16,840,True)
        self.label(chapter,54,70,size=30,width=855,bold=True)
        self.panel((30,148,611,397),LINE,DARK)
        self.label(location,54,166,GOLD,17,558,True)
        remaining=int(self.story.progress)
        y=211
        for speaker,line in dialogue:
            if remaining<0:break
            color=(246,105,165) if speaker=='NEXUS' else CYAN if speaker=='GHOST' else (168,183,255)
            self.label(speaker,54,y,color,16,546,True)
            pg.draw.line(self.screen,color,(42,y+4),(42,y+19),3)
            # Wrap the full message first so words do not jump as letters appear.
            row=''
            y+=25
            for word in line.split()+['']:
                candidate=(row+' '+word).strip()
                if not word or self.font.size(candidate)[0]>550:
                    self.text(row[:max(0,remaining)],54,y)
                    y+=22
                    remaining-=len(row)+(1 if word else 0)
                    row=word
                else:row=candidate
            if remaining==0 and self.story.progress<self.story.length:break
            y+=15
        self.label(speaker,786,505,color,18,270,True,True)
        if speaker not in ('GHOST','NEXUS'):
            for j in range(29):
                wave=self.menu_t*8 if self.cfg['fx'] and self.story.progress<self.story.length else 0
                height=round(3+abs(math.sin(j*4+wave))*13)
                pg.draw.line(self.screen,color,(700+j*6,478-height),(700+j*6,478+height),3)
        if self.story.boss:
            self.label('CẢNH BÁO    /    NEXUS',789,143,(255,71,87),18,265,True,True)
            self.draw_sprite_frame(self.nexus_sprites,'Idle',-1,V(792,244),int(self.menu_t*6),2.1 if speaker=='NEXUS' else 1.4,42)
        self.draw_sprite_frame(self.ghost_sprites,'Idle',1,V(782,405 if self.story.boss else 340),int(self.menu_t*6),2.6 if self.story.boss else 4.5,40)
        ready=self.story.progress>=self.story.length
        self.button((31,570,318,57),'Enter    Tiếp tục' if ready else 'Enter    Hiện toàn bộ',('story',),CYAN,True)
        self.button((366,570,270,57),'S    Bỏ qua hội thoại',('skip',))
        self.label('Phím cách để tiếp tục   ·   Esc để bỏ qua',40,640,width=550)

    def draw_button(self,rect,label,color):
        if rect==GUIDE_BACK:action=('back',)
        elif rect==GUIDE_NEXT:action=('page',self.guide_page+1)
        elif rect==GUIDE_PREV:action=('page',self.guide_page-1)
        else:action=('page',GUIDE_RECTS.index(rect))
        self.button(rect,label,action,color,rect==GUIDE_RECTS[self.guide_page])

    def viewport(self):
        width, height = pg.display.get_surface().get_size()
        scale = min(width/W, height/H)
        target_w, target_h = max(1, round(W*scale)), max(1, round(H*scale))
        return pg.Rect((width-target_w)//2, (height-target_h)//2, target_w, target_h)

    def logical_mouse(self, position):
        box = self.viewport()
        return ((position[0]-box.x)*W/box.w, (position[1]-box.y)*H/box.h)

    def present(self):
        window = pg.display.get_surface()
        box = self.viewport()
        if self.cfg['shake'] and not self.paused and self.state in ('play','boss') and self.elapsed<self.shake_end:
            box.x+=round(math.sin(self.elapsed*112)*3)
        window.fill((5,8,15))
        margin=(window.get_width()-box.w)//2
        if margin>12:
            accent=(255,45,149) if self.state in ('boss','lose','loadout') else (0,229,255)
            left,right=side_art(margin,box.h,accent)
            window.blit(left,(0,box.y))
            window.blit(right,(window.get_width()-margin,box.y))
        if box.size==(W,H):
            window.blit(self.screen,box)
        else:
            if self.screen_cache is None or self.screen_cache.get_size()!=box.size:
                self.screen_cache=pg.Surface(box.size).convert()
            scale=pg.transform.scale if self.state in ('play','boss') and not self.overlay and not self.paused else pg.transform.smoothscale
            scale(self.screen,box.size,self.screen_cache)
            if scale is pg.transform.scale and box.h<H:
                # Keep the arena pixel-snapped and resample the smaller HUD text separately.
                for top,bottom in ((0,111),(VH,H)):
                    y=round(top*box.h/H)
                    height=round(bottom*box.h/H)-y
                    if height>0:
                        src=self.screen.subsurface((0,top,W,bottom-top))
                        dst=self.screen_cache.subsurface((0,y,box.w,height))
                        pg.transform.smoothscale(src,dst.get_size(),dst)
            window.blit(self.screen_cache,box)
        pg.display.flip()

    def begin_story(self,boss=False):
        self.story.begin(self.stage,boss)
        self.state='story'

    def advance_story(self,skip=False):
        if self.state!='story' or self.overlay:return
        if skip or self.story.advance():
            self.start_map(self.story.boss)
        elif self.story.progress==0:
            self.outgoing=self.screen.copy()
            self.transition=self.menu_t

    def draw_gesture_steps(self, skill, x, y, color, progress=None, first_only=False):
        # Small hand silhouettes illustrate pose order beside each textual recipe.
        steps=STEPS
        fingers={
            'fist':(4,5,5,4),'index':(13,4,4,4),'v':(13,15,4,4),
            'three':(13,15,12,4),'pinch':(8,4,4,4),
            'open':(13,15,12,9),'l':(13,4,4,4),'ok':(8,15,12,9),
            'claw':(8,9,8,7),
        }
        for index,pose in enumerate(steps[skill][:1] if first_only else steps[skill]):
            pos=x+index*37
            if progress is not None:
                color=(54,230,160) if index<progress else CYAN if index==progress else (130,142,163)
                if index==progress:pg.draw.rect(self.screen,CYAN,(pos-8,y-18,27,32),1,5)
            if index:self.text('›',pos-13,y-5,(145,164,183))
            if pose not in fingers:
                self.text(pose,pos,y-8,color)
            else:
                pg.draw.rect(self.screen,color,(pos,y,14,10),border_radius=3)
                for finger,length in enumerate(fingers[pose]):
                    px=pos+1+finger*4
                    pg.draw.line(self.screen,color,(px,y+1),(px,y-length),2)
                if pose in ('ok','pinch'):
                    pg.draw.circle(self.screen,color,(pos-1,y-5),4,1)
                elif pose in ('open','l'):
                    pg.draw.line(self.screen,color,(pos,y+5),(pos-6,y+1),2)

    def draw_guide(self):
        cyan = CYAN
        page = self.guide_page
        self.text('HƯỚNG DẪN',38,23,cyan,True)
        self.text(f'Trang {page+1}/{len(GUIDE_TABS)}',799,36)
        for i, rect in enumerate(GUIDE_RECTS):
            self.draw_button(rect, GUIDE_TABS[i], cyan if page == i else (143,164,192))

        if page == 0:
            self.draw_mission_guide(False)
        elif page == 4:
            self.draw_robot_guide()
        elif page == 5:
            self.draw_mission_guide(True)
        else:
            self.draw_skill_guide()
        self.draw_button(GUIDE_BACK,'Quay lại',cyan)
        if page:
            self.draw_button(GUIDE_PREV,'Trang trước',cyan)
        if page < len(GUIDE_TABS)-1:
            self.draw_button(GUIDE_NEXT,'Trang tiếp',cyan)
        if 1 <= page <= 3:
            self.label(self.gesture_hint or 'Thử cử chỉ trước camera',404,590,cyan,width=340)
            tip=('Mở tay tự nhiên, nắm nhẹ. Chuyển bước khi hình sáng xanh. Thả lỏng tay trong khung để thử lại.',
                 'Xòe tay tự nhiên, không cần căng ngón hay duỗi thẳng ngón cái. Vuốt ngang, đẩy lên hoặc kéo xuống.',
                 'Chạm cái và trỏ. Gập ba ngón còn lại để chụm, mở chúng để tạo dấu OK.')
            self.label(tip[page-1],38,626,width=885)
            self.label(self.hands.status,38,651,width=882)
        else:
            self.text('← / →  Đổi trang',465,591,cyan)
            self.text('Bấm vào tên mục để xem ngay  ·  Esc quay lại  ·  Enter để sang trang',38,638)

    def draw_mission_guide(self, boss):
        cyan = CYAN
        pink = (255,105,143)
        if boss:
            rows = (
                ('01   Trang bị đúng 3 chiêu', 'Dùng ↑ ↓ để chọn, Space để thêm hoặc bỏ chiêu.', 'Nhấn Enter khi đủ 3 chiêu. Dùng phím 1, 2, 3 khi đấu.'),
                ('02   Trên 540 máu   ·   8 viên mỗi đợt', 'NEXUS giảm 35% sát thương nhận vào. Nếu đã có EMP', 'Overload, dùng nó để ngắt đòn bắn và phá phòng thủ.'),
                ('03   Từ 540 xuống 271 máu   ·   11 viên', 'Lách qua khe giữa các viên đạn. Giữ khoảng cách', 'để có thêm thời gian né và tránh robot áp sát.'),
                ('04   Còn 270 máu trở xuống   ·   14 viên', 'Đạn ra dồn dập. Dùng Time Freeze hoặc Reflect Shield', 'nếu có. Hạ NEXUS về 0 máu khi Ghost còn sống để thắng.'))
        else:
            rows = (
                ('01   Điều khiển Ghost', 'Di chuyển bằng WASD hoặc phím mũi tên. Nhấn 1 để', 'dùng Energy Blast tự nhắm mục tiêu gần nhất.', f"Sau {str(REGEN_DELAY).replace('.', ',')} giây ngừng ra chiêu, hồi {REGEN} điểm mỗi giây."),
                ('02   Sống sót đến hết giờ', 'Ở trong vòng bo đang thu nhỏ để tránh mất máu.', f'5 màn: {", ".join(map(str,TIMES))} giây.', 'Nhặt vật phẩm và lõi (xuất hiện lúc 20–40% màn).'),
                ('03   Dùng kỹ năng', 'Nhấn 1–4 theo ô chiêu, Tab đổi nhóm. Với webcam,', 'dùng tay trái di chuyển và tay phải ra chiêu.', 'Xem hình và cử chỉ ở ba mục Chiêu phía trên.'),
                ('04   Hạ NEXUS để chiến thắng', 'Nhấn N đi tiếp để hồi tối đa 20 máu và 20 năng lượng.', f'Sau màn 2 ({sum(TIMES[:2])} giây), nhấn B để đấu NEXUS.', 'Bạn có thể chơi tiếp đến màn 5 để kiếm thêm chiêu.'))
        color = pink if boss else cyan
        self.panel((38,130,245,435))
        self.draw_sprite_frame(self.nexus_sprites if boss else self.ghost_sprites,
                               'Idle',-1 if boss else 1,V(160,300),int(self.menu_t*6),
                               scale=1.6 if boss else 2.2,shadow_r=45)
        self.text('NEXUS' if boss else 'GHOST',112,406,color,True)
        self.label('900 máu  ·  3 giai đoạn' if boss else '100 máu  ·  100 năng lượng',54,466,color,16,220)
        self.label('Né các vòng đạn' if boss else 'Sống sót và hạ NEXUS',54,500,width=220)
        if not boss:
            for j,name in enumerate(ENERGY_ITEMS):
                sprite=self.item_sprites[name]
                self.screen.blit(sprite,sprite.get_rect(center=(77+j*52,541)))
        for i, row in enumerate(rows):
            y = 130+i*110
            self.panel((297,y,625,104))
            for j, line in enumerate(row):
                self.label(line,314,y+6+j*23,color if not j else (219,231,244),width=592)

    def draw_robot_guide(self):
        self.label('Mọi robot đều gây sát thương khi chạm. Thấy vòng cam, hãy né ngang hoặc núp sau tường.',38,128,width=884)
        models = sorted((name,k) for k,group in enumerate(ENEMY_TYPES) for name in group)
        for i,(name,kind) in enumerate(models):
            x,y = 38+(i//5)*448,165+(i%5)*82
            accent=GOLD if name in RANGED else CYAN
            self.panel((x,y,436,75),accent,DARK)
            self.light((x+37,y+37),accent,48)
            for j,facing in enumerate(('down','left','up','right')):
                pic=self.enemy_frames[name,facing][1+int(self.menu_t*7)%3]
                self.screen.blit(resized(pic,(27,27)),(x+316+j*28,y+1))
            direction = ('down','left','up','right')[int(self.menu_t/1.5)%4]
            frame = self.enemy_frames[name,direction][1+int(self.menu_t*9)%3]
            self.screen.blit(resized(frame,(72,72)),(x+2,y+1))
            color = (255,142,90) if name in RANGED else (91,235,246)
            self.label(name[3:].replace('_',' '),x+80,y+6,color,17,225,True)
            if name in RANGED:
                _,damage,delay = RANGED[name]
                detail = f'Bắn xa · Mất {damage:g} máu mỗi {delay:g} giây'
            else:
                detail = ('Cận chiến · Đuổi nhanh','Cận chiến · Tốc độ vừa','Cận chiến · Chậm, nhiều máu')[kind]
            self.label(detail,x+80,y+29,width=348)
            hp=self.robot_hp(name)
            damage=self.contact_damage(name)
            self.label(f'Màn {self.stage+1}  ·  {hp:g} máu  ·  Chạm mất {damage:g} máu',x+80,y+51,(160,188,210),15,345)

    def draw_skill_guide(self):
        self.label('Nhấn 1–4 hoặc dùng tay phải làm cử chỉ theo thứ tự. Tab đổi nhóm khi sinh tồn.',38,124,width=880)
        self.label('Giữ rõ từng tư thế trước khi đổi. Số giây cạnh tên là thời gian hồi chiêu.',38,150,width=884)
        for row in range(5):
            i=5*(self.guide_page-1)+row
            name,rarity,cooldown,_,gesture,difficulty,effect=SKILLS[i]
            y=188+row*78
            self.panel((38,y,884,69))
            pg.draw.rect(self.screen,COLORS[rarity],(42,y+15,3,39),border_radius=2)
            self.draw_skill_icon(i,V(75,y+34),COLORS[rarity],50)
            self.label(f'{name} · {cooldown:g} giây · {ENERGY_COST[i]} năng lượng',105,y+8,COLORS[rarity],15,274)
            self.label(gesture,383,y+8,width=341)
            self.label(f'{RARITY_NAMES[rarity]} · {difficulty}',736,y+8,COLORS[rarity],16,179)
            self.label(effect,111,y+39,width=607)
            self.draw_gesture_steps(i,752,y+49,COLORS[rarity])

    def draw_core_wheel(self):
        cyan = CYAN
        self.text('NEURAL CORE    /    GIẢI MÃ KỸ NĂNG',38,27,cyan,True)
        self.text(f'Màn {self.stage+1}  /  Giải mã lõi để mở khóa kỹ năng',38,73,(152,177,199))
        pg.draw.line(self.screen,(46,76,102),(38,105),(922,105))
        center = V(269,367)
        skills = range(3,len(SKILLS))
        step = math.tau/len(skills)
        progress = min(1,self.wheel_time/2.4)
        settled = progress == 1
        result = self.wheel_result
        reward_color = COLORS[SKILLS[result][1]]
        rotation = (-math.pi/2-(result-3+.5)*step)%math.tau+3*math.tau
        angle = rotation*progress**2*(3-2*progress)
        tick=math.floor((-math.pi/2-angle)/step)
        if tick!=self.wheel_tick and self.wheel_tick is not None:
            self.audio.play('rewards/tick',0)
        self.wheel_tick=tick
        for radius,color in ((222,(18,29,49)),(219,(58,91,119)),(214,(19,37,57))):
            pg.draw.circle(self.screen,color,center,radius)
        for skill in skills:
            start = angle+(skill-3)*step
            tier = SKILLS[skill][1]
            color = COLORS[tier]
            selected = settled and skill == result
            owned = skill in self.inventory
            fill = (26,32,45) if owned else tuple(int(value*(.49 if selected else .24)) for value in color)
            rim = [center+V(1,0).rotate_rad(start+offset*step/9)*209 for offset in range(10)]
            points = [center,*rim]
            pg.draw.polygon(self.screen,fill,points)
            pg.draw.lines(self.screen,color if selected else (13,21,36),True,points,3)
            pg.draw.lines(self.screen,color,False,rim,5 if selected else 2)
            position = center+V(1,0).rotate_rad(start+step/2)*151
            box = pg.Rect(0,0,64,64)
            box.center = position
            pg.draw.rect(self.screen,(9,16,29),box,border_radius=9)
            if selected:pg.draw.rect(self.screen,color,box,2,border_radius=9)
            self.draw_skill_icon(skill,position,color,54)
            if owned:
                pg.draw.circle(self.screen,(119,234,177),box.bottomright,4)
        pg.draw.circle(self.screen,(22,36,59),center,72)
        pg.draw.circle(self.screen,(9,16,29),center,63)
        for j in range(4):
            a=j*math.pi/2-self.wheel_time*.55
            pg.draw.arc(self.screen,reward_color if settled else CYAN,(201,299,136,136),a,a+.81,2)
        pg.draw.circle(self.screen, reward_color if settled else cyan, center, 59, 2)
        self.blit_art(self.item_sprites.get('CORE'),center,54)
        if settled:
            pg.draw.circle(self.screen,(9,16,29),center,50)
            self.draw_skill_icon(result,center,reward_color,82)
        pointer = [(254,133),(284,133),(284,145),(269,168),(254,145)]
        pg.draw.polygon(self.screen,reward_color if settled else cyan,pointer)
        pg.draw.polygon(self.screen,(232,250,255),pointer,2)
        for row,tier in enumerate((1,2,3)):
            x = 97+row*121
            pg.draw.circle(self.screen,COLORS[tier],(x,620),4)
            self.label(RARITY_NAMES[tier],x+10,608,COLORS[tier],16,103)

        if settled:
            self.veil.set_alpha(210)
            self.screen.blit(self.veil,(0,0))
            self.draw_received()
            return
        self.panel((540,127,392,505),LINE)
        if self.wheel_time<.5:self.particles(center,cyan,32,195,1-self.wheel_time*2)
        self.text('ĐANG GIẢI MÃ',565,153,cyan)
        self.blit_art(self.item_sprites.get('CORE'),(736,379),105)
        pg.draw.rect(self.screen,(34,57,79),(565,502,342,8),border_radius=4)
        pg.draw.rect(self.screen,cyan,(565,502,round(342*progress),8),border_radius=4)

    def draw_received(self):
        i,source=self.received
        name,tier,cd,damage,gesture,_,desc=SKILLS[i]
        c=COLORS[tier]
        self.light((290,273),c,283)
        self.panel((99,74,762,530),c)
        self.label('NEURAL CORE' if source=='core' else 'THƯỞNG QUA MÀN',136,101,CYAN,18,346,True)
        self.label('ĐÃ THÊM VÀO KHO',702,101,(54,230,160),16,245,True,True)
        pg.draw.line(self.screen,c,(135,143),(825,143))
        self.light((250,275),c,154)
        self.draw_skill_icon(i,V(250,269),c,142)
        self.label(RARITY_NAMES[tier].upper(),250,363,c,19,217,True,True)
        self.label(name,390,167,c,32,431,True)
        self.reward_text(desc,390,226,418)
        self.label(f'Sát thương  {damage:g}     ·     Năng lượng  {ENERGY_COST[i]}     ·     Hồi  {cd:g} giây',390,296,size=16,width=433)
        self.label(gesture,390,346,CYAN,18,428,True)
        self.draw_gesture_steps(i,404,407,c)
        self.label(self.practice_status(i),696,395,(173,193,208),15,238,False,True)
        self.label('Bạn có thể luyện tập kỹ năng này bất cứ lúc nào trong kho kỹ năng.',480,453,size=17,width=693,center=True)
        self.button((135,508,338,60),'LUYỆN TẬP KỸ NĂNG  ·  Enter',('reward',),CYAN,True)
        self.button((487,508,338,60),'BỎ QUA VÀ TIẾP TỤC  ·  Tab',('skip_reward',),(173,193,208))

    def reward_text(self, text, x, y, width):
        line = ''
        for word in text.split():
            candidate = f'{line} {word}'.strip()
            if line and self.font.size(candidate)[0] > width:
                self.text(line,x,y)
                y += 21
                line = word
            else:
                line = candidate
        self.text(line,x,y)
        return y+21

    def draw_skill_icon(self, skill, center, color, size=14):
        if skill is not None:
            name = SKILLS[skill][0]
            icon = self.skill_art['icons'].get(name)
            if icon is not None:
                key = (skill,size)
                if key not in self.icon_cache:
                    self.icon_cache[key] = pg.transform.scale(icon,(size,size))
                sprite = self.icon_cache[key]
                self.screen.blit(sprite,sprite.get_rect(center=center))
                return
        # Compact pixel sigils are shared by the guide and reward display.
        shapes=('0010010111110100100010010','0011000110011000110011000',
                '0010001110111110111000100','0011000110011100011000110',
                '0010000100101010111000100','0001100110011001100010000',
                '1111110001101011000111111','0111011011100011101101110',
                '1010101110111110111010101','0111010001101010101000100',
                '1111101110001000111011111','1010101110111110101000100',
                '0010001110001000010011111','1010111111110111111110101',
                '1000101010001000101010001')
        pattern=shapes[skill] if skill is not None else '0010001110111110111000100'
        px=max(2,size//5)
        x,y=int(center.x)-px*5//2,int(center.y)-px*5//2
        for i,bit in enumerate(pattern):
            if bit=='1':pg.draw.rect(self.screen,color,(x+i%5*px,y+i//5*px,px,px))

    def draw_buff_hud(self):
        buffs=[('ATK',self.boost),('SPD',self.speed_boost),('MAG',self.magnet),
               ('SAVER',self.energy_saver),('LUCK',self.luck),('ARMOR',self.shield),('REVIVE',self.revives),('Energy Booster',self.energy_boost)]
        for j,(key,value) in enumerate((pair for pair in buffs if pair[1]>0)):
            x,y=10+(j%3)*96,116+(j//3)*26
            color=ITEM_INFO[key][2]
            self.panel((x,y,93,24),LINE,DARK)
            icon=self.item_hud.get(key)
            if icon:self.screen.blit(icon,icon.get_rect(center=(x+12,y+12)))
            caption='Bất tử' if key=='ARMOR' and self.admin_armor else f'{value} mạng' if key=='REVIVE' else f'{math.ceil(value*10)/10:g} giây'
            self.label(caption,x+24,y+4,color,14,66)

    def draw_sprite_frame(self,sprites,anim,face,pos,idx,scale=1.0,shadow_r=18):
        entry=sprites.get(anim) or sprites.get('Idle')
        if not entry:return False
        frames=entry['left' if face<0 and anim not in ('Walk_Left','Walk_Right') else 'right']
        frame=frames[idx%len(frames)]
        if scale!=1.0:frame=resized(frame,(max(1,round(frame.get_width()*scale)),max(1,round(frame.get_height()*scale))))
        if shadow_r>0:
            sh=pg.Surface((shadow_r*2,max(8,shadow_r//2)),pg.SRCALPHA)
            pg.draw.ellipse(sh,(0,0,0,105),sh.get_rect())
            self.screen.blit(sh,sh.get_rect(center=(round(pos.x),round(pos.y+frame.get_height()*(0.33 if anim=='Defeat' and shadow_r>34 else 0.42)))))
        self.screen.blit(frame,frame.get_rect(center=(round(pos.x),round(pos.y-4))))
        return True
    def draw_ghost(self,q):
        if self.p_action and self.p_action in self.ghost_sprites:
            prog=max(0.,min(.999,1-self.p_action_t/max(.001,self.p_action_dur)))
            anim,idx,face=self.p_action,int(prog*len(self.ghost_sprites[self.p_action]['right'])),self.p_face
        elif self.p_moving:
            anim={'down':'Walk_Down','up':'Walk_Up','left':'Walk_Left','right':'Walk_Right'}.get(self.p_dir,'Walk')
            idx,face=int(self.anim_t*9),self.p_face
        else:
            anim,idx,face='Idle',int(self.anim_t*6),self.p_face
        if not self.draw_sprite_frame(self.ghost_sprites,anim,face,q,idx,shadow_r=16):
            self.robot(q,(40,190,225),13)
    def draw_nexus(self,q):
        if self.boss_action and self.boss_action in self.nexus_sprites:
            prog=max(0.,min(.999,1-self.boss_action_t/max(.001,self.boss_action_dur)))
            anim,idx=self.boss_action,int(prog*len(self.nexus_sprites[self.boss_action]['right']))
        else:
            anim,idx='Idle',int(self.anim_t*6)
        if not self.draw_sprite_frame(self.nexus_sprites,anim,self.boss_face,q,idx,shadow_r=34):
            self.robot(q,(205,45,75),39)
    def robot(self,p,col,r):
        x,y=int(p.x),int(p.y);pg.draw.rect(self.screen,(7,12,20),(x-r-2,y-r+4,2*r+4,2*r+4));pg.draw.rect(self.screen,col,(x-r,y-r,2*r,2*r));pg.draw.rect(self.screen,(20,30,45),(x-r+3,y-r+4,2*r-6,6));pg.draw.rect(self.screen,(210,245,255),(x-4,y-r+5,8,3));pg.draw.rect(self.screen,col,(x-r,y+r,5,5));pg.draw.rect(self.screen,col,(x+r-5,y+r,5,5))
    def run(self):
        try:
            self.audio.preload()
            self.loop()
        finally:
            self.quit_requested=True
            self.hands.running=False
            for thread in (self.hands.thread,self.scanner):
                if thread and thread.is_alive():thread.join()
            self.save_book()
            pg.quit()

    def loop(self):
        self.quit_requested=False
        while not self.quit_requested:
            dt=min(.05,self.clock.tick(self.cfg['limit'])/1000)
            self.display_tick()
            self.menu_t+=dt
            self.poll_camera()
            if self.state=='story' and not self.overlay:
                self.story.update(dt if self.cfg['fx'] else self.story.length)
            if self.state in ('win','lose'):self.end_t+=dt
            if self.state=='wheel':
                self.wheel_time+=dt
                self.settle_core()
            was_checking=self.state in (SKILL_RECEIVED,SKILL_VERIFICATION)
            for ev in pg.event.get():
                if ev.type==pg.QUIT:self.quit_requested=True
                elif ev.type==pg.WINDOWRESIZED:self.window_resized()
                elif ev.type==pg.KEYDOWN:self.key(ev.key)
                elif ev.type==pg.MOUSEMOTION and self.dragging:
                    self.slider_move(self.logical_mouse(ev.pos)[0])
                elif ev.type==pg.MOUSEBUTTONUP and ev.button==1 and self.dragging:
                    self.slider_move(self.logical_mouse(ev.pos)[0])
                    self.slider_end()
                elif ev.type==pg.WINDOWFOCUSLOST:self.slider_end()
                elif ev.type==pg.MOUSEBUTTONDOWN and ev.button==1:
                    position=self.logical_mouse(ev.pos)
                    self.pressed=(self.menu_t,position)
                    for rect,action in self.buttons:
                        if rect.collidepoint(position):
                            self.action(action)
                            break
                if self.previous!=(self.overlay or self.state,self.paused):self.buttons=[]
            if self.overlay in ('guide','setup') or (self.overlay=='settings' and self.tab in (2,5)):
                self.read_gesture()
            elif self.state in ('play','boss',SKILL_VERIFICATION) and not self.paused and not self.overlay:
                if not was_checking or self.state==SKILL_VERIFICATION:self.update(dt)
            self.draw()
        self.slider_end()
        if self.display_pending:self.finish_display(False)
        if self.resize_save_at:self.save_settings()

if __name__=='__main__':
    import faulthandler
    from logging.handlers import RotatingFileHandler
    crash=(ROOT/'crash.log').open('a',encoding='utf8')
    faulthandler.enable(crash,all_threads=True)
    log=logging.getLogger('gestures')
    log.setLevel(logging.INFO)
    log.propagate=False
    log.addHandler(RotatingFileHandler(ROOT/'gestures.log',maxBytes=500000,backupCount=1,encoding='utf8'))
    logging.basicConfig(filename=ROOT/'game.log',encoding='utf-8',level=logging.ERROR,
                        format='%(asctime)s %(levelname)s %(message)s')
    parser=argparse.ArgumentParser()
    parser.add_argument('--no-camera',action='store_true')
    parser.add_argument('--camera',type=int,default=None)
    args=parser.parse_args()
    try:
        Game(not args.no_camera,args.camera,ROOT/'config').run()
    except Exception:
        logging.exception('Game stopped unexpectedly')
        raise
